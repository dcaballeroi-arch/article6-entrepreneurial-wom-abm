"""Versioned M1–M3 diagnostic exports; never marks M4 as executed."""
from dataclasses import dataclass, field, asdict, fields
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import platform
import numpy as np
import networkx as nx

from .m1 import export_environment, file_sha256, _csv_value
from .m2 import Interaction, TimeEvent
from .m2_io import PhaseConfiguration
from .m3 import Transaction, TransactionState, ServiceEvent
from .m3_rules import ServiceRules, VERSION

MODE = 'M3_verification_fixed_social_inputs'


@dataclass(frozen=True)
class ServiceConfiguration:
    commercial: PhaseConfiguration = field(default_factory=PhaseConfiguration)
    service: ServiceRules = field(default_factory=ServiceRules)

    def to_dict(self):
        return {'schema_version': 'article6.m3.python/1', 'model_version': VERSION,
                'specification_version': '0.1', 'execution_mode': MODE,
                'commercial': self.commercial.to_dict(), 'm3_parameters': self.service.catalog()}

    @classmethod
    def from_dict(cls, data):
        expected = {'schema_version', 'model_version', 'specification_version',
                    'execution_mode', 'commercial', 'm3_parameters'}
        if set(data) != expected or data['schema_version'] != 'article6.m3.python/1':
            raise ValueError('Invalid M3 configuration schema')
        if data['model_version'] != VERSION or data['specification_version'] != '0.1' or data['execution_mode'] != MODE:
            raise ValueError('Unsupported M3 version or execution mode')
        service = ServiceRules({name: item['value'] for name, item in data['m3_parameters'].items()})
        if data['m3_parameters'] != service.catalog():
            raise ValueError('M3 parameter metadata differs from documented schema')
        return cls(PhaseConfiguration.from_dict(data['commercial']), service)


def diagnostic_fingerprint(results):
    data = [asdict(r) for r in results]
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def export_diagnostic(env, configuration, results, directory, duration_seconds=None):
    if not results or env.config.to_dict() != configuration.commercial.m1.to_dict():
        raise ValueError('Empty diagnostic or mismatched environment configuration')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    scenario = configuration.commercial.scenario_id
    prefix = {'run_id': f'{scenario}_{env.config.profile_id}_r{env.config.replication_id}',
              'scenario_id': scenario, 'profile_id': env.config.profile_id,
              'replication_id': env.config.replication_id, 'model_version': VERSION, 'execution_mode': MODE}

    def write(name, columns, rows):
        header = list(dict.fromkeys([*prefix, *columns]))
        with (directory / name).open('x', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=header, lineterminator='\n')
            writer.writeheader()
            for row in rows:
                writer.writerow({key: _csv_value(value) for key, value in {**prefix, **row}.items()})

    final = results[-1].state
    for name, cls, records in [
        ('transactions.csv', Transaction, final.transactions),
        ('service_events.csv', ServiceEvent, [e for r in results for e in r.service_events]),
    ]:
        write(name, [f.name for f in fields(cls)], (asdict(row) for row in records))
    write('transaction_state.csv', ['as_of_month', *[f.name for f in fields(TransactionState)]],
          ({'as_of_month': final.last_month, **asdict(row)} for row in final.transaction_states))
    for name, cls, attr in [('interactions.csv', Interaction, 'interactions'), ('time_events.csv', TimeEvent, 'time_events')]:
        write(name, ['month', *[f.name for f in fields(cls)]],
              ({'month': r.month, **asdict(row)} for r in results for row in getattr(r.commercial, attr)))
    write('monthly_M3.csv', results[0].summary.keys(), (r.summary for r in results))
    write('customer_month.csv', results[0].customer_rows[0].keys(), (row for r in results for row in r.customer_rows))
    tx_by_id = {tx.transaction_id: tx for tx in final.transactions}
    pending = [s for s in final.transaction_states if s.followup_status == 'pending']
    write('pending_followups.csv', ['transaction_id', 'customer_id', 'purchase_month', 'due_month', 'status'],
          ({'transaction_id': s.transaction_id, 'customer_id': tx_by_id[s.transaction_id].customer_id,
            'purchase_month': tx_by_id[s.transaction_id].month, 'due_month': s.followup_due_month,
            'status': 'pending_not_simulated'} for s in pending))
    (directory / 'configuration.json').write_text(json.dumps(configuration.to_dict(), indent=2) + '\n', encoding='utf-8')
    (directory / 'state_after_M3.json').write_text(json.dumps(asdict(final), indent=2) + '\n', encoding='utf-8')
    export_environment(env, directory / 'initial_inputs')
    code = Path(__file__).resolve().parent
    manifest = {**prefix, 'status': 'M3_complete_M4_not_run', 'months_executed': len(results),
                'M4_executed': False, 'full_model_pilot': False, 'specification_version': '0.1',
                'input_mode': env.mode, 'source_reference_hashes': dict(env.source_hashes),
                'generator': 'PCG64 / SeedSequence' if env.mode == 'python_native' else 'NetLogo 6.4.0 — imported data',
                'python': platform.python_version(), 'numpy': np.__version__, 'networkx': nx.__version__,
                'seeds': env.config.seeds, 'initial_fingerprints': env.fingerprints(),
                'diagnostic_fingerprint': diagnostic_fingerprint(results),
                'code_sha256': {p.name: file_sha256(p) for p in sorted(code.glob('*.py'))},
                'file_sha256': {str(p.relative_to(directory)): file_sha256(p) for p in sorted(directory.rglob('*')) if p.is_file()},
                'created_utc': datetime.now(timezone.utc).isoformat(), 'duration_seconds': duration_seconds}
    (directory / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return directory
