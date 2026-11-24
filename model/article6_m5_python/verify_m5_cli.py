"""Independent-process reproducibility for a small technical batch, not the pilot."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
from article6.m1 import file_sha256
from article6.m5_io import write_json, digest
from article6.m5_batch import BatchConfiguration
from tests.test_m5 import small_config


def compare_runs(left, right):
    a=json.loads((left/'manifest.json').read_text());b=json.loads((right/'manifest.json').read_text())
    if a['scientific_file_sha256']!=b['scientific_file_sha256']:
        raise AssertionError('Different scientific run contents')
    for name,checksum in a['scientific_file_sha256'].items():
        if file_sha256(left/name)!=checksum or file_sha256(right/name)!=checksum:
            raise AssertionError('Scientific checksum mismatch')
    return len(a['scientific_file_sha256'])


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    config=BatchConfiguration((small_config(n=20,horizon=15,name='cli_verification'),),profiles=('P1','P8'),replications=(1,2),months=15)
    write_json(args.output/'configuration.json',config.to_dict())
    script=Path(__file__).resolve().parent/'run_m5.py'
    runs=[args.output/'process_a',args.output/'process_b']
    for directory in runs:
        command=[sys.executable,str(script),'--config',str((args.output/'configuration.json').resolve()),'--output',str(directory.resolve())]
        result=subprocess.run(command,check=True,capture_output=True,text=True)
        (args.output/(directory.name+'_stdout.log')).write_text(result.stdout,encoding='utf-8')
    counts={}
    for left in sorted((runs[0]/'runs').iterdir()):
        counts[left.name]=compare_runs(left,runs[1]/'runs'/left.name)
    aggregates=['summary.csv','monthly.csv','cohorts.csv','window_summary.csv','secondary_windows.csv']
    for name in aggregates:
        if (runs[0]/name).read_bytes()!=(runs[1]/name).read_bytes():raise AssertionError(name)
    shared={str(p.relative_to(runs[0]/'initial_inputs')):file_sha256(p) for p in (runs[0]/'initial_inputs').rglob('*') if p.is_file()}
    for name,checksum in shared.items():
        if file_sha256(runs[1]/'initial_inputs'/name)!=checksum:raise AssertionError(name)
    before={str(p.relative_to(runs[0]/'runs')):file_sha256(p) for p in (runs[0]/'runs').rglob('*') if p.is_file()}
    subprocess.run([sys.executable,str(script),'--config',str((args.output/'configuration.json').resolve()),
                    '--output',str(runs[0].resolve()),'--resume'],check=True,capture_output=True,text=True)
    preserved=all(file_sha256(runs[0]/'runs'/name)==checksum for name,checksum in before.items())
    if not preserved:raise AssertionError('Resume changed completed evidence')
    report={'independent_processes':2,'runs_per_process':4,'scientific_files_per_run':counts,
            'scientific_files_compared':sum(counts.values()),'aggregate_tables_compared':len(aggregates),
            'shared_files_compared':len(shared),'all_identical':True,'resume_preserved_completed_files':preserved,
            'excluded_nondeterministic_files':['runs.csv','manifest.json','batch_manifest.json'],
            'note':'Runs and manifests contain timestamps/durations; their scientific checksums are verified.',
            'checker_sha256':file_sha256(Path(__file__))}
    write_json(args.output/'reproducibility.json',report);print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
