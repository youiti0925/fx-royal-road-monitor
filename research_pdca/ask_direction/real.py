# 本物の 4 時間足 1 枚だけ(2022-11-24 15:00 日本時間まで)。印は 3 つだけ。結果は描かない。
import sys; sys.dont_write_bytecode=True
sys.path[:0]=["research_pdca/upper_fix/code","research_pdca/zone_scenes/code","research_pdca/sheet20/code","scripts"]
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm, pandas as pd
import upper, gen
for f in fm.findSystemFonts():
    if any(k in f for k in ("NotoSansCJK","NotoSansJP","IPAex","ipag","TakaoP")):
        fm.fontManager.addfont(f); plt.rcParams["font.family"]=fm.FontProperties(fname=f).get_name(); break
T=pd.Timestamp("2022-11-24 06:00")
m1=gen.load_m1()
if getattr(m1.t.dt,"tz",None) is not None: T=T.tz_localize("UTC")
x=upper.frames(m1,T)["H4"]; x=x[x.t>=T-pd.Timedelta(days=40)].reset_index(drop=True)
fig,ax=plt.subplots(figsize=(13,8.5))
for i,r in x.iterrows():
    up=r.c>=r.o; ax.plot([i,i],[r.l,r.h],color="black",lw=1)
    ax.add_patch(plt.Rectangle((i-.35,min(r.o,r.c)),.7,abs(r.c-r.o) or .01,fc="white" if up else "#333",ec="black",lw=1))
n=len(x); ih=int(x.h.idxmax()); il=int(x.l.idxmin()); 
seg=x.iloc[il:]; i2=int(seg.h.idxmax())
pre=x.iloc[ih:il]; 
ax.annotate("",xy=(il,x.l[il]),xytext=(ih,x.h[ih]),arrowprops=dict(arrowstyle="->",color="tab:blue",lw=4))
ax.text(ih+14,x.h[ih]-0.6,f"大きい下げ\n{x.h[ih]:.1f} 円 → {x.l[il]:.1f} 円",fontsize=21,color="tab:blue",va="top")
ax.annotate(f"小さい戻り\n{x.h[i2]:.1f} 円まで",xy=(i2,x.h[i2]),xytext=(i2-22,x.h[i2]+7.5),fontsize=21,color="tab:red",arrowprops=dict(arrowstyle="->",color="tab:red",lw=2.5))
ax.annotate(f"今ここ\n{x.c[n-1]:.1f} 円",xy=(n-1,x.c[n-1]),xytext=(n-22,x.c[n-1]-4.3),fontsize=21,color="tab:green",arrowprops=dict(arrowstyle="->",color="tab:green",lw=2.5))
tk=list(range(0,n,30)); ax.set_xticks(tk,[f"{(x.t[i]+pd.Timedelta(hours=9)).month}/{(x.t[i]+pd.Timedelta(hours=9)).day}" for i in tk],fontsize=16)
ax.tick_params(axis="y",labelsize=16); ax.set_ylabel("円",fontsize=18); ax.set_xlim(-2,n+6); ax.set_ylim(x.l.min()-5.5,x.h.max()+1.5); ax.grid(alpha=.25)
ax.set_title("ドル円 4 時間足(本物) 2022 年 10 月〜11 月 24 日 15 時",fontsize=23,pad=14)
fig.text(.5,.075,"前の機械:「今ここ」を上向きと読んで、買った",ha="center",fontsize=21,color="tab:red")
fig.text(.5,.03,"私の考え:まだ下向き。買わない",ha="center",fontsize=21,color="tab:blue")
fig.text(.5,.002,"【説明用】この時刻より後は描いていません 観測専用 / READY通知不可 / 売買未使用",ha="center",fontsize=11,color="gray")
fig.subplots_adjust(bottom=.19,top=.91,left=.08,right=.98); fig.savefig("docs/research/ask_direction/real_h4.png",dpi=110)
