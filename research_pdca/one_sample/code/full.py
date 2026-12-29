"""python -B full.py : the one sample drawn in full (daily / H4 / H1+MACD+RSI / after / verdict) in ONE picture. 見本・実験."""
import sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from one import *
from matplotlib.patches import Rectangle
UP,DN='#1a9b8a','#e04848'
def cd2(ax,X,w=.72):
    o,h,l,c=(X[k].values for k in 'ohlc'); k=np.arange(len(o)); up=c>=o
    ax.vlines(k[up],l[up],h[up],color=UP,lw=1.6,zorder=3); ax.vlines(k[~up],l[~up],h[~up],color=DN,lw=1.6,zorder=3)
    ax.bar(k[up],np.maximum(c-o,.012)[up],w,o[up],color=UP,zorder=4); ax.bar(k[~up],np.maximum(o-c,.012)[~up],w,c[~up],color=DN,zorder=4)
    ax.grid(alpha=.3); ax.tick_params(labelsize=21); ax.set_facecolor('#fbfbfd')
def tk(ax,T,st): ix=list(range(0,len(T),st)); ax.set_xticks(ix,[f"{T.iloc[i].month}/{T.iloc[i].day}" for i in ix])
def T(ax,x,y,s,c,ha='left',va='center',fs=21,box=True):
    ax.text(x,y,s,color=c,fontsize=fs,ha=ha,va=va,zorder=12,bbox=dict(fc='white',ec=c if box else 'none',alpha=.92,pad=3,lw=1.2) if box else None)
def ring(ax,x,y,c,ms=30): ax.plot(x,y,'o',ms=ms,mfc='none',mec=c,mew=3.5,zorder=11)
def now(ax,n):
    ax.axvline(n-.5,color='#d00000',lw=2,zorder=9); ax.text(n-.5,1.004,"今",transform=ax.get_xaxis_transform(),ha='center',va='bottom',fontsize=26,color='#d00000')
def title(fig,y,s,sub): fig.text(.05,y,s,fontsize=34,va='bottom',color='#0b2a6b'); fig.text(.05,y-.004,sub,fontsize=22,va='top',color='#333')
def sma(ax,c,p,col,lbl):
    m=pd.Series(c).rolling(p).mean().values; ax.plot(np.arange(len(c)),m,color=col,lw=2.6,zorder=5,label=lbl); return m
fig=plt.figure(figsize=(16,52),dpi=100)
fig.text(.5,.9975,"観測専用 / READY通知不可 / 売買未使用　【見本・実験】",ha='center',va='top',fontsize=22,color='#a00000',bbox=dict(fc='#fff2f2',ec='#a00000'))
fig.text(.5,.9885,"ドル円 2022年5月31日 朝9時　買い",ha='center',va='top',fontsize=38)
fig.text(.5,.9775,f"入る {ENTRY:.2f}　損切り {STOP:.2f}（−{(ENTRY-STOP)*100:.0f} pips）　利確① {T1:.2f}（+{(T1-ENTRY)*100:.0f}）　利確② {T2:.2f}（+{(T2-ENTRY)*100:.0f}）",ha='center',va='top',fontsize=25,color='#111',bbox=dict(fc='#eef6ff',ec='#0b2a6b'))
# ---------- 1 daily
Xd=D[D.t<NOWJ.normalize()].reset_index(drop=True); n=len(Xd)
title(fig,.9585,"① 日足：大きい流れは上。上げの半分まで戻して止まった","2月11日〜5月30日")
ax=fig.add_axes([.07,.795,.91,.150]); cd2(ax,Xd); tk(ax,Xd.t,10)
sma(ax,Xd.c.values,20,'#f09000','平均線 20日'); sma(ax,Xd.c.values,50,'#8a4fd0','平均線 50日'); ax.legend(loc='upper left',fontsize=20,framealpha=.95)
a=int(Xd.index[Xd.t==D.t[lo_row]][0]); b=int(Xd.index[Xd.t==D.t[hi_row]][0])
ax.add_patch(FancyArrowPatch((a,LO),(b,HI),arrowstyle='-|>',mutation_scale=40,lw=5,color='#0044dd',zorder=8,alpha=.85))
T(ax,a-1,LO-.9,f"波の始まり {LO:.2f}（3/31）",'#0044dd',ha='center'); T(ax,b,HI+.9,f"波の頂点 {HI:.2f}（5/9）",'#0044dd',ha='center')
for r,nm in [(.382,'38.2%'),(.5,'50%（半分）'),(.618,'61.8%'),(.786,'78.6%')]:
    y=HI-(HI-LO)*r; ax.plot([b,n+16],[y,y],color='#b06000',lw=2,ls='--',zorder=6); ax.text(n+16.3,y,f"{nm} {y:.2f}",fontsize=19,color='#8a4a00',va='center')
ax.axhspan(F618,F50,xmin=(b+1)/(n+34),color='#ffb000',alpha=.35,zorder=1)
i1=int(Xd.index[Xd.t=='2022-04-13'][0]); i2=int(Xd.index[Xd.t=='2022-04-15'][0]); ring(ax,i1,Xd.h[i1],'#008a00',24); ring(ax,i2,Xd.h[i2],'#008a00',24)
ax.plot([i1-2,n+1],[126.32,126.32],color='#008a00',lw=3.5,zorder=7); T(ax,i1-3,126.32,"4月の天井\n126.3〜126.7",'#008a00',ha='right',fs=19)
ib=int(Xd.l[b:].idxmin()); ring(ax,ib,Xd.l[ib],'#d00000',30); T(ax,ib-1,Xd.l[ib]-1.5,f"底 {Xd.l[ib]:.2f}（5/24）\n半分戻しの 4 pips 手前\n＝4月の天井が床になった",'#d00000',ha='center',fs=19)
ax.set_xlim(-1,n+33); ax.set_ylim(113.6,133.4); now(ax,n)
# ---------- 2 H4
X4=H4[(H4.t>='2022-05-04')&(H4.t+pd.Timedelta('4h')<=NOWJ)].reset_index(drop=True); n=len(X4)
title(fig,.772,"② 4時間足：下げの斜め線を、実体で上に抜けた","5月4日〜5月31日 朝")
ax=fig.add_axes([.07,.615,.91,.145]); cd2(ax,X4); tk(ax,X4.t,18)
p1=int(X4[(X4.t>='2022-05-09')&(X4.t<'2022-05-10')].h.idxmax()); p2=int(X4[(X4.t>='2022-05-17')&(X4.t<'2022-05-18')].h.idxmax()); sl=(X4.h[p2]-X4.h[p1])/(p2-p1)
line=lambda i: X4.h[p1]+sl*(i-p1); xs=np.array([p1,n+2]); ax.plot(xs,line(xs),color='#7a00cc',lw=4,zorder=8)
touch=[i for i in range(p1,n) if abs(X4.h[i]-line(i))<=.06 and X4.c[i]<=line(i)+.02]; tg=[touch[0]]
for i in touch[1:]:
    if i-tg[-1]>6: tg.append(i)
for j,i in enumerate(tg,1): ring(ax,i,X4.h[i],'#7a00cc',26); ax.text(i,X4.h[i]+.28,f"当たり{j}",fontsize=19,color='#7a00cc',ha='center')
print("trendline touches",[(str(X4.t[i]),round(X4.h[i],2)) for i in tg])
cross=next(i for i in range(p2+1,n) if X4.c[i]>line(i)); ring(ax,cross,X4.c[cross],'#d00000',34)
ax.annotate("実体で\n上に抜けた",(cross,X4.c[cross]),xytext=(cross-22,128.9),fontsize=21,color='#d00000',arrowprops=dict(arrowstyle='->',lw=3,color='#d00000'),zorder=12,bbox=dict(fc='white',ec='#d00000',pad=3))
T(ax,p2+10,line(p2+10)+.75,f"山と山を結んだ線（当たり {len(tg)} 回）",'#7a00cc')
ax.axhspan(126.3,127.0,color='#00a000',alpha=.16,zorder=1); T(ax,1,126.62,"床の帯 126.3〜127.0（4月の天井と 4/27 の安値）",'#008a00',fs=19)
ax.plot([0,n+2],[T1,T1],color='#008a00',lw=2.5,ls='--'); ax.text(n+2.5,T1,f"利確① {T1:.2f}\n（手前の山）",fontsize=19,color='#008a00',va='center')
ax.text(n+2.5,131.25,f"利確② {T2:.2f}\n（頂点）",fontsize=19,color='#008a00',va='center')
ax.set_xlim(-1,n+24); ax.set_ylim(126.0,131.7); now(ax,n)
# ---------- 3 H1 + MACD + RSI
Hh=H1[H1.t<NOWJ].reset_index(drop=True); c=Hh.c
mac=c.ewm(span=12,adjust=False).mean()-c.ewm(span=26,adjust=False).mean(); sig=mac.ewm(span=9,adjust=False).mean(); hist=mac-sig
dl=c.diff(); rsi=100-100/(1+dl.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()/(-dl.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean())
s20=c.rolling(20).mean(); s75=c.rolling(75).mean()
m=(Hh.t>='2022-05-23 07:00'); X1=Hh[m].reset_index(drop=True); off=Hh.index[m][0]; n=len(X1)
title(fig,.590,"③ 1時間足：入る所と損切り","底 3 回（切り上がり）→ 首の線を越える → 戻って止まる → 陽線 → 入る")
ax=fig.add_axes([.07,.405,.91,.170]); cd2(ax,X1); ax.set_xticks([])
ax.plot(np.arange(n),s20[m].values,color='#f09000',lw=2.6,label='平均線 20本',zorder=5); ax.plot(np.arange(n),s75[m].values,color='#8a4fd0',lw=2.6,label='平均線 75本',zorder=5); ax.legend(loc='upper left',fontsize=19,framealpha=.95)
bots=[]
for (s,e,nm) in [("2022-05-24","2022-05-25 06:00","底①"),("2022-05-26","2022-05-27 02:00","底②"),("2022-05-27 02:00","2022-05-28","底③")]:
    i=int(X1[(X1.t>=s)&(X1.t<e)].l.idxmin()); bots.append(i); ring(ax,i,X1.l[i],'#0044dd',30); ax.text(i,X1.l[i]-.17,f"{nm} {X1.l[i]:.2f}",fontsize=20,color='#0044dd',ha='center',va='center')
ax.plot(bots,[X1.l[i]-.0 for i in bots],color='#0044dd',lw=2,ls=':',zorder=6)
nk=[int(X1[(X1.t>=s)&(X1.t<e)].h.idxmax()) for s,e in [("2022-05-25","2022-05-26"),("2022-05-26","2022-05-27")]]
for i in nk: ring(ax,i,X1.h[i],'#d07000',22)
ax.plot([nk[0]-4,n+1],[NECK,NECK],color='#d07000',lw=4,zorder=7); T(ax,nk[0]-5,NECK,f"首の線 {NECK:.2f}",'#d07000',ha='right')
ibk=int(X1.index[X1.t=="2022-05-30 21:00"][0]); ax.annotate("①越えた\n（実体で 15 pips 上）",(ibk,X1.c[ibk]),xytext=(ibk-46,128.25),fontsize=20,color='#d07000',arrowprops=dict(arrowstyle='->',lw=3,color='#d07000'),zorder=12,bbox=dict(fc='white',ec='#d07000',pad=3))
ir=int(X1[(X1.t>="2022-05-31 00:00")].l.idxmin()); ax.annotate("②戻って止まった\n（7時間）",(ir+2,X1.l[ir]),xytext=(ir-30,126.72),fontsize=20,color='#008a00',arrowprops=dict(arrowstyle='->',lw=3,color='#008a00'),zorder=12,bbox=dict(fc='white',ec='#008a00',pad=3))
ax.annotate("③陽線",(n-1,X1.c[n-1]),xytext=(n-22,128.55),fontsize=20,color='#1a7b6a',arrowprops=dict(arrowstyle='->',lw=3,color='#1a7b6a'),zorder=12,bbox=dict(fc='white',ec='#1a7b6a',pad=3))
ax.add_patch(Rectangle((n-.5,ENTRY),22,128.75-ENTRY,fc='#1a9b8a',alpha=.22,zorder=2)); ax.add_patch(Rectangle((n-.5,STOP),22,ENTRY-STOP,fc='#e04848',alpha=.30,zorder=2))
ax.plot([n-.5,n+21.5],[ENTRY,ENTRY],color='#0044dd',lw=3.5,zorder=8); ax.plot([n-.5,n+21.5],[STOP,STOP],color='#d00000',lw=3.5,zorder=8)
ax.text(n+10.5,ENTRY+.05,f"入る {ENTRY:.2f}",fontsize=21,color='#0044dd',ha='center',va='bottom'); ax.text(n+10.5,STOP-.05,f"損切り {STOP:.2f}\n−{(ENTRY-STOP)*100:.0f} pips",fontsize=21,color='#d00000',ha='center',va='top')
ax.text(n+10.5,128.45,f"利確は上\n① +{(T1-ENTRY)*100:.0f}\n② +{(T2-ENTRY)*100:.0f}",fontsize=20,color='#0a6b5a',ha='center',va='center')
ax.set_xlim(-1,n+23); ax.set_ylim(126.1,128.75); now(ax,n)
axm=fig.add_axes([.07,.360,.91,.040]); hh=hist[m].values; k=np.arange(n)
axm.bar(k,hh,.8,color=np.where(hh>=0,UP,DN)); axm.plot(k,mac[m].values,color='#0044dd',lw=2); axm.plot(k,sig[m].values,color='#f09000',lw=2); axm.axhline(0,color='#555',lw=1)
axm.set_xlim(-1,n+23); axm.set_xticks([]); axm.tick_params(labelsize=16); axm.grid(alpha=.3); axm.axvline(n-.5,color='#d00000',lw=2)
axm.text(n+1,0,"MACD\n上向き" if hh[-1]>0 and mac[m].values[-1]>0 else "MACD",fontsize=19,va='center',color='#0a6b5a')
axr=fig.add_axes([.07,.318,.91,.038]); rr=rsi[m].values; axr.plot(k,rr,color='#7a00cc',lw=2.4); axr.axhline(70,color='#d00000',lw=1.5,ls='--'); axr.axhline(30,color='#0044dd',lw=1.5,ls='--'); axr.set_ylim(10,90)
axr.set_xlim(-1,n+23); tk(axr,X1.t,24); axr.tick_params(labelsize=19); axr.grid(alpha=.3); axr.axvline(n-.5,color='#d00000',lw=2)
axr.text(n+1,50,f"RSI {rr[-1]:.0f}\n(70で買われすぎ)",fontsize=19,va='center',color='#7a00cc')
print("H1 now: close",c.iloc[-1],"sma20",round(s20.iloc[-1],2),"sma75",round(s75.iloc[-1],2),"macd",round(mac.iloc[-1],3),"hist",round(hist.iloc[-1],3),"rsi",round(rsi.iloc[-1],1))
# ---------- 4 after
Xa=H4[(H4.t>='2022-05-23')&(H4.t<'2022-06-09')].reset_index(drop=True); n=len(Xa); ie=int(Xa.index[Xa.t<=NOWJ][-1])+1
title(fig,.292,"④ その後：損切りに触れず、利確 2 つとも届いた","4時間足　5月23日〜6月8日")
ax=fig.add_axes([.07,.158,.91,.122]); cd2(ax,Xa); tk(ax,Xa.t,12)
ax.add_patch(Rectangle((ie-.5,ENTRY),n-ie+1,T2-ENTRY,fc='#1a9b8a',alpha=.16,zorder=1)); ax.add_patch(Rectangle((ie-.5,STOP),n-ie+1,ENTRY-STOP,fc='#e04848',alpha=.30,zorder=1))
for y,cc,s in [(ENTRY,'#0044dd',f"入る {ENTRY:.2f}"),(STOP,'#d00000',f"損切り {STOP:.2f}"),(T1,'#008a00',f"利確① {T1:.2f}"),(T2,'#008a00',f"利確② {T2:.2f}")]:
    ax.plot([ie-.5,n+.5],[y,y],color=cc,lw=3,zorder=7); T(ax,ie-1.5,y+(.25 if cc=='#0044dd' else -.25 if cc=='#d00000' else 0),s,cc,ha='right',fs=20)
ax.axvline(ie-.5,color='#0044dd',lw=2,ls=':')
for tt,y,s in [(hit1,T1,f"6/1 届いた\n+{(T1-ENTRY)*100:.0f} pips（約 {(T1-ENTRY)*100*100/10000:.1f} 万円）"),(hit2,T2,f"6/6 届いた\n+{(T2-ENTRY)*100:.0f} pips（約 {(T2-ENTRY)*100*100/10000:.1f} 万円）")]:
    i=int(Xa.index[Xa.t<=tt][-1]); ax.plot(i,y,'*',ms=44,color='#ffd000',mec='#806000',mew=2,zorder=12); T(ax,i+1.5 if y==T1 else i-1.5,y-.55 if y==T1 else y+.75,s,'#0a6b5a',fs=20,ha='left' if y==T1 else 'right')
lowafter=aft[aft.t<hit2].l.min(); T(ax,ie+1,126.45,f"入った後の一番安い所 {lowafter:.2f}（損切りまで あと {(lowafter-STOP)*100:.0f} pips）",'#d00000',fs=19)
ax.set_xlim(-1,n+1); ax.set_ylim(126.0,134.8)
# ---------- 5 verdict
fig.text(.05,.1375,"⑤ 条件ごとの結果（この場面）",fontsize=34,va='bottom',color='#0b2a6b')
G={'○':'#008a00','×':'#d00000','△':'#c07000','？':'#666666'}
L=[("王道の 3 つの根拠",[("○","半分〜6割戻し（4 pips 手前）"),("○","下の足の反転の形＋首の線越え"),("○","古い天井が床になる所"),("○","3 つそろい＝本命の形")]),
("向き",[("○","日足：大きい波は上げのまま"),("△","日足：小さい波では押し安値 126.94 を\n　実体で 11 pips 割った"),("○","4時間足：下げの線を上抜け"),("？","週足：データ不足で見ていない")]),
("形",[("○","底 3 回（切り上がり）"),("×","三尊・逆三尊：ない"),("×","三角（収束）：ない"),("○","急落直後ではない")]),
("入る・降りる",[("○","首の線に戻って止まり、陽線"),("○","損切り：止まった所の下"),("○","利確：手前の山と頂点"),("○","利確は損切りの 4.5 倍と 8 倍"),("△","2 円先に手前の山（壁）")]),
("テクニカル（助け）",[("○","1時間足の平均線 20・75 より上"),("○","MACD 上向き"),("△",f"RSI {rsi.iloc[-1]:.0f}：買われすぎの手前"),("×","日足の平均線 20 日よりまだ下")]),
("ファンダ・時刻",[("○","介入が心配な値段から遠い"),("？","ファンダ：表で未確認（記憶では円安向き）"),("？","指標の時刻：2022 年の表がない"),("×","MSA・周期：見ていない")])]
cols=[L[:3],L[3:]]
for ci,col in enumerate(cols):
    x=.06+.47*ci; y=.1325
    for hd,items in col:
        fig.text(x,y,hd,fontsize=25,va='top',bbox=dict(fc='#e8eef8',ec='none',pad=4)); y-=.0085
        for mk,tx in items:
            fig.text(x+.008,y,mk,fontsize=25,va='top',color=G[mk]); fig.text(x+.045,y,tx,fontsize=21,va='top'); y-=.0059*(1+tx.count('\n'))
        y-=.003
    print("col end y",y)
cnt={k:sum(1 for _,it in L for mk,_ in it if mk==k) for k in G}
fig.text(.5,.004,f"○ ある {cnt['○']}　　× ない {cnt['×']}　　△ 半分 {cnt['△']}　　？ 確かめていない {cnt['？']}",ha='center',fontsize=27,bbox=dict(fc='#fffbe0',ec='#999'))
fig.savefig(OUT/"one_full.png"); plt.close(fig); print(cnt)
