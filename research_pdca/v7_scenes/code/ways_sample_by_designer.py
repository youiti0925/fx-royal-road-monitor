"""実験。観測専用 / READY通知不可 / 売買未使用。M710: 骨組み以外の表し方の見本 1 枚。入る前の足だけ。勝ち負けは見ない。"""
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
f=[x.fname for x in fm.fontManager.ttflist if any(k in x.name for k in ('IPA','Noto Sans CJK','Gothic','Takao'))]; plt.rcParams['font.family']=fm.FontProperties(fname=f[0]).get_name()
D='research_pdca/v7_scenes/tables/'; z=np.load(D+'step_ch_m5.npz'); t=z['end'].astype('datetime64[m]').astype('datetime64[ns]')
p=pd.read_csv(D+'step_cj_points.csv.gz',comment='#',dtype=str,keep_default_na=False).set_index('id')
g=pd.DataFrame({k:z[k] for k in 'ohlc'},index=pd.DatetimeIndex(t)); pc=g.c.shift(); tr=pd.concat([g.h-g.l,(g.h-pc).abs(),(g.l-pc).abs()],axis=1).max(axis=1); atr=tr.ewm(alpha=1/14,adjust=False).mean()
TF={'4時間足':'4h','1時間足':'1h','15分足':'15min','5分足':'5min'}; side={}
for n,r in TF.items():
    c=g.c.resample(r,label='right',closed='right').last().dropna(); side[n]=np.sign(c-c.rolling(20).mean()).reindex(g.index,method='ffill')
fig=plt.figure(figsize=(16,11)); gs=fig.add_gridspec(4,2,height_ratios=[4,1.7,1.5,1.1],hspace=.42,wspace=.12,left=.07,right=.98,top=.89,bottom=.03)
fig.suptitle('同じ「骨組み」(73% 似ている)でも、中身は違う — 骨組み以外の 3 つの表し方',fontsize=21,y=.975); fig.text(.5,.925,'実験・観測専用・入ってよいではない。入る前までの 5 分足。勝ち負けは見ていない',ha='center',fontsize=12,color='#666')
for k,i in enumerate(('X4335','X0313')):
    q=p.loc[i]; ix=lambda s:int(np.searchsorted(t,np.datetime64(s,'ns'))); a,b,c,d=(ix(q[x+'_t']) for x in 'ABCD'); j=np.arange(a-3,d+1); X=g.iloc[j]; n=np.arange(len(j)); col=np.where(X.c>=X.o,'#1a8f3c','#cc2222')
    ax=fig.add_subplot(gs[0,k]); ax.vlines(n,X.l,X.h,color=col,lw=1); ax.vlines(n,X.o,X.c,color=col,lw=7)
    ax.plot([v-j[0] for v in (a,b,c,d)],[float(q[x+'_px']) for x in 'ABCD'],'k-o',lw=2.5,alpha=.75); ax.set_title(f'場面 {"甲" if k==0 else "乙"}({i} 買い)  黒い線=今の骨組み',fontsize=15); ax.set_xlim(-1,len(j)); ax.set_xticks([])
    m=((g.c-g.c.shift(6))/atr).iloc[j]; ax=fig.add_subplot(gs[1,k]); ax.bar(n,m,color=np.where(m>=0,'#1a8f3c','#cc2222')); ax.axhline(0,color='k',lw=.8); ax.set_xlim(-1,len(j)); ax.set_ylim(-9,9); ax.set_xticks([]); ax.set_title('① 勢い:直前 30 分でどれだけ速く動いたか(上=上げ、下=下げ)',fontsize=13)
    S=np.array([side[v].iloc[j].values for v in TF]); ax=fig.add_subplot(gs[2,k]); ax.imshow(S,aspect='auto',cmap=matplotlib.colors.ListedColormap(['#e07070','#dddddd','#6fc088']),vmin=-1,vmax=1,interpolation='nearest'); ax.set_yticks(range(4)); ax.set_yticklabels(list(TF),fontsize=11); ax.set_xticks([]); ax.set_title('② 大きい足から小さい足までの向き(緑=平均線の上、赤=下)',fontsize=13)
    A=float(atr.iloc[c]); hl=g.c.iloc[a:b+1]; h=(a+b)//2; mv=lambda u,v:(g.c.iloc[v]-g.c.iloc[u])/A
    w=lambda x:'横ばい' if abs(x)<1.5 else ('急な' if abs(x)>=4 else 'ゆるい')+('上げ' if x>0 else '下げ')
    s=' → '.join(w(x) for x in (mv(a,h),mv(h,b),mv(b,c),mv(c,d))); ax=fig.add_subplot(gs[3,k]); ax.axis('off'); ax.set_title('③ 言葉にする',fontsize=13); ax.text(.5,.45,s,ha='center',va='center',fontsize=15,bbox=dict(fc='#fff6dd',ec='#c9a227',pad=8)); print(i,s)
fig.savefig('docs/research/v7_scenes/ways/ways_sample.png',dpi=90)
