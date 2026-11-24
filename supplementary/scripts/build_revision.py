import pandas as pd, numpy as np
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
T='tables/'
doc=Document(); s0=doc.sections[0]; s0.left_margin=s0.right_margin=Inches(0.9); s0.top_margin=s0.bottom_margin=Inches(0.8)
doc.styles['Normal'].font.name='Calibri'; doc.styles['Normal'].font.size=Pt(10.5)
for n,sz in [('Heading 1',15),('Heading 2',12.5),('Heading 3',11)]:
    doc.styles[n].font.name='Calibri'; doc.styles[n].font.size=Pt(sz); doc.styles[n].font.color.rgb=RGBColor(0x1F,0x3A,0x5F)
def P(t,bold=False,italic=False,size=None,after=5,indent=False):
    p=doc.add_paragraph(); r=p.add_run(t); r.bold=bold; r.italic=italic
    if size: r.font.size=Pt(size)
    p.paragraph_format.space_after=Pt(after)
    if indent: p.paragraph_format.left_indent=Inches(0.3)
    return p
def NOTE(t):
    p=doc.add_paragraph(); r=p.add_run('Note to authors: '+t); r.italic=True; r.font.size=Pt(9); r.font.color.rgb=RGBColor(0x8B,0x3A,0x00); p.paragraph_format.space_after=Pt(5)
def B(t):
    p=doc.add_paragraph(style='List Bullet'); p.add_run(t); p.paragraph_format.space_after=Pt(2)
def shade(c,col):
    tcPr=c._tc.get_or_add_tcPr(); sh=OxmlElement('w:shd'); sh.set(qn('w:val'),'clear'); sh.set(qn('w:color'),'auto'); sh.set(qn('w:fill'),col); tcPr.append(sh)
def TBL(h,rows,size=8.5,caption=None):
    if caption: P(caption,bold=True,size=9.5,after=2)
    t=doc.add_table(rows=1,cols=len(h)); t.style='Table Grid'
    for i,x in enumerate(h):
        c=t.rows[0].cells[i]; c.text=''; r=c.paragraphs[0].add_run(x); r.bold=True; r.font.size=Pt(size); shade(c,'DCE6F1')
    for row in rows:
        cs=t.add_row().cells
        for i,v in enumerate(row): cs[i].text=''; cs[i].paragraphs[0].add_run(str(v)).font.size=Pt(size)
    doc.add_paragraph().paragraph_format.space_after=Pt(2)
f=lambda x,d=2:f'{x:.{d}f}'
ci=lambda m,lo,hi,d=2:f'{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]'
wom=pd.read_csv(T+'wom_counterfactual_by_profile.csv').set_index('profile'); cw=pd.read_csv(T+'contrasts_wom_feedback.csv')
ab=pd.read_csv(T+'ablation_contrasts.csv'); fg=pd.read_csv(T+'fatigue_time_grid_rankings.csv'); fm=pd.read_csv(T+'fatigue_time_grid_means.csv')
sat=pd.read_csv(T+'satisfaction_selection_adjusted.csv'); band=pd.read_csv(T+'satisfaction_by_fit_band.csv').set_index('profile')
tr=pd.read_csv(T+'trajectory_continuous.csv').set_index('profile'); pm=pd.read_csv(T+'profile_means_base.csv').set_index('profile')
es=pd.read_csv(T+'effects_base_standardized.csv'); iso=pd.read_csv(T+'isocost_top_allocations.csv'); isom=pd.read_csv(T+'isocost_means.csv')
d58=pd.read_csv(T+'p8_vs_p5_wom.csv').set_index(['outcome','scenario'])
A=lambda n,o,t:ab[(ab.ablation==n)&(ab.outcome==o)&(ab.term==t)].iloc[0]
a=cw[cw.outcome=='active_customers'].set_index('term')
pct=100*wom.acquired_customers_diff/wom.acquired_customers_wom_off
dd=lambda o,s:d58.loc[(o,s)]
u=fm[(fm.form=='legacy')&(fm.profile=='P8')].set_index('hours').capacity_utilization
tx=fm[(fm.hours==40)&(fm.profile.isin(['P5','P8']))].pivot(index='form',columns='profile',values='transactions')

doc.add_heading('Article 6 — Proposed manuscript revisions (insert-ready text)',0)
P('Companion to Response_to_Reviewer_2_DRAFT. English text for Methods, Results, Discussion and Appendix, written in the manuscript’s voice. Every number comes from the experiments described in the companion package. Sections marked [AUTHOR DECISION] depend on choices the simulations cannot settle.',italic=True,size=9.5)
doc.add_heading('0. Where each piece goes',1)
TBL(['Text','Place in manuscript v0.3','Status'],[
('1. Contribution statement and abstract sentence','Abstract; last paragraph of Introduction','[AUTHOR DECISION]'),
('2. Theoretical background paragraphs','Section 2 (new paragraphs at the end)','Ready'),
('3. Supplementary experiments and measures','Section 3 (Methods), after the main design','Ready'),
('4. Results 4.1–4.6','Section 4 (Results), after the principal results','Ready'),
('5. Conditional propositions, emergence, limitations','Discussion; replaces the "depends" conclusion','[AUTHOR DECISION]'),
('6. Appendix A.4 and Table A.4','Appendix A','Ready'),
('7. References to add','Reference list','Ready')],9)

doc.add_heading('1. Contribution statement',1)
P('Replacement sentence for the abstract:',bold=True,size=10,after=2)
P('"Switching off word-of-mouth transmission removes the balanced profile’s long-run lead over the persuasion-led profile, and switching off promise inflation removes the net-WOM benefit of values; we therefore report the findings as conditional propositions rather than as general results."',indent=True)
P('Replacement for the final Introduction paragraph:',bold=True,size=10,after=2)
P('"We show that the long-run advantage of balanced capabilities over a persuasion-led entrepreneur is not a property of the capabilities alone. It operates through the word-of-mouth and reputation feedback by which customer experience returns to later acquisition. Complementarity between knowledge and skills arises because skills determine who is reached and knowledge determines the value delivered to those reached. The long-run payoff of values depends on the assumption that persuasion can inflate promises. We make these conditions explicit as propositions and test each by removing the corresponding mechanism."',indent=True)
NOTE('this reframes the contribution from "the balanced profile wins" to "the balanced profile wins through a stated channel". Confirm the framing with the professors before using it.')

doc.add_heading('2. Theoretical background (new paragraphs)',1)
P('The three capabilities have separate roots in the literature. Human-capital research finds a positive but modest relationship between entrepreneurs’ human capital and venture success (Unger et al., 2011), which supports treating task-related knowledge as a capability that enters delivery rather than as a background characteristic. Networking skill is not network size: social capital denotes the resources available through a network of relationships (Nahapiet & Ghoshal, 1998), weak ties give access to information and opportunities beyond close circles (Granovetter, 1973), economic action is embedded in social relations (Granovetter, 1985), and the structure of ties shapes how referrals pass between people (Brown & Reingen, 1987). Values orientation is closest to customer orientation in selling (Saxe & Weitz, 1982) and to the responsiveness component of market orientation (Kohli & Jaworski, 1990). Evidence that customer orientation improves performance only when it is combined with selling skill (Wachner et al., 2009) motivates studying the capabilities jointly rather than one at a time. The three-capability framing follows the human dimension proposed in Robledo (2018), which distinguished knowledge, skills and values; the present model translates them into decision rules and, unlike that work, treats leadership as an outcome of market response rather than as an input.')
P('Because negative information weighs more than positive information of equal size in many psychological domains (Baumeister et al., 2001), the model lets the weight of negative evaluations in the reputation update exceed that of positive ones. In this version the parameter is available but not varied.')
NOTE('check that the claim about Robledo (2018) matches the thesis (Figure 5-5, p. 79, where Skills include leadership as an input). Wachner et al. (2009) title: "SOCO’s impact on individual sales performance: The integration of selling skills as a missing link". Please verify each paraphrase against the source before submission.')

doc.add_heading('3. Methods: supplementary experiments and measures',1)
doc.add_heading('3.1 Counterfactual and mechanism experiments',2)
P('To separate what the functional forms impose from what the dynamics produce, we re-ran the paired design with one mechanism removed at a time (Table M1). All runs use the same network, seeds and block structure as the main experiment. The baseline and the WOM counterfactual use blocks 1001–1100; the WOM-and-reputation counterfactual uses the first 50 of those blocks and each mechanism ablation the first 30. Differences are paired within block and uncertainty is a block bootstrap with 2,000 resamples (seed 410001), as in the main analysis.')
TBL(['Scenario','Change to the model','What it isolates'],[
('WOM off','No WOM episodes are generated or received; reputation still updates from evaluations','Social transmission'),
('WOM and reputation off','WOM off, and the reputation terms in the conversation and purchase scores set to zero','Both feedback channels'),
('Promise inflation off','Deliberate-inflation coefficient (0.35) set to 0, which removes the term skills × (1 − values) × commercial pressure','S × V built into promises'),
('Delivery off','Product complexity set to 0 (baseline 0.50), so knowledge no longer raises delivery efficiency through complexity','K → delivered value'),
('Diagnosis off','Knowledge-dependent part of diagnostic error (0.35 × (1 − K)) set to 0, leaving the 0.05 floor','K → diagnosis'),
('Message off','Message quality set to skills alone (weights 0 and 1)','K in the additive message rule'),
('Follow-up off','Values coefficient in follow-up probability (0.60) set to 0','V → follow-up'),
('Recovery off','Knowledge coefficients in recovery success (0.65) and in the satisfaction gain after recovery (0.20) set to 0, so success probability is 0.25 and recovery no longer raises satisfaction','K → recovery')],8.5,'Table M1. Counterfactual and mechanism scenarios')
NOTE('"Delivery off" removes the complexity term generally, so it is not a pure knowledge ablation; keep that wording. Please re-check each parameter mapping against the code once more before submission.')
doc.add_heading('3.2 Contact fatigue with recovery',2)
P('In the original model the number of earlier contact attempts to a customer enters the conversation probability through a fatigue term capped at five attempts, and the count never decreases. Because customers on the entrepreneur’s agenda are contacted almost every month, the cap is reached early and the term acts as a constant penalty. We added an optional rule in which only attempts made in the previous W months count; with W at least equal to the horizon it reproduces the original model exactly, which we verified. We crossed windows of 3 and 1 months, the original rule and no fatigue with monthly time budgets of 20, 40 and 80 hours on ten paired blocks (201–210).')
doc.add_heading('3.3 Isocost allocation of capability',2)
P('To address a real trade-off in capability, we fixed a development budget of 1.0 capability-point above the 0.30 baseline and split it among knowledge, skills and values in steps of 0.1, so that capability i equals 0.30 plus the budget times its share. We kept only allocations in which no share exceeds 0.7, so that no capability exceeds 1.0 and no budget is wasted, which leaves 48 allocations. Each was run on 20 paired blocks (301–320). Two capabilities at 0.80 cost exactly the budget, so profiles P5, P6 and P7 lie on this surface. Costs are assumed linear and equal across capabilities.')
doc.add_heading('3.4 Additional measures',2)
P('We report (i) the slope of active customers and of reputation over months 37–60 and the change in active customers from month 36 to month 60, estimated per run by least squares; (ii) a normalized revenue proxy, the normalized price (0.40) times the number of transactions, since the model has no cost side; (iii) standardized contrasts, equal to each factorial contrast divided by the pooled within-profile standard deviation across blocks; and (iv) satisfaction adjusted for customer selection, from transaction-level regressions of initial satisfaction on the coded capabilities and their interactions with and without the customer’s true fit and need (first purchases, 30 blocks, block bootstrap). Because reputation never fell below 0.415 in any of the 800 principal runs and the growth and collapse conditions never triggered, we treat those classifications as uninformative checks and rely on the continuous measures.')

doc.add_heading('4. Results (new subsections)',1)
doc.add_heading('4.1 The word-of-mouth and reputation feedback loop',2)
P(f'Switching off WOM transmission lowers acquisition in every profile, by {wom.loc["P1","acquired_customers_diff"]:.1f} customers (95% CI {wom.loc["P1","acquired_customers_lo"]:.1f}–{wom.loc["P1","acquired_customers_hi"]:.1f}) for P1 up to {wom.loc["P8","acquired_customers_diff"]:.1f} ({wom.loc["P8","acquired_customers_lo"]:.1f}–{wom.loc["P8","acquired_customers_hi"]:.1f}) for P8, between {pct.min():.0f}% and {pct.max():.0f}% of the customers acquired without WOM (Table R1). Referral acquisitions make up {wom.referral_share_pct.min():.0f}–{wom.referral_share_pct.max():.0f}% of acquired customers, and {wom.aware_pct_of_500.min():.0f}–{wom.aware_pct_of_500.max():.0f}% of the 500 potential customers become aware of the offer within 60 months. WOM therefore reaches a minority of the market, but it decides the ranking at the top. With WOM, the balanced profile P8 has more active customers than the expert persuader P5 (difference {ci(dd("active_customers","wom_on").P8_minus_P5,dd("active_customers","wom_on").lo,dd("active_customers","wom_on").hi)}) and more accumulated value ({ci(dd("value_sum","wom_on").P8_minus_P5,dd("value_sum","wom_on").lo,dd("value_sum","wom_on").hi)}); without WOM the sign reverses for both ({ci(dd("active_customers","wom_off").P8_minus_P5,dd("active_customers","wom_off").lo,dd("active_customers","wom_off").hi)} and {ci(dd("value_sum","wom_off").P8_minus_P5,dd("value_sum","wom_off").lo,dd("value_sum","wom_off").hi)}). P5 keeps its early-sales lead in both cases.')
rows=[(p,f(wom.loc[p,'acquired_customers_wom_on'],1),f(wom.loc[p,'acquired_customers_wom_off'],1),ci(wom.loc[p,'acquired_customers_diff'],wom.loc[p,'acquired_customers_lo'],wom.loc[p,'acquired_customers_hi'],1),f'{wom.loc[p,"referral_share_pct"]:.0f}%',f'{wom.loc[p,"aware_pct_of_500"]:.0f}%',f(wom.loc[p,'active_customers_wom_on']),f(wom.loc[p,'active_customers_wom_off']),f(wom.loc[p,'value_sum_wom_on'],1),f(wom.loc[p,'value_sum_wom_off'],1)) for p in wom.index]
TBL(['Profile','Acquired, WOM on','Acquired, WOM off','Difference [95% CI]','Referral share','Aware of 500','Active m60, on','Active m60, off','Value, on','Value, off'],rows,8,'Table R1. Word of mouth on versus off (100 paired blocks)')
P(f'The feedback loop also determines the sign of the effect of values. Without WOM, the main effect of values on active customers at month 60 changes from {ci(a.base["V"],a.base_lo["V"],a.base_hi["V"])} to {ci(a.wom_off["V"],a.wom_off_lo["V"],a.wom_off_hi["V"])}, the K×S, K×V and three-way contrasts are no longer distinguishable from zero, and S×V becomes negative (Table R2). Switching off both WOM and the reputation channel lowers transactions by roughly 28–43% in every profile, against 4–22% for WOM alone, so most of the loop works through reputation.')
rows=[(t,ci(a.base[t],a.base_lo[t],a.base_hi[t]),ci(a.wom_off[t],a.wom_off_lo[t],a.wom_off_hi[t]),ci(a.both_off[t],a.both_off_lo[t],a.both_off_hi[t])) for t in ['K','S','V','KxS','KxV','SxV','KxSxV']]
TBL(['Contrast','Full model (100 blocks)','WOM off (100 blocks)','WOM and reputation off (50 blocks)'],rows,8.5,'Table R2. Factorial contrasts on active customers at month 60 (high minus low; 95% CI)')

doc.add_heading('4.2 What the functional forms impose',2)
def ar(n,o,t,d=2): r=A(n,o,t); return f'{r.base:.{d}f} → {r.ablated:.{d}f}'
P(f'Removing promise inflation eliminates the net-WOM benefit of values (contrast {ar("no_inflation","wom_net","V",1)}) and the S×V interaction in net WOM ({ar("no_inflation","wom_net","SxV",1)}), and reverses the effect of skills on net WOM ({ar("no_inflation","wom_net","S",1)}); the effect of values on active customers changes sign ({ar("no_inflation","active_customers","V")}). These results follow from the inflation rule, which makes inflation proportional to skills × (1 − values) × pressure. The complementarity between knowledge and skills survives that ablation (K×S on active customers {ar("no_inflation","active_customers","KxS")}), but it disappears when knowledge no longer raises delivery efficiency (K×S on accumulated value {ar("K_off_delivery","value_sum","KxS",1)}; on active customers {ar("K_off_delivery","active_customers","KxS")}). K×S is therefore not an explicit product term, but it arises from two one-way channels, skills creating reach and knowledge creating delivered value, and it depends on the second.')
P(f'The other mechanisms are quantitatively minor at the current parameters. Removing knowledge from diagnosis or from the message rule leaves K×S on accumulated value essentially unchanged ({ar("K_off_diagnosis","value_sum","KxS",1)} and {ar("K_off_message","value_sum","KxS",1)}). Removing the values coefficient from follow-up cuts completed follow-ups for P8 from 132 to 38 per run yet leaves final active customers unchanged, and recovery is rare (0.03–2.2 attempts per run depending on the profile, 0.43 for P8).')
rows=[]
for n,o,t in [('no_inflation','wom_net','V'),('no_inflation','wom_net','SxV'),('no_inflation','active_customers','V'),('no_inflation','active_customers','KxS'),('K_off_delivery','value_sum','K'),('K_off_delivery','value_sum','KxS'),('K_off_delivery','active_customers','KxS'),('K_off_diagnosis','value_sum','KxS'),('K_off_message','value_sum','KxS'),('no_followup_V','active_customers','KxV'),('no_recovery_K','active_customers','KxV')]:
    r=A(n,o,t); rows.append((n.replace('_',' '),o.replace('_',' '),t,f(r.base),f'{r.ablated:.2f} [{r.abl_lo:.2f}, {r.abl_hi:.2f}]'))
TBL(['Scenario','Outcome','Contrast','Full model','Mechanism removed [95% CI]'],rows,8.5,'Table R3. Selected contrasts with one mechanism removed (30 paired blocks)')

doc.add_heading('4.3 Fatigue and monthly time',2)
P(f'Under the original fatigue rule, results at 40 and 80 hours are almost identical: the balanced profile uses {u[40]*100:.0f}% of available time at 40 hours and {u[80]*100:.0f}% at 80 hours, and only at 20 hours ({u[20]*100:.0f}%) does time bind. Time therefore does not constrain the main experiment. Switching fatigue off roughly doubles transactions at 40 hours ({tx.loc["legacy","P5"]:.0f} to {tx.loc["off","P5"]:.0f} for P5 and {tx.loc["legacy","P8"]:.0f} to {tx.loc["off","P8"]:.0f} for P8). The persuader leads early sales in all twelve combinations of time and fatigue form and the balanced profile leads accumulated value in all twelve, but leadership on active customers is split six to six (Table R4): P5 leads where time is close to binding (20 hours, and 40 hours with weak fatigue) and P8 where time is slack.')
rows=[(r.hours,r.form,r.top_w1_12_transactions,r.top_active_customers,r.top_value_sum,f(r.P8_minus_P5_value,1),f(r.P8_minus_P5_active,2)) for r in fg.itertuples()]
TBL(['Hours','Fatigue form','Leader: early sales','Leader: active m60','Leader: value','P8 − P5, value','P8 − P5, active'],rows,8.5,'Table R4. Leaders by monthly time and fatigue form (10 paired blocks)')

doc.add_heading('4.4 Trajectories, revenue and effect sizes',2)
P(f'The continuous measures separate profiles that the threshold labels could not (Table R5). Between months 37 and 60 the slope of active customers is {ci(tr.loc["P8","slope_active_per_month"],tr.loc["P8","lo"],tr.loc["P8","hi"],3)} per month for P8, while the interval for P3 includes zero; the slope of reputation is slightly negative in every profile. In standardized terms (Table R6), values have almost no effect on active customers ({es[(es.term=="V")&(es.outcome=="active_customers")].std_effect.iloc[0]:.2f} SD) and cost early sales ({es[(es.term=="V")&(es.outcome=="w1_12_transactions")].std_effect.iloc[0]:.2f} SD), but have large effects on net WOM ({es[(es.term=="V")&(es.outcome=="wom_net")].std_effect.iloc[0]:.2f} SD), reputation ({es[(es.term=="V")&(es.outcome=="reputation_at_close")].std_effect.iloc[0]:.2f} SD) and satisfaction ({es[(es.term=="V")&(es.outcome=="mean_initial_satisfaction")].std_effect.iloc[0]:.2f} SD).')
rows=[(p,ci(tr.loc[p,'slope_active_per_month'],tr.loc[p,'lo'],tr.loc[p,'hi'],3),ci(tr.loc[p,'slope_rep_x1000'],tr.loc[p,'rep_lo'],tr.loc[p,'rep_hi']),f(tr.loc[p,'delta_active_m36_m60']),f(pm.loc[p,'revenue_norm'],1)) for p in tr.index]
TBL(['Profile','Slope of active customers (per month)','Slope of reputation (×10⁻³ per month)','Change in active customers, m36→m60','Normalized revenue'],rows,8.5,'Table R5. Continuous trajectory measures, months 37–60 (100 blocks)')
piv=es.pivot(index='term',columns='outcome',values='std_effect').loc[['K','S','V','KxS','KxV','SxV','KxSxV']]
cols=['w1_12_transactions','active_customers','value_sum','revenue_norm','wom_net','reputation_at_close','mean_initial_satisfaction']
TBL(['Contrast','Early sales','Active m60','Value','Revenue','Net WOM','Reputation','Satisfaction'],[(t,*[f(piv.loc[t,c]) for c in cols]) for t in piv.index],8.5,'Table R6. Standardized contrasts (contrast divided by pooled within-profile SD; 100 blocks)')

doc.add_heading('4.5 Satisfaction adjusted for customer selection',2)
pv=sat.pivot(index='term',columns='model',values='contrast')
P(f'Customers acquired by different profiles differ in true fit (mean 0.516 for P3 to 0.605 for P6), so part of the satisfaction gap reflects selection. Adjusting for true fit and need moves the contrast for skills from {pv.loc["S","unadjusted"]:.3f} to {pv.loc["S","adjusted for true fit & need"]:.3f} and for values from {pv.loc["V","unadjusted"]:.3f} to {pv.loc["V","adjusted for true fit & need"]:.3f}: about a quarter and a fifth of those effects reflect selection, and the signs do not change. Even within the low-fit band the knowledge-and-values profile P6 is more satisfied than the persuader P3 ({band.loc["P6","low"]:.3f} against {band.loc["P3","low"]:.3f}).')
TBL(['Contrast','Unadjusted','Adjusted for true fit and need'],[(t,f(pv.loc[t,'unadjusted'],4),f(pv.loc[t,'adjusted for true fit & need'],4)) for t in ['K','S','V','KS','KV','SV','KSV']],8.5,'Table R7. Contrasts on initial satisfaction (first purchases, 30 blocks)')

doc.add_heading('4.6 Isocost allocations',2)
def top(o): s=iso[iso.outcome==o]; return '; '.join(f"{r['allocation K/S/V']} ({r['mean']})" for _,r in s.iterrows())
P(f'Table R8 lists the three best allocations for each outcome. Early sales, active customers and accumulated value are highest when most of the budget goes to skills and knowledge and little to values (best allocation 0.3/0.7/0.0 for K/S/V). Net WOM, reputation and satisfaction are highest when most goes to knowledge with a minority in values (0.7/0.0/0.3). A near-equal split (0.3/0.3/0.4) is well below the best on commercial outcomes. These optima lie at the edge of the grid and rest on the assumption of linear, equal costs, so they should be read as a property of this model and not as advice on investment.')
rows=[(r.outcome,r['rank'],r['allocation K/S/V'],r['mean']) for _,r in iso.iterrows()]
TBL(['Outcome','Rank','Allocation K/S/V','Mean'],rows,8.5,'Table R8. Best three isocost allocations per outcome (20 paired blocks)')
NOTE('a ternary figure is in the package (isocost_ternary.png); add it as a figure if the professors agree.')

doc.add_heading('5. Discussion (replacement text)',1)
doc.add_heading('5.1 Conditional propositions',2)
for t in [
'C1 (values). If persuasion can inflate promises in proportion to (1 − values) and commercial pressure, higher values raise net WOM, reputation and satisfaction at the cost of early sales; if inflation is absent or negligible, values yield no long-run commercial benefit.',
'C2 (complementarity). If skills determine who is reached and knowledge determines the value delivered to those reached, the joint effect of knowledge and skills on accumulated value exceeds the sum of their separate effects; the excess disappears when delivered value does not depend on knowledge.',
'C3 (feedback). If satisfied customers recommend and reputation raises later response and purchase, the balanced profile leads the persuasion-led profile in active customers and accumulated value; when WOM transmission is removed, the persuasion-led profile leads.',
'C4 (time and fatigue). The persuasion-led profile leads early sales under every combination of time and fatigue tested, and the balanced profile leads accumulated value under every one; leadership on active customers goes to the persuader when time is close to binding and to the balanced profile when time is slack.']: B(t)
NOTE('C4 rests on twelve cells of ten blocks each; confirm it with a larger run before stating it as a result. C1–C3 each rest on a mechanism ablation of 30–100 blocks.')
doc.add_heading('5.2 What is built in and what emerges',2)
P('Some results follow directly from the model’s rules and should be read that way. Knowledge raises delivered value by construction, and values reduce promise inflation by construction. What the dynamics add is how these one-way effects combine. Skills and knowledge reinforce each other in their effect on accumulated value (a positive K×S interaction) without any product term in the rules, and the long-run lead of the balanced profile over the persuader appears only when satisfied customers can recommend the entrepreneur. Follow-up and recovery, which the model also makes depend on values and knowledge, are nearly inert at the current parameters, so we do not draw conclusions about them.')
doc.add_heading('5.3 Limitations',2)
P('The model is theoretical and has not been calibrated or validated against empirical data; its coefficients are illustrative assumptions, and we offer pattern-oriented plausibility, not empirical validation. We varied capability levels, monthly time, the form of fatigue and, one at a time, eight scenarios, but not the remaining parameter catalogue, so a global sensitivity analysis remains for future work. The original fatigue rule does not recover and effectively removes the time constraint at 40 hours; our window rule is a sensitivity analysis, not a calibrated alternative. The reach of WOM, 11–19% of the 500 customers, is a property of the chosen network and was not varied. The supplementary experiments use fewer blocks than the main design. The isocost design assumes equal linear costs and caps each capability at 1.0. The additive message rule has little influence on long-run outcomes in this parameterization. The study includes one focal entrepreneur and no competing firms.')
NOTE('"pattern-oriented plausibility" implies a pattern-validation table (guide, section 77); if you do not include it, remove those words.')

doc.add_heading('6. Appendix A.4 (new)',1)
P('A.4 Experimental extensions. All extensions leave the model’s code unchanged and are applied at run time; each was checked to reproduce the original model in the limiting case. (a) Mechanism scenarios override the parameters listed in Table M1. (b) Fatigue window. Let a_i(t) be the number of months m with t − W ≤ m ≤ t − 1 in which a contact was attempted to customer i. The conversation probability then uses φ·min(a_i(t), 5) in place of φ·min(n_i(t), 5), where n_i(t) is the lifetime count; for W ≥ 60 the two coincide. (c) Isocost allocation. For shares s_K, s_S, s_V ≥ 0 summing to 1 with each at most 0.7, the capabilities are K = 0.30 + s_K, S = 0.30 + s_S and V = 0.30 + s_V for a budget of 1.0; setting all three levels to 0.80 reproduces profile P8 exactly.')

doc.add_heading('7. References to add',1)
for r in ['Baumeister, R. F., Bratslavsky, E., Finkenauer, C., & Vohs, K. D. (2001). Bad is stronger than good. Review of General Psychology, 5(4), 323–370.',
'Brown, J. J., & Reingen, P. H. (1987). Social ties and word-of-mouth referral behavior. Journal of Consumer Research, 14(3), 350–362.',
'Granovetter, M. S. (1973). The strength of weak ties. American Journal of Sociology, 78(6), 1360–1380.',
'Granovetter, M. S. (1985). Economic action and social structure: The problem of embeddedness. American Journal of Sociology, 91(3), 481–510.',
'Kohli, A. K., & Jaworski, B. J. (1990). Market orientation: The construct, research propositions, and managerial implications. Journal of Marketing, 54(2), 1–18.',
'Nahapiet, J., & Ghoshal, S. (1998). Social capital, intellectual capital, and the organizational advantage. Academy of Management Review, 23(2), 242–266.',
'Robledo Giraldo, S. (2018). Networking as a word of mouth marketing strategy in entrepreneurial contexts [Doctoral thesis]. Universidad Nacional de Colombia.',
'Saxe, R., & Weitz, B. A. (1982). The SOCO scale: A measure of the customer orientation of salespeople. Journal of Marketing Research, 19(3), 343–351.',
'Unger, J. M., Rauch, A., Frese, M., & Rosenbusch, N. (2011). Human capital and entrepreneurial success: A meta-analytical review. Journal of Business Venturing, 26(3), 341–358.',
'Wachner, T., Plouffe, C. R., & Grégoire, Y. (2009). SOCO’s impact on individual sales performance: The integration of selling skills as a missing link. Industrial Marketing Management, 38(1), 32–44.']: B(r)
NOTE('check which of these the manuscript already cites (Saxe & Weitz, Unger et al. and Brown & Reingen may already be present) and avoid duplicates.')

doc.add_heading('8. Checks before sending to the professors',1)
for t in ['Re-read the paraphrases in Section 2 against the sources; I verified bibliographic data but not every sentence of each article.',
'Confirm the "Referral share" definition against the code (it is the share of acquired customers recorded as referral acquisitions).',
'Confirm the parameter mapping in Table M1 with the code owner.',
'Decide whether to keep Section 4.6 (isocost) given its dependence on the equal-cost assumption.',
'Replace the Table and Figure numbers (M1, R1–R8) with the manuscript’s numbering.']: B(t)
doc.save('Manuscript_Revision_Sections_DRAFT.docx'); print('saved')
