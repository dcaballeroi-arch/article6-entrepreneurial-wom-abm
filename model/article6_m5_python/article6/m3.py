"""Integrated commerce and service. M4 remains an explicit unfinished boundary."""
from dataclasses import dataclass, replace, asdict
import math

from .m1 import _integer, _finite
from .m2 import (CustomerContext, MonthContext, ServiceUse, TimeBudget, initial_context,
                 run_commercial_phase, validate_context)
from .m2_rules import Rules
from .m3_rules import (ServiceRules, delivery_outcome, experience, recovery_eligible,
                       recovered_satisfaction, unit)


@dataclass(frozen=True)
class Transaction:
    transaction_id: str
    customer_id: int
    month: int
    purchase_ordinal: int
    first_purchase: bool
    repurchase: bool
    reactivation: bool
    access_source: str
    need_estimate: float
    fit_estimate: float
    promise: float
    inflation_raw: float
    inflation_effective: float
    delivery_hours: float
    delivery_time_event_sequence: int
    operational_efficiency: float
    service_error_probability: float
    potential_value: float
    service_error: bool
    error_severity: str
    loss_fraction: float
    delivery_factor: float
    realized_value: float
    gap: float
    initial_satisfaction: float
    initial_experience: str
    u_delivery_error: float
    u_delivery_severity: float
    u_delivery_value: float


@dataclass(frozen=True)
class TransactionState:
    transaction_id: str
    satisfaction_current: float
    followup_due_month: int
    followup_status: str = 'pending'
    recovery_status: str = 'not_evaluated'
    service_processed_month: int | None = None


@dataclass(frozen=True)
class SimulationState:
    last_month: int
    customers: tuple[CustomerContext, ...]
    transactions: tuple[Transaction, ...]
    transaction_states: tuple[TransactionState, ...]
    reputation: float
    stage: str = 'ready_for_month'


@dataclass(frozen=True)
class ServiceEvent:
    month: int
    transaction_id: str
    customer_id: int
    priority: float
    followup_probability: float
    u_followup: float
    followup_outcome: str
    followup_hours: float
    recovery_eligible: bool | None
    recovery_attempt_probability: float | None
    u_recovery_attempt: float | None
    recovery_outcome: str
    recovery_success_probability: float | None
    u_recovery_success: float | None
    recovery_hours: float
    satisfaction_before: float
    satisfaction_after: float
    satisfaction_change: float
    available_hours_before: float
    available_hours_after: float


@dataclass(frozen=True)
class MonthResult:
    month: int
    state: SimulationState
    commercial: object
    service_events: tuple[ServiceEvent, ...]
    new_transactions: tuple[Transaction, ...]
    summary: dict
    customer_rows: tuple[dict, ...]
    status: str = 'M3_complete_awaiting_M4'


def initial_state(env):
    ctx = initial_context(env)
    return SimulationState(0, ctx.customers, (), (), ctx.reputation_at_start)


def hold_social_inputs_for_verification(state):
    """Explicit diagnostic transition. Does not simulate WOM, referrals or reputation."""
    if state.stage != 'awaiting_M4':
        raise ValueError('Diagnostic transition requires the M4 boundary')
    return replace(state, stage='ready_for_month')


def validate_state(env, state, commercial_rules, service_rules):
    _integer(state.last_month, 0, env.config.parameters['horizon-months'], 'last month')
    if state.stage != 'ready_for_month':
        raise ValueError('M4 is pending; use the explicit diagnostic transition for isolated verification')
    if state.last_month >= env.config.parameters['horizon-months']:
        raise ValueError('The configured horizon has ended')
    validate_context(env, MonthContext(state.last_month + 1, state.reputation, state.customers), commercial_rules)
    transactions = {tx.transaction_id: tx for tx in state.transactions}
    states = {s.transaction_id: s for s in state.transaction_states}
    if len(transactions) != len(state.transactions) or len(states) != len(state.transaction_states) or set(transactions) != set(states):
        raise ValueError('Transaction identities and states must be unique and complete')
    histories = {i: [] for i in range(len(state.customers))}
    pairs = set()
    for tx in state.transactions:
        _integer(tx.customer_id, 0, len(state.customers) - 1, 'transaction customer')
        _integer(tx.month, 1, state.last_month, 'transaction month')
        if (tx.customer_id, tx.month) in pairs:
            raise ValueError('More than one transaction per customer and month')
        pairs.add((tx.customer_id, tx.month))
        histories[tx.customer_id].append(tx)
        unit(tx.initial_satisfaction, 'initial satisfaction')
        unit(tx.realized_value, 'realized value')
        unit(tx.promise, 'promise')
        if not math.isclose(tx.gap, tx.promise - tx.realized_value, rel_tol=0, abs_tol=1e-12):
            raise ValueError('Historical gap does not match promise and delivered value')
        if tx.initial_experience != experience(tx.initial_satisfaction, service_rules):
            raise ValueError('Initial experience does not match initial satisfaction')
        status = states[tx.transaction_id]
        unit(status.satisfaction_current, 'current satisfaction')
        if status.followup_due_month != tx.month + 1:
            raise ValueError('Follow-up must be due in the next month')
        if status.followup_status not in {'pending', 'completed', 'omitted_expired', 'blocked_expired'}:
            raise ValueError('Unknown follow-up status')
        if status.followup_status == 'pending':
            if status.followup_due_month <= state.last_month or status.service_processed_month is not None:
                raise ValueError('Overdue or already processed pending follow-up')
            if status.satisfaction_current != tx.initial_satisfaction or status.recovery_status != 'not_evaluated':
                raise ValueError('Pending follow-up cannot have a recovery outcome')
        else:
            if status.service_processed_month != status.followup_due_month or status.service_processed_month > state.last_month:
                raise ValueError('Processed follow-up has an invalid month')
            valid_recovery = ({'not_reached_followup_omitted'} if status.followup_status == 'omitted_expired'
                              else {'not_reached_followup_blocked'} if status.followup_status == 'blocked_expired'
                              else {'not_eligible', 'not_attempted_draw', 'blocked_time', 'failed', 'succeeded'})
            if status.recovery_status not in valid_recovery:
                raise ValueError('Recovery outcome does not match follow-up status')
            expected = (recovered_satisfaction(tx.initial_satisfaction, env.config.capabilities[0], service_rules)
                        if status.recovery_status == 'succeeded' else tx.initial_satisfaction)
            if not math.isclose(status.satisfaction_current, expected, abs_tol=1e-12, rel_tol=0):
                raise ValueError('Current satisfaction does not match recovery outcome')
    for c in state.customers:
        history = sorted(histories[c.customer_id], key=lambda tx: tx.month)
        if len(history) != c.purchases:
            raise ValueError('Purchase count does not match history')
        if any(tx.purchase_ordinal != j + 1 for j, tx in enumerate(history)):
            raise ValueError('Purchase ordinals do not match history')
        if history:
            last = history[-1]
            if c.last_purchase_month != last.month or c.last_satisfaction != states[last.transaction_id].satisfaction_current:
                raise ValueError('Latest customer experience does not match transaction state')


def process_followups(env, state, month, commercial_rules, service_rules, budget):
    """Resolve each due opportunity once; history is immutable, current ratings are separate."""
    k, s, v = env.config.capabilities
    customers = list(state.customers)
    ratings = {item.transaction_id: item for item in state.transaction_states}
    due = [tx for tx in state.transactions if ratings[tx.transaction_id].followup_status == 'pending'
           and ratings[tx.transaction_id].followup_due_month == month]
    due.sort(key=lambda tx: (env.draw(tx.customer_id, month, 'priority_followup'), tx.customer_id))
    events, uses = [], []
    followup_cost = commercial_rules['followup_hours_base'] / (commercial_rules['skill_time_offset'] + s)
    for tx in due:
        i, key = tx.customer_id, tx.transaction_id
        old = ratings[key]
        before = budget.available
        p_followup = service_rules['followup_probability_base'] + service_rules['followup_values_coefficient'] * v
        uf = env.draw(i, month, 'followup')
        row = ServiceEvent(month, key, i, env.draw(i, month, 'priority_followup'), p_followup, uf,
                           'omitted_expired', 0., None, None, None, 'not_reached_followup_omitted',
                           None, None, 0., old.satisfaction_current, old.satisfaction_current, 0., before, before)
        current = old.satisfaction_current
        if uf < p_followup:
            if not budget.spend(i, 'followup', followup_cost):
                row = replace(row, followup_outcome='blocked_expired', recovery_outcome='not_reached_followup_blocked')
            else:
                uses.append(ServiceUse(i, 'followup', followup_cost))
                eligible = recovery_eligible(tx.initial_satisfaction, tx.service_error, tx.gap, service_rules)
                row = replace(row, followup_outcome='completed', followup_hours=followup_cost,
                              recovery_eligible=eligible, recovery_outcome='not_eligible')
                if eligible:
                    ua = env.draw(i, month, 'recovery_attempt')
                    row = replace(row, recovery_attempt_probability=v, u_recovery_attempt=ua,
                                  recovery_outcome='not_attempted_draw')
                    if ua < v:
                        if not budget.spend(i, 'recovery', commercial_rules['recovery_hours']):
                            row = replace(row, recovery_outcome='blocked_time')
                        else:
                            uses.append(ServiceUse(i, 'recovery', commercial_rules['recovery_hours']))
                            ps = service_rules['recovery_success_base'] + service_rules['recovery_knowledge_coefficient'] * k
                            us = env.draw(i, month, 'recovery_success')
                            success = us < ps
                            if success:
                                current = recovered_satisfaction(tx.initial_satisfaction, k, service_rules)
                            row = replace(row, recovery_success_probability=ps, u_recovery_success=us,
                                          recovery_hours=commercial_rules['recovery_hours'],
                                          recovery_outcome='succeeded' if success else 'failed')
        row = replace(row, satisfaction_after=current, satisfaction_change=current - old.satisfaction_current,
                      available_hours_after=budget.available)
        events.append(row)
        ratings[key] = replace(old, satisfaction_current=current, followup_status=row.followup_outcome,
                               recovery_status=row.recovery_outcome, service_processed_month=month)
        # Due purchases are the latest purchase at the start of this month.
        if customers[i].last_purchase_month == tx.month:
            customers[i] = replace(customers[i], last_satisfaction=current)
    return tuple(customers), ratings, tuple(events), tuple(uses)


def customer_rows(state, commercial_rules, service_rules):
    latest = {tx.customer_id: tx for tx in sorted(state.transactions, key=lambda tx: tx.month)}
    ratings = {s.transaction_id: s for s in state.transaction_states}
    rows = []
    for c in state.customers:
        tx = latest.get(c.customer_id)
        relationship = c.relationship_at_previous_close(state.last_month + 1, commercial_rules['active_window_months'])
        rows.append({'month': state.last_month, **asdict(c), 'relationship': relationship,
                     'experience': experience(c.last_satisfaction, service_rules),
                     'latest_transaction_id': tx.transaction_id if tx else '',
                     'pending_followup': bool(tx and ratings[tx.transaction_id].followup_status == 'pending'),
                     'state_boundary': 'after_M3_before_M4'})
    return tuple(rows)


def run_month(env, state, commercial_rules=None, service_rules=None):
    commercial_rules = Rules() if commercial_rules is None else commercial_rules
    service_rules = ServiceRules() if service_rules is None else service_rules
    validate_state(env, state, commercial_rules, service_rules)
    month = state.last_month + 1
    p = env.config.parameters
    budget = TimeBudget(p['monthly-hours'], commercial_rules['time_tolerance'])
    people, ratings, service_events, service_uses = process_followups(
        env, state, month, commercial_rules, service_rules, budget)
    context = MonthContext(month, state.reputation, people, service_uses)
    customers = list(people)
    new_transactions = []

    def deliver(intent, shared_budget):
        i = intent.customer_id
        latent = env.customers[i]
        result = delivery_outcome(latent.need, latent.fit, p['product-quality'], p['product-complexity'],
                                  env.config.capabilities[0], intent.promise, latent.price_burden,
                                  env.draw(i, month, 'delivery_error'), env.draw(i, month, 'delivery_severity'),
                                  env.draw(i, month, 'delivery_value'), commercial_rules, service_rules)
        shared_budget.consume(intent.reservation_id)
        tx = Transaction(intent.reservation_id, i, month, intent.purchase_ordinal, intent.first_purchase,
                         intent.repurchase, intent.reactivation, intent.access_source, intent.need_estimate,
                         intent.fit_estimate, intent.promise, intent.inflation_raw, intent.inflation_effective,
                         intent.delivery_hours_reserved, shared_budget.events[-1].sequence, **asdict(result))
        new_transactions.append(tx)
        ratings[tx.transaction_id] = TransactionState(tx.transaction_id, tx.initial_satisfaction, month + 1)
        customers[i] = replace(customers[i], purchases=intent.purchase_ordinal, last_purchase_month=month,
                               last_satisfaction=tx.initial_satisfaction)

    commercial = run_commercial_phase(env, commercial_rules, context, time_budget=budget, on_purchase=deliver)
    for i, updated in enumerate(commercial.customers_after_contacts):
        customers[i] = replace(customers[i], contact_attempts=updated.contact_attempts)
    final = SimulationState(month, tuple(customers), state.transactions + tuple(new_transactions),
                            tuple(ratings.values()), state.reputation, stage='awaiting_M4')
    rows = customer_rows(final, commercial_rules, service_rules)
    if budget.reservations or len(new_transactions) != len(commercial.purchase_intents):
        raise AssertionError('Every accepted purchase must be delivered exactly once this month')
    base = commercial.summary()
    mean = lambda values: math.fsum(values) / len(values) if values else None
    followups = sum(e.followup_outcome == 'completed' for e in service_events)
    summary = {**base, 'status': 'M3_complete_awaiting_M4', 'm3_complete': True, 'M4_executed': False,
               'transactions': len(new_transactions),
               'deliveries': len(new_transactions), 'delivery_hours': math.fsum(t.delivery_hours for t in new_transactions),
               'first_purchases': sum(t.first_purchase for t in new_transactions),
               'repurchases': sum(t.repurchase for t in new_transactions),
               'reactivations': sum(t.reactivation for t in new_transactions),
               'acquired_customers': sum(c.purchases > 0 for c in customers),
               'active_customers': sum(r['relationship'] == 'active' for r in rows),
               'value_sum': math.fsum(t.realized_value for t in new_transactions),
               'mean_realized_value': mean([t.realized_value for t in new_transactions]),
               'mean_gap': mean([t.gap for t in new_transactions]),
               'mean_initial_satisfaction': mean([t.initial_satisfaction for t in new_transactions]),
               'mean_current_satisfaction_active': mean([r['last_satisfaction'] for r in rows if r['relationship'] == 'active']),
               'service_errors': sum(t.service_error for t in new_transactions),
               'followup_opportunities': len(service_events), 'followups_completed': followups,
               'followups_omitted_expired': sum(e.followup_outcome == 'omitted_expired' for e in service_events),
               'followups_blocked_expired': sum(e.followup_outcome == 'blocked_expired' for e in service_events),
               'recovery_attempts': sum(e.recovery_outcome in {'succeeded', 'failed'} for e in service_events),
               'recovery_successes': sum(e.recovery_outcome == 'succeeded' for e in service_events),
               'recovery_improvement_sum': math.fsum(e.satisfaction_change for e in service_events),
               'pending_followups': sum(s.followup_status == 'pending' for s in ratings.values()),
               'reputation_at_start': state.reputation,
               'external_inputs_policy': 'fixed_for_M3_verification'}
    return MonthResult(month, final, commercial, service_events, tuple(new_transactions), summary, rows)


def run_diagnostic(env, months=2, commercial_rules=None, service_rules=None):
    """Isolated M1–M3 verification, holding social inputs fixed; never a full-model pilot."""
    _integer(months, 1, env.config.parameters['horizon-months'], 'diagnostic months')
    state = initial_state(env)
    results = []
    for month in range(1, months + 1):
        result = run_month(env, state, commercial_rules, service_rules)
        results.append(result)
        if month < months:
            state = hold_social_inputs_for_verification(result.state)
    return tuple(results)
