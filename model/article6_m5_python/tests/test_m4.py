"""M4 hand calculations, controlled histories, monthly integration and export contracts."""
from dataclasses import asdict, replace
import csv
import json
import math
from pathlib import Path
import tempfile
import unittest
from article6.m1 import Config, Edge, initialize
from article6.m2_rules import Rules
from article6.m3_rules import ServiceRules, experience
from article6 import m3
from article6.m4 import (initial_state, run_month, run_simulation, validate_state, _close_month,
                         Episode, Exposure)
from article6.m4_rules import (SocialRules, DEFAULT_SOCIAL_RULES, wom_probability, reputation)
from article6.m4_io import ModelConfiguration, export_simulation, result_fingerprint
from tests.test_m2 import fixture, set_draw


def social_rules(**changes):
    return SocialRules({**DEFAULT_SOCIAL_RULES, **changes})


def social_fixture(n=5, problem=False, buyers=(0,), edges=None, hours=40.):
    """Scripted random draws, explicit initial agenda, original behavioral coefficients."""
    env = fixture(n, profile='P1' if problem else 'P8', hours=hours,
                  changes={'contacts-per-community': len(buyers), 'p-within': 0.},
                  draws={'conversation': .999999, 'purchase': 0., 'delivery_error': 0. if problem else .99,
                         'delivery_severity': .99, 'followup': .99, 'wom_emission': 0.,
                         'wom_target': 0., 'referral_consent': 0.})
    customers = tuple(replace(c, in_agenda=c.customer_id in buyers, aware=c.customer_id in buyers,
                              access_source='initial' if c.customer_id in buyers else '') for c in env.customers)
    if edges is None:
        edges = [(0, i, .8) for i in range(1, n)]
    env = replace(env, customers=customers, edges=tuple(Edge(a, b, 0, 0, w) for a, b, w in edges))
    for i in buyers:
        env = set_draw(env, i, 1, 'conversation', 0.)
    return env


def manual_social_case(scores=(.9, .1), trust=.95, weight=.8):
    """Construct post-delivery scores explicitly for testing only the social operator."""
    n = len(scores) + 1
    env = social_fixture(n, buyers=tuple(range(n - 1)), edges=[(i, n - 1, weight) for i in range(n - 1)])
    env = replace(env, config=replace(env.config, parameters={**env.config.parameters,
                  'individual-trust-min': trust, 'individual-trust-max': trust}),
                  customers=tuple(replace(c, initial_trust=trust) for c in env.customers))
    prior = initial_state(env)
    service = m3.run_month(env, prior.core)
    txs = tuple(replace(t, initial_satisfaction=scores[t.customer_id],
                        initial_experience=experience(scores[t.customer_id], ServiceRules())) for t in service.new_transactions)
    people = tuple(replace(c, last_satisfaction=scores[c.customer_id]) if c.purchases else c for c in service.state.customers)
    ratings = tuple(replace(s, satisfaction_current=scores[next(t.customer_id for t in txs if t.transaction_id == s.transaction_id)])
                    for s in service.state.transaction_states)
    core = replace(service.state, customers=people, transactions=txs, transaction_states=ratings)
    return env, prior, replace(service, state=core, new_transactions=txs)


def close_case(case, rules=None):
    env, prior, service = case
    return _close_month(env, prior, service, Rules(), ServiceRules(), rules or SocialRules())


class SocialEquations(unittest.TestCase):
    def test_positive_hand_calculation(self):
        self.assertEqual(wom_probability(.75, .8, .6, ServiceRules())[0], 'positive')
        self.assertAlmostEqual(wom_probability(.75, .8, .6, ServiceRules())[1], .36)

    def test_negative_hand_calculation(self):
        sign, p = wom_probability(.25, .8, .6, ServiceRules())
        self.assertEqual(sign, 'negative'); self.assertAlmostEqual(p, .36)

    def test_experience_thresholds_shared_with_M3(self):
        for s, sign in [(.399999, 'negative'), (.4, 'neutral'), (.599999, 'neutral'), (.6, 'positive')]:
            self.assertEqual(wom_probability(s, 1., 1., ServiceRules())[0], sign)

    def test_zero_energy_or_weight_no_emission(self):
        for s in [.1, .9]:
            self.assertEqual(wom_probability(s, 0., .8, ServiceRules())[1], 0.)
            self.assertEqual(wom_probability(s, .8, 0., ServiceRules())[1], 0.)

    def test_reputation_no_evaluations(self):
        self.assertEqual(reputation([], .5, ServiceRules(), SocialRules()), .5)

    def test_reputation_equal_weights_hand_calculation(self):
        self.assertAlmostEqual(reputation([.8, .2], .5, ServiceRules(), SocialRules()), 6 / 12)

    def test_negative_double_weight_hand_calculation(self):
        self.assertAlmostEqual(reputation([.8, .2], .5, ServiceRules(), social_rules(negative_evaluation_weight=2.)), 6.2 / 13)

    def test_negative_weight_strict_threshold(self):
        self.assertAlmostEqual(reputation([.4], .5, ServiceRules(), social_rules(negative_evaluation_weight=2.)), 5.4 / 11)

    def test_invalid_domains_rejected(self):
        for changes in [{'wom_enabled': 1}, {'episode_message_budget': 0}, {'episode_message_budget': 1.5},
                        {'energy_decay': 1.01}, {'positive_trust_increment': -1}, {'reputation_prior_weight': 0},
                        {'negative_evaluation_weight': float('nan')}, {'referral_consent_probability': -1}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                social_rules(**changes)
        for score in [None, float('nan'), -1, 1.1]:
            with self.subTest(score=score), self.assertRaises(ValueError):
                wom_probability(score, .8, .8, ServiceRules())

    def test_rule_schema_and_immutability(self):
        with self.assertRaises(ValueError): SocialRules({})
        with self.assertRaises(TypeError): SocialRules().values['energy_decay'] = .1


class WomAndReferrals(unittest.TestCase):
    def test_positive_message_consent_and_energy(self):
        r = run_month(social_fixture(), initial_state(social_fixture()))
        e = r.wom_events[0]
        self.assertEqual((e.sender_id, e.receiver_id, e.sign), (0, 1, 'positive'))
        self.assertAlmostEqual(e.trust_delta, .08)
        self.assertTrue(e.consent); self.assertTrue(e.referral_winner)
        self.assertEqual(r.state.episodes[0].recipients, (1,))
        self.assertEqual(r.state.episodes[0].messages_left, 2)
        self.assertEqual(r.state.episodes[0].energy, .8)
        self.assertEqual(r.new_referrals[0].agenda_effective_month, 2)

    def test_negative_awareness_and_trust_without_agenda(self):
        env = social_fixture(problem=True)
        r = run_month(env, initial_state(env)); e = r.wom_events[0]
        self.assertEqual(e.sign, 'negative'); self.assertAlmostEqual(e.trust_delta, -.12)
        c = r.state.core.customers[e.receiver_id]
        self.assertTrue(c.aware); self.assertFalse(c.in_agenda)
        self.assertIsNone(e.consent); self.assertFalse(r.new_referrals)

    def test_consent_bernoulli_strict_boundary(self):
        env = set_draw(social_fixture(), 0, 1, 'referral_consent', .5)
        r = run_month(env, initial_state(env))
        self.assertFalse(r.wom_events[0].consent)
        self.assertFalse(r.state.core.customers[1].in_agenda)
        self.assertTrue(r.state.core.customers[1].aware)

    def test_emission_bernoulli_strict_boundary(self):
        env, prior, service = manual_social_case((.75,), weight=.8)
        env = set_draw(env, 0, 1, 'wom_emission', .75 * .8)
        r = close_case((env, prior, service))
        self.assertFalse(r.wom_events); self.assertEqual(r.state.episodes[0].messages_left, 3)
        self.assertEqual(r.state.episodes[0].energy, .8)

    def test_neutral_no_messages_at_zero_draw(self):
        r = close_case(manual_social_case((.5,)))
        self.assertFalse(r.wom_events); self.assertEqual(r.wom_attempts[0].outcome, 'neutral')
        self.assertEqual(r.state.episodes[0].energy, .8)

    def test_target_uniform_index_sorted_identifiers(self):
        for draw, expected in [(0., 1), (.249999, 1), (.25, 2), (.5, 3), (.999999, 4)]:
            env = set_draw(social_fixture(), 0, 1, 'wom_target', draw)
            self.assertEqual(run_month(env, initial_state(env)).wom_events[0].receiver_id, expected)

    def test_no_neighbor_but_energy_decays(self):
        env = social_fixture(edges=[])
        r = run_month(env, initial_state(env))
        self.assertFalse(r.wom_events); self.assertEqual(r.wom_attempts[0].outcome, 'no_eligible_neighbor')
        self.assertEqual(r.state.episodes[0].energy, .8)
        self.assertEqual(r.summary['transactions'], 1)

    def test_three_messages_no_repeated_recipient(self):
        results = run_simulation(social_fixture(), 5)
        events = [e for r in results for e in r.wom_events]
        self.assertEqual([e.receiver_id for e in events], [1, 2, 3])
        self.assertEqual(results[-1].state.episodes[0].messages_left, 0)
        self.assertEqual(results[-1].wom_attempts[0].outcome, 'budget_exhausted')
        self.assertAlmostEqual(results[-1].state.episodes[0].energy, .8 ** 5)

    def test_fewer_neighbors_than_budget(self):
        results = run_simulation(social_fixture(n=2), 4)
        self.assertEqual(sum(len(r.wom_events) for r in results), 1)
        self.assertEqual(results[-1].state.episodes[0].messages_left, 2)
        self.assertEqual(results[-1].wom_attempts[0].outcome, 'no_eligible_neighbor')

    def test_disabled_no_social_receiver_changes(self):
        env = social_fixture()
        results = run_simulation(env, 3, social_rules=social_rules(wom_enabled=False))
        self.assertFalse([e for r in results for e in r.wom_events])
        self.assertFalse(results[-1].state.referrals)
        for old, new in zip(env.customers, results[-1].state.core.customers):
            self.assertEqual((old.initial_trust, old.aware, old.in_agenda), (new.trust_at_start, new.aware, new.in_agenda))
        self.assertNotEqual(results[-1].state.core.reputation, .5)

    def test_aggregate_clip_once_at_upper_boundary(self):
        r = close_case(manual_social_case((.9, .1), trust=.95))
        change = r.trust_changes[0]
        self.assertAlmostEqual(change.summed_delta, -.04)
        self.assertAlmostEqual(change.trust_after, .91)
        self.assertNotAlmostEqual(change.trust_after, .88)
        self.assertTrue(all(math.isclose(e.receiver_trust_after_month, .91) for e in r.wom_events))

    def test_aggregate_clip_once_at_lower_boundary(self):
        r = close_case(manual_social_case((.1, .9), trust=.03))
        self.assertEqual(r.trust_changes[0].trust_after, 0.)

    def test_order_of_episodes_does_not_change_events(self):
        env = social_fixture(buyers=(0, 1), edges=[(0, 2, .8), (1, 2, .8)])
        first = run_month(env, initial_state(env))
        normal = run_month(env, first.state)
        reverse = run_month(env, replace(first.state, episodes=first.state.episodes[::-1]))
        self.assertEqual(normal, reverse)

    def test_duplicate_consents_one_origin_lowest_sender(self):
        r = close_case(manual_social_case((.9, .8)))
        self.assertEqual(r.summary['referral_consents'], 2)
        self.assertEqual(len(r.new_referrals), 1)
        self.assertEqual(r.new_referrals[0].sender_id, 0)
        self.assertEqual(sum(e.referral_winner for e in r.wom_events), 1)
        self.assertEqual(r.state.exposures[2].positive, 2)

    def test_already_in_agenda_never_new_referral(self):
        env = social_fixture(n=2, buyers=(0, 1), edges=[(0, 1, .8)])
        r = run_month(env, initial_state(env))
        self.assertTrue(r.wom_events); self.assertFalse(r.new_referrals)
        self.assertTrue(all(e.consent is None for e in r.wom_events))
        self.assertTrue(all(c.access_source == 'initial' for c in r.state.core.customers))

    def test_no_relay_by_unpurchased_recipient(self):
        env = social_fixture(n=3, edges=[(0, 1, .8), (1, 2, .8)])
        results = run_simulation(env, 3)
        self.assertEqual([e.sender_id for r in results for e in r.wom_events], [0])
        self.assertFalse(results[-1].state.core.customers[2].aware)

    def test_alternative_budget_and_decay(self):
        results = run_simulation(social_fixture(), 3, social_rules=social_rules(episode_message_budget=1, energy_decay=.6))
        self.assertEqual(sum(len(r.wom_events) for r in results), 1)
        self.assertAlmostEqual(results[-1].state.episodes[0].energy, .6 ** 3)


class MonthlyIntegration(unittest.TestCase):
    def test_referral_contact_only_next_month_and_provenance(self):
        env = set_draw(social_fixture(), 1, 2, 'conversation', 0.)
        first, second = run_simulation(env, 2)
        self.assertEqual([i.customer_id for i in first.service.commercial.interactions], [0])
        self.assertIn(1, [i.customer_id for i in second.service.commercial.interactions])
        a = next(a for a in second.acquisition_records if a.customer_id == 1)
        self.assertTrue(a.acquisition_by_referral)
        self.assertEqual(a.positive_exposures_before_month, 1)
        self.assertEqual(a.negative_exposures_before_month, 0)
        self.assertEqual(a.access_effective_month, 2)
        self.assertEqual(a.access_event_id, first.new_referrals[0].event_id)

    def test_repurchase_replaces_episode_and_single_evaluation(self):
        env = set_draw(social_fixture(), 0, 2, 'conversation', 0.)
        first, second = run_simulation(env, 2)
        self.assertEqual(second.summary['repurchases'], 1)
        self.assertEqual(len(second.state.evaluations), 1)
        self.assertEqual(second.state.episodes[0].transaction_id, 'm2:c0')
        self.assertEqual(second.wom_events[0].receiver_id, 1)
        self.assertEqual(second.state.episodes[0].messages_left, 2)
        self.assertEqual(second.state.episodes[0].energy, .8)
        self.assertEqual(second.evaluation_changes[0].reason, 'repurchase_replaces')
        self.assertEqual(second.state.referrals[0], first.state.referrals[0])
        self.assertEqual(second.summary['new_referrals'], 0)

    def test_reactivation_after_inactive_window(self):
        env = set_draw(social_fixture(), 0, 5, 'conversation', 0.)
        results = run_simulation(env, 5)
        self.assertEqual(results[3].customer_rows[0]['relationship'], 'inactive')
        self.assertEqual(results[4].summary['repurchases'], 1)
        self.assertEqual(results[4].summary['reactivations'], 1)
        self.assertEqual(results[4].summary['first_purchases'], 0)

    def test_recovery_changes_current_wom_not_historical_message(self):
        env = social_fixture(problem=True)
        for process in ['followup', 'recovery_attempt', 'recovery_success']:
            env = set_draw(env, 0, 2, process, 0.)
        first, second = run_simulation(env, 2)
        old = first.wom_events[0]
        self.assertEqual(old.sign, 'negative')
        self.assertEqual(second.service.service_events[0].recovery_outcome, 'succeeded')
        self.assertEqual(second.wom_attempts[0].outcome, 'neutral')
        self.assertFalse(second.wom_events)
        self.assertEqual(second.evaluation_changes[0].reason, 'recovery_updates')
        self.assertEqual(second.state.core.transactions[0], first.state.core.transactions[0])
        self.assertEqual(first.wom_events[0], old)
        self.assertEqual(second.state.episodes[0].messages_left, 2)
        self.assertAlmostEqual(second.state.episodes[0].energy, .64)

    def test_recovery_then_repurchase_uses_new_experience(self):
        env = social_fixture(problem=True)
        for process in ['followup', 'recovery_attempt', 'recovery_success', 'conversation']:
            env = set_draw(env, 0, 2, process, 0.)
        first, second = run_simulation(env, 2)
        self.assertEqual(second.service.service_events[0].recovery_outcome, 'succeeded')
        self.assertEqual(second.state.evaluations[0].transaction_id, 'm2:c0')
        self.assertEqual(second.wom_events[0].transaction_id, 'm2:c0')
        self.assertEqual(second.wom_events[0].sign, 'negative')
        self.assertEqual(second.evaluation_changes[0].reason, 'repurchase_replaces')

    def test_reputation_and_trust_feed_next_month_equations(self):
        from article6.m2_rules import conversation_probability
        env = social_fixture(n=2, buyers=(0, 1))
        first, second = run_simulation(env, 2)
        for interaction in second.service.commercial.interactions:
            c = first.state.core.customers[interaction.customer_id]
            expected = conversation_probability(env.config.capabilities[1], c.trust_at_start,
                                                 first.state.core.reputation, c.contact_attempts, Rules())
            self.assertEqual(interaction.conversation_probability, expected)
        self.assertEqual(second.summary['reputation_at_start'], first.summary['reputation_at_close'])

    def test_reputation_has_no_WOM_double_counting(self):
        env = social_fixture()
        on = run_month(env, initial_state(env))
        off = run_month(env, initial_state(env), social_rules=social_rules(wom_enabled=False))
        self.assertTrue(on.wom_events)
        self.assertEqual(on.state.evaluations, off.state.evaluations)
        self.assertEqual(on.state.core.reputation, off.state.core.reputation)

    def test_inactive_buyer_evaluation_retained(self):
        results = run_simulation(social_fixture(), 5)
        self.assertEqual(results[-1].summary['active_customers'], 0)
        self.assertEqual(results[-1].summary['evaluated_customers'], 1)
        self.assertEqual(results[-1].state.core.reputation, results[0].state.core.reputation)

    def test_zero_time_no_history_no_social_activity(self):
        results = run_simulation(social_fixture(hours=0.), 3)
        for r in results:
            self.assertEqual(r.summary['transactions'], 0)
            self.assertEqual(r.summary['spent_hours'], 0)
            self.assertFalse(r.wom_events); self.assertEqual(r.state.core.reputation, .5)

    def test_existing_episode_emits_without_entrepreneur_time(self):
        env = social_fixture()
        first = run_month(env, initial_state(env))
        zero = replace(env, config=replace(env.config, parameters={**env.config.parameters, 'monthly-hours': 0.}))
        second = run_month(zero, first.state)
        self.assertEqual(second.summary['transactions'], 0)
        self.assertEqual(len(second.wom_events), 1)
        self.assertEqual(second.summary['spent_hours'], 0.)

    def test_no_agenda_reputation_alone_cannot_create_access(self):
        env = social_fixture(buyers=())
        results = run_simulation(env, 3)
        self.assertFalse(results[-1].state.core.transactions)
        self.assertEqual(results[-1].summary['agenda_next_month'], 0)
        self.assertEqual(results[-1].state.core.reputation, .5)

    def test_full_horizon_pending_61_and_no_hidden_month(self):
        env = social_fixture(n=1)
        for month in range(2, 61): env = set_draw(env, 0, month, 'conversation', 0.)
        results = run_simulation(env)
        final = results[-1]
        self.assertEqual(len(results), 60)
        self.assertEqual(len(final.state.core.transactions), 60)
        pending = [s for s in final.state.core.transaction_states if s.followup_status == 'pending']
        self.assertEqual(len(pending), 1); self.assertEqual(pending[0].followup_due_month, 61)
        self.assertEqual(len(final.state.evaluations), 1)
        with self.assertRaises(ValueError): run_month(env, final.state)
        with self.assertRaises(ValueError): run_simulation(env, 61)

    def test_native_all_profiles_domains_counts_and_pairing(self):
        fingerprints = []
        for profile in [f'P{i}' for i in range(1, 9)]:
            env = initialize(Config(profile_id=profile))
            fingerprints.append(env.fingerprints())
            for r in run_simulation(env, 6):
                self.assertTrue(r.summary['month_closed'])
                self.assertEqual(r.summary['transactions'], r.summary['first_purchases'] + r.summary['repurchases'])
                self.assertEqual(len(r.state.evaluations), r.summary['acquired_customers'])
                self.assertLessEqual(r.summary['spent_hours'], 40. + 1e-9)
                self.assertEqual(r.summary['reserved_delivery_hours'], 0.)
                self.assertTrue(0 <= r.state.core.reputation <= 1)
                self.assertEqual(len({e.sender_id for e in r.wom_events}), len(r.wom_events))
                self.assertTrue(all(0 <= c.trust_at_start <= 1 for c in r.state.core.customers))
                validate_state(env, r.state, Rules(), ServiceRules(), SocialRules())
        self.assertTrue(all(f == fingerprints[0] for f in fingerprints))

    def test_same_seed_reproducible(self):
        a = run_simulation(initialize(Config(profile_id='P8')), 4)
        b = run_simulation(initialize(Config(profile_id='P8')), 4)
        self.assertEqual(result_fingerprint(a), result_fingerprint(b))


class StateAndExportContracts(unittest.TestCase):
    def test_duplicate_episode_rejected(self):
        env = social_fixture(); state = run_month(env, initial_state(env)).state
        with self.assertRaises(ValueError): run_month(env, replace(state, episodes=state.episodes * 2))

    def test_invalid_energy_and_budget_rejected(self):
        env = social_fixture(); state = run_month(env, initial_state(env)).state
        for ep in [replace(state.episodes[0], energy=.7), replace(state.episodes[0], messages_left=3),
                   replace(state.episodes[0], recipients=(1, 1)), replace(state.episodes[0], transaction_id='wrong')]:
            with self.subTest(ep=ep), self.assertRaises(ValueError): run_month(env, replace(state, episodes=(ep,)))

    def test_missing_or_duplicate_referral_rejected(self):
        env = social_fixture(); state = run_month(env, initial_state(env)).state
        for refs in [(), state.referrals * 2, (replace(state.referrals[0], agenda_effective_month=1),)]:
            with self.subTest(refs=refs), self.assertRaises(ValueError): run_month(env, replace(state, referrals=refs))

    def test_evaluation_and_reputation_mismatch_rejected(self):
        env = social_fixture(); state = run_month(env, initial_state(env)).state
        for bad in [replace(state, evaluations=()), replace(state, evaluations=state.evaluations * 2),
                    replace(state, core=replace(state.core, reputation=.1))]:
            with self.assertRaises(ValueError): run_month(env, bad)

    def test_invalid_exposure_rejected(self):
        env = social_fixture(); state = run_month(env, initial_state(env)).state
        for exposure in [state.exposures[::-1], (replace(state.exposures[0], positive=-1), *state.exposures[1:])]:
            with self.assertRaises(ValueError): run_month(env, replace(state, exposures=exposure))

    def test_configuration_roundtrip_and_strict_metadata(self):
        config = ModelConfiguration()
        self.assertEqual(ModelConfiguration.from_dict(config.to_dict()).to_dict(), config.to_dict())
        for name, value in [('execution_mode', 'pilot'), ('model_version', '0.4.0'), ('unexpected', 0)]:
            with self.assertRaises(ValueError): ModelConfiguration.from_dict({**config.to_dict(), name: value})
        data = config.to_dict(); data['m4_parameters']['energy_decay']['source'] = 'unknown'
        with self.assertRaises(ValueError): ModelConfiguration.from_dict(data)

    def test_exports_counted_events_and_acquisition_columns(self):
        env = set_draw(social_fixture(), 1, 2, 'conversation', 0.)
        results = run_simulation(env, 2)
        config = ModelConfiguration()
        config = replace(config, service=replace(config.service, commercial=replace(config.service.commercial, m1=env.config)))
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / 'run'
            export_simulation(env, config, results, target)
            def read(name):
                with (target / name).open() as handle:
                    return list(csv.DictReader(handle))
            events = read('wom_events.csv'); transactions = read('transactions.csv')
            self.assertEqual(len(events), sum(len(r.wom_events) for r in results))
            self.assertEqual(len(transactions), len(results[-1].state.core.transactions))
            tx = next(t for t in transactions if t['customer_id'] == '1')
            self.assertEqual(tx['acquisition_by_referral'], 'true')
            self.assertEqual(tx['positive_exposures_before_month'], '1')
            self.assertEqual(tx['access_effective_month'], '2')
            manifest = json.loads((target / 'manifest.json').read_text())
            self.assertTrue(manifest['M4_executed']); self.assertFalse(manifest['full_model_pilot'])
            self.assertFalse(manifest['M5_executed'])
            self.assertEqual(manifest['result_fingerprint'], result_fingerprint(results))
            self.assertTrue(all(row['state_boundary'] == 'after_M4_month_closed' for row in read('customer_month.csv')))
            with self.assertRaises(FileExistsError): export_simulation(env, config, results, target)

    def test_export_rejects_wrong_environment_or_unclosed_sequence(self):
        env = social_fixture(); results = run_simulation(env, 2)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): export_simulation(env, ModelConfiguration(), results, Path(d) / 'a')
            config = ModelConfiguration()
            config = replace(config, service=replace(config.service, commercial=replace(config.service.commercial, m1=env.config)))
            with self.assertRaises(ValueError): export_simulation(env, config, results[1:], Path(d) / 'b')

    def test_empty_event_files_preserve_headers(self):
        env = initialize(Config(parameters={**Config().parameters, 'monthly-hours': 0.}))
        config = ModelConfiguration()
        config = replace(config, service=replace(config.service, commercial=replace(config.service.commercial, m1=env.config)))
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / 'run'
            export_simulation(env, config, run_simulation(env, 1), target)
            for name, column in [('wom_events.csv', 'event_id'), ('referrals.csv', 'agenda_effective_month'),
                                 ('transactions.csv', 'initial_satisfaction'), ('evaluation_changes.csv', 'reason')]:
                with (target / name).open() as handle:
                    reader = csv.DictReader(handle)
                    self.assertIn(column, reader.fieldnames); self.assertFalse(list(reader))


if __name__ == '__main__':
    unittest.main()
