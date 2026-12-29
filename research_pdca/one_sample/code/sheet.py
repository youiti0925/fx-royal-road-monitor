"""python -B sheet.py : ONE picture = chart + every condition marked ○ × ？ for this sample. 見本・実験."""
import sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from one import *
X=H4[(H4.t>='2022-04-11')&(H4.t+pd.Timedelta('4h')<=NOWJ)].reset_index(drop=True); n=len(X)
# indicators (support only), from bars up to now
h1=H1[H1.t<NOWJ].c; s20=h1.rolling(20).mean().iloc[-1]; s75=h1.rolling(75).mean().iloc[-1]
dl=h1.diff(); rsi=100-100/(1+dl.clip(lower=0).rolling(14).mean().iloc[-1]/(-dl.clip(upper=0)).rolling(14).mean().iloc[-1])
mac=h1.ewm(span=12).mean()-h1.ewm(span=26).mean(); hist=(mac-mac.ewm(span=9).mean()).iloc[-1]
dc=D[D.t<NOWJ.normalize()].c; d20=dc.rolling(20).mean().iloc[-1]; last=h1.iloc[-1]
print("H1 close",last,"sma20",round(s20,2),"sma75",round(s75,2),"rsi",round(rsi),"macd hist",round(hist,3),"daily sma20",round(d20,2))
fig=plt.figure(figsize=(16,30),dpi=100)
fig.text(.5,.996,"観測専用 / READY通知不可 / 売買未使用　【見本・実験】",ha='center',va='top',fontsize=22,color='#a00000',bbox=dict(fc='#fff2f2',ec='#a00000'))
fig.text(.5,.978,"この場面を、全部の条件で見た結果",ha='center',va='top',fontsize=44)
fig.text(.5,.955,"ドル円 4時間足　2022年5月31日 朝9時の買い",ha='center',va='top',fontsize=28)
ax=fig.add_axes([.08,.665,.90,.265]); cd(ax,X); ticks(ax,X.t,36)
ax.axhspan(F618,F50,color='#ffb000',alpha=.38,zorder=1); lab(ax,1,(F50+F618)/2,"半分〜6割戻し",'#b06000',fs=22)
ax.plot([0,n+2],[126.32,126.32],color='#008a00',lw=4,zorder=5); lab(ax,1,126.75,"古い天井 → 床",'#008a00',fs=22)
p1=int(X[(X.t>='2022-05-09')&(X.t<'2022-05-10')].h.idxmax()); p2=int(X[(X.t>='2022-05-17')&(X.t<'2022-05-18')].h.idxmax()); sl=(X.h[p2]-X.h[p1])/(p2-p1)
xs=np.array([p1,n+1]); ax.plot(xs,X.h[p1]+sl*(xs-p1),color='#7a00cc',lw=4,zorder=5); lab(ax,p2+2,X.h[p2]+.45,"下げの斜め線",'#7a00cc',fs=22)
for y,c,s in [(ENTRY,'#0044dd',f"入る {ENTRY:.2f}"),(STOP,'#d00000',f"損切り {STOP:.2f}"),(T1,'#008a00',f"利確1 {T1:.2f}"),(T2,'#008a00',f"利確2 {T2:.2f}")]:
    ax.plot([n-1,n+6],[y,y],color=c,lw=4,zorder=6); lab(ax,n+7,y+(.18 if c=='#0044dd' else -.18 if c=='#d00000' else 0),s,c,fs=22)
ax.set_xlim(-1,n+34); ax.set_ylim(124.6,132.0); ax.axvline(n-.5,color='#d00000',lw=2)
ax.text(n-.5,1.005,"今",transform=ax.get_xaxis_transform(),ha='center',va='bottom',fontsize=28,color='#d00000')
G={'○':'#008a00','×':'#d00000','△':'#c07000','？':'#666666'}
rows=[("王道（3つの根拠）",None),
("○","半分〜6割戻しの所まで来た（4 pips 手前）"),("○","下の足で反転の形 ＋ 首の線を実体で越えた"),("○","古い天井が床になる所"),("○","3つともそろった → 本命の形"),
("向き",None),
("○","日足は上向き"),("○","4時間足：下げの斜め線を上に抜けた"),("？","週足：データが足りず見ていない"),
("形",None),
("○","底 3 回（切り上がり）"),("×","三尊・逆三尊：ない"),("×","三角（収束）：ない"),("×","急落直後の戻り：ではない（入ってよい）"),
("入る・降りる",None),
("○","首の線まで戻って止まった → 陽線"),("○","損切り：止まった所の下（44 pips）"),("○","利確：手前の山 ＋199 ／ 頂点 ＋355"),("○","利確は損切りの 2 倍以上（4.5 倍と 8 倍）"),("△","2 円先に手前の山（壁）。幅の決まりが未決"),
("テクニカル（助けに使うだけ）",None),
("○" if last>s20 and last>s75 else "×",f"1時間足の平均線（20本・75本）より上"),("○" if hist>0 else "×","MACD：上向き"),("○" if rsi<70 else "△",f"RSI {rsi:.0f}（買われすぎではない）" if rsi<70 else f"RSI {rsi:.0f}（買われすぎ気味）"),("×" if dc.iloc[-1]<d20 else "○","日足の平均線（20本）より上" if dc.iloc[-1]>=d20 else "日足の平均線（20本）よりまだ下"),
("ファンダ・時刻",None),
("○","介入が心配な値段（158〜162円）から遠い"),("？","ファンダの向き：表で確かめていない（記憶では円安向き）"),("？","指標の時刻：2022年の表が手元にない"),("×","MSA・周期：見ていない"),
]
y=.640
for m,t in rows:
    if t is None:
        y-=.006; fig.text(.06,y,m,fontsize=28,va='top',color='#000',bbox=dict(fc='#e8eef8',ec='none',pad=4)); y-=.0215
    else:
        fig.text(.075,y,m,fontsize=28,va='top',color=G[m]); fig.text(.135,y,t,fontsize=25,va='top'); y-=.0163
cnt={k:sum(1 for m,t in rows if t and m==k) for k in G}
fig.text(.5,.008,f"○ {cnt['○']}　× {cnt['×']}　△ {cnt['△']}　？ {cnt['？']}　（○＝ある　×＝ない　△＝半分　？＝確かめていない）",ha='center',fontsize=25,bbox=dict(fc='#fffbe0',ec='#999'))
print(cnt, "y end", y)
fig.savefig(OUT/"one_sheet.png"); plt.close(fig)
