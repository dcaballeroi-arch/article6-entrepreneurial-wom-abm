"""Run an isolated M1–M3 diagnostic. Social inputs remain fixed until M4 is implemented."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import time
from article6.m1 import initialize
from article6.m3 import run_diagnostic
from article6.m3_io import ServiceConfiguration, export_diagnostic


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--profile', choices=[f'P{i}' for i in range(1, 9)])
    parser.add_argument('--replication', type=int)
    parser.add_argument('--months', type=int, default=2)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    config = ServiceConfiguration.from_dict(json.loads(args.config.read_text(encoding='utf-8'))) if args.config else ServiceConfiguration()
    m1 = config.commercial.m1
    if args.profile:
        m1 = replace(m1, profile_id=args.profile)
    if args.replication is not None:
        m1 = replace(m1, replication_id=args.replication)
    config = replace(config, commercial=replace(config.commercial, m1=m1))
    start = time.monotonic()
    env = initialize(m1)
    results = run_diagnostic(env, args.months, config.commercial.rules, config.service)
    export_diagnostic(env, config, results, args.output, time.monotonic() - start)
    print(json.dumps({'output': str(args.output.resolve()), 'status': 'M3_complete_M4_not_run',
                      'months': len(results), 'transactions': len(results[-1].state.transactions),
                      'service_opportunities': sum(len(r.service_events) for r in results),
                      'last_month': results[-1].summary}, indent=2))


if __name__ == '__main__':
    main()
