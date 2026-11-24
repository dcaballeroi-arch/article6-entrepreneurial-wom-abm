"""Social rules, specification v0.1 §§6.9–6.10; shared M3 experience thresholds."""
from dataclasses import dataclass, field
from collections.abc import Mapping
from types import MappingProxyType
import math
from .m1 import _finite, _integer
from .m3_rules import unit

VERSION = '0.5.0'
PARAMETERS = (
    ('wom_enabled', True, 'boolean', 'boolean', '6.9', 'Enable WOM and its receiver effects'),
    ('episode_message_budget', 3, 'messages', 'positive_integer', '6.9', 'Maximum messages per purchase episode'),
    ('energy_decay', .80, 'multiplier', 'unit', '6.9', 'Energy retained at every monthly close'),
    ('positive_trust_increment', .10, 'normalized', 'unit', '6.9', 'Trust increase per unit tie weight'),
    ('negative_trust_decrement', .15, 'normalized', 'unit', '6.9', 'Trust decrease per unit tie weight'),
    ('referral_consent_probability', .50, 'probability', 'unit', '6.9', 'Consent for a positive referral'),
    ('reputation_prior_weight', 10., 'evaluations', 'positive', '6.10', 'Weight of initial reputation'),
    ('negative_evaluation_weight', 1., 'multiplier', 'positive', '6.10', 'Weight of dissatisfied evaluations'),
)
DEFAULT_SOCIAL_RULES = {row[0]: row[1] for row in PARAMETERS}


@dataclass(frozen=True)
class SocialRules:
    values: Mapping = field(default_factory=lambda: DEFAULT_SOCIAL_RULES.copy())

    def __post_init__(self):
        values = dict(self.values)
        if set(values) != set(DEFAULT_SOCIAL_RULES):
            raise ValueError('M4 parameter names must match the complete schema')
        for name, _, _, domain, _, _ in PARAMETERS:
            value = values[name]
            if domain == 'boolean':
                if not isinstance(value, bool):
                    raise ValueError(name + ' must be boolean')
            elif domain == 'positive_integer':
                _integer(value, 1, 1000000, name)
                values[name] = int(value)
            elif domain == 'unit':
                unit(value, name)
            else:
                _finite(value, name)
                if value <= 0:
                    raise ValueError(name + ' must be positive')
        object.__setattr__(self, 'values', MappingProxyType(values))

    def __getitem__(self, name):
        return self.values[name]

    def catalog(self):
        return {name: {'value': self[name], 'unit': units, 'domain': domain,
                       'mechanism': reason, 'source': 'Specification v0.1 §' + section,
                       'rationale': 'Illustrative model assumption; not empirically calibrated'}
                for name, _, units, domain, section, reason in PARAMETERS}


def wom_probability(satisfaction, energy, tie_weight, service_rules):
    for value, name in [(satisfaction, 'satisfaction'), (energy, 'energy'), (tie_weight, 'tie weight')]:
        unit(value, name)
    if satisfaction >= service_rules['satisfaction_threshold']:
        return 'positive', energy * satisfaction * tie_weight
    if satisfaction < service_rules['dissatisfaction_threshold']:
        return 'negative', energy * (1. - satisfaction) * tie_weight
    return 'neutral', 0.


def evaluation_weight(satisfaction, service_rules, social_rules):
    unit(satisfaction, 'evaluation')
    return (social_rules['negative_evaluation_weight']
            if satisfaction < service_rules['dissatisfaction_threshold'] else 1.)


def reputation(scores, prior, service_rules, social_rules):
    unit(prior, 'reputation prior')
    scores = tuple(scores)
    weights = [evaluation_weight(s, service_rules, social_rules) for s in scores]
    weight = social_rules['reputation_prior_weight']
    return ((weight * prior + math.fsum(w * s for w, s in zip(weights, scores)))
            / (weight + math.fsum(weights)))
