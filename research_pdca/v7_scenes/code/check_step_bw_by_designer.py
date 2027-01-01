"""実験。観測専用 / READY通知不可 / 売買未使用。BW の「戻しが半分より浅いか」(j5・j5b)の直しを、1 分足から別に作り直して照らす。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(D+f,comment='#',low_memory=False).set_index('id')
F,E,B,V,M=[R(f) for f in('step_bw_fix.csv.gz','step_bj_e2.csv.gz','step_bt_tri.csv.gz','step_bn_events.csv.gz','step_bp_main.csv')]
m,_=load();m=m.sort_values('t');mt=m.t.values.astype('datetime64[ns]');mh,ml,mc=m.BidHigh.values,m.BidLow.values,m.BidClose.values
g=m.set_index('t').resample('5min',label='right',closed='left').agg({'BidHigh':'max','BidLow':'min'}).dropna();e=g.index.values.astype('datetime64[ns]');GH,GL=g.BidHigh.values,g.BidLow.values
N=lambda x:np.datetime64(x,'ns');five=np.timedelta64(5,'m')
def one(buy,T,brk,topend):
    hi,lo=(GH,GL) if buy else(-GL,-GH);a,b=(mh,ml) if buy else(-ml,-mh);c=mc if buy else -mc
    last=np.searchsorted(e,T,'right')-1;ib=np.searchsorted(e,brk,'left');ie=max(min(np.searchsorted(e,topend,'left'),last),min(ib,last))
    p=next((k for k in range(min(ib-1,last-2),2,-1) if lo[k]<min(lo[k-1],lo[k-2]) and lo[k]<=min(lo[k+1],lo[k+2])),None)
    if p is None:return np.nan
    # 1 分足で、谷の足の始まりから topend まで。最初に付いた一番高い分を高値とする
    s0,s1,s2=np.searchsorted(mt,[e[p]-five,e[ie],e[last]])
    k=s0+int(np.argmax(a[s0:s1]));up=a[k]-lo[p];back=a[k]-min([c[k]]+list(b[k+1:s2]))
    return max(back,0)/up if up>0 else np.nan
for src in('主','三角'):
    f=F[F.src==src];r=[]
    for i,q in f.iterrows():
        if src=='主':x=E.loc[i];T,bk,te,buy=N(x.e2_t),N(V.brk_t[i]),N(x.e2_bottom_t)+np.timedelta64(1,'s'),M.side[i]=='買い'
        else:x=B.loc[i];T,bk,buy=N(x.entry_t),N(x.brk_t),x.side=='買い';te=bk
        r.append((one(buy,T,bk,te),one(buy,T,bk,bk)))
    r=pd.DataFrame(r,index=f.index,columns=['j5','j5b'])
    for c in r:
        ok=f[c+'_same']=='○';d=(r[c]-f[c+'_fix']).abs()>.0051;k=(r[c]<.5)!=(f[c+'_fix']<.5)
        print(src,c,'行',len(f),'比が違う',int((d&ok).sum()),'○×が違う',int((k&ok).sum()),'未確認の行',int((~ok).sum()),'そのうち私と係の直しが同じ',int((~d&~ok).sum()),list(r.index[d&ok][:5]))
        q=i=None
        for i in r.index[d&ok][:3]:print('  ',i,round(r[c][i],3),round(f[c+'_fix'][i],3),round(f[c+'_now'][i],3))
