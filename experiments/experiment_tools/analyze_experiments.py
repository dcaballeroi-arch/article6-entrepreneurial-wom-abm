"""Read and audit completed archives, then estimate paired simulation contrasts."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile
import numpy as np
import pandas as pd
from run_experiments import configurations, run_identity, digest, file_sha256, PROFILE_BITS, write_json

PRIMARY = ['w1_12_transactions','acquired_customers','active_customers','value_sum',
           'mean_initial_satisfaction','reputation_at_close','wom_net']
METRICS = PRIMARY + ['transactions','wom_positive','wom_negative','acquisitions_by_referral','new_referrals',
    'aware_customers','mean_realized_value','mean_gap','low_fit_sales_share','large_gap_share',
    'capacity_utilization','months_with_capacity_blocks','cohort_activity_share_weighted',
    'recovery_attempts','recovery_successes','followups_completed','followups_omitted_expired',
    'followups_blocked_expired','pending_followups']
TABLES = ['summary','monthly','window_summary','cohorts','thresholds']
TERMS = [('K',(0,)),('S',(1,)),('V',(2,)),('KS',(0,1)),('KV',(0,2)),('SV',(1,2)),('KSV',(0,1,2))]


def stats(values, draws):
    a = np.asarray(values, dtype=float)
    assert a.ndim==1 and len(a)==draws.shape[1] and np.isfinite(a).all()
    boot = a[draws].mean(axis=1)
    lo,hi=np.quantile(boot,[.025,.975])
    sd=a.std(ddof=1)
    return {'n_blocks':len(a),'mean':a.mean(),'median':np.median(a),'sd':sd,
            'mcse':sd/np.sqrt(len(a)),'ci95_low':lo,'ci95_high':hi,'minimum':a.min(),'maximum':a.max()}


def wilson(k,n):
    z=1.959963984540054
    p=k/n; d=1+z*z/n
    mid=(p+z*z/(2*n))/d
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0,mid-half), min(1,mid+half)


def frames(root):
    design=json.loads((root/'design.json').read_text())
    batch=json.loads((root/'batch_manifest.json').read_text())
    assert batch['status']=='completed' and batch['completed_runs']==design['planned_runs']
    reps=design['replications']; stage=design['stage']
    configs=[c for r in reps for c in configurations(stage,r)]
    assert len(configs)==design['planned_runs']
    repair=json.loads((root/'repair_manifest.json').read_text()) if (root/'repair_manifest.json').exists() else None
    repaired={}
    if repair:
        assert repair['status']=='completed'
        assert repair['original_runner_sha256']==design['runner_sha256']
        assert repair['model_code_sha256']==design['model_code_sha256']
        repaired={r['run_id']:r for r in repair['records']}
        assert set(repaired)=={run_identity(c)['run_id'] for rep in repair['repeated_blocks'] for c in configurations(stage,rep)}
    expected={run_identity(c)['run_id'] for c in configs}
    assert {p.stem for p in (root/'runs').glob('*.zip')}==expected
    assert {p.stem for p in (root/'receipts').glob('*.json')}==expected
    tables={t:[] for t in TABLES}; checks=[]; byrep={}; full=0
    for c in configs:
        ident=run_identity(c); name=ident['run_id']; p=root/'runs'/(name+'.zip')
        receipt=json.loads((root/'receipts'/(name+'.json')).read_text())
        assert file_sha256(p)==receipt['zip_sha256']
        assert receipt['configuration_sha256']==digest(c.to_dict())
        expected_runner=repair['replacement_runner_sha256'] if name in repaired else design['runner_sha256']
        assert receipt['runner_sha256']==expected_runner
        if name in repaired:
            assert receipt['zip_sha256']==repaired[name]['new_zip_sha256']
        assert receipt['code_sha256']==design['model_code_sha256']
        assert receipt['audit']['status']=='passed'
        rep=ident['replication_id']
        if rep in byrep:
            assert receipt['input_fingerprints']==byrep[rep]
        else:
            byrep[rep]=receipt['input_fingerprints']
        full+=receipt['full_traces']
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            mf=json.loads(z.read(name+'/manifest.json'))
            assert set(z.namelist())=={name+'/'+f for f in [*mf['file_sha256'],'manifest.json']}
            assert json.loads(z.read(name+'/configuration.json'))==c.to_dict()
            assert mf['scientific_fingerprint']==digest(mf['scientific_file_sha256'])
            for f,h in mf['file_sha256'].items():
                assert hashlib.sha256(z.read(name+'/'+f)).hexdigest()==h,(name,f)
            record=list(csv.DictReader(io.StringIO(z.read(name+'/runs.csv').decode())))[0]
            assert record['scientific_fingerprint']==mf['scientific_fingerprint']
            assert record['execution_mode']==mf['execution_mode']
            for t in TABLES:
                df=pd.read_csv(io.BytesIO(z.read(name+'/'+t+'.csv')))
                if t=='summary':
                    df['months_with_capacity_blocks']=receipt['audit']['months_with_capacity_blocks']
                tables[t].append(df)
            tx=pd.read_csv(io.BytesIO(z.read(name+'/transactions.csv')))
            sm=tables['summary'][-1].iloc[0]; mm=tables['monthly'][-1]
            assert len(tx)==sm.transactions==receipt['audit']['transactions']
            assert mm.month.tolist()==list(range(1,61)) and mm.transactions.sum()==len(tx)
            assert not tx.duplicated(['customer_id','month']).any()
            assert tx.first_purchase.sum()==sm.acquired_customers
            assert math.isclose(tx.realized_value.sum(),sm.value_sum,abs_tol=1e-9)
            assert (mm.spent_hours<=c.model.service.commercial.m1.parameters['monthly-hours']+1e-9).all()
        checks.append({'run_id':name,'zip_sha256':receipt['zip_sha256'],'status':'passed'})
    assert len({digest(v) for v in byrep.values()})==len(reps)
    for rep in reps:
        inp=root/'initial_inputs'/f'r{rep}'
        mf=json.loads((inp/'input_manifest.json').read_text())
        assert mf['fingerprints']==byrep[rep]
        for f,h in mf['file_sha256'].items():
            assert file_sha256(inp/f)==h
    return {k:pd.concat(v,ignore_index=True) for k,v in tables.items()}, {
        'status':'passed','stage':stage,'runs':len(checks),'independent_paired_blocks':len(reps),
        'full_trace_runs':full,'monthly_closes':len(checks)*60,'all_archives_crc_sha256_and_readback_checked':True,
        'all_initial_input_files_checked':True,
        'export_repair':None if repair is None else {k:repair[k] for k in ['repeated_blocks','repeated_runs',
            'original_corrupt_runs','scientific_byte_equal_intact_runs','replacement_runner_version','finished_utc']},
        'checks':checks},design


def analyze(root):
    out=root/'analysis'
    out.mkdir(exist_ok=True)
    tables,audit,design=frames(root)
    for key,df in tables.items():
        df.to_csv(out/(key+'.csv'),index=False)
    data=tables['summary']; reps=design['replications']
    draws=np.random.default_rng(410001).integers(0,len(reps),size=(2000,len(reps)))
    profiles=list(PROFILE_BITS); scenarios=list(dict.fromkeys(data.scenario_id))
    arrays={}
    estimates=[]; pooled=[]; factorial=[]; rawfactor=[]
    for scenario in scenarios:
        sub=data[data.scenario_id==scenario]
        arrays[scenario]={}
        for metric in METRICS:
            a=sub.pivot(index='replication_id',columns='profile_id',values=metric).loc[reps,profiles].to_numpy(float)
            assert np.isfinite(a).all(),(scenario,metric)
            arrays[scenario][metric]=a
            for j,profile in enumerate(profiles):
                estimates.append({'scenario_id':scenario,'profile_id':profile,'metric':metric,
                                  'primary':metric in PRIMARY,**stats(a[:,j],draws)})
            pooled.append({'scenario_id':scenario,'metric':metric,**stats(a.mean(axis=1),draws)})
            for term,indices in TERMS:
                weights=np.array([np.prod([2*PROFILE_BITS[p][i]-1 for i in indices]) for p in profiles])
                beta=(a*weights).sum(axis=1)/8
                mult=2**len(indices)
                for scale,values in [('beta',beta),('factorial_contrast',beta*mult)]:
                    factorial.append({'scenario_id':scenario,'metric':metric,'term':term,'scale':scale,
                        'contrast_multiplier':mult,'primary':metric in PRIMARY,**stats(values,draws)})
                rawfactor.extend({'scenario_id':scenario,'metric':metric,'term':term,'replication_id':rep,
                                  'beta':b,'factorial_contrast':b*mult} for rep,b in zip(reps,beta))
    pd.DataFrame(estimates).to_csv(out/'profile_estimates.csv',index=False)
    pd.DataFrame(pooled).to_csv(out/'equal_profile_block_means.csv',index=False)
    pd.DataFrame(factorial).to_csv(out/'factorial_contrasts.csv',index=False)
    pd.DataFrame(rawfactor).to_csv(out/'factorial_by_block.csv',index=False)
    differences=[]
    for scenario in scenarios:
        for metric in METRICS:
            a=arrays[scenario][metric]
            # Every profile versus P1 and P8 versus every other profile: paired, descriptive.
            for j,k in [(j,0) for j in range(1,8)]+[(7,k) for k in range(1,7)]:
                differences.append({'scenario_id':scenario,'contrast':profiles[j]+' - '+profiles[k],
                    'metric':metric,**stats(a[:,j]-a[:,k],draws)})
    pd.DataFrame(differences).to_csv(out/'profile_paired_differences.csv',index=False)
    if design['stage']=='sensitivity':
        contrasts=[]
        specs=[(s+' - T40_F30',{s:1,'T40_F30':-1}) for s in scenarios if s!='T40_F30']
        specs += [(f'fatigue_off_minus_on_T{h}',{f'T{h}_F00':1,f'T{h}_F30':-1}) for h in [20,40,80]]
        specs += [(f'fatigue_x_time_T{h}_minus_T40',
                   {f'T{h}_F00':1,f'T{h}_F30':-1,'T40_F00':-1,'T40_F30':1}) for h in [20,80]]
        for label,weights in specs:
            for metric in METRICS:
                delta=sum(w*arrays[s][metric] for s,w in weights.items())
                for j,p in enumerate(profiles):
                    contrasts.append({'contrast':label,'profile_id':p,'metric':metric,**stats(delta[:,j],draws)})
                contrasts.append({'contrast':label,'profile_id':'equal_profile_mean','metric':metric,**stats(delta.mean(axis=1),draws)})
        pd.DataFrame(contrasts).to_csv(out/'scenario_paired_differences.csv',index=False)
    threshold_rows=[]
    for key,g in tables['thresholds'].groupby(['scenario_id','profile_id','rule','kind'],sort=False):
        g=g.set_index('replication_id').loc[reps]
        v=g.observed.to_numpy(float); k=int(v.sum()); n=len(v); lo,hi=wilson(k,n)
        threshold_rows.append(dict(zip(['scenario_id','profile_id','rule','kind'],key))|{
            'events':k,'wilson95_low':lo,'wilson95_high':hi,**stats(v,draws),
            **{c:int(g[c].sum()) if g[c].notna().any() else None for c in ['candidate_windows','qualifying_windows',
               'reputation_condition','satisfaction_condition','activity_condition','wom_condition','referral_condition']}})
    pd.DataFrame(threshold_rows).to_csv(out/'threshold_estimates.csv',index=False)
    rank=pd.DataFrame(estimates)
    rank=rank[rank.metric.isin(PRIMARY)].copy()
    rank['rank_mean_descending']=rank.groupby(['scenario_id','metric'])['mean'].rank(ascending=False,method='min')
    rank[['scenario_id','profile_id','metric','mean','rank_mean_descending']].to_csv(out/'descriptive_rankings.csv',index=False)
    # These trajectory summaries treat whole runs as replicates; no customer/month pseudoreplication.
    trajectory=[]
    monthly=tables['monthly']
    for key,g in monthly.groupby(['scenario_id','profile_id','month'],sort=False):
        for metric in ['transactions','active_customers','acquired_customers','reputation_at_close','wom_net']:
            vals=g[metric].to_numpy(float)
            trajectory.append(dict(zip(['scenario_id','profile_id','month'],key))|{
                'metric':metric,'n_blocks':len(vals),'mean':vals.mean(),'mcse':vals.std(ddof=1)/math.sqrt(len(vals))})
    pd.DataFrame(trajectory).to_csv(out/'monthly_profile_trajectories.csv',index=False)
    audit['transactions']=int(data.transactions.sum())
    audit['pending_followups_month61']=int(data.pending_followups.sum())
    audit['months_with_capacity_blocks']=int(data.months_with_capacity_blocks.sum())
    audit['growth_runs_reference_rule']=int(data.growth_observed.sum())
    audit['decline_runs_reference_rule']=int(data.decline_observed.sum())
    audit['monthly_reputation_range']=[float(monthly.reputation_at_close.min()),float(monthly.reputation_at_close.max())]
    audit['analysis']={'bootstrap_replicates':2000,'bootstrap_seed':410001,'sampling_unit':'whole paired block',
        'interval':'percentile 95%, descriptive, no multiplicity correction','metrics':METRICS,
        'script_sha256':file_sha256(Path(__file__)),'numpy':np.__version__,'pandas':pd.__version__}
    write_json(out/'audit.json',audit)
    write_json(out/'analysis_file_sha256.json',{p.name:file_sha256(p) for p in sorted(out.iterdir()) if p.name!='analysis_file_sha256.json'})
    print(json.dumps({k:v for k,v in audit.items() if k not in {'checks','analysis'}},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    args=parser.parse_args()
    analyze(args.root)
