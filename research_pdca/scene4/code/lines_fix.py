"""F3: round98 lines_h4_1 (same three dates) with the old history counter beside the fixed one. No outcomes."""
import importlib.util, sys
from draw import *

def mod(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

old = mod("core_old", HERE.parent / "wave_line2/code/core.py")
import core as new
B_ = old.load_bars(("H4",))["H4"]
picks = pd.read_csv(HERE.parent / "wave_line2/tables/picked_scenes.csv").query("tf=='H4' and scene in ['1','2','3']")
LC = ("#1f5fd0", "#d0680f", "#8a2bb0")
rows = []


def jst(b): return pd.DatetimeIndex(b["start"]) + pd.Timedelta("7h")


def cnt(q): return (q["bounce"], q["pass"], q["flip"])


def fmt(c): return f"●{c[0]} ×{c[1]} ◇{c[2]}"


h = 36; fig = plt.figure(figsize=(32, h))
fig.text(.5, 1 - .2 / h, BANNER, ha="center", va="top", fontsize=34, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
fig.text(.02, 1 - 1.0 / h, "前に見せた線の絵(4時間足 1枚目)。左=前の数え方、右=直した数え方。同じ3つの日", va="top", fontsize=40)
fig.text(.02, 1 - 1.85 / h, "直した所:線をゆっくり越えた時を数え落としていた。●跳ね返り ×突き抜け ◇抜けた後に逆から跳ね返り。右はしが「今」", va="top", fontsize=30)
for n, r in enumerate(picks.itertuples()):
    t = int(r.bar); cut = {k: v[:t+1] for k, v in B_.items()}
    W = old.Waves(cut)
    for i in range(t + 1): W.step(i)
    res = {}
    for name, M in (("前", old), ("直し", new)):
        res[name] = (M.horizontal(cut, W, t)[:3], M.slanted(cut, W, t))
    stored = [tuple(map(int, s.split(":")[1].split("/"))) for s in r.lines.split(";")]
    assert [cnt(q) for q in res["前"][0]] == stored, "old picture not reproduced"
    a = max(0, t - 300)
    lo, hi = cut["l"][a:].min(), cut["h"][a:].max(); rg = hi - lo
    prices = sorted({round(float(q["price"]), 3) for v in res.values() for q in v[0]}, reverse=True)
    for k, name in enumerate(("前", "直し")):
        ax = fig.add_axes([.04 + k * .49, 1 - (3.0 + n * 11 + 7.6) / h, .45, 7.2 / h])
        candles(ax, cut, a, t + 1); ax.set_xlim(a - 2, t + 2); ax.set_ylim(lo - rg * .08, hi + rg * .08)
        hz, sl = res[name]
        for q in hz:
            col = LC[[round(float(z["price"]), 3) for z in res["前"][0]].index(round(float(q["price"]), 3))] if round(float(q["price"]), 3) in [round(float(z["price"]), 3) for z in res["前"][0]] else "#007a33"
            ax.axhline(q["price"], color=col, lw=3, zorder=3)
            history_marks(ax, q["ev"], lambda j, p=q["price"]: p, col, a)
            ax.text(a + 2 + 75 * [round(float(z["price"]), 3) for z in hz].index(round(float(q["price"]), 3)), q["price"], f"{q['price']:.2f}  {fmt(cnt(q))}", color=col, fontsize=26, va="bottom", bbox=dict(fc="white", ec="none", alpha=.85), zorder=8)
        for q in sl:
            col = "#555555"; xs = np.array([q["s"], t]); ax.plot(xs, q["f"](xs), "--", color=col, lw=3)
            history_marks(ax, q["ev"], q["f"], col, a)
        d = jst(cut)[t]
        ax.set_title(f"場面{n+1} {d.year}/{d.month}/{d.day} {'前の数え方' if k == 0 else '直した数え方'}", loc="left", fontsize=30)
        dates(ax, cut, a, t + 1)
    # read-out: every line drawn in either picture, both counts
    out = []
    for price in prices:
        c_o, c_n = [cnt(M.summary(M.events(cut, M.flat(price), a, t), t)) for M in (old, new)]
        drawn = [any(abs(q["price"] - price) < 5e-4 for q in res[nm][0]) for nm in ("前", "直し")]
        note = "" if all(drawn) else ("(直すと上位3本から外れる)" if drawn[0] else "(直すと上位3本に入る)")
        out.append(f"{price:.2f}円:前 {fmt(c_o)} → 直し {fmt(c_n)}{note}" + ("" if c_o != c_n else " 変わらない"))
        rows.append(dict(scene=n + 1, line=f"{price:.3f}", old=fmt(c_o), new=fmt(c_n), changed=c_o != c_n, drawn_old=drawn[0], drawn_new=drawn[1]))
    for q in res["前"][1]:
        side = "安値" if q["slope"] > 0 else "高値"
        m = [z for z in res["直し"][1] if (z["slope"] > 0) == (q["slope"] > 0)][0]
        out.append(f"斜め({side}):前 {fmt(cnt(q))} → 直し {fmt(cnt(m))}" + ("" if cnt(q) != cnt(m) else " 変わらない"))
        rows.append(dict(scene=n + 1, line=f"slanted_{side}", old=fmt(cnt(q)), new=fmt(cnt(m)), changed=cnt(q) != cnt(m), drawn_old=True, drawn_new=True))
    fig.text(.04, 1 - (3.0 + n * 11 + 8.25) / h, "\n".join("   ".join(out[i:i+2]) for i in range(0, len(out), 2)), va="top", fontsize=28, linespacing=1.4)
fig.savefig(OUT / "lines_h4_1_old_vs_fixed.png", dpi=60); plt.close(fig)
g = pd.DataFrame(rows); g.to_csv(HERE / "tables/f3_line_counts.csv", index=False); print(g.to_string(index=False))
