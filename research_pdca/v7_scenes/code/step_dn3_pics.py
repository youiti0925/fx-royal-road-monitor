"""実験。観測専用 / READY通知不可 / 売買未使用。手順DN3 の絵: K34 の深さ 1.0〜2.0 ATR の二つの山・底 12 場面(主、同じ山は1回、id の sha256 順)。勝ち負けは読まない。入る時刻より後は描かない。
python -B code/step_dn3_pics.py -> docs/research/v7_scenes/step_dn3/DN3_K34_0n.png(上書きしない)"""
import hashlib
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

sp = importlib.util.spec_from_file_location("dn3b", HERE / "code/step_dn3_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
np, pd, rd, read = B.np, B.pd, B.rd, B.read
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
FOOT = {"M5": "5分足", "M15": "15分足"}
OUT = ROOT / "docs/research/v7_scenes/step_dn3"; OUT.mkdir(parents=True, exist_ok=True)
X = rd("step_dn3_k34.csv.gz"); M = rd("step_dw5_main.csv.gz").set_index("id")
X = X[(X.数える組 == "主") & (X.depth_atr.astype(float) >= 1.0) & (X.depth_atr.astype(float) < 2.0)].copy()
X["h"] = [hashlib.sha256(i.encode()).hexdigest() for i in X.id]
X = X.sort_values("h").drop_duplicates(["型の足", "a_t", "b_t"])
print("候補(違う山)", len(X)); X = X.head(12); assert len(X) == 12
d = B.context()
for p in (1, 2):
    fig, axes = plt.subplots(3, 2, figsize=(14, 12), dpi=80)
    for ax, (_, r) in zip(axes.flat, X.iloc[(p - 1) * 6:p * 6].iterrows()):
        m = M.loc[r.id]; tf = r.型の足; T = np.datetime64(m["入る時刻_utc"][:16], "ns"); sg = 1 if m["向き"] == "買い" else -1
        q = B.double(d, T, tf, r.型); n = d.n_at(tf, T); o, h, l, c = d.arr[tf]; end = d.end[tf]
        a = max(0, q["a"] - 40); w = n - a
        for k in range(w):
            j = a + k; col = "#c62828" if c[j] >= o[j] else "#1565c0"
            ax.plot([k, k], [l[j], h[j]], color=col, lw=.8); ax.add_patch(plt.Rectangle((k - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), .001), color=col))
        top = q["top"]
        for name, j, v in (("1", q["a"], q["a_px"]), ("2", q["b"], q["b_px"])):
            ax.annotate(name, (j - a, v), xytext=(0, 8 if top else -8), textcoords="offset points", ha="center", va="bottom" if top else "top", fontsize=13, fontweight="bold")
        ax.plot([q["a"] - a, w], [q["neck_px"]] * 2, color="#b26b00", lw=1.6); ax.text(q["a"] - a, q["neck_px"], "間の端(首)", color="#b26b00", fontsize=9, va="top" if top else "bottom")
        px, sl, tp = float(m["入る値段"]), float(m["損切り"]), float(m["利確"])
        ax.plot([w - 1], [px], marker=">", color="black", ms=8); ax.text(w + .5, px, f"入る時刻の値段 {px:.3f}", fontsize=8, va="center")
        ax.set_xlim(-1, w + max(12, w * .25))
        ticks = sorted({int(j) for j in np.linspace(0, w - 1, 4)}); ax.set_xticks(ticks); ax.set_xticklabels([str(end[a + j])[5:16].replace("T", " ") for j in ticks], fontsize=8)
        day = m["入る時刻_utc"][:10]
        ax.set_title(f"{r.id}  {m['向き']}で入る  {r.型}({FOOT[tf]})  {day} {m['入る時刻_utc'][11:16]} UTC\n{picture_gate.headline(sg, px, sl, tp)}", fontsize=10)
        ax.text(.995, .01, f"深さ {float(r.depth_atr):.2f}ATR・{float(r.depth_pips):.1f}pips", transform=ax.transAxes, ha="right", va="bottom", fontsize=7, color="#666")
        # 日付の確かめ: 描いた足と題の日付
        first, last = str(end[a])[:16], str(end[n - 1])[:16]
        assert last <= m["入る時刻_utc"][:16].replace(" ", "T") and str(end[q["a"]])[:16] == r.a_t and str(end[q["b"]])[:16] == r.b_t
        print(f"DN3_K34_{p:02d} {r.id} 題 {day} {m['入る時刻_utc'][11:16]} 足 {first}〜{last} 山 {r.a_t} {r.b_t} 日付が合う={last[:10] == day}")
    fig.suptitle(f"DN3_K34_{p:02d}  実験・観測専用・入ってよいではない  二つの山・底の「間の振れ」がはっきりしているかを見る(入る時刻より後は描いていない)", fontsize=12)
    fig.tight_layout()
    path = OUT / f"DN3_K34_{p:02d}.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); print(path.name, path.stat().st_size)
