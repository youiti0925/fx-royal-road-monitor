"""実験。観測専用 / READY通知不可 / 売買未使用。手順BS(4): プログラムが型と読んだ場面を、型の名前を書かずに絵にする。
型ごとに乱数で最大3つ(同じ山谷の重なりは1つ)。番号は混ぜる。場面の時刻より後の足は描かない。名前は tables/step_bs_answers.csv。"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bs"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod); return mod


BI = _load("v7bspbi", HERE / "code/step_bi_table.py")
F, read, np, pd = BI.F, BI.read, BI.np, BI.pd
F.setup(); plt = F.plt
r_ = lambda p, c: pd.read_csv(TAB / p, comment="#", dtype=str, keep_default_na=False, usecols=c)
X = r_("step_bi_table.csv.gz", ["id", "time_utc", "side", "tf", "k38_name"]).merge(r_("step_bi2_table.csv.gz", ["id", "k38_name_slope", "k38_lines"]), on="id", validate="one_to_one")
NECK = ["二つの山", "二つの底", "三尊", "逆三尊"]; LINES = ["対称三角", "上昇三角", "下降三角", "上昇ウェッジ", "下降ウェッジ", "上昇フラッグ", "下降フラッグ"]


def shape(d, x, kind):
    """型を読み直して、描く点と線を返す。表の名前と合わなければ None。"""
    T = np.datetime64(x.time_utc, "ns"); tf = x.tf; n = d.n_at(tf, T)
    if kind in NECK:
        key = "tops" if kind in ("二つの山", "三尊") else "bottoms"; q = read.necks(d, T, tf)[key]
        if q["name"] != kind: return None
        t = lambda v: str(v)[:16]
        P = [int(p) for p in read.pivots(d, tf)[0 if key == "tops" else 1]]
        a = next(p for p in P if t(d.end[tf][p]) == t(q["a_t"])); b = next(p for p in P if t(d.end[tf][p]) == t(q["b_t"]))
        pts = sorted(p for p in P if a <= p <= b); col = d.arr[tf][1 if key == "tops" else 2]; opp = d.arr[tf][2 if key == "tops" else 1]
        necks = [u + 1 + int((np.argmin if key == "tops" else np.argmax)(opp[u + 1:v])) for u, v in zip(pts, pts[1:])]
        return dict(n=n, left=a, points=[(p, float(col[p])) for p in pts], necks=[(p, float(opp[p])) for p in necks], neck_px=float(q["neck_px"]), lines=[], key=(tf, a, b))
    q = read.pattern(d, T, tf)
    if x.k38_lines.startswith("型の2本"): U, Dn = q.get("U"), q.get("Dn")
    else:
        L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, q); U, Dn = L["upper"][0]["ln"], L["lower"][0]["ln"]
    if U is None: return None
    pts = [(int(k), float(d.arr[tf][j][int(k)])) for ln, j in ((U, 1), (Dn, 2)) for k in (ln[0], ln[2], *ln[4])]
    return dict(n=n, left=min(U[0], Dn[0]), points=pts, necks=[], neck_px=None, lines=[U, Dn], key=(tf, int(U[0]), int(U[2]), int(Dn[0]), int(Dn[2])))


def pick(d):
    rng = np.random.RandomState(20270111); got = []
    for kind in NECK + LINES:
        pool = X[X.k38_name == kind] if kind in NECK else X[X.k38_name_slope == kind]
        seen = []; 
        for i in rng.permutation(len(pool)):
            x = next(pool.iloc[[i]].itertuples(index=False)); s = shape(d, x, kind)
            if s is None: continue
            if any(s["key"][0] == k[0] and abs(s["key"][1] - k[1]) < 60 for k in seen): continue      # 同じ型の重なりは取らない
            seen.append(s["key"]); got.append((kind, x, s))
            if len(seen) == 3: break
    return [got[i] for i in rng.permutation(len(got))]


def draw(d, ax, no, x, s):
    tf = x.tf; n = s["n"]; a = max(0, min(s["left"] - 15, n - 60)); o, h, l, c = (v[a:n] for v in d.arr[tf])
    t = np.arange(len(c)); col = np.where(c >= o, "#d62728", "#1f77b4")
    ax.vlines(t, l, h, color=col, lw=.7); ax.vlines(t, np.minimum(o, c), np.maximum(o, c) + 1e-4, color=col, lw=2.4 if len(c) < 130 else 1.4)
    for ln in s["lines"]:
        u = np.arange(ln[0], n + 1); ax.plot(u - a, [read.v6h.at(ln, int(k)) for k in u], color="black", lw=1.2)
    if s["neck_px"] is not None:
        ax.hlines(s["neck_px"], s["points"][0][0] - a, len(c), color="#9467bd", ls="--", lw=1.2); ax.text(len(c), s["neck_px"], "首", color="#9467bd", fontsize=10, va="center")
    for p, px in s["points"]: ax.plot(p - a, px, "o", ms=9, mfc="none", mec="black", mew=1.6)
    for p, px in s["necks"]: ax.plot(p - a, px, "s", ms=8, mfc="none", mec="#9467bd", mew=1.6)
    lo, hi = float(l.min()), float(h.max()); ax.set_ylim(lo - (hi - lo) * .05, hi + (hi - lo) * .05); ax.set_xlim(-1, len(c) + 4)
    ticks = list(range(0, len(c), max(1, len(c) // 4))); ax.set_xticks(ticks); ax.set_xticklabels([F.jst(d.end[tf][a + i]) for i in ticks], fontsize=8); ax.tick_params(axis="y", labelsize=8)
    ax.set_title(f"番号 {no}   {'15分足' if tf == 'M15' else '5分足'}", fontsize=12, loc="left")


d = F.load(BI.CACHE); got = pick(d); OUT.mkdir(parents=True, exist_ok=True); rows = []
for f in OUT.glob("BS_sheet_*.png"): f.unlink()
for s0 in range(0, len(got), 6):
    sheet = s0 // 6 + 1; name = f"BS_sheet_{sheet:02d}.png"
    fig, axes = plt.subplots(3, 2, figsize=(15, 12), dpi=80)
    for k, ax in enumerate(axes.flat):
        if s0 + k >= len(got): ax.axis("off"); continue
        kind, x, s = got[s0 + k]; no = s0 + k + 1; draw(d, ax, no, x, s)
        assert d.end[x.tf][s["n"] - 1] <= np.datetime64(x.time_utc, "ns")
        rows.append(dict(no=no, sheet=name, type=kind, id=x.id, time_utc=x.time_utc, side=x.side, tf=x.tf, lines=x.k38_lines if s["lines"] else "首の型"))
    fig.suptitle("実験・観測専用・入ってよいではない   ○=山谷 / □=首を決めた点 / 黒の線=型の線 / 時刻は日本時間。場面の時刻より後は描いていない", fontsize=13)
    fig.tight_layout(); fig.savefig(OUT / name, dpi=80); plt.close(fig)
    if (OUT / name).stat().st_size > 300_000:
        F.Image.open(OUT / name).convert("RGB").quantize(colors=64).save(OUT / name, optimize=True)
pd.DataFrame(rows).to_csv(TAB / "step_bs_answers.csv", index=False)
print("絵", len(rows), "枚 / シート", len(list(OUT.glob('*.png'))), "大きさ", [p.stat().st_size for p in sorted(OUT.glob('*.png'))])
