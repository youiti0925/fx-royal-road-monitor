"""Checks of ../PREREG.md. python -B check.py null | null_repl | cut"""
import sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
import base
from base import HERE, RULES, LEVELS, Y2, make_bars, m5_bars, states, events, m1_data, cell, run

COLS = ["BidOpen", "BidHigh", "BidLow", "BidClose"]


def null_world(m, seed, repl=False):
    """same M1 moves, trading days shuffled inside each year (repl: drawn with replacement); timestamps unchanged"""
    rng = np.random.default_rng(seed)
    v = m[COLS].values
    pc = np.r_[v[0, 0], v[:-1, 3]]
    d = v - pc[:, None]
    day = (m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")).dt.normalize().values
    cut = np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1, len(m)]
    chunks = [np.arange(a, b) for a, b in zip(cut[:-1], cut[1:])]
    late = np.array([m.t.values[c[0]] >= Y2 for c in chunks])
    if repl:                      # added after the shuffled worlds had been seen
        pools = [np.flatnonzero(~late), np.flatnonzero(late)]
        order = np.r_[rng.choice(pools[0], 2 * len(pools[0])), rng.choice(pools[1], 2 * len(pools[1]))]
        first = d[np.concatenate([chunks[i] for i in order[:2 * len(pools[0])]])][:int((m.t.values < Y2).sum())]
        second = d[np.concatenate([chunks[i] for i in order[2 * len(pools[0]):]])][:len(m) - len(first)]
        D = np.r_[first, second]
        assert len(D) == len(m)
    else:
        order = np.r_[rng.permutation(np.flatnonzero(~late)), rng.permutation(np.flatnonzero(late))]
        D = d[np.concatenate([chunks[i] for i in order])]
    C = v[0, 0] + np.cumsum(D[:, 3]); P = np.r_[v[0, 0], C[:-1]]
    out = m.copy()
    out[COLS] = P[:, None] + D
    return out


def null(repl=False):
    m = m1_data()
    rows = []
    for seed in (1, 2, 3):
        _, _, ALL, _ = run(null_world(m, seed, repl))
        for rule, ev in ALL.items():
            for f in LEVELS:
                for o in base.OUT:
                    rows.append(dict(seed=seed, rule=rule, level=f, outcome=o, **cell([u for u in ev if u["level"] == f], o)))
    T = pd.DataFrame(rows)
    T.round(3).to_csv(HERE / ("tables/null_world_replace.csv" if repl else "tables/null_world.csv"), index=False)
    T["diff"] = T.share - T.boot
    print(T.groupby(["outcome", "level"])["diff"].mean().round(2).to_string())
    print("cells", len(T), "p_boot<.05", int((T.p_boot < .05).sum()))
    print(T.groupby("outcome")["diff"].agg(["mean", "std"]).round(2))


def cut():
    m = m1_data()
    m5 = m5_bars(m); W = states(make_bars(m)); B = make_bars(m)
    E = [(r, u) for r in RULES for u in events(m5, B[W[r][0]], W[r][1])[0]]
    pick = np.random.default_rng(123).choice(len(E), 20, replace=False)
    bad, lines = 0, []
    for k in pick:
        r, u = E[k]
        T = pd.Timestamp(m5["end"][u["j"]])
        mc = m[m.t < T]
        b = make_bars(mc); c5 = m5_bars(mc); Wc = states(b)
        got = events(c5, b[Wc[r][0]], Wc[r][1])[0]
        ok = any(v["level"] == u["level"] and v["side"] == u["side"] and c5["start"][v["j"]] == m5["start"][u["j"]]
                 and np.isclose(v["E"], u["E"]) and np.isclose(v["S"], u["S"]) for v in got)
        bad += not ok
        lines.append(f"{r} L{u['level']} touch {str(m5['start'][u['j']])[:16]} UTC: {'same' if ok else 'DIFFERENT'}")
    lines.append(f"mismatches {bad} of 20")
    (HERE / "tables/check_cut.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    dict(null=null, null_repl=lambda: null(True), cut=cut)[sys.argv[1]]()
