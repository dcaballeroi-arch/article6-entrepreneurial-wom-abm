import csv, os, time
from lib import *
import ext_fatigue as E
F=['transactions','active_customers','value_sum','w1_12_transactions','capacity_utilization','blocked_contact_events','attempts','conversations','reputation_at_close','wom_net','mean_initial_satisfaction','spent_hours']
FORMS={'legacy':(None,{}),'window3':(3,{}),'window1':(1,{}),'off':(None,{'conversation_fatigue':0.})}
path='out/fatigue_grid.csv'; done=set()
if os.path.exists(path):
    for r in csv.DictReader(open(path)): done.add((r['form'],int(r['hours']),r['profile'],int(r['rep'])))
new=not os.path.exists(path); f=open(path,'a',newline=''); w=csv.DictWriter(f,fieldnames=['form','hours','profile','rep']+F)
if new: w.writeheader()
t=time.time()
for rep in range(201,211):
    for hours in (20,40,80):
        for form,(win,rules) in FORMS.items():
            E.install(win)
            for p in PROFILE_BITS:
                if (form,hours,p,rep) in done: continue
                s=run(p,rep,hours=hours,rules=rules)[2]['summary']
                w.writerow({'form':form,'hours':hours,'profile':p,'rep':rep,**{k:s[k] for k in F}})
            E.install(None)
    f.flush(); print('grid',rep,round(time.time()-t),flush=True)
