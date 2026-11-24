"""Run integrated M1–M4; this single-run command does not execute the experimental pilot."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import time
from article6.m1 import initialize
from article6.m4 import run_simulation
from article6.m4_io import ModelConfiguration, export_simulation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--profile', choices=[f'P{i}' for i in range(1, 9)])
    parser.add_argument('--replication', type=int)
    parser.add_argument('--months', type=int, default=3)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    config = ModelConfiguration.from_dict(json.loads(args.config.read_text(encoding='utf-8'))) if args.config else ModelConfiguration()
    m1 = config.service.commercial.m1
    if args.profile:
        m1 = replace(m1, profile_id=args.profile)
    if args.replication is not None:
        m1 = replace(m1, replication_id=args.replication)
    config = replace(config, service=replace(config.service, commercial=replace(config.service.commercial, m1=m1)))
    start = time.monotonic()
    env = initialize(m1)
    results = run_simulation(env, args.months, config.service.commercial.rules, config.service.service, config.social)
    export_simulation(env, config, results, args.output, time.monotonic() - start)
    print(json.dumps({'output': str(args.output.resolve()), 'status': 'M4_complete', 'months': len(results),
                      'transactions': len(results[-1].state.core.transactions),
                      'wom_messages': sum(len(r.wom_events) for r in results),
                      'last_month': results[-1].summary}, indent=2))


if __name__ == '__main__':
    main()
