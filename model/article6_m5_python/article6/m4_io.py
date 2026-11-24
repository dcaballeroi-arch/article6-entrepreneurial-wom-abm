"""Versioned single-run exports for integrated M1–M4 verification."""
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
from .m3 import Transaction, TransactionState, ServiceEvent
from .m3_io import ServiceConfiguration
from .m4 import WomAttempt, Referral, TrustChange, Evaluation, EvaluationChange, AcquisitionRecord
from .m4_rules import SocialRules, VERSION

MODE = 'M1_M4_integrated_single_run'


@dataclass(frozen=True)
class ModelConfiguration:
    service: ServiceConfiguration = field(default_factory=ServiceConfiguration)
    social: SocialRules = field(default_factory=SocialRules)

    def to_dict(self):
        return {'schema_version': 'article6.m4.python/1', 'model_version': VERSION,
                'specification_version': '0.1', 'execution_mode': MODE,
                'service': self.service.to_dict(), 'm4_parameters': self.social.catalog()}

    @classmethod
    def from_dict(cls, data):
        expected = {'schema_version', 'model_version', 'specification_version', 'execution_mode', 'service', 'm4_parameters'}
        if set(data) != expected or data['schema_version'] != 'article6.m4.python/1':
            raise ValueError('Invalid M4 configuration schema')
        if data['model_version'] != VERSION or data['specification_version'] != '0.1' or data['execution_mode'] != MODE:
            raise ValueError('Unsupported M4 version or execution mode')
        social = SocialRules({name: item['value'] for name, item in data['m4_parameters'].items()})
        if data['m4_parameters'] != social.catalog():
            raise ValueError('M4 parameter metadata differs from documented schema')
        return cls(ServiceConfiguration.from_dict(data['service']), social)


def result_fingerprint(results):
    return hashlib.sha256(json.dumps([asdict(r) for r in results], sort_keys=True,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def export_simulation(env, configuration, results, directory, duration_seconds=None):
    if not results or env.config.to_dict() != configuration.service.commercial.m1.to_dict():
        raise ValueError('Empty simulation or mismatched environment configuration')
    if [r.month for r in results] != list(range(1, len(results) + 1)) or any(not r.summary['month_closed'] for r in results):
        raise ValueError('Exports require consecutive closed months starting at one')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    scenario = configuration.service.commercial.scenario_id
    prefix = {'run_id': f'{scenario}_{env.config.profile_id}_r{env.config.replication_id}',
              'scenario_id': scenario, 'profile_id': env.config.profile_id,
              'replication_id': env.config.replication_id, 'model_version': VERSION, 'execution_mode': MODE}

    def write(name, columns, records):
        with (directory / name).open('x', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(dict.fromkeys([*prefix, *columns])), lineterminator='\n')
            writer.writeheader()
            for row in records:
                writer.writerow({key: (json.dumps(value, separators=(',', ':')) if isinstance(value, (list, tuple))
                                       else _csv_value(value)) for key, value in {**prefix, **row}.items()})

    final = results[-1].state
    acquisition = {a.transaction_id: asdict(a) for r in results for a in r.acquisition_records}
    write('transactions.csv', [*[f.name for f in fields(Transaction)], *[f.name for f in fields(AcquisitionRecord)]],
          ({**asdict(tx), **acquisition[tx.transaction_id]} for tx in final.core.transactions))
    for name, cls, records in [
        ('service_events.csv', ServiceEvent, [e for r in results for e in r.service.service_events]),
        ('wom_attempts.csv', WomAttempt, [e for r in results for e in r.wom_attempts]),
        ('wom_events.csv', WomAttempt, [e for r in results for e in r.wom_events]),
        ('referrals.csv', Referral, final.referrals),
        ('trust_changes.csv', TrustChange, [e for r in results for e in r.trust_changes]),
        ('evaluation_changes.csv', EvaluationChange, [e for r in results for e in r.evaluation_changes]),
    ]:
        write(name, [f.name for f in fields(cls)], (asdict(row) for row in records))
    for name, cls, records in [('transaction_state.csv', TransactionState, final.core.transaction_states),
                                ('evaluations.csv', Evaluation, final.evaluations)]:
        write(name, ['as_of_month', *[f.name for f in fields(cls)]],
              ({'as_of_month': final.core.last_month, **asdict(row)} for row in records))
    for name, cls, attr in [('interactions.csv', Interaction, 'interactions'), ('time_events.csv', TimeEvent, 'time_events')]:
        write(name, ['month', *[f.name for f in fields(cls)]],
              ({'month': r.month, **asdict(row)} for r in results for row in getattr(r.service.commercial, attr)))
    write('monthly.csv', results[0].summary.keys(), (r.summary for r in results))
    write('customer_month.csv', results[0].customer_rows[0].keys(), (row for r in results for row in r.customer_rows))
    transactions = {tx.transaction_id: tx for tx in final.core.transactions}
    write('pending_followups.csv', ['transaction_id', 'customer_id', 'purchase_month', 'due_month', 'status'],
          ({'transaction_id': s.transaction_id, 'customer_id': transactions[s.transaction_id].customer_id,
            'purchase_month': transactions[s.transaction_id].month, 'due_month': s.followup_due_month,
            'status': 'pending_not_simulated'} for s in final.core.transaction_states if s.followup_status == 'pending'))
    (directory / 'configuration.json').write_text(json.dumps(configuration.to_dict(), indent=2) + '\n', encoding='utf-8')
    (directory / 'state_after_M4.json').write_text(json.dumps(asdict(final), indent=2) + '\n', encoding='utf-8')
    export_environment(env, directory / 'initial_inputs')
    code = Path(__file__).resolve().parent
    manifest = {**prefix, 'status': 'M4_complete', 'months_executed': len(results), 'M4_executed': True,
                'full_model_pilot': False, 'M5_executed': False, 'specification_version': '0.1',
                'input_mode': env.mode, 'source_reference_hashes': dict(env.source_hashes),
                'generator': 'PCG64 / SeedSequence' if env.mode == 'python_native' else 'NetLogo 6.4.0 — imported data',
                'python': platform.python_version(), 'numpy': np.__version__, 'networkx': nx.__version__,
                'seeds': env.config.seeds, 'initial_fingerprints': env.fingerprints(),
                'result_fingerprint': result_fingerprint(results),
                'code_sha256': {p.name: file_sha256(p) for p in sorted(code.glob('*.py'))},
                'file_sha256': {str(p.relative_to(directory)): file_sha256(p) for p in sorted(directory.rglob('*')) if p.is_file()},
                'created_utc': datetime.now(timezone.utc).isoformat(), 'duration_seconds': duration_seconds}
    (directory / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return directory
