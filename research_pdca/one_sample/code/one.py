"""python -B one.py : ONE worked sample (2022-05-31 buy), every step of the materials drawn by hand-read levels. 実験 / 見本."""
import sys; sys.argv=[sys.argv[0],"2022-06-11 06:00","x"]
from raw import *
from matplotlib.patches import FancyArrowPatch
OUT=ROOT/"docs/research/one_sample"; OUT.mkdir(parents=True,exist_ok=True)
NOWJ=pd.Timestamp("2022-05-31 09:00")
d=daily(); D=pd.DataFrame(d); D['t']=pd.to_datetime(D.start); D=D[D.t.dt.dayofweek<5].reset_index(drop=True)
H4=pd.DataFrame(cut('H4',10**6)); H4['t']=pd.to_datetime(H4.start)+JST
H1=pd.DataFrame(cut('H1',10**6)); H1['t']=pd.to_datetime(H1.start)+JST
lo_row=D[(D.t>='2022-03-28')&(D.t<='2022-04-05')].l.idxmin(); hi_row=D[(D.t>='2022-05-01')&(D.t<='2022-05-15')].h.idxmax()
LO,HI=D.l[lo_row],D.h[hi_row]; F50,F618,F786=HI-(HI-LO)*.5,HI-(HI-LO)*.618,HI-(HI-LO)*.786
NECK=127.58; ENTRY=float(H1[H1.t==NOWJ].o.iloc[0])+0.008; STOP=127.35; T1=129.78; T2=HI
print("wave",LO,D.t[lo_row].date(),HI,D.t[hi_row].date(),"50%",round(F50,2),"61.8%",round(F618,2),"entry",ENTRY,"risk",round((ENTRY-STOP)*100,1),"t1",round((T1-ENTRY)*100,1),"t2",round((T2-ENTRY)*100,1))
aft=H1[H1.t>=NOWJ]; hit_stop=aft[aft.l<=STOP].t.min(); hit1=aft[aft.h>=T1].t.min(); hit2=aft[aft.h>=T2].t.min(); print("stop",hit_stop,"t1",hit1,"t2",hit2,"min low after",aft[aft.t<hit2].l.min())
def cd(ax,X):
    o,h,l,c=(X[k].values for k in 'ohlc'); k=np.arange(len(o)); up=c>=o
    ax.vlines(k,l,h,color='#444',lw=1.2,zorder=2); ax.bar(k[up],np.maximum(c-o,.01)[up],.7,o[up],color='white',edgecolor='#333',lw=.8,zorder=3)
    ax.bar(k[~up],(o-c)[~up],.7,c[~up],color='#444',edgecolor='#333',lw=.8,zorder=3); ax.grid(alpha=.3); ax.tick_params(labelsize=22)
def ticks(ax,T,st,hour=False):
    ix=list(range(0,len(T),st)); ax.set_xticks(ix,[f"{T.iloc[i].month}/{T.iloc[i].day}" for i in ix])
def head(fig,title,sub):
    fig.text(.5,.992,"観測専用 / READY通知不可 / 売買未使用　【見本・実験】",ha='center',va='top',fontsize=22,color='#a00000',bbox=dict(fc='#fff2f2',ec='#a00000'))
    fig.text(.5,.945,title,ha='center',va='top',fontsize=40,weight='bold'); fig.text(.5,.885,sub,ha='center',va='top',fontsize=25)
def lab(ax,x,y,s,c,ha='left',va='center',fs=24):
    ax.text(x,y,s,color=c,fontsize=fs,weight='bold',ha=ha,va=va,zorder=8,bbox=dict(fc='white',ec='none',alpha=.8,pad=1.5))
# 1 daily
X=D[D.t<NOWJ.normalize()].reset_index(drop=True); n=len(X)
fig=plt.figure(figsize=(16,13),dpi=100); head(fig,"① 日足：大きい向きと、戻した所","ドル円　2022年2月〜5月30日　（5月31日の朝に見える物だけ）")
ax=fig.add_axes([.08,.07,.90,.76]); cd(ax,X); ticks(ax,X.t,12)
a=int(X.index[X.t==D.t[lo_row]][0]); b=int(X.index[X.t==D.t[hi_row]][0])
ax.add_patch(FancyArrowPatch((a,LO),(b,HI),arrowstyle='-|>',mutation_scale=45,lw=6,color='#0044dd',zorder=6)); lab(ax,a+1,LO-.5,f"測る波　{LO:.2f} → {HI:.2f}",'#0044dd')
ax.axhspan(F618,F50,color='#ffb000',alpha=.38,zorder=1); lab(ax,1,(F50+F618)/2,f"半分〜6割戻し\n{F618:.2f}〜{F50:.2f}",'#b06000')
ax.plot([a+8,n+2],[126.32,126.32],color='#008a00',lw=4,zorder=5); lab(ax,1,128.6,"緑の線＝古い天井(4/13〜15)が\n床になる所 126.3",'#008a00',fs=22)
ax.plot(n-4,126.36,'o',ms=30,mfc='none',mec='#d00000',mew=4,zorder=7); lab(ax,n-3,125.0,"5/24 の底 126.36\n(半分戻しの 4 pips 手前)",'#d00000',ha='right',fs=22)
ax.set_xlim(-1,n+3); ax.axvline(n-.5,color='#d00000',lw=2); ax.text(n-.5,1.005,"今",transform=ax.get_xaxis_transform(),ha='center',va='bottom',fontsize=28,color='#d00000',weight='bold')
fig.savefig(OUT/"one_1_daily.png"); plt.close(fig)
# 2 H4 with slanted line
X=H4[(H4.t>='2022-05-04')&(H4.t+pd.Timedelta('4h')<=NOWJ)].reset_index(drop=True); n=len(X)
fig=plt.figure(figsize=(16,13),dpi=100); head(fig,"② 4時間足：下げの斜め線を上に抜けた","5月4日〜5月31日朝")
ax=fig.add_axes([.08,.07,.90,.76]); cd(ax,X); ticks(ax,X.t,24)
p1=int(X[(X.t>='2022-05-09')&(X.t<'2022-05-10')].h.idxmax()); p2=int(X[(X.t>='2022-05-17')&(X.t<'2022-05-18')].h.idxmax())
sl=(X.h[p2]-X.h[p1])/(p2-p1); xs=np.array([p1,n+3]); ax.plot(xs,X.h[p1]+sl*(xs-p1),color='#7a00cc',lw=4,zorder=5)
lab(ax,p2+3,X.h[p2]+.25,"紫＝山と山を結んだ下げの線",'#7a00cc')
cross=next(i for i in range(p2+1,n) if X.c[i]>X.h[p1]+sl*(i-p1)); print("trendline: p1",X.t[p1],X.h[p1],"p2",X.t[p2],X.h[p2],"first body close above",X.t[cross],"line there",round(X.h[p1]+sl*(cross-p1),2), "bars apart",p2-p1)
ax.plot(cross,X.c[cross],'o',ms=34,mfc='none',mec='#7a00cc',mew=4,zorder=7); lab(ax,cross-1,X.c[cross]+.55,"ここで実体が\n線の上に出た",'#7a00cc',ha='right',fs=22)
ax.axhspan(126.3,127.0,color='#00a000',alpha=.18,zorder=1); lab(ax,1,126.62,"床の帯 126.3〜127.0",'#008a00',fs=22)
ax.plot([p2-6,n+2],[T1,T1],color='#888',lw=3,ls='--'); lab(ax,1,T1+.02,f"手前の山 {T1:.2f}（利確 1）",'#555',fs=21,va='bottom')
ax.set_xlim(-1,n+4); ax.axvline(n-.5,color='#d00000',lw=2); ax.text(n-.5,1.005,"今",transform=ax.get_xaxis_transform(),ha='center',va='bottom',fontsize=28,color='#d00000',weight='bold')
fig.savefig(OUT/"one_2_h4.png"); plt.close(fig)
# 3 H1 trigger
X=H1[(H1.t>='2022-05-23 07:00')&(H1.t<NOWJ)].reset_index(drop=True); n=len(X)
fig=plt.figure(figsize=(16,13),dpi=100); head(fig,"③ 1時間足：入る所・損切り","底 3 回 → 首の線を越える → 戻って止まる → 陽線 → 入る　（5月23日〜31日 9時）")
ax=fig.add_axes([.08,.07,.90,.76]); cd(ax,X); ticks(ax,X.t,24)
for (s,e,nm) in [("2022-05-24","2022-05-25 06:00","底1"),("2022-05-26","2022-05-27 02:00","底2"),("2022-05-27 02:00","2022-05-28","底3")]:
    i=int(X[(X.t>=s)&(X.t<e)].l.idxmin()); ax.plot(i,X.l[i],'o',ms=34,mfc='none',mec='#0044dd',mew=4,zorder=7); lab(ax,i,X.l[i]-.13,f"{nm}\n{X.l[i]:.2f}",'#0044dd',ha='center',fs=22)
ax.plot([20,n+1],[NECK,NECK],color='#d07000',lw=4,zorder=5); lab(ax,2,NECK+.07,f"首の線 {NECK:.2f}",'#d07000')
ib=int(X.index[X.t=="2022-05-30 21:00"][0]); ax.annotate("越えた\n(実体で)",(ib,X.c[ib]),xytext=(ib-40,128.15),fontsize=22,weight='bold',color='#d07000',arrowprops=dict(arrowstyle='->',lw=3,color='#d07000'),zorder=8)
ir=int(X[(X.t>="2022-05-31 00:00")].l.idxmin()); ax.annotate("戻って\n止まった",(ir,X.l[ir]),xytext=(ir-12,126.95),fontsize=22,weight='bold',color='#008a00',arrowprops=dict(arrowstyle='->',lw=3,color='#008a00'),zorder=8)
ax.plot(n-.3,ENTRY,'<',ms=26,color='#0044dd',zorder=9); lab(ax,n+2,ENTRY+.06,f"入る {ENTRY:.2f}",'#0044dd',fs=25)
ax.plot([n-14,n+1],[STOP,STOP],color='#d00000',lw=4,zorder=5); lab(ax,n+2,STOP-.05,f"損切り {STOP:.2f}\n（{(ENTRY-STOP)*100:.0f} pips）",'#d00000',va='top',fs=25)
ax.set_ylim(126.1,128.75); ax.set_xlim(-1,n+40)
ax.text(.99,.97,f"利確 1：{T1:.2f}（+{(T1-ENTRY)*100:.0f} pips）\n利確 2：{T2:.2f}（+{(T2-ENTRY)*100:.0f} pips）\n↑ どちらもこの絵の上の外",transform=ax.transAxes,ha='right',va='top',fontsize=22,color='#008a00',bbox=dict(fc='white',ec='#008a00'))
fig.savefig(OUT/"one_3_h1.png"); plt.close(fig)
# 4 after
X=H4[(H4.t>='2022-05-16')&(H4.t<'2022-06-09')].reset_index(drop=True); n=len(X)
fig=plt.figure(figsize=(16,13),dpi=100); head(fig,"④ その後（答え合わせ）","4時間足　5月16日〜6月8日")
ax=fig.add_axes([.08,.07,.90,.76]); cd(ax,X); ticks(ax,X.t,24)
ie=int(X.index[X.t<=NOWJ][-1]); ax.axvline(ie+.3,color='#0044dd',lw=2,ls=':')
for y,c,s in [(ENTRY,'#0044dd',f"入る {ENTRY:.2f}"),(STOP,'#d00000',f"損切り {STOP:.2f}"),(T1,'#008a00',f"利確 1　{T1:.2f}"),(T2,'#008a00',f"利確 2　{T2:.2f}")]:
    ax.plot([ie,n],[y,y],color=c,lw=3.5,zorder=5); lab(ax,ie-1,y,s,c,ha='right',fs=22)
for tt,y,s in [(hit1,T1,"6/1 に届いた"),(hit2,T2,"6/6 に届いた")]:
    i=int(X.index[X.t<=tt][-1]); ax.plot(i,y,'*',ms=42,color='#008a00',zorder=9); lab(ax,i+1,y-.35,s,'#008a00',fs=22)
ax.set_xlim(-1,n+1); fig.savefig(OUT/"one_4_after.png"); plt.close(fig)
