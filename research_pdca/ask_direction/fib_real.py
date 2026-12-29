# 本物の 4 時間足(2022-04-28 03:15 日本時間まで)に、フィボの帯と機械が入った所を描く。結果(その後)は描かない。
import sys; sys.dont_write_bytecode=True
sys.path[:0]=["research_pdca/upper_fix/code","research_pdca/zone_scenes/code","research_pdca/sheet20/code","scripts"]
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm, pandas as pd
import upper, gen
for f in fm.findSystemFonts():
    if any(k in f for k in ("NotoSansCJK","NotoSansJP","IPAex","ipag","TakaoP")):
        fm.fontManager.addfont(f); plt.rcParams["font.family"]=fm.FontProperties(fname=f).get_name(); break
T=pd.Timestamp("2022-04-27 18:15"); m1=gen.load_m1()
if getattr(m1.t.dt,"tz",None) is not None: T=T.tz_localize("UTC")
x=upper.frames(m1,T)["H4"]; x=x[x.t>=T-pd.Timedelta(days=66)].reset_index(drop=True); n=len(x)
ih=int(x.h.idxmax()); il=int(x.l.iloc[:ih].idxmin()); hi=float(x.h[ih]); lo=float(x.l[il]); f50=hi-(hi-lo)*.5; f62=hi-(hi-lo)*.618; ent=128.234
print("leg",x.t[il],lo,x.t[ih],hi,"band",round(f50,2),round(f62,2),"pull low",float(x.l.iloc[ih:].min()))
fig,ax=plt.subplots(figsize=(13.5,8.8))
for i,r in x.iterrows():
    up=r.c>=r.o; ax.plot([i,i],[r.l,r.h],color="black",lw=.8)
    ax.add_patch(plt.Rectangle((i-.35,min(r.o,r.c)),.7,abs(r.c-r.o) or .01,fc="white" if up else "#333",ec="black",lw=.8))
ax.add_patch(plt.Rectangle((ih,f62),n+18-ih,f50-f62,color="gold",alpha=.5))
ax.scatter([n],[ent],s=520,marker="*",color="tab:red",zorder=6)
ax.annotate(f"上げ始め {lo:.1f} 円",xy=(il,lo),xytext=(il+8,lo-1.2),fontsize=18,arrowprops=dict(arrowstyle="->",lw=1.8))
ax.annotate(f"一番上 {hi:.1f} 円",xy=(ih,hi),xytext=(ih-40,hi+1.0),fontsize=18,arrowprops=dict(arrowstyle="->",lw=1.8))
ax.annotate("機械が買った所  " + f"{ent:.1f} 円",xy=(n,ent),xytext=(n+17,ent-4.6),fontsize=19,color="tab:red",ha="right",va="top",arrowprops=dict(arrowstyle="->",color="tab:red",lw=2.2))
ax.text(n+17,f62-0.4,"黄色 = フィボナッチの帯  " + f"{f50:.1f}〜{f62:.1f} 円",fontsize=18,color="#8a6d00",ha="right",va="top")
tk=list(range(0,n,36)); ax.set_xticks(tk,[f"{(x.t[i]+pd.Timedelta(hours=9)).month}/{(x.t[i]+pd.Timedelta(hours=9)).day}" for i in tk],fontsize=15)
ax.tick_params(axis="y",labelsize=15); ax.set_ylabel("円",fontsize=17); ax.set_xlim(-3,n+20); ax.set_ylim(lo-2.5,hi+3.2); ax.grid(alpha=.25)
ax.set_title("ドル円 4 時間足(本物) 2022 年 2 月〜4 月 28 日 3 時",fontsize=22,pad=12)
fig.text(.5,.055,"資料の買う所 = 黄色い帯まで下がった時。この時、値段は帯まで下がっていない",ha="center",fontsize=19,color="#8a6d00")
fig.text(.5,.012,"さっきの機械 = 赤い星(一番上のすぐ下)で買った",ha="center",fontsize=19,color="tab:red")
fig.subplots_adjust(bottom=.16,top=.92,left=.07,right=.985); fig.savefig("docs/research/ask_direction/fib_real.png",dpi=110)
