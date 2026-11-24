import numpy as np, pandas as pd, gzip, json, itertools, sys
OUT='out'
BITS={'P1':(0,0,0),'P2':(1,0,0),'P3':(0,1,0),'P4':(0,0,1),'P5':(1,1,0),'P6':(1,0,1),'P7':(0,1,1),'P8':(1,1,1)}
RNG=np.random.default_rng(410001)
def load(name):
    d=pd.read_csv(f'{OUT}/{name}.csv'); return d
def wide(d,col):
    return d.pivot(index='rep',columns='profile',values=col)[list(BITS)]   # blocks x 8
def boot(stat_fn, blocks, B=2000):
    n=blocks.shape[0]; idx=RNG.integers(0,n,(B,n))
    vals=np.array([stat_fn(blocks[i]) for i in idx]); return np.percentile(vals,[2.5,97.5])
def contrasts(W):
    """W: blocks x 8 (profile order P1..P8). Returns contrast values scaled as high-low diffs (x2,x4,x8 of beta)."""
    sgn=np.array([[2*b-1 for b in BITS[p]] for p in BITS])        # 8 x 3
    K,S,V=sgn[:,0],sgn[:,1],sgn[:,2]
    terms={'K':K,'S':S,'V':V,'KxS':K*S,'KxV':K*V,'SxV':S*V,'KxSxV':K*S*V}
    scale={'K':2,'S':2,'V':2,'KxS':4,'KxV':4,'SxV':4,'KxSxV':8}
    def f(Wm):
        m=Wm.mean(0); return {t:scale[t]*float((terms[t]*m).mean()) for t in terms}
    return terms,scale,f
def contrast_table(d,col,B=2000):
    W=wide(d,col).values; terms,scale,f=contrasts(W)
    est=f(W); n=W.shape[0]; idx=RNG.integers(0,n,(B,n))
    bs={t:[] for t in est}
    for i in idx:
        r=f(W[i]); [bs[t].append(r[t]) for t in r]
    # standardized effect: contrast / pooled within-profile SD of the outcome
    sd=float(np.sqrt((W.var(0,ddof=1)).mean()))
    rows=[]
    for t in est:
        lo,hi=np.percentile(bs[t],[2.5,97.5]); rows.append((t,est[t],lo,hi,est[t]/sd if sd>0 else np.nan))
    return pd.DataFrame(rows,columns=['term','contrast','ci_lo','ci_hi','std_effect']).assign(outcome=col)
