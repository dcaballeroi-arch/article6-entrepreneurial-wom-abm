"""Execute M1 and the first M2 commercial phase, without closing the month."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import time

from article6.m1 import initialize
from article6.m2 import initial_context, run_commercial_phase
from article6.m2_io import PhaseConfiguration, export_phase


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--profile', choices=[f'P{i}' for i in range(1, 9)])
    parser.add_argument('--replication', type=int)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    configuration = (PhaseConfiguration.from_dict(json.loads(args.config.read_text(encoding='utf-8')))
                     if args.config else PhaseConfiguration())
    m1 = configuration.m1
    if args.profile:
        m1 = replace(m1, profile_id=args.profile)
    if args.replication is not None:
        m1 = replace(m1, replication_id=args.replication)
    configuration = replace(configuration, m1=m1)
    started = time.monotonic()
    env = initialize(m1)
    context = initial_context(env)
    result = run_commercial_phase(env, configuration.rules, context)
    export_phase(env, configuration, result, args.output, time.monotonic() - started, context)
    print(json.dumps({'output': str(args.output.resolve()), **result.summary()}, indent=2))


if __name__ == '__main__':
    main()
