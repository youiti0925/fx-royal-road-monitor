"""Scan every pair-neutral feature on TRAIN: within-pair terciles, R(top)-R(bottom) per pair, sign agreement."""
import warnings; warnings.filterwarnings("ignore")
from common import *
pd.set_option("display.width",250,"display.max_rows",400)
def feats(t):
    bad=("post_","cosig_confirm_pairs")
    out=[]
    for c in t.columns:
        if c.startswith(bad) or c.endswith("_pips") or c in ("R","win","ym","level","entry","stop","target","month","gross_pips","risk_pips","side","rr") and False: continue
        if c in ("level","entry","stop","target","R","win","month"): continue
        if t[c].dtype.kind in "fi" and t[c].nunique()>1: out.append(c)
    return out
def scan(m):
    t=load(m).copy(); rows=[]
    t["cosig_net"]=t.cosig_confirm_n-t.cosig_oppose_n
    t["abs_week_gap_atr"]=t.week_gap_atr.abs()
    fl=feats(t)
    for f in fl:
        d={}; rho=[]; mono=0
        for p in PAIRS:
            s=t[t.pair==p]; x=s[f]; ok=x.notna()
            if ok.sum()<60: continue
            if x.nunique()<=4:
                lo=s.R[ok&(x==x.min())]; hi=s.R[ok&(x==x.max())]; mid=None
                if len(lo)<15 or len(hi)<15: continue
                d[p]=hi.mean()-lo.mean()
            else:
                q=pd.qcut(x[ok].rank(method="first"),3,labels=False); g=s.R[ok].groupby(q).mean()
                d[p]=g[2]-g[0]; mono+= int((g[1]-g[0])*(g[2]-g[1])>0)
            rho.append(s.R[ok].rank().corr(x[ok].rank()))
        if len(d)<5: continue
        v=np.array(list(d.values())); pos=(v>0).sum()
        x=t[f]; ok=x.notna()
        rows.append(dict(feat=f,pos=pos,agree=max(pos,5-pos),mean_diff=v.mean(),mono=mono,rho=np.mean(rho),**{p[:6]:round(d[p],3) for p in PAIRS}))
    r=pd.DataFrame(rows).sort_values(["agree","mean_diff"],key=lambda s: s.abs() if s.name=="mean_diff" else s,ascending=False)
    print(m,"features scanned",len(r)); print(r.round(3).to_string(index=False))
import sys; scan(sys.argv[1])
