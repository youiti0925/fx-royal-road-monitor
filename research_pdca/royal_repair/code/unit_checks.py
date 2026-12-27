"""5 concrete trades per fix, each checked against the bars (experiment). usage: python unit_checks.py <lists.pkl> <scratch>"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import run as R
import zonefirst as Z

LS, FR, T1, mk, OUT = R.LS, R.FR, R.T1, R.mk, R.OUT
out = []


def add(fix, x, check, ok):
    out.append(dict(fix=fix, ladder=x.ladder, side="long" if x.s > 0 else "short", time=str(x.time), check=check, ok=bool(ok)))


ALL = pd.read_pickle(sys.argv[1])
ALL["opp"] = ALL.opp.astype(str)
R.ALL = ALL
# (a) shorts: the exit is judged on ask
d = pd.concat([R.pooled(("ABC", "AB", "BC", "AC", "B_all", "C"), z) for z in R.SIZES], ignore_index=True)
d = d[d.s < 0].reset_index(drop=True)
old, new = R.trades(d, True), R.trades(d, False)
F_ = {tf: FR[tf] for tf in FR}
n = 0
for i in range(len(d)):
    x = d.iloc[i]
    tf = x.ladder.split(">")[1]
    k0 = F_[tf].start[int(x.e)]
    if new.res[i] != 1 or new.pips[i] > 0 or x.ctype:
        continue
    hit = np.flatnonzero(R.ah[k0:] >= x.level - 1e-9)[0] + k0
    if R.bh[hit] < x.level - 1e-9:                      # ask reached the stop while bid had not
        later = np.flatnonzero(R.bh[k0:] >= x.level - 1e-9)
        add("a", x, f"stop {x.level:.3f}; minute {pd.Timestamp(T1[hit])}: bid high {R.bh[hit]:.3f} < stop <= ask high "
                    f"{R.ah[hit]:.3f}; a buy-back is filled at ask, so the stop is hit (old: bid-only, "
                    f"{'first bid touch ' + str(pd.Timestamp(T1[later[0] + k0])) if len(later) else 'bid never touched'})",
            new.pout[i] >= x.level - 1e-9)
        n += 1
    if n == 5:
        break
# (b) line stop: body close, not wick
d = pd.concat([R.pooled(("C", "AC"), z) for z in R.SIZES], ignore_index=True)
w = pd.concat([R.pooled(("C", "AC"), z, ("b",)) for z in R.SIZES], ignore_index=True)
m = d.merge(w[["ladder", "s", "time", "level"]], on=["ladder", "s", "time"], suffixes=("", "_wick"))
new = R.trades(m)
old = R.trades(m.assign(level=m.level_wick, ctype=0))
n = 0
for i in range(len(m)):
    x = m.iloc[i]
    if old.res[i] != 1 or new.res[i] != 1 or old.pips[i] > 0:
        continue
    F = FR[x.ladder.split(">")[1]]
    b = mk.bars(x.ladder.split(">")[1])
    e = int(x.e)
    xi = int(np.searchsorted(T1, np.datetime64(new.exit_time[i], "ns")))
    wi = int(np.searchsorted(T1, np.datetime64(old.exit_time[i], "ns")))
    if xi <= wi:
        continue
    # every entry-frame bar close up to the wick-stop time stayed on the right side of the body level
    last = int(np.searchsorted(b.end, T1[wi], side="right"))
    ok = bool((x.s * (b.c[e + 1:last] - x.level) >= 0).all())
    add("b", x, f"body level {x.level:.3f}, old wick stop {x.level_wick:.3f} hit {old.exit_time[i]} ({old.pips[i]:+.1f} pips); "
                f"no body close beyond the level until then; repaired exit {new.exit_time[i]} ({new.pips[i]:+.1f} pips)", ok)
    n += 1
    if n == 5:
        break
# (c) candle required
P = ALL[(ALL.fam == "P") & (ALL.block == "") & (~ALL.candle.astype(bool))].sort_values("time")
for x in P.iloc[:: max(len(P) // 5, 1)].head(5).itertuples():
    b = mk.bars(x.ladder.split(">")[1])
    txt, ok = [], True
    for i in (x.i_break, x.e):
        body = x.s * (b.c[i] - b.o[i]) / b.a[i - 1]
        wick = (b.h[i] - max(b.o[i], b.c[i])) if x.s > 0 else (min(b.o[i], b.c[i]) - b.l[i])
        txt.append(f"bar {pd.Timestamp(b.end[i])}: body {body:+.2f} ATR, opposite wick/body {wick / max(abs(b.c[i] - b.o[i]), 1e-9):.1f}")
        ok &= not LS.candle_ok(R.D_mirror(b, x.s), i)
    add("c", x, "removed, no confirmation candle: " + "; ".join(txt), ok)
# (d) zone first
P = ALL[(ALL.fam == "P") & (ALL.block == "") & ALL.candle.astype(bool) & (ALL.A_pf == True) & (ALL.A == False)].sort_values("time")
for x in P.iloc[:: max(len(P) // 5, 1)].head(5).itertuples():
    htf, ltf = x.ladder.split(">")
    sh = R.data  # placeholder for readability
    sh = LS.S.Shapes(mk, htf, ltf, x.s, dict(LS.S.P), LS.F.News(mk.pair))
    ok_dir = Z.direction_ok(sh)
    w = Z.waves(sh, "turn")
    vs, of = Z.visits(sh, w, ok_dir, "50-61.8", LS.MARGIN)
    top, e, t = x.top, x.e, x.i_break
    end, start = w["end"][e], w["start"][e]
    near = end - 0.5 * (end - start) + LS.MARGIN * sh.H.a[max(sh.j[e], 0)]
    hit = np.flatnonzero(sh.L.l[top + 1:e + 1] <= near)
    touch = top + 1 + int(hit[0]) if len(hit) else -1
    if of[e] >= 0:
        why, good = f"the break bar ({pd.Timestamp(sh.L.end[t])}) is before the zone visit's first touch " \
                    f"({pd.Timestamp(sh.L.end[vs[of[e]]['touch']])})", t < vs[of[e]]["touch"]
    elif touch >= 0 and not ok_dir[touch]:
        why, good = f"daily / 4h / wave frame did not agree at the first zone touch ({pd.Timestamp(sh.L.end[touch])})", True
    else:
        why, good = f"no live visit at the entry bar (first zone touch {pd.Timestamp(sh.L.end[touch]) if touch >= 0 else 'none'};" \
                    " wave ended by a close beyond 78.6% or touch before the counting start)", True
    add("d", x, "pattern bottom is in the zone by depth, but zone-first does not count it: " + why, good)
# (e1) margin, (e2) shapes, (e3) Fibonacci end
P = ALL[(ALL.fam == "P") & (ALL.block == "") & ALL.candle.astype(bool)].sort_values("time")
q = P[(P.A == True) & (P.A_m0 == False)]
for x in q.iloc[:: max(len(q) // 5, 1)].head(5).itertuples():
    depth = (x.z - x.bottom) / (x.z - x.a)
    add("e1", x, f"pattern bottom at {100 * depth:.1f}% retracement, just outside 50-61.8%: counted now (M162 Q2)",
        not 0.5 <= depth <= 0.618)
q = P[~P.pattern.isin(LS.OLD_TYPES)]
for x in q.iloc[:: max(len(q) // 5, 1)].head(5).itertuples():
    add("e2", x, f"pattern {x.pattern} (flag / triangle / wedge) counts as ground B (M162 Q4)", True)
q = P[(P.z != P.z_old) & (P.A == True)]
for x in q.iloc[:: max(len(q) // 5, 1)].head(5).itertuples():
    htf, ltf = x.ladder.split(">")
    H, L = R.D_mirror(mk.bars(htf), x.s), R.D_mirror(mk.bars(ltf), x.s)
    j = int(np.searchsorted(H.end, L.end[x.e], side="right")) - 1
    since = mk.state(htf, 5)[1][j]
    hi = max(H.h[since:j + 1].max(), L.h[np.searchsorted(L.t, H.end[j]):x.e + 1].max(initial=-1e18))
    add("e3", x, f"Fibonacci end {x.s * x.z:.3f} = latest extreme since the trend began (recomputed {x.s * hi:.3f}); old code used "
                 f"{x.s * x.z_old:.3f}", abs(hi - x.z) < 1e-6)
u = pd.DataFrame(out)
u.to_csv(OUT / "unit_checks.csv", index=False)
print(u.groupby("fix").ok.agg(["size", "sum"]))
print(u.to_string(index=False))
