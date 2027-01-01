"""実験。観測専用 / 売買未使用。手順DC の絵: K57_fix の ○ 2・× 2(くじ)。1時間足。入る時刻までに閉じた足だけ。python -B step_dc_pics.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("dcp_cy", HERE / "code/step_cy_pics.py"); M = _load("dcp_cols", HERE / "code/step_dc_cols.py")
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import picture_gate as gate  # 2倍に足りない場面を「入る」と描かせない(共通の門を直に使う)
plt, np, pd = P.plt, M.np, M.pd
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_dc"

X = pd.read_csv(HERE / "tables/step_dc_cols.csv.gz", dtype=str, keep_default_na=False)
rng = np.random.default_rng(20270101)
picks = [i for k in ("○", "×") for i in rng.choice(X[X.K57_fix == k].id.tolist(), 2, replace=False)]
R = {q["id"]: q for q in M.rows()}; d = M.A.load()[2]; OUT.mkdir(parents=True, exist_ok=True)
for no, i in enumerate(picks, 1):
    q = R[i]; r = X[X.id == i].iloc[0]; T = np.datetime64(q["T"], "ns"); sg, E, stop, tp = q["sg"], q["E"], q["stop"], q["tp"]
    info = M.B5.count5(d, T, "H1", tp, None, sg, "H1")[1][("1", "k05")][0]
    o, h, l, c = d.arr["H1"]; end = d.end["H1"]; n = d.n_at("H1", T)
    a = max(0, min([n - 180] + [x[0]["first"] - 10 for x in info])); a = max(a, n - 900)
    fig, ax = plt.subplots(figsize=(13, 6))
    for k, j in enumerate(range(a, n)):
        col = "#d62728" if c[j] >= o[j] else "#1f77b4"; ax.plot([k, k], [l[j], h[j]], color=col, lw=.6, zorder=2)
        ax.add_patch(plt.Rectangle((k - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), 2e-4), color=col, zorder=2))
    m = n - a
    ax.axhline(E, color="#000000", lw=1.1, label=f"{gate.entry_label(sg, E, stop, tp)} {E:.3f}")
    ax.axhline(stop, color="#e60000", lw=1.1, label=f"損切り {stop:.3f}")
    ax.axhline(tp, color="#2ca02c", lw=1.6, label=f"利確の壁 {tp:.3f}")
    ax.plot([], [], " ", label=f"  {r['利確の壁の種類']}")
    if r["値幅測定の値段"]:
        mm = float(r["値幅測定の値段"]); ax.axhline(mm, color="#9467bd", lw=1.4, ls="--", label=f"値幅測定 {mm:.3f}({r['利確と値幅測定']})")
    else: ax.plot([], [], " ", label="値幅測定: 型が無い")
    seen = [x for x in info if x[0]["first"] >= a]
    ax.plot([x[0]["first"] - a for x in seen], [tp] * len(seen), "o", ms=11, mfc="none", mec="#ff7f0e", mew=1.8, ls="none", label=f"止め {len(info)} 回(丸は {len(seen)} 個)")
    ax.plot([m], [E], "D", color="#000000", ms=6, ls="none", label="入る分の値段")
    step = max(1, m // 7); ax.set_xticks(range(0, m, step)); ax.set_xticklabels([str(end[a + j])[5:16].replace("T", " ") for j in range(0, m, step)], fontsize=8)
    ax.set_xlim(-2, m + 3); ax.legend(loc="center left", bbox_to_anchor=(1.005, .5), fontsize=9, frameon=False)
    four = " ".join(f"{nm}{r[c_]}" for c_, nm in (("K23_上で引ける", "上で引ける"), ("K23_止め3回以上", "止め3回以上"), ("K23_キリ番", "キリ番"), ("K23_抜け3回未満", "抜け3回未満")))
    ax.set_title(f"1時間足(UTC・閉じた足だけ)  {gate.headline(sg, E, stop, tp)}\nK57_fix {r['K57_fix']}   壁の4条件 {r['K23_何個']}個: {four}", fontsize=10, loc="left")
    fig.suptitle(f"実験・観測専用・入ってよいではない   DC_K57_{no:02d}  {i}  {'買い' if sg > 0 else '売り'}  入る {q['T']}", fontsize=11)
    fig.tight_layout(); p = OUT / f"DC_K57_{no:02d}.png"; fig.savefig(p, dpi=85); plt.close(fig); print(p.name, i, r.K57_fix, p.stat().st_size)
