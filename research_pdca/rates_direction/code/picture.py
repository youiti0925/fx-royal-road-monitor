"""python -B picture.py  daily USDJPY coloured by the Y5 position, US 10-year yield underneath (docs/research/round88)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
from rates import *

F = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
fm.fontManager.addfont(F); plt.rcParams["font.family"] = fm.FontProperties(fname=F).get_name()
plt.rcParams["axes.unicode_minus"] = False
OUT = HERE.parents[1] / "docs/research/round88"
S, us10, day = states()
M = pd.read_csv(HERE / "tables/results.csv").set_index(["rule", "period"])
ix = np.flatnonzero((DB["end"] > np.datetime64(START)) & (DB["start"] < np.datetime64(CUT)))
d = day[ix]
ch = T.changes(DB["end"], S["Y5"]); mi = np.array([i for i, _ in ch]); ps = np.array([s for _, s in ch])
pos = ps[np.clip(np.searchsorted(mi, np.searchsorted(t, DB["end"][ix]) - 1, side="right") - 1, 0, None)]
col = np.where(pos > 0, "#d62728", np.where(pos < 0, "#1f77b4", "#aaaaaa"))
fig, (a, b) = plt.subplots(2, 1, figsize=(16, 10), sharex=True, gridspec_kw=dict(height_ratios=[2.4, 1]))
x = np.arange(len(ix))
o, c = DB["o"][ix], DB["c"][ix]
a.vlines(x, DB["l"][ix], DB["h"][ix], color=col, lw=0.8)
a.bar(x, np.maximum(np.abs(c - o), 0.05), bottom=np.minimum(o, c), color=col, width=0.7)
a.set_ylabel("ドル円(円)")
a.set_ylim(DB["l"][ix].min() - 1, DB["h"][ix].max() + 4)
a.legend(handles=[Patch(color="#d62728", label="買いで持つ"), Patch(color="#1f77b4", label="売りで持つ"), Patch(color="#aaaaaa", label="持たない")],
         loc="lower right", fontsize=12)
y = us10.reindex(us10.index.union(d)).ffill().reindex(d)
av = us10.rolling(20).mean().reindex(us10.index.union(d)).ffill().reindex(d)
b.plot(x, y.values, color="black", lw=1.4, label="アメリカの10年の金利")
b.plot(x, av.values, color="#e69500", lw=1.4, label="金利の20日平均")
b.set_ylabel("金利(%)"); b.legend(loc="upper left", fontsize=12)
cut = int(np.searchsorted(d, pd.Timestamp("2023-02-01")))
for ax in (a, b): ax.axvline(cut - 0.5, color="black", ls="--", lw=1)
for k, (lab, at) in enumerate((("1年目", 0), ("2年目", cut))):
    r = M.loc[("Y5", f"y{k+1}")]
    a.text(at + 3, DB["h"][ix].max() + 1.8, f"{lab}: {r.pips:+,.0f} pips(月 {r.per_month:+.0f} / 目安 月1,100)  途中の一番の減り {r.maxdd:,.0f} pips", fontsize=13)
tick = [i for i in range(len(x)) if i == 0 or d[i].quarter != d[i-1].quarter]
b.set_xticks(tick); b.set_xticklabels([d[i].strftime("%Y/%m") for i in tick])
a.set_title("ドル円 日足と金利(実験)\n値段が20日平均より上 かつ 金利が20日平均より上 → 買い。両方下 → 売り。合わない時は持たない", fontsize=14)
fig.text(0.5, 0.975, "観測専用 / READY通知不可 / 売買未使用", ha="center", fontsize=16, color="white", backgroundcolor="#b00000")
fig.text(0.01, 0.012, "実験(ファンダメンタルの別の方法。王道ではない。study_gate 未通過・絵は未承認)。金利は次の日から使用。スワップは含まない。", fontsize=11)
fig.tight_layout(rect=(0, 0.03, 1, 0.955))
fig.savefig(OUT / "rates_y5.png", dpi=100)
