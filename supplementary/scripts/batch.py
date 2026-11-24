import sys, os, gzip, json, csv, time
from lib import *
FIELDS=['transactions','first_purchases','repurchases','acquired_customers','acquisitions_by_referral','active_customers',
 'aware_customers','value_sum','mean_realized_value','mean_gap','mean_initial_satisfaction','mean_current_satisfaction_active',
 'low_fit_sales_share','large_gap_share','positive_gap_share','reputation_at_close','wom_positive','wom_negative','wom_net',
 'conversations','attempts','diagnoses','refusals','offers','service_errors','recovery_attempts','recovery_successes',
 'followups_completed','spent_hours','capacity_utilization','blocked_contact_events','low_fit_sales','high_fit_sales','intermediate_fit_sales',
 'w1_12_transactions','w13_36_transactions','w37_60_transactions','w1_12_value_sum','w37_60_value_sum',
 'w1_12_active_customers','w13_36_active_customers','w37_60_active_customers','w37_60_reputation_at_close','w1_12_reputation_at_close',
 'w37_60_wom_net','decline_observed','growth_observed']
SCEN={
 'base':{}, 'wom_off':{'social':{'wom_enabled':False}},
 'wom_off_rep_off':{'social':{'wom_enabled':False},'rules':{'conversation_reputation':0.,'purchase_reputation':0.}},
 'no_inflation':{'rules':{'promise_inflation_eta':0.}},
 'no_recovery_K':{'service':{'recovery_knowledge_coefficient':0.,'recovery_improvement_coefficient':0.}},
 'no_followup_V':{'service':{'followup_values_coefficient':0.}},
 'K_off_delivery':{'m1':{'product-complexity':0.}},
 'K_off_diagnosis':{'rules':{'diagnosis_scale':0.}},
 'K_off_message':{'rules':{'message_knowledge_weight':0.,'message_skills_weight':1.}},
}
def main(name, nblocks, outdir='out'):
    os.makedirs(outdir, exist_ok=True)
    path=f'{outdir}/{name}.csv'; mpath=f'{outdir}/{name}_monthly.jsonl.gz'
    done=set()
    if os.path.exists(path):
        for r in csv.DictReader(open(path)): done.add((r['profile'],int(r['rep'])))
    new=not os.path.exists(path)
    f=open(path,'a',newline=''); w=csv.DictWriter(f,fieldnames=['scenario','profile','rep']+FIELDS)
    if new: w.writeheader()
    mf=gzip.open(mpath,'at')
    t=time.time(); n=0
    for rep in range(1001,1001+nblocks):
        for p in PROFILE_BITS:
            if (p,rep) in done: continue
            env,res,met=run(p,rep,**SCEN[name]); s=met['summary']
            w.writerow({'scenario':name,'profile':p,'rep':rep,**{k:s.get(k) for k in FIELDS}})
            mo=met['monthly']
            mf.write(json.dumps({'s':name,'p':p,'r':rep,'active':[m['active_customers'] for m in mo],
                'rep_':[round(m['reputation_at_close'],5) for m in mo],'tx':[m['transactions'] for m in mo],
                'wom':[m.get('wom_net') for m in mo],'ref':[m.get('acquisitions_by_referral') for m in mo]})+'\n')
            n+=1
        f.flush(); mf.flush()
        print(name,rep,round(time.time()-t),flush=True)
    f.close(); mf.close()
if __name__=='__main__':
    for spec in sys.argv[1:]:
        name,nb=spec.split(':'); main(name,int(nb))
