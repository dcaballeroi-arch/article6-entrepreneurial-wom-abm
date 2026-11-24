import sys, os, json, csv, time
from dataclasses import replace
from pathlib import Path
ROOT = Path(os.environ.get('ARTICLE6_ROOT','/path/to/Article_6_Experimentos_Codigo_y_Protocolo_v1_0/experiment_20261016'))
sys.path.insert(0, str(ROOT/'article6_m5_python'))
from article6.m1 import initialize, PROFILE_BITS
from article6.m2_rules import Rules
from article6.m3_rules import ServiceRules
from article6.m4_rules import SocialRules
from article6.m4 import run_simulation
from article6.m5_io import RunConfiguration
from article6.m5_metrics import derive_indicators

REF = RunConfiguration.from_dict(json.loads((ROOT/'article6_m5_python/config/m5_reference.json').read_text()))

def build(profile, rep, hours=40, m1=None, rules=None, service=None, social=None, cap=None):
    """Same construction as the frozen runner; overrides only what is passed."""
    phase = REF.model.service.commercial
    params = {**phase.m1.parameters, 'monthly-hours': hours, **(m1 or {})}
    if cap: params['low-capability'], params['high-capability'] = cap
    m1c = replace(phase.m1, replication_id=rep, profile_id=profile, parameters=params)
    r = Rules({**phase.rules.values, **(rules or {})})
    phase = replace(phase, m1=m1c, rules=r)
    svc = REF.model.service.service
    if service: svc = ServiceRules({**svc.values, **service})
    soc = REF.model.social
    if social: soc = SocialRules({**soc.values, **social})
    return phase, svc, soc, REF.indicators

def run(profile, rep, **kw):
    phase, svc, soc, ind = build(profile, rep, **kw)
    env = initialize(phase.m1)
    res = run_simulation(env, 60, phase.rules, svc, soc)
    met = derive_indicators(env, res, ind)
    return env, res, met
