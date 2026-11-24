"""Serial paired batches, shared inputs, checked resume and atomic per-run publication."""
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import csv
import json
from pathlib import Path
import shutil
import time
import uuid
from .m1 import PROFILE_BITS, _integer, initialize, export_environment, file_sha256
from .m4 import run_simulation
from .m5_metrics import VERSION
from .m5_io import (RunConfiguration, digest, runtime_versions, source_hashes, run_identity,
                    export_run, write_json, write_csv)


@dataclass(frozen=True)
class BatchConfiguration:
    scenarios: tuple = (RunConfiguration(),)
    profiles: tuple = tuple(PROFILE_BITS)
    replications: tuple = (1,)
    months: int = 3
    purpose: str = 'verification'

    def __post_init__(self):
        for key in ['scenarios', 'profiles', 'replications']:
            object.__setattr__(self, key, tuple(getattr(self, key)))
        names = [s.model.service.commercial.scenario_id for s in self.scenarios]
        if not names or len(set(names)) != len(names):
            raise ValueError('Scenario identities must be unique and nonempty')
        if len({s.indicators.reporting_windows for s in self.scenarios}) != 1:
            raise ValueError('A batch needs the same reporting-window schema in all scenarios')
        if not self.profiles or len(set(self.profiles)) != len(self.profiles) or set(self.profiles) - set(PROFILE_BITS):
            raise ValueError('Profiles must be known and unique')
        if not self.replications or len(set(self.replications)) != len(self.replications):
            raise ValueError('Replications must be unique and nonempty')
        for replication in self.replications:
            _integer(replication, 0, 2147183647, 'replication')
        _integer(self.months, 1, min(s.model.service.commercial.m1.parameters['horizon-months'] for s in self.scenarios), 'months')
        if self.purpose not in {'verification', 'pilot', 'main', 'complexity', 'sensitivity'}:
            raise ValueError('Unknown batch purpose')
        if len(self.replications) > 1 and any(s.model.service.commercial.m1.seed_overrides for s in self.scenarios):
            raise ValueError('Fixed seed overrides would invalidate independent replications')
        if self.purpose in {'pilot', 'main', 'complexity'}:
            expected_reps = tuple(range(1, 11)) if self.purpose == 'pilot' else tuple(range(1001, 1101))
            expected_c = [.2, .5, .8] if self.purpose == 'complexity' else [.5]
            if (set(self.profiles) != set(PROFILE_BITS) or self.replications != expected_reps or self.months != 60
                    or sorted(s.model.service.commercial.m1.parameters['product-complexity'] for s in self.scenarios) != expected_c):
                raise ValueError('Declared experimental stage does not match specification design')
            if any(s.model.service.commercial.m1.parameters['horizon-months'] != 60 for s in self.scenarios):
                raise ValueError('Reference experiment requires the 60-month horizon')

    def to_dict(self):
        return {'schema_version': 'article6.m5.batch/1', 'model_version': VERSION,
                'purpose': self.purpose, 'months': self.months, 'profiles': list(self.profiles),
                'replications': list(self.replications), 'scenarios': [s.to_dict() for s in self.scenarios],
                'trace_policy': 'full', 'initial_inputs_policy': 'shared_by_replication_and_fingerprint'}

    @classmethod
    def from_dict(cls, data):
        if set(data) != {'schema_version', 'model_version', 'purpose', 'months', 'profiles', 'replications',
                         'scenarios', 'trace_policy', 'initial_inputs_policy'}:
            raise ValueError('Invalid batch schema')
        if (data['schema_version'] != 'article6.m5.batch/1' or data['model_version'] != VERSION
                or data['trace_policy'] != 'full' or data['initial_inputs_policy'] != 'shared_by_replication_and_fingerprint'):
            raise ValueError('Unsupported batch schema or export policy')
        return cls(tuple(RunConfiguration.from_dict(s) for s in data['scenarios']), tuple(data['profiles']),
                   tuple(data['replications']), data['months'], data['purpose'])

    def runs(self):
        for replication in self.replications:
            for scenario in self.scenarios:
                for profile in self.profiles:
                    phase = scenario.model.service.commercial
                    m1 = replace(phase.m1, profile_id=profile, replication_id=int(replication))
                    yield replace(scenario, model=replace(scenario.model, service=replace(scenario.model.service,
                                                   commercial=replace(phase, m1=m1))))


def check_hashes(directory, expected):
    directory = Path(directory).resolve()
    for name, checksum in expected.items():
        path = (directory / name).resolve()
        if not path.is_relative_to(directory) or not path.is_file() or file_sha256(path) != checksum:
            raise ValueError('Missing, changed or unsafe evidence path: ' + name)


def shared_inputs(root, env):
    fingerprint = env.fingerprints()
    key = f'r{env.config.replication_id}_' + digest(fingerprint)
    target = root / 'initial_inputs' / key
    if target.exists():
        manifest = json.loads((target / 'shared_manifest.json').read_text())
        if manifest['fingerprints'] != fingerprint or manifest['replication_id'] != env.config.replication_id:
            raise ValueError('Shared input identity mismatch')
        check_hashes(target, manifest['file_sha256'])
    else:
        stage = root / 'attempts' / ('inputs_' + uuid.uuid4().hex)
        export_environment(env, stage)
        manifest = {'replication_id': env.config.replication_id, 'fingerprints': fingerprint,
                    'representative_profile': env.config.profile_id,
                    'configuration_role': 'representative input generator; each run configuration is authoritative',
                    'file_sha256': {p.name: file_sha256(p) for p in sorted(stage.iterdir()) if p.is_file()}}
        write_json(stage / 'shared_manifest.json', manifest)
        stage.rename(target)
    return target, manifest['file_sha256']


def validate_completed(root, directory, configuration, months):
    manifest = json.loads((directory / 'manifest.json').read_text())
    if (manifest['status'] != 'completed' or manifest['configuration_sha256'] != digest(configuration.to_dict())
            or manifest['code_sha256'] != digest(source_hashes()) or manifest['months_executed'] != months
            or any(manifest[k] != v for k, v in runtime_versions().items())):
        raise ValueError('Completed run is incompatible with this resume request')
    check_hashes(directory, manifest['file_sha256'])
    reference = (directory / manifest['initial_inputs_reference']).resolve()
    if not reference.is_relative_to((root / 'initial_inputs').resolve()):
        raise ValueError('Unsafe shared input reference')
    check_hashes(reference, manifest['initial_input_file_sha256'])
    return manifest


def aggregate_batch(root, plan):
    tables = ['runs.csv', 'summary.csv', 'monthly.csv', 'window_summary.csv', 'cohorts.csv', 'secondary_windows.csv']
    for table in tables:
        header, rows = None, []
        for config in plan:
            path = root / 'runs' / run_identity(config)['run_id'] / table
            if not path.exists():
                continue
            with path.open(encoding='utf-8', newline='') as handle:
                reader = csv.DictReader(handle)
                if header is None:
                    header = reader.fieldnames
                elif reader.fieldnames != header:
                    raise ValueError('Cannot aggregate incompatible table columns')
                rows.extend(reader)
        if header:
            # Temporary replacement only for generated aggregate tables in an owned batch.
            stage = root / ('aggregate_' + uuid.uuid4().hex + '.csv')
            write_csv(stage, header, rows)
            stage.replace(root / table)


def run_batch(batch, directory, *, resume=False, reuse_completed_from=None, progress=None):
    root = Path(directory).resolve()
    plan = tuple(batch.runs())
    config_hash = digest(batch.to_dict())
    signature = {'configuration_sha256': config_hash, 'code_sha256': digest(source_hashes()), **runtime_versions()}
    if root.exists():
        if not resume:
            raise FileExistsError('Use a new directory, or --resume for this exact batch')
        existing = json.loads((root / 'batch_manifest.json').read_text())
        if any(existing[k] != v for k, v in signature.items()):
            raise ValueError('Resume configuration, code or runtime differs')
        if json.loads((root / 'batch_configuration.json').read_text()) != batch.to_dict():
            raise ValueError('Stored batch configuration changed')
    else:
        if resume:
            raise FileNotFoundError('Cannot resume a nonexistent batch')
        root.mkdir(parents=True)
        for name in ['runs', 'initial_inputs', 'attempts']:
            (root / name).mkdir()
        write_json(root / 'batch_configuration.json', batch.to_dict())
        existing = {**signature, 'model_version': VERSION, 'purpose': batch.purpose,
                    'started_utc': datetime.now(timezone.utc).isoformat(), 'planned_runs': len(plan),
                    'status': 'planned', 'completed_runs': 0, 'conceptual_review': 'academic_review_pending'}
        write_json(root / 'batch_manifest.json', existing)
    lock = root / '.batch.lock'
    # Never break somebody else's or a stale process lock automatically.
    with lock.open('x', encoding='utf-8') as handle:
        handle.write(uuid.uuid4().hex)
    completed, skipped, reused = 0, 0, 0
    source_root = Path(reuse_completed_from).resolve() if reuse_completed_from else None
    active_id = None
    try:
        write_json(root / 'batch_manifest.json', {**existing, 'status': 'running'})
        paired = {}
        for config in plan:
            active_id = run_identity(config)['run_id']
            target = root / 'runs' / active_id
            if source_root and source_root != root and not target.exists() and (source_root / 'runs' / active_id).exists():
                origin = source_root / 'runs' / active_id
                source_manifest = validate_completed(source_root, origin, config, batch.months)
                source_inputs = (origin / source_manifest['initial_inputs_reference']).resolve()
                inputs = root / 'initial_inputs' / source_inputs.name
                if inputs.exists():
                    check_hashes(inputs, source_manifest['initial_input_file_sha256'])
                else:
                    stage = root / 'attempts' / ('reuse_inputs_' + uuid.uuid4().hex)
                    shutil.copytree(source_inputs, stage)
                    stage.rename(inputs)
                stage = root / 'attempts' / ('reuse_' + active_id + '_' + uuid.uuid4().hex)
                shutil.copytree(origin, stage)
                stage.rename(target)
                reused += 1
            if target.exists():
                manifest = validate_completed(root, target, config, batch.months)
                fingerprints = manifest['initial_fingerprints']
                skipped += 1
            else:
                start = time.monotonic()
                started = datetime.now(timezone.utc).isoformat()
                env = initialize(config.model.service.commercial.m1)
                fingerprints = env.fingerprints()
                inputs, hashes = shared_inputs(root, env)
                results = run_simulation(env, batch.months, config.model.service.commercial.rules,
                                         config.model.service.service, config.model.social)
                stage = root / 'attempts' / (active_id + '_' + uuid.uuid4().hex)
                export_run(env, config, results, stage, purpose=batch.purpose,
                           initial_reference='../../initial_inputs/' + inputs.name, initial_hashes=hashes,
                           started_utc=started, duration_seconds=time.monotonic() - start)
                stage.rename(target)
            key = (config.model.service.commercial.scenario_id, config.model.service.commercial.m1.replication_id)
            if key in paired and paired[key] != fingerprints:
                raise ValueError('Profiles in a replication are not paired')
            paired[key] = fingerprints
            completed += 1
            if progress:
                progress({'run_id': active_id, 'completed': completed, 'planned': len(plan), 'skipped_verified': skipped})
        aggregate_batch(root, plan)
        manifest = {**existing, 'status': 'completed', 'completed_runs': completed,
                    'skipped_verified_on_last_invocation': skipped, 'finished_utc': datetime.now(timezone.utc).isoformat(),
                    'reused_from_other_batch': reused,
                    'paired_blocks_verified': len(paired), 'full_traces_retained': True,
                    'aggregate_sha256': {p.name: file_sha256(p) for p in sorted(root.glob('*.csv'))}}
        write_json(root / 'batch_manifest.json', manifest)
        return manifest
    except Exception as error:
        failure = {'run_id': active_id, 'error_type': type(error).__name__, 'message': str(error),
                   'created_utc': datetime.now(timezone.utc).isoformat()}
        write_json(root / 'attempts' / ('failure_' + uuid.uuid4().hex + '.json'), failure)
        write_json(root / 'batch_manifest.json', {**existing, 'status': 'failed', 'completed_runs': completed,
                                                'failed_run': active_id, 'error_type': type(error).__name__})
        raise
    finally:
        lock.unlink()
