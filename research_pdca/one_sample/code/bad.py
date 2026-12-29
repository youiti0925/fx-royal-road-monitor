"""python -B bad.py : a BAD example in the same one-picture form: the mechanical build bought here (2022-07-06 09:15, -18.6 pips). 見本・実験."""
import sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from full import *
import raw; raw.nowu=np.datetime64(pd.Timestamp('2022-07-13 06:00')-JST,'ns')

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
NOW2=pd.Timestamp("2022-07-06 09:15"); M=pd.DataFrame(raw.cut('M5',10**6))
d=raw.daily(); D=pd.DataFrame(d); D['t']=pd.to_datetime(D.start); D=D[D.t.dt.dayofweek<5].reset_index(drop=True)
H4=pd.DataFrame(raw.cut('H4',10**6)); H4['t']=pd.to_datetime(H4.start)+JST
H1=pd.DataFrame(raw.cut('H1',10**6)); H1['t']=pd.to_datetime(H1.start)+JST; M['t']=pd.to_datetime(M.start)+JST
ENT=float(M[M.t==NOW2].o.iloc[0])+.008; B1,B2=135.424,135.431; NK=135.584; XIT=ENT-.186
RLO,RHI=134.27,137.00; WLO,WHI=134.74,136.36; DLO,DHI=126.36,137.00
z50,z618=WHI-(WHI-WLO)*.5,WHI-(WHI-WLO)*.618
fig=plt.figure(figsize=(16,50),dpi=100)
fig.text(.5,.9975,"観測専用 / READY通知不可 / 売買未使用　【悪い例・実験】",ha='center',va='top',fontsize=22,color='#a00000',bbox=dict(fc='#fff2f2',ec='#a00000'))
fig.text(.5,.9882,"悪い例：ドル円 2022年7月6日 9時15分　買い",ha='center',va='top',fontsize=36)
fig.text(.5,.9772,f"今までの機械はここで買った　入る {ENT:.2f} → 1時間後に −19 pips で降りた",ha='center',va='top',fontsize=25,bbox=dict(fc='#fff0f0',ec='#a00000'))
# 1 daily
Xd=D[D.t<NOW2.normalize()].reset_index(drop=True); n=len(Xd)
title(fig,.958,"① 日足：上向きだが、ほとんど戻していない（高い所のまま）","2月11日〜7月5日")
ax=fig.add_axes([.07,.800,.91,.145]); cd2(ax,Xd); tk(ax,Xd.t,12); sma(ax,Xd.c.values,20,'#f09000','平均線 20日'); ax.legend(loc='upper left',fontsize=20)
a=int(Xd.l[Xd.t>='2022-05-20'].idxmin()); b=int(Xd.h.idxmax())
ax.add_patch(FancyArrowPatch((a,DLO),(b,DHI),arrowstyle='-|>',mutation_scale=40,lw=5,color='#0044dd',zorder=8,alpha=.85))
for r,nm in [(.382,'38.2%'),(.5,'50%（半分）'),(.618,'61.8%')]:
    y=DHI-(DHI-DLO)*r; ax.plot([b-6,n+10],[y,y],color='#b06000',lw=2,ls='--'); ax.text(n+10.3,y,f"{nm} {y:.2f}",fontsize=19,color='#8a4a00',va='center')
ax.axhspan(DHI-(DHI-DLO)*.618,DHI-(DHI-DLO)*.5,xmin=(b-5)/(n+30),color='#ffb000',alpha=.35)
ring(ax,n-1,135.7,'#d00000',30); pct=(DHI-ENT)/(DHI-DLO)*100
ax.annotate(f"今 135.70\n上げの {pct:.0f}% しか\n戻していない",(n-1,135.7),xytext=(n+4,138.6),fontsize=20,color='#d00000',arrowprops=dict(arrowstyle='->',lw=3,color='#d00000'),bbox=dict(fc='white',ec='#d00000',pad=3),zorder=12)
ax.set_xlim(-1,n+29); ax.set_ylim(113.6,141.5); now(ax,n)
# 2 H4
X4=H4[(H4.t>='2022-06-13')&(H4.t+pd.Timedelta('4h')<=NOW2)].reset_index(drop=True); n=len(X4)
title(fig,.778,"② 4時間足：2週間 横ばい。その真ん中で買っている","6月13日〜7月6日 朝")
ax=fig.add_axes([.07,.676,.91,.090]); cd2(ax,X4); tk(ax,X4.t,18)
r0=int(X4.index[X4.t>='2022-06-21 18:00'][0]); ax.add_patch(Rectangle((r0,RLO),n+1-r0,RHI-RLO,fc='#888',alpha=.13,ec='#555',lw=2.5,ls='--',zorder=1))
T(ax,r0+1,RHI+.22,f"横ばいの上の端 {RHI:.2f}",'#555',fs=20); T(ax,r0+1,RLO-.22,f"横ばいの下の端 {RLO:.2f}",'#555',fs=20)
hs=[int(X4[(X4.t>=s)&(X4.t<e)].h.idxmax()) for s,e in [("2022-06-29","2022-06-30"),("2022-07-05","2022-07-06")]]
ax.plot(hs,[X4.h[i]+.06 for i in hs],color='#d00000',lw=3,zorder=8)
for i in hs: ring(ax,i,X4.h[i],'#d00000',24)
T(ax,hs[1]-1,X4.h[hs[1]]+.55,"山が下がっている\n137.00 → 136.36",'#d00000',ha='center',fs=20)
wa=int(X4[(X4.t>='2022-07-01')&(X4.t<'2022-07-02')].l.idxmin()); ax.add_patch(FancyArrowPatch((wa,WLO),(hs[1],WHI),arrowstyle='-|>',mutation_scale=32,lw=4,color='#0044dd',zorder=8))
ax.axhspan(z618,z50,xmin=hs[1]/(n+26),color='#ffb000',alpha=.45,zorder=2)
ax.text(n+1.5,z50-.05,"機械が測った波は\nこの小さい波（1.6円）。\nその半分戻し",fontsize=19,color='#8a4a00',va='top')
ring(ax,n-.3,ENT,'#0044dd',26); ax.text(n+1.5,ENT+.5,f"買った所 {ENT:.2f}\n（横ばいの真ん中）",fontsize=20,color='#0044dd',va='center')
ax.set_xlim(-1,n+25); ax.set_ylim(133.7,137.9); now(ax,n)
F4=H4[H4.t+pd.Timedelta('4h')<=NOW2].reset_index(drop=True); m4=(F4.t>='2022-06-13'); print('H4 macd hist, rsi',ind_strips(fig,F4,m4,n,n+25,.624,.019,'4時間足'))
# 3 M5 with after
Xm=M[(M.t>='2022-07-06 04:00')&(M.t<='2022-07-06 13:00')].reset_index(drop=True); n=len(Xm); ie=int(Xm.index[Xm.t==NOW2][0])
title(fig,.604,"③ 5分足：形が小さい。越えたが、すぐ戻された","高さ 15 pips・35分の形。7月6日 4時〜13時")
ax=fig.add_axes([.07,.432,.91,.158]); cd2(ax,Xm,.7); ix=[i for i in range(n) if Xm.t[i].minute==0]; ax.set_xticks(ix,[f"{Xm.t[i].hour}時" for i in ix])
b1=int(Xm.index[Xm.t=='2022-07-06 08:15'][0]); b2=int(Xm.index[Xm.t=='2022-07-06 08:50'][0])
for i,nm,y in [(b1,"底①",B1),(b2,"底②",B2)]: ring(ax,i,y,'#0044dd',26)
ax.text((b1+b2)/2,B1-.07,f"底① {B1:.2f}　底② {B2:.2f}",fontsize=20,color='#0044dd',ha='center')
ax.plot([b1-3,n],[NK,NK],color='#d07000',lw=3.5,zorder=7); T(ax,b1-4,NK,f"首の線 {NK:.2f}",'#d07000',ha='right',fs=20)
ax.plot(ie,ENT,'^',ms=24,color='#0044dd',zorder=12); ax.annotate(f"買った {ENT:.2f}",(ie,ENT),xytext=(ie-30,136.02),fontsize=21,color='#0044dd',arrowprops=dict(arrowstyle='->',lw=3,color='#0044dd'),bbox=dict(fc='white',ec='#0044dd',pad=3),zorder=12)
ix_=next(i for i in range(ie+1,n) if Xm.c[i]<NK); ax.plot(ix_+1,XIT,'v',ms=24,color='#d00000',zorder=12)
ax.annotate(f"首の線の下に戻された\n→ 降りた {XIT:.2f}（−19 pips）",(ix_+1,XIT),xytext=(ix_+8,135.86),fontsize=21,color='#d00000',arrowprops=dict(arrowstyle='->',lw=3,color='#d00000'),bbox=dict(fc='white',ec='#d00000',pad=3),zorder=12)
ax.axvline(ie-.5,color='#d00000',lw=2); ax.text(ie-.5,1.004,"今",transform=ax.get_xaxis_transform(),ha='center',va='bottom',fontsize=26,color='#d00000')
lo=Xm.l[ie:].min(); T(ax,n-2,lo-.05,f"その後の安値 {lo:.2f}",'#d00000',ha='right',fs=20); ax.set_xlim(-1,n+1); ax.set_ylim(135.02,136.15)
# 4 if done by the method
title(fig,.408,"④ もし資料どおりに損切りと利確を置くと、入れない","損切り＝底の下、利確＝横ばいの上の山")
ax=fig.add_axes([.07,.315,.91,.080]); ax.axis('off'); ax.set_xlim(0,100); ax.set_ylim(0,10)
st=B1-.08; tg=WHI; rk=(ENT-st)*100; rw=(tg-ENT)*100
ax.add_patch(Rectangle((4,5.2),rk*.75,3,fc='#e04848',alpha=.55)); ax.text(4+rk*.75+1.5,6.7,f"損切りまで {rk:.0f} pips（{st:.2f}）",fontsize=23,va='center',color='#b00000')
ax.add_patch(Rectangle((4,1.0),rw*.75,3,fc='#1a9b8a',alpha=.55)); ax.text(4+rw*.75+1.5,2.5,f"利確まで {rw:.0f} pips（{tg:.2f}）\n＝ {rw/rk:.1f} 倍。2 倍に足りない → 見送り",fontsize=22,va='center',color='#0a6b5a')
# 5 verdict
Hh=H1[H1.t<NOW2].reset_index(drop=True); c=Hh.c; s20=c.rolling(20).mean().iloc[-1]; s75=c.rolling(75).mean().iloc[-1]
mac=c.ewm(span=12,adjust=False).mean()-c.ewm(span=26,adjust=False).mean(); hist=(mac-mac.ewm(span=9,adjust=False).mean()).iloc[-1]
dl=c.diff(); rs=(100-100/(1+dl.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()/(-dl.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean())).iloc[-1]
print("H1 close",c.iloc[-1],"sma20",round(s20,2),"sma75",round(s75,2),"macd",round(mac.iloc[-1],3),"hist",round(hist,3),"rsi",round(rs,1),"rk",round(rk,1),"rw",round(rw,1),"exit bar",Xm.t[ix_])
fig.text(.05,.292,"⑤ 条件ごとの結果（この場面）",fontsize=34,va='bottom',color='#0b2a6b')
mk=lambda ok: "○" if ok else "×"
L=[("王道の 3 つの根拠",[("×",f"日足の半分戻し：来ていない（{pct:.0f}% だけ）"),("△","下の足の形：あるが小さい（15 pips・35分）"),("×","古い天井が床になる所：ない"),("×","そろったのは 1 つ未満 → 見送りの形")]),
("向き",[("○","日足：上向き"),("×","4時間足：2週間 横ばいの真ん中"),("×","4時間足：山が下がっている"),("？","週足：データ不足で見ていない")]),
("形",[("△","二つの底（とても小さい）"),("×","三尊・逆三尊：ない"),("×","三角（収束）：ない"),("×","斜めの線：引ける線がない")]),
("入る・降りる",[("○","首の線を実体で越えた（11 pips）"),("×","戻って止まるのを待っていない"),("×","利確の場所を決めていなかった"),("×",f"利確は損切りの {rw/rk:.1f} 倍（2 倍に足りない）"),("×","すぐ上に横ばいの山（壁）")]),
("テクニカル（助け）",[("△","1時間足の平均線：20本より下、75本より上"),("△","MACD：4時間足は上向き、1時間足は下向き"),("△","RSI：どちらでもない（4時間足 53）"),("○","日足の平均線 20 日より上")]),
("ファンダ・時刻",[("○","介入が心配な値段から遠い"),("？","ファンダ：表で未確認"),("？","指標の時刻：2022 年の表がない"),("×","MSA・周期：見ていない")])]
G={'○':'#008a00','×':'#d00000','△':'#c07000','？':'#666666'}
for ci,col in enumerate([L[:3],L[3:]]):
    x=.06+.47*ci; y=.282
    for hd,items in col:
        fig.text(x,y,hd,fontsize=25,va='top',bbox=dict(fc='#e8eef8',ec='none',pad=4)); y-=.0088
        for m_,tx in items: fig.text(x+.008,y,m_,fontsize=25,va='top',color=G[m_]); fig.text(x+.045,y,tx,fontsize=21,va='top'); y-=.0062
        y-=.003
cnt={k:sum(1 for _,it in L for m_,_ in it if m_==k) for k in G}; print(cnt,"y",y)
fig.text(.5,.150,f"○ ある {cnt['○']}　　× ない {cnt['×']}　　△ 半分 {cnt['△']}　　？ 確かめていない {cnt['？']}",ha='center',fontsize=27,bbox=dict(fc='#fffbe0',ec='#999'))
fig.text(.5,.128,"良い例（5月31日）は ○ 15・× 4。この場面は資料の手順なら「見送り」。\n今までの機械は、王道の 3 つのうち 1 つ（小さい波の半分戻し）だけで買っていた。",ha='center',va='top',fontsize=24,color='#111',bbox=dict(fc='#fff0f0',ec='#a00000',pad=8))
fig.savefig(OUT/"bad_full.png",bbox_inches=matplotlib.transforms.Bbox([[0,5.2],[16,50]])); plt.close(fig)
