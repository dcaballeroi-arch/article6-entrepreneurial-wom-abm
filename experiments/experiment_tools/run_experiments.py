"""Version 1.1 runner around the unchanged Article 6 M5 model; publish closed archives."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from datetime import datetime, timezone
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import time
import zipfile

HERE = Path(__file__).resolve().parent
MODEL = HERE.parent / 'article6_m5_python'
sys.path.insert(0, str(MODEL))
from article6.m1 import initialize, export_environment, file_sha256, PROFILE_BITS
from article6.m2_rules import Rules
from article6.m4 import run_simulation
from article6.m5_io import RunConfiguration, export_run, digest, source_hashes, runtime_versions, run_identity, write_json
from article6.m5_metrics import derive_indicators, temporal_indicators, IndicatorRules

RUNNER_VERSION = '1.1'
OMIT = {'customer_month.csv', 'wom_attempts.csv', 'state_after_M5.json', 'secondary_windows.csv'}
THRESHOLDS = [('reference', .3, .6), ('decline_R020', .2, .6), ('decline_R040', .4, .6),
              ('growth_S050', .3, .5), ('growth_S070', .3, .7)]


def configurations(stage, rep):
    ref = RunConfiguration.from_dict(json.loads((MODEL / 'config/m5_reference.json').read_text()))
    levels = [(40, .3)] if stage == 'main' else [(h, f) for h in [20, 40, 80] for f in [.3, 0.]]
    for hours, fatigue in levels:
        for profile in PROFILE_BITS:
            phase = ref.model.service.commercial
            m1 = replace(phase.m1, replication_id=rep, profile_id=profile,
                         parameters={**phase.m1.parameters, 'monthly-hours': hours})
            rules = Rules({**phase.rules.values, 'conversation_fatigue': fatigue})
            name = 'reference_C050' if stage == 'main' else f'T{hours:02d}_F{round(fatigue*100):02d}'
            phase = replace(phase, m1=m1, rules=rules, scenario_id=name)
            yield replace(ref, model=replace(ref.model, service=replace(ref.model.service, commercial=phase)))


def verify_release():
    expected = json.loads((MODEL / 'RELEASE_CONTENTS_SHA256.json').read_text())
    for name, value in expected.items():
        assert file_sha256(MODEL / name) == value, name
    assert runtime_versions() == {'python': '3.12.14', 'numpy': '2.3.5', 'networkx': '3.5'}
    return len(expected)


def close(a, b):
    assert math.isclose(float(a), float(b), abs_tol=1e-9, rel_tol=1e-10), (a, b)


def audit_results(env, results, metrics):
    tx = results[-1].state.core.transactions
    assert len({(t.customer_id, t.month) for t in tx}) == len(tx)
    txmap = {t.transaction_id: t for t in tx}
    first = {t.customer_id for t in tx if t.first_purchase}
    assert len(first) == sum(t.first_purchase for t in tx)
    neighbors = {tuple(sorted((e.source, e.target))) for e in env.edges}
    recipients = defaultdict(set)
    followups = set()
    for r, m in zip(results, metrics['monthly']):
        times = r.service.commercial.time_events
        paid = math.fsum(e.hours for e in times if e.action in {'spend', 'consume_reservation'})
        close(paid, m['spent_hours'])
        assert 0 <= paid <= env.config.parameters['monthly-hours'] + 1e-9
        close(paid + m['available_hours'], env.config.parameters['monthly-hours'])
        deliveries = [e for e in times if e.action == 'consume_reservation']
        assert len(deliveries) == len(r.service.new_transactions) == m['transactions']
        assert {e.reservation_id for e in deliveries} == {t.transaction_id for t in r.service.new_transactions}
        active = [c for c in r.customer_rows if c['relationship'] == 'active']
        assert len(active) == m['active_customers']
        for c in r.customer_rows:
            is_active = c['last_purchase_month'] is not None and r.month - c['last_purchase_month'] < 3
            assert (c['relationship'] == 'active') == is_active
        if active:
            close(math.fsum(c['last_satisfaction'] for c in active)/len(active), m['mean_current_satisfaction_active'])
        else:
            assert m['mean_current_satisfaction_active'] is None
        assert len({e.sender_id for e in r.wom_events}) == len(r.wom_events)
        for e in r.wom_events:
            assert tuple(sorted((e.sender_id, e.receiver_id))) in neighbors
            key = (e.sender_id, e.transaction_id)
            assert e.receiver_id not in recipients[key]
            recipients[key].add(e.receiver_id)
            assert len(recipients[key]) <= 3
            assert e.satisfaction >= .6 if e.sign == 'positive' else e.satisfaction < .4
        for e in r.service.service_events:
            assert e.transaction_id not in followups
            followups.add(e.transaction_id)
            assert e.month == txmap[e.transaction_id].month + 1
    assert followups == {t.transaction_id for t in tx if t.month < 60}
    refs = {r.customer_id: r for r in results[-1].state.referrals}
    for r in refs.values():
        assert r.agenda_effective_month == r.generated_month + 1
    for r in results:
        for e in r.service.commercial.interactions:
            if e.customer_id in refs:
                assert r.month >= refs[e.customer_id].agenda_effective_month
    summary = metrics['summary']
    close(summary['value_sum'], math.fsum(t.realized_value for t in tx))
    assert summary['transactions'] == len(tx)
    assert summary['acquired_customers'] == len(first)
    assert summary['cohort_eligible_customers'] + summary['cohort_right_censored_customers'] == len(first)
    ratings = results[-1].state.evaluations
    assert len(ratings) == len(first) and {r.customer_id for r in ratings} == first
    close(summary['reputation_at_close'], (5 + math.fsum(r.weight*r.satisfaction for r in ratings))/(10+math.fsum(r.weight for r in ratings)))
    pending = [s for s in results[-1].state.core.transaction_states if s.followup_status == 'pending']
    assert all(s.followup_due_month == 61 for s in pending)
    assert len(pending) == summary['pending_followups']
    return {'status': 'passed', 'months': 60, 'transactions': len(tx), 'pending_61': len(pending),
            'months_with_capacity_blocks': sum(any(m['blocked_'+k+'_events'] for k in ['contact','diagnosis','offer_capacity','followup','recovery']) for m in metrics['monthly'])}


def threshold_summary(monthly, baseline):
    output = []
    for label, reputation, satisfaction in THRESHOLDS:
        rules = IndicatorRules({**baseline.values, 'decline_reputation_threshold': reputation,
                                'growth_satisfaction_threshold': satisfaction})
        windows, flags = temporal_indicators(monthly, rules)
        for kind, field in [('growth', 'sustained_growth'), ('decline', 'persistent_decline')]:
            subset = [w for w in windows if w['kind'] == kind]
            components = ['reputation_condition', 'activity_condition', 'wom_condition']
            if kind == 'growth':
                components += ['satisfaction_condition', 'referral_condition']
            output.append({'rule': label, 'kind': kind, 'decline_reputation_threshold': reputation,
                'growth_satisfaction_threshold': satisfaction, 'candidate_windows': len(subset),
                'observed': any(f[field] is True for f in flags),
                'qualifying_windows': sum(w['qualifies'] for w in subset),
                **{k: sum(bool(w.get(k)) for w in subset) if k in components else None for k in
                   ['reputation_condition','activity_condition','wom_condition','satisfaction_condition','referral_condition']}})
    return output


def csv_bytes(records):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    for row in records:
        writer.writerow({k: ('true' if v is True else 'false' if v is False else '' if v is None else v) for k,v in row.items()})
    return stream.getvalue().encode('utf-8')


def run_one(configuration, root, stage, expected_inputs, full, input_hashes):
    ident = run_identity(configuration)
    target = root / 'runs' / (ident['run_id'] + '.zip')
    receipt = root / 'receipts' / (ident['run_id'] + '.json')
    runner_hash = file_sha256(Path(__file__))
    if receipt.exists():
        saved = json.loads(receipt.read_text())
        assert saved['zip_sha256'] == file_sha256(target)
        assert saved['configuration_sha256'] == digest(configuration.to_dict())
        assert saved['runner_sha256'] == runner_hash
        return saved
    if target.exists():
        raise FileExistsError('Uncommitted archive preserved: ' + str(target))
    started = time.monotonic()
    env = initialize(configuration.model.service.commercial.m1)
    assert env.fingerprints() == expected_inputs
    m = configuration.model
    results = run_simulation(env, 60, m.service.commercial.rules, m.service.service, m.social)
    metrics = derive_indicators(env, results, configuration.indicators)
    audit = audit_results(env, results, metrics)
    thresholds = threshold_summary(metrics['monthly'], configuration.indicators)
    for kind in ['growth', 'decline']:
        assert next(t for t in thresholds if t['rule']=='reference' and t['kind']==kind)['observed'] == metrics['summary'][kind+'_observed']
    with tempfile.TemporaryDirectory(prefix='article6_export_') as scratch:
        output = Path(scratch) / 'run'
        export_run(env, configuration, results, output, purpose=stage,
                   initial_reference='../../initial_inputs/r'+str(env.config.replication_id), initial_hashes=input_hashes)
        original = json.loads((output / 'manifest.json').read_text())
        policy = 'full' if full else 'reconstructible'
        files = {}
        for p in sorted(output.iterdir()):
            if p.name in {'manifest.json', 'runs.csv'} or (not full and p.name in OMIT):
                continue
            data = p.read_bytes()
            if p.suffix == '.csv' and not full:
                data = data.replace(b',M1_M5_full_traces,', b',M1_M5_experiment_reconstructible,')
            files[p.name] = data
        files['audit.json'] = (json.dumps(audit, indent=2)+'\n').encode()
        files['thresholds.csv'] = csv_bytes([{**ident, **r} for r in thresholds])
        scientific_hashes = {name: hashlib.sha256(data).hexdigest() for name,data in files.items()}
        execution_mode = 'M1_M5_full_traces' if full else 'M1_M5_experiment_reconstructible'
        record = list(csv.DictReader(io.StringIO((output/'runs.csv').read_text())))[0]
        record.update(execution_mode=execution_mode, scientific_fingerprint=digest(scientific_hashes))
        files['runs.csv'] = csv_bytes([record])
        hashes = {**scientific_hashes, 'runs.csv': hashlib.sha256(files['runs.csv']).hexdigest()}
        manifest = {**original, 'execution_mode': 'M1_M5_full_traces' if full else 'M1_M5_experiment_reconstructible',
            'export_policy': policy, 'runner_version': RUNNER_VERSION, 'runner_sha256': runner_hash,
            'file_sha256': hashes, 'scientific_file_sha256': scientific_hashes, 'scientific_fingerprint': digest(scientific_hashes),
            'omitted_reconstructible_files': [] if full else sorted(OMIT), 'audit': audit,
            'duration_seconds_including_validation_export': time.monotonic() - started}
        files['manifest.json'] = (json.dumps(manifest, indent=2)+'\n').encode()
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for name,data in files.items():
                z.writestr(ident['run_id']+'/'+name, data)
        archive = buffer.getvalue()
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            assert z.testzip() is None
        with target.open('xb') as destination:
            assert destination.write(archive) == len(archive)
            destination.flush()
            os.fsync(destination.fileno())
        assert file_sha256(target) == hashlib.sha256(archive).hexdigest()
        with zipfile.ZipFile(target) as z:
            assert z.testzip() is None
    saved = {**ident, 'zip_sha256': file_sha256(target), 'configuration_sha256': digest(configuration.to_dict()),
             'runner_sha256': runner_hash, 'code_sha256': digest(source_hashes()), 'input_fingerprints': expected_inputs,
             'full_traces': full, 'audit': audit, 'elapsed_seconds': time.monotonic()-started}
    write_json(receipt, saved)
    return saved


def run_block(stage, rep, root_string):
    root = Path(root_string)
    configs = list(configurations(stage, rep))
    env = initialize(configs[0].model.service.commercial.m1)
    fingerprints = env.fingerprints()
    full = rep == (201 if stage == 'sensitivity' else 1001)
    inputs = root / 'initial_inputs' / f'r{rep}'
    if not inputs.exists():
        with tempfile.TemporaryDirectory(prefix='article6_inputs_') as scratch:
            raw = Path(scratch) / 'inputs'
            export_environment(env, raw)
            inputs.mkdir()
            for p in raw.iterdir():
                if p.name != 'behavior_draws.csv' or full:
                    (inputs / p.name).write_bytes(p.read_bytes())
        write_json(inputs/'input_manifest.json', {'fingerprints': fingerprints, 'seeds': env.config.seeds,
            'behavior_draws_retained': full, 'representative_configuration': True,
            'file_sha256': {p.name:file_sha256(p) for p in inputs.iterdir() if p.is_file()}})
    initial = json.loads((inputs/'input_manifest.json').read_text())
    assert initial['fingerprints'] == fingerprints
    for name, value in initial['file_sha256'].items():
        assert file_sha256(inputs/name) == value
    for c in configs:
        run_one(c, root, stage, fingerprints, full, initial['file_sha256'])
    return {'stage':stage, 'replication':rep, 'completed_runs':len(configs), 'fingerprints':fingerprints}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['sensitivity', 'main'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    verify_release()
    reps = list(range(201,221)) if args.stage == 'sensitivity' else list(range(1001,1101))
    root = args.output.resolve()
    design = {'runner_version':RUNNER_VERSION, 'stage':args.stage, 'replications':reps,
              'planned_runs':len(reps)*(48 if args.stage=='sensitivity' else 8),
              'runner_sha256':file_sha256(Path(__file__)), 'model_code_sha256':digest(source_hashes()),
              'protocol_sha256':file_sha256(HERE/'protocol.md'), 'runtime':runtime_versions(),
              'thresholds':THRESHOLDS, 'configurations': [c.to_dict() for c in configurations(args.stage,reps[0])]}
    if root.exists():
        if not args.resume:
            raise FileExistsError(root)
        assert json.loads((root/'design.json').read_text()) == json.loads(json.dumps(design))
    else:
        root.mkdir(parents=True)
        for name in ['runs','receipts','initial_inputs']:
            (root/name).mkdir()
        write_json(root/'design.json',design)
    start = time.monotonic()
    blocks=[]
    with (root/'.execution.lock').open('x') as lock:
        lock.write(datetime.now(timezone.utc).isoformat())
    try:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(run_block,args.stage,r,str(root)) for r in reps]
            for f in as_completed(futures):
                blocks.append(f.result())
                print(json.dumps({'completed_blocks':len(blocks),'planned_blocks':len(reps),
                    'completed_runs':sum(b['completed_runs'] for b in blocks),'elapsed_seconds':time.monotonic()-start}),flush=True)
        assert len({digest(b['fingerprints']) for b in blocks}) == len(reps)
        result={'status':'completed','stage':args.stage,'completed_runs':design['planned_runs'],
            'paired_blocks':len(blocks),'elapsed_seconds':time.monotonic()-start,
            'finished_utc':datetime.now(timezone.utc).isoformat(), 'blocks':sorted(blocks,key=lambda b:b['replication'])}
        write_json(root/'batch_manifest.json',result)
        print(json.dumps({k:v for k,v in result.items() if k!='blocks'}),flush=True)
    except Exception as error:
        write_json(root/'failure.json',{'type':type(error).__name__,'message':str(error)})
        raise
    finally:
        (root/'.execution.lock').unlink()


if __name__=='__main__':
    main()
