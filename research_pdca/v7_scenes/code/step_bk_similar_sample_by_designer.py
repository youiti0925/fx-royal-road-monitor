"""実験。観測専用 / READY通知不可 / 売買未使用。所有者 M707「テンプレートマッチングみたいに」の見本 1 枚。
場面の時刻までの 5 分足 72 本(6 時間)を、線からの距離・値幅(ATR)で割った形にそろえ、売りは上下を裏返して、前の日までの場面から似た順に並べる。
似ている度合い% = 100×(1 − 2つの形のずれ ÷ ふつうの2場面のずれの平均)。100=同じ、0=ふつうの他人。(AI の仮)
場面より後の足は読んでも使わない。勝ち負けは出さない。"""
import glob, sys, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if any(k in f.lower() for k in('ipag','notosanscjk','takao')): fm.fontManager.addfont(f); plt.rcParams['font.family']=fm.FontProperties(fname=f).get_name(); break
D='research_pdca/v7_scenes/tables/'; N=72
I=pd.concat([pd.read_csv(D+f,comment='#',low_memory=False,usecols=['id','time_utc','side','tf','rep_type','rep_line_px']) for f in('items45_halfyear.csv.gz','items45_2y_extra.csv')],ignore_index=True)
L=[]
for x in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')):
    m=pd.read_csv(x,usecols=['DateTime','BidOpen','BidHigh','BidLow','BidClose']);m['t']=pd.to_datetime(m.DateTime,format='%m/%d/%Y %H:%M:%S.%f');L.append(m[m.t<'2024-02-01'])
m=pd.concat(L).drop_duplicates('t').sort_values('t').set_index('t')
B=m.groupby(m.index.floor('5min')).agg(o=('BidOpen','first'),h=('BidHigh','max'),l=('BidLow','min'),c=('BidClose','last'))
p=B.c.shift();tr=np.maximum(B.h,p.fillna(B.h))-np.minimum(B.l,p.fillna(B.l));atr=tr.ewm(alpha=1/14,adjust=False).mean().values
I['t']=pd.to_datetime(I.time_utc);I['s']=np.where(I.side=='買い',1,-1);I['e']=B.index.searchsorted(I.t)-1
I=I[(I.e>=N)&I.rep_line_px.notna()].sort_values('t').reset_index(drop=True)
c=B.c.values;h=B.h.values;l=B.l.values
# 形:終値・上の端・下の端を、線からの距離÷(6時間の平均の値幅)で
def feat(r):
    a=slice(r.e-N+1,r.e+1);u=np.median((h-l)[a]);f=lambda v:r.s*(v[a]-r.rep_line_px)/u
    H,Lo=(f(h),f(l)) if r.s>0 else (f(l),f(h))
    return np.concatenate([f(c),H,Lo])
X=np.array([feat(r) for r in I.itertuples()],dtype=np.float32)
w=np.tile(np.linspace(.5,1.5,N),3)**.5;X=X*w          # 新しい足ほど重く(AI の仮)
rng=np.random.default_rng(20270101)
i1,i2=rng.integers(0,len(X),(2,20000));base=np.sqrt(((X[i1]-X[i2])**2).mean(1)).mean()
q=int(rng.choice(np.where(I.t>=pd.Timestamp('2023-02-01'))[0]))
def near(q):
    d=np.sqrt(((X-X[q])**2).mean(1));sc=100*(1-d/base);ok=(I.t<I.t[q]-pd.Timedelta('24h')).values
    o=np.argsort(-np.where(ok,sc,-1e9));pick=[];last=[]
    for j in o:
        if not ok[j]:break
        if all(abs((I.t[j]-z).total_seconds())>=86400 for z in last):pick.append((j,sc[j]));last.append(I.t[j])
        if len(pick)>=400:break
    return pick
P=near(q);show=P[:4]+[min(P,key=lambda z:abs(z[1]-40))]
def draw(ax,k,head):
    r=I.loc[k];a=range(r.e-N+1,r.e+1)
    for x,j in enumerate(a):
        col='#d9483b' if B.c.iat[j]>=B.o.iat[j] else '#3567c8'
        ax.plot([x,x],[l[j],h[j]],color=col,lw=.8);ax.add_patch(plt.Rectangle((x-.32,min(B.o.iat[j],c[j])),.64,max(abs(c[j]-B.o.iat[j]),1e-4),color=col))
    ax.axhline(r.rep_line_px,color='k',lw=1.3);ax.set_xlim(-1,N+3);ax.set_xticks([0,36,71]);ax.set_xticklabels([(B.index[a[z]]+pd.Timedelta('9h')).strftime('%H:%M') for z in(0,36,71)],fontsize=8);ax.tick_params(axis='y',labelsize=8)
    ax.set_title(f"{head}\n{r.id} {r.side} {(r.t+pd.Timedelta('9h')).strftime('%Y-%m-%d %H:%M')}",fontsize=11,loc='left')
if __name__=='__main__':
    fig,ax=plt.subplots(2,3,figsize=(15,8.6),dpi=100);ax=ax.ravel();draw(ax[0],q,'今の場面')
    for z,(k,sc) in zip(ax[1:],show):draw(z,k,f'似ている度合い {sc:.0f}%' if z is not ax[5] else f'(比べる用)度合いが低い物 {sc:.0f}%')
    fig.suptitle('見本・実験・観測専用・入ってよいではない  「この波形の時」を過去から探す(5分足6時間。黒い線=抜けて戻った線。右端=場面の時刻。後の足は描いていない。勝ち負けはまだ数えていない)',fontsize=11,x=.01,ha='left')
    fig.tight_layout(rect=(0,0,1,.96));import os;o='docs/research/v7_scenes/step_bk';os.makedirs(o,exist_ok=True);fig.savefig(o+'/BK_sample.png')
    print('場面',len(I),'今',I.id[q],'基準のずれ',round(float(base),2),[(I.id[k],round(float(s),1)) for k,s in show])
    day=I.t.dt.floor('D').values.astype('datetime64[D]').astype(int);T=I.t.values
    qs=rng.choice(np.where(I.t>=pd.Timestamp('2023-02-01'))[0],200,replace=False);n=[]
    for z in qs:
        ok=T<T[z]-np.timedelta64(24,'h');sc=100*(1-np.sqrt(((X[ok]-X[z])**2).mean(1))/base);dd=day[ok]
        n.append([len(np.unique(dd[sc>=t])) for t in(80,70,60,50,40)])
    n=np.array(n);print('1つの場面に、24時間以上前の違う日で似た物がいくつあるか 80/70/60/50/40%以上 まん中',np.median(n,0),'0個の割合',(n==0).mean(0).round(2),'30個以上の割合',(n>=30).mean(0).round(2))
