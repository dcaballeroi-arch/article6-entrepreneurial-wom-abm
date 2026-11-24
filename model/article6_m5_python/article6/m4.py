"""M1–M4 monthly integration. Social effects become commercial inputs next month."""
from dataclasses import dataclass, asdict, replace
import math
from .m1 import _integer
from .m2_rules import Rules, clip
from .m3_rules import ServiceRules, unit
from . import m3
from .m4_rules import SocialRules, wom_probability, evaluation_weight, reputation


@dataclass(frozen=True)
class Episode:
    customer_id: int
    transaction_id: str
    created_month: int
    energy: float
    messages_left: int
    recipients: tuple[int, ...] = ()


@dataclass(frozen=True)
class Exposure:
    customer_id: int
    positive: int = 0
    negative: int = 0


@dataclass(frozen=True)
class Referral:
    customer_id: int
    event_id: str
    sender_id: int
    transaction_id: str
    generated_month: int
    agenda_effective_month: int


@dataclass(frozen=True)
class Evaluation:
    customer_id: int
    transaction_id: str
    satisfaction: float
    weight: float


@dataclass(frozen=True)
class EvaluationChange:
    month: int
    customer_id: int
    previous_transaction_id: str | None
    transaction_id: str
    previous_satisfaction: float | None
    satisfaction: float
    previous_weight: float | None
    weight: float
    reason: str


@dataclass(frozen=True)
class WomAttempt:
    month: int
    sender_id: int
    transaction_id: str
    episode_created_month: int
    satisfaction: float
    energy_before: float
    energy_after: float
    messages_before: int
    messages_after: int
    eligible_neighbors: int
    receiver_id: int | None = None
    tie_weight: float | None = None
    sign: str | None = None
    probability: float | None = None
    u_target: float | None = None
    u_emission: float | None = None
    emitted: bool = False
    outcome: str = 'not_evaluated'
    event_id: str | None = None
    trust_delta: float = 0.
    receiver_trust_before: float | None = None
    receiver_trust_after_month: float | None = None
    receiver_in_agenda_before: bool | None = None
    consent_probability: float | None = None
    u_consent: float | None = None
    consent: bool | None = None
    referral_winner: bool = False


@dataclass(frozen=True)
class TrustChange:
    month: int
    customer_id: int
    positive_messages: int
    negative_messages: int
    trust_before: float
    summed_delta: float
    trust_after: float
    aware_before: bool
    aware_after: bool
    in_agenda_before: bool
    in_agenda_next_month: bool


@dataclass(frozen=True)
class AcquisitionRecord:
    month: int
    transaction_id: str
    customer_id: int
    first_purchase: bool
    access_source: str
    acquisition_by_referral: bool
    positive_exposures_before_month: int
    negative_exposures_before_month: int
    access_event_id: str | None
    access_generated_month: int | None
    access_effective_month: int | None


@dataclass(frozen=True)
class SimulationState:
    core: m3.SimulationState
    episodes: tuple[Episode, ...]
    exposures: tuple[Exposure, ...]
    referrals: tuple[Referral, ...] = ()
    evaluations: tuple[Evaluation, ...] = ()


@dataclass(frozen=True)
class MonthResult:
    month: int
    state: SimulationState
    service: m3.MonthResult
    wom_attempts: tuple[WomAttempt, ...]
    new_referrals: tuple[Referral, ...]
    trust_changes: tuple[TrustChange, ...]
    evaluation_changes: tuple[EvaluationChange, ...]
    acquisition_records: tuple[AcquisitionRecord, ...]
    summary: dict
    customer_rows: tuple[dict, ...]
    status: str = 'M4_complete_month_closed'

    @property
    def wom_events(self):
        return tuple(e for e in self.wom_attempts if e.emitted)


def initial_state(env):
    return SimulationState(m3.initial_state(env), (), tuple(Exposure(c.customer_id) for c in env.customers))


def adjacency(env):
    neighbors = {i: {} for i in range(len(env.customers))}
    for edge in env.edges:
        neighbors[edge.source][edge.target] = edge.tie_trust
        neighbors[edge.target][edge.source] = edge.tie_trust
    return neighbors


def validate_state(env, state, commercial_rules, service_rules, social_rules):
    m3.validate_state(env, state.core, commercial_rules, service_rules)
    people = state.core.customers
    latest = {tx.customer_id: tx for tx in sorted(state.core.transactions, key=lambda t: t.month)}
    expected_buyers = set(latest)
    if [e.customer_id for e in state.exposures] != list(range(len(people))):
        raise ValueError('Exposure identities must be complete and ordered')
    for exposure in state.exposures:
        _integer(exposure.positive, 0, len(people) * state.core.last_month, 'positive exposure')
        _integer(exposure.negative, 0, len(people) * state.core.last_month, 'negative exposure')
        if exposure.positive + exposure.negative and not people[exposure.customer_id].aware:
            raise ValueError('A WOM recipient must know the offer')
    episodes = {e.customer_id: e for e in state.episodes}
    if len(episodes) != len(state.episodes) or set(episodes) != expected_buyers:
        raise ValueError('Each buyer must have exactly one latest episode')
    neighbors = adjacency(env)
    for i, episode in episodes.items():
        tx = latest[i]
        if episode.transaction_id != tx.transaction_id or episode.created_month != tx.month:
            raise ValueError('Episode must belong to latest own purchase')
        unit(episode.energy, 'episode energy')
        expected_energy = social_rules['energy_decay'] ** (state.core.last_month - tx.month + 1)
        if not math.isclose(episode.energy, expected_energy, rel_tol=1e-12, abs_tol=1e-15):
            raise ValueError('Episode energy does not match monthly decay')
        _integer(episode.messages_left, 0, social_rules['episode_message_budget'], 'messages left')
        if (len(set(episode.recipients)) != len(episode.recipients)
                or not set(episode.recipients) <= set(neighbors[i])
                or episode.messages_left + len(episode.recipients) != social_rules['episode_message_budget']):
            raise ValueError('Invalid episode budget or recipients')
    referrals = {r.customer_id: r for r in state.referrals}
    if len(referrals) != len(state.referrals) or set(referrals) != {c.customer_id for c in people if c.access_source == 'referral'}:
        raise ValueError('Referral origins must be unique and complete')
    history = {tx.transaction_id: tx for tx in state.core.transactions}
    for i, ref in referrals.items():
        _integer(ref.generated_month, 1, state.core.last_month, 'referral month')
        if (ref.agenda_effective_month != ref.generated_month + 1 or ref.sender_id not in neighbors[i]
                or ref.transaction_id not in history or history[ref.transaction_id].customer_id != ref.sender_id
                or history[ref.transaction_id].month > ref.generated_month
                or not people[i].in_agenda or env.customers[i].in_agenda
                or ref.event_id != f'm{ref.generated_month}:s{ref.sender_id}:r{i}'):
            raise ValueError('Invalid referral origin')
    evaluations = {e.customer_id: e for e in state.evaluations}
    if len(evaluations) != len(state.evaluations) or set(evaluations) != expected_buyers:
        raise ValueError('Exactly one evaluation per buyer is required')
    for i, evaluation in evaluations.items():
        if (evaluation.transaction_id != latest[i].transaction_id or evaluation.satisfaction != people[i].last_satisfaction
                or evaluation.weight != evaluation_weight(evaluation.satisfaction, service_rules, social_rules)):
            raise ValueError('Evaluation does not match latest customer experience')
    expected_r = reputation([e.satisfaction for e in state.evaluations], env.config.parameters['initial-reputation'],
                            service_rules, social_rules)
    if not math.isclose(state.core.reputation, expected_r, rel_tol=0, abs_tol=1e-12):
        raise ValueError('Reputation does not match current evaluations')


def _close_month(env, previous, service, commercial_rules, service_rules, social_rules):
    month = service.month
    if service.state.stage != 'awaiting_M4' or month != previous.core.last_month + 1:
        raise ValueError('M4 must close the next completed service month exactly once')
    service = replace(service, summary={**service.summary,
                      'external_inputs_policy': 'loaded_from_previous_M4_close'})
    people = list(service.state.customers)
    episodes = {e.customer_id: e for e in previous.episodes}
    for tx in service.new_transactions:
        episodes[tx.customer_id] = Episode(tx.customer_id, tx.transaction_id, month, 1., social_rules['episode_message_budget'])
    neighbors = adjacency(env)
    attempts = []
    for sender, episode in sorted(episodes.items()):
        candidates = sorted(set(neighbors[sender]) - set(episode.recipients))
        score = people[sender].last_satisfaction
        row = WomAttempt(month, sender, episode.transaction_id, episode.created_month, score,
                         episode.energy, episode.energy * social_rules['energy_decay'], episode.messages_left,
                         episode.messages_left, len(candidates))
        recipients = episode.recipients
        if not social_rules['wom_enabled']:
            row = replace(row, outcome='disabled')
        elif episode.messages_left == 0:
            row = replace(row, outcome='budget_exhausted')
        elif not candidates:
            row = replace(row, outcome='no_eligible_neighbor')
        else:
            ut = env.draw(sender, month, 'wom_target')
            receiver = candidates[int(ut * len(candidates))]
            weight = neighbors[sender][receiver]
            sign, probability = wom_probability(score, episode.energy, weight, service_rules)
            ue = env.draw(sender, month, 'wom_emission')
            row = replace(row, receiver_id=receiver, tie_weight=weight, sign=sign, probability=probability,
                          u_target=ut, u_emission=ue, receiver_trust_before=people[receiver].trust_at_start,
                          receiver_in_agenda_before=people[receiver].in_agenda,
                          outcome='neutral' if sign == 'neutral' else 'draw_rejected')
            if ue < probability:
                delta = weight * (social_rules['positive_trust_increment'] if sign == 'positive'
                                  else -social_rules['negative_trust_decrement'])
                row = replace(row, emitted=True, outcome='emitted', event_id=f'm{month}:s{sender}:r{receiver}',
                              messages_after=episode.messages_left - 1, trust_delta=delta)
                recipients = tuple(sorted((*recipients, receiver)))
                if sign == 'positive' and not people[receiver].in_agenda:
                    uc = env.draw(sender, month, 'referral_consent')
                    pc = social_rules['referral_consent_probability']
                    row = replace(row, consent_probability=pc, u_consent=uc, consent=uc < pc)
        attempts.append(row)
        episodes[sender] = replace(episode, energy=row.energy_after, messages_left=row.messages_after, recipients=recipients)
    # All draws above use the same pre-WOM snapshot. No within-month relay or early clipping.
    by_receiver = {}
    for e in attempts:
        if e.emitted:
            by_receiver.setdefault(e.receiver_id, []).append(e)
    exposures = list(previous.exposures)
    new_referrals, trust_changes = [], []
    winners = set()
    for receiver, events in sorted(by_receiver.items()):
        old = people[receiver]
        positive = sum(e.sign == 'positive' for e in events)
        negative = len(events) - positive
        delta = math.fsum(e.trust_delta for e in events)
        trust = clip(old.trust_at_start + delta)
        consenting = [e for e in events if e.consent is True]
        if consenting:
            winner = min(consenting, key=lambda e: e.sender_id)
            winners.add(winner.event_id)
            new_referrals.append(Referral(receiver, winner.event_id, winner.sender_id,
                                          winner.transaction_id, month, month + 1))
        people[receiver] = replace(old, aware=True, trust_at_start=trust,
                                   in_agenda=old.in_agenda or bool(consenting),
                                   access_source='referral' if consenting else old.access_source)
        exposures[receiver] = replace(exposures[receiver], positive=exposures[receiver].positive + positive,
                                      negative=exposures[receiver].negative + negative)
        trust_changes.append(TrustChange(month, receiver, positive, negative, old.trust_at_start, delta,
                                         trust, old.aware, True, old.in_agenda, people[receiver].in_agenda))
    attempts = tuple(replace(e, referral_winner=e.event_id in winners,
                             receiver_trust_after_month=people[e.receiver_id].trust_at_start)
                     if e.receiver_id is not None else e for e in attempts)
    latest = {tx.customer_id: tx for tx in sorted(service.state.transactions, key=lambda t: t.month)}
    evaluations = tuple(Evaluation(i, tx.transaction_id, people[i].last_satisfaction,
                                  evaluation_weight(people[i].last_satisfaction, service_rules, social_rules))
                        for i, tx in sorted(latest.items()))
    old_evaluations = {e.customer_id: e for e in previous.evaluations}
    changes = []
    for evaluation in evaluations:
        old = old_evaluations.get(evaluation.customer_id)
        if evaluation != old:
            reason = ('first_purchase' if old is None else 'repurchase_replaces'
                      if evaluation.transaction_id != old.transaction_id else 'recovery_updates')
            changes.append(EvaluationChange(month, evaluation.customer_id, old.transaction_id if old else None,
                                            evaluation.transaction_id, old.satisfaction if old else None,
                                            evaluation.satisfaction, old.weight if old else None, evaluation.weight, reason))
    rep = reputation([e.satisfaction for e in evaluations], env.config.parameters['initial-reputation'], service_rules, social_rules)
    core = replace(service.state, customers=tuple(people), reputation=rep, stage='ready_for_month')
    final = SimulationState(core, tuple(episodes[i] for i in sorted(episodes)), tuple(exposures),
                            previous.referrals + tuple(new_referrals), evaluations)
    origins = {r.customer_id: r for r in previous.referrals}
    acquisitions = []
    for tx in service.new_transactions:
        i = tx.customer_id
        origin = origins.get(i)
        acquisitions.append(AcquisitionRecord(month, tx.transaction_id, i, tx.first_purchase, tx.access_source,
            tx.first_purchase and tx.access_source == 'referral', previous.exposures[i].positive,
            previous.exposures[i].negative, origin.event_id if origin else None,
            origin.generated_month if origin else None, origin.agenda_effective_month if origin else None))
    rows = []
    for row in m3.customer_rows(core, commercial_rules, service_rules):
        i = row['customer_id']
        episode = episodes.get(i)
        origin = next((r for r in final.referrals if r.customer_id == i), None)
        row['trust_at_close'] = row.pop('trust_at_start')
        row.update(trust_at_start=previous.core.customers[i].trust_at_start, state_boundary='after_M4_month_closed',
                   agenda_effective_month=origin.agenda_effective_month if origin else (1 if people[i].in_agenda else None),
                   positive_exposures=exposures[i].positive, negative_exposures=exposures[i].negative,
                   wom_energy=episode.energy if episode else 0., wom_messages_left=episode.messages_left if episode else 0,
                   wom_transaction_id=episode.transaction_id if episode else None,
                   wom_recipients=list(episode.recipients) if episode else [],
                   access_event_id=origin.event_id if origin else None)
        rows.append(row)
    events = [e for e in attempts if e.emitted]
    summary = {**service.summary, 'status': 'M4_complete_month_closed', 'M4_executed': True,
               'month_closed': True, 'external_inputs_policy': 'endogenous_social_inputs_next_month',
               'reputation_at_close': rep, 'reputation_change': rep - previous.core.reputation,
               'evaluated_customers': len(evaluations), 'evaluation_weight_sum': math.fsum(e.weight for e in evaluations),
               'evaluation_changes': len(changes), 'wom_positive': sum(e.sign == 'positive' for e in events),
               'wom_negative': sum(e.sign == 'negative' for e in events),
               'wom_net': sum(1 if e.sign == 'positive' else -1 for e in events),
               'wom_messages': len(events), 'referral_consents': sum(e.consent is True for e in events),
               'new_referrals': len(new_referrals), 'agenda_at_start': sum(c.in_agenda for c in previous.core.customers),
               'agenda_next_month': sum(c.in_agenda for c in people), 'aware_customers': sum(c.aware for c in people),
               'acquisitions_by_referral': sum(a.acquisition_by_referral for a in acquisitions)}
    return MonthResult(month, final, service, attempts, tuple(new_referrals), tuple(trust_changes),
                       tuple(changes), tuple(acquisitions), summary, tuple(rows))


def run_month(env, state, commercial_rules=None, service_rules=None, social_rules=None):
    commercial_rules = Rules() if commercial_rules is None else commercial_rules
    service_rules = ServiceRules() if service_rules is None else service_rules
    social_rules = SocialRules() if social_rules is None else social_rules
    validate_state(env, state, commercial_rules, service_rules, social_rules)
    service = m3.run_month(env, state.core, commercial_rules, service_rules)
    return _close_month(env, state, service, commercial_rules, service_rules, social_rules)


def run_simulation(env, months=None, commercial_rules=None, service_rules=None, social_rules=None):
    months = env.config.parameters['horizon-months'] if months is None else months
    _integer(months, 1, env.config.parameters['horizon-months'], 'simulation months')
    state, results = initial_state(env), []
    for _ in range(int(months)):
        result = run_month(env, state, commercial_rules, service_rules, social_rules)
        results.append(result)
        state = result.state
    return tuple(results)
