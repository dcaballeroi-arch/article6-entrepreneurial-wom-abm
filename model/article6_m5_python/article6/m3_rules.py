"""Delivery and customer-experience equations from specification v0.1 §6.6–6.8."""
from dataclasses import dataclass, field
from collections.abc import Mapping
from types import MappingProxyType
from .m1 import _finite
from .m2_rules import clip

VERSION = '0.4.0'
PARAMETERS = (
    ('delivery_noise_min', .90, 'multiplier', 'nonnegative', '6.6', 'Lower multiplicative delivery factor'),
    ('delivery_noise_span', .20, 'multiplier', 'nonnegative', '6.6', 'Uniform delivery-factor range'),
    ('satisfaction_intercept', .50, 'normalized', 'unit', '6.7', 'Initial satisfaction baseline'),
    ('satisfaction_value_weight', .40, 'normalized', 'nonnegative', '6.7', 'Realized-value contribution'),
    ('satisfaction_shortfall_penalty', .80, 'normalized', 'nonnegative', '6.7', 'Positive promise-gap penalty'),
    ('satisfaction_surplus_bonus', .20, 'normalized', 'nonnegative', '6.7', 'Negative promise-gap contribution'),
    ('satisfaction_price_penalty', .10, 'normalized', 'nonnegative', '6.7', 'Price-burden penalty'),
    ('dissatisfaction_threshold', .40, 'normalized', 'unit', '5 and 6.8', 'Strict dissatisfaction threshold'),
    ('satisfaction_threshold', .60, 'normalized', 'unit', '5', 'Inclusive satisfied threshold'),
    ('followup_probability_base', .20, 'probability', 'unit', '6.8', 'Follow-up probability baseline'),
    ('followup_values_coefficient', .60, 'probability', 'unit', '6.8', 'Values effect on follow-up probability'),
    ('recovery_gap_threshold', .20, 'normalized', 'unit', '6.8', 'Strict gap threshold for recovery eligibility'),
    ('recovery_success_base', .25, 'probability', 'unit', '6.8', 'Recovery success baseline'),
    ('recovery_knowledge_coefficient', .65, 'probability', 'unit', '6.8', 'Knowledge effect on recovery success'),
    ('recovery_satisfaction_cap', .60, 'normalized', 'unit', '6.8', 'Upper satisfaction after recovery'),
    ('recovery_improvement_coefficient', .20, 'normalized', 'unit', '6.8', 'Improvement per unit of knowledge'),
)
DEFAULT_SERVICE_RULES = {row[0]: row[1] for row in PARAMETERS}


@dataclass(frozen=True)
class ServiceRules:
    values: Mapping = field(default_factory=lambda: DEFAULT_SERVICE_RULES.copy())

    def __post_init__(self):
        values = dict(self.values)
        if set(values) != set(DEFAULT_SERVICE_RULES):
            raise ValueError('M3 parameter names must match the complete schema')
        for name, _, _, domain, _, _ in PARAMETERS:
            x = values[name]
            _finite(x, name)
            if x < 0 or (domain == 'unit' and x > 1):
                raise ValueError(name + ' outside its domain')
        if values['dissatisfaction_threshold'] >= values['satisfaction_threshold']:
            raise ValueError('Experience thresholds must be ordered')
        if values['recovery_satisfaction_cap'] < values['dissatisfaction_threshold']:
            raise ValueError('Recovery cap cannot reduce eligible initial satisfaction')
        for a, b in [('followup_probability_base', 'followup_values_coefficient'),
                     ('recovery_success_base', 'recovery_knowledge_coefficient')]:
            if values[a] + values[b] > 1:
                raise ValueError('Configured service probability can exceed one')
        if values['delivery_noise_min'] + values['delivery_noise_span'] > 2:
            raise ValueError('Delivery factor range must be within [0,2]')
        object.__setattr__(self, 'values', MappingProxyType(values))

    def __getitem__(self, name):
        return self.values[name]

    def catalog(self):
        return {name: {'value': self[name], 'unit': unit, 'domain': domain,
                       'mechanism': reason, 'source': 'Specification v0.1 §' + section,
                       'rationale': 'Illustrative model assumption; not empirically calibrated'}
                for name, _, unit, domain, section, reason in PARAMETERS}


def unit(value, name):
    _finite(value, name)
    if not 0 <= value <= 1:
        raise ValueError(name + ' outside [0,1]')


def draw(value, name):
    unit(value, name)
    if value == 1:
        raise ValueError(name + ' must be below one')


def experience(satisfaction, rules):
    if satisfaction is None:
        return None
    unit(satisfaction, 'satisfaction')
    if satisfaction < rules['dissatisfaction_threshold']:
        return 'dissatisfied'
    if satisfaction < rules['satisfaction_threshold']:
        return 'neutral'
    return 'satisfied'


def satisfaction(promise, realized_value, price_burden, rules):
    unit(promise, 'promise')
    unit(realized_value, 'realized value')
    _finite(price_burden, 'price burden')
    if price_burden < 0:
        raise ValueError('Negative price burden')
    gap = promise - realized_value
    score = (rules['satisfaction_intercept'] + rules['satisfaction_value_weight'] * realized_value
             - rules['satisfaction_shortfall_penalty'] * max(gap, 0.)
             + rules['satisfaction_surplus_bonus'] * max(-gap, 0.)
             - rules['satisfaction_price_penalty'] * price_burden)
    return gap, clip(score)


@dataclass(frozen=True)
class DeliveryOutcome:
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


def delivery_outcome(need, fit, quality, complexity, knowledge, promise, price_burden,
                     u_error, u_severity, u_value, commercial_rules, service_rules):
    for value, name in [(need, 'need'), (fit, 'fit'), (quality, 'quality'),
                         (complexity, 'complexity'), (knowledge, 'knowledge')]:
        unit(value, name)
    for value, name in [(u_error, 'error draw'), (u_severity, 'severity draw'), (u_value, 'value draw')]:
        draw(value, name)
    g = 1. - complexity * (1. - knowledge)
    p_error = commercial_rules['service_error_floor'] + commercial_rules['service_error_scale'] * complexity * (1. - knowledge)
    potential = quality * need * fit * g
    error = u_error < p_error
    severity, loss = 'none', 0.
    if error:
        minor = u_severity < commercial_rules['minor_error_probability']
        severity = 'minor' if minor else 'major'
        loss = commercial_rules['minor_error_loss' if minor else 'major_error_loss']
    factor = service_rules['delivery_noise_min'] + service_rules['delivery_noise_span'] * u_value
    realized = clip(potential * (1. - loss) * factor)
    gap, initial = satisfaction(promise, realized, price_burden, service_rules)
    return DeliveryOutcome(g, p_error, potential, error, severity, loss, factor, realized, gap,
                           initial, experience(initial, service_rules), u_error, u_severity, u_value)


def recovery_eligible(initial_satisfaction, service_error, gap, rules):
    return (initial_satisfaction < rules['dissatisfaction_threshold']
            and (service_error or gap > rules['recovery_gap_threshold']))


def recovered_satisfaction(initial_satisfaction, knowledge, rules):
    return min(rules['recovery_satisfaction_cap'],
               initial_satisfaction + rules['recovery_improvement_coefficient'] * knowledge)
