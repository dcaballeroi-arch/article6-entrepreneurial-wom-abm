"""M5 configuration and complete, versioned single-run evidence."""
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
from .m4 import WomAttempt, Referral, TrustChange, Evaluation, EvaluationChange, AcquisitionRecord
from .m4_io import ModelConfiguration
from .m5_metrics import IndicatorRules, derive_indicators, VERSION

MODE = 'M1_M5_full_traces'
SECONDARY_COLUMNS = ('kind', 'start_month', 'end_month', 'months', 'reputation_condition',
    'satisfaction_observed', 'satisfaction_condition', 'activity_baseline_month', 'active_baseline',
    'active_at_end', 'active_net_change', 'active_nondecreasing', 'activity_condition',
    'wom_positive', 'wom_negative', 'wom_condition', 'acquisitions_by_referral', 'referral_condition',
    'conversion_first', 'conversion_last', 'qualifies')


@dataclass(frozen=True)
class RunConfiguration:
    model: ModelConfiguration = field(default_factory=ModelConfiguration)
    indicators: IndicatorRules = field(default_factory=IndicatorRules)

    def to_dict(self):
        return {'schema_version': 'article6.m5.python/1', 'model_version': VERSION,
                'specification_version': '0.1', 'execution_mode': MODE,
                'model': self.model.to_dict(), 'm5_parameters': self.indicators.catalog(),
                'reporting_windows': [list(w) for w in self.indicators.reporting_windows]}

    @classmethod
    def from_dict(cls, data):
        if set(data) != {'schema_version', 'model_version', 'specification_version', 'execution_mode',
                         'model', 'm5_parameters', 'reporting_windows'}:
            raise ValueError('M5 configuration schema mismatch')
        for name, expected in [('schema_version', 'article6.m5.python/1'), ('model_version', VERSION),
                               ('specification_version', '0.1'), ('execution_mode', MODE)]:
            if data[name] != expected:
                raise ValueError('Unsupported ' + name)
        rules = IndicatorRules({k: v['value'] for k, v in data['m5_parameters'].items()}, data['reporting_windows'])
        if data['m5_parameters'] != rules.catalog():
            raise ValueError('Indicator metadata mismatch')
        return cls(ModelConfiguration.from_dict(data['model']), rules)


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def runtime_versions():
    return {'python': platform.python_version(), 'numpy': np.__version__, 'networkx': nx.__version__}


def source_hashes():
    root = Path(__file__).resolve().parent.parent
    paths = sorted((root / 'article6').glob('*.py')) + sorted(root.glob('run_m5*.py'))
    return {str(p.relative_to(root)): file_sha256(p) for p in paths}


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def write_csv(path, columns, rows, prefix=None):
    prefix = {} if prefix is None else prefix
    with Path(path).open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(dict.fromkeys([*prefix, *columns])), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, separators=(',', ':')) if isinstance(v, (list, tuple, dict))
                             else _csv_value(v) for k, v in {**prefix, **row}.items()})


def run_identity(configuration):
    phase = configuration.model.service.commercial
    return {'run_id': f'{phase.scenario_id}_{phase.m1.profile_id}_r{phase.m1.replication_id}',
            'scenario_id': phase.scenario_id, 'profile_id': phase.m1.profile_id,
            'replication_id': phase.m1.replication_id, 'model_version': VERSION}


def export_run(env, configuration, results, directory, *, purpose='verification',
               initial_reference=None, initial_hashes=None, started_utc=None, duration_seconds=None):
    if env.config.to_dict() != configuration.model.service.commercial.m1.to_dict():
        raise ValueError('Environment/configuration mismatch')
    metrics = derive_indicators(env, results, configuration.indicators)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    prefix = {**run_identity(configuration), 'execution_mode': MODE}
    final = results[-1].state
    for name, rows in [('monthly', metrics['monthly']), ('summary', [metrics['summary']]),
                       ('window_summary', metrics['window_summary']), ('cohorts', metrics['cohorts']),
                       ('secondary_windows', metrics['secondary_windows'])]:
        columns = rows[0].keys() if rows else SECONDARY_COLUMNS
        write_csv(directory / (name + '.csv'), columns, rows, prefix)
    acquisition = {a.transaction_id: asdict(a) for r in results for a in r.acquisition_records}
    tx_columns = [f.name for f in fields(Transaction)] + [f.name for f in fields(AcquisitionRecord)]
    tx_columns += ['true_need', 'true_fit', 'community_id', 'fit_band']
    tx_rows = []
    for tx in final.core.transactions:
        c = env.customers[tx.customer_id]
        band = ('low' if c.fit < configuration.indicators['fit_low_threshold'] else
                'intermediate' if c.fit < configuration.indicators['fit_high_threshold'] else 'high')
        tx_rows.append({**asdict(tx), **acquisition[tx.transaction_id], 'true_need': c.need,
                        'true_fit': c.fit, 'community_id': c.community_id, 'fit_band': band})
    write_csv(directory / 'transactions.csv', tx_columns, tx_rows, prefix)
    for name, cls, records in [
        ('service_events.csv', ServiceEvent, [e for r in results for e in r.service.service_events]),
        ('wom_attempts.csv', WomAttempt, [e for r in results for e in r.wom_attempts]),
        ('wom_events.csv', WomAttempt, [e for r in results for e in r.wom_events]),
        ('referrals.csv', Referral, final.referrals),
        ('trust_changes.csv', TrustChange, [e for r in results for e in r.trust_changes]),
        ('reputation_events.csv', EvaluationChange, [e for r in results for e in r.evaluation_changes]),
    ]:
        write_csv(directory / name, [f.name for f in fields(cls)], (asdict(e) for e in records), prefix)
    for name, cls, records in [('transaction_state.csv', TransactionState, final.core.transaction_states),
                               ('evaluations.csv', Evaluation, final.evaluations)]:
        write_csv(directory / name, ['as_of_month', *[f.name for f in fields(cls)]],
                  ({'as_of_month': final.core.last_month, **asdict(e)} for e in records), prefix)
    for name, cls, attr in [('interactions.csv', Interaction, 'interactions'), ('time_events.csv', TimeEvent, 'time_events')]:
        write_csv(directory / name, ['month', *[f.name for f in fields(cls)]],
                  ({'month': r.month, **asdict(e)} for r in results for e in getattr(r.service.commercial, attr)), prefix)
    write_csv(directory / 'customer_month.csv', results[0].customer_rows[0],
              (row for r in results for row in r.customer_rows), prefix)
    tx_by_id = {t.transaction_id: t for t in final.core.transactions}
    write_csv(directory / 'pending_followups.csv', ['transaction_id', 'customer_id', 'purchase_month', 'due_month', 'status'],
              ({'transaction_id': s.transaction_id, 'customer_id': tx_by_id[s.transaction_id].customer_id,
                'purchase_month': tx_by_id[s.transaction_id].month, 'due_month': s.followup_due_month,
                'status': 'pending_not_simulated'} for s in final.core.transaction_states if s.followup_status == 'pending'), prefix)
    write_json(directory / 'configuration.json', configuration.to_dict())
    write_json(directory / 'state_after_M5.json', asdict(final))
    if initial_reference is None:
        export_environment(env, directory / 'initial_inputs')
        initial_reference = 'initial_inputs'
        initial_hashes = {str(p.relative_to(directory / 'initial_inputs')): file_sha256(p)
                          for p in sorted((directory / 'initial_inputs').iterdir()) if p.is_file()}
    elif not initial_hashes:
        raise ValueError('Shared initial inputs require checksums')
    scientific_hashes = {str(p.relative_to(directory)): file_sha256(p) for p in sorted(directory.rglob('*')) if p.is_file()}
    now = datetime.now(timezone.utc).isoformat()
    record = {**prefix, 'purpose': purpose, 'status': 'completed', 'started_utc': started_utc or now,
              'finished_utc': now, 'duration_seconds': duration_seconds,
              'months_executed': len(results), 'configured_horizon': env.config.parameters['horizon-months'],
              **{'seed_' + k: v for k, v in env.config.seeds.items()}, **runtime_versions(),
              'specification_version': '0.1', 'configuration_sha256': digest(configuration.to_dict()),
              'code_sha256': digest(source_hashes()), 'scientific_fingerprint': digest(scientific_hashes),
              'initial_input_fingerprint': digest(env.fingerprints()), 'initial_inputs_reference': initial_reference,
              'knowledge': env.config.capabilities[0], 'skills': env.config.capabilities[1],
              'values': env.config.capabilities[2], 'complexity': env.config.parameters['product-complexity']}
    write_csv(directory / 'runs.csv', record, [record])
    manifest = {**record, 'M5_executed': True, 'full_model_pilot': purpose == 'pilot',
                'file_sha256': {**scientific_hashes, 'runs.csv': file_sha256(directory / 'runs.csv')},
                'initial_input_file_sha256': initial_hashes, 'initial_fingerprints': env.fingerprints(),
                'source_sha256': source_hashes(), 'scientific_file_sha256': scientific_hashes,
                'conceptual_review': 'technical_mapping_documented; academic_review_pending'}
    write_json(directory / 'manifest.json', manifest)
    return record
