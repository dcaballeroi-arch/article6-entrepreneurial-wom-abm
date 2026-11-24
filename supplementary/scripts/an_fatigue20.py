"""Table 9 with 20 paired blocks (201-220): leaders and P8-P5 paired differences with 95% block-bootstrap CIs."""
import numpy as np, pandas as pd
import os
if os.path.exists('out/fatigue_grid_211_215.csv'):
    g=pd.concat([pd.read_csv('results/fatigue_grid.csv'),pd.read_csv('out/fatigue_grid_211_215.csv'),pd.read_csv('out/fatigue_grid_216_220.csv')])
else:
    g=pd.read_csv('results/fatigue_grid_20blocks.csv')
assert g.groupby(['form','hours']).rep.nunique().eq(20).all() and len(g)==20*3*4*8
os.makedirs('out',exist_ok=True); g.to_csv('out/fatigue_grid_20blocks.csv',index=False)
rng=np.random.default_rng(410001); B=2000; idx=rng.integers(0,20,(B,20))
rows=[]
for (h,form),d in g.groupby(['hours','form'],sort=False):
    m=d.groupby('profile')[['w1_12_transactions','active_customers','value_sum']].mean()
    r={'hours':h,'form':form}
    for c,k in [('w1_12_transactions','top_early'),('active_customers','top_active'),('value_sum','top_value')]:
        s=m[c].sort_values(ascending=False); r[k]=s.index[0]; r[k+'_margin']=s.iloc[0]-s.iloc[1]
    for c,k in [('value_sum','value'),('active_customers','active')]:
        w=d.pivot(index='rep',columns='profile',values=c); diff=(w.P8-w.P5).values
        bs=diff[idx].mean(1); r[f'P8_P5_{k}']=diff.mean(); r[f'P8_P5_{k}_lo'],r[f'P8_P5_{k}_hi']=np.percentile(bs,[2.5,97.5])
    rows.append(r)
t=pd.DataFrame(rows); order={'legacy':0,'window3':1,'window1':2,'off':3}
t=t.sort_values(['hours','form'],key=lambda s: s.map(order) if s.name=='form' else s)
t.round(3).to_csv('tables/fatigue_time_grid_rankings_20blocks.csv',index=False)
g.groupby(['hours','form','profile'])[['transactions','active_customers','value_sum','capacity_utilization','blocked_contact_events','w1_12_transactions','reputation_at_close','wom_net']].mean().round(3).to_csv('tables/fatigue_time_grid_means_20blocks.csv')
pd.set_option('display.width',250); print(t.round(2).to_string(index=False))
