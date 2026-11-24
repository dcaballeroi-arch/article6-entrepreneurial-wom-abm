"""M1 only: network, market, contact agenda and paired random draws.

Scientific specification v0.1; Python migration 0.2.0. No commercial dynamics.
"""
from dataclasses import dataclass, field, fields, asdict
from collections.abc import Mapping
from types import MappingProxyType
from pathlib import Path
import csv
import hashlib
import io
import json
import math

import numpy as np
import networkx as nx

VERSION = '0.2.0'
DEFAULTS = {
    'population-size':500, 'community-count':5, 'contacts-per-community':8,
    'horizon-months':60, 'p-within':0.06, 'p-between':0.003,
    'individual-trust-min':0.30, 'individual-trust-max':0.70,
    'tie-trust-min':0.30, 'tie-trust-max':0.90,
    'need-min':0.0, 'need-max':1.0, 'fit-min':0.0, 'fit-max':1.0,
    'normalized-price':0.40, 'price-burden-offset':0.50,
    'initial-reputation':0.50, 'monthly-hours':40.0,
    'product-quality':0.80, 'product-complexity':0.50, 'commercial-pressure':0.50,
    'low-capability':0.30, 'high-capability':0.80,
}
PROFILE_BITS = {'P1':(0,0,0), 'P2':(1,0,0), 'P3':(0,1,0), 'P4':(0,0,1),
                'P5':(1,1,0), 'P6':(1,0,1), 'P7':(0,1,1), 'P8':(1,1,1)}
PROCESSES = ('priority_commercial','priority_followup','conversation','diagnosis_need',
             'diagnosis_fit','refusal','purchase','delivery_error','delivery_severity',
             'delivery_value','followup','recovery_attempt','recovery_success',
             'wom_target','wom_emission','referral_consent')
SEED_BASES = {'network':100000,'market':200000,'behavior':300000}

def _finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite number')

def _integer(value, low, high, name):
    _finite(value, name)
    if int(value) != value or not low <= value <= high:
        raise ValueError(f'{name} integer outside allowed range')

@dataclass(frozen=True)
class Config:
    parameters: Mapping = field(default_factory=lambda: DEFAULTS.copy())
    profile_id: str = 'P1'
    replication_id: int = 1
    seed_overrides: Mapping = field(default_factory=dict)

    def __post_init__(self):
        p = dict(self.parameters)
        if set(p) != set(DEFAULTS):
            raise ValueError('Parameter names must match the complete M1 schema')
        for key,value in p.items(): _finite(value,key)
        for key,low,high in [('population-size',1,1000000), ('community-count',1,p['population-size']),
                             ('horizon-months',1,10000)]:
            _integer(p[key],low,high,key); p[key]=int(p[key])
        if p['population-size'] % p['community-count']:
            raise ValueError('Population must be divisible by communities')
        _integer(p['contacts-per-community'],0,p['population-size']//p['community-count'],
                 'contacts-per-community')
        p['contacts-per-community']=int(p['contacts-per-community'])
        unit_keys=set(p)-{'population-size','community-count','contacts-per-community','horizon-months',
                          'monthly-hours','price-burden-offset'}
        for key in unit_keys:
            if not 0 <= p[key] <= 1: raise ValueError(f'{key} outside [0,1]')
        for prefix in ['individual-trust','tie-trust','need','fit']:
            if p[prefix+'-min'] > p[prefix+'-max']:
                raise ValueError(f'{prefix} distribution bounds reversed')
        if p['low-capability'] > p['high-capability']:
            raise ValueError('Capability levels reversed')
        for key in ['monthly-hours','price-burden-offset']:
            if p[key] < 0: raise ValueError(f'{key} must be nonnegative')
        if self.profile_id not in PROFILE_BITS: raise ValueError('Unknown profile_id')
        _integer(self.replication_id,0,2147183647,'replication_id')
        seeds=dict(self.seed_overrides)
        if set(seeds)-set(SEED_BASES): raise ValueError('Unknown seed stream')
        for key,value in seeds.items():
            _integer(value,-2147483648,2147483647,f'seed {key}'); seeds[key]=int(value)
        object.__setattr__(self,'parameters',MappingProxyType(p))
        object.__setattr__(self,'replication_id',int(self.replication_id))
        object.__setattr__(self,'seed_overrides',MappingProxyType(seeds))

    @property
    def seeds(self):
        return {key:self.seed_overrides.get(key,base+self.replication_id) for key,base in SEED_BASES.items()}

    @property
    def capabilities(self):
        levels=(self.parameters['low-capability'],self.parameters['high-capability'])
        return tuple(levels[bit] for bit in PROFILE_BITS[self.profile_id])

    def to_dict(self):
        return {'schema_version':'article6.m1.python/1','module_version':VERSION,
                'specification_version':'0.1','engine':'python','rng':'PCG64',
                'profile_id':self.profile_id,'replication_id':self.replication_id,
                'seed_overrides':dict(self.seed_overrides),'parameters':dict(self.parameters)}

    @classmethod
    def from_dict(cls, data):
        expected={'schema_version','module_version','specification_version','engine','rng',
                  'profile_id','replication_id','seed_overrides','parameters'}
        if set(data)!=expected: raise ValueError('Unexpected configuration schema')
        for key,value in [('schema_version','article6.m1.python/1'),('module_version',VERSION),
                          ('specification_version','0.1'),('engine','python'),('rng','PCG64')]:
            if data[key]!=value: raise ValueError(f'Unsupported {key}')
        return cls(data['parameters'],data['profile_id'],data['replication_id'],data['seed_overrides'])

@dataclass(frozen=True)
class Customer:
    customer_id: int
    community_id: int
    need: float
    fit: float
    risk_sensitivity: float
    price_sensitivity: float
    initial_trust: float
    price_burden: float
    in_agenda: bool
    aware: bool
    access_source: str
    relationship: str = 'never_bought'
    contact_attempts: int = 0
    purchases: int = 0
    last_purchase_month: int | None = None
    last_satisfaction: float | None = None
    experience: str = 'unobserved'
    wom_energy: float = 0.0
    wom_messages_left: int = 0
    pending_followup: bool = False

@dataclass(frozen=True,order=True)
class Edge:
    source: int
    target: int
    source_community: int
    target_community: int
    tie_trust: float

CUSTOMER_FIELDS=tuple(f.name for f in fields(Customer))
EDGE_FIELDS=tuple(f.name for f in fields(Edge))

@dataclass(frozen=True)
class Environment:
    config: Config
    customers: tuple[Customer,...]
    edges: tuple[Edge,...]
    behavior: np.ndarray = field(repr=False,compare=False)
    mode: str = 'python_native'
    source_hashes: Mapping = field(default_factory=dict)

    @property
    def agenda(self):
        return tuple(c.customer_id for c in self.customers if c.in_agenda)

    def graph(self):
        graph=nx.Graph()
        graph.add_nodes_from((c.customer_id,{'community_id':c.community_id}) for c in self.customers)
        graph.add_edges_from((e.source,e.target,{'tie_trust':e.tie_trust}) for e in self.edges)
        return nx.freeze(graph)

    def draw(self,customer_id,month,process):
        _integer(customer_id,0,len(self.customers)-1,'customer_id')
        _integer(month,1,self.config.parameters['horizon-months'],'month')
        if process not in PROCESSES: raise ValueError('Unknown random process')
        return float(self.behavior[int(customer_id),int(month)-1,PROCESSES.index(process)])

    def metrics(self):
        p=self.config.parameters; g=self.graph(); n=len(g); m=g.number_of_edges()
        groups=[{c.customer_id for c in self.customers if c.community_id==j}
                for j in range(p['community-count'])]
        components=list(nx.connected_components(g))
        within=sum(e.source_community==e.target_community for e in self.edges)
        k,s,v=self.config.capabilities
        return {'population':n,'communities':p['community-count'],'edges':m,
                'within_edges':within,'between_edges':m-within,'components':len(components),
                'largest_component_share':max(map(len,components))/n,
                'isolates':nx.number_of_isolates(g),'mean_degree':2*m/n,
                'mean_clustering':nx.average_clustering(g,weight=None,count_zeros=True),
                'transitivity':nx.transitivity(g),
                'assigned_modularity':nx.community.modularity(g,groups,weight=None,resolution=1) if m else None,
                'agenda_size':len(self.agenda),'reputation':p['initial-reputation'],
                'hours_remaining':p['monthly-hours'],'knowledge':k,'networking_skills':s,
                'values_orientation':v,'ticks':0}

    def fingerprints(self):
        """Full numeric/state hashes; profile labels are not exogenous inputs."""
        return {'market':_hash_json([asdict(c) for c in self.customers]),
                'network':_hash_json([asdict(e) for e in self.edges]),
                'agenda':_hash_json(self.agenda),
                'behavior':hashlib.sha256(np.asarray(self.behavior,dtype='<f8').tobytes(order='C')).hexdigest()}

    def validate(self):
        p=self.config.parameters; n=p['population-size']; group_size=n//p['community-count']
        if len(self.customers)!=n: raise ValueError('Incorrect population')
        for i,c in enumerate(self.customers):
            if c.customer_id!=i or c.community_id!=i//group_size: raise ValueError('Invalid identity/community')
            for key in ['need','fit','risk_sensitivity','price_sensitivity','initial_trust']:
                v=getattr(c,key)
                if not math.isfinite(v) or not 0<=v<=1: raise ValueError('Invalid customer attribute')
            for key,prefix in [('need','need'),('fit','fit'),('initial_trust','individual-trust')]:
                if not p[prefix+'-min']<=getattr(c,key)<=p[prefix+'-max']:
                    raise ValueError('Customer outside configured distribution')
            if not math.isclose(c.price_burden,p['normalized-price']*(p['price-burden-offset']+c.price_sensitivity),rel_tol=0,abs_tol=1e-14):
                raise ValueError('Invalid price burden')
            if c.aware!=c.in_agenda or c.access_source!=('initial' if c.in_agenda else ''):
                raise ValueError('Invalid agenda/awareness')
            if (c.relationship!='never_bought' or c.contact_attempts!=0 or c.purchases!=0
                or c.last_purchase_month is not None or c.last_satisfaction is not None
                or c.experience!='unobserved' or c.wom_energy!=0 or c.wom_messages_left!=0 or c.pending_followup):
                raise ValueError('Not an M1 initial state')
        for j in range(p['community-count']):
            if sum(c.in_agenda for c in self.customers if c.community_id==j)!=p['contacts-per-community']:
                raise ValueError('Incorrect contacts per community')
        previous=(-1,-1)
        for e in self.edges:
            if not 0<=e.source<e.target<n or (e.source,e.target)<=previous:
                raise ValueError('Invalid, duplicate or unordered edge')
            if e.source_community!=e.source//group_size or e.target_community!=e.target//group_size:
                raise ValueError('Incorrect edge community')
            if not math.isfinite(e.tie_trust) or not p['tie-trust-min']<=e.tie_trust<=p['tie-trust-max']:
                raise ValueError('Invalid tie trust')
            previous=(e.source,e.target)
        if self.behavior.shape!=(n,p['horizon-months'],len(PROCESSES)):
            raise ValueError('Incorrect behavior table dimensions')
        if not np.isfinite(self.behavior).all() or np.any((self.behavior<0)|(self.behavior>=1)):
            raise ValueError('Invalid behavioral draws')

def _hash_json(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def _rng(seed):
    # Explicit generator and signed-32-bit to unsigned mapping, recorded in manifest.
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed % (2**32))))

def initialize(config=None):
    config=Config() if config is None else config
    p=config.parameters; n=p['population-size']; size=n//p['community-count']
    seeds=config.seeds
    source,target=np.triu_indices(n,1)
    uv=_rng(seeds['network']).random((len(source),2))
    probabilities=np.where(source//size==target//size,p['p-within'],p['p-between'])
    selected=np.flatnonzero(uv[:,0]<probabilities)
    edges=tuple(Edge(int(source[j]),int(target[j]),int(source[j]//size),int(target[j]//size),
                     float(p['tie-trust-min']+(p['tie-trust-max']-p['tie-trust-min'])*uv[j,1]))
                for j in selected)
    uv=_rng(seeds['market']).random((n,6))
    agenda=np.zeros(n,dtype=bool)
    for group in range(p['community-count']):
        ids=np.arange(group*size,(group+1)*size)
        ranked=ids[np.lexsort((ids,uv[ids,5]))]
        agenda[ranked[:p['contacts-per-community']]]=True
    customers=[]
    for i,row in enumerate(uv):
        customers.append(Customer(i,i//size,
            float(p['need-min']+(p['need-max']-p['need-min'])*row[0]),
            float(p['fit-min']+(p['fit-max']-p['fit-min'])*row[1]),float(row[2]),float(row[3]),
            float(p['individual-trust-min']+(p['individual-trust-max']-p['individual-trust-min'])*row[4]),
            float(p['normalized-price']*(p['price-burden-offset']+row[3])),bool(agenda[i]),bool(agenda[i]),
            'initial' if agenda[i] else ''))
    behavior=_rng(seeds['behavior']).random((n,p['horizon-months'],len(PROCESSES)))
    behavior.setflags(write=False)
    env=Environment(config,tuple(customers),edges,behavior)
    env.validate()
    return env

def file_sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''): h.update(block)
    return h.hexdigest()

def _read_csv(path,expected):
    with Path(path).open(newline='',encoding='utf-8') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=list(expected): raise ValueError(f'Unexpected CSV columns: {path}')
        return list(reader)

def _boolean(value):
    if value not in {'true','false'}: raise ValueError('Invalid boolean')
    return value=='true'

def import_netlogo_reference(directory,config=None):
    """Load exported inputs and independently recompute metrics, never regenerate RNG."""
    directory=Path(directory)
    expected=json.loads((directory/'reference_manifest.json').read_text())
    names=('market_initial.csv','network_edges.csv','agenda.csv','behavior_draws.csv','metrics.csv','configuration.json')
    if set(expected['files'])!=set(names): raise ValueError('Invalid reference manifest')
    actual={name:file_sha256(directory/name) for name in names}
    if actual!=expected['files']: raise ValueError('Reference checksum mismatch')
    old=json.loads((directory/'configuration.json').read_text())
    if old.get('module_version')!='0.1.0' or old.get('specification_version')!='0.1':
        raise ValueError('Unsupported NetLogo reference version')
    if config is None: config=Config(old['parameters'],old['profile_id'],old['replication_id'])
    if (dict(config.parameters)!=old['parameters'] or config.replication_id!=old['replication_id']
        or dict(config.seed_overrides)):
        raise ValueError('Reference configuration does not match requested environment')
    customers=[]
    integer_keys={'customer_id','community_id','contact_attempts','purchases','wom_messages_left'}
    bool_keys={'in_agenda','aware','pending_followup'}
    string_keys={'access_source','relationship','experience'}
    for row in _read_csv(directory/'market_initial.csv',CUSTOMER_FIELDS):
        values={}
        for key,v in row.items():
            if key in integer_keys: values[key]=int(v)
            elif key in bool_keys: values[key]=_boolean(v)
            elif key in string_keys: values[key]=v
            elif key in {'last_purchase_month','last_satisfaction'} and v=='': values[key]=None
            elif key=='last_purchase_month': values[key]=int(v)
            else: values[key]=float(v)
        customers.append(Customer(**values))
    edges=tuple(Edge(int(r['source']),int(r['target']),int(r['source_community']),
                     int(r['target_community']),float(r['tie_trust']))
                for r in _read_csv(directory/'network_edges.csv',EDGE_FIELDS))
    n=config.parameters['population-size']; h=config.parameters['horizon-months']
    behavior=np.empty((n,h,len(PROCESSES)),dtype=np.float64)
    total=0
    with (directory/'behavior_draws.csv').open(newline='') as f:
        reader=csv.reader(f)
        if next(reader)!=['customer_id','month',*PROCESSES]: raise ValueError('Invalid behavioral columns')
        for k,row in enumerate(reader):
            if k>=n*h or len(row)!=2+len(PROCESSES) or int(row[0])!=k//h or int(row[1])!=k%h+1:
                raise ValueError('Invalid behavioral row/index')
            behavior[k//h,k%h,:]=[float(v) for v in row[2:]]
            total+=1
    if total!=n*h: raise ValueError('Truncated behavior table')
    behavior.setflags(write=False)
    env=Environment(config,tuple(customers),edges,behavior,'netlogo_reference_import',MappingProxyType(actual))
    env.validate()
    agenda=_read_csv(directory/'agenda.csv',('customer_id','community_id','access_source'))
    if [(int(r['customer_id']),int(r['community_id']),r['access_source']) for r in agenda]!=[
        (c.customer_id,c.community_id,c.access_source) for c in env.customers if c.in_agenda]:
        raise ValueError('Reference agenda mismatch')
    return env

def _csv_value(v):
    if v is None: return ''
    if isinstance(v,bool): return 'true' if v else 'false'
    if isinstance(v,float): return format(v,'.17g')
    return v

def _write_csv(path,header,rows):
    with Path(path).open('x',newline='',encoding='utf-8') as f:
        writer=csv.writer(f,lineterminator='\n'); writer.writerow(header)
        for row in rows: writer.writerow([_csv_value(v) for v in row])

def export_environment(env,directory):
    """Write scientific files to a new directory; refuse any overwrite."""
    env.validate()
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=False)
    _write_csv(directory/'market_initial.csv',CUSTOMER_FIELDS,
               ([getattr(c,k) for k in CUSTOMER_FIELDS] for c in env.customers))
    _write_csv(directory/'network_edges.csv',EDGE_FIELDS,
               ([getattr(e,k) for k in EDGE_FIELDS] for e in env.edges))
    _write_csv(directory/'agenda.csv',['customer_id','community_id','access_source'],
               ((c.customer_id,c.community_id,c.access_source) for c in env.customers if c.in_agenda))
    _write_csv(directory/'behavior_draws.csv',['customer_id','month',*PROCESSES],
               ((i,m+1,*map(float,env.behavior[i,m])) for i in range(len(env.customers))
                for m in range(env.config.parameters['horizon-months'])))
    _write_csv(directory/'metrics.csv',['metric','value'],env.metrics().items())
    (directory/'configuration.json').write_text(json.dumps(env.config.to_dict(),indent=2)+'\n')
    return directory
