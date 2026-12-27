"""12 pictures (seed 85): current-stop losers, entry ladders with 15m/5m entry frame."""
from lib import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

w = W(); mk = w.mk
OUT = ROOT / "docs/research/round78"
t = pd.read_csv(STUDY / "tables/trades.csv", encoding="utf-8-sig", parse_dates=["time", "exit_time"])
d = pd.read_pickle(SCR / "levels.pkl")
usual = pd.read_csv(STUDY / "tables/where.csv", encoding="utf-8-sig").set_index("ladder").usual_hold_min
c = t[(t.alt == "cur") & (t.kind == 1) & t.ladder.isin(LADDERS[:4])].sort_values(["ladder", "time"]).reset_index(drop=True)
rng = np.random.default_rng(85)
pick = []
for hit, tag in ((1, "went"), (0, "plain")):
    pool = c[c.stopped_then_target == hit]
    for k, j in enumerate(sorted(rng.choice(len(pool), 6, replace=False))):
        pick.append((f"{tag}{k+1}", pool.iloc[j]))
meta = []
for name, r in pick:
    g = d[(d.ladder == r.ladder) & (d.side == r.side) & (d.time == r.time)].iloc[0]
    b = mk.bars(g.tf); s = g.s; e = int(g.e); H = int(usual[r.ladder])
    i = int(np.searchsorted(w.T, np.datetime64(r.time, "ns")))
    xi = int(np.searchsorted(w.T, np.datetime64(r.exit_time, "ns")))
    end_i = min(i + 2 * H, w.N - 1)
    lo, hi, _ = w.px[s]
    reach = None
    if r.stopped_then_target:
        hit = (hi[xi:end_i + 1] >= r.target) if s > 0 else (lo[xi:end_i + 1] <= r.target)
        reach = xi + int(np.argmax(hit))
    last_i = reach if reach is not None else end_i
    last = int(np.searchsorted(b.end, w.T[last_i])) + 10
    xbar = int(np.searchsorted(b.end, w.T[xi], side="right"))
    a0, a1 = max(e - 60, 0), min(max(last, xbar + 25), e + 260, len(b.c))
    fig, ax = plt.subplots(figsize=(14, 7), dpi=90)
    n = np.arange(a0, a1) - e
    up = b.c[a0:a1] >= b.o[a0:a1]
    ax.vlines(n, b.l[a0:a1], b.h[a0:a1], color="#555", lw=.7)
    ax.bar(n, np.maximum(np.abs(b.c - b.o)[a0:a1], .002), .65, bottom=np.minimum(b.o, b.c)[a0:a1],
           color=np.where(up, "white", "#555"), edgecolor="#555", linewidth=.7)
    ent = w.inopen[s][i]
    ax.axvline(.5, color="#999", lw=.8, ls=":")
    ax.plot(1, ent, marker="^" if s > 0 else "v", color="blue", ms=11)
    span = [b.l[a0:a1].min(), b.h[a0:a1].max()]
    pad = (span[1] - span[0]) * .5
    ax.set_ylim(span[0] - pad, span[1] + pad)
    levels = [("entry", ent, "blue", 1.0), ("list target", r.target, "green", 1.6), ("CURRENT stop", g.lv_cur, "red", 2.0),
              ("neckline/line", g.neck, "#888", .8)]
    cols = dict(head="#8b4513", htf="#000", fib786="#b8860b", neck1="#e377c2", neck15="#9467bd", neck2="#4b0082",
                buf05="#ff7f0e", buf1="#d2691e", close="#17becf")
    for k, col in cols.items():
        if not g["fb_" + k] and abs(g["lv_" + k] - g.lv_cur) > 1e-9:
            levels.append((k + (" (bar close only)" if k == "close" else ""), g["lv_" + k], col, .8))
    off = []
    lab = sorted([x for x in levels if span[0] - pad <= x[1] <= span[1] + pad], key=lambda x: x[1])
    off = [x for x in levels if x not in lab]
    gap = (span[1] - span[0] + 2 * pad) / 38
    ty = -1e9
    xr = n[-1] + 1
    for nm, v, col, lw in lab:
        ax.axhline(v, color=col, lw=lw, ls="-" if lw > 1 else "--")
        ty = max(v, ty + gap)
        ax.annotate(f"{nm} {v:.3f}", (xr, v), (xr + 4, ty), color=col, fontsize=8, va="center",
                    arrowprops=dict(arrowstyle="-", color=col, lw=.5))
    ax.set_xlim(n[0] - 1, xr + (n[-1] - n[0]) * .2)
    ax.plot(xbar - e, g.lv_cur, "x", color="red", ms=12, mew=2.5)
    if reach is not None:
        ax.plot(int(np.searchsorted(b.end, w.T[reach], side="right")) - e, r.target, "o", mfc="none", color="green", ms=14, mew=2)
    ttl = (f"{name}  {r.ladder} {r.side} {r.pattern}/{r.etype}  {r.time}  ({g.tf} bid bars, bar 0 = signal)  net {r.net:.1f} pips"
           + (f"  overshoot {r.overshoot_pips:.1f}p" if r.stopped_then_target else "")
           + ("\noff chart: " + ", ".join(f"{x[0]} {x[1]:.3f}" for x in off) if off else ""))
    ax.set_title(ttl, fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / f"{name}.png"); plt.close(fig)
    meta.append(dict(picture=name, ladder=r.ladder, side=r.side, time=r.time, pattern=r.pattern, net=r.net,
                     overshoot=r.overshoot_pips, behind=g.behind, stop_pips=round(s * (g.ref - g.lv_cur) / P, 1),
                     hold_min=xi - i + 1, to_target_min=(reach - i) if reach is not None else np.nan, spread_bp=g.spread / P))
m = pd.DataFrame(meta)
m.to_csv(STUDY / "tables/pictures.csv", index=False, encoding="utf-8-sig")
print(m.to_string())
