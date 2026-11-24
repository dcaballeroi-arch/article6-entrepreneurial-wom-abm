import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
pd.set_option('display.width',220)
d=pd.read_csv('out/isocost.csv').drop_duplicates(['sK','sS','sV','rep']); nb=d.rep.nunique(); print('blocks',nb,'points',d.groupby(['sK','sS','sV']).ngroups)
d['revenue_norm']=0.40*d.transactions
OUT={'w1_12_transactions':'Early transactions (months 1-12)','active_customers':'Active customers, month 60','value_sum':'Accumulated value','wom_net':'Net WOM','reputation_at_close':'Final reputation','mean_initial_satisfaction':'Mean initial satisfaction'}
m=d.groupby(['sK','sS','sV'])[list(OUT)].mean().reset_index()
m.round(4).to_csv('tables/isocost_means.csv',index=False)
tab=[]
for c,lab in OUT.items():
    top=m.sort_values(c,ascending=False).head(3)
    for rk,(i,r) in enumerate(top.iterrows(),1): tab.append((lab,rk,f"K{r.sK:.1f}/S{r.sS:.1f}/V{r.sV:.1f}",round(r[c],3)))
T=pd.DataFrame(tab,columns=['outcome','rank','allocation K/S/V','mean']); print(T.to_string(index=False)); T.to_csv('tables/isocost_top_allocations.csv',index=False)
# reference two-capability allocations on the same isocost (profiles P5,P6,P7) and equal split-ish
ref={'P5-like K50/S50/V0':(0.5,0.5,0.0),'P6-like K50/S0/V50':(0.5,0.0,0.5),'P7-like K0/S50/V50':(0.0,0.5,0.5),'near-equal K30/S30/V40':(0.3,0.3,0.4)}
rows=[]
for n,(a,b,c) in ref.items():
    r=m[(m.sK==a)&(m.sS==b)&(m.sV==c)]
    if len(r): rows.append((n,*[round(float(r[k].iloc[0]),2) for k in ['w1_12_transactions','active_customers','value_sum','wom_net']]))
print(pd.DataFrame(rows,columns=['reference','early_tx','active','value','net_WOM']).to_string(index=False))
# ternary figure
fig,ax=plt.subplots(2,2,figsize=(10,9)); V3=np.array([[0,0],[1,0],[.5,np.sqrt(3)/2]])  # K, S, V
for a,(c,lab) in zip(ax.ravel(),list(OUT.items())[:4]):
    xy=np.array([[r.sK,r.sS,r.sV]@V3 for r in m.itertuples()]); sc=a.scatter(xy[:,0],xy[:,1],c=m[c],s=330,cmap='viridis',marker='h')
    a.plot(*zip(*np.vstack([V3,V3[0]])),'k-',lw=.8); b=m[c].idxmax(); a.scatter(*xy[list(m.index).index(b)],marker='*',s=260,c='red')
    for n,(x,y) in zip(['K','S','V'],V3): a.text(x+(-.06 if n=='K' else .02 if n=='S' else 0),y-.06 if n!='V' else y+.03,n,fontsize=12,weight='bold')
    a.set_title(lab,fontsize=10); a.axis('off'); plt.colorbar(sc,ax=a,fraction=.04)
fig.suptitle(f'Isocost allocations of a fixed capability budget (mean of {nb} paired blocks; star = best)',fontsize=11); plt.tight_layout(); plt.savefig('tables/isocost_ternary.png',dpi=130)
