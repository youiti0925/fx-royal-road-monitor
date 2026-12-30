"""AI(設計)の別の計算: 60分足のバンドの環境の割合。勝ち負け・後の値動きは見ない。指標は自分で計算し、生の足だけ作業役の読み込みを使う。"""
import sys; sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/code')
import numpy as np, pandas as pd
from signals import load, bars, START, END
m1=load(); h=bars(m1,pd.Timedelta(hours=1)); c=pd.Series(h.c.values)
sma=c.rolling(21).mean(); sd=c.rolling(21).std(ddof=0)
u2,l2,u3,l3=sma+2*sd,sma-2*sd,sma+3*sd,sma-3*sd; W=4*sd
t=pd.to_datetime(h.t.values); ok=(t>=pd.Timestamp(START))&(t<pd.Timestamp(END))&sd.notna().values
rng=lambda s:(s.rolling(21).max()-s.rolling(21).min())/W
f={n:rng(s) for n,s in dict(u2=u2,l2=l2,u3=u3,l3=l3,ctr=sma).items()}
sq=(f['u2']<=.25)&(f['l2']<=.25)&(f['u3']<=.25)&(f['l3']<=.25)&(f['ctr']<=.1)
slope=(sma-sma.shift(21))/sd; wider=W>W.shift(5)
exu=wider&(slope>=.3); exd=wider&(slope<=-.3)
n=ok.sum(); print('60分足',n,'本  START',START,'END',END)
for name,m in (('スクイーズ(B45)',sq),('上向き拡散(B05)',exu),('下向き拡散(B05)',exd),('どちらでもない',~sq&~exu&~exd)):
    print(name, int((m.values&ok).sum()), '%.1f%%'%(100*(m.values&ok).sum()/n))
for k,s in f.items(): print(k,'21本の動き÷幅 の 10/25/50/75%点', np.round(np.nanpercentile(s.values[ok],[10,25,50,75]),2))
print('幅(4σ)pips 10/50/90%点', np.round(np.nanpercentile(100*W.values[ok],[10,50,90]),1))
for th in (.25,.5,.75,1.0):
    m=(f['u2']<=th)&(f['l2']<=th); print('±2σ の2本とも 動き÷幅 ≤',th,':', '%.1f%%'%(100*(m.values&ok).sum()/n))
