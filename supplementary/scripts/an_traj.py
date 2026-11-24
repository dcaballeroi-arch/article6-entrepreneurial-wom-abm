from analysis import *
import gzip, json
pd.set_option('display.width',220)
from salvage import read_monthly
from lib import run, PROFILE_BITS
def load_monthly(name):
    rows=[]; rec=read_monthly(f'{OUT}/{name}_monthly.jsonl.gz')
    for p in PROFILE_BITS:
        for rep in range(1001,1101):
            if (p,rep) not in rec:
                mo=run(p,rep)[2]['monthly']
                rec[(p,rep)]={'p':p,'r':rep,'active':[m['active_customers'] for m in mo],'rep_':[m['reputation_at_close'] for m in mo]}
    for r in rec.values():
        a=np.array(r['active'],float); rp=np.array(r['rep_'],float); x=np.arange(37,61)
        rows.append({'profile':r['p'],'rep':r['r'],
          'slope_active_37_60':np.polyfit(x,a[36:60],1)[0],'slope_rep_37_60':np.polyfit(x,rp[36:60],1)[0],
          'd_active_36_60':a[59]-a[35],'d_rep_36_60':rp[59]-rp[35],'min_rep':rp.min(),'final_active':a[59],
          'months_active_decline_run':int((np.diff(a[35:60])<0).sum())})
    return pd.DataFrame(rows).drop_duplicates(['profile','rep'])
T=load_monthly('base')
g=T.groupby('profile').agg(slope_active=('slope_active_37_60','mean'),slope_rep_x1000=('slope_rep_37_60',lambda s:1000*s.mean()),
   d_active=('d_active_36_60','mean'),share_pos_slope=('slope_active_37_60',lambda s:100*(s>0.0).mean()),min_rep=('min_rep','min'),
   rep_range_end=('d_rep_36_60','mean')).round(3)
print(g.to_string())
print('\nblock-bootstrap CI of slope_active (months 37-60) by profile:')
for p in BITS:
    v=T[T.profile==p].slope_active_37_60.values; ci=np.percentile([RNG.choice(v,len(v)).mean() for _ in range(2000)],[2.5,97.5]); print(p,round(v.mean(),4),ci.round(4))
b=load('base'); b['revenue_norm']=0.40*b.transactions
print('\nNormalized revenue (price 0.40 x transactions), mean by profile:'); print(b.groupby('profile').revenue_norm.mean().round(1).to_string())
