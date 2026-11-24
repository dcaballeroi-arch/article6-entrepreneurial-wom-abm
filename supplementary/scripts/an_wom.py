from analysis import *
pd.set_option('display.width',220); pd.set_option('display.max_columns',30)
b=load('base'); w=load('wom_off')
assert len(b)==800 and len(w)==800
cols=['acquired_customers','acquisitions_by_referral','aware_customers','transactions','active_customers','value_sum','reputation_at_close','w1_12_transactions']
print('== Means: WOM on vs WOM off (100 paired blocks) ==')
rows=[]
for p in BITS:
    for c in ['acquired_customers','active_customers','value_sum','transactions']:
        X=b[b.profile==p].set_index('rep')[c]; Y=w[w.profile==p].set_index('rep')[c]; D=(X-Y).loc[X.index].values
        lo,hi=boot(lambda a:a.mean(),D.reshape(-1,1)[:,0:1].ravel().reshape(-1,1)) if False else np.percentile([RNG.choice(D,len(D)).mean() for _ in range(2000)],[2.5,97.5])
        rows.append((p,c,X.mean(),Y.mean(),D.mean(),lo,hi,100*D.mean()/Y.mean()))
t=pd.DataFrame(rows,columns=['profile','outcome','wom_on','wom_off','diff','lo','hi','pct_of_off']).round(2)
for c in ['acquired_customers','active_customers','value_sum','transactions']:
    print('\n',c); print(t[t.outcome==c].drop(columns='outcome').to_string(index=False))
print('\nShare of acquired customers coming via referral (WOM on):')
g=b.groupby('profile')[['acquisitions_by_referral','acquired_customers','aware_customers']].mean()
g['referral_share_%']=100*g.acquisitions_by_referral/g.acquired_customers; g['aware_%_of_500']=100*g.aware_customers/500
print(g.round(1).to_string())
print('\n== Factorial contrasts, WOM on vs off ==')
for c in ['active_customers','value_sum','reputation_at_close']:
    A=contrast_table(b,c); B=contrast_table(w,c)
    m=A[['term','contrast','ci_lo','ci_hi']].merge(B[['term','contrast','ci_lo','ci_hi']],on='term',suffixes=('_on','_off')).round(2)
    print('\n',c); print(m.to_string(index=False))
