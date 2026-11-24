"""Observation-only indicators from specification v0.1 §8. No behavioral feedback."""
from dataclasses import dataclass, field
from collections.abc import Mapping
from types import MappingProxyType
import math
from .m1 import _integer
from .m3_rules import unit

VERSION = '0.6.0'
PARAMETERS = (
    ('fit_low_threshold', .30, 'unit', 'Strict low-fit sales threshold'),
    ('fit_high_threshold', .60, 'unit', 'Inclusive high-fit sales threshold'),
    ('large_gap_threshold', .20, 'unit', 'Strict large positive gap threshold'),
    ('cohort_followup_months', 12, 'positive_integer', 'Cohort observation lag'),
    ('decline_min_months', 6, 'positive_integer', 'Minimum consecutive low-reputation months'),
    ('decline_reputation_threshold', .30, 'unit', 'Strict low-reputation threshold'),
    ('growth_window_months', 12, 'positive_integer', 'Sustained growth window length'),
    ('growth_reputation_threshold', .50, 'unit', 'Inclusive reputation threshold'),
    ('growth_satisfaction_threshold', .60, 'unit', 'Inclusive current active satisfaction threshold'),
)
DEFAULT_INDICATORS = {name: value for name, value, _, _ in PARAMETERS}


@dataclass(frozen=True)
class IndicatorRules:
    values: Mapping = field(default_factory=lambda: DEFAULT_INDICATORS.copy())
    reporting_windows: tuple = ((1, 12), (13, 36), (37, 60))

    def __post_init__(self):
        values = dict(self.values)
        if set(values) != set(DEFAULT_INDICATORS):
            raise ValueError('Indicator parameter schema mismatch')
        for name, _, domain, _ in PARAMETERS:
            if domain == 'unit':
                unit(values[name], name)
            else:
                _integer(values[name], 1, 10000, name)
                values[name] = int(values[name])
        if values['fit_low_threshold'] >= values['fit_high_threshold']:
            raise ValueError('Fit thresholds must be ordered')
        if values['growth_window_months'] < 2:
            raise ValueError('Growth needs at least two monthly observations')
        windows = tuple(tuple(w) for w in self.reporting_windows)
        if not windows:
            raise ValueError('At least one reporting window is required')
        previous_end = 0
        for window in windows:
            if len(window) != 2:
                raise ValueError('Reporting windows require start and end')
            start, end = window
            _integer(start, 1, 10000, 'window start')
            _integer(end, start, 10000, 'window end')
            if start <= previous_end:
                raise ValueError('Reporting windows overlap or are unordered')
            previous_end = end
        object.__setattr__(self, 'values', MappingProxyType(values))
        object.__setattr__(self, 'reporting_windows', windows)

    def __getitem__(self, name):
        return self.values[name]

    def catalog(self):
        return {name: {'value': self[name], 'unit': 'months' if domain == 'positive_integer' else 'normalized',
                       'domain': domain, 'mechanism': description, 'source': 'Specification v0.1 §8',
                       'rationale': 'Illustrative descriptive definition, not an empirical criterion'}
                for name, _, domain, description in PARAMETERS}


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


ACTIVITIES = ('contact', 'diagnosis', 'offer', 'delivery', 'followup', 'recovery')
BLOCKS = ('contact', 'diagnosis', 'offer_capacity', 'followup', 'recovery')
FLOW_FIELDS = (
    'attempts', 'conversations', 'diagnoses', 'refusals', 'offers', 'transactions', 'first_purchases',
    'repurchases', 'reactivations', 'acquisitions_by_referral', 'value_sum', 'gap_sum',
    'initial_satisfaction_sum', 'positive_gap_count', 'large_gap_count', 'low_fit_sales',
    'intermediate_fit_sales', 'high_fit_sales', 'wom_positive', 'wom_negative', 'wom_messages',
    'wom_net', 'new_referrals', 'referral_consents', 'service_errors', 'followup_opportunities',
    'followups_completed', 'followups_omitted_expired', 'followups_blocked_expired',
    'recovery_attempts', 'recovery_successes', 'recovery_failures', 'recovery_improvement_sum',
    'spent_hours', 'available_hours', 'total_hours', 'active_satisfaction_sum', 'active_satisfaction_count',
    'active_continuing_from_previous', 'newly_inactive',
) + tuple('hours_' + a for a in ACTIVITIES) + tuple('blocked_' + a + '_events' for a in BLOCKS)
CLOSE_FIELDS = ('acquired_customers', 'active_customers', 'aware_customers', 'communities_acquired',
                'wom_unique_recipients_cumulative', 'agenda_next_month', 'reputation_at_close',
                'mean_current_satisfaction_active', 'pending_followups')


def monthly_metrics(env, results, rules):
    rows, previous_active, reached, communities = [], set(), set(), set()
    for r in results:
        txs = r.service.new_transactions
        active = {c['customer_id'] for c in r.customer_rows if c['relationship'] == 'active'}
        active_scores = [r.state.core.customers[i].last_satisfaction for i in sorted(active)]
        for tx in txs:
            if tx.first_purchase:
                communities.add(env.customers[tx.customer_id].community_id)
        reached.update(e.receiver_id for e in r.wom_events)
        row = {**r.summary, 'status': 'M5_complete_month_closed', 'M5_executed': True,
               'gap_sum': math.fsum(t.gap for t in txs),
               'initial_satisfaction_sum': math.fsum(t.initial_satisfaction for t in txs),
               'positive_gap_count': sum(t.gap > 0 for t in txs),
               'large_gap_count': sum(t.gap > rules['large_gap_threshold'] for t in txs),
               'low_fit_sales': sum(env.customers[t.customer_id].fit < rules['fit_low_threshold'] for t in txs),
               'intermediate_fit_sales': sum(rules['fit_low_threshold'] <= env.customers[t.customer_id].fit < rules['fit_high_threshold'] for t in txs),
               'high_fit_sales': sum(env.customers[t.customer_id].fit >= rules['fit_high_threshold'] for t in txs),
               'communities_acquired': len(communities), 'wom_unique_recipients_cumulative': len(reached),
               'active_satisfaction_sum': math.fsum(active_scores), 'active_satisfaction_count': len(active_scores),
               'active_continuing_from_previous': len(previous_active & active),
               'newly_inactive': len(previous_active - active),
               'recovery_failures': sum(e.recovery_outcome == 'failed' for e in r.service.service_events)}
        for activity in ACTIVITIES:
            row['hours_' + activity] = math.fsum(e.hours for e in r.service.commercial.time_events
                                                if e.activity == activity and e.action in {'spend', 'consume_reservation'})
        for activity in BLOCKS:
            row['blocked_' + activity + '_events'] = sum(e.activity == activity and e.action == 'blocked'
                                                         for e in r.service.commercial.time_events)
        if not math.isclose(math.fsum(row['hours_' + a] for a in ACTIVITIES), row['spent_hours'], abs_tol=1e-9, rel_tol=0):
            raise ValueError('Activity hours do not reconcile with monthly spending')
        if row['transactions'] != row['first_purchases'] + row['repurchases'] or row['transactions'] != len(txs):
            raise ValueError('Transaction accounting mismatch')
        for name, numerator in [('positive_gap_share', 'positive_gap_count'), ('large_gap_share', 'large_gap_count'),
                                ('low_fit_sales_share', 'low_fit_sales')]:
            row[name] = ratio(row[numerator], len(txs))
        row['capacity_utilization'] = ratio(row['spent_hours'], row['total_hours'])
        rows.append(row)
        previous_active = active
    return rows


def temporal_indicators(rows, rules):
    """Decline: all candidate windows of length >= minimum. Growth: exact configured length."""
    if [r['month'] for r in rows] != list(range(1, len(rows) + 1)):
        raise ValueError('Temporal indicators need consecutive months starting at one')
    windows, flags = [], []
    for end in range(1, len(rows) + 1):
        month_flags = {'month': end, 'persistent_decline': None, 'sustained_growth': None,
                       'decline_qualifying_windows': 0, 'growth_qualifying_windows': 0}
        for kind, length in [('decline', rules['decline_min_months']), ('growth', rules['growth_window_months'])]:
            if end < length:
                continue
            starts = range(1, end - length + 2) if kind == 'decline' else [end - length + 1]
            qualified = 0
            for start in starts:
                sample = rows[start - 1:end]
                positive = sum(r['wom_positive'] for r in sample)
                negative = sum(r['wom_negative'] for r in sample)
                if kind == 'decline':
                    rep_ok = all(r['reputation_at_close'] < rules['decline_reputation_threshold'] for r in sample)
                    baseline_month = start - 1
                    baseline = rows[start - 2]['active_customers'] if start > 1 else 0
                    activity_ok = sample[-1]['active_customers'] < baseline
                    observed = satisfaction_ok = monotonic = None
                    wom_ok, referral_ok = negative > positive, None
                else:
                    rep_ok = all(r['reputation_at_close'] >= rules['growth_reputation_threshold'] for r in sample)
                    observed = all(r['mean_current_satisfaction_active'] is not None for r in sample)
                    satisfaction_ok = observed and all(r['mean_current_satisfaction_active'] >= rules['growth_satisfaction_threshold'] for r in sample)
                    baseline_month, baseline = start, sample[0]['active_customers']
                    monotonic = all(a['active_customers'] <= b['active_customers'] for a, b in zip(sample, sample[1:]))
                    activity_ok = monotonic and sample[-1]['active_customers'] > baseline
                    wom_ok = positive > negative
                    referral_ok = sum(r['acquisitions_by_referral'] for r in sample) >= 1
                qualifies = rep_ok and activity_ok and wom_ok
                if kind == 'growth':
                    qualifies = qualifies and satisfaction_ok and referral_ok
                qualified += bool(qualifies)
                windows.append({'kind': kind, 'start_month': start, 'end_month': end, 'months': len(sample),
                    'reputation_condition': rep_ok, 'satisfaction_observed': observed, 'satisfaction_condition': satisfaction_ok,
                    'activity_baseline_month': baseline_month, 'active_baseline': baseline,
                    'active_at_end': sample[-1]['active_customers'], 'active_net_change': sample[-1]['active_customers'] - baseline,
                    'active_nondecreasing': monotonic, 'activity_condition': activity_ok,
                    'wom_positive': positive, 'wom_negative': negative, 'wom_condition': wom_ok,
                    'acquisitions_by_referral': sum(r['acquisitions_by_referral'] for r in sample),
                    'referral_condition': referral_ok, 'conversion_first': sample[0]['commercial_conversion'],
                    'conversion_last': sample[-1]['commercial_conversion'], 'qualifies': bool(qualifies)})
            month_flags['persistent_decline' if kind == 'decline' else 'sustained_growth'] = qualified > 0
            month_flags[kind + '_qualifying_windows'] = qualified
        flags.append(month_flags)
    return windows, flags


def cohort_metrics(results, lag):
    _integer(lag, 1, 10000, 'cohort lag')
    acquisitions = {}
    for tx in results[-1].state.core.transactions:
        if tx.first_purchase:
            acquisitions.setdefault(tx.month, []).append(tx.customer_id)
    active_by_month = {r.month: {c['customer_id'] for c in r.customer_rows if c['relationship'] == 'active'} for r in results}
    purchases_by_month = {r.month: {t.customer_id for t in r.service.new_transactions} for r in results}
    final_month = results[-1].month
    cohorts = []
    for month in range(1, final_month + 1):
        people = set(acquisitions.get(month, []))
        followup = month + lag
        observed = followup <= final_month
        active = len(people & active_by_month[followup]) if observed else None
        continuous = sum(all(i in active_by_month[m] for m in range(month, followup + 1)) for i in people) if observed else None
        purchasing = sum(all(i in purchases_by_month[m] for m in range(month, followup + 1)) for i in people) if observed else None
        cohorts.append({'acquisition_month': month, 'followup_month': followup, 'lag_months': lag,
                        'cohort_size': len(people), 'followup_observed': observed,
                        'status': 'empty' if not people else 'observed' if observed else 'right_censored',
                        'active_at_followup': active, 'activity_share': ratio(active, len(people)) if observed else None,
                        'continuously_active_count': continuous,
                        'continuous_activity_share': ratio(continuous, len(people)) if observed else None,
                        'purchased_every_month_count': purchasing,
                        'monthly_purchase_continuity_share': ratio(purchasing, len(people)) if observed else None})
    return cohorts


def aggregate_window(rows, start, end):
    sample = [r for r in rows if start <= r['month'] <= end]
    output = {'start_month': start, 'requested_end_month': end,
              'observed_end_month': sample[-1]['month'] if sample else None,
              'months_observed': len(sample), 'complete': len(sample) == end - start + 1}
    for field in FLOW_FIELDS:
        values = [r[field] for r in sample]
        output[field] = (sum(values) if all(isinstance(v, int) for v in values) else math.fsum(values)) if sample else None
    for field in CLOSE_FIELDS:
        output[field] = sample[-1][field] if sample else None
    for name, numerator, denominator in [
        ('commercial_conversion', 'transactions', 'offers'), ('mean_realized_value', 'value_sum', 'transactions'),
        ('mean_gap', 'gap_sum', 'transactions'), ('mean_initial_satisfaction', 'initial_satisfaction_sum', 'transactions'),
        ('positive_gap_share', 'positive_gap_count', 'transactions'), ('large_gap_share', 'large_gap_count', 'transactions'),
        ('low_fit_sales_share', 'low_fit_sales', 'transactions'),
        ('mean_satisfaction_active_customer_months', 'active_satisfaction_sum', 'active_satisfaction_count'),
        ('capacity_utilization', 'spent_hours', 'total_hours')]:
        output[name] = ratio(output[numerator], output[denominator]) if sample else None
    return output


def derive_indicators(env, results, rules=None):
    rules = IndicatorRules() if rules is None else rules
    if not results or [r.month for r in results] != list(range(1, len(results) + 1)):
        raise ValueError('Indicators require consecutive months from one')
    if any(not r.summary['month_closed'] for r in results):
        raise ValueError('Cannot summarize open months')
    monthly = monthly_metrics(env, results, rules)
    temporal, flags = temporal_indicators(monthly, rules)
    monthly = [{**r, **f} for r, f in zip(monthly, flags)]
    cohorts = cohort_metrics(results, rules['cohort_followup_months'])
    windows = [aggregate_window(monthly, start, end) for start, end in rules.reporting_windows]
    summary = aggregate_window(monthly, 1, results[-1].month)
    summary.update(months_executed=len(results), configured_horizon=env.config.parameters['horizon-months'],
                   horizon_complete=len(results) == env.config.parameters['horizon-months'])
    for kind, field in [('decline', 'persistent_decline'), ('growth', 'sustained_growth')]:
        qualifying = [r['month'] for r in monthly if r[field] is True]
        evaluable = [r for r in monthly if r[field] is not None]
        summary[kind + '_evaluable_months'] = len(evaluable)
        summary[kind + '_observed'] = bool(qualifying) if evaluable else None
        summary[kind + '_first_end_month'] = qualifying[0] if qualifying else None
        summary[kind + '_qualifying_end_months'] = len(qualifying)
    observed_cohorts = [c for c in cohorts if c['followup_observed'] and c['cohort_size']]
    summary['cohort_followup_months'] = rules['cohort_followup_months']
    summary['observed_nonempty_cohorts'] = len(observed_cohorts)
    summary['cohort_eligible_customers'] = sum(c['cohort_size'] for c in observed_cohorts)
    summary['cohort_active_at_followup'] = sum(c['active_at_followup'] for c in observed_cohorts)
    summary['cohort_activity_share_weighted'] = ratio(summary['cohort_active_at_followup'], summary['cohort_eligible_customers'])
    summary['cohort_right_censored_customers'] = sum(c['cohort_size'] for c in cohorts if not c['followup_observed'])
    for window in windows:
        label = f"w{window['start_month']}_{window['requested_end_month']}_"
        summary.update({label + key: value for key, value in window.items()})
    return {'monthly': monthly, 'summary': summary, 'window_summary': windows, 'cohorts': cohorts, 'secondary_windows': temporal}
