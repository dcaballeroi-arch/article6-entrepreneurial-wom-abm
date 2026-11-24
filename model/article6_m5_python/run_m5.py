"""Execute an M1–M5 batch, or inspect its design without simulating."""
import argparse
import json
from pathlib import Path
from article6.m5_batch import BatchConfiguration, run_batch
from article6.m5_io import run_identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--reuse-from', type=Path, help='Reuse exact verified runs, e.g. main within complexity')
    parser.add_argument('--plan-only', action='store_true')
    args = parser.parse_args()
    batch = BatchConfiguration.from_dict(json.loads(args.config.read_text(encoding='utf-8')))
    if args.plan_only:
        runs = list(batch.runs())
        print(json.dumps({'purpose': batch.purpose, 'planned_runs': len(runs), 'months_per_run': batch.months,
                          'replications': list(batch.replications), 'profiles': list(batch.profiles),
                          'first_run': run_identity(runs[0]), 'last_run': run_identity(runs[-1]),
                          'simulation_executed': False}, indent=2))
        return
    if args.output is None:
        parser.error('--output is required unless --plan-only is selected')
    result = run_batch(batch, args.output, resume=args.resume, reuse_completed_from=args.reuse_from,
                       progress=lambda row: print(json.dumps(row), flush=True))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
