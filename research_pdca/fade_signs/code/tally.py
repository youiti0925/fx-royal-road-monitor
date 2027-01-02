"""python -B tally.py : parts 1, 3, 4 (run after pics.py). 実験; study_gate has not passed. Rules: ../PREREG.md"""
from fade import *

TB = HERE / "tables"


def part1(X):
    rows, rides = [], []
    for (tf, y), rs in X.rides.items():
        best = np.array([r["best"] for r in rs]); real = np.array([r["pips"] for r in rs])
        lim = 50 if tf == "H1" else 150
        rows.append(dict(frame=tf, year=y, rides=len(rs), best_total=round(best.sum()), realised=round(real.sum()),
                         given_back=round((best - real).sum()), mean_best=round(best.mean(), 1), mean_given_back=round((best - real).mean(), 1),
                         big_line=lim, reached_big=int((best >= lim).sum()), reached_big_and_lost=int(((best >= lim) & (real <= 0)).sum())))
        rides += [dict(frame=tf, year=y, side=r["side"], entry_utc=X.W.t[r["i"]], exit_utc=X.W.t[r["j"]],
                       best=round(r["best"], 1), pips=round(r["pips"], 1), given_back=round(r["best"] - r["pips"], 1)) for r in rs]
    pd.DataFrame(rides).to_csv(TB / "part1_rides.csv", index=False)
    return pd.DataFrame(rows)


def first_move(X, tf, side, bar):
    """+1 = 1 ATR against the ride first, -1 = with it first, 0 = neither / same minute, within the next 12 bars."""
    W = X.W; b = W.B[tf]
    if bar + 1 >= len(b["c"]): return 0
    a0 = np.searchsorted(W.t, b["end"][bar]); z = np.searchsorted(W.t, b["end"][min(bar + 12, len(b["c"]) - 1)])
    ref, atr = b["c"][bar], b["a"][bar]
    hi, lo = X.bh[a0:z], X.bl[a0:z]
    against = (lo <= ref - atr) if side > 0 else (hi >= ref + atr)
    withit = (hi >= ref + atr) if side > 0 else (lo <= ref - atr)
    ia = int(against.argmax()) if against.any() else 10 ** 9
    iw = int(withit.argmax()) if withit.any() else 10 ** 9
    return 1 if ia < iw else -1 if iw < ia else 0


def share(v):
    k = (v != 0).sum()
    return (v == 1).sum() / k if k else np.nan


def part3(X):
    rng = np.random.default_rng(116); rows = []
    for (tf, y), rs in X.rides.items():
        q = [(n, row, first_move(X, tf, r["side"], row["bar"])) for n, r in enumerate(rs) for row in r["rows"] if row["open"] > 0]
        out = np.array([x[2] for x in q])
        for s in SIGNS:
            f = np.array([x[1]["fire"][s] for x in q])
            v, rest = out[f], out[~f]
            obs = share(v); p = np.nan
            if f.sum():
                draws = np.array([share(out[rng.choice(len(out), int(f.sum()), replace=False)]) for _ in range(10000)])
                p = float((draws >= obs - 1e-12).mean())
            mine = [x for x, k in zip(q, f) if k]
            op = np.array([x[1]["open"] for x in mine]); be = np.array([rs[x[0]]["best"] for x in mine])
            after = np.array([rs[x[0]]["bestm"] < x[1]["fm"] for x in mine])
            rows.append(dict(frame=tf, year=y, sign=s, firings=int(f.sum()), against=int((v == 1).sum()), with_=int((v == -1).sum()),
                             none=int((v == 0).sum()), against_pct=round(100 * obs, 1), base_bars=int((~f).sum()),
                             base_against_pct=round(100 * share(rest), 1), p=round(p, 4),
                             open_at_firing=round(op.mean(), 1), ride_best=round(be.mean(), 1),
                             best_already_done_pct=round(100 * after.mean()), in_profit_bars_fired_pct=round(100 * f.mean(), 1)))
    return pd.DataFrame(rows)


def exits(X, tf, r, s):
    """(pips, given back) of the full exit at the first in-profit firing; None if the sign never changes the ride."""
    W = X.W; side = r["side"]
    for row in r["rows"]:
        if row["fire"][s] and row["open"] > 0:
            m = row["fm"]
            if m >= r["j"]: return None
            px = W.bo[m] if side > 0 else W.ao[m]
            pips = side * (px - r["entry"]) / PIP - EXTRA
            held = (X.bh if side > 0 else X.al)[r["i"]:m]
            best = max(float((side * (held - r["entry"]) / PIP - EXTRA).max()), pips)
            return pips, best - pips
    return None


def part4(X):
    rows = []
    for (tf, y), rs in X.rides.items():
        x0 = np.array([r["pips"] for r in rs]); g0 = np.array([r["best"] - r["pips"] for r in rs])
        variants = [("X0", x0, g0, 0)]
        for s in SIGNS:
            e = [exits(X, tf, r, s) for r in rs]
            full = np.array([x0[k] if v is None else v[0] for k, v in enumerate(e)])
            g = np.array([g0[k] if v is None else v[1] for k, v in enumerate(e)])
            used = sum(v is not None for v in e)
            variants += [(f"X{s[1]}-full", full, g, used), (f"X{s[1]}-half", (full + x0) / 2, (g + g0) / 2, used)]
        for name, P, g, used in variants:
            win, loss = P[P > 0], P[P <= 0]
            rows.append(dict(rule=name, frame=tf, year=y, rides=len(P), wins=len(win), losses=len(loss),
                             win_pct=round(100 * len(win) / len(P), 1), pips=round(P.sum()), yen=round(P.sum() * 100),
                             avg_win=round(win.mean(), 1), avg_loss=round(loss.mean(), 1), given_back=round(g.sum()), rides_changed=used))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    X = Fade()
    for name, f in (("part1", part1), ("part3", part3), ("part4", part4)):
        r = f(X); r.to_csv(TB / f"{name}.csv", index=False)
        print(name); print(r.to_string(index=False))
