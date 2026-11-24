import numpy as np, pandas as pd
from analysis import BITS
pd.set_option('display.width',200)
d=pd.read_csv('out/tx_base.csv'); d=d[d.first_purchase==True].copy()
sg=lambda p,i:2*BITS[p][i]-1
d['K']=d.profile.map(lambda p:sg(p,0)); d['S']=d.profile.map(lambda p:sg(p,1)); d['V']=d.profile.map(lambda p:sg(p,2))
for a,b in [('K','S'),('K','V'),('S','V')]: d[a+b]=d[a]*d[b]
d['KSV']=d.K*d.S*d.V
terms=['K','S','V','KS','KV','SV','KSV']
def fit(df,adj):
    X=df[terms+(['true_fit','need'] if adj else [])].values; X=np.column_stack([np.ones(len(X)),X]); y=df.initial_satisfaction.values
    beta=np.linalg.lstsq(X,y,rcond=None)[0]; return beta[1:8]*np.array([2,2,2,4,4,4,8])   # high-low contrasts
rng=np.random.default_rng(410001); reps=sorted(d.rep.unique()); groups={r:d[d.rep==r] for r in reps}
def boot(adj,B=500):
    out=[]
    for _ in range(B):
        pick=rng.choice(reps,len(reps)); out.append(fit(pd.concat([groups[r] for r in pick]),adj))
    return np.percentile(np.array(out),[2.5,97.5],axis=0)
rows=[]
for adj in (False,True):
    est=fit(d,adj); ci=boot(adj)
    for i,t in enumerate(terms): rows.append(('adjusted for true fit & need' if adj else 'unadjusted',t,est[i],ci[0,i],ci[1,i]))
T=pd.DataFrame(rows,columns=['model','term','contrast','ci_lo','ci_hi']).round(4)
T.to_csv('tables/satisfaction_selection_adjusted.csv',index=False)
print(T.pivot(index='term',columns='model',values='contrast').loc[terms].round(4).to_string())
print('\nMean true fit of customers acquired (first purchase), by profile:'); print(d.groupby('profile').true_fit.mean().round(3).to_string())
d['fit_band']=pd.cut(d.true_fit,[-0.01,0.33,0.67,1.01],labels=['low','mid','high'])
S=d.groupby(['profile','fit_band'],observed=True).initial_satisfaction.mean().unstack().round(3); S['share_low_fit_%']=(100*d.groupby('profile').apply(lambda x:(x.fit_band=='low').mean())).round(1)
S.to_csv('tables/satisfaction_by_fit_band.csv'); print('\nInitial satisfaction by true-fit band:'); print(S.to_string())
