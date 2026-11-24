import csv, os, time
from lib import *
path='out/tx_base.csv'; done=set()
if os.path.exists(path):
    for r in csv.DictReader(open(path)): done.add((r['profile'],int(r['rep'])))
new=not os.path.exists(path); f=open(path,'a',newline='')
cols=['profile','rep','month','first_purchase','true_fit','need','promise','realized_value','gap','initial_satisfaction','inflation_effective','access_source','service_error']
w=csv.DictWriter(f,fieldnames=cols)
if new: w.writeheader()
for rep in range(1001,1031):
    for p in PROFILE_BITS:
        if (p,rep) in done: continue
        env,res,met=run(p,rep); st=res[-1].state.core
        for t in st.transactions:
            c=env.customers[t['customer_id']] if isinstance(t,dict) else env.customers[t.customer_id]
            g=(lambda k:t[k]) if isinstance(t,dict) else (lambda k:getattr(t,k))
            w.writerow({'profile':p,'rep':rep,'month':g('month'),'first_purchase':g('first_purchase'),'true_fit':c.fit,'need':c.need,
              'promise':g('promise'),'realized_value':g('realized_value'),'gap':g('gap'),'initial_satisfaction':g('initial_satisfaction'),
              'inflation_effective':g('inflation_effective'),'access_source':g('access_source'),'service_error':g('service_error')})
    f.flush(); print('tx',rep,flush=True)
