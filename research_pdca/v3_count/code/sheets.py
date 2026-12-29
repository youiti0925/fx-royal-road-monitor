"""python -B code/sheets.py : sample sheets (v3 layout), fixed seed 20270103, chosen AFTER G1. Every chart ends at the sign bar. Nothing after entry. 実験."""
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import v3g                                                  # noqa: E402  (conditions gate first)
from v3g import np, pd, JST, Z, v3                          # noqa: E402
spec = importlib.util.spec_from_file_location("v3draw", ROOT / "research_pdca/v3/code/draw.py")
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)   # read only; v3 draw.main() is never called
plt = D.plt
SEED = 20270103
OUT = ROOT / "docs/research/v3_count"
D.HERE = HERE                                               # condition counts from v3_count/CONDITIONS_USED.csv
_leg, _table = D.panel_leg, D.table
G1REJ = [False]


def panel_leg(ax, c, r, rec):
    """v3 middle panel + K36 touch marks. For a G1 reject: M5 closes from the line's confirmation to the break instead."""
    d, sg = c.d, r["sg"]; buy = sg > 0; k = r["sign_bar"]
    if G1REJ[0]:
        a = max(0, min(r["known"] - 6, r["brk"] - 80)); z = r["brk"] + 2
        x = c.X["M5"].iloc[a:z].reset_index(drop=True); n = len(x)
        ax.plot(range(n), x.c, color="#333333", lw=1)
        ax.axhline(r["line"], color=D.C_LINE, lw=1.8)
        bad = [j - a for j in range(r["known"] + 1, r["brk"]) if sg * (d.c[j] - r["line"]) > 1e-9]
        ax.plot(bad, x.c.iloc[bad], "o", ms=8, color=D.C_STOP)
        ax.axvline(r["known"] - a, color="#666666", ls="--"); ax.axvline(r["brk"] - a, color=D.C_WALL, lw=3, alpha=.4)
        ax.annotate("線が決まった足", (r["known"] - a, .03), xycoords=("data", "axes fraction"), fontsize=13)
        ax.annotate("抜けた足", (r["brk"] - a, .97), xycoords=("data", "axes fraction"), fontsize=13, ha="right", va="top", color=D.C_WALL)
        ax.set_xlim(-1, n + 1); D.ticks(ax, x, 9)
        ax.set_title(f"G1: 5分足の終値(赤丸 {len(bad)}本 = 抜けの足より前に、線の先で終わった足)", fontsize=16, loc="left", color=D.C_STOP)
        return
    _leg(ax, c, r, rec)
    times = v3g.touches(c, r)
    # same window as v3 panel_leg
    X = c.X[v3.DTF[r["size"]]]; ts = X.t.iat[r["leg"]["s"]]; T = d.end["M5"][k]
    for tf in ("H1", "H4"):
        x = c.X[tf]; z = int(np.searchsorted(d.end[tf], T, "right")); a = max(0, min(int((x.t < ts).sum()) - 12, z - 90))
        if z - a <= 420 or tf == "H4": break
    w = x.iloc[a:z].reset_index(drop=True); shown = 0
    for t in times:
        if t < w.t.iat[0]: continue
        j = max(0, int((w.t <= t).sum()) - 1)
        ax.plot(j, r["line"], "D", ms=9, mfc="none", mec="#e07000", mew=2.2, zorder=7); shown += 1
    ax.annotate(f"◇ 抜ける前に線で止まった所 {len(times)}回(図の中 {shown})", (.01, .97 if buy else .04), xycoords="axes fraction", va="top" if buy else "bottom", fontsize=14,
                color="#b05800", bbox=dict(fc="white", ec="none", alpha=.85, pad=1))


def table(fig, c, r, rec, x0=.750):
    _table(fig, c, r, rec, x0)
    n = len(v3g.touches(c, r))
    fig.text(x0, .050, f"K36 抜ける前に線で止まった: {n}回(2回以上: {'○' if n >= 2 else '×'}。記録だけ)", fontsize=14)
    if r["type"] == "flip":
        fig.text(x0, .030, f"G1 抜ける前に5分足が線の先で終わった: {r['g1_closes']}本({'×' if r['g1_closes'] else '○'})", fontsize=14)


D.panel_leg, D.table = panel_leg, table


def draw(c, r, name, title, reject=""):
    G1REJ[0] = bool(reject) and r.get("g1_closes", 0) > 0
    D.draw(c, r, OUT / name, title, reject)


def main():
    m1 = v3g.load()
    c, res = v3g.run(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"): f.unlink()
    index = []

    def pick(L, n, tag):
        P = sorted(L, key=lambda r: (r["km"], r["sg"], r["size"]))
        q = np.random.default_rng([SEED, tag]).choice(len(P), min(n, len(P)), replace=False)
        return [P[k] for k in sorted(q)], len(P)
    kept = lambda g: [r for r in res[g][0] if r["drop"] == ""]
    chosen = []
    for tag, (L, n) in enumerate(((kept(("BIG", "flip")), 5), (kept(("SMALL", "flip")), 5), (kept(("BIG", "pattern")) + kept(("SMALL", "pattern")), 2))):
        got, pool = pick(L, n, tag); chosen += got; print("pool", pool, "picked", len(got))
    for n, r in enumerate(chosen, 1):
        name = f"sample_{n:02d}_{r['size']}_{r['type']}.png"
        draw(c, r, name, f"見本{n}"); index.append(dict(file=name, **v3.row(r)))
    got, pool = pick(v3g.pick_dropped(res)[0]["G1"], 3, 3); print("G1 pool", pool)
    for n, r in enumerate(got, 1):
        name = f"reject_{n:02d}_G1_{r['size']}.png"
        draw(c, r, name, f"見送り{n}", f"G1 最初の抜けではない。抜ける前に5分足の終値が線の先に{r['g1_closes']}本出ていた")
        index.append(dict(file=name, **{**v3.row(r), "drop": "G1"}))
    v3g.save("pictures.csv", pd.DataFrame(index))
    print(pd.DataFrame(index).to_string(index=False))


if __name__ == "__main__":
    main()
