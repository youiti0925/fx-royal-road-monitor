# フィボの帯と、機械が入った場所の説明(線 1 本の絵。値段は見本 1 = 2022-04-28 の本物の数字)。帯は「上げ終わった後」にだけ描く。
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
for f in fm.findSystemFonts():
    if any(k in f for k in ("NotoSansCJK","NotoSansJP","IPAex","ipag","TakaoP")):
        fm.fontManager.addfont(f); plt.rcParams["font.family"]=fm.FontProperties(fname=f).get_name(); break
lo,hi=114.4,129.4; f50=hi-(hi-lo)*.5; f62=hi-(hi-lo)*.618; ent=128.2
fig,ax=plt.subplots(figsize=(13,8.6))
ax.plot([0,5,5.8,6.4],[lo,hi,127.0,ent],color="black",lw=3.5)
ax.add_patch(plt.Rectangle((5,f62),6.2,f50-f62,color="gold",alpha=.5))
ax.plot([6.4,8.6],[ent,(f50+f62)/2],color="gray",lw=2.5,ls=":")
ax.scatter([8.6],[(f50+f62)/2],s=260,marker="o",color="#b08900",zorder=5)
ax.scatter([6.4],[ent],s=480,marker="*",color="tab:red",zorder=6)
ax.text(0.2,124.5,"① 上げた\n114.4 円 → 129.4 円",fontsize=20,ha="left")
ax.text(5,hi+.4,"② 上げ終わった(129.4 円)",fontsize=18,ha="center")
ax.annotate("③ 少し下がった所で\n機械は買った(128.2 円)",xy=(6.4,ent),xytext=(7.0,129.3),fontsize=19,color="tab:red",va="center",arrowprops=dict(arrowstyle="->",color="tab:red",lw=2))
ax.annotate("資料の買う所\nもっと下がって、黄色い帯\n(121.9〜120.1 円)まで来た時",xy=(8.6,(f50+f62)/2),xytext=(7.6,125.8),fontsize=19,color="#8a6d00",va="center",arrowprops=dict(arrowstyle="->",color="#8a6d00",lw=2))
ax.text(6.9,123.6,"この時は、まだ\nここまで下がって\nいない(点線)",fontsize=15,color="gray",ha="right",va="center")
ax.set_xlim(-.5,12.4); ax.set_ylim(112.5,131.8); ax.set_xticks([]); ax.tick_params(labelsize=16); ax.set_ylabel("円",fontsize=18)
ax.set_title("上げた後、どこまで下がったら買うか(2022 年 4 月 28 日の例)",fontsize=22,pad=14)
fig.text(.5,.06,"資料:上げ終わった後、上げた幅の半分くらい下がってから買う(黄色い帯)",ha="center",fontsize=20,color="#8a6d00")
fig.text(.5,.015,"さっきの機械:少し下がっただけの所で買っていた(赤い星)。51 回中 37 回がこれ",ha="center",fontsize=20,color="tab:red")
fig.subplots_adjust(bottom=.16,top=.91,left=.08,right=.98); fig.savefig("docs/research/ask_direction/fib.png",dpi=110)
