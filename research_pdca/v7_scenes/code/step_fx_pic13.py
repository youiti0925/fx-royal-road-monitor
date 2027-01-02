"""実験・観測専用。D64 の残りの絵 FX_13: K38 の三つの型 ○(X3856)と ×(R0929 崩れた型)。入る時刻より後の足は描かない。勝ち負けは読まない。
python3 -B code/step_fx_pic13.py [出力の道]  -> docs/research/v7_scenes/step_fx/FX_13.png(もうあれば止まる)"""
import importlib.util, sys, textwrap
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/research/v7_scenes/step_fx/FX_13.png"
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
if OUT.exists(): raise SystemExit("もうある(同じ名前は上書きしない)")
B = L("fx13b", "step_ck_build.py"); FA = L("fx13fa", "step_cg_facts.py"); d = B.F.load(B.BI.CACHE)
rd = lambda f: pd.read_csv(H / "tables" / f, comment="#", dtype=str, keep_default_na=False).drop_duplicates("id").set_index("id")
ck, main = rd("step_ck_items3.csv.gz"), rd("step_dw7_main.csv.gz")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
jst = lambda t: (pd.Timestamp(t) + pd.Timedelta(hours=9)).strftime("%m-%d %H:%M")
fig, axes = plt.subplots(2, 1, figsize=(14, 13), dpi=80)
tf = "M15"
for ax, i, want in zip(axes, ("X3856", "R0929"), ("○", "×")):
    r = main.loc[i]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1; px = float(r["入る値段"]); assert sg > 0
    assert ck.at[i, "K38"] == want and ck.at[i, "K38_name"] == "三つの底", (i, ck.at[i, "K38"], ck.at[i, "K38_name"])
    te = FA.triple(d, T, tf, -sg); assert te and te["name"].startswith("三つの底"), (i, te)
    n = d.n_at(tf, T); assert d.end[tf][n - 1] <= T
    o, h, l, c = d.arr[tf]; a = max(0, te["pts"][0] - 40); m = n - a
    for j in range(m):
        k = a + j; col = "#2e9e4f" if c[k] >= o[k] else "#d63a32"
        ax.plot([j, j], [l[k], h[k]], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .34, min(o[k], c[k])), .68, max(abs(c[k] - o[k]), .002), color=col))
    xs = list(range(0, m, max(1, m // 8))); ax.set_xticks(xs); ax.set_xticklabels([jst(d.end[tf][a + j]) for j in xs], fontsize=8)
    for no, q in enumerate(te["pts"], 1):
        v = float(l[q])
        ax.annotate(f"{no}\n{v:.3f}", (q - a, v), xytext=(0, -20), textcoords="offset points", ha="center", va="top", fontsize=12, fontweight="bold", color="#6a1fb0", arrowprops=dict(arrowstyle="->", color="#6a1fb0"))
    neck = te["neck_px"]; x0 = te["pts"][0] - a
    ax.plot([x0, m], [neck] * 2, color="#b26b00", lw=1.6); ax.text(x0 - 1, neck, f"首の線 {neck:.3f}", color="#7a4a00", fontsize=11, va="center", ha="right")
    low = float(min(l[q] for q in te["pts"])); e = te["pts"][2]
    up = next((k for k in range(e + 1, n) if c[k] > neck), None); dn = next((k for k in range(e + 1, n) if up is not None and k > up and c[k] < low - FA.read.TOUCH), None)
    head = f"{i}  {r['向き']}  15分足  三つの底  K38 {want}   入る {jst(T)}(日本時間) 値段 {px:.3f}"
    if want == "○":
        assert up is None and dn is None and te["extreme"] == "○", (i, up, dn, te)
        head += f"\n1 の左 {FA.BU.SIDE_BARS} 本から 3 までに、一番低い底 {low:.3f} より下の値段は無い(一番外)。首の線はまだ上で抜けていない。型は生きている。"
        why_extra = ""
    else:
        assert up is not None and dn is not None, (i, up, dn)
        ax.plot([e - a, m], [low] * 2, color="#c00000", lw=1.2, ls="--"); ax.text(m + .6, low, f"一番低い底\n{low:.3f}", color="#c00000", fontsize=11, va="center")
        for k, word, dy in ((up, "A 首の線の上で閉じた", 38), (dn, "B その後 一番低い底より下で閉じた", -48)):
            ax.annotate(f"{word}\n{jst(d.end[tf][k])}  {c[k]:.3f}", (k - a, float(c[k])), xytext=(-40 if dy > 0 else -110, dy), textcoords="offset points", ha="center", fontsize=11, fontweight="bold", color="#c00000", arrowprops=dict(arrowstyle="->", color="#c00000"))
        head += "\nA で首の線を上へ抜けた後、B で底を割った。型が崩れたので ×。"
    ax.plot([m], [px], marker="<", color="black", ms=10); ax.text(m + 1, px, "入る", fontsize=10, va="center")
    lo, hi = ax.dataLim.y0, ax.dataLim.y1; ax.set_ylim(lo - (hi - lo) * .22, hi + (hi - lo) * .12); ax.set_xlim(-2, m + 8)
    ax.set_title(head, loc="left", fontsize=12)
    ax.text(0, -0.09, textwrap.fill(f"K38 の理由の文: {ck.at[i, 'K38_理由']}", 84), transform=ax.transAxes, fontsize=11, va="top")
fig.suptitle("実験・観測専用(入ってよいではない)。緑=上げ・赤=下げ。時刻は日本時間。右端が入る所で、その先の足は描いていない", fontsize=12)
fig.tight_layout(rect=(0, 0.03, 1, .98), h_pad=6); fig.savefig(OUT); print(OUT)
