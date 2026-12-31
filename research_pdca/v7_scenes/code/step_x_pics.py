"""実験。観測専用 / READY通知不可 / 売買未使用。手順X の列の絵(手順W の絵と同じ形。上の2行が手順X の列。big_bar24 の足の紫の地に、向きと抜けの何本前かを書く)。場面の記録で、入る所ではない。
python -B step_x_pics.py DIR key / draw X01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


WP = _load("v7stepxwp", HERE / "code/step_w_pics.py")
XT = _load("v7stepxxt", HERE / "code/step_x_table.py")
SP, L, S, read, pd, np, END = WP.SP, WP.L, WP.S, WP.read, WP.pd, WP.np, WP.END
SP.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_x"
KEY = HERE / "tables/step_x_key.csv"
XC = XT.NEW
COL = WP.COL


def table(suf):
    A = WP.table(suf); R = pd.read_csv(HERE / f"tables/step_x_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    A["big_bar24"] = A.big_bar24.map(lambda v: 1 if str(v) == "1" else 0)
    return A.merge(R[["id"] + XC], on="id")


def make_key():
    A = pd.concat([table("halfyear").assign(source="halfyear"), table("2y_extra").assign(source="2y_extra")]).sort_values(["time_utc", "side"], kind="stable").reset_index(drop=True)

    def row(group, r):
        return dict(group=group, source=r.source, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, k36_w=r.k36_w, cross_before24=r.cross_before24, above_share24=r.above_share24, **{c: getattr(r, c) for c in XC})
    W = pd.read_csv(HERE / "tables/step_w_key.csv", dtype=str)
    out = [row("手順W の " + n, next(A[A.id == i].itertuples())) for n, i in zip(W["name"].head(12), W.id.head(12))]
    used = {o["id"] for o in out} | set(W[W["name"].isin(["W04", "W07", "W16", "W20"])].id)

    def take(group, mask, n):
        pool = A[mask & ~A.id.isin(used)]; print(group, "の行数", int(mask.sum()), "候補", len(pool))
        for r in pool.head(n).itertuples(): used.add(r.id); out.append(row(group, r))
    take("W もみ合い → X ○", (A.k36_w == "もみ合い") & (A.k36_x == "○"), 2)
    take("W 大きい足 → X ○", (A.k36_w == "大きい足") & (A.k36_x == "○"), 2)
    take("W もみ合い → X ○", (A.k36_w == "もみ合い") & (A.k36_x == "○"), 4 - (len(out) - 12))  # 大きい足→○ が足りない分
    take("old_break=1 で 古い抜け", (A.old_break == "1") & A.k36_x.str.startswith("古い抜け"), 4)
    take("X もみ合い・またぎ2回", (A.k36_w == "もみ合い") & (A.k36_x == "もみ合い") & (A.cross_before24 == "2"), 4)
    out = [dict(name=f"X{i:02d}", **x) for i, x in enumerate(out, 1)]
    pd.DataFrame(out).to_csv(KEY, index=False); print(len(out)); print(pd.DataFrame(out)[["name", "id", "group", "k36_w", "k36_x"]].to_string(index=False))


def draw(d, r, suf, work, name):
    Pp = pd.read_csv(HERE / f"tables/step_p_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    y = XT.bars(d, r, next(Pp[Pp.id == r.id].itertuples()))
    m, tf, j = y["m"], y["tf"], y["pick"]
    banner, level = L.banner, L.level
    TFJ = SP.I.TFJ[tf]

    def with_x(lines, w):
        head = (f"{name}  手順X: k36_x={r.k36_x}   (k36_w={r.k36_w} / k36_v={r.k36_v} / k36_t12={r.k36_t12})   holds_n={r.holds_n}   cross_after={r.cross_after}   old_break={r.old_break}(bars_break_to_now={r.bars_break_to_now}本・15分足)", SP.RED, 17)
        more = (f"chop_x={r.chop_x}(上にいた割合 {r.above_share24} / またぎ {r.cross_before24}回)   big_x={r.big_x}(big_break_w={r.big_break_w} / big_bar24={r.big_bar24}" + (f": {r.big_bar_dir}・抜けの{r.big_bar_bars_before_break}本前({TFJ}足)" if j is not None else "") + ")", COL, 15)
        return banner([head, more] + lines[2:], w)

    def with_big(ax, n, yy, text, col, ls="-", lw=1.4, va="bottom"):
        level(ax, n, yy, text, col, ls, lw, va)
        if j is None or not text.startswith("調べた線 "): return
        k = j - (m["n"] - n)
        if k >= 0:
            ax.axvspan(k - .5, k + .5, color=COL, alpha=.3, zorder=1)
            ax.text(k, .14, f"大きい足(big_bar24)\n{r.big_bar_dir}・抜けの{r.big_bar_bars_before_break}本前\n" + ("big_x に数える" if y["near"] else "big_x に数えない"), transform=ax.get_xaxis_transform(), ha="center", va="bottom", color=COL, fontsize=12, zorder=9, bbox=dict(fc="white", ec="none", alpha=.85, pad=1))
    L.banner, L.level = with_x, with_big
    try: WP.draw(d, r._replace(big_bar24=0), suf, work, name)
    finally: L.banner, L.level = banner, level


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(XT.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); SP.OUT.mkdir(parents=True, exist_ok=True); T = {}
        for name, suf, i in zip(K["name"], K.source, K.id):
            if name not in sys.argv[3:]: continue
            if suf not in T: T[suf] = table(suf)
            draw(d, next(T[suf][T[suf].id == i].itertuples()), suf, work, name)
