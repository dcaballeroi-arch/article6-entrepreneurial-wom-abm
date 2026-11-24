"""Compare two independent CLI processes, excluding nondeterministic manifest metadata."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from article6.m1 import file_sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    root = Path(__file__).resolve().parent
    runs = [args.output / 'process_a', args.output / 'process_b']
    commands = []
    for run in runs:
        command = [sys.executable, str(root / 'run_m4.py'), '--config', str(root / 'config/m4_baseline.json'),
                   '--profile', 'P8', '--replication', '1', '--months', '6', '--output', str(run.resolve())]
        completed = subprocess.run(command, text=True, capture_output=True, check=True)
        (args.output / (run.name + '_stdout.json')).write_text(completed.stdout, encoding='utf-8')
        commands.append(command)
    names = [{str(p.relative_to(run)) for p in run.rglob('*') if p.is_file() and p.name != 'manifest.json'} for run in runs]
    if names[0] != names[1]: raise AssertionError('Exported file sets differ')
    hashes = [{name: file_sha256(run / name) for name in sorted(names[0])} for run in runs]
    mismatches = [name for name in sorted(names[0]) if hashes[0][name] != hashes[1][name]]
    manifests = [json.loads((run / 'manifest.json').read_text()) for run in runs]
    report = {'commands': commands, 'scientific_files_compared': len(names[0]), 'mismatches': mismatches,
              'fingerprints_equal': manifests[0]['result_fingerprint'] == manifests[1]['result_fingerprint'],
              'excluded_fields': ['manifest.created_utc', 'manifest.duration_seconds'],
              'file_sha256': hashes[0], 'checker_sha256': file_sha256(Path(__file__))}
    (args.output / 'reproducibility.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for manifest in manifests:
        manifest.pop('created_utc'); manifest.pop('duration_seconds')
    if mismatches or manifests[0] != manifests[1]: raise AssertionError('CLI processes are not reproducible')
    print(json.dumps({k: report[k] for k in ['scientific_files_compared', 'mismatches', 'fingerprints_equal']}, indent=2))


if __name__ == '__main__':
    main()
