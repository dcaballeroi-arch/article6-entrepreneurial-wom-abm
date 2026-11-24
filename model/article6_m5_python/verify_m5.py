"""Full regression, observer verification, native batch and horizon evidence for M5."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import unittest
from article6.m1 import initialize, file_sha256
from article6.m4 import run_simulation
from article6.m5_io import write_json, write_csv, runtime_versions, source_hashes, digest
from article6.m5_metrics import derive_indicators, VERSION
from article6.m5_batch import BatchConfiguration, run_batch
from build_m5_configs import designs, scenario
from verify import RecordingResult


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    args.output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    suite = unittest.defaultTestLoader.discover('tests', pattern='test_*.py', top_level_dir='.')
    with (args.output / 'tests.log').open('w', encoding='utf-8') as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2, resultclass=RecordingResult).run(suite)
    records = list(result.records.values())
    summary = {'model_version': VERSION, 'scope': 'M1-M5 verification; experimental pilot not executed',
               'tests': result.testsRun, 'passed': sum(r['status'] == 'passed' for r in records),
               'failed': len(result.failures) + len(result.errors), 'skipped': len(result.skipped),
               'test_duration_seconds': time.monotonic() - start, 'results': records,
               'created_utc': datetime.now(timezone.utc).isoformat(), **runtime_versions(),
               'source_sha256': {**source_hashes(), **{str(p.relative_to(root)): file_sha256(p)
                   for p in [*sorted((root/'tests').glob('*.py')),root/'verify_m5.py',root/'build_m5_configs.py',root/'verify_m5_cli.py']}},
               'specification_sha256': file_sha256(root/'docs/Article_6_Especificacion_minima_v0.1.md'),
               'config_sha256': {p.name:file_sha256(p) for p in sorted((root/'config').glob('m5_*.json'))}}
    for number in range(1,6):
        summary[f'M{number}_tests'] = sum(f'.test_m{number}.' in r['test'] for r in records)
    write_json(args.output/'verification_results.json',summary)
    write_csv(args.output/'verification_results.csv',['test','status','error'],records)
    if not result.wasSuccessful():
        raise SystemExit(1)
    old = json.loads((root/'docs/M4_RELEASE_CONTENTS_SHA256.json').read_text())
    unchanged = {name: file_sha256(root/name) == checksum for name,checksum in old.items()
                 if (name.startswith(('article6/','tests/')) and name.endswith('.py')
                     and name!='article6/__init__.py') or name=='docs/Article_6_Especificacion_minima_v0.1.md'}
    if not all(unchanged.values()):
        raise AssertionError('Historical behavioral modules or tests changed')
    summary['historical_files_unchanged'] = unchanged
    configs = designs()
    summary['planned_experiments'] = {}
    for name in ['pilot','main','complexity']:
        batch = BatchConfiguration.from_dict(configs['m5_'+name+'.json'])
        summary['planned_experiments'][name] = {'runs':len(tuple(batch.runs())), 'months':batch.months,'executed':False}
    print(json.dumps({'tests_passed':result.testsRun,'next':'native verification batch: 8 profiles x 15 months'}),flush=True)
    batch = BatchConfiguration.from_dict(configs['m5_verification.json'])
    manifest = run_batch(batch,args.output/'native_batch',progress=lambda r:print(json.dumps(r),flush=True))
    summary['native_verification_batch'] = {k:manifest[k] for k in ['completed_runs','paired_blocks_verified','full_traces_retained']}
    # An additional full-horizon observation check; not a second experimental replication.
    reference = scenario()
    phase = reference.model.service.commercial
    from dataclasses import replace
    env=initialize(replace(phase.m1,profile_id='P8'))
    results=run_simulation(env,60)
    metrics=derive_indicators(env,results,reference.indicators)
    summary['horizon_P8_r1'] = metrics['summary']
    summary['horizon_mechanistic_fingerprint'] = digest([asdict(r) for r in results])
    for name,rows in [('horizon_monthly',metrics['monthly']),('horizon_cohorts',metrics['cohorts']),
                      ('horizon_windows',metrics['window_summary']),('horizon_secondary_windows',metrics['secondary_windows'])]:
        write_csv(args.output/(name+'.csv'),rows[0],rows)
    checks = {'transactions_reconcile': metrics['summary']['transactions']==len(results[-1].state.core.transactions),
              'first_purchases_unique':metrics['summary']['first_purchases']==metrics['summary']['acquired_customers'],
              'cohort_partition':metrics['summary']['cohort_eligible_customers']+metrics['summary']['cohort_right_censored_customers']==metrics['summary']['acquired_customers'],
              'windows_partition_transactions':sum(w['transactions'] for w in metrics['window_summary'])==metrics['summary']['transactions'],
              'hours_bounded':all(m['spent_hours']<=40+1e-9 for m in metrics['monthly']),
              'month_48_followup_observed':metrics['cohorts'][47]['followup_observed'],
              'month_49_followup_censored':not metrics['cohorts'][48]['followup_observed']}
    if not all(checks.values()):raise AssertionError(checks)
    summary['horizon_checks']=checks
    summary['total_verification_seconds']=time.monotonic()-start
    write_json(args.output/'verification_results.json',summary)
    print(json.dumps({k:summary[k] for k in ['tests','passed','failed','skipped','test_duration_seconds','total_verification_seconds']},indent=2))


if __name__=='__main__':
    main()
