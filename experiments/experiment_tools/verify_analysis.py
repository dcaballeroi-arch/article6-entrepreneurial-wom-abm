"""Analytical fixtures for factorial scales, interval calculations and threshold sensitivity."""
import json
from pathlib import Path
import numpy as np
from analyze_experiments import stats, wilson, TERMS
from run_experiments import PROFILE_BITS, threshold_summary, IndicatorRules, file_sha256, write_json

b=np.array([2*np.array(PROFILE_BITS[p])-1 for p in PROFILE_BITS])
y=10+2*b[:,0]+3*b[:,1]+4*b[:,2]+5*b[:,0]*b[:,1]+6*b[:,0]*b[:,2]+7*b[:,1]*b[:,2]+8*b.prod(axis=1)
for (term,indices),coefficient in zip(TERMS,range(2,9)):
    beta=(y*b[:,indices].prod(axis=1)).sum()/8
    assert beta==coefficient,(term,beta)
assert stats([1.,2.,3.],np.array([[0,1,2],[0,0,0],[2,2,2]]))['mean']==2
assert 0<=wilson(0,100)[0]<1e-15
assert abs(wilson(0,100)[1]-.03699349820698568)<1e-14
assert abs(wilson(100,100)[0]-.9630065017930143)<1e-14

def trajectory(growth):
    return [{'month':m,'reputation_at_close':.55 if growth else .35,
        'mean_current_satisfaction_active':.55,'active_customers':m if growth else 20-m,
        'wom_positive':int(growth),'wom_negative':int(not growth),'acquisitions_by_referral':int(growth),
        'commercial_conversion':.1} for m in range(1,13)]

for growth in [True,False]:
    rows=trajectory(growth)
    unchanged=json.dumps(rows,sort_keys=True)
    results=threshold_summary(rows,IndicatorRules())
    kind='growth' if growth else 'decline'
    label='growth_S050' if growth else 'decline_R040'
    assert not next(r['observed'] for r in results if r['rule']=='reference' and r['kind']==kind)
    assert next(r['observed'] for r in results if r['rule']==label and r['kind']==kind)
    assert unchanged==json.dumps(rows,sort_keys=True)

write_json(Path(__file__).resolve().parent.parent/'verification_analysis.json',{
    'status':'passed','checks':['Seven known coefficients of a full 2^3 polynomial recovered exactly',
    'Known bootstrap mean','Wilson intervals at zero and all events',
    'Relaxed satisfaction and reputation thresholds activate known synthetic cases',
    'Threshold classification leaves trajectories unchanged'],
    'script_sha256':file_sha256(Path(__file__))})
print('Analysis and observational-threshold verification passed.')
