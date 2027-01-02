"""実験・観測専用。D64 の残りの絵 FX_12: K22 水平 ×(R0669 X0693)と 三つの山・底(R0018 R0033)。入る時刻より後の足は描かない。勝ち負けは読まない。
python3 -B code/step_fx_pic12.py  -> docs/research/v7_scenes/step_fx/FX_12_v3.png(もうあれば止まる)"""
import importlib.util, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_fx/FX_12_v3.png"
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
if OUT.exists(): raise SystemExit("もうある(同じ名前は上書きしない)")
B = L("fx12b", "step_ck_build.py"); FA = L("fx12fa", "step_cg_facts.py"); d = B.F.load(B.BI.CACHE)
rd = lambda f: pd.read_csv(H / "tables" / f, comment="#", dtype=str, keep_default_na=False).drop_duplicates("id").set_index("id")
dl, ck, main = rd("step_dl2_detail.csv.gz"), rd("step_ck_items3.csv.gz"), rd("step_dw7_main.csv.gz")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
JA = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足"}
jst = lambda t: (pd.Timestamp(t) + pd.Timedelta(hours=9)).strftime("%m-%d %H:%M")
fig, axes = plt.subplots(4, 1, figsize=(14, 19), dpi=80)
def bars(ax, tf, n, a):
    o, h, l, c = (v[a:n] for v in d.arr[tf])
    for j in range(len(o)):
        col = "#2e9e4f" if c[j] >= o[j] else "#d63a32"
        ax.plot([j, j], [l[j], h[j]], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .34, min(o[j], c[j])), .68, max(abs(c[j] - o[j]), .002), color=col))
    xs = list(range(0, len(o), max(1, len(o) // 8))); ax.set_xticks(xs); ax.set_xticklabels([jst(d.end[tf][a + j]) for j in xs], fontsize=8)
    return len(o)
for ax, i in zip(axes, ("R0669", "X0693", "R0018", "R0033")):
    r = main.loc[i]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); tf = dl.at[i, "足_場"]; sg = 1 if r["向き"] == "買い" else -1; px = float(r["入る値段"])
    n = d.n_at(tf, T); assert d.end[tf][n - 1] <= T
    n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1]); A = float(d.X["atr"]["M5"][n5 - 1])
    head = f"{i}  {r['向き']}  {JA[tf]}  入る {jst(T)}(日本時間) 値段 {px:.3f}  5分足の普段の大きさ 1本 = {100 * A:.1f} pips"
    if i in ("R0669", "X0693"):
        P = [float(p) for p in B.BI2.level_px(d, T)]; q = min(P, key=lambda p: abs(p - now)); k = abs(q - now) / A
        assert round(k, 2) == float(dl.at[i, "K22_水平の線_距離_5分ATR"]), (i, k)
        a = max(0, n - 120); m = bars(ax, tf, n, a)
        ax.axhline(q, color="#b26b00", lw=1.8); ax.text(0, q, f"一番近い水平の線 {q:.3f}", color="#7a4a00", fontsize=11, va="bottom")
        ke = abs(q - px) / A
        ax.annotate("", (m + 2, q), (m + 2, px), arrowprops=dict(arrowstyle="<->", color="#555"))
        ax.text(m + 3, (q + px) / 2, f"{ke:.2f} 本分\n({100 * abs(q - px):.1f} pips)", fontsize=10, va="center")
        title = f"{head}\n入る値段から水平の線までは普段の大きさの {ke:.2f} 本分。\n○× は直前の 5分足の終値 {now:.3f} からの {k:.2f} 本分で決める。2 本より遠いので「水平の線が近い」は ×(古い記録の列。\n今の K22 の答え {ck.at[i, 'K22']} は斜めの線で決めた物)"
        ax.set_xlim(-2, m + 12)
    else:
        te = FA.triple(d, T, tf, -sg); assert te and te["name"] == dl.at[i, "K38_三つの型"], (i, te)
        a = max(0, te["pts"][0] - 30); m = bars(ax, tf, n, a); top = sg < 0
        for no, q in enumerate(te["pts"], 1):
            v = float(d.arr[tf][1 if top else 2][q])
            ax.annotate(f"{no}  {v:.3f}", (q - a, v), xytext=(0, 14 if top else -14), textcoords="offset points", ha="center", va="bottom" if top else "top", fontsize=12, fontweight="bold", color="#6a1fb0", arrowprops=dict(arrowstyle="->", color="#6a1fb0"))
        ax.plot([te["pts"][0] - a, m], [te["neck_px"]] * 2, color="#b26b00", lw=1.6); ax.text(te["pts"][0] - a, te["neck_px"], f"首の線 {te['neck_px']:.3f}", color="#7a4a00", fontsize=10, va="top" if top else "bottom")
        title = (f"{head}\n{te['name']}(古い記録の列。はっきり {dl.at[i, 'K38_三つの型_はっきり']}: 左で一番外 {te['extreme']}、首の線を抜けた {'○' if te['broke'] else '×'})。"
                 f"今の K38 は「{ck.at[i, 'K38_name']}」を見て {ck.at[i, 'K38']}")
        lo, hi = ax.dataLim.y0, ax.dataLim.y1; ax.set_ylim(lo - (hi - lo) * .15, hi + (hi - lo) * .15); ax.set_xlim(-2, m + 8)
    ax.plot([m], [px], marker="<", color="black", ms=10); ax.text(m + 1, px, "入る", fontsize=10, va="center")
    ax.set_title(title, loc="left", fontsize=11)
fig.suptitle("実験・観測専用(入ってよいではない)。緑=上げ・赤=下げ。時刻は日本時間。右端が入る所で、その先の足は描いていない", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, .985)); fig.savefig(OUT); print(OUT)
