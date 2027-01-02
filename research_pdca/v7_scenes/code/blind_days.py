"""実験。観測専用 / READY通知不可 / 売買未使用。印の無いチャート(先に目で読むため)。プログラムの読みは使わない。勝ち負けは出さない。
python -B blind_days.py データの場所   日は 2022-09-01〜2023-02-28 の平日を並べ、13番目から26おきに5日(見た目で選ばない)"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(R/'v7_reading/code')]
import test_read, read
m1,c=test_read.load(sys.argv[1]); d=read.prep(c)
J=np.timedelta64(9,'h'); OUT=R.parent/'docs/research/v7_scenes/blind'
days=pd.bdate_range('2022-09-01','2023-02-28')[12::26][:5]
def draw(ax,tf,a,z,step):
    o,h,l,cl=d.arr[tf]; e=d.end[tf]; i=np.flatnonzero((e>a)&(e<=z)); x=np.arange(len(i))
    col=np.where(cl[i]>=o[i],'#0a7d0a','#c00000')
    ax.vlines(x,l[i],h[i],color=col,lw=.8); ax.bar(x,np.maximum(abs(cl[i]-o[i]),.002),bottom=np.minimum(cl[i],o[i]),color=col,width=.7)
    ax.set_xticks(x[::step]); ax.set_xticklabels([pd.Timestamp(t+J).strftime('%m/%d %H:%M') for t in e[i][::step]],fontsize=8,rotation=30); ax.grid(alpha=.25); ax.set_xlim(-1,len(x)+1)
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(14)); ax.tick_params(labelright=True)
for k in days:
    z=np.datetime64(k)+np.timedelta64(21,'h'); a=np.datetime64(k)-np.timedelta64(3,'h')     # 日本時間 6時〜翌6時
    f,ax=plt.subplots(3,1,figsize=(19,20),gridspec_kw=dict(height_ratios=[.8,1,1.5]))
    draw(ax[0],'H4',a-np.timedelta64(40,'D'),z,12); ax[0].set_title(f'{k.date()} USDJPY H4 (JST)')
    b=[t for t in pd.bdate_range(end=k,periods=4)][0]; draw(ax[1],'M15',np.datetime64(b)-np.timedelta64(3,'h'),z,16); ax[1].set_title('M15 4 days')
    draw(ax[2],'M5',a,z,12); ax[2].set_title('M5 the day')
    f.tight_layout(); f.savefig(OUT/f'{k.date()}.png',dpi=75); plt.close(f); print(k.date())
