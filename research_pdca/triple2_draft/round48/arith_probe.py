"""点検役: report.py・arith.py を作り物の足だけで試す。本物の値段は読まない(読もうとしたら止まる)。"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/"research_pdca/small_wave/code"),str(ROOT/"scripts")]
import numpy as np, pandas as pd, arith, report, data
def no(*a,**k): raise SystemExit("real data")
data._read=data.load_bars=no
def B(bid,sp=0.01,t0="2000-01-03T00:00",gap=None):
    o,h,l=(np.array([r[k] for r in bid],float) for k in range(3))
    t=np.datetime64(t0,'ns')+np.arange(len(bid))*np.timedelta64(60,'s')
    s=np.broadcast_to(np.array(sp,float),(len(bid),))
    return dict(t=t,bo=o,bh=h,bl=l,ao=o+s,ah=h+s,al=l+s)
D="2000-01-03 00:01:00"
def show(name,exp,got): print(f"{name}\n   期待 {exp}\n   実際 {got}")
f=(100,100,100)
R=lambda b,side,e,s,t,sp=.01,x=0.:(lambda r:(r[0],None if r[2] is None else round(r[2],4)))(arith.resolve(b,side,D,e,s,t,sp,x))
show("1 買い利確(差1pip)",("win",1.99),R(B([f,(100,102.1,99.9)]),"long",100,99,102))
show("2 買い損切り",("loss",-1.01),R(B([f,(100,100.1,98.9)]),"long",100,99,102))
show("3 売り利確: bid安値=98.00はask98.01で未達",("open",None),R(B([f,(100,100,98.0)]),"short",100,101,98))
show("4 売り利確: ask 98.00",("win",2.0),R(B([f,(100,100,97.99)]),"short",100,101,98))
show("5 売り損切り: bid高値100.99=ask101.00",("loss",-1.0),R(B([f,(100,100.99,99.9)]),"short",100,101,98))
show("6 同じ足で両方 買い/売り",("loss","loss"),(R(B([f,(100,102.5,98.5)]),"long",100,99,102)[0],R(B([f,(100,101.5,97.5)]),"short",100,101,98)[0]))
show("7 買い 始値が損切りの下 97.5",("loss",-2.51),R(B([f,(97.5,97.6,97.4)]),"long",100,99,102))
show("8 売り 始値(ask)が損切りの上 102.51",("loss",-2.51),R(B([f,(102.5,102.6,102.4)]),"short",100,101,98))
show("9 買い 始値が利確の上 103 (利確の値段で数える=控えめ)",("win",1.99),R(B([f,(103,103.1,102.9)]),"long",100,99,102))
show("10 始値が利確の先、同じ足で損切りも(先に利確が正しい)",("win",1.99),R(B([f,(102.5,102.6,98.5)]),"long",100,99,102))
show("11 +1pip 買い",("win",1.98),R(B([f,(100,102.1,99.9)]),"long",100,99,102,.01,.01))
show("12 +1pip 売り",("loss",-1.01),R(B([f,(100,101.5,99.9)]),"short",100,101,98,.01,.01))
show("13 判断が最後の足の後",("open",None),(lambda r:(r[0],None))(arith.resolve(B([f]),"long",D,100,99,102,.01,0)))
show("14 週末の飛び: 判断100、次の始値101.9で入れるはずの値段は101.9(利確102)。実際は100で入った事にする","得は約0.1/2.9幅",R(B([f,(101.9,102.1,101.8)]),"long",100,99,102))
show("15 費用の方が大きい利確でも勝ちと数える(利確2pips 差3pips)","損なので勝ちに入れない",R(B([f,(100,100.03,100)],.03),"long",100,99.99,100.02,.03))
# 分岐の平均
def tr(rr,win): return dict(result="win" if win else "loss",be=1/(1+rr),r=rr if win else -1.0)
t=pd.DataFrame([tr(2,k<5) for k in range(10)]+[tr(18,False) for k in range(10)])
w=t.r[t.r>0].mean(); l=-t.r[t.r<0].mean()
show("16 幅が混ざる時の分岐(RR2:10回中5勝, RR18:10回中0勝)",f"勝率25.0% 正しい分岐 {100*l/(l+w):.1f}% 平均 {t.r.mean():.2f}",report.line("x",t))
t=pd.DataFrame([tr(2,False) for k in range(10)]+[tr(18,k<2) for k in range(10)])
w=t.r[t.r>0].mean(); l=-t.r[t.r<0].mean()
show("17 逆向き(RR2:0勝, RR18:2勝)",f"勝率10.0% 正しい分岐 {100*l/(l+w):.1f}% 平均 {t.r.mean():.2f}",report.line("x",t))
# 持っている間
T=lambda s:np.datetime64(s)
show("18 出た足10:05(中で出た)、次の入り10:05:00",[True,False],arith.one_at_a_time([T("2000-01-03T10:00"),T("2000-01-03T10:05")],[T("2000-01-03T10:05"),None]))
# settle->line: 時系列と未決着
q=B([f]*3+[(100,102.5,99.9)]*3+[f]*5)
rows=[dict(side="long",time=x,entry=100.,stop=99.,wave_end=102.,spread_pips=1.) for x in ("2000-01-03 00:01:00","2000-01-03 00:02:00","2000-01-03 00:04:00","2000-01-03 00:08:00")]
t=report.settle(q,rows,0.); s=t.sort_values("time")
keep=arith.one_at_a_time(pd.to_datetime(s.time).values,[None if pd.isna(x) else x for x in s.exit_time])
show("19 重なり: 1番は00:03で出る→2番は数えない、3・4番は数える",[True,False,True,True],keep); print("  ",report.line("全部",t))
print("   未決着だけの表:",report.line("open",t[t.result=='open']))
# 幅: 重なる取引
rng=np.random.default_rng(0); hit=0;N=2000
for _ in range(N):
    w=np.repeat(rng.random(30)<.15,5); lo,hi=arith.wilson(int(w.sum()),150); hit+=lo<=.15<=hi
show("20 30の波に5回ずつ同じ結果(150回)。95%の幅が真の15%を含む割合","95%",f"{100*hit/N:.0f}%")
hit=0
for _ in range(N):
    w=rng.random(150)<.15; lo,hi=arith.wilson(int(w.sum()),150); hit+=lo<=.15<=hi
show("   独立150回なら","95%",f"{100*hit/N:.0f}%")
print("wilson(7,10)=",[round(x,4) for x in arith.wilson(7,10)],"正 0.3968,0.8922")
# 1回の大勝ち
t=pd.DataFrame([tr(5,False) for _ in range(59)]+[tr(125,True)])
show("21 59敗のあと比125の1勝だけ","偶然の1回。『平均プラス』だけでは合格にできない",report.line("x",t))
# 偶然の入りとの比べ: 本物は波ごとに同じ結果、偶然は1回ずつ別々 → 力が無くても「本物が上」と出る割合
rng=np.random.default_rng(1); bad=0; N=1000
for _ in range(N):
    w=np.repeat(rng.random(30)<.15,5).mean(); c=rng.binomial(150,.15,200)/150
    bad+=(c>=w).mean()<=.05
show("22 力の無い本物が、偶然の200組の上位5%に入る割合(30の波×5回)","約5%",f"{100*bad/N:.0f}%")
