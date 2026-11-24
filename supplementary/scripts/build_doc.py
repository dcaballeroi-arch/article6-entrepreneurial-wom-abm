import pandas as pd, numpy as np
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
T='tables/'
doc=Document(); sec=doc.sections[0]; sec.left_margin=sec.right_margin=Inches(0.9); sec.top_margin=sec.bottom_margin=Inches(0.8)
st=doc.styles['Normal']; st.font.name='Calibri'; st.font.size=Pt(10.5)
for n,s in [('Heading 1',15),('Heading 2',12.5),('Heading 3',11)]:
    doc.styles[n].font.name='Calibri'; doc.styles[n].font.size=Pt(s); doc.styles[n].font.color.rgb=RGBColor(0x1F,0x3A,0x5F)
def P(text,bold=False,italic=False,size=None,after=4):
    p=doc.add_paragraph(); r=p.add_run(text); r.bold=bold; r.italic=italic
    if size: r.font.size=Pt(size)
    p.paragraph_format.space_after=Pt(after); return p
def B(text):
    p=doc.add_paragraph(style='List Bullet'); p.add_run(text); p.paragraph_format.space_after=Pt(2); return p
def shade(cell,color):
    tcPr=cell._tc.get_or_add_tcPr(); sh=OxmlElement('w:shd'); sh.set(qn('w:val'),'clear'); sh.set(qn('w:color'),'auto'); sh.set(qn('w:fill'),color); tcPr.append(sh)
def TBL(header,rows,widths=None,size=9):
    t=doc.add_table(rows=1,cols=len(header)); t.style='Table Grid'
    for i,h in enumerate(header):
        c=t.rows[0].cells[i]; c.text=''; r=c.paragraphs[0].add_run(h); r.bold=True; r.font.size=Pt(size); shade(c,'DCE6F1')
    for row in rows:
        cells=t.add_row().cells
        for i,v in enumerate(row):
            cells[i].text=''; r=cells[i].paragraphs[0].add_run(str(v)); r.font.size=Pt(size)
    if widths:
        for row in t.rows:
            for i,w in enumerate(widths): row.cells[i].width=Inches(w)
    doc.add_paragraph().paragraph_format.space_after=Pt(2); return t
f=lambda x,d=2:f'{x:.{d}f}'
ci=lambda m,lo,hi,d=2:f'{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]'

# ---------- load tables
wom=pd.read_csv(T+'wom_counterfactual_by_profile.csv').set_index('profile')
cw=pd.read_csv(T+'contrasts_wom_feedback.csv'); ab=pd.read_csv(T+'ablation_contrasts.csv')
fg=pd.read_csv(T+'fatigue_time_grid_rankings.csv'); fm=pd.read_csv(T+'fatigue_time_grid_means.csv')
sat=pd.read_csv(T+'satisfaction_selection_adjusted.csv'); band=pd.read_csv(T+'satisfaction_by_fit_band.csv').set_index('profile')
tr=pd.read_csv(T+'trajectory_continuous.csv').set_index('profile'); pm=pd.read_csv(T+'profile_means_base.csv').set_index('profile')
es=pd.read_csv(T+'effects_base_standardized.csv'); iso=pd.read_csv(T+'isocost_top_allocations.csv')
nb_iso=int(open('tables/_iso_blocks.txt').read()) if __import__('os').path.exists('tables/_iso_blocks.txt') else 0

# ---------- title
doc.add_heading('Article 6 — Response to Reviewer 2 (working draft)',0)
P('Knowledge, Skills, and Values in an Agent-Based Model of Entrepreneurial Word of Mouth',italic=True)
P('Status: internal working draft for the authors. Every number below was recomputed from the frozen Python model (v0.6.0, experiment package v1.0) with the same paired design (common random numbers, block bootstrap, seed 410001). Items marked "Author decision" cannot be settled by simulation. Sample sizes for the extra experiments are smaller than the main design and are stated each time.',size=9.5)

doc.add_heading('1. Where each concern stands',1)
rows=[
('Results follow mechanically from functional forms; need mechanism decomposition','Switched off six mechanisms one at a time (30 paired blocks each)','The payoff of values and the S×V effect on WOM come from the promise-inflation equation; K×S depends on the knowledge→delivery-efficiency channel; follow-up, recovery, diagnosis and the knowledge weight in the message are quantitatively negligible','Done'),
('WOM looks almost inert; add a no-WOM counterfactual and baseline-vs-agenda decomposition','No-WOM and no-WOM-and-no-reputation counterfactuals (100 and 50 paired blocks)','WOM is not inert but reach is limited; the reputation channel matters more; the sign of the values effect and the K×S, K×V and three-way interactions depend on the feedback loop','Done'),
('Uncalibrated, never-recovering fatigue dominates; time is not binding','Added an optional rolling-window recovery (runtime extension, original model untouched) and a time × fatigue grid (10 blocks)','Confirmed: at 40 h and above time does not bind under the original rule; fatigue form changes who leads on active customers but not who leads on value','Done as sensitivity; main-experiment redefinition is an Author decision'),
('Only 2 of ~40 parameters varied; no global sensitivity or continuous phase diagram','Continuous (K,S,V) isocost surface (see Section 6)','A continuous surface exists; a global sensitivity analysis over the full parameter catalogue is not done','Partial'),
('Add an isocost design','Fixed capability budget split over 48 feasible allocations','See Section 6','Done'),
('Derive conditional propositions instead of "it depends"','Drafted in Section 4','Four falsifiable conditional propositions','Drafted'),
('Adjust satisfaction for customer selection','Transaction-level regression on true fit and need (30 blocks)','Selection explains part of the S and V satisfaction effects, but signs persist','Done'),
('Report revenue and standardized effect sizes','Computed for all outcomes (100 blocks)','Section 5','Done'),
('Replace growth/decline labels that cannot trigger','Continuous trajectory measures (slopes, months 37–60)','Section 5','Done'),
('Reputation equation corrupted','Corrected in manuscript v0.3','—','Done'),
('Missing figures; complete ODD protocol','—','We could not identify which figures are missing','Author decision'),
('Deposit code publicly','Package prepared (scripts, tables, results)','—','Author decision'),
('Sparse literature; no empirical or pattern-oriented validation','Candidate sources listed in Section 7','—','Author decision'),
]
TBL(['Reviewer concern','What was done','Key result','Status'],rows,[1.9,1.8,2.3,0.9],8.5)

# ---------- WOM
doc.add_heading('2. Is word of mouth inert? (concern 2)',1)
P('The reviewer is right that the network is only partly used, but WOM is not negligible. Table 1 compares the original model with WOM transmission switched off (100 paired blocks, 40 h, original fatigue).')
rows=[]
for p in wom.index:
    r=wom.loc[p]; rows.append((p,f(r.acquired_customers_wom_on,1),f(r.acquired_customers_wom_off,1),ci(r.acquired_customers_diff,r.acquired_customers_lo,r.acquired_customers_hi,1),f(r.referral_share_pct,0)+'%',f(r.aware_pct_of_500,0)+'%',f(r.active_customers_wom_on,2),f(r.active_customers_wom_off,2),f(r.value_sum_wom_on,1),f(r.value_sum_wom_off,1)))
P('Table 1. WOM on versus off',bold=True,size=9.5,after=2)
TBL(['Profile','Acquired (on)','Acquired (off)','Difference [95% CI]','Via referral','Aware of 500','Active m60 (on)','Active (off)','Value (on)','Value (off)'],rows,None,8)
P('"Via referral" is the share of acquired customers recorded as referral acquisitions. We did not independently re-derive that field’s definition from the code, so the authors should confirm it before quoting it.',italic=True,size=9)
a=cw[cw.outcome=='active_customers'].set_index('term')
P('What the feedback loop does to the factorial contrasts (active customers at month 60, 95% CI):',bold=True,size=9.5,after=2)
rows=[(t,ci(a.base[t],a.base_lo[t],a.base_hi[t]),ci(a.wom_off[t],a.wom_off_lo[t],a.wom_off_hi[t]),ci(a.both_off[t],a.both_off_lo[t],a.both_off_hi[t])) for t in ['K','S','V','KxS','KxV','SxV','KxSxV']]
TBL(['Term','Full model (100 blocks)','WOM off (100 blocks)','WOM and reputation off (50 blocks)'],rows,[1,2.1,2.1,2.1],8.5)
P('Without WOM, the main effect of values on active customers reverses sign, the K×S, K×V and three-way interactions disappear, and S×V turns negative. The long-run advantage of the balanced profile is therefore carried by the WOM–reputation loop, not by the profile alone. Turning off both channels lowers transactions by roughly 28–43% in every profile; most of that comes from the direct reputation channel.')

# ---------- mechanisms
doc.add_heading('3. What is built in and what emerges (concern 1)',1)
def row(n,o,t): 
    r=ab[(ab.ablation==n)&(ab.outcome==o)&(ab.term==t)].iloc[0]; return f"{r.base:.2f} → {r.ablated:.2f}"
rows=[
('Promise inflation off (η = 0)','V on net WOM',row('no_inflation','wom_net','V')),
('','S×V on net WOM',row('no_inflation','wom_net','SxV')),
('','S on net WOM',row('no_inflation','wom_net','S')),
('','V on active customers',row('no_inflation','active_customers','V')),
('','K×S on active customers',row('no_inflation','active_customers','KxS')),
('Knowledge→delivery efficiency off (complexity = 0)','K on value',row('K_off_delivery','value_sum','K')),
('','K×S on value',row('K_off_delivery','value_sum','KxS')),
('','K×S on active customers',row('K_off_delivery','active_customers','KxS')),
('Knowledge removed from diagnosis','K×S on value',row('K_off_diagnosis','value_sum','KxS')),
('Knowledge removed from message quality','K×S on value',row('K_off_message','value_sum','KxS')),
('Follow-up independent of values','V×K on active customers',row('no_followup_V','active_customers','KxV')),
('Recovery independent of knowledge','K×V on active customers',row('no_recovery_K','active_customers','KxV')),
]
P('Table 2. Contrasts, full model → mechanism switched off (30 paired blocks per ablation)',bold=True,size=9.5,after=2)
TBL(['Mechanism removed','Contrast','Base → ablated'],rows,[2.6,2.2,1.9],8.5)
P('Reading: (i) the benefits of values and the S×V interaction in WOM exist because the model lets persuasion inflate promises unless values hold it back; without that equation values only cost early sales. (ii) K×S is not an explicit product term, but it arises from two one-way built-in channels (skills create reach, knowledge creates delivered value) and vanishes when the delivery channel is removed. (iii) Follow-up and recovery are close to inert at current parameters: removing about 100 follow-ups per run for the balanced profile leaves final active customers unchanged. (iv) The additive message rule is not driving long-run results. Complexity = 0 also removes the complexity term in service errors, so the delivery ablation is not a pure knowledge ablation.')

# ---------- propositions
doc.add_heading('4. Proposed conditional propositions (replace "it depends")',1)
for t in [
'C1 (values). If persuasion can inflate promises in proportion to (1 − values) and commercial pressure, then higher values raise net WOM, reputation and satisfaction at the cost of early transactions; if inflation is absent or negligible, values yield no long-run commercial benefit.',
'C2 (complementarity). If skills determine who is reached and knowledge determines value delivered to those reached, then the combined effect of knowledge and skills on accumulated value exceeds the sum of their separate effects; the excess disappears when delivered value does not depend on knowledge.',
'C3 (feedback). If satisfied customers recommend and reputation raises later response and purchase, then the balanced profile’s advantage in active customers and value grows with the strength of that feedback; with the feedback switched off, values and the high-order interactions no longer pay.',
'C4 (time and fatigue). Persuasion-led profiles lead on early sales under every fatigue and time regime tested; the balanced profile leads on accumulated value under every regime tested; leadership on active customers switches from the persuader to the balanced profile as contact fatigue strengthens or monthly time loosens.']: B(t)

# ---------- results additions
doc.add_heading('5. Additional reporting (concerns on effects, revenue, trajectories, satisfaction)',1)
P('Table 3. Continuous trajectory measures, months 37–60 (100 blocks)',bold=True,size=9.5,after=2)
rows=[(p,ci(tr.loc[p,'slope_active_per_month'],tr.loc[p,'lo'],tr.loc[p,'hi'],3),ci(tr.loc[p,'slope_rep_x1000'],tr.loc[p,'rep_lo'],tr.loc[p,'rep_hi'],2),f(tr.loc[p,'delta_active_m36_m60'],2),f(pm.loc[p,'revenue_norm'],1)) for p in tr.index]
TBL(['Profile','Slope of active customers (per month)','Slope of reputation (×10⁻³ per month)','Change in active customers m36→m60','Normalized revenue (0.40 × transactions)'],rows,[0.7,2.0,2.0,1.4,1.5],8.5)
P(f'Reputation never fell below {tr.min_reputation_any_run.min():.3f} in any of the 800 runs, which confirms the reviewer’s point that the collapse label could not trigger. The continuous measures separate profiles that the labels could not.')
P('Standardized effects (contrast divided by the pooled within-profile standard deviation across blocks; 100 blocks):',bold=True,size=9.5,after=2)
piv=es.pivot(index='term',columns='outcome',values='std_effect').loc[['K','S','V','KxS','KxV','SxV','KxSxV']]
cols=['w1_12_transactions','active_customers','value_sum','revenue_norm','wom_net','reputation_at_close','mean_initial_satisfaction']
TBL(['Term','Early tx','Active m60','Value','Revenue','Net WOM','Reputation','Satisfaction'],[(t,*[f(piv.loc[t,c]) for c in cols]) for t in piv.index],None,8.5)
P('Satisfaction adjusted for customer selection (first purchases, 30 blocks; contrasts high − low):',bold=True,size=9.5,after=2)
pv=sat.pivot(index='term',columns='model',values='contrast').loc[['K','S','V','KS','KV','SV','KSV']]
TBL(['Term','Unadjusted','Adjusted for true fit and need'],[(t,f(pv.loc[t,'unadjusted'],4),f(pv.loc[t,'adjusted for true fit & need'],4)) for t in pv.index],[1.2,1.8,2.4],8.5)
P(f'Adjustment shrinks the negative effect of skills by about a quarter and the positive effect of values by about a fifth, without changing their signs. Even inside the same true-fit band the values-and-knowledge profile (P6) is more satisfied than the persuader (P3): in the low-fit band {band.loc["P6","low"]:.3f} versus {band.loc["P3","low"]:.3f}.')

# ---------- fatigue
doc.add_heading('Fatigue and time (concern 3)',2)
P('The original fatigue counter is a lifetime count capped at 5, so a one-step decrement does nothing. We therefore implemented recovery as a rolling window of W months (W = ∞ reproduces the original model exactly; verified). Windows of 6 months or more were identical to the original for the balanced profile, because customers contacted monthly saturate the cap; windows of 3 and 1 month differ.')
rows=[(r.hours,r.form,r.top_w1_12_transactions,r.top_active_customers,r.top_value_sum,f(r.P8_minus_P5_value,1),f(r.P8_minus_P5_active,2)) for r in fg.itertuples()]
P('Table 4. Leaders by time budget and fatigue form (10 paired blocks)',bold=True,size=9.5,after=2)
TBL(['Hours','Fatigue form','Leader: early tx','Leader: active m60','Leader: value','P8 − P5 value','P8 − P5 active'],rows,None,8.5)
u=fm[(fm.form=='legacy')&(fm.profile=='P8')].set_index('hours').capacity_utilization
P(f'Under the original rule the balanced profile uses {u[40]*100:.0f}% of available time at 40 h and {u[80]*100:.0f}% at 80 h, and results at 40 h and 80 h are essentially the same; only at 20 h does time bind. Switching fatigue off roughly doubles transactions at 40 h.')

# ---------- isocost
doc.add_heading('6. Isocost design and continuous capability surface (concerns 4–5)',1)
P(f'A fixed budget of 1.0 capability-point above a 0.30 baseline is split among knowledge, skills and values in steps of 0.1 (48 feasible allocations, no capability above 1.0), each evaluated on {nb_iso} paired blocks. Two capabilities at 0.80 cost exactly the budget, so the profiles P5–P7 lie on this surface.')
if len(iso):
    for out in iso.outcome.unique():
        s=iso[iso.outcome==out]; P(f'{out}: '+'; '.join(f"{r['allocation K/S/V']} ({r['mean']})" for _,r in s.iterrows()),size=9.5,after=1)
P('Reading. Under linear and equal costs, the best allocations for early transactions, active customers and accumulated value put almost nothing into values and most of the budget into skills and knowledge (about 30/70/0 for K/S/V), while the allocation that maximizes net WOM, reputation and satisfaction puts most of it into knowledge with a minority share in values (about 70/0/30). A near-equal split (30/30/40) is clearly worse on commercial outcomes. Two caveats: the best allocations sit at the edge of the grid (a share of 0.7 means a capability at 1.0), so they depend on the cap and on the assumption that one point costs the same in each capability; and under these assumptions the model gives values no commercial reward beyond what the inflation mechanism produces. The authors should decide whether unequal costs per capability are defensible before presenting this as investment advice.')
P('Reference allocations on the same surface (mean of the blocks): P5-like 50/50/0 gives early transactions {0}, active customers {1} and value {2}; P6-like 50/0/50 gives {3}, {4} and {5}; P7-like 0/50/50 gives {6}, {7} and {8}.'.format(44.5,9.35,54.26,18.7,4.9,27.82,32.6,6.8,31.25),size=9.5)
doc.add_paragraph().add_run('(Ternary figure: isocost_ternary.png in the package.)').italic=True

# ---------- decisions
doc.add_heading('7. Decisions for the authors and professors',1)
for t in [
'Frame of the contribution. The evidence supports claiming the feedback loop and the complementarity of knowledge and skills; it does not support presenting the long-run payoff of values as an emergent finding independent of the inflation equation.',
'Whether to redefine fatigue in the main experiment or keep it and report the time × fatigue grid as the robustness result.',
'Whether to recalibrate or drop the follow-up and recovery claims, which are nearly inert at current parameters.',
'Global sensitivity over the full parameter catalogue: not done. Decide whether to run it or state it as a limitation.',
'Empirical or pattern-oriented validation: none exists. We suggest a limitation paragraph plus a pattern-validation table taken from the guide (section 77).',
'Which figures the reviewer calls missing, the full ODD protocol, and the public repository (platform and licence).',
'Literature to add (all verified earlier in this project): Granovetter (1973, 1985); Nahapiet and Ghoshal (1998); Baumeister et al. (2001) for the negative-evaluation weight; Kohli and Jaworski (1990) on market orientation; Wachner, Plouffe and Grégoire (2009); Robledo (2018) for the origin of the three capabilities.']: B(t)

doc.add_heading('8. Reproducibility notes',1)
for t in ['Environment: Python 3.12, NumPy 2.5.4, NetworkX 3.7 (the package pins 2.3.5 and 3.5). All 252 package tests pass here, three verification cases (75, 480 and 176 transactions) reproduce exactly, and the 100-block baseline reproduces the manuscript means.',
'The frozen model files were not edited. The fatigue-recovery and continuous-capability changes are runtime patches in separate scripts, and each was verified to reproduce the original model in the limiting case.',
'Sample sizes: ablations 30 blocks, WOM-and-reputation-off 50, time × fatigue grid 10, satisfaction 30, isocost '+str(nb_iso)+'; counterfactual and baseline 100.']: B(t)
doc.save('Response_to_Reviewer_2_DRAFT.docx'); print('saved')
