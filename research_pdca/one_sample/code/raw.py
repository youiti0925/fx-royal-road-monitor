import sys; sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'wave_pick/code'))
from pics import *
B=load_bars(("H4","H1"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'zone_year2/check')); import own
_m=own.load(); _m=_m[(_m.t>=pd.Timestamp("2022-02-11"))&(_m.t<pd.Timestamp("2024-02-01"))]
_g=_m.set_index('t').resample('5min',label='left',closed='left').agg({'BidOpen':'first','BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna()
B['M5']={'o':_g.BidOpen.values,'h':_g.BidHigh.values,'l':_g.BidLow.values,'c':_g.BidClose.values,'start':_g.index.values,'end':(_g.index+pd.Timedelta('5min')).values}
NOW=pd.Timestamp(sys.argv[1]); nowu=np.datetime64(NOW-JST,'ns')
def cut(tf,n):
    b=B[tf]; j=int(np.searchsorted(b['end'],nowu,side='right')); a=max(0,j-n)
    return {k:np.asarray(b[k][a:j]) for k in ('o','h','l','c','start')}
def daily():
    b=B['H1']; j=int(np.searchsorted(b['end'],nowu,side='right'))
    d=pd.DataFrame({k:b[k][:j] for k in 'ohlc'},index=pd.DatetimeIndex(b['start'][:j])+JST-pd.Timedelta('7h'))
    g=d.groupby(d.index.date).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'))
    return {'o':g.o.values,'h':g.h.values,'l':g.l.values,'c':g.c.values,'start':pd.DatetimeIndex(g.index).values}
def candles(ax,d):
    o,h,l,c=d['o'],d['h'],d['l'],d['c']; k=np.arange(len(o)); up=c>=o
    ax.vlines(k,l,h,color='#444',lw=.8); ax.bar(k[up],np.maximum(c-o,.005)[up],.7,o[up],color='white',edgecolor='#333',lw=.6)
    ax.bar(k[~up],(o-c)[~up],.7,c[~up],color='#444',edgecolor='#333',lw=.6); ax.grid(alpha=.3)
if __name__=='__main__':
    fig,axs=plt.subplots(4,1,figsize=(16,26),dpi=70)
    for ax,(nm,d) in zip(axs,[('D',daily()),('H4',cut('H4',150)),('H1',cut('H1',170)),('M5',cut('M5',int(sys.argv[3]) if len(sys.argv)>3 else 150))]):
        candles(ax,d); T=pd.DatetimeIndex(d['start'])+(JST if nm!='D' else pd.Timedelta(0))
        st=max(1,len(T)//12); ax.set_xticks(range(0,len(T),st),[f"{t.month}/{t.day} {t.hour}" for t in T[::st]]); ax.set_title(nm)
        ax.yaxis.set_major_locator(plt.MaxNLocator(14))
    fig.tight_layout(); fig.savefig(sys.argv[2])
