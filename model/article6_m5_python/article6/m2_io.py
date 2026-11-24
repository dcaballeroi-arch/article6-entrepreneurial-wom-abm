"""Versioned configuration and auditable exports for the open M2 monthly phase."""
from dataclasses import dataclass, field, asdict, fields
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import platform
import re
import numpy as np
import networkx as nx

from .m1 import Config, export_environment, file_sha256, _csv_value
from .m2 import Interaction, PurchaseIntent, CustomerContext, TimeEvent, Reservation
from .m2_rules import Rules, VERSION


@dataclass(frozen=True)
class PhaseConfiguration:
    m1: Config = field(default_factory=Config)
    rules: Rules = field(default_factory=Rules)
    scenario_id: str = 'baseline_M2'

    def __post_init__(self):
        if not isinstance(self.scenario_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', self.scenario_id):
            raise ValueError('scenario_id must use 1–80 letters, digits, underscores or hyphens')

    def to_dict(self):
        return {'schema_version': 'article6.m2.python/1', 'model_version': VERSION,
                'specification_version': '0.1', 'scenario_id': self.scenario_id,
                'm1': self.m1.to_dict(), 'm2_parameters': self.rules.catalog()}

    @classmethod
    def from_dict(cls, data):
        expected = {'schema_version', 'model_version', 'specification_version',
                    'scenario_id', 'm1', 'm2_parameters'}
        if set(data) != expected or data['schema_version'] != 'article6.m2.python/1':
            raise ValueError('Invalid M2 configuration schema')
        if data['model_version'] != VERSION or data['specification_version'] != '0.1':
            raise ValueError('Unsupported model or specification version')
        rules = Rules({name: item['value'] for name, item in data['m2_parameters'].items()})
        if data['m2_parameters'] != rules.catalog():
            raise ValueError('M2 parameter metadata differs from documented schema')
        return cls(Config.from_dict(data['m1']), rules, data['scenario_id'])


def result_fingerprint(result):
    payload = json.dumps(asdict(result), sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def export_phase(env, configuration, result, directory, duration_seconds=None, context=None):
    if env.config.to_dict() != configuration.m1.to_dict():
        raise ValueError('Export configuration differs from the environment')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    run_id = f'{configuration.scenario_id}_{env.config.profile_id}_r{env.config.replication_id}_m{result.month}'
    prefix = {'run_id': run_id, 'scenario_id': configuration.scenario_id,
              'profile_id': env.config.profile_id, 'replication_id': env.config.replication_id,
              'model_version': VERSION, 'month': result.month}

    def write_table(name, columns, rows):
        header = list(dict.fromkeys([*prefix, *columns]))
        with (directory / name).open('x', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=header, lineterminator='\n')
            writer.writeheader()
            for row in rows:
                writer.writerow({key: _csv_value(value) for key, value in {**prefix, **row}.items()})

    for name, cls, rows in [
        ('interactions.csv', Interaction, result.interactions),
        ('purchase_intents.csv', PurchaseIntent, result.purchase_intents),
        ('customers_after_contacts.csv', CustomerContext, result.customers_after_contacts),
        ('time_events.csv', TimeEvent, result.time_events),
        ('delivery_reservations.csv', Reservation, result.reservations),
    ]:
        write_table(name, [f.name for f in fields(cls)], (asdict(row) for row in rows))
    summary = result.summary()
    write_table('commercial_month.csv', summary, [summary])
    (directory / 'configuration.json').write_text(json.dumps(configuration.to_dict(), indent=2) + '\n', encoding='utf-8')
    if context is not None:
        (directory / 'phase_input.json').write_text(json.dumps(asdict(context), indent=2) + '\n', encoding='utf-8')
    export_environment(env, directory / 'initial_inputs')
    code = Path(__file__).resolve().parent
    manifest = {'model_version': VERSION, 'M1_version': '0.2.0', 'specification_version': '0.1',
                **prefix, 'status': result.status, 'scope': 'M2 commercial phase only; month is open',
                'delivery_experience_simulated': False, 'input_mode': env.mode,
                'generator': 'PCG64 / SeedSequence' if env.mode == 'python_native' else 'NetLogo 6.4.0 — imported data',
                'source_reference_hashes': dict(env.source_hashes),
                'python': platform.python_version(), 'numpy': np.__version__, 'networkx': nx.__version__,
                'seeds': env.config.seeds, 'initial_input_fingerprints': env.fingerprints(),
                'commercial_result_fingerprint': result_fingerprint(result),
                'code_sha256': {p.name: file_sha256(p) for p in sorted(code.glob('*.py'))},
                'file_sha256': {str(p.relative_to(directory)): file_sha256(p)
                               for p in sorted(directory.rglob('*')) if p.is_file()},
                'created_utc': datetime.now(timezone.utc).isoformat(), 'duration_seconds': duration_seconds}
    (directory / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return directory
