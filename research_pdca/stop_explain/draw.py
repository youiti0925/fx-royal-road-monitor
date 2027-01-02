"""今の損切りの決め方を 1 つの場面で描く(実験の説明用。成績は数えない。観測専用)。"""
import sys; from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/"research_pdca/sheet20/code")]
import gen; from gen import np,pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if any(k in f for k in ("NotoSansCJK","NotoSansJP","IPAex","ipag","TakaoP")): fm.fontManager.addfont(f); plt.rcParams["font.family"]=fm.FontProperties(fname=f).get_name(); break
m=gen.load_m1().set_index("t"); T=pd.Timestamp("2023-02-24 08:00")
h=m.loc["2023-02-23 12:00":T-pd.Timedelta("1min")].resample("1h").agg({"BidOpen":"first","BidHigh":"max","BidLow":"min","BidClose":"last"}).dropna()
h.index=h.index+pd.Timedelta("9h")
pb,stop,entry,atr=134.054,134.010,134.843,43.8
fig,ax=plt.subplots(figsize=(14.5,8.5),dpi=110)
for i,(t,r) in enumerate(h.iterrows()):
    c="#1a9c85" if r.BidClose>=r.BidOpen else "#e04646"
    ax.plot([i,i],[r.BidLow,r.BidHigh],color=c,lw=1.3); ax.add_patch(plt.Rectangle((i-.33,min(r.BidOpen,r.BidClose)),.66,abs(r.BidClose-r.BidOpen)+.002,color=c))
n=len(h); ipb=int(np.argmin(h.BidLow.values)); isig=n-1; hi=int(np.argmax(h.BidHigh.values[:ipb+1]))
ax.set_xlim(-1,n+13); ax.set_ylim(133.80,135.55)
ax.annotate("",(ipb,h.BidLow.iloc[ipb]),(hi,h.BidHigh.iloc[hi]),arrowprops=dict(arrowstyle="->",color="#8a3fd1",lw=2.5))
ax.text((hi+ipb)/2+.4,134.95,"① 流れと逆に下がった\n(戻し)",color="#8a3fd1",fontsize=14)
ax.plot(ipb,h.BidLow.iloc[ipb],"o",ms=13,mfc="none",mec="#8a3fd1",mew=2.5)
ax.annotate("② 戻しの一番安い所\n134.054",(ipb,pb),xytext=(ipb-7.5,133.90),fontsize=14,color="#8a3fd1",arrowprops=dict(arrowstyle="->",color="#8a3fd1"))
ax.hlines(stop,ipb-1,n+4,color="#c00000",lw=2.5); ax.text(n+4.2,stop,"③ 損切り 134.010\n②の 4.4 pips 下\n(4時間足の値幅 43.8 pips × 0.1)",color="#c00000",fontsize=13,va="center")
ax.annotate("④ 合図の足\n(前の足の高値を越えて終わった)",(isig,h.BidHigh.iloc[isig]),xytext=(isig-9,135.38),fontsize=14,color="#d2691e",arrowprops=dict(arrowstyle="->",color="#d2691e"))
ax.hlines(entry,isig-.5,n+4,color="#0044cc",lw=2.5); ax.text(n+4.2,entry,"⑤ 入る 134.843",color="#0044cc",fontsize=14,va="center")
ax.annotate("",(n+1.2,stop),(n+1.2,entry),arrowprops=dict(arrowstyle="<->",color="black",lw=2.2))
ax.text(n+1.5,134.33,"損切りまで\n83 pips\n(1万通貨で\n 8,330 円)",fontsize=15,va="center")
sl=h.BidLow.iloc[isig]; ax.hlines(sl,isig-.5,n+4,color="#777",lw=1.8,ls="--"); ax.text(n+4.2,sl,"合図の足の安値 %.3f\n入る値段の %d pips 下\n(今の作りは、ここを\n 使っていない)"%(sl,round((entry-sl)*100)),fontsize=12.5,color="#444",va="center")
ax.set_xticks(range(0,n,4)); ax.set_xticklabels([h.index[i].strftime("%-m/%-d %-H時") for i in range(0,n,4)],fontsize=11); ax.tick_params(axis="y",labelsize=11); ax.grid(alpha=.25)
ax.set_title("今の機械の、損切りの決め方(1 時間足・ドル円・買い・2023年2月24日 17時に入る)\n戻しの一番安い所の少し下に置く。入るのは、そこから 79 pips 戻った後。だから損切りが遠い。",fontsize=15)
fig.text(.5,.012,"【説明用の絵・実験】王道の検証ではありません。結果(勝ち負け)は描いていません。 観測専用 / READY通知不可 / 売買未使用",ha="center",fontsize=11)
fig.tight_layout(rect=(0,.03,1,1)); fig.savefig(ROOT/"docs/research/stop_explain/stop_now.png"); print(n,ipb,isig,sl)
