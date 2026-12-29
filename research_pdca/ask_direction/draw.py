# 所有者への問い 2 を絵にする(線 1 本の単純な絵。本物の値段ではなく、形だけ)
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
for f in fm.findSystemFonts():
    if any(k in f for k in ("NotoSansCJK","NotoSansJP","IPAex","ipag","TakaoP")):
        fm.fontManager.addfont(f); plt.rcParams["font.family"]=fm.FontProperties(fname=f).get_name(); break
x=[0,1,2,3,4,5,6,7,8,9,10]
y=[152,147,149,144,146,138.5,140.8,137.7,142.2,141,139]
fig,ax=plt.subplots(figsize=(12,8)); ax.plot(x,y,color="black",lw=3)
ax.plot([6,10.3],[140.8,140.8],color="tab:blue",lw=2,ls="--")
ax.scatter([6],[140.8],s=160,color="tab:blue",zorder=5); ax.scatter([8],[142.2],s=160,color="tab:red",zorder=5)
ax.scatter([10],[139],s=260,marker="*",color="tab:green",zorder=6)
ax.annotate("大きい下げ\n152 円 → 137.7 円\n(約 1,400 pips)",xy=(2.6,146.5),xytext=(3.6,150.2),fontsize=20,arrowprops=dict(arrowstyle="->",lw=2))
ax.annotate("① 小さい山\n(140.8 円)",xy=(6,140.8),xytext=(4.4,134.6),fontsize=19,color="tab:blue",arrowprops=dict(arrowstyle="->",color="tab:blue",lw=2))
ax.annotate("② その山を上に越えた\n(142.2 円)",xy=(8,142.2),xytext=(7.1,146.2),fontsize=19,color="tab:red",arrowprops=dict(arrowstyle="->",color="tab:red",lw=2))
ax.annotate("③ 今ここ\n(139 円)",xy=(10,139),xytext=(9.3,134.6),fontsize=19,color="tab:green",arrowprops=dict(arrowstyle="->",color="tab:green",lw=2))
ax.set_title("4 時間足の形(2022 年 11 月の本物の動きを、線 1 本にした絵)",fontsize=22,pad=16)
ax.set_xlim(-0.4,11.4); ax.set_ylim(133,154); ax.set_xticks([]); ax.tick_params(labelsize=16); ax.set_ylabel("円",fontsize=18)
fig.text(0.5,0.085,"今の機械:② で小さい山を越えたので、③ では「上向き」と読む → 買いを探す",ha="center",fontsize=20,color="tab:red")
fig.text(0.5,0.035,"聞きたい事:③ の所は、あなたの目では 「上向き」ですか、「まだ下向き」ですか",ha="center",fontsize=20,weight="bold")
fig.text(0.5,0.002,"【説明用の絵】観測専用 / READY通知不可 / 売買未使用",ha="center",fontsize=12,color="gray")
fig.subplots_adjust(bottom=0.2,top=0.9,left=0.09,right=0.97); fig.savefig("docs/research/ask_direction/ask2.png",dpi=110)
