"""Optional extension: contact fatigue that RECOVERS (rolling window). Runtime patch only; frozen model files untouched.
Fatigue now depends on the number of contact attempts to the customer in the last W months (window=None -> original,
lifetime counter). With window >= horizon the extension must reproduce the original model exactly (tested)."""
from dataclasses import replace
import article6.m3 as m3
_ORIG = m3.process_followups

def install(window):
    if window is None:
        m3.process_followups = _ORIG
        return
    assert isinstance(window, int) and window >= 1
    tr = {'seen': {}, 'hist': {}}
    def patched(env, state, month, commercial_rules, service_rules, budget):
        customers, ratings, events, uses = _ORIG(env, state, month, commercial_rules, service_rules, budget)
        if month == 1:
            tr['seen'].clear(); tr['hist'].clear()
        out = []
        for c in customers:
            i = c.customer_id
            if c.contact_attempts > tr['seen'].get(i, 0):      # attempted in the previous month
                tr['hist'].setdefault(i, []).append(month - 1)
            a = sum(1 for h in tr['hist'].get(i, ()) if h >= month - window)
            tr['seen'][i] = a
            out.append(c if a == c.contact_attempts else replace(c, contact_attempts=a))
        return tuple(out), ratings, events, uses
    m3.process_followups = patched
