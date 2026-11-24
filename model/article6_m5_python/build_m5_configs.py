"""Write versioned designs without running the experiments. Reject overwrites."""
from dataclasses import replace
import json
from pathlib import Path
from article6.m5_io import RunConfiguration
from article6.m5_batch import BatchConfiguration


def scenario(complexity=.5):
    config = RunConfiguration()
    phase = config.model.service.commercial
    m1 = replace(phase.m1, parameters={**phase.m1.parameters, 'product-complexity': complexity})
    phase = replace(phase, m1=m1, scenario_id=f'reference_C{round(complexity * 100):03d}')
    return replace(config, model=replace(config.model, service=replace(config.model.service, commercial=phase)))


def designs():
    reference = scenario()
    return {
        'm5_reference.json': reference.to_dict(),
        'm5_verification.json': BatchConfiguration((reference,), months=15).to_dict(),
        'm5_pilot.json': BatchConfiguration((reference,), replications=tuple(range(1, 11)), months=60, purpose='pilot').to_dict(),
        'm5_main.json': BatchConfiguration((reference,), replications=tuple(range(1001, 1101)), months=60, purpose='main').to_dict(),
        'm5_complexity.json': BatchConfiguration(tuple(scenario(c) for c in [.2, .5, .8]),
                                               replications=tuple(range(1001, 1101)), months=60, purpose='complexity').to_dict(),
    }


def main():
    for name, config in designs().items():
        with (Path(__file__).resolve().parent / 'config' / name).open('x', encoding='utf-8') as handle:
            json.dump(config, handle, indent=2)
            handle.write('\n')


if __name__ == '__main__':
    main()
