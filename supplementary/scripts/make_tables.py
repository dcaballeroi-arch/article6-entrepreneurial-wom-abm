from analysis import *
from salvage import read_monthly
import gzip, json
T='tables/'
b=load('base'); w=load('wom_off'); r=load('wom_off_rep_off')
# T1 WOM counterfactual by profile (100 blocks)
rows=[]
for p in BITS:
    X=b[b.profile==p].set_index('rep'); Y=w[w.profile==p].set_index('rep').loc[X.index]
    row={'profile':p}
    for c in ['acquired_customers','active_customers','value_sum','transactions']:
        D=(X[c]-Y[c]).values; ci=np.percentile([RNG.choice(D,len(D)).mean() for _ in range(2000)],[2.5,97.5])
        row.update({c+'_wom_on':X[c].mean(),c+'_wom_off':Y[c].mean(),c+'_diff':D.mean(),c+'_lo':ci[0],c+'_hi':ci[1]})
    row['referral_acq']=X.acquisitions_by_referral.mean(); row['referral_share_pct']=100*X.acquisitions_by_referral.mean()/X.acquired_customers.mean(); row['aware_pct_of_500']=100*X.aware_customers.mean()/500
    rows.append(row)
pd.DataFrame(rows).round(3).to_csv(T+'wom_counterfactual_by_profile.csv',index=False)
# T2 contrasts: base vs WOM off vs both off
out=[]
for c in ['active_customers','value_sum']:
    A=contrast_table(b,c,1000).set_index('term'); B=contrast_table(w,c,1000).set_index('term')
    blocks=set(r.rep.unique()); C=contrast_table(r,c,1000).set_index('term')
    for t in A.index: out.append((c,t,A.contrast[t],A.ci_lo[t],A.ci_hi[t],B.contrast[t],B.ci_lo[t],B.ci_hi[t],C.contrast[t],C.ci_lo[t],C.ci_hi[t]))
pd.DataFrame(out,columns=['outcome','term','base','base_lo','base_hi','wom_off','wom_off_lo','wom_off_hi','both_off','both_off_lo','both_off_hi']).round(3).to_csv(T+'contrasts_wom_feedback.csv',index=False)
# T3 ablation summary
rows=[]
for n in ['no_inflation','no_recovery_K','no_followup_V','K_off_delivery','K_off_diagnosis','K_off_message']:
    s=load(n); bl=set(s.rep.unique()); bb=b[b.rep.isin(bl)]
    for c in ['active_customers','value_sum','wom_net']:
        A=contrast_table(bb,c,1000).set_index('term'); B=contrast_table(s,c,1000).set_index('term')
        for t in A.index: rows.append((n,c,t,A.contrast[t],B.contrast[t],B.ci_lo[t],B.ci_hi[t],len(bl)))
pd.DataFrame(rows,columns=['ablation','outcome','term','base','ablated','abl_lo','abl_hi','blocks']).round(3).to_csv(T+'ablation_contrasts.csv',index=False)
# T7 continuous trajectory
rec=read_monthly('out/base_monthly.jsonl.gz'); from lib import run, PROFILE_BITS
rows=[]
for p in BITS:
    for rep in range(1001,1101):
        if (p,rep) not in rec:
            mo=run(p,rep)[2]['monthly']; rec[(p,rep)]={'active':[m['active_customers'] for m in mo],'rep_':[m['reputation_at_close'] for m in mo]}
        a=np.array(rec[(p,rep)]['active'],float); rp=np.array(rec[(p,rep)]['rep_'],float); x=np.arange(37,61)
        rows.append((p,rep,np.polyfit(x,a[36:60],1)[0],np.polyfit(x,rp[36:60],1)[0],a[59]-a[35],rp.min()))
Tj=pd.DataFrame(rows,columns=['profile','rep','slope_active_37_60','slope_rep_37_60','d_active_36_60','min_reputation'])
g=[]
for p in BITS:
    v=Tj[Tj.profile==p]; s=v.slope_active_37_60.values; ci=np.percentile([RNG.choice(s,len(s)).mean() for _ in range(2000)],[2.5,97.5]); s2=v.slope_rep_37_60.values; ci2=np.percentile([RNG.choice(s2,len(s2)).mean() for _ in range(2000)],[2.5,97.5])
    g.append((p,s.mean(),ci[0],ci[1],1000*s2.mean(),1000*ci2[0],1000*ci2[1],v.d_active_36_60.mean(),v.min_reputation.min()))
pd.DataFrame(g,columns=['profile','slope_active_per_month','lo','hi','slope_rep_x1000','rep_lo','rep_hi','delta_active_m36_m60','min_reputation_any_run']).round(4).to_csv(T+'trajectory_continuous.csv',index=False)
bb=b.copy(); bb['revenue_norm']=0.40*bb.transactions
bb.groupby('profile')[['w1_12_transactions','transactions','revenue_norm','value_sum','active_customers','wom_net','reputation_at_close','mean_initial_satisfaction']].mean().round(3).to_csv(T+'profile_means_base.csv')
print('tables done'); 
