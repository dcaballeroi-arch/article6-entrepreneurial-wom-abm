"""M2 verification against hand calculations, capacity boundaries and state contracts."""
from dataclasses import asdict, replace
import csv
import json
import math
from pathlib import Path
import tempfile
import unittest
import numpy as np

from article6.m1 import Config, DEFAULTS, PROCESSES, initialize
from article6.m2 import (TimeBudget, ServiceUse, initial_context, run_commercial_phase)
from article6.m2_rules import (Rules, DEFAULT_RULES, contact_cost, conversation_probability,
                               diagnose, filter_triggered, make_offer, purchase_probability, logistic)
from article6.m2_io import PhaseConfiguration, export_phase, result_fingerprint


def rules(**changes):
    return Rules({**DEFAULT_RULES, **changes})


def fixture(n=1, hours=40., profile='P1', need=1., fit=1., changes=None, draws=None):
    params = {**DEFAULTS, 'population-size': n, 'community-count': 1,
              'contacts-per-community': n, 'monthly-hours': hours,
              'need-min': need, 'need-max': need, 'fit-min': fit, 'fit-max': fit,
              **(changes or {})}
    env = initialize(Config(params, profile))
    behavior = np.full(env.behavior.shape, .5)
    for key, value in {'conversation': 0., 'refusal': .99, 'purchase': 0., **(draws or {})}.items():
        behavior[:, :, PROCESSES.index(key)] = value
    behavior.setflags(write=False)
    return replace(env, behavior=behavior)


def set_draw(env, person, month, process, value):
    behavior = env.behavior.copy()
    behavior[person, month - 1, PROCESSES.index(process)] = value
    behavior.setflags(write=False)
    return replace(env, behavior=behavior)


class Equations(unittest.TestCase):
    def test_conversation_hand_calculation(self):
        p = conversation_probability(.3, .5, .5, 2, Rules())
        self.assertAlmostEqual(p, 1 / (1 + math.exp(.54)), places=14)

    def test_fatigue_saturates_and_can_be_disabled(self):
        r = Rules()
        self.assertEqual(conversation_probability(.3, .5, .5, 5, r),
                         conversation_probability(.3, .5, .5, 80, r))
        a = rules(conversation_fatigue=0.)
        self.assertEqual(conversation_probability(.3, .5, .5, 0, a),
                         conversation_probability(.3, .5, .5, 5, a))

    def test_skills_reduce_contact_cost_and_raise_conversation(self):
        r = Rules()
        self.assertEqual(contact_cost(.3, r), .3125)
        self.assertAlmostEqual(contact_cost(.8, r), .1923076923076923)
        self.assertGreater(conversation_probability(.8, .5, .5, 2, r),
                           conversation_probability(.3, .5, .5, 2, r))

    def test_diagnosis_hand_calculation(self):
        d = diagnose(.4, .6, .3, .75, .1, Rules())
        for found, expected in zip(asdict(d).values(), [.5475, .364, .295, .1475, .236]):
            self.assertAlmostEqual(found, expected, places=14)

    def test_diagnosis_error_monotonic_in_knowledge_with_clipping(self):
        for truth in [0., .01, .2, .8, .99, 1.]:
            for u in [0., .1, .5, .9, .999999]:
                errors = [diagnose(truth, truth, k, u, u, Rules()).fit_absolute_error
                          for k in [0., .3, .8, 1.]]
                self.assertTrue(all(a + 1e-15 >= b for a, b in zip(errors, errors[1:])))
                d = diagnose(truth, truth, 1., u, u, Rules())
                self.assertTrue(0 <= d.need_estimate <= 1)
        self.assertAlmostEqual(diagnose(.5, .5, 1., 0., 0., Rules()).need_absolute_error, .05)

    def test_filter_strict_thresholds_and_estimates_only(self):
        self.assertFalse(filter_triggered(.1, .3, Rules()))
        self.assertTrue(filter_triggered(.09999, 1., Rules()))
        self.assertTrue(filter_triggered(1., .29999, Rules()))

    def test_offer_hand_calculation(self):
        o = make_offer(.3, .3, .3, .4, .6, .8, .5, .5, Rules())
        expected = [.3, .3, .65, .083, .225, .12246936, .03675, .03675, .15921936]
        for found, value in zip(asdict(o).values(), expected):
            self.assertAlmostEqual(found, value, places=14)

    def test_no_inflation_for_values_one_pressure_zero_or_eta_zero(self):
        for v, pressure, r in [(1., .5, Rules()), (.3, 0., Rules()), (.3, .5, rules(promise_inflation_eta=0.))]:
            o = make_offer(.3, .8, v, .8, .8, .8, .5, pressure, r)
            self.assertEqual(o.inflation_raw, 0.)
            self.assertEqual(o.inflation_effective, 0.)
            self.assertEqual(o.promise, o.estimated_value)

    def test_raw_inflation_is_not_clipped_increment(self):
        o = make_offer(1., 1., 0., 1., 1., 1., 0., 1., rules(promise_inflation_eta=2.))
        self.assertEqual(o.inflation_raw, 2.)
        self.assertEqual(o.promise, 1.)
        self.assertAlmostEqual(o.inflation_effective, .0045)

    def test_complexity_zero_and_service_prediction_independent_of_skills_values(self):
        for k in [0., .3, .8, 1.]:
            a = make_offer(k, .3, .3, .5, .5, .8, 0., .5, Rules())
            self.assertEqual(a.operational_efficiency, 1.)
            self.assertEqual(a.service_error_probability, .02)
        a = make_offer(.3, .3, .3, .5, .5, .8, .5, .5, Rules())
        b = make_offer(.3, .8, .8, .5, .5, .8, .5, .5, Rules())
        self.assertEqual((a.estimated_value, a.service_error_probability), (b.estimated_value, b.service_error_probability))

    def test_purchase_hand_calculation_and_satisfaction_memory(self):
        r = Rules()
        o = make_offer(.3, .3, .3, .4, .6, .8, .5, .5, r)
        args = (.4, .6, .6, o, .5, .5, .4, .2)
        p = purchase_probability(*args, None, r)
        self.assertAlmostEqual(p, .4 / (1 + math.exp(.648936768)), places=14)
        improved = purchase_probability(*args, .8, r)
        self.assertAlmostEqual(improved, .4 / (1 + math.exp(.408936768)), places=14)

    def test_true_fit_only_enters_zero_boundary(self):
        r = Rules()
        o = make_offer(.3, .3, .3, .4, .6, .8, .5, .5, r)
        def probability(f):
            return purchase_probability(.4, f, .6, o, .5, .5, .4, .2, None, r)
        self.assertEqual(probability(0.), 0.)
        self.assertEqual(probability(.001), probability(1.))

    def test_stable_logistic_extreme_scores(self):
        self.assertEqual(logistic(-1000), 0.)
        self.assertEqual(logistic(1000), 1.)
        self.assertEqual(logistic(0), .5)


class CapacityAndAccess(unittest.TestCase):
    def test_zero_time_no_activity_or_reservations(self):
        result = run_commercial_phase(fixture(3, hours=0.))
        self.assertEqual(result.summary()['attempts'], 0)
        self.assertEqual(result.spent_hours, 0.)
        self.assertEqual(result.reserved_delivery_hours, 0.)
        self.assertEqual(result.summary()['blocked_contact'], 3)
        self.assertTrue(all(c.contact_attempts == 0 for c in result.customers_after_contacts))

    def test_contact_not_started_without_full_cost(self):
        result = run_commercial_phase(fixture(hours=.3125 - 1e-10))
        self.assertFalse(result.interactions[0].attempted)
        self.assertEqual(result.interactions[0].blocked_stage, 'contact')
        self.assertEqual(result.spent_hours, 0.)

    def test_conversation_without_diagnosis_capacity(self):
        result = run_commercial_phase(fixture(hours=.3125))
        row = result.interactions[0]
        self.assertTrue(row.conversation)
        self.assertEqual(row.blocked_stage, 'diagnosis')
        self.assertIsNone(row.need_estimate)
        self.assertEqual(result.spent_hours, .3125)

    def test_offer_requires_full_delivery_capacity(self):
        result = run_commercial_phase(fixture(hours=2.0625 - 1e-10))
        row = result.interactions[0]
        self.assertEqual(row.blocked_stage, 'offer_capacity')
        self.assertFalse(row.offered)
        self.assertEqual(result.spent_hours, .8125)
        self.assertEqual(result.reserved_delivery_hours, 0.)

    def test_exact_capacity_accepts_one_and_reserves_delivery(self):
        result = run_commercial_phase(fixture(hours=2.0625))
        self.assertEqual(len(result.purchase_intents), 1)
        self.assertEqual(result.spent_hours, 1.0625)
        self.assertEqual(result.reserved_delivery_hours, 1.)
        self.assertEqual(result.available_hours, 0.)
        self.assertEqual(result.reservations[0].reservation_id, result.purchase_intents[0].reservation_id)

    def test_reservation_release_allows_next_offer(self):
        env = fixture(2, hours=3.125)
        env = set_draw(env, 0, 1, 'purchase', .999999)
        result = run_commercial_phase(env)
        self.assertEqual([r.outcome for r in result.interactions], ['no_purchase', 'purchase_accepted'])
        self.assertEqual(result.spent_hours, 2.125)
        self.assertEqual(result.reserved_delivery_hours, 1.)
        self.assertEqual(result.available_hours, 0.)
        self.assertEqual(sum(e.action == 'release' for e in result.time_events), 1)

    def test_blocked_offer_continues_with_next_eligible_contact(self):
        env = fixture(2, hours=1.125)
        env = set_draw(env, 1, 1, 'conversation', .999999)
        result = run_commercial_phase(env)
        self.assertEqual(result.interactions[0].blocked_stage, 'offer_capacity')
        self.assertEqual(result.interactions[1].outcome, 'no_conversation')
        self.assertEqual(result.spent_hours, 1.125)

    def test_failed_conversation_only_spends_contact(self):
        result = run_commercial_phase(fixture(draws={'conversation': .999999}))
        row = result.interactions[0]
        self.assertEqual(row.outcome, 'no_conversation')
        self.assertIsNone(row.need_estimate)
        self.assertEqual(result.spent_hours, .3125)

    def test_refusal_spends_diagnosis_but_no_offer(self):
        env = fixture(profile='P4', fit=.2, changes={'high-capability': 1.})
        result = run_commercial_phase(env)
        self.assertEqual(result.interactions[0].outcome, 'refused_by_entrepreneur')
        self.assertEqual(result.spent_hours, .8125)
        self.assertEqual(len(result.reservations), 0)

    def test_filter_uses_diagnosis_even_when_true_fit_is_low(self):
        env = fixture(profile='P4', fit=.02, changes={'high-capability': 1.}, draws={'diagnosis_fit': .999})
        result = run_commercial_phase(env)
        row = result.interactions[0]
        self.assertGreater(row.fit_estimate, .3)
        self.assertFalse(row.refused)
        self.assertTrue(row.accepted)

    def test_zero_need_or_fit_forces_no_purchase(self):
        for need, fit in [(0., 1.), (1., 0.)]:
            with self.subTest(need=need, fit=fit):
                result = run_commercial_phase(fixture(need=need, fit=fit))
                self.assertTrue(result.interactions[0].offered)
                self.assertEqual(result.interactions[0].purchase_probability, 0.)
                self.assertEqual(len(result.purchase_intents), 0)
                self.assertEqual(len(result.reservations), 0)

    def test_zero_quality_does_not_force_no_purchase(self):
        result = run_commercial_phase(fixture(changes={'product-quality': 0.}))
        self.assertEqual(result.interactions[0].estimated_value, 0.)
        self.assertEqual(len(result.purchase_intents), 1)

    def test_only_agenda_members_are_contacted(self):
        env = fixture(5, changes={'contacts-per-community': 2, 'initial-reputation': 1.})
        ctx = initial_context(env)
        # Awareness alone (e.g. received negative WOM) grants no contact access.
        ctx = replace(ctx, customers=tuple(replace(c, aware=True) for c in ctx.customers))
        result = run_commercial_phase(env, context=ctx)
        self.assertEqual({r.customer_id for r in result.interactions}, set(env.agenda))
        self.assertEqual(len(result.interactions), 2)

    def test_empty_agenda_no_activity_and_missing_conversion(self):
        result = run_commercial_phase(fixture(5, changes={'contacts-per-community': 0}))
        self.assertEqual(result.interactions, ())
        self.assertEqual(result.spent_hours, 0.)
        self.assertIsNone(result.summary()['commercial_conversion'])

    def test_network_is_not_a_requirement_for_direct_sales(self):
        result = run_commercial_phase(fixture(3, changes={'p-within': 0., 'p-between': 0.}))
        self.assertEqual(len(result.purchase_intents), 3)

    def test_bernoulli_is_strictly_less_than_probability(self):
        env = fixture()
        ctx = initial_context(env)
        p = conversation_probability(.3, ctx.customers[0].trust_at_start, .5, 0, Rules())
        env = set_draw(env, 0, 1, 'conversation', p)
        self.assertFalse(run_commercial_phase(env).interactions[0].conversation)

    def test_budget_commit_consumption_and_duplicate_consumption(self):
        budget = TimeBudget(2.)
        budget.reserve('x', 0, 1.)
        budget.spend(0, 'offer', .25)
        before = budget.available
        budget.consume('x')
        self.assertEqual(budget.spent, 1.25)
        self.assertEqual(budget.reserved, 0.)
        self.assertEqual(budget.available, before)
        with self.assertRaises(KeyError):
            budget.consume('x')


class StateAndIntegration(unittest.TestCase):
    def test_active_first_then_common_priority_and_identifier_ties(self):
        env = fixture(4)
        ctx = initial_context(env)
        people = list(ctx.customers)
        people[2] = replace(people[2], purchases=1, last_purchase_month=1, last_satisfaction=.5)
        people[3] = replace(people[3], purchases=1, last_purchase_month=2, last_satisfaction=.5)
        ctx = replace(ctx, month=5, customers=tuple(people))
        # At close of month 4, purchase in month 2 is active; month 1 is inactive.
        result = run_commercial_phase(env, context=ctx)
        self.assertEqual([r.customer_id for r in result.interactions], [3, 0, 1, 2])
        self.assertEqual([r.group for r in result.interactions], ['active', 'never_bought', 'never_bought', 'inactive'])

    def test_fatigue_uses_previous_count_then_increments(self):
        env = fixture()
        ctx = initial_context(env)
        ctx = replace(ctx, month=4, customers=(replace(ctx.customers[0], contact_attempts=2),))
        result = run_commercial_phase(env, context=ctx)
        row = result.interactions[0]
        expected = conversation_probability(.3, ctx.customers[0].trust_at_start, .5, 2, Rules())
        self.assertEqual(row.conversation_probability, expected)
        self.assertEqual((row.attempts_before, row.attempts_after), (2, 3))
        self.assertEqual(result.customers_after_contacts[0].contact_attempts, 3)

    def test_first_repurchase_and_reactivation_without_second_draw(self):
        env = fixture(3)
        ctx = initial_context(env)
        people = list(ctx.customers)
        people[1] = replace(people[1], purchases=1, last_purchase_month=4, last_satisfaction=.8)
        people[2] = replace(people[2], purchases=1, last_purchase_month=1, last_satisfaction=.2)
        result = run_commercial_phase(env, context=replace(ctx, month=5, customers=tuple(people)))
        by_id = {p.customer_id: p for p in result.purchase_intents}
        self.assertTrue(by_id[0].first_purchase)
        self.assertTrue(by_id[1].repurchase)
        self.assertFalse(by_id[1].reactivation)
        self.assertTrue(by_id[2].repurchase and by_id[2].reactivation)
        self.assertEqual(len({p.customer_id for p in result.purchase_intents}), 3)
        self.assertEqual(len(result.interactions), 3)

    def test_service_costs_deduct_before_contacts_and_do_not_add_fatigue(self):
        env = fixture(hours=1.125)
        ctx = initial_context(env)
        ctx = replace(ctx, month=2,
                      customers=(replace(ctx.customers[0], purchases=1, last_purchase_month=1, last_satisfaction=.4),),
                      service_uses=(ServiceUse(0, 'followup', .3125), ServiceUse(0, 'recovery', .5)))
        result = run_commercial_phase(env, context=ctx)
        self.assertEqual([e.activity for e in result.time_events[:3]], ['followup', 'recovery', 'contact'])
        self.assertEqual(result.interactions[0].attempts_before, 0)
        self.assertEqual(result.interactions[0].attempts_after, 1)
        self.assertEqual(result.interactions[0].blocked_stage, 'diagnosis')
        self.assertEqual(result.spent_hours, 1.125)

    def test_recovered_satisfaction_can_affect_purchase_same_phase(self):
        env = fixture()
        ctx = initial_context(env)
        ctx = replace(ctx, month=2, customers=(replace(ctx.customers[0], purchases=1,
                      last_purchase_month=1, last_satisfaction=.1),))
        a = run_commercial_phase(env, context=ctx)
        b = run_commercial_phase(env, context=replace(ctx, customers=(replace(ctx.customers[0], last_satisfaction=.6),)))
        self.assertGreater(b.interactions[0].purchase_probability, a.interactions[0].purchase_probability)
        self.assertEqual(b.interactions[0].conversation_probability, a.interactions[0].conversation_probability)

    def test_rejects_unfinished_service_phase_and_incomplete_purchase_history(self):
        env = fixture()
        ctx = initial_context(env)
        with self.assertRaisesRegex(ValueError, 'prior service'):
            run_commercial_phase(env, context=replace(ctx, service_phase_complete=False))
        broken = replace(ctx, month=2, customers=(replace(ctx.customers[0], purchases=1, last_purchase_month=1),))
        with self.assertRaisesRegex(ValueError, 'satisfaction'):
            run_commercial_phase(env, context=broken)

    def test_rejects_invalid_dynamic_state(self):
        env = fixture()
        ctx = initial_context(env)
        bad = [replace(ctx.customers[0], trust_at_start=1.1),
               replace(ctx.customers[0], customer_id=4),
               replace(ctx.customers[0], contact_attempts=-1),
               replace(ctx.customers[0], aware=False),
               replace(ctx.customers[0], last_satisfaction=0.)]
        for person in bad:
            with self.subTest(person=person), self.assertRaises(ValueError):
                run_commercial_phase(env, context=replace(ctx, customers=(person,)))
        with self.assertRaises(ValueError):
            run_commercial_phase(env, context=replace(ctx, month=61))

    def test_rejects_duplicate_or_unaffordable_prior_service(self):
        env = fixture(hours=.1)
        ctx = initial_context(env)
        ctx = replace(ctx, month=2, customers=(replace(ctx.customers[0], purchases=1,
                      last_purchase_month=1, last_satisfaction=.2),))
        use = ServiceUse(0, 'followup', .3125)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            run_commercial_phase(env, context=replace(ctx, service_uses=(use, use)))
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            run_commercial_phase(env, context=replace(ctx, service_uses=(use,)))
        with self.assertRaisesRegex(ValueError, 'follow'):
            run_commercial_phase(env, context=replace(ctx, service_uses=(ServiceUse(0, 'recovery', .5),)))

    def test_M1_and_input_context_remain_unchanged(self):
        env = fixture(3)
        ctx = initial_context(env)
        before = env.fingerprints(), asdict(ctx)
        result = run_commercial_phase(env, context=ctx)
        self.assertEqual(before, (env.fingerprints(), asdict(ctx)))
        self.assertTrue(all(c.purchases == 0 and c.last_satisfaction is None for c in result.customers_after_contacts))
        self.assertEqual(result.status, 'commercial_phase_complete_month_open')
        self.assertTrue(all(s.status == 'accepted_awaiting_M3_same_month' for s in result.purchase_intents))

    def test_all_profiles_paired_and_time_ledgers_conserved(self):
        initial_hash = None
        for profile in [f'P{i}' for i in range(1, 9)]:
            env = initialize(Config(profile_id=profile))
            result = run_commercial_phase(env)
            if initial_hash is None:
                initial_hash = env.fingerprints()
            self.assertEqual(env.fingerprints(), initial_hash)
            spent = math.fsum(e.hours for e in result.time_events if e.action == 'spend')
            reserved = math.fsum(e.hours * (1 if e.action == 'reserve' else -1)
                                 for e in result.time_events if e.action in {'reserve', 'release'})
            self.assertAlmostEqual(spent, result.spent_hours, delta=1e-12)
            self.assertAlmostEqual(reserved, result.reserved_delivery_hours, delta=1e-12)
            self.assertAlmostEqual(spent + reserved + result.available_hours, 40., delta=1e-9)
            self.assertGreaterEqual(result.available_hours, 0.)
            self.assertLessEqual(spent + reserved, 40. + 1e-9)
            self.assertEqual(len(result.purchase_intents), len(result.reservations))
            self.assertEqual(len(result.purchase_intents), len({s.customer_id for s in result.purchase_intents}))
            self.assertEqual({r.customer_id for r in result.interactions}, set(env.agenda))
            for row in result.interactions:
                for key in ['conversation_probability', 'purchase_probability', 'need_estimate', 'fit_estimate', 'promise']:
                    value = getattr(row, key)
                    self.assertTrue(value is None or 0 <= value <= 1)

    def test_repeat_execution_and_external_random_state_do_not_change_results(self):
        env = fixture(6)
        first = result_fingerprint(run_commercial_phase(env))
        np.random.seed(99)
        np.random.random(100)
        self.assertEqual(first, result_fingerprint(run_commercial_phase(env)))

    def test_equal_capabilities_different_labels_produce_identical_phase(self):
        parameters = {**DEFAULTS, 'high-capability': .3}
        a = run_commercial_phase(initialize(Config(parameters, 'P1')))
        b = run_commercial_phase(initialize(Config(parameters, 'P8')))
        self.assertEqual(result_fingerprint(a), result_fingerprint(b))

    def test_inactive_branches_do_not_shift_other_assigned_draws(self):
        a = fixture(3)
        b = set_draw(a, 0, 1, 'conversation', .999999)
        ra, rb = run_commercial_phase(a), run_commercial_phase(b)
        for i in [1, 2]:
            self.assertEqual(ra.interactions[i], rb.interactions[i])

    def test_m1_reference_fingerprints_unchanged(self):
        expected = json.loads((Path(__file__).parent / 'reference_python_m1.json').read_text())
        self.assertEqual(initialize().fingerprints(), expected['fingerprints'])


class ConfigurationAndExport(unittest.TestCase):
    def test_configuration_roundtrip_with_parameter_metadata(self):
        config = PhaseConfiguration()
        self.assertEqual(config.to_dict(), PhaseConfiguration.from_dict(config.to_dict()).to_dict())
        for item in config.to_dict()['m2_parameters'].values():
            self.assertEqual(set(item), {'value', 'unit', 'domain', 'mechanism', 'source', 'rationale'})

    def test_invalid_parameters_rejected(self):
        invalid = [{'offer_hours': -1.}, {'delivery_hours': float('nan')},
                   {'diagnosis_hours': True}, {'skill_time_offset': 0.},
                   {'service_error_floor': .9, 'service_error_scale': .2},
                   {'filter_fit_threshold': 1.1}, {'active_window_months': 0},
                   {'message_skills_weight': .6}, {'time_tolerance': .01}]
        for changes in invalid:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                rules(**changes)
        with self.assertRaises(ValueError):
            Rules({'unknown': 0.})

    def test_exports_roundtrip_metadata_absent_values_and_no_overwrite(self):
        env = fixture(2, draws={'conversation': .999999})
        result = run_commercial_phase(env)
        config = PhaseConfiguration(m1=env.config)
        with tempfile.TemporaryDirectory() as temp:
            dest = export_phase(env, config, result, Path(temp) / 'out', context=initial_context(env))
            with (dest / 'interactions.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]['need_estimate'], '')
            self.assertEqual(rows[0]['offered'], 'false')
            self.assertEqual(rows[0]['model_version'], '0.3.0')
            with (dest / 'commercial_month.csv').open() as f:
                summary = next(csv.DictReader(f))
            self.assertEqual(summary['commercial_conversion'], '')
            self.assertEqual(summary['month_closed'], 'false')
            self.assertEqual(len((dest / 'purchase_intents.csv').read_text().splitlines()), 1)
            manifest = json.loads((dest / 'manifest.json').read_text())
            self.assertEqual(manifest['commercial_result_fingerprint'], result_fingerprint(result))
            self.assertFalse(manifest['delivery_experience_simulated'])
            with self.assertRaises(FileExistsError):
                export_phase(env, config, result, dest)


if __name__ == '__main__':
    unittest.main(verbosity=2)
