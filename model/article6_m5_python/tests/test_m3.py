"""M3 verification using hand calculations, controlled histories and integrated traces."""
from dataclasses import asdict, replace
import csv
import json
import math
from pathlib import Path
import tempfile
import unittest
import numpy as np

from article6.m1 import Config, DEFAULTS, initialize
from article6.m2 import TimeBudget, run_commercial_phase, initial_context
from article6.m2_rules import Rules, make_offer
from article6.m3_rules import (ServiceRules, DEFAULT_SERVICE_RULES, delivery_outcome, satisfaction,
                               experience, recovery_eligible, recovered_satisfaction)
from article6.m3 import (initial_state, hold_social_inputs_for_verification, run_month, run_diagnostic)
from article6.m3_io import ServiceConfiguration, export_diagnostic, diagnostic_fingerprint
from tests.test_m2 import fixture, set_draw, rules


def srules(**changes):
    return ServiceRules({**DEFAULT_SERVICE_RULES, **changes})


def outcome(**changes):
    args = dict(need=.5, fit=.6, quality=.8, complexity=.5, knowledge=.3, promise=.2,
                price_burden=.4, u_error=.99, u_severity=.5, u_value=.5,
                commercial_rules=Rules(), service_rules=ServiceRules())
    return delivery_outcome(**{**args, **changes})


def service_fixture(problem=True, n=1):
    env = fixture(n, draws={'conversation': .999999, 'delivery_error': 0. if problem else .99,
                           'delivery_severity': .99, 'delivery_value': .5,
                           'followup': 0., 'recovery_attempt': 0., 'recovery_success': 0.})
    for i in range(n):
        env = set_draw(env, i, 1, 'conversation', 0.)
    commercial = Rules()
    first = run_month(env, initial_state(env), commercial)
    return env, commercial, first


def next_month(env, result, commercial=None, service=None):
    return run_month(env, hold_social_inputs_for_verification(result.state), commercial, service)


def with_hours(env, hours):
    return replace(env, config=replace(env.config, parameters={**env.config.parameters, 'monthly-hours': hours}))


class DeliveryCalculations(unittest.TestCase):
    def test_no_error_hand_calculation(self):
        d = outcome()
        self.assertAlmostEqual(d.operational_efficiency, .65)
        self.assertAlmostEqual(d.service_error_probability, .083)
        self.assertAlmostEqual(d.potential_value, .156)
        self.assertEqual(d.error_severity, 'none')
        self.assertEqual(d.loss_fraction, 0.)
        self.assertAlmostEqual(d.realized_value, .156)
        self.assertAlmostEqual(d.gap, .044)
        self.assertAlmostEqual(d.initial_satisfaction, .4872)

    def test_minor_error_hand_calculation(self):
        d = outcome(u_error=0., u_severity=.74999)
        self.assertTrue(d.service_error)
        self.assertEqual(d.error_severity, 'minor')
        self.assertEqual(d.loss_fraction, .15)
        self.assertAlmostEqual(d.realized_value, .1326)
        self.assertAlmostEqual(d.initial_satisfaction, .45912)

    def test_major_error_at_severity_threshold(self):
        d = outcome(u_error=0., u_severity=.75)
        self.assertEqual(d.error_severity, 'major')
        self.assertEqual(d.loss_fraction, .45)
        self.assertAlmostEqual(d.realized_value, .0858)
        self.assertAlmostEqual(d.initial_satisfaction, .40296)

    def test_error_bernoulli_is_strict(self):
        probability = .02 + .18 * .5 * (1 - .3)
        self.assertFalse(outcome(u_error=probability).service_error)
        self.assertTrue(outcome(u_error=probability - 1e-12).service_error)

    def test_delivery_noise_and_clip(self):
        self.assertEqual(outcome(u_value=0.).delivery_factor, .9)
        self.assertEqual(outcome(u_value=.5).delivery_factor, 1.)
        self.assertAlmostEqual(outcome(u_value=.999).realized_value, .156 * 1.0998)
        d = outcome(need=1., fit=1., quality=1., knowledge=1., u_value=.999)
        self.assertEqual(d.realized_value, 1.)

    def test_quality_need_or_fit_zero_gives_zero_value(self):
        for name in ['quality', 'need', 'fit']:
            with self.subTest(name=name):
                d = outcome(**{name: 0.}, u_error=0., u_severity=.99)
                self.assertEqual(d.realized_value, 0.)

    def test_signed_gap_hand_cases(self):
        for promise, gap, sat in [(.5, 0., .66), (.7, .2, .5), (.3, -.2, .7)]:
            found_gap, found_sat = satisfaction(promise, .5, .4, ServiceRules())
            self.assertAlmostEqual(found_gap, gap)
            self.assertAlmostEqual(found_sat, sat)

    def test_satisfaction_bounds_and_missing_experience(self):
        self.assertEqual(satisfaction(1., 0., .6, ServiceRules())[1], 0.)
        self.assertEqual(satisfaction(0., 1., 0., ServiceRules())[1], 1.)
        self.assertIsNone(experience(None, ServiceRules()))

    def test_experience_thresholds(self):
        expected = [(0., 'dissatisfied'), (.39999, 'dissatisfied'), (.4, 'neutral'),
                    (.59999, 'neutral'), (.6, 'satisfied'), (1., 'satisfied')]
        for value, label in expected:
            self.assertEqual(experience(value, ServiceRules()), label)

    def test_recovery_eligibility_uses_initial_satisfaction_and_strict_gap(self):
        r = ServiceRules()
        self.assertFalse(recovery_eligible(.4, True, .8, r))
        self.assertFalse(recovery_eligible(.399, False, .2, r))
        self.assertTrue(recovery_eligible(.399, False, .200001, r))
        self.assertTrue(recovery_eligible(.399, True, -.1, r))

    def test_recovery_improvement_and_cap(self):
        self.assertAlmostEqual(recovered_satisfaction(.3, .8, ServiceRules()), .46)
        self.assertAlmostEqual(recovered_satisfaction(.39, 1., ServiceRules()), .59)
        self.assertEqual(recovered_satisfaction(.39, 1., srules(recovery_satisfaction_cap=.5)), .5)
        self.assertEqual(recovered_satisfaction(.3, 0., ServiceRules()), .3)

    def test_service_prediction_shares_M2_error_parameters(self):
        r = rules(minor_error_probability=.6, minor_error_loss=.2, major_error_loss=.4)
        o = make_offer(.3, .3, .3, .5, .6, .8, .5, .5, r)
        d = outcome(u_error=0., u_severity=.7, commercial_rules=r)
        self.assertEqual(o.operational_efficiency, d.operational_efficiency)
        self.assertEqual(o.service_error_probability, d.service_error_probability)
        self.assertAlmostEqual(o.expected_conditional_loss, .28)
        self.assertEqual(d.loss_fraction, .4)

    def test_complexity_zero_removes_knowledge_from_delivery(self):
        a, b = outcome(complexity=0., knowledge=0.), outcome(complexity=0., knowledge=1.)
        self.assertEqual(a, b)
        self.assertEqual(a.operational_efficiency, 1.)
        self.assertEqual(a.service_error_probability, .02)

    def test_invalid_delivery_arguments_rejected(self):
        for changes in [{'need': -1.}, {'u_value': 1.}, {'u_error': float('nan')},
                        {'price_burden': -1.}, {'promise': 1.1}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                outcome(**changes)


class FollowupAndRecovery(unittest.TestCase):
    def test_only_previous_month_transactions_are_due(self):
        env, r, first = service_fixture()
        self.assertEqual(first.service_events, ())
        self.assertEqual(first.state.transaction_states[0].followup_due_month, 2)
        second = next_month(env, first, r)
        self.assertEqual([e.transaction_id for e in second.service_events], ['m1:c0'])
        self.assertEqual(second.service_events[0].month, 2)

    def test_success_preserves_initial_transaction_and_increases_current_satisfaction(self):
        env, r, first = service_fixture()
        historical = asdict(first.state.transactions[0])
        initial = historical['initial_satisfaction']
        self.assertLess(initial, .4)
        second = next_month(env, first, r)
        event = second.service_events[0]
        self.assertEqual(event.recovery_outcome, 'succeeded')
        self.assertAlmostEqual(event.satisfaction_after, initial + .06)
        self.assertEqual(asdict(second.state.transactions[0]), historical)
        self.assertAlmostEqual(second.state.customers[0].last_satisfaction, initial + .06)
        self.assertEqual(event.recovery_hours, .5)

    def test_failed_recovery_still_pays_and_preserves_satisfaction(self):
        env, r, first = service_fixture()
        env = set_draw(env, 0, 2, 'recovery_success', .999)
        event = next_month(env, first, r).service_events[0]
        self.assertEqual(event.recovery_outcome, 'failed')
        self.assertEqual(event.recovery_hours, .5)
        self.assertEqual(event.satisfaction_before, event.satisfaction_after)

    def test_recovery_success_bernoulli_is_strict(self):
        env, r, first = service_fixture()
        env = set_draw(env, 0, 2, 'recovery_success', .25 + .65 * .3)
        self.assertEqual(next_month(env, first, r).service_events[0].recovery_outcome, 'failed')

    def test_followup_does_not_automatically_improve_satisfaction(self):
        env, r, first = service_fixture(problem=False)
        event = next_month(env, first, r).service_events[0]
        self.assertEqual(event.followup_outcome, 'completed')
        self.assertFalse(event.recovery_eligible)
        self.assertEqual(event.recovery_outcome, 'not_eligible')
        self.assertEqual(event.recovery_hours, 0.)
        self.assertEqual(event.satisfaction_before, event.satisfaction_after)

    def test_followup_omitted_at_equal_probability_and_expires(self):
        env, r, first = service_fixture()
        env = set_draw(env, 0, 2, 'followup', .2 + .6 * .3)
        second = next_month(env, first, r)
        event = second.service_events[0]
        self.assertEqual(event.followup_outcome, 'omitted_expired')
        self.assertIsNone(event.recovery_eligible)
        self.assertEqual(event.followup_hours, 0.)
        third = next_month(env, second, r)
        self.assertEqual(third.service_events, ())
        self.assertEqual(third.state.transaction_states[0].followup_status, 'omitted_expired')

    def test_followup_blocked_has_no_cost_and_expires(self):
        env, r, first = service_fixture()
        env = with_hours(env, 0.)
        second = next_month(env, first, r)
        self.assertEqual(second.service_events[0].followup_outcome, 'blocked_expired')
        self.assertEqual(second.commercial.spent_hours, 0.)
        self.assertEqual(next_month(env, second, r).service_events, ())

    def test_recovery_blocked_after_paid_followup(self):
        env, r, first = service_fixture()
        event = next_month(with_hours(env, .3125), first, r).service_events[0]
        self.assertEqual(event.followup_outcome, 'completed')
        self.assertEqual(event.followup_hours, .3125)
        self.assertEqual(event.recovery_outcome, 'blocked_time')
        self.assertEqual(event.recovery_hours, 0.)
        self.assertIsNone(event.u_recovery_success)
        self.assertEqual(event.satisfaction_before, event.satisfaction_after)

    def test_recovery_attempt_omitted_at_equal_probability(self):
        env, r, first = service_fixture()
        env = set_draw(env, 0, 2, 'recovery_attempt', .3)
        event = next_month(env, first, r).service_events[0]
        self.assertEqual(event.recovery_outcome, 'not_attempted_draw')
        self.assertEqual(event.recovery_hours, 0.)
        self.assertIsNone(event.u_recovery_success)

    def test_one_recovery_per_transaction(self):
        env, r, first = service_fixture()
        second = next_month(env, first, r)
        third = next_month(env, second, r)
        self.assertEqual(len(second.service_events), 1)
        self.assertEqual(third.service_events, ())
        self.assertEqual(second.state.transaction_states, third.state.transaction_states)

    def test_service_priority_order_and_tie_breaking(self):
        env, r, first = service_fixture(n=3)
        env = set_draw(env, 2, 2, 'priority_followup', .1)
        second = next_month(env, first, r)
        self.assertEqual([e.customer_id for e in second.service_events], [2, 0, 1])

    def test_recovery_competes_with_next_followup_for_time(self):
        env, r, first = service_fixture(n=2)
        second = next_month(with_hours(env, .9), first, r)
        self.assertEqual(second.service_events[0].recovery_outcome, 'succeeded')
        self.assertEqual(second.service_events[1].followup_outcome, 'blocked_expired')
        self.assertAlmostEqual(second.commercial.spent_hours, .8125)

    def test_service_is_before_contacts_and_does_not_add_fatigue(self):
        env, r, first = service_fixture()
        second = next_month(env, first, r)
        self.assertEqual([e.activity for e in second.commercial.time_events[:3]], ['followup', 'recovery', 'contact'])
        row = second.commercial.interactions[0]
        self.assertEqual((row.attempts_before, row.attempts_after), (1, 2))

    def test_recovery_affects_same_month_repurchase_then_new_experience_replaces_latest(self):
        env, r, first = service_fixture()
        env = set_draw(env, 0, 2, 'conversation', 0.)
        recovered = next_month(env, first, r)
        failed = next_month(set_draw(env, 0, 2, 'recovery_success', .99), first, r)
        self.assertGreater(recovered.commercial.interactions[0].purchase_probability,
                           failed.commercial.interactions[0].purchase_probability)
        self.assertEqual(len(recovered.new_transactions), 1)
        self.assertTrue(recovered.new_transactions[0].repurchase)
        self.assertEqual(recovered.state.customers[0].last_satisfaction, recovered.new_transactions[0].initial_satisfaction)
        self.assertGreater(recovered.state.transaction_states[0].satisfaction_current,
                           recovered.state.transactions[0].initial_satisfaction)
        self.assertEqual(recovered.state.transaction_states[1].followup_due_month, 3)


class IntegratedM3(unittest.TestCase):
    def test_delivery_immediately_after_each_purchase_before_next_contact(self):
        env = fixture(3)
        result = run_month(env, initial_state(env))
        self.assertEqual(len(result.new_transactions), 3)
        self.assertEqual(result.commercial.reservations, ())
        events = result.commercial.time_events
        for tx in result.new_transactions:
            j = tx.delivery_time_event_sequence
            self.assertEqual(events[j].action, 'consume_reservation')
            self.assertEqual(events[j].reservation_id, tx.transaction_id)
            self.assertEqual(events[j - 1].activity, 'offer')
            if j + 1 < len(events):
                self.assertEqual(events[j + 1].activity, 'contact')
        self.assertEqual(result.commercial.spent_hours, 3 * 2.0625)

    def test_exact_capacity_delivers_and_no_capacity_does_not_sell(self):
        yes = run_month(fixture(hours=2.0625), initial_state(fixture(hours=2.0625)))
        no = run_month(fixture(hours=2.0625 - 1e-10), initial_state(fixture(hours=2.0625 - 1e-10)))
        self.assertEqual(yes.summary['deliveries'], 1)
        self.assertEqual(yes.commercial.available_hours, 0.)
        self.assertEqual(no.summary['deliveries'], 0)

    def test_first_month_commercial_decisions_match_M2(self):
        env = initialize()
        old = run_commercial_phase(env)
        new = run_month(env, initial_state(env)).commercial
        self.assertEqual(old.interactions, new.interactions)
        self.assertEqual(new.spent_hours, old.spent_hours + old.reserved_delivery_hours)
        self.assertEqual(new.available_hours, old.available_hours)

    def test_skills_and_values_do_not_directly_change_delivery(self):
        values = []
        for profile in ['P1', 'P3', 'P4', 'P7']:
            env = fixture(profile=profile)
            tx = run_month(env, initial_state(env)).new_transactions[0]
            values.append((tx.realized_value, tx.service_error_probability, tx.loss_fraction))
        self.assertTrue(all(v == values[0] for v in values))

    def test_all_profiles_keep_inputs_paired_and_obey_monthly_accounting(self):
        fingerprint = None
        for profile in [f'P{i}' for i in range(1, 9)]:
            env = initialize(Config(profile_id=profile))
            before = env.fingerprints()
            if fingerprint is None:
                fingerprint = before
            self.assertEqual(before, fingerprint)
            results = run_diagnostic(env, 3)
            self.assertEqual(env.fingerprints(), before)
            for result in results:
                events = result.commercial.time_events
                spent = math.fsum(e.hours for e in events if e.action in {'spend', 'consume_reservation'})
                self.assertAlmostEqual(spent, result.commercial.spent_hours, delta=1e-9)
                self.assertLessEqual(spent, 40. + 1e-9)
                self.assertAlmostEqual(spent + result.commercial.available_hours, 40., delta=1e-9)
                self.assertEqual(result.commercial.reserved_delivery_hours, 0.)
                self.assertEqual(len(result.new_transactions), len(result.commercial.purchase_intents))
                self.assertEqual(result.summary['transactions'], result.summary['first_purchases'] + result.summary['repurchases'])
                self.assertEqual(len({t.customer_id for t in result.new_transactions}), len(result.new_transactions))
                for tx in result.new_transactions:
                    self.assertTrue(0 <= tx.realized_value <= 1)
                    self.assertTrue(0 <= tx.initial_satisfaction <= 1)
                    self.assertAlmostEqual(tx.gap, tx.promise - tx.realized_value)

    def test_zero_time_and_empty_agenda_leave_absent_means(self):
        for env in [fixture(hours=0.), fixture(changes={'contacts-per-community': 0})]:
            result = run_month(env, initial_state(env))
            self.assertEqual(result.new_transactions, ())
            self.assertEqual(result.summary['value_sum'], 0.)
            self.assertIsNone(result.summary['mean_initial_satisfaction'])
            self.assertIsNone(result.summary['mean_current_satisfaction_active'])
            self.assertTrue(all(row['experience'] is None for row in result.customer_rows))

    def test_zero_quality_can_sell_but_delivers_zero(self):
        env = fixture(changes={'product-quality': 0.})
        result = run_month(env, initial_state(env))
        self.assertEqual(len(result.new_transactions), 1)
        self.assertEqual(result.new_transactions[0].realized_value, 0.)

    def test_active_window_and_inactive_satisfaction_preserved(self):
        env, r, first = service_fixture(problem=False)
        second = next_month(env, first, r)
        third = next_month(env, second, r)
        fourth = next_month(env, third, r)
        self.assertEqual(third.customer_rows[0]['relationship'], 'active')
        self.assertEqual(fourth.customer_rows[0]['relationship'], 'inactive')
        self.assertIsNotNone(fourth.customer_rows[0]['last_satisfaction'])
        self.assertIsNone(fourth.summary['mean_current_satisfaction_active'])

    def test_horizon_60_preserves_month_61_followup_without_executing_it(self):
        env = fixture(draws={'followup': 0., 'delivery_error': .99})
        results = run_diagnostic(env, 60)
        last = results[-1]
        self.assertEqual(len(last.state.transactions), 60)
        self.assertEqual(sum(len(r.service_events) for r in results), 59)
        pending = [s for s in last.state.transaction_states if s.followup_status == 'pending']
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0].followup_due_month, 61)
        self.assertTrue(all(e.month <= 60 for r in results for e in r.service_events))
        with self.assertRaisesRegex(ValueError, 'horizon'):
            next_month(env, last)

    def test_M4_boundary_is_explicit_and_social_inputs_stay_fixed_in_diagnostic(self):
        env = initialize()
        first = run_month(env, initial_state(env))
        with self.assertRaisesRegex(ValueError, 'M4'):
            run_month(env, first.state)
        results = run_diagnostic(env, 3)
        for result in results:
            self.assertFalse(result.summary['M4_executed'])
            self.assertFalse(result.summary['month_closed'])
            self.assertEqual(result.state.reputation, .5)
            self.assertEqual([c.trust_at_start for c in result.state.customers], [c.initial_trust for c in env.customers])
            self.assertEqual([c.customer_id for c in result.state.customers if c.in_agenda], list(env.agenda))

    def test_equal_capabilities_reproduce_under_different_profile_labels(self):
        params = {**DEFAULTS, 'high-capability': .3}
        a = run_diagnostic(initialize(Config(params, 'P1')), 3)
        b = run_diagnostic(initialize(Config(params, 'P8')), 3)
        self.assertEqual(diagnostic_fingerprint(a), diagnostic_fingerprint(b))

    def test_repeated_diagnostic_preserves_inputs_and_is_rng_independent(self):
        env = fixture(2)
        before = env.fingerprints()
        a = run_diagnostic(env, 3)
        np.random.seed(918)
        np.random.random(30)
        b = run_diagnostic(env, 3)
        self.assertEqual(diagnostic_fingerprint(a), diagnostic_fingerprint(b))
        self.assertEqual(env.fingerprints(), before)

    def test_input_history_is_not_mutated(self):
        env, r, first = service_fixture()
        before = asdict(first.state)
        next_month(env, first, r)
        self.assertEqual(asdict(first.state), before)


class ContractsAndExports(unittest.TestCase):
    def test_configuration_roundtrip_and_invalid_mode(self):
        c = ServiceConfiguration()
        self.assertEqual(c.to_dict(), ServiceConfiguration.from_dict(c.to_dict()).to_dict())
        invalid = c.to_dict()
        invalid['execution_mode'] = 'full_model'
        with self.assertRaises(ValueError):
            ServiceConfiguration.from_dict(invalid)

    def test_invalid_service_rules(self):
        for changes in [{'satisfaction_price_penalty': -1.}, {'delivery_noise_span': float('inf')},
                        {'followup_probability_base': .8, 'followup_values_coefficient': .8},
                        {'recovery_success_base': .8}, {'dissatisfaction_threshold': .7},
                        {'recovery_satisfaction_cap': .1}, {'recovery_improvement_coefficient': True}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                srules(**changes)

    def test_duplicate_incomplete_and_overdue_history_rejected(self):
        env, r, first = service_fixture()
        state = hold_social_inputs_for_verification(first.state)
        with self.assertRaisesRegex(ValueError, 'unique'):
            run_month(env, replace(state, transactions=state.transactions * 2), r)
        with self.assertRaisesRegex(ValueError, 'unique'):
            run_month(env, replace(state, transaction_states=()), r)
        with self.assertRaisesRegex(ValueError, 'Overdue'):
            run_month(env, replace(state, last_month=2), r)
        future = replace(state.transaction_states[0], followup_status='completed',
                         recovery_status='not_eligible', service_processed_month=2)
        with self.assertRaisesRegex(ValueError, 'invalid month'):
            run_month(env, replace(state, transaction_states=(future,)), r)

    def test_delivery_callback_must_consume_reservation(self):
        env = fixture()
        with self.assertRaisesRegex(ValueError, 'consume'):
            run_commercial_phase(env, on_purchase=lambda intent, budget: None)

    def test_shared_budget_must_match_service_context(self):
        env = fixture()
        with self.assertRaisesRegex(ValueError, 'Shared budget'):
            run_commercial_phase(env, context=initial_context(env), time_budget=TimeBudget(1.))

    def test_export_contains_initial_and_current_experience_separately(self):
        env, commercial, first = service_fixture()
        second = next_month(env, first, commercial)
        c = ServiceConfiguration()
        c = replace(c, commercial=replace(c.commercial, m1=env.config, rules=commercial))
        with tempfile.TemporaryDirectory() as temp:
            dest = export_diagnostic(env, c, (first, second), Path(temp) / 'out')
            with (dest / 'transactions.csv').open() as f:
                tx = next(csv.DictReader(f))
            with (dest / 'transaction_state.csv').open() as f:
                current = next(csv.DictReader(f))
            self.assertEqual(float(tx['initial_satisfaction']), first.state.transactions[0].initial_satisfaction)
            self.assertGreater(float(current['satisfaction_current']), float(tx['initial_satisfaction']))
            with (dest / 'service_events.csv').open() as f:
                event = next(csv.DictReader(f))
            self.assertEqual(event['recovery_outcome'], 'succeeded')
            manifest = json.loads((dest / 'manifest.json').read_text())
            self.assertFalse(manifest['full_model_pilot'])
            self.assertFalse(manifest['M4_executed'])
            self.assertEqual(manifest['diagnostic_fingerprint'], diagnostic_fingerprint((first, second)))
            with self.assertRaises(FileExistsError):
                export_diagnostic(env, c, (first, second), dest)

    def test_empty_exports_keep_headers_and_missing_satisfaction(self):
        env = fixture(hours=0.)
        results = run_diagnostic(env, 2)
        c = ServiceConfiguration()
        c = replace(c, commercial=replace(c.commercial, m1=env.config))
        with tempfile.TemporaryDirectory() as temp:
            dest = export_diagnostic(env, c, results, Path(temp) / 'out')
            self.assertEqual(len((dest / 'transactions.csv').read_text().splitlines()), 1)
            with (dest / 'customer_month.csv').open() as f:
                row = next(csv.DictReader(f))
            self.assertEqual(row['last_satisfaction'], '')
            self.assertEqual(row['experience'], '')


if __name__ == '__main__':
    unittest.main(verbosity=2)
