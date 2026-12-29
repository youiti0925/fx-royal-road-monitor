# フィボの帯と、機械が入った場所の説明(線 1 本の絵。値段は見本 1 = 2022-04-28 の本物の数字)
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
for f in fm.findSystemFonts():
    if any(k in f for k in ("NotoSansCJK","NotoSansJP","IPAex","ipag","TakaoP")):
        fm.fontManager.addfont(f); plt.rcParams["font.family"]=fm.FontProperties(fname=f).get_name(); break
lo,hi=114.4,129.4; f50=hi-(hi-lo)*.5; f62=hi-(hi-lo)*.618; ent=128.2
fig,ax=plt.subplots(figsize=(12,8.2))
ax.plot([0,6,7.2,8],[lo,hi,127.0,ent],color="black",lw=3)
ax.axhspan(f62,f50,color="gold",alpha=.45)
ax.text(8.25,(f50+f62)/2,"資料が言う「待つ所」\n半分〜6 割戻した帯\n(121.9〜120.1 円)",fontsize=19,va="center",color="#8a6d00")
ax.scatter([8],[ent],s=420,marker="*",color="tab:red",zorder=5)
ax.annotate("機械が入った所\n128.2 円\n(1.6 割しか戻していない)",xy=(8,ent),xytext=(8.3,126.2),fontsize=19,color="tab:red",va="top")
ax.annotate("上げの波\n114.4 円 → 129.4 円",xy=(3,121.9),xytext=(0.2,126.5),fontsize=20,arrowprops=dict(arrowstyle="->",lw=2))
ax.text(6,hi+.35,"波の端 129.4 円",fontsize=17,ha="center"); ax.text(0,lo-.9,"波の始まり 114.4 円",fontsize=17)
ax.set_xlim(-.5,12.6); ax.set_ylim(112.5,131.5); ax.set_xticks([]); ax.tick_params(labelsize=16); ax.set_ylabel("円",fontsize=18)
ax.set_title("フィボナッチの帯と、機械が入った所(2022 年 4 月 28 日の買い)",fontsize=22,pad=14)
fig.text(.5,.06,"資料:黄色い帯まで下がるのを待って、買う",ha="center",fontsize=21,color="#8a6d00")
fig.text(.5,.015,"さっきの機械:帯まで下がる前に、高い所で買っていた(51 回中 37 回)",ha="center",fontsize=21,color="tab:red")
fig.subplots_adjust(bottom=.17,top=.91,left=.08,right=.98); fig.savefig("docs/research/ask_direction/fib.png",dpi=110)
