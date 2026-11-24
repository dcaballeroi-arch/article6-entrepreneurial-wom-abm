"""Recompute a slice of every supplementary experiment and compare it with the shipped results, run by run.
Run this in the PINNED environment (Python 3.12, NumPy 2.3.5, NetworkX 3.5) from the package root:
    ARTICLE6_ROOT=/path/to/experiment_20261016 python scripts/verify_supplementary.py
Default slice: blocks 1001-1003 of every scenario, block 201 of the fatigue grid, block 301 of the isocost design (~10 min).
QUICK=1 uses a smaller slice (~4 min). Exit code 0 only if every compared value is identical (tolerance 1e-9)."""
import os, sys, math, time
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import ext_fatigue as E
import article6.m1 as M1
from batch import SCEN, FIELDS
QUICK=os.environ.get('QUICK')=='1'; NB=1 if QUICK else 3
RES='results'
def same(a,b):
    a=float('nan') if a is None else a; b=float('nan') if b is None else b
    a,b=float(a),float(b)
    return (math.isnan(a) and math.isnan(b)) or abs(a-b)<=1e-9
report=[]
def check(label,got,ref_row,fields,stats):
    for f in fields:
        stats['n']+=1
        if not same(got[f],ref_row[f]):
            stats['bad']+=1; stats['ex'].append((label,f,got[f],ref_row[f]))
t0=time.time()
for name in SCEN:
    ref=pd.read_csv(f'{RES}/{name}.csv'); st={'n':0,'bad':0,'ex':[]}
    for rep in range(1001,1001+NB):
        for p in PROFILE_BITS:
            row=ref[(ref.profile==p)&(ref.rep==rep)]
            if row.empty: continue
            s=run(p,rep,**SCEN[name])[2]['summary']; check(f'{name} {p} {rep}',s,row.iloc[0],FIELDS,st)
    report.append((name,st)); print(name,'checked',st['n'],'values, differences',st['bad'],f'[{time.time()-t0:.0f}s]',flush=True)
# fatigue grid (rolling-window extension)
g=pd.read_csv(f'{RES}/fatigue_grid.csv'); st={'n':0,'bad':0,'ex':[]}
FORMS={'legacy':(None,{}),'window3':(3,{}),'window1':(1,{}),'off':(None,{'conversation_fatigue':0.})}
F=['transactions','active_customers','value_sum','w1_12_transactions','capacity_utilization','blocked_contact_events','attempts','conversations','reputation_at_close','wom_net','mean_initial_satisfaction','spent_hours']
hours=(40,) if QUICK else (20,40,80)
for h in hours:
    for form,(win,rules) in FORMS.items():
        E.install(win)
        for p in PROFILE_BITS:
            row=g[(g.form==form)&(g.hours==h)&(g.profile==p)&(g.rep==201)]
            s=run(p,201,hours=h,rules=rules)[2]['summary']; check(f'grid {form} {h}h {p}',s,row.iloc[0],F,st)
        E.install(None)
report.append(('fatigue_grid',st)); print('fatigue_grid checked',st['n'],'values, differences',st['bad'],f'[{time.time()-t0:.0f}s]',flush=True)
# isocost (continuous capabilities)
cls=[v for v in vars(M1).values() if isinstance(v,type) and 'capabilities' in vars(v)][0]; prop=cls.capabilities; CUSTOM=[None]
cls.capabilities=property(lambda self: tuple(CUSTOM[0]) if CUSTOM[0] is not None else prop.fget(self))
iso=pd.read_csv(f'{RES}/isocost.csv').drop_duplicates(['sK','sS','sV','rep']); st={'n':0,'bad':0,'ex':[]}
IF=['transactions','w1_12_transactions','active_customers','value_sum','wom_net','reputation_at_close','mean_initial_satisfaction','low_fit_sales_share','refusals']
rows=iso[iso.rep==301]; rows=rows.iloc[::4] if QUICK else rows
for _,r in rows.iterrows():
    CUSTOM[0]=(float(r.K),float(r.S),float(r.V)); s=run('P1',301)[2]['summary']; check(f'isocost {r.sK}/{r.sS}/{r.sV}',s,r,IF,st)
report.append(('isocost',st)); print('isocost checked',st['n'],'values, differences',st['bad'],f'[{time.time()-t0:.0f}s]',flush=True)
tot=sum(s['n'] for _,s in report); bad=sum(s['bad'] for _,s in report)
print('\nTOTAL values compared:',tot,'| differences:',bad)
for _,s in report:
    for e in s['ex'][:3]: print('  DIFF',e)
print('RESULT:','PASS (identical)' if bad==0 else 'FAIL - rerun the full experiments with scripts/batch.py in this environment')
sys.exit(0 if bad==0 else 1)
