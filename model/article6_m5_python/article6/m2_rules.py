"""Equations and named assumptions from scientific specification v0.1, §6.1–6.5."""
from dataclasses import dataclass, field
from types import MappingProxyType
from collections.abc import Mapping
import math

from .m1 import _finite, _integer

VERSION = '0.3.0'

# name, value, unit, domain, specification section, purpose
PARAMETERS = (
    ('contact_hours_base', .25, 'hours', 'nonnegative', '6.1', 'Numerator of contact cost'),
    ('skill_time_offset', .50, 'normalized', 'positive', '6.1', 'Denominator offset for contact and follow-up'),
    ('diagnosis_hours', .50, 'hours', 'nonnegative', '6.1', 'Cost after a successful conversation'),
    ('offer_hours', .25, 'hours', 'nonnegative', '6.1', 'Offer and purchase decision cost'),
    ('delivery_hours', 1., 'hours', 'nonnegative', '6.1', 'Capacity reserved before an offer'),
    ('followup_hours_base', .25, 'hours', 'nonnegative', '6.1', 'Accounting interface for prior service phase'),
    ('recovery_hours', .50, 'hours', 'nonnegative', '6.1', 'Accounting interface for prior service phase'),
    ('conversation_intercept', -1., 'logit', 'finite', '6.2', 'Conversation baseline'),
    ('conversation_skills', 1.20, 'logit', 'nonnegative', '6.2', 'Skills coefficient'),
    ('conversation_trust', .80, 'logit', 'nonnegative', '6.2', 'Trust coefficient'),
    ('conversation_reputation', .60, 'logit', 'nonnegative', '6.2', 'Reputation coefficient'),
    ('conversation_fatigue', .30, 'logit', 'nonnegative', '6.2', 'Previous-contact penalty; zero disables fatigue'),
    ('fatigue_cap', 5, 'attempts', 'integer_nonnegative', '6.2', 'Maximum fatigue argument'),
    ('diagnosis_floor', .05, 'normalized', 'unit', '6.3', 'Error amplitude remaining at K=1'),
    ('diagnosis_scale', .35, 'normalized', 'unit', '6.3', 'Additional amplitude from low K'),
    ('filter_fit_threshold', .30, 'normalized', 'unit', '6.3', 'Strict threshold on diagnosed fit'),
    ('filter_need_threshold', .10, 'normalized', 'unit', '6.3', 'Strict threshold on diagnosed need'),
    ('message_knowledge_weight', .50, 'normalized', 'unit', '6.4', 'Knowledge weight in additive message'),
    ('message_skills_weight', .50, 'normalized', 'unit', '6.4', 'Skills weight in additive message'),
    ('service_error_floor', .02, 'probability', 'unit', '6.4', 'Expected service-error floor'),
    ('service_error_scale', .18, 'probability', 'unit', '6.4', 'Complexity and knowledge contribution'),
    ('minor_error_probability', .75, 'probability', 'unit', '6.6 via 6.4', 'Derives conditional expected loss in promise'),
    ('minor_error_loss', .15, 'proportion', 'unit', '6.6 via 6.4', 'Minor conditional loss'),
    ('major_error_loss', .45, 'proportion', 'unit', '6.6 via 6.4', 'Major conditional loss'),
    ('promise_inflation_eta', .35, 'normalized', 'nonnegative', '6.4', 'Deliberate inflation coefficient'),
    ('purchase_intercept', -2., 'logit', 'finite', '6.5', 'Purchase baseline'),
    ('purchase_fit', 1.20, 'logit', 'nonnegative', '6.5', 'Diagnosed-fit coefficient'),
    ('purchase_message', .60, 'logit', 'nonnegative', '6.5', 'Message-quality coefficient'),
    ('purchase_persuasion', .80, 'logit', 'nonnegative', '6.5', 'Persuasion coefficient'),
    ('purchase_promise', 1.20, 'logit', 'nonnegative', '6.5', 'Promised-value coefficient'),
    ('purchase_trust', .60, 'logit', 'nonnegative', '6.5', 'Start-of-month trust coefficient'),
    ('purchase_reputation', .40, 'logit', 'nonnegative', '6.5', 'Start-of-month reputation coefficient'),
    ('purchase_price_penalty', 1., 'logit', 'nonnegative', '6.5', 'Price-burden coefficient'),
    ('purchase_risk_penalty', .40, 'logit', 'nonnegative', '6.5', 'Risk-sensitivity coefficient'),
    ('memory_satisfaction_weight', .80, 'logit', 'nonnegative', '6.5', 'Previous-buyer satisfaction contribution'),
    ('memory_satisfaction_reference', .50, 'normalized', 'unit', '6.5', 'Neutral reference for purchase memory'),
    ('active_window_months', 3, 'months', 'integer_positive', '5', 'Active relationship at previous month close'),
    ('time_tolerance', 1e-9, 'hours', 'tolerance', '11/V05', 'Floating-point accounting tolerance'),
)
DEFAULT_RULES = {row[0]: row[1] for row in PARAMETERS}


@dataclass(frozen=True)
class Rules:
    values: Mapping = field(default_factory=lambda: DEFAULT_RULES.copy())

    def __post_init__(self):
        values = dict(self.values)
        if set(values) != set(DEFAULT_RULES):
            raise ValueError('M2 parameter names must match the complete schema')
        for name, _, _, domain, _, _ in PARAMETERS:
            x = values[name]
            _finite(x, name)
            if domain == 'unit' and not 0 <= x <= 1:
                raise ValueError(name + ' outside [0,1]')
            if domain == 'nonnegative' and x < 0:
                raise ValueError(name + ' must be nonnegative')
            if domain == 'positive' and x <= 0:
                raise ValueError(name + ' must be positive')
            if domain.startswith('integer_'):
                _integer(x, 1 if domain == 'integer_positive' else 0, 10000, name)
                values[name] = int(x)
            if domain == 'tolerance' and not 0 < x <= 1e-9:
                raise ValueError('time_tolerance must be in (0,1e-9]')
        if values['service_error_floor'] + values['service_error_scale'] > 1:
            raise ValueError('Service-error probability can exceed one')
        if values['diagnosis_floor'] + values['diagnosis_scale'] > 1:
            raise ValueError('Diagnosis amplitude can exceed one')
        if not math.isclose(values['message_knowledge_weight'] + values['message_skills_weight'], 1., abs_tol=1e-14, rel_tol=0):
            raise ValueError('Message weights must sum to one')
        if values['minor_error_loss'] > values['major_error_loss']:
            raise ValueError('Minor error loss exceeds major error loss')
        object.__setattr__(self, 'values', MappingProxyType(values))

    def __getitem__(self, name):
        return self.values[name]

    def catalog(self):
        return {name: {'value': self[name], 'unit': unit, 'domain': domain,
                       'mechanism': reason, 'source': 'Specification v0.1 §' + section,
                       'rationale': 'Illustrative model assumption; not empirically calibrated'}
                for name, _, unit, domain, section, reason in PARAMETERS}


def clip(x):
    return min(1., max(0., x))


def logistic(x):
    # Stable for extreme intercepts used in deterministic verification.
    if x >= 0:
        return 1. / (1. + math.exp(-x))
    e = math.exp(x)
    return e / (1. + e)


def contact_cost(skills, rules):
    return rules['contact_hours_base'] / (rules['skill_time_offset'] + skills)


def conversation_probability(skills, trust, reputation, previous_attempts, rules):
    return logistic(rules['conversation_intercept'] + rules['conversation_skills'] * skills
                    + rules['conversation_trust'] * trust
                    + rules['conversation_reputation'] * reputation
                    - rules['conversation_fatigue'] * min(previous_attempts, rules['fatigue_cap']))


@dataclass(frozen=True)
class Diagnosis:
    need_estimate: float
    fit_estimate: float
    sigma: float
    need_absolute_error: float
    fit_absolute_error: float


def diagnose(need, fit, knowledge, u_need, u_fit, rules):
    sigma = rules['diagnosis_floor'] + rules['diagnosis_scale'] * (1. - knowledge)
    n = clip(need + sigma * (2. * u_need - 1.))
    f = clip(fit + sigma * (2. * u_fit - 1.))
    return Diagnosis(n, f, sigma, abs(n - need), abs(f - fit))


def filter_triggered(need_estimate, fit_estimate, rules):
    # The entrepreneur's filter receives estimates only, never latent true fit.
    return (fit_estimate < rules['filter_fit_threshold']
            or need_estimate < rules['filter_need_threshold'])


@dataclass(frozen=True)
class Offer:
    message_quality: float
    persuasion: float
    operational_efficiency: float
    service_error_probability: float
    expected_conditional_loss: float
    estimated_value: float
    inflation_raw: float
    inflation_effective: float
    promise: float


def make_offer(knowledge, skills, values, need_estimate, fit_estimate,
               quality, complexity, pressure, rules):
    message = rules['message_knowledge_weight'] * knowledge + rules['message_skills_weight'] * skills
    g = 1. - complexity * (1. - knowledge)
    error = rules['service_error_floor'] + rules['service_error_scale'] * complexity * (1. - knowledge)
    loss = (rules['minor_error_probability'] * rules['minor_error_loss']
            + (1. - rules['minor_error_probability']) * rules['major_error_loss'])
    estimated = clip(quality * need_estimate * fit_estimate * g * (1. - loss * error))
    inflation = rules['promise_inflation_eta'] * skills * (1. - values) * pressure
    promise = clip(estimated + inflation)
    return Offer(message, skills, g, error, loss, estimated, inflation, promise - estimated, promise)


def purchase_probability(need, true_fit, fit_estimate, offer, trust, reputation,
                         price_burden, risk, last_satisfaction, rules):
    # True fit is used only for the specification's exact-zero demand boundary.
    if need == 0 or true_fit == 0:
        return 0.
    memory = (0. if last_satisfaction is None else
              rules['memory_satisfaction_weight'] * (last_satisfaction - rules['memory_satisfaction_reference']))
    score = (rules['purchase_intercept'] + rules['purchase_fit'] * fit_estimate
             + rules['purchase_message'] * offer.message_quality
             + rules['purchase_persuasion'] * offer.persuasion
             + rules['purchase_promise'] * offer.promise
             + rules['purchase_trust'] * trust + rules['purchase_reputation'] * reputation
             - rules['purchase_price_penalty'] * price_burden
             - rules['purchase_risk_penalty'] * risk + memory)
    return need * logistic(score)
