"""Dose-response tables on TRAIN: absolute pair-neutral bins (same cut points for all pairs), per pair and pooled."""
import warnings; warnings.filterwarnings("ignore")
import sys
from common import *
pd.set_option("display.width",250)
def be(s):
    w=s[s>0].mean(); l=-s[s<=0].mean()
    return l/(w+l) if len(s[s>0]) and len(s[s<=0]) else np.nan
def table(t,f,nb=5,cuts=None):
    x=t[f]
    if cuts is None:
        cuts=np.unique(np.round(x.quantile(np.linspace(0,1,nb+1)).values,3)); cuts[0]-=1e-9
    b=pd.cut(x,cuts)
    g=t.groupby(b,observed=True)
    out=pd.DataFrame({"n":g.R.size(),"win":g.win.mean()*100,"BE":g.R.apply(be)*100,"R":g.R.mean()})
    pp=t.pivot_table(index=b,columns="pair",values="R",aggfunc="mean",observed=True)[PAIRS]
    out=out.join(pp.rename(columns=lambda c:c[:6]))
    print(f"--- {f}"); print(out.round(3).to_string())
if __name__=="__main__":
    t=load(sys.argv[1])
    for f in sys.argv[2:]:
        table(t,f)
