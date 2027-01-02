"""python -B pictures.py  daily chart of the window, coloured by the position of R1 and R6."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import trend as T

F = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
fm.fontManager.addfont(F); plt.rcParams["font.family"] = fm.FontProperties(fname=F).get_name()
OUT = HERE.parents[1] / "docs/research/round85"
Y = pd.read_csv(HERE / "tables/years.csv")
DB = T.DB
keep = (DB["end"] > np.datetime64(T.START)) & (DB["start"] < np.datetime64(T.CUT))
ix = np.flatnonzero(keep)
dates = pd.DatetimeIndex(DB["end"][ix]).normalize()
ST = T.states()
for rule, file, title in (("R1", "R1_owner_daily.png", "あなたの向きの決まり(日足)"),
                          ("R6", "R6_sma20.png", "よくある決まり(20日の平均線より上なら買い・下なら売り)")):
    ch = T.changes(*ST[rule]); mi = np.array([i for i, _ in ch]); ps = np.array([s for _, s in ch])
    # position held during each day = position at the last minute of that day
    last = np.searchsorted(T.t, DB["end"][ix]) - 1
    pos = ps[np.clip(np.searchsorted(mi, last, side="right") - 1, 0, None)]
    col = np.where(pos > 0, "#d62728", np.where(pos < 0, "#1f77b4", "#999999"))
    fig, ax = plt.subplots(figsize=(16, 8))
    x = np.arange(len(ix))
    ax.vlines(x, DB["l"][ix], DB["h"][ix], color=col, lw=0.8)
    o, c = DB["o"][ix], DB["c"][ix]
    ax.bar(x, np.maximum(np.abs(c - o), 0.05), bottom=np.minimum(o, c), color=col, width=0.7)
    y = Y[Y.rule == rule].set_index("year")
    cut = int(np.searchsorted(dates, pd.Timestamp("2023-02-01")))
    ax.axvline(cut - 0.5, color="black", ls="--", lw=1)
    for k, (lab, a) in enumerate((("1年目", 0), ("2年目", cut))):
        r = y.loc[f"y{k+1}"]
        ax.text(a + 3, DB["h"][ix].max() + 1.0, f"{lab}: {r.pips:+,.0f} pips(月 {r.per_month:+.0f})  途中の一番の減り {r.maxdd:,.0f} pips", fontsize=13)
    tick = [i for i in range(len(x)) if i == 0 or dates[i].quarter != dates[i-1].quarter]
    ax.set_xticks(tick); ax.set_xticklabels([dates[i].strftime("%Y/%m") for i in tick])
    ax.set_ylim(DB["l"][ix].min() - 1, DB["h"][ix].max() + 3)
    ax.set_title(f"ドル円 日足  {title}\n赤 = 買いで持つ / 青 = 売りで持つ / 灰 = 持たない", fontsize=15)
    ax.set_ylabel("円")
    fig.text(0.5, 0.965, "観測専用 / READY通知不可 / 売買未使用", ha="center", fontsize=16, color="white", backgroundcolor="#b00000")
    fig.text(0.01, 0.012, "実験(study_gate 未通過・絵は未承認)。スワップは含まない。目安: 月 1,100 pips。", fontsize=11)
    fig.tight_layout(rect=(0, 0.03, 1, 0.945))
    fig.savefig(OUT / file, dpi=100); plt.close(fig)
    print(OUT / file)
