from analysis import *
import sys
pd.set_option('display.width',250)
def compact(names,outs=('active_customers','value_sum','w1_12_transactions')):
    b=load('base'); res={}
    for c in outs:
        tab=None
        for n in ['base']+names:
            d=b if n=='base' else load(n)
            if n!='base': d=d; blocks=set(d.rep.unique())
            sub=d if n!='base' else b[b.rep.isin(set(load(names[0]).rep.unique()))]
            if n!='base': sub=d[d.rep.isin(set(load(names[0]).rep.unique()))] if False else d
            ct=contrast_table(sub,c,1000).set_index('term')
            col=ct['contrast'].round(2).astype(str)+' ['+ct['ci_lo'].round(1).astype(str)+','+ct['ci_hi'].round(1).astype(str)+']'
            tab=col.to_frame(n) if tab is None else tab.join(col.rename(n))
        print('\n###',c); print(tab.to_string())
if __name__=='__main__': compact(sys.argv[1:])
