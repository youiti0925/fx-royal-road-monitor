"""実験。観測専用 / 売買未使用。本物の主 4 場面に、入る前の 5 分足・主の入る所と損切りと利確・S の損切り・主の入る時刻までの E の入る所を描く。入った後は描かない。
python3 -B step_ix_bsbe_pics.py  -> docs/research/v7_scenes/step_ix/IX_BSBE_01.png(同じ名前があれば止まる)"""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location("ix_bsbe", HERE / "step_ix_bsbe.py"); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
G = M.picture_gate
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": ["DejaVu Sans", "IPAGothic"], "axes.unicode_minus": False, "font.size": 9})
OUT = M.ROOT / "docs/research/v7_scenes/step_ix/IX_BSBE_01.png"
COL = dict(S1="#8c564b", S2="#1f77b4", S3="#9467bd", S4="#e377c2", S6="#7f7f7f", S7="#bcbd22", S8="#17becf", S9="#ff7f0e")
NAME = dict(S1="戻り78.6%の外", S2="線から0.5ATR外", S3="型の後ろの山の外", S4="1分の底の外", S6="直近2日の端の外", S7="同じ幅", S8="節目の外", S9="横ばいの端の外")
JST = np.timedelta64(9, "h")

P = M.load_real(); Q = M.real_q(P)
X = pd.read_csv(M.OUT, comment="#", dtype=str, keep_default_na=False).set_index("id")
rng = np.random.default_rng(20270102); pick = []
for cond in (lambda r, q: r["S3_状態"] == "使う", lambda r, q: r["S8_状態"] == "使う", lambda r, q: r["S1_状態"] == "使う", lambda r, q: q["kind"] == "斜め" and r["S9_状態"] == "使う"):
    c = [q for q in Q if q["形"] == "e2" and cond(X.loc[q["id"]], q) and q["id"] not in [p["id"] for p in pick]]
    pick.append(c[int(rng.integers(len(c)))])

fig, axes = plt.subplots(2, 2, figsize=(15, 10.5))
m5 = P.B["M5"]
for ax, q in zip(axes.ravel(), pick):
    r = X.loc[q["id"]]; s = q["s"]; n = int(np.searchsorted(m5["end"], M.NS(q["T"]), "right")); a = n - 60
    for i, j in enumerate(range(a, n)):
        o, h, l, c = (m5[k][j] for k in "ohlc"); col = "green" if c >= o else "red"
        ax.plot([i, i], [l, h], color=col, lw=.8); ax.add_patch(plt.Rectangle((i - .35, min(o, c)), .7, max(abs(c - o), .001), color=col))
    N = n - a
    ax.plot(range(N), [q["線"](P, j) for j in range(a, n)], color="black", lw=1, ls=":")
    words = []
    lo, hi = m5["l"][a:n].min(), m5["h"][a:n].max(); span = max(hi - lo, abs(q["tp"] - q["stop"]))
    y0, y1 = min(lo, q["stop"], q["tp"]) - .35 * span, max(hi, q["stop"], q["tp"]) + .35 * span
    for px, word, col, ls in ((q["E"], G.IF_WORDS["入る"], "black", "-"), (q["stop"], G.IF_WORDS["損切り"] + "(主)", "red", "-"), (q["tp"], G.IF_WORDS["利確"] + "(主)", "green", "-")):
        ax.axhline(px, color=col, lw=1.4, ls=ls); ax.text(N + 1, px, f"{word} {px:.3f}", fontsize=8, color=col, va="center")
    for name, col in COL.items():
        if r[name + "_状態"] != "使う": words.append(f"{name} {NAME[name]}: {r[name + '_状態']}"); continue
        v = float(r[name + "_損切り"]); flag = "" if r[name + "_2倍"] == "○" else " [2倍に足りない]"
        words.append(f"{name} {NAME[name]}: {v:.3f} (主より{float(r[name + '_幅の差pips']):+.1f}pips){flag}")
        if y0 < v < y1: ax.plot([0, N], [v, v], color=col, lw=1, ls="--"); ax.text(0 + list(COL).index(name) * 6.5, v, name, color=col, fontsize=8, va="bottom")
        else: words[-1] += " [枠の外]"
    words.append(f"S5 終値で切る: 保険 {float(r['S5_保険の損切り']):.3f}")
    got = []
    for name in ("E1", "E2", "E3", "E4", "E6", "E8"):
        if r[name + "_状態"] != "入る" or M.NS(r[name + "_時刻"]) >= M.NS(q["T"]) : continue
        k = int(np.searchsorted(m5["end"], M.NS(r[name + "_時刻"]), "right")) - a
        if 0 <= k < N: ax.plot(k, float(r[name + "_値段"]), marker="^" if s > 0 else "v", color="blue", ms=7); ax.annotate(name, (k, float(r[name + "_値段"])), fontsize=8, color="blue", xytext=(2, -10 - 8 * (len(got) % 3)), textcoords="offset points")
        got.append(f"{name} {float(r[name + '_値段']):.3f}")
    words.append("主より前に入る形(青▲▼): " + (", ".join(got) or "無し"))
    ax.text(.005, .99, "\n".join(words), transform=ax.transAxes, fontsize=7.2, va="top", bbox=dict(fc="white", ec="none", alpha=.75))
    ax.set_ylim(y0, y1 + .75 * (y1 - y0)); ax.set_xlim(-1, N + 22)
    ticks = list(range(0, N, 12)); ax.set_xticks(ticks); ax.set_xticklabels([pd.Timestamp(m5["end"][a + i] + JST).strftime("%m/%d %H:%M") for i in ticks], fontsize=7)
    ax.set_title(f"{q['id']} {'買い' if s > 0 else '売り'} {q['name']}  {pd.Timestamp(M.NS(q['T']) + JST):%Y-%m-%d %H:%M}(日本時間)\n{G.headline(s, q['E'], q['stop'], q['tp'])}", fontsize=9)
fig.suptitle(f"{G.NOTICE}。5分足・入る前まで。点線=場面の線。赤・緑の実線=主の損切り・利確、破線=別の損切りの形(損切りの形では利確は主のまま)", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, .97))
if OUT.exists(): raise SystemExit("同じ名前の絵がある: 新しい名前(_v2)にする")
fig.savefig(OUT, dpi=int(sys.argv[1]) if len(sys.argv) > 1 else 100)
print(OUT, OUT.stat().st_size, [q["id"] for q in pick])
