"""Isocost design: fixed development budget E=1.0 capability-points above a 0.30 baseline, split among (K,S,V).
shares in steps of 0.1 summing to 1, each share <=0.7 so no capability exceeds 1.0 (no wasted budget).
Reference points: two capabilities at 0.80 cost exactly E=1.0 (P5,P6,P7 profiles lie on this isocost surface)."""
import csv, os, time, itertools
from lib import *
import article6.m1 as M1
CUSTOM=[None]; _orig=M1.__dict__
cls=[v for v in vars(M1).values() if isinstance(v,type) and 'capabilities' in vars(v)][0]
_prop=cls.capabilities
cls.capabilities=property(lambda self: tuple(CUSTOM[0]) if CUSTOM[0] is not None else _prop.fget(self))
F=['transactions','w1_12_transactions','active_customers','value_sum','wom_net','reputation_at_close','mean_initial_satisfaction','low_fit_sales_share','refusals']
E=1.0; BASE=0.30
pts=[(a/10,b/10,(10-a-b)/10) for a in range(11) for b in range(11-a) if max(a,b,10-a-b)<=7]
path='out/isocost.csv'; done=set()
if os.path.exists(path):
    for r in csv.DictReader(open(path)): done.add((r['sK'],r['sS'],r['sV'],int(r['rep'])))
new=not os.path.exists(path); f=open(path,'a',newline=''); w=csv.DictWriter(f,fieldnames=['sK','sS','sV','K','S','V','rep']+F)
if new: w.writeheader()
t=time.time()
for rep in range(301,321):
    for sK,sS,sV in pts:
        key=(str(sK),str(sS),str(sV),rep)
        if key in done: continue
        k,s,v=[round(BASE+E*x,4) for x in (sK,sS,sV)]
        CUSTOM[0]=(k,s,v)
        sm=run('P1',rep)[2]['summary']
        w.writerow({'sK':sK,'sS':sS,'sV':sV,'K':k,'S':s,'V':v,'rep':rep,**{c:sm[c] for c in F}})
    f.flush(); print('iso',rep,round(time.time()-t),flush=True)
