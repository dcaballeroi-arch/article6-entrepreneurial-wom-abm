"""41 ported M1 checks plus migration-specific tests. Run with unittest."""
from dataclasses import asdict,replace
import csv
import json
import math
from pathlib import Path
import shutil
import tempfile
import unittest
import numpy as np
from article6.m1 import (Config,DEFAULTS,PROCESSES,PROFILE_BITS,initialize,
                        import_netlogo_reference,export_environment,file_sha256)
from tests.independent_metrics import graph_metrics

REFERENCE=Path(__file__).parent/'reference_netlogo'
CACHE={}
CASE_CONFIGS={}

def config(parameters=None,profile='P1',replication=1,seeds=None):
    return Config({**DEFAULTS,**(parameters or {})},profile,replication,seeds or {})

SMALL={'population-size':10,'community-count':2,'contacts-per-community':1,'horizon-months':3}
CASES=[(f'profile_P{i}',{},f'P{i}',1,{},None) for i in range(1,9)] + [
    ('repeat_P1',{},'P1',1,{},None),
    ('equal_capabilities',{'high-capability':0.3},'P8',1,{},None),
    ('replication_2',{},'P1',2,{},None),
    ('changed_market',{},'P1',1,{'market':200002},None),
    ('changed_behavior',{},'P1',1,{'behavior':300002},None),
    ('changed_network',{},'P1',1,{'network':100002},None),
    ('empty_graph',{**SMALL,'p-within':0,'p-between':0},'P1',1,{},None),
    ('complete_graph',{**SMALL,'population-size':6,'p-within':1,'p-between':1},'P1',1,{},None),
    ('two_cliques',{**SMALL,'population-size':6,'p-within':1,'p-between':0},'P1',1,{},None),
    ('no_contacts',{**SMALL,'contacts-per-community':0},'P1',1,{},None),
    ('all_contacts',{**SMALL,'contacts-per-community':5},'P1',1,{},None),
    ('single_person',{**SMALL,'population-size':1,'community-count':1},'P1',1,{},None),
    ('zero_need_fit',{**SMALL,'need-min':0,'need-max':0,'fit-min':0,'fit-max':0},'P1',1,{},None),
    ('zero_time',{**SMALL,'monthly-hours':0},'P1',1,{},None),
    ('invalid_partition',{'population-size':501},'P1',1,{},'divisible'),
    ('invalid_communities',{'community-count':0},'P1',1,{},'community-count'),
    ('invalid_contacts',{**SMALL,'contacts-per-community':6},'P1',1,{},'contacts-per-community'),
    ('invalid_horizon',{'horizon-months':0},'P1',1,{},'horizon-months'),
    ('invalid_probability',{'p-between':-0.1},'P1',1,{},'outside'),
    ('invalid_probability_high',{'p-within':1.1},'P1',1,{},'outside'),
    ('invalid_bounds',{'tie-trust-min':0.9,'tie-trust-max':0.3},'P1',1,{},'bounds reversed'),
    ('invalid_seed',{},'P1',1,{'network':2147483648},'seed'),
    ('invalid_fractional_population',{'population-size':500.5},'P1',1,{},'population-size'),
    ('invalid_profile',{},'P9',1,{},'profile'),
    ('invalid_capability',{'low-capability':2},'P1',1,{},'outside'),
    ('invalid_time',{'monthly-hours':-1},'P1',1,{},'nonnegative'),
    ('invalid_price',{'normalized-price':-0.1},'P1',1,{},'outside'),
]

def get_env(name):
    if name not in CACHE:
        row=next(r for r in CASES if r[0]==name)
        CASE_CONFIGS[name]=config(row[1],row[2],row[3],row[4])
        CACHE[name]=initialize(CASE_CONFIGS[name])
    return CACHE[name]

class NativeCases(unittest.TestCase):
    def check_environment(self,env):
        p=env.config.parameters; n=p['population-size']; size=n//p['community-count']
        self.assertEqual([c.customer_id for c in env.customers],list(range(n)))
        for j in range(p['community-count']):
            group=[c for c in env.customers if c.community_id==j]
            self.assertEqual(len(group),size)
            self.assertEqual(sum(c.in_agenda for c in group),p['contacts-per-community'])
        self.assertEqual(len(env.agenda),len(set(env.agenda)))
        for c in env.customers:
            for key in ['need','fit','risk_sensitivity','price_sensitivity']:
                self.assertTrue(0<=getattr(c,key)<=1)
            self.assertTrue(p['individual-trust-min']<=c.initial_trust<=p['individual-trust-max'])
            self.assertAlmostEqual(c.price_burden,p['normalized-price']*(p['price-burden-offset']+c.price_sensitivity),places=14)
            self.assertEqual(c.aware,c.in_agenda)
            self.assertEqual(c.access_source,'initial' if c.in_agenda else '')
            self.assertIsNone(c.last_satisfaction); self.assertIsNone(c.last_purchase_month)
            self.assertEqual(c.relationship,'never_bought'); self.assertEqual(c.experience,'unobserved')
            self.assertEqual((c.contact_attempts,c.purchases,c.wom_energy,c.wom_messages_left),(0,0,0,0))
            self.assertFalse(c.pending_followup)
        self.assertEqual(env.behavior.shape,(n,p['horizon-months'],16))
        self.assertTrue(np.isfinite(env.behavior).all())
        self.assertTrue(((env.behavior>=0)&(env.behavior<1)).all())
        independent=graph_metrics([asdict(c) for c in env.customers],[asdict(e) for e in env.edges])
        actual=env.metrics()
        for k,v in independent.items():
            if v is None: self.assertIsNone(actual[k])
            else: self.assertAlmostEqual(actual[k],v,delta=1e-12,msg=k)
        self.assertEqual(actual['ticks'],0)
        self.assertEqual(actual['hours_remaining'],p['monthly-hours'])

def attach_case(row):
    name,parameters,profile,replication,seeds,expected=row
    def test(self):
        if expected:
            with self.assertRaisesRegex(ValueError,expected): config(parameters,profile,replication,seeds)
        else: self.check_environment(get_env(name))
    test.__doc__='Ported M1 case: '+name
    setattr(NativeCases,'test_'+name,test)
for row in CASES: attach_case(row)

class CrossCaseChecks(unittest.TestCase):
    def test_V02_all_eight_profiles_paired(self):
        baseline=get_env('profile_P1').fingerprints()
        for name,bits in PROFILE_BITS.items():
            env=get_env('profile_'+name)
            self.assertEqual(env.fingerprints(),baseline)
            self.assertEqual(env.config.capabilities,tuple((0.3,0.8)[b] for b in bits))

    def test_V03_exact_reproduction(self):
        self.assertEqual(get_env('profile_P1').fingerprints(),get_env('repeat_P1').fingerprints())

    def test_V04_equal_capabilities_different_labels(self):
        a,b=get_env('profile_P1'),get_env('equal_capabilities')
        self.assertEqual(a.fingerprints(),b.fingerprints()); self.assertEqual(a.metrics(),b.metrics())

    def test_independent_random_streams(self):
        base=get_env('profile_P1').fingerprints()
        for case,changed in [('changed_market',{'market','agenda'}),('changed_network',{'network'}),
                             ('changed_behavior',{'behavior'})]:
            found=get_env(case).fingerprints()
            self.assertEqual({key for key in base if found[key]!=base[key]},changed)
        second=get_env('replication_2').fingerprints()
        self.assertTrue(all(second[k]!=base[k] for k in base))

    def test_analytical_boundary_cases(self):
        a=get_env('empty_graph').metrics()
        self.assertEqual((a['edges'],a['components'],a['isolates']),(0,10,10))
        self.assertIsNone(a['assigned_modularity'])
        b=get_env('complete_graph').metrics()
        self.assertEqual((b['edges'],b['components'],b['mean_degree'],b['mean_clustering'],b['transitivity']),(15,1,5,1,1))
        self.assertAlmostEqual(b['assigned_modularity'],-0.1)
        c=get_env('two_cliques').metrics()
        self.assertEqual((c['edges'],c['components'],c['largest_component_share'],c['assigned_modularity']),(6,2,0.5,0.5))
        self.assertEqual(get_env('no_contacts').agenda,())
        self.assertEqual(len(get_env('all_contacts').agenda),10)
        self.assertEqual(get_env('single_person').metrics()['edges'],0)
        self.assertTrue(all(c.need==c.fit==0 for c in get_env('zero_need_fit').customers))
        self.assertEqual(get_env('zero_time').metrics()['hours_remaining'],0)

    def test_complete_behavior_table(self):
        a=get_env('profile_P1')
        self.assertEqual(a.behavior.size,480000)
        for i in [0,17,499]:
            for month in [1,37,60]:
                for k,process in enumerate(PROCESSES):
                    self.assertEqual(a.draw(i,month,process),a.behavior[i,month-1,k])

class MigrationChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.reference=import_netlogo_reference(REFERENCE)

    def test_netlogo_metrics_recomputed(self):
        with (REFERENCE/'metrics.csv').open() as f:
            expected={r['metric']:None if r['value']=='' else float(r['value']) for r in csv.DictReader(f)}
        found=self.reference.metrics()
        self.assertEqual(set(expected),set(found))
        for key,value in expected.items():
            self.assertAlmostEqual(found[key],value,delta=1e-12,msg=key)
        self.assertEqual(found['edges'],1799)

    def test_netlogo_full_numeric_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=export_environment(self.reference,Path(tmp)/'roundtrip')
            for name in ['market_initial.csv','network_edges.csv','agenda.csv','behavior_draws.csv']:
                with (REFERENCE/name).open() as a,(dest/name).open() as b:
                    ra,rb=csv.reader(a),csv.reader(b)
                    self.assertEqual(next(ra),next(rb))
                    from itertools import zip_longest
                    for rowa,rowb in zip_longest(ra,rb):
                        self.assertIsNotNone(rowa);self.assertIsNotNone(rowb)
                        self.assertEqual(len(rowa),len(rowb))
                        for va,vb in zip(rowa,rowb):
                            try: fa,fb=float(va),float(vb)
                            except ValueError: self.assertEqual(va,vb)
                            else:self.assertEqual(fa,fb)

    def test_reference_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'reference';shutil.copytree(REFERENCE,dest)
            with (dest/'agenda.csv').open('a') as f:f.write('0,0,initial\n')
            with self.assertRaisesRegex(ValueError,'checksum'): import_netlogo_reference(dest)

    def test_reference_rejects_different_configuration(self):
        with self.assertRaisesRegex(ValueError,'configuration'):
            import_netlogo_reference(REFERENCE,config({'p-within':0.5}))

    def test_draw_access_has_no_random_side_effects(self):
        a=get_env('profile_P1');before=a.fingerprints()
        for k in range(100):a.draw(k,60-k%60,PROCESSES[k%16])
        self.assertEqual(before,a.fingerprints())

    def test_invalid_draw_indices(self):
        a=get_env('profile_P1')
        for args in [(-1,1,'conversation'),(500,1,'conversation'),(0,0,'conversation'),
                     (0,61,'conversation'),(0,1,'absent'),(True,1,'conversation')]:
            with self.subTest(args=args),self.assertRaises(ValueError):a.draw(*args)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileExistsError):export_environment(get_env('single_person'),Path(tmp))

    def test_rejects_nonfinite_and_boolean_parameters(self):
        for value in [float('nan'),float('inf'),True]:
            with self.subTest(value=value),self.assertRaises(ValueError):config({'p-within':value})
        with self.assertRaisesRegex(ValueError,'schema'):Config({**DEFAULTS,'unknown':1})

    def test_explicit_config_schema_roundtrip(self):
        c=Config();self.assertEqual(c.to_dict(),Config.from_dict(c.to_dict()).to_dict())
        broken=c.to_dict();broken['rng']='default_rng'
        with self.assertRaisesRegex(ValueError,'rng'):Config.from_dict(broken)

    def test_immutable_inputs(self):
        a=get_env('profile_P1')
        with self.assertRaises(ValueError):a.behavior[0,0,0]=0
        with self.assertRaises(TypeError):a.config.parameters['p-within']=0
        import networkx as nx
        with self.assertRaises(nx.NetworkXError):a.graph().add_edge(1,2)

    def test_global_numpy_random_state_isolated(self):
        a=initialize(config(SMALL)).fingerprints()
        np.random.seed(715);np.random.random(20)
        b=initialize(config(SMALL)).fingerprints()
        self.assertEqual(a,b)

    def test_native_is_not_falsely_identical_to_netlogo(self):
        a=get_env('profile_P1')
        self.assertEqual(a.mode,'python_native')
        self.assertEqual(self.reference.mode,'netlogo_reference_import')
        self.assertNotEqual(a.fingerprints(),self.reference.fingerprints())

if __name__=='__main__':unittest.main(verbosity=2)
