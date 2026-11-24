"""M2 commercial phase. Stops before M3 delivery, experience and month closure."""
from dataclasses import dataclass, field, replace, asdict
import math

from .m1 import Environment, _finite, _integer
from .m2_rules import (Rules, contact_cost, conversation_probability, diagnose,
                       filter_triggered, make_offer, purchase_probability)


@dataclass(frozen=True)
class TimeEvent:
    sequence: int
    customer_id: int
    activity: str
    action: str
    hours: float
    available_before: float
    available_after: float
    reservation_id: str = ''


@dataclass(frozen=True)
class Reservation:
    reservation_id: str
    customer_id: int
    hours: float


class TimeBudget:
    """Separate spent time from committed capacity; rejected offers release capacity."""
    def __init__(self, total, tolerance=1e-9):
        _finite(total, 'total hours')
        _finite(tolerance, 'tolerance')
        if total < 0 or not 0 < tolerance <= 1e-9:
            raise ValueError('Invalid budget or tolerance')
        self.total, self.tolerance = float(total), tolerance
        self.events = []
        self.reservations = {}

    @property
    def spent(self):
        return math.fsum(e.hours for e in self.events if e.action in {'spend', 'consume_reservation'})

    @property
    def reserved(self):
        return math.fsum(r.hours for r in self.reservations.values())

    @property
    def available(self):
        return max(0., self.total - self.spent - self.reserved)

    def can_cover(self, hours):
        _finite(hours, 'activity hours')
        if hours < 0:
            raise ValueError('Negative activity cost')
        # Tolerance applies only to roundoff, not to a genuinely insufficient budget.
        slack = min(self.tolerance, 16 * math.ulp(max(self.total, self.spent + self.reserved, hours)))
        return hours <= self.available + slack

    def _event(self, customer, activity, action, hours, before, reservation_id=''):
        self.events.append(TimeEvent(len(self.events), customer, activity, action, hours,
                                     before, before, reservation_id))
        self.events[-1] = replace(self.events[-1], available_after=self.available)
        if self.spent + self.reserved > self.total + self.tolerance:
            raise AssertionError('Time accounting exceeded monthly budget')

    def spend(self, customer, activity, hours):
        before = self.available
        if not self.can_cover(hours):
            self._event(customer, activity, 'blocked', hours, before)
            return False
        self._event(customer, activity, 'spend', hours, before)
        return True

    def block(self, customer, activity, required):
        if self.can_cover(required):
            raise ValueError('Cannot mark affordable activity as blocked')
        self._event(customer, activity, 'blocked', required, self.available)

    def reserve(self, key, customer, hours):
        if key in self.reservations:
            raise ValueError('Duplicate reservation')
        if not self.can_cover(hours):
            raise ValueError('Insufficient delivery capacity')
        before = self.available
        self.reservations[key] = Reservation(key, customer, hours)
        self._event(customer, 'delivery', 'reserve', hours, before, key)

    def release(self, key):
        before = self.available
        r = self.reservations.pop(key)
        self._event(r.customer_id, 'delivery', 'release', r.hours, before, key)

    def consume(self, key):
        """Accounting hook for M3: convert a reservation into time spent exactly once."""
        before = self.available
        r = self.reservations.pop(key)
        self._event(r.customer_id, 'delivery', 'consume_reservation', r.hours, before, key)


@dataclass(frozen=True)
class CustomerContext:
    customer_id: int
    in_agenda: bool
    aware: bool
    access_source: str
    trust_at_start: float
    contact_attempts: int = 0
    purchases: int = 0
    last_purchase_month: int | None = None
    last_satisfaction: float | None = None

    def relationship_at_previous_close(self, month, active_window):
        if self.purchases == 0:
            return 'never_bought'
        return 'active' if self.last_purchase_month >= month - active_window else 'inactive'


@dataclass(frozen=True)
class ServiceUse:
    customer_id: int
    activity: str
    hours: float


@dataclass(frozen=True)
class MonthContext:
    month: int
    reputation_at_start: float
    customers: tuple[CustomerContext, ...]
    service_uses: tuple[ServiceUse, ...] = ()
    service_phase_complete: bool = True


def initial_context(env):
    return MonthContext(1, env.config.parameters['initial-reputation'], tuple(
        CustomerContext(c.customer_id, c.in_agenda, c.aware, c.access_source, c.initial_trust)
        for c in env.customers))


def validate_context(env, context, rules):
    p = env.config.parameters
    _integer(context.month, 1, p['horizon-months'], 'month')
    _finite(context.reputation_at_start, 'reputation')
    if not 0 <= context.reputation_at_start <= 1:
        raise ValueError('Reputation outside [0,1]')
    if context.service_phase_complete is not True:
        raise ValueError('Complete the prior service phase before commercial contacts')
    if len(context.customers) != len(env.customers):
        raise ValueError('Incomplete customer context')
    for i, c in enumerate(context.customers):
        _integer(c.customer_id, 0, len(env.customers) - 1, 'customer identity')
        if c.customer_id != i:
            raise ValueError('Customer identity/order mismatch')
        if not isinstance(c.in_agenda, bool) or not isinstance(c.aware, bool):
            raise ValueError('Agenda and awareness must be boolean')
        if c.in_agenda and (not c.aware or c.access_source not in {'initial', 'referral'}):
            raise ValueError('Agenda requires awareness and an access source')
        if not c.in_agenda and c.access_source != '':
            raise ValueError('Access source without agenda membership')
        _finite(c.trust_at_start, 'trust')
        if not 0 <= c.trust_at_start <= 1:
            raise ValueError('Trust outside [0,1]')
        _integer(c.contact_attempts, 0, context.month - 1, 'previous attempts')
        _integer(c.purchases, 0, context.month - 1, 'previous purchases')
        if c.purchases == 0:
            if c.last_purchase_month is not None or c.last_satisfaction is not None:
                raise ValueError('First-time buyer has a purchase history')
        else:
            _integer(c.last_purchase_month, c.purchases, context.month - 1, 'last purchase month')
            _finite(c.last_satisfaction, 'last satisfaction')
            if not 0 <= c.last_satisfaction <= 1:
                raise ValueError('Last satisfaction outside [0,1]')
    seen = set()
    for use in context.service_uses:
        _integer(use.customer_id, 0, len(env.customers) - 1, 'service customer')
        if use.activity not in {'followup', 'recovery'}:
            raise ValueError('Unknown prior service activity')
        if (use.customer_id, use.activity) in seen:
            raise ValueError('Duplicate prior service activity')
        seen.add((use.customer_id, use.activity))
        if context.customers[use.customer_id].last_purchase_month != context.month - 1:
            raise ValueError('Service use must refer to a purchase in the previous month')
        cost = (rules['followup_hours_base'] / (rules['skill_time_offset'] + env.config.capabilities[1])
                if use.activity == 'followup' else rules['recovery_hours'])
        _finite(use.hours, 'prior service hours')
        if use.hours < 0 or not math.isclose(use.hours, cost, abs_tol=1e-12, rel_tol=0):
            raise ValueError('Prior service cost differs from configured cost')
        if use.activity == 'recovery' and (use.customer_id, 'followup') not in seen:
            raise ValueError('Recovery must follow follow-up')


@dataclass(frozen=True)
class Interaction:
    customer_id: int
    order_index: int
    group: str
    priority: float
    access_source: str
    attempts_before: int
    attempts_after: int
    attempted: bool = False
    conversation_probability: float | None = None
    u_conversation: float | None = None
    conversation: bool | None = None
    u_diagnosis_need: float | None = None
    u_diagnosis_fit: float | None = None
    need_estimate: float | None = None
    fit_estimate: float | None = None
    diagnosis_sigma: float | None = None
    need_absolute_error: float | None = None
    fit_absolute_error: float | None = None
    filter_trigger: bool | None = None
    u_refusal: float | None = None
    refused: bool | None = None
    offered: bool = False
    message_quality: float | None = None
    persuasion: float | None = None
    operational_efficiency: float | None = None
    service_error_probability: float | None = None
    expected_conditional_loss: float | None = None
    estimated_value: float | None = None
    inflation_raw: float | None = None
    inflation_effective: float | None = None
    promise: float | None = None
    purchase_probability: float | None = None
    u_purchase: float | None = None
    accepted: bool = False
    reservation_id: str = ''
    outcome: str = ''
    blocked_stage: str = ''
    hours_required: float | None = None
    hours_available_at_block: float | None = None


@dataclass(frozen=True)
class PurchaseIntent:
    reservation_id: str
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
    delivery_hours_reserved: float
    status: str = 'accepted_awaiting_M3_same_month'


@dataclass(frozen=True)
class CommercialResult:
    month: int
    interactions: tuple[Interaction, ...]
    purchase_intents: tuple[PurchaseIntent, ...]
    customers_after_contacts: tuple[CustomerContext, ...]
    time_events: tuple[TimeEvent, ...]
    reservations: tuple[Reservation, ...]
    total_hours: float
    spent_hours: float
    reserved_delivery_hours: float
    available_hours: float
    status: str = 'commercial_phase_complete_month_open'

    def summary(self):
        rows, sales = self.interactions, self.purchase_intents
        offers = sum(r.offered for r in rows)
        return {'month': self.month, 'status': self.status, 'eligible_contacts': len(rows),
                'attempts': sum(r.attempted for r in rows),
                'conversations': sum(r.conversation is True for r in rows),
                'diagnoses': sum(r.need_estimate is not None for r in rows),
                'refusals': sum(r.refused is True for r in rows), 'offers': offers,
                'accepted_purchases': len(sales), 'accepted_first_purchases': sum(s.first_purchase for s in sales),
                'accepted_repurchases': sum(s.repurchase for s in sales),
                'accepted_reactivations': sum(s.reactivation for s in sales),
                'commercial_conversion': len(sales) / offers if offers else None,
                'blocked_contact': sum(r.blocked_stage == 'contact' for r in rows),
                'blocked_diagnosis': sum(r.blocked_stage == 'diagnosis' for r in rows),
                'blocked_offer_capacity': sum(r.blocked_stage == 'offer_capacity' for r in rows),
                'total_hours': self.total_hours, 'spent_hours': self.spent_hours,
                'reserved_delivery_hours': self.reserved_delivery_hours,
                'allocated_hours': self.spent_hours + self.reserved_delivery_hours,
                'available_hours': self.available_hours, 'month_closed': False}


def run_commercial_phase(env: Environment, rules=None, context=None, *, time_budget=None, on_purchase=None):
    """Commercial phase, optionally sharing time and completing each sale through M3."""
    rules = Rules() if rules is None else rules
    context = initial_context(env) if context is None else context
    env.validate()
    validate_context(env, context, rules)
    p = env.config.parameters
    k, s, v = env.config.capabilities
    t = context.month
    budget = TimeBudget(p['monthly-hours'], rules['time_tolerance']) if time_budget is None else time_budget
    if time_budget is None:
        for use in context.service_uses:
            if not budget.spend(use.customer_id, use.activity, use.hours):
                raise ValueError('Prior service phase already exceeds monthly budget')
    else:
        expected = [(u.customer_id, u.activity, u.hours) for u in context.service_uses]
        found = [(e.customer_id, e.activity, e.hours) for e in budget.events if e.action == 'spend']
        if (budget.total != p['monthly-hours'] or budget.reservations or expected != found
                or any(e.activity not in {'followup', 'recovery'} for e in budget.events)):
            raise ValueError('Shared budget does not match the completed service phase')
    prior = {c.customer_id: c.relationship_at_previous_close(t, rules['active_window_months'])
             for c in context.customers}
    eligible = [c for c in context.customers if c.in_agenda]
    eligible.sort(key=lambda c: (prior[c.customer_id] != 'active',
                                env.draw(c.customer_id, t, 'priority_commercial'), c.customer_id))
    after = list(context.customers)
    interactions, purchases = [], []
    for order, state in enumerate(eligible):
        i = state.customer_id
        latent = env.customers[i]
        row = Interaction(i, order, prior[i], env.draw(i, t, 'priority_commercial'),
                          state.access_source, state.contact_attempts, state.contact_attempts)

        def blocked(stage, required):
            return replace(row, outcome='blocked', blocked_stage=stage,
                           hours_required=required, hours_available_at_block=budget.available)

        cost = contact_cost(s, rules)
        if not budget.spend(i, 'contact', cost):
            interactions.append(blocked('contact', cost))
            continue
        pc = conversation_probability(s, state.trust_at_start, context.reputation_at_start,
                                      state.contact_attempts, rules)
        uc = env.draw(i, t, 'conversation')
        after[i] = replace(state, contact_attempts=state.contact_attempts + 1)
        row = replace(row, attempted=True, attempts_after=state.contact_attempts + 1,
                      conversation_probability=pc, u_conversation=uc, conversation=uc < pc)
        if not row.conversation:
            interactions.append(replace(row, outcome='no_conversation'))
            continue
        if not budget.spend(i, 'diagnosis', rules['diagnosis_hours']):
            interactions.append(blocked('diagnosis', rules['diagnosis_hours']))
            continue
        un, uf = env.draw(i, t, 'diagnosis_need'), env.draw(i, t, 'diagnosis_fit')
        diagnosis = diagnose(latent.need, latent.fit, k, un, uf, rules)
        trigger = filter_triggered(diagnosis.need_estimate, diagnosis.fit_estimate, rules)
        ur = env.draw(i, t, 'refusal')
        row = replace(row, u_diagnosis_need=un, u_diagnosis_fit=uf,
                      need_estimate=diagnosis.need_estimate, fit_estimate=diagnosis.fit_estimate,
                      diagnosis_sigma=diagnosis.sigma, need_absolute_error=diagnosis.need_absolute_error,
                      fit_absolute_error=diagnosis.fit_absolute_error, filter_trigger=trigger,
                      u_refusal=ur, refused=trigger and ur < v)
        if row.refused:
            interactions.append(replace(row, outcome='refused_by_entrepreneur'))
            continue
        required = rules['offer_hours'] + rules['delivery_hours']
        if not budget.can_cover(required):
            budget.block(i, 'offer_capacity', required)
            interactions.append(blocked('offer_capacity', required))
            continue
        offer = make_offer(k, s, v, diagnosis.need_estimate, diagnosis.fit_estimate,
                           p['product-quality'], p['product-complexity'], p['commercial-pressure'], rules)
        key = f'm{t}:c{i}'
        budget.reserve(key, i, rules['delivery_hours'])
        if not budget.spend(i, 'offer', rules['offer_hours']):
            raise AssertionError('Atomic offer capacity check failed')
        pb = purchase_probability(latent.need, latent.fit, diagnosis.fit_estimate, offer,
                                  state.trust_at_start, context.reputation_at_start, latent.price_burden,
                                  latent.risk_sensitivity, state.last_satisfaction, rules)
        ub = env.draw(i, t, 'purchase')
        row = replace(row, offered=True, purchase_probability=pb, u_purchase=ub,
                      accepted=ub < pb, reservation_id=key, **asdict(offer))
        if not row.accepted:
            budget.release(key)
            interactions.append(replace(row, outcome='no_purchase'))
            continue
        purchases.append(PurchaseIntent(key, i, t, state.purchases + 1, state.purchases == 0,
                                        state.purchases > 0, prior[i] == 'inactive', state.access_source,
                                        diagnosis.need_estimate, diagnosis.fit_estimate, offer.promise,
                                        offer.inflation_raw, offer.inflation_effective, rules['delivery_hours']))
        if on_purchase is not None:
            on_purchase(purchases[-1], budget)
            consumed = [e for e in budget.events if e.action == 'consume_reservation' and e.reservation_id == key]
            if key in budget.reservations or len(consumed) != 1 or consumed[0].hours != rules['delivery_hours']:
                raise ValueError('M3 must consume exactly the purchase delivery reservation')
            purchases[-1] = replace(purchases[-1], status='delivered_same_month')
        interactions.append(replace(row, outcome='purchase_accepted'))
    result = CommercialResult(t, tuple(interactions), tuple(purchases), tuple(after), tuple(budget.events),
                              tuple(budget.reservations.values()), budget.total, budget.spent,
                              budget.reserved, budget.available)
    if on_purchase is not None:
        result = replace(result, status='commercial_and_delivery_phase_complete_month_open')
        if result.reservations:
            raise AssertionError('M3 left undelivered purchases')
    elif len(result.purchase_intents) != len(result.reservations):
        raise AssertionError('Each purchase must have exactly one delivery reservation')
    return result
