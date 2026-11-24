"""M5 verification: weighted aggregation, censoring, temporal conditions and safe paired batches."""
from dataclasses import replace, asdict
import csv
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from article6.m1 import Config, initialize, file_sha256
from article6.m4 import run_simulation
from article6.m4_io import result_fingerprint
from article6.m5_metrics import (IndicatorRules, DEFAULT_INDICATORS, FLOW_FIELDS, CLOSE_FIELDS,
    aggregate_window, derive_indicators, temporal_indicators, ratio)
from article6.m5_io import RunConfiguration, export_run, digest, run_identity
from article6.m5_batch import BatchConfiguration, run_batch, check_hashes
from tests.test_m2 import set_draw
from tests.test_m4 import social_fixture
from build_m5_configs import scenario, designs


def irules(**changes):
    return IndicatorRules({**DEFAULT_INDICATORS, **changes})


def row(month, **changes):
    r = {key: 0 for key in (*FLOW_FIELDS, *CLOSE_FIELDS)}
    r.update(month=month, reputation_at_close=.5, mean_current_satisfaction_active=.6,
             active_customers=month, wom_positive=1, wom_messages=1, wom_net=1,
             commercial_conversion=None, acquisitions_by_referral=int(month == 1))
    return {**r, **changes}


def small_config(n=5, name='test', horizon=15, **parameters):
    config = RunConfiguration()
    phase = config.model.service.commercial
    m1 = replace(phase.m1, parameters={**phase.m1.parameters, 'population-size': n,
                'community-count': 1, 'contacts-per-community': min(2, n), 'horizon-months': horizon, **parameters})
    return replace(config, model=replace(config.model, service=replace(config.model.service,
                   commercial=replace(phase, m1=m1, scenario_id=name))))


def config_for_env(env):
    config = RunConfiguration()
    phase = replace(config.model.service.commercial, m1=env.config)
    return replace(config, model=replace(config.model, service=replace(config.model.service, commercial=phase)))


def read_csv(path):
    with Path(path).open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


class IndicatorDefinitions(unittest.TestCase):
    def test_zero_denominator_is_missing_not_zero(self):
        self.assertIsNone(ratio(0, 0)); self.assertEqual(ratio(0, 3), 0.)

    def test_conversion_uses_pooled_offers_not_monthly_mean(self):
        rows = [row(1, transactions=1, offers=1), row(2, transactions=1, offers=9)]
        result = aggregate_window(rows, 1, 2)
        self.assertAlmostEqual(result['commercial_conversion'], .2)
        self.assertIsInstance(result['transactions'], int)

    def test_transaction_means_weight_by_transactions(self):
        rows = [row(1, transactions=1, initial_satisfaction_sum=.8, gap_sum=.1, value_sum=.7),
                row(2, transactions=3, initial_satisfaction_sum=.6, gap_sum=-.2, value_sum=1.)]
        result = aggregate_window(rows, 1, 2)
        self.assertAlmostEqual(result['mean_initial_satisfaction'], .35)
        self.assertAlmostEqual(result['mean_gap'], -.025)
        self.assertAlmostEqual(result['mean_realized_value'], .425)

    def test_states_are_final_close_not_sums(self):
        result = aggregate_window([row(1, acquired_customers=3), row(2, acquired_customers=5)], 1, 2)
        self.assertEqual(result['acquired_customers'], 5)
        self.assertEqual(result['active_customers'], 2)

    def test_no_observed_window_is_missing(self):
        result = aggregate_window([row(1)], 13, 36)
        self.assertEqual(result['months_observed'], 0)
        self.assertFalse(result['complete'])
        self.assertIsNone(result['transactions']); self.assertIsNone(result['commercial_conversion'])

    def test_partial_window_is_explicit(self):
        result = aggregate_window([row(i) for i in range(1, 7)], 1, 12)
        self.assertFalse(result['complete']); self.assertEqual(result['months_observed'], 6)
        self.assertEqual(result['observed_end_month'], 6)

    def test_window_boundaries_no_overlap(self):
        rows = [row(i, transactions=1) for i in range(1, 61)]
        windows = [aggregate_window(rows, a, b) for a, b in IndicatorRules().reporting_windows]
        self.assertEqual([r['transactions'] for r in windows], [12, 24, 24])
        self.assertEqual([r['active_customers'] for r in windows], [12, 36, 60])

    def test_active_person_month_average_separate_from_closing_average(self):
        result = aggregate_window([row(1, active_satisfaction_sum=.8, active_satisfaction_count=1,
                                       mean_current_satisfaction_active=.8),
                                   row(2, active_satisfaction_sum=.6, active_satisfaction_count=3,
                                       mean_current_satisfaction_active=.2)], 1, 2)
        self.assertAlmostEqual(result['mean_satisfaction_active_customer_months'], .35)
        self.assertEqual(result['mean_current_satisfaction_active'], .2)

    def test_invalid_indicator_parameters_and_windows(self):
        for changes in [{'fit_low_threshold': .7}, {'cohort_followup_months': 0}, {'growth_window_months': 1},
                        {'decline_min_months': 2.5}, {'growth_satisfaction_threshold': float('nan')}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError): irules(**changes)
        for windows in [(), ((1, 12), (12, 36)), ((13, 12),), ((0, 10),), ((1, 2, 3),)]:
            with self.subTest(windows=windows), self.assertRaises(ValueError): IndicatorRules(reporting_windows=windows)
        with self.assertRaises(ValueError): IndicatorRules({})

    def test_current_config_roundtrip_and_metadata_guard(self):
        config = RunConfiguration()
        self.assertEqual(RunConfiguration.from_dict(config.to_dict()).to_dict(), config.to_dict())
        data = config.to_dict(); data['m5_parameters']['cohort_followup_months']['source'] = 'unknown'
        with self.assertRaises(ValueError): RunConfiguration.from_dict(data)
        data = config.to_dict(); data['execution_mode'] = 'other'
        with self.assertRaises(ValueError): RunConfiguration.from_dict(data)


class TemporalConditions(unittest.TestCase):
    def test_growth_inclusive_thresholds(self):
        windows, flags = temporal_indicators([row(i) for i in range(1, 13)], IndicatorRules())
        self.assertTrue(flags[-1]['sustained_growth'])
        self.assertTrue(next(w for w in windows if w['kind'] == 'growth')['qualifies'])

    def test_growth_not_evaluable_before_twelve(self):
        _, flags = temporal_indicators([row(i) for i in range(1, 12)], IndicatorRules())
        self.assertTrue(all(f['sustained_growth'] is None for f in flags))

    def test_growth_missing_satisfaction_is_false(self):
        rows = [row(i) for i in range(1, 13)]; rows[4]['mean_current_satisfaction_active'] = None
        windows, flags = temporal_indicators(rows, IndicatorRules())
        self.assertFalse(flags[-1]['sustained_growth'])
        self.assertFalse(windows[-1]['satisfaction_observed'])

    def test_growth_requires_increase_not_stability(self):
        _, flags = temporal_indicators([row(i, active_customers=5) for i in range(1, 13)], IndicatorRules())
        self.assertFalse(flags[-1]['sustained_growth'])

    def test_growth_rejects_internal_drop(self):
        rows = [row(i) for i in range(1, 13)]; rows[4]['active_customers'] = 2
        _, flags = temporal_indicators(rows, IndicatorRules())
        self.assertFalse(flags[-1]['sustained_growth'])

    def test_growth_needs_referral_acquisition_not_just_access(self):
        _, flags = temporal_indicators([row(i, acquisitions_by_referral=0, new_referrals=1) for i in range(1, 13)], IndicatorRules())
        self.assertFalse(flags[-1]['sustained_growth'])

    def test_growth_wom_tie_is_not_positive_dominance(self):
        _, flags = temporal_indicators([row(i, wom_negative=1) for i in range(1, 13)], IndicatorRules())
        self.assertFalse(flags[-1]['sustained_growth'])

    def test_growth_reputation_and_satisfaction_each_required(self):
        for field, value in [('reputation_at_close', .49999), ('mean_current_satisfaction_active', .59999)]:
            rows = [row(i) for i in range(1, 13)]; rows[0][field] = value
            self.assertFalse(temporal_indicators(rows, IndicatorRules())[1][-1]['sustained_growth'])

    def test_decline_uses_month_before_window(self):
        rows = [row(1, active_customers=10)] + [row(i, reputation_at_close=.29, active_customers=5,
                  wom_negative=2, wom_positive=0) for i in range(2, 8)]
        windows, flags = temporal_indicators(rows, IndicatorRules())
        self.assertTrue(flags[-1]['persistent_decline'])
        qualifying = [w for w in windows if w['kind'] == 'decline' and w['qualifies']]
        self.assertEqual(qualifying[-1]['activity_baseline_month'], 1)
        self.assertEqual(qualifying[-1]['active_baseline'], 10)

    def test_decline_reputation_threshold_strict(self):
        rows = [row(1, active_customers=10)] + [row(i, reputation_at_close=.30, active_customers=5,
                  wom_negative=2, wom_positive=0) for i in range(2, 8)]
        self.assertFalse(temporal_indicators(rows, IndicatorRules())[1][-1]['persistent_decline'])

    def test_decline_evaluable_at_six_but_month_zero_baseline_is_zero(self):
        rows = [row(i, reputation_at_close=.1, active_customers=0, wom_negative=2, wom_positive=0) for i in range(1, 7)]
        _, flags = temporal_indicators(rows, IndicatorRules())
        self.assertIsNone(flags[4]['persistent_decline'])
        self.assertFalse(flags[5]['persistent_decline'])

    def test_decline_longer_than_six_can_qualify_when_six_does_not(self):
        rows = [row(1, active_customers=10)] + [row(i, reputation_at_close=.2, active_customers=8,
                 wom_positive=2 if i == 2 else 0, wom_negative=0) for i in range(2, 9)]
        rows[-1].update(active_customers=9, wom_negative=3)
        windows, flags = temporal_indicators(rows, IndicatorRules())
        self.assertTrue(flags[-1]['persistent_decline'])
        self.assertFalse(any(w['qualifies'] for w in windows if w['kind'] == 'decline' and w['months'] == 6))
        self.assertTrue(any(w['qualifies'] for w in windows if w['months'] == 7))

    def test_decline_components_export_missing_conversion_without_using_it(self):
        rows = [row(1, active_customers=10)] + [row(i, reputation_at_close=.2, active_customers=5,
                  wom_negative=2, wom_positive=0) for i in range(2, 8)]
        window = [w for w in temporal_indicators(rows, IndicatorRules())[0] if w['qualifies']][0]
        self.assertIsNone(window['conversion_first']); self.assertIsNone(window['conversion_last'])

    def test_time_gaps_rejected(self):
        with self.assertRaises(ValueError): temporal_indicators([row(1), row(3)], IndicatorRules())


class IntegratedIndicators(unittest.TestCase):
    def test_cohort_at_twelve_distinct_from_continuity(self):
        env = set_draw(social_fixture(n=1), 0, 13, 'conversation', 0.)
        results = run_simulation(env, 13)
        data = derive_indicators(env, results)
        cohort = data['cohorts'][0]
        self.assertEqual(cohort['activity_share'], 1.)
        self.assertEqual(cohort['continuous_activity_share'], 0.)
        self.assertEqual(cohort['monthly_purchase_continuity_share'], 0.)
        self.assertEqual(data['summary']['reactivations'], 1)

    def test_cohort_censoring_before_month_thirteen(self):
        env = social_fixture(n=1)
        data = derive_indicators(env, run_simulation(env, 12))
        self.assertEqual(data['cohorts'][0]['status'], 'right_censored')
        self.assertIsNone(data['cohorts'][0]['active_at_followup'])
        self.assertIsNone(data['summary']['cohort_activity_share_weighted'])
        self.assertEqual(data['summary']['cohort_right_censored_customers'], 1)

    def test_observed_inactive_cohort_is_zero_not_missing(self):
        env = social_fixture(n=1)
        data = derive_indicators(env, run_simulation(env, 13))
        self.assertEqual(data['cohorts'][0]['status'], 'observed')
        self.assertEqual(data['cohorts'][0]['activity_share'], 0.)

    def test_continuous_activity_distinct_from_monthly_purchases(self):
        env = social_fixture(n=1)
        for month in [4, 7, 10, 13]: env = set_draw(env, 0, month, 'conversation', 0.)
        cohort = derive_indicators(env, run_simulation(env, 13))['cohorts'][0]
        self.assertEqual(cohort['continuous_activity_share'], 1.)
        self.assertEqual(cohort['monthly_purchase_continuity_share'], 0.)

    def test_empty_cohort_denominator_zero(self):
        env = social_fixture(n=1)
        data = derive_indicators(env, run_simulation(env, 14))
        cohort = data['cohorts'][1]
        self.assertEqual(cohort['cohort_size'], 0); self.assertTrue(cohort['followup_observed'])
        self.assertIsNone(cohort['activity_share'])

    def test_no_activity_no_false_growth_or_means(self):
        env = social_fixture(hours=0.)
        data = derive_indicators(env, run_simulation(env, 15))
        self.assertFalse(data['summary']['growth_observed'])
        for key in ['mean_gap', 'mean_initial_satisfaction', 'commercial_conversion', 'mean_current_satisfaction_active', 'capacity_utilization']:
            self.assertIsNone(data['summary'][key])

    def test_metrics_do_not_modify_simulation(self):
        env = social_fixture(); results = run_simulation(env, 3)
        before = result_fingerprint(results)
        a = derive_indicators(env, results)
        b = derive_indicators(env, results, irules(fit_low_threshold=.2, growth_satisfaction_threshold=.9))
        self.assertEqual(result_fingerprint(results), before)
        self.assertEqual(a['summary']['transactions'], b['summary']['transactions'])

    def test_fit_categories_true_fit_and_strict_boundaries(self):
        for fit, band in [(.2999, 'low'), (.3, 'intermediate'), (.5999, 'intermediate'), (.6, 'high')]:
            env = social_fixture(n=1)
            env = replace(env, config=replace(env.config, parameters={**env.config.parameters, 'fit-min': fit, 'fit-max': fit}),
                          customers=(replace(env.customers[0], fit=fit),))
            data = derive_indicators(env, run_simulation(env, 1))
            self.assertEqual(data['summary']['transactions'], 1)
            self.assertEqual(data['summary'][band + '_fit_sales'], 1)

    def test_hours_no_double_count_of_delivery_reservations(self):
        env = social_fixture(n=1)
        data = derive_indicators(env, run_simulation(env, 2))
        for r in data['monthly']:
            self.assertAlmostEqual(sum(r['hours_' + a] for a in ['contact','diagnosis','offer','delivery','followup','recovery']), r['spent_hours'])
        self.assertEqual(data['monthly'][0]['hours_delivery'], 1.)

    def test_recovery_failures_not_confused_with_omissions(self):
        env = social_fixture(n=1, problem=True)
        data = derive_indicators(env, run_simulation(env, 2))
        self.assertEqual(data['summary']['followups_omitted_expired'], 1)
        self.assertEqual(data['summary']['recovery_failures'], 0)

    def test_equal_capabilities_labels_identical_full_dynamics(self):
        config = small_config(n=20, **{'low-capability': .5, 'high-capability': .5})
        phase = config.model.service.commercial
        outputs = []
        for profile in ['P1', 'P8']:
            env = initialize(replace(phase.m1, profile_id=profile))
            results = run_simulation(env, 15)
            outputs.append((result_fingerprint(results), derive_indicators(env, results)))
        self.assertEqual(outputs[0], outputs[1])

    def test_horizon_sixty_cohort_48_eligible_49_censored(self):
        env = social_fixture(n=1)
        for month in range(2, 61): env = set_draw(env, 0, month, 'conversation', 0.)
        data = derive_indicators(env, run_simulation(env, 60))
        self.assertTrue(data['cohorts'][47]['followup_observed'])
        self.assertFalse(data['cohorts'][48]['followup_observed'])
        self.assertTrue(data['summary']['horizon_complete'])
        self.assertEqual(data['summary']['pending_followups'], 1)

    def test_invalid_empty_or_nonconsecutive_results(self):
        env = social_fixture(n=1); results = run_simulation(env, 2)
        for bad in [(), results[1:]]:
            with self.assertRaises(ValueError): derive_indicators(env, bad)


class ExportAndBatch(unittest.TestCase):
    def test_design_counts_and_distinct_replication_ranges(self):
        configs = designs()
        for name, count in [('pilot', 80), ('main', 800), ('complexity', 2400)]:
            batch = BatchConfiguration.from_dict(configs['m5_' + name + '.json'])
            self.assertEqual(len(list(batch.runs())), count)
        pilot = BatchConfiguration.from_dict(configs['m5_pilot.json'])
        main = BatchConfiguration.from_dict(configs['m5_main.json'])
        self.assertFalse(set(pilot.replications) & set(main.replications))

    def test_main_exact_subset_of_complexity_configs(self):
        configs = designs()
        main = {run_identity(c)['run_id']: c.to_dict() for c in BatchConfiguration.from_dict(configs['m5_main.json']).runs()}
        complexity = {run_identity(c)['run_id']: c.to_dict() for c in BatchConfiguration.from_dict(configs['m5_complexity.json']).runs()}
        self.assertTrue(all(complexity[k] == v for k, v in main.items()))

    def test_invalid_design_duplicate_profiles_reps_scenarios_or_stage(self):
        config = small_config()
        for changes in [{'profiles': ('P1','P1')}, {'profiles': ('P9',)}, {'replications': (1,1)},
                        {'scenarios': (config,config)}, {'months': 16}, {'purpose': 'pilot'}]:
            args = {'scenarios': (config,), 'profiles': ('P1',), 'months': 3, **changes}
            with self.subTest(args=changes), self.assertRaises(ValueError): BatchConfiguration(**args)

    def test_fixed_seed_overrides_cannot_fake_independent_replications(self):
        config = small_config(); phase = config.model.service.commercial
        config = replace(config, model=replace(config.model, service=replace(config.model.service,
                         commercial=replace(phase, m1=replace(phase.m1, seed_overrides={'network': 42})))))
        with self.assertRaises(ValueError): BatchConfiguration((config,), replications=(1,2))

    def test_batch_roundtrip_and_export_policy_guard(self):
        batch = BatchConfiguration((small_config(),), months=3)
        self.assertEqual(BatchConfiguration.from_dict(batch.to_dict()), batch)
        data = batch.to_dict(); data['trace_policy'] = 'none'
        with self.assertRaises(ValueError): BatchConfiguration.from_dict(data)

    def test_batch_shared_inputs_and_complete_identifiers(self):
        batch = BatchConfiguration((small_config(),), profiles=('P1','P8'), replications=(1,2), months=3)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'batch'; manifest = run_batch(batch, root)
            self.assertEqual(manifest['completed_runs'], 4)
            self.assertEqual(len(list((root / 'initial_inputs').iterdir())), 2)
            self.assertEqual(len(read_csv(root / 'runs.csv')), 4)
            self.assertEqual(len(read_csv(root / 'monthly.csv')), 12)
            self.assertEqual(len(read_csv(root / 'summary.csv')), 4)
            self.assertEqual(manifest['paired_blocks_verified'], 2)
            self.assertTrue(all(r['model_version'] == '0.6.0' for r in read_csv(root / 'summary.csv')))

    def test_resume_preserves_completed_files_and_verifies_all(self):
        batch = BatchConfiguration((small_config(),), profiles=('P1','P8'), months=2)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'batch'; run_batch(batch, root)
            before = {str(p): file_sha256(p) for p in (root / 'runs').rglob('*') if p.is_file()}
            with patch('article6.m5_batch.run_simulation', side_effect=AssertionError('must not rerun')):
                manifest = run_batch(batch, root, resume=True)
            self.assertEqual(manifest['skipped_verified_on_last_invocation'], 2)
            self.assertTrue(all(file_sha256(Path(p)) == h for p,h in before.items()))

    def test_existing_destination_requires_explicit_resume(self):
        batch = BatchConfiguration((small_config(),), profiles=('P1',), months=1)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'batch'; run_batch(batch, root)
            with self.assertRaises(FileExistsError): run_batch(batch, root)
            with self.assertRaises(FileNotFoundError): run_batch(batch, Path(d)/'missing', resume=True)

    def test_resume_rejects_changed_config(self):
        batch = BatchConfiguration((small_config(),), profiles=('P1',), months=1)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'batch'; run_batch(batch, root)
            with self.assertRaises(ValueError): run_batch(replace(batch, months=2), root, resume=True)

    def test_resume_rejects_tampered_run(self):
        batch = BatchConfiguration((small_config(),), profiles=('P1',), months=1)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'batch'; run_batch(batch, root)
            path = next((root / 'runs').glob('*/summary.csv')); path.write_text('corrupted')
            with self.assertRaises(ValueError): run_batch(batch, root, resume=True)

    def test_resume_rejects_tampered_shared_inputs(self):
        batch = BatchConfiguration((small_config(),), profiles=('P1',), months=1)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'batch'; run_batch(batch, root)
            next((root/'initial_inputs').glob('*/market_initial.csv')).write_text('corrupted')
            with self.assertRaises(ValueError): run_batch(batch, root, resume=True)

    def test_failure_retained_and_resume_retries_only_incomplete_run(self):
        batch = BatchConfiguration((small_config(),), profiles=('P1','P8'), months=1)
        actual = run_simulation
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'batch'
            calls = []
            def interrupted(env, *args):
                calls.append(env.config.profile_id)
                if env.config.profile_id == 'P8': raise RuntimeError('controlled interruption')
                return actual(env, *args)
            with patch('article6.m5_batch.run_simulation', side_effect=interrupted):
                with self.assertRaises(RuntimeError): run_batch(batch, root)
            self.assertEqual(len(list((root/'runs').iterdir())), 1)
            self.assertTrue(list((root/'attempts').glob('failure_*.json')))
            result = run_batch(batch, root, resume=True)
            self.assertEqual(result['completed_runs'], 2); self.assertEqual(result['skipped_verified_on_last_invocation'], 1)

    def test_reuse_verified_runs_avoids_duplicate_simulation(self):
        a, b = small_config(name='reference_C050'), small_config(name='reference_C080', **{'product-complexity': .8})
        first = BatchConfiguration((a,), profiles=('P1','P8'), months=1)
        second = replace(first, scenarios=(a,b))
        with tempfile.TemporaryDirectory() as d:
            origin, target = Path(d)/'main', Path(d)/'complexity'
            run_batch(first, origin)
            with patch('article6.m5_batch.run_simulation', wraps=run_simulation) as execute:
                result = run_batch(second, target, reuse_completed_from=origin)
            self.assertEqual(execute.call_count, 2)
            self.assertEqual(result['reused_from_other_batch'], 2)
            for p in (origin/'runs').rglob('*'):
                if p.is_file(): self.assertEqual(p.read_bytes(), (target/'runs'/p.relative_to(origin/'runs')).read_bytes())

    def test_lock_not_silently_broken(self):
        batch = BatchConfiguration((small_config(),), profiles=('P1',), months=1)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'batch'; run_batch(batch,root); (root/'.batch.lock').write_text('another process')
            with self.assertRaises(FileExistsError): run_batch(batch,root,resume=True)
            self.assertEqual((root/'.batch.lock').read_text(),'another process')

    def test_checksum_paths_cannot_escape_root(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'root'; root.mkdir(); p=Path(d)/'outside';p.write_text('outside')
            with self.assertRaises(ValueError): check_hashes(root, {'../outside':file_sha256(p)})

    def test_single_export_nulls_headers_and_indicators(self):
        env = social_fixture(n=1,hours=0.)
        config = config_for_env(env)
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'run';export_run(env,config,run_simulation(env,2),target)
            summary=read_csv(target/'summary.csv')[0]
            self.assertEqual(summary['commercial_conversion'],'');self.assertEqual(summary['transactions'],'0')
            self.assertEqual(summary['growth_observed'],'')
            self.assertTrue((target/'reputation_events.csv').exists())
            self.assertFalse(read_csv(target/'secondary_windows.csv'))
            self.assertFalse(read_csv(target/'transactions.csv'))
            self.assertFalse(json.loads((target/'manifest.json').read_text())['full_model_pilot'])
            with self.assertRaises(FileExistsError): export_run(env,config,run_simulation(env,2),target)

    def test_source_mismatch_rejected_before_export(self):
        env=social_fixture(n=1)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): export_run(env,RunConfiguration(),run_simulation(env,1),Path(d)/'run')


if __name__ == '__main__':
    unittest.main()
