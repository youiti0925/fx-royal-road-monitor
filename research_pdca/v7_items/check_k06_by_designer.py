"""実験。観測専用 / READY通知不可 / 売買未使用。
設計役(AI)が自分で作った確かめ。K06(急落中は入らない)を、1分足から別の計算で数え直し、絵を描く。勝ち負けは見ない。
python -B check_k06_by_designer.py OUT_DIR"""
import sys, glob, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
R = "/home/user/fx-royal-road-monitor/"
OUT = sys.argv[1]
fs = [f.fname for f in fm.fontManager.ttflist if any(k in f.name for k in ("IPA", "Noto Sans CJK", "TakaoGothic", "VL Gothic"))]
if fs: plt.rcParams["font.family"] = fm.FontProperties(fname=fs[0]).get_name()
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1_old/USDJPY_m1_2021*.csv.gz") + glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = [c for c in m.columns if "time" in c.lower() or "date" in c.lower()][0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["o", "h", "l", "c"]]
def rs(rule):
    x = m.resample(rule, label="right", closed="left").agg(dict(o="first", h="max", l="min", c="last")).dropna(); return x   # index = 閉じた時刻
H1, H4 = rs("1h"), rs("4h")
tr = np.maximum(H4.h - H4.l, np.maximum((H4.h - H4.c.shift()).abs(), (H4.l - H4.c.shift()).abs()))
atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
d = pd.read_csv(R + "research_pdca/v6_three_ways/tables/breaks_fixed.csv", comment="#", keep_default_na=False)
rows = []
for _, r in d.iterrows():
    T = pd.Timestamp(r.e1_time_utc or r.break_time_utc)
    h = H1[H1.index <= T]; w = h[h.index > h.index[-1] - pd.Timedelta(hours=24)]
    A = atr[atr.index <= h.index[-1] - pd.Timedelta(hours=24)].iloc[-1]
    fall = max((w.h.iloc[:j + 1].max() - w.l.iloc[j]) for j in range(len(w))); rise = max((w.h.iloc[j] - w.l.iloc[:j + 1].min()) for j in range(len(w)))
    st = ("急落" if fall >= rise else "急騰") if max(fall, rise) / A >= 3 else "なし"
    rows.append(dict(id=r.id, side=r.side, T=T, fall_pips=100 * fall, rise_pips=100 * rise, atr_pips=100 * A, fall_atr=fall / A, rise_atr=rise / A, state=st, n_h1=len(w), mine="×" if st == "急落" else "○", table=r.e1_ans_K06))
o = pd.DataFrame(rows); o.to_csv(OUT + "/k06_mine.csv", index=False)
print("違う行", (o.mine != o.table).sum(), o[o.mine != o.table][["id", "side", "fall_atr", "rise_atr", "state", "n_h1", "table"]].to_string())
print(o.state.value_counts().to_dict()); print(o.sort_values("fall_atr", ascending=False).head(8)[["id", "side", "T", "fall_pips", "atr_pips", "fall_atr", "rise_atr", "state", "table"]].to_string())
print(o.sort_values("rise_atr", ascending=False).head(5)[["id", "side", "T", "rise_pips", "atr_pips", "fall_atr", "rise_atr", "state", "table"]].to_string())
for i in sys.argv[2:]:  # 絵
    r = o[o.id == i].iloc[0]; h = H1[H1.index <= r["T"]].iloc[-72:]
    fig, ax = plt.subplots(figsize=(11, 5.5), dpi=80)
    for k, (t, b) in enumerate(h.iterrows()):
        col = "green" if b.c >= b.o else "red"; ax.plot([k, k], [b.l, b.h], color=col, lw=.8); ax.add_patch(plt.Rectangle((k - .3, min(b.o, b.c)), .6, abs(b.c - b.o) or .002, color=col))
    n = len(h); ax.axvspan(n - 24.5, n - .5, color="gray", alpha=.15)
    w = h.iloc[-24:]; j = max(range(len(w)), key=lambda j: w.h.iloc[:j + 1].max() - w.l.iloc[j]); i0 = int(np.argmax(w.h.iloc[:j + 1].values))
    ax.plot([n - 24 + i0, n - 24 + j], [w.h.iloc[i0], w.l.iloc[j]], color="blue", lw=2)
    ax.set_xticks(range(0, n, 12)); ax.set_xticklabels([(t + pd.Timedelta(hours=9)).strftime("%m/%d %H:%M") for t in h.index[::12]])
    ax.set_title(f"{i} {r['side']} {(r['T'] + pd.Timedelta(hours=9)):%Y-%m-%d %H:%M}(日本時間) 1時間足。灰色=直近24時間。青=一番大きい下げ {r['fall_pips']:.0f}pips = 4時間足ATR {r['atr_pips']:.0f}pips の {r['fall_atr']:.2f} 倍(上げ {r['rise_atr']:.2f} 倍)\n"
                 f"状態={r['state']} → K06 {r['mine']}(表 {r['table']})。3倍以上の下げで急落。実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは見ていない", fontsize=9)
    fig.tight_layout(); fig.savefig(f"{OUT}/K06_{i}.png"); plt.close(fig)
