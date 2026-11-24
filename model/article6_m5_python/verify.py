"""Verify M1–M4 with regression, social-event accounting and integrated evidence."""
import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import time
import unittest
import numpy as np
import networkx as nx
from article6.m1 import Config, initialize, file_sha256
from article6.m2 import run_commercial_phase
from article6.m2_io import result_fingerprint
from article6.m3_rules import ServiceRules
from article6.m4_rules import VERSION, SocialRules
from article6.m4 import run_simulation
from article6.m4_io import result_fingerprint as m4_fingerprint
from article6.m3 import run_diagnostic
from article6.m3_io import diagnostic_fingerprint


class RecordingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = {}

    def record(self, test, status, error=''):
        key = test.id()
        old = self.records.get(key)
        self.records[key] = {'test': key, 'status': status,
                             'error': (old['error'] + '\n' if old and old['error'] else '') + error}

    def addSuccess(self, test):
        super().addSuccess(test)
        self.record(test, 'passed')

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(test, 'failed', self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self.record(test, 'failed', self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.record(test, 'skipped', reason)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.record(test, 'failed', self._exc_info_to_string(err, subtest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    root = Path(__file__).resolve().parent
    start = time.monotonic()
    suite = unittest.defaultTestLoader.discover('tests', pattern='test_*.py', top_level_dir='.')
    with (args.output / 'tests.log').open('w', encoding='utf-8') as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2, resultclass=RecordingResult).run(suite)
    records = list(result.records.values())
    source = [p for folder in ['article6', 'tests'] for p in (root / folder).glob('*.py')]
    source += [root / 'verify.py', root / 'run_m2.py', root / 'run_m3.py', root / 'run_m4.py']
    summary = {'model_version': VERSION, 'specification_version': '0.1',
               'scope': 'M1-M4 integrated verification; not the experimental pilot',
               'tests': result.testsRun, 'passed': sum(r['status'] == 'passed' for r in records),
               'failed': sum(r['status'] == 'failed' for r in records),
               'failure_events': len(result.failures) + len(result.errors), 'skipped': len(result.skipped),
               'M1_tests': sum('.test_m1.' in r['test'] for r in records),
               'M2_tests': sum('.test_m2.' in r['test'] for r in records),
               'M3_tests': sum('.test_m3.' in r['test'] for r in records),
               'M4_tests': sum('.test_m4.' in r['test'] for r in records),
               'duration_seconds': time.monotonic() - start,
               'created_utc': datetime.now(timezone.utc).isoformat(),
               'python': platform.python_version(), 'numpy': np.__version__, 'networkx': nx.__version__,
               'results': records,
               'source_sha256': {str(p.relative_to(root)): file_sha256(p) for p in sorted(source)},
               'config_sha256': file_sha256(root / 'config/m4_baseline.json'),
               'specification_sha256': file_sha256(root / 'docs/Article_6_Especificacion_minima_v0.1.md')}
    if result.wasSuccessful():
        from tests.test_m1 import MigrationChecks
        summary['netlogo_import_metrics'] = MigrationChecks.reference.metrics()
        summary['profile_input_fingerprints'] = {}
        summary['profile_phase_fingerprints'] = {}
        summary['profile_phase_checks'] = {}
        summary['profile_M3_checks'] = {}
        summary['profile_M3_fingerprints'] = {}
        (args.output / 'profile_traces').mkdir()
        for profile in [f'P{i}' for i in range(1, 9)]:
            env = initialize(Config(profile_id=profile))
            phase = run_commercial_phase(env)
            summary['profile_input_fingerprints'][profile] = env.fingerprints()
            summary['profile_phase_fingerprints'][profile] = result_fingerprint(phase)
            summary['profile_phase_checks'][profile] = phase.summary()
            diagnostic = run_diagnostic(env, 3)
            summary['profile_M3_checks'][profile] = [month.summary for month in diagnostic]
            summary['profile_M3_fingerprints'][profile] = diagnostic_fingerprint(diagnostic)
            (args.output / 'profile_traces' / (profile + '.json')).write_text(
                json.dumps([asdict(month) for month in diagnostic], indent=2) + '\n', encoding='utf-8')
        from tests.test_m3 import service_fixture, next_month, with_hours
        from tests.test_m2 import set_draw
        (args.output / 'controlled_service_cases').mkdir()
        summary['controlled_service_outcomes'] = {}
        cases = ['success', 'failure', 'followup_omitted', 'followup_blocked', 'recovery_omitted', 'recovery_blocked', 'not_eligible']
        for name in cases:
            env, rules, first = service_fixture(problem=name != 'not_eligible')
            if name == 'failure': env = set_draw(env, 0, 2, 'recovery_success', .99)
            if name == 'followup_omitted': env = set_draw(env, 0, 2, 'followup', .99)
            if name == 'followup_blocked': env = with_hours(env, 0.)
            if name == 'recovery_omitted': env = set_draw(env, 0, 2, 'recovery_attempt', .99)
            if name == 'recovery_blocked': env = with_hours(env, .3125)
            second = next_month(env, first, rules)
            event = asdict(second.service_events[0])
            summary['controlled_service_outcomes'][name] = event
            evidence = {'kind': 'scripted verification fixture', 'case': name,
                        'reproduction': 'tests.test_m3.service_fixture and verify.py case loop',
                        'commercial_parameters': rules.catalog(), 'service_parameters': ServiceRules().catalog(),
                        'month_1_environment': first.commercial.total_hours,
                        'month_2_config': env.config.to_dict(),
                        'month_1': asdict(first), 'month_2': asdict(second)}
            (args.output / 'controlled_service_cases' / (name + '.json')).write_text(json.dumps(evidence, indent=2) + '\n')
        summary['profile_M4_checks'] = {}
        summary['profile_M4_fingerprints'] = {}
        (args.output / 'profile_M4_traces').mkdir()
        for profile in [f'P{i}' for i in range(1, 9)]:
            integrated = run_simulation(initialize(Config(profile_id=profile)), 6)
            summary['profile_M4_checks'][profile] = [r.summary for r in integrated]
            summary['profile_M4_fingerprints'][profile] = m4_fingerprint(integrated)
            (args.output / 'profile_M4_traces' / (profile + '.json')).write_text(
                json.dumps([asdict(r) for r in integrated], indent=2) + '\n', encoding='utf-8')
        from tests.test_m4 import social_fixture, manual_social_case, close_case, social_rules
        cases = {}
        env = set_draw(social_fixture(), 1, 2, 'conversation', 0.)
        cases['positive_referral_next_month'] = run_simulation(env, 2)
        cases['negative_without_access'] = run_simulation(social_fixture(problem=True), 2)
        cases['aggregate_trust_clip_once'] = (close_case(manual_social_case((.9, .1), trust=.95)),)
        cases['duplicate_consents_one_origin'] = (close_case(manual_social_case((.9, .8))),)
        env = social_fixture(problem=True)
        for process in ['followup', 'recovery_attempt', 'recovery_success']:
            env = set_draw(env, 0, 2, process, 0.)
        cases['recovery_changes_current_wom'] = run_simulation(env, 2)
        cases['repurchase_resets_episode'] = run_simulation(set_draw(social_fixture(), 0, 2, 'conversation', 0.), 2)
        cases['wom_disabled'] = run_simulation(social_fixture(), 3, social_rules=social_rules(wom_enabled=False))
        cases['no_social_edges'] = run_simulation(social_fixture(edges=[]), 3)
        summary['controlled_social_cases'] = {}
        (args.output / 'controlled_social_cases').mkdir()
        for name, runs in cases.items():
            evidence = {'kind': 'controlled verification fixture; not experimental data', 'case': name,
                        'reproduction': 'verify.py and tests.test_m4',
                        'constructed_post_delivery_scores': name in {'aggregate_trust_clip_once', 'duplicate_consents_one_origin'},
                        'results': [asdict(r) for r in runs]}
            (args.output / 'controlled_social_cases' / (name + '.json')).write_text(json.dumps(evidence, indent=2) + '\n')
            summary['controlled_social_cases'][name] = [r.summary for r in runs]
        horizon = run_simulation(initialize(Config(profile_id='P8')), 60)
        final = horizon[-1].state
        pending = [s for s in final.core.transaction_states if s.followup_status == 'pending']
        horizon_checks = {
            'months': len(horizon), 'all_months_closed': all(r.summary['month_closed'] for r in horizon),
            'max_spent_hours': max(r.summary['spent_hours'] for r in horizon),
            'one_purchase_per_person_month': len({(t.customer_id, t.month) for t in final.core.transactions}) == len(final.core.transactions),
            'one_message_per_sender_month': all(len({e.sender_id for e in r.wom_events}) == len(r.wom_events) for r in horizon),
            'no_early_referral_purchase': all(a.month >= a.access_effective_month for r in horizon for a in r.acquisition_records if a.access_effective_month),
            'pending_due_61_only': all(s.followup_due_month == 61 for s in pending),
            'pending_count': len(pending), 'transactions': len(final.core.transactions),
            'wom_messages': sum(len(r.wom_events) for r in horizon),
            'referrals': len(final.referrals), 'fingerprint': m4_fingerprint(horizon),
            'final_month': horizon[-1].summary,
        }
        for key in ['all_months_closed', 'one_purchase_per_person_month', 'one_message_per_sender_month', 'no_early_referral_purchase', 'pending_due_61_only']:
            if not horizon_checks[key]: raise AssertionError(key)
        if horizon_checks['max_spent_hours'] > 40 + 1e-9: raise AssertionError('Horizon exceeds capacity')
        summary['native_horizon_verification_P8_r1'] = horizon_checks
        (args.output / 'horizon_P8_r1_monthly.json').write_text(json.dumps([r.summary for r in horizon], indent=2) + '\n')
        (args.output / 'horizon_P8_r1_final_state.json').write_text(json.dumps(asdict(final), indent=2) + '\n')
    (args.output / 'verification_results.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    with (args.output / 'verification_results.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['test', 'status', 'error'])
        writer.writeheader()
        writer.writerows(records)
    print(json.dumps({key: summary[key] for key in ['tests', 'M1_tests', 'M2_tests', 'M3_tests', 'M4_tests', 'passed', 'failed', 'skipped', 'duration_seconds']}, indent=2))
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == '__main__':
    main()
