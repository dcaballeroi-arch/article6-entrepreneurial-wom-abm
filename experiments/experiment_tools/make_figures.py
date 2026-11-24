"""Publication figures from audited paired-block estimates; no fitted or invented data."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from run_experiments import PROFILE_BITS, file_sha256, write_json

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'figures'
OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':12,
    'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#9ca3af',
    'axes.labelcolor':'#334155','xtick.color':'#334155','ytick.color':'#334155',
    'savefig.facecolor':'white','pdf.fonttype':42})
profiles=list(PROFILE_BITS)
main=pd.read_csv(ROOT/'main_20261016/analysis/profile_estimates.csv')
sens=pd.read_csv(ROOT/'sensitivity_20261016/analysis/profile_estimates.csv')

fig,axes=plt.subplots(2,2,figsize=(10,7.4))
panels=[('w1_12_transactions','A  Early purchases','Purchases, months 1–12'),
        ('active_customers','B  Active customers','Customers at month 60'),
        ('mean_initial_satisfaction','C  Initial satisfaction','Mean satisfaction per run'),
        ('wom_net','D  Net word of mouth','Net messages, months 1–60')]
for ax,(metric,title,label) in zip(axes.flat,panels):
    g=main[main.metric==metric].set_index('profile_id').loc[profiles]
    ax.errorbar(np.arange(8),g['mean'],yerr=np.vstack([g['mean']-g.ci95_low,g.ci95_high-g['mean']]),
                fmt='o',color='#185f88',capsize=3,markersize=5,linewidth=1.3)
    ax.set_xticks(np.arange(8),profiles)
    ax.set_title(title,loc='left',fontweight='bold')
    ax.set_ylabel(label,fontsize=9)
    ax.grid(axis='y',alpha=.16)
    if metric=='wom_net':
        ax.axhline(0,color='#64748b',linewidth=.8,linestyle='--')
    elif metric!='mean_initial_satisfaction':
        ax.set_ylim(bottom=0)
fig.suptitle('Capability profiles have different strengths',x=.07,y=.985,ha='left',fontsize=16,fontweight='bold')
fig.text(.07,.945,'Reference: 40 h/month · fatigue 0.30 · complexity 0.50 · 100 paired blocks',fontsize=10,color='#475569')
fig.text(.07,.035,'K/S/V: P1 000 · P2 100 · P3 010 · P4 001 · P5 110 · P6 101 · P7 011 · P8 111\n'
         '0 = 0.30; 1 = 0.80. Points: means. Bars: 95% percentile bootstrap intervals (2,000 whole-block resamples).',fontsize=9,color='#475569')
fig.subplots_adjust(left=.09,right=.98,bottom=.14,top=.87,hspace=.40,wspace=.31)
for suffix in ['png','pdf']:
    fig.savefig(OUT/('Figure_1_Main_profiles.'+suffix),dpi=220)
plt.close(fig)

fig,axes=plt.subplots(2,4,figsize=(12,6.8),sharex=True,sharey=True)
colors={'30':'#185f88','00':'#ca6c28'}
for ax,profile in zip(axes.flat,profiles):
    for fatigue in ['30','00']:
        labels=[f'T{h}_F{fatigue}' for h in [20,40,80]]
        g=sens[(sens.profile_id==profile)&(sens.metric=='active_customers')].set_index('scenario_id').loc[labels]
        ax.errorbar([20,40,80],g['mean'],yerr=np.vstack([g['mean']-g.ci95_low,g.ci95_high-g['mean']]),
            color=colors[fatigue],linestyle='-' if fatigue=='30' else '--',fmt='o',capsize=2,markersize=4)
    ax.set_title(profile+'  ('+''.join(map(str,PROFILE_BITS[profile]))+')',loc='left',fontweight='bold')
    ax.set_xticks([20,40,80]); ax.grid(axis='y',alpha=.16)
axes[0,0].set_ylim(0,1.10*sens[sens.metric=='active_customers'].ci95_high.max())
for ax in axes[1]:
    ax.set_xlabel('Hours per month')
for ax in axes[:,0]:
    ax.set_ylabel('Active customers at month 60')
fig.suptitle('Time and fatigue sensitivity by capability profile',x=.065,y=.985,ha='left',fontsize=16,fontweight='bold')
fig.text(.065,.94,'20 paired blocks across all 48 cells · complexity 0.50 · 60 months per run',fontsize=10,color='#475569')
fig.legend([Line2D([],[],color=colors['30'],marker='o'),Line2D([],[],color=colors['00'],marker='o',linestyle='--')],
           ['Fatigue 0.30 (reference)','Fatigue off'],loc='upper right',bbox_to_anchor=(.985,.95),frameon=False,fontsize=9)
fig.text(.065,.035,'Bars: 95% percentile bootstrap intervals (2,000 whole-block resamples). Profiles are coded K/S/V.\n'
         'Scenario differences are paired; the complete contrast tables include uncertainty for those differences.',fontsize=9,color='#475569')
fig.subplots_adjust(left=.065,right=.985,bottom=.14,top=.84,hspace=.34,wspace=.16)
for suffix in ['png','pdf']:
    fig.savefig(OUT/('Figure_2_Time_fatigue.'+suffix),dpi=220)
plt.close(fig)
main[main.metric.isin([p[0] for p in panels])].to_csv(OUT/'Figure_1_data.csv',index=False)
sens[sens.metric=='active_customers'].to_csv(OUT/'Figure_2_data.csv',index=False)
write_json(OUT/'figure_manifest.json',{'matplotlib':matplotlib.__version__,'pandas':pd.__version__,
    'numpy':np.__version__,'script_sha256':file_sha256(Path(__file__)),
    'source_file_sha256':{str(p.relative_to(ROOT)):file_sha256(p) for p in [
        ROOT/'main_20261016/analysis/profile_estimates.csv',ROOT/'sensitivity_20261016/analysis/profile_estimates.csv']},
    'file_sha256':{p.name:file_sha256(p) for p in OUT.iterdir() if p.name!='figure_manifest.json'}})
print('Two figures exported in PNG and PDF, with exact data and provenance.')
