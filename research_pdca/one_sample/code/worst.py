"""python -B worst.py : the WORST trade of the mechanical build (2022-10-13 21:40 buy, -70 pips) in the same one-picture form. 見本・実験."""
import sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from full import *
import raw; raw.nowu=np.datetime64(pd.Timestamp('2022-10-20 06:00')-JST,'ns')

def ind_strips(fig,full,mask,n,xr,y0,h,lab):
    """MACD and RSI strips under a chart. full = all bars up to now (DataFrame with c), mask = rows shown."""
    c=full.c; mac=c.ewm(span=12,adjust=False).mean()-c.ewm(span=26,adjust=False).mean(); sig=mac.ewm(span=9,adjust=False).mean(); hist=mac-sig
    dl=c.diff(); rsi=100-100/(1+dl.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()/(-dl.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean())
    k=np.arange(n); hh=hist[mask].values
    a1=fig.add_axes([.07,y0+h+.004,.91,h]); a1.bar(k,hh,.8,color=np.where(hh>=0,UP,DN)); a1.plot(k,mac[mask].values,color='#0044dd',lw=2); a1.plot(k,sig[mask].values,color='#f09000',lw=2); a1.axhline(0,color='#555',lw=1)
    a1.set_xlim(-1,xr); a1.set_xticks([]); a1.tick_params(labelsize=15); a1.grid(alpha=.3); a1.axvline(n-.5,color='#d00000',lw=2)
    up=hh[-1]>0; a1.text(n+1,0,f"MACD（{lab}）\n"+("上向き" if up else "下向き"),fontsize=18,va='center',color='#0a6b5a' if up else '#b00000')
    a2=fig.add_axes([.07,y0,.91,h]); rr=rsi[mask].values; a2.plot(k,rr,color='#7a00cc',lw=2.4); a2.axhline(70,color='#d00000',lw=1.5,ls='--'); a2.axhline(30,color='#0044dd',lw=1.5,ls='--'); a2.set_ylim(10,90)
    a2.set_xlim(-1,xr); a2.set_xticks([]); a2.tick_params(labelsize=15); a2.grid(alpha=.3); a2.axvline(n-.5,color='#d00000',lw=2)
    a2.text(n+1,50,f"RSI {rr[-1]:.0f}\n"+("買われすぎ" if rr[-1]>=70 else "売られすぎ" if rr[-1]<=30 else "どちらでもない"),fontsize=18,va='center',color='#7a00cc')
    return hh[-1],rr[-1]
NOW3=pd.Timestamp("2022-10-13 21:40"); M=pd.DataFrame(raw.cut('M5',10**6)); M['t']=pd.to_datetime(M.start)+JST
d=raw.daily(); D=pd.DataFrame(d); D['t']=pd.to_datetime(D.start); D=D[D.t.dt.dayofweek<5].reset_index(drop=True)
H1=pd.DataFrame(raw.cut('H1',10**6)); H1['t']=pd.to_datetime(H1.start)+JST
ENT=float(M[M.t==NOW3].o.iloc[0])+.008; XIT=ENT-.70; B1,B2=146.655,146.659; NK=146.78
fig=plt.figure(figsize=(16,40),dpi=100)
fig.text(.5,.9970,"観測専用 / READY通知不可 / 売買未使用　【一番悪い例・実験】",ha='center',va='top',fontsize=22,color='#a00000',bbox=dict(fc='#fff2f2',ec='#a00000'))
fig.text(.5,.9855,"一番悪い例：ドル円 2022年10月13日 21時40分　買い",ha='center',va='top',fontsize=34)
fig.text(.5,.9715,f"今までの機械で一番大きい負け　入る {ENT:.2f} → 40分後に −70 pips",ha='center',va='top',fontsize=25,bbox=dict(fc='#fff0f0',ec='#a00000'))
# 1 daily
Xd=D[(D.t>='2022-07-25')&(D.t<NOW3.normalize())].reset_index(drop=True); n=len(Xd)
title(fig,.948,"① 日足：上げの一番上。介入があった値段より上","7月25日〜10月12日")
ax=fig.add_axes([.07,.805,.91,.125]); cd2(ax,Xd); tk(ax,Xd.t,8); sma(ax,Xd.c.values,20,'#f09000','平均線 20日'); ax.legend(loc='upper left',fontsize=20)
iv=int(Xd.index[Xd.t=='2022-09-22'][0]); ring(ax,iv,145.90,'#d00000',30)
ax.plot([iv-3,n+8],[145.90,145.90],color='#d00000',lw=3,ls='--',zorder=7)
ax.annotate("9/22 政府の介入\n145.90 → 140.34（1日で 5.5円 下げ）",(iv,144.2),xytext=(iv-26,147.9),fontsize=20,color='#d00000',arrowprops=dict(arrowstyle='->',lw=3,color='#d00000'),bbox=dict(fc='white',ec='#d00000',pad=3),zorder=12)
ax.plot(n+.6,ENT,'^',ms=24,color='#0044dd',zorder=12); ax.text(n+2,ENT+.9,f"買った所 {ENT:.2f}\n（介入の値段の上・\n　上げの一番上）",fontsize=20,color='#0044dd',va='center')
ax.set_xlim(-1,n+18); ax.set_ylim(130.0,150.5); now(ax,n)
Fd=D[D.t<NOW3.normalize()].reset_index(drop=True); md_=(Fd.t>='2022-07-25'); print('daily macd hist, rsi',ind_strips(fig,Fd,md_,n,n+18,.738,.027,'日足'))
# 2 M5
Xm=M[(M.t>='2022-10-13 19:00')&(M.t<='2022-10-13 23:55')].reset_index(drop=True); n=len(Xm); ie=int(Xm.index[Xm.t==NOW3][0])
title(fig,.716,"② 5分足：発表の急騰を「首の線を越えた」と数えて買った","10月13日 19時〜24時（赤い線の右が、その後）")
ax=fig.add_axes([.07,.435,.91,.262]); cd2(ax,Xm,.7); ix=[i for i in range(n) if Xm.t[i].minute==0]; ax.set_xticks(ix,[f"{Xm.t[i].hour}時" for i in ix])
ic=int(Xm.index[Xm.t=='2022-10-13 21:30'][0]); ax.axvspan(ic-12.5,ic+11.5,color='#ffd000',alpha=.22,zorder=1); ax.axvline(ic-.5,color='#b08000',lw=3,zorder=6)
ax.text(ic-.5,147.86,"21:30 米国の物価の発表",fontsize=22,color='#806000',ha='center',bbox=dict(fc='#fff8d0',ec='#b08000',pad=4),zorder=12)
ax.text(ic-12,146.28,"黄色＝発表の前後 60分（資料：入らない）",fontsize=20,color='#806000',ha='left',va='center',zorder=12)
b1=int(Xm.index[Xm.t=='2022-10-13 20:50'][0]); b2=int(Xm.index[Xm.t=='2022-10-13 21:20'][0])
for i,y in [(b1,B1),(b2,B2)]: ring(ax,i,y,'#0044dd',24)
ax.annotate("機械が「二つの底」と見た所\n（高さ 7 pips。ただの小動き）",(b1,B1),xytext=(1,147.25),fontsize=20,color='#0044dd',arrowprops=dict(arrowstyle='->',lw=3,color='#0044dd'),bbox=dict(fc='white',ec='#0044dd',pad=3),zorder=12)
ax.plot([b1-4,ic+2],[NK,NK],color='#d07000',lw=3.5,zorder=7); T(ax,b1-5,NK+.07,f"首の線 {NK:.2f}",'#d07000',ha='right',fs=20)
ax.plot(ie,ENT,'^',ms=24,color='#0044dd',zorder=12); T(ax,ie+1.5,ENT-.16,f"買った {ENT:.2f}",'#0044dd',fs=21)
ix_=next(i for i in range(ie+1,n) if Xm.l[i]<=XIT); ax.plot(ix_,XIT,'v',ms=26,color='#d00000',zorder=12)
ax.annotate(f"5分で 1.2円 急落\n損切り {XIT:.2f}\n（−70 pips）",(ix_,XIT),xytext=(ix_+3,146.42),fontsize=21,color='#d00000',arrowprops=dict(arrowstyle='->',lw=3,color='#d00000'),bbox=dict(fc='white',ec='#d00000',pad=3),zorder=12)
ax.axvline(ie-.5,color='#d00000',lw=2); ax.text(ie-.5,1.004,"今",transform=ax.get_xaxis_transform(),ha='center',va='bottom',fontsize=26,color='#d00000')
ax.set_xlim(-1,n+1); ax.set_ylim(146.15,148.0)
print("exit bar",Xm.t[ix_],"low",Xm.l[ix_],"entry",ENT,"stop",XIT)
# 3 verdict
fig.text(.05,.400,"③ 条件ごとの結果（この場面）",fontsize=34,va='bottom',color='#0b2a6b')
L=[("王道の 3 つの根拠",[("×","半分戻し：来ていない（9% だけ。一番上）"),("×","下の足の形：形になっていない（7 pips）"),("×","古い天井が床になる所：ない"),("×","そろったのは 0 → 見送りの形")]),
("向き",[("○","日足：上向き"),("○","4時間足：上向き"),("？","週足：データ不足で見ていない")]),
("形",[("×","二つの底：小さすぎる"),("×","三尊・逆三尊：ない"),("×","三角（収束）：ない")]),
("入る・降りる",[("×","越えたのは発表の急騰（1本で 60 pips）"),("×","戻って止まるのを待っていない"),("×","利確の場所を決めていなかった"),("×","損切りが遠い（70 pips）")]),
("ファンダ・時刻",[("×","発表の 10 分後に買った（資料：前後 60分は入らない）"),("×","介入があった値段（145.90）より上で買い"),("？","指標の表：手元にない（発表の時刻は私の記憶）"),("×","MSA・周期：見ていない")]),
("テクニカル（助け）",[("×","日足の MACD：勢いが落ちている（下向き）"),("×","日足の RSI：買われすぎ（一番上で買い）")])]
G={'○':'#008a00','×':'#d00000','△':'#c07000','？':'#666666'}
for ci,col in enumerate([L[:3],L[3:]]):
    x=.05+.44*ci; y=.388
    for hd,items in col:
        fig.text(x,y,hd,fontsize=25,va='top',bbox=dict(fc='#e8eef8',ec='none',pad=4)); y-=.0115
        for m_,tx in items: fig.text(x+.008,y,m_,fontsize=25,va='top',color=G[m_]); fig.text(x+.042,y,tx,fontsize=20,va='top'); y-=.0080
        y-=.004
    print("y",y)
cnt={k:sum(1 for _,it in L for m_,_ in it if m_==k) for k in G}; print(cnt)
fig.text(.5,.218,f"○ ある {cnt['○']}　　× ない {cnt['×']}　　△ 半分 {cnt['△']}　　？ 確かめていない {cnt['？']}",ha='center',fontsize=27,bbox=dict(fc='#fffbe0',ec='#999'))
fig.text(.5,.196,"資料に「するな」と書いてある事を 2 つしている（発表の前後・介入の値段）。\n今までの機械は、発表の時刻も介入も見ていなかった。",ha='center',va='top',fontsize=24,bbox=dict(fc='#fff0f0',ec='#a00000',pad=8))
fig.savefig(OUT/"worst_full.png",bbox_inches=matplotlib.transforms.Bbox([[0,6.6],[16,40]])); plt.close(fig)
