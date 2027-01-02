"""EXPERIMENT (study gate not passed). Run-and-cut exit on entry3's entries. Rules: ../PREREG.md
python -B rc.py SIZE : reproduction of entry3 MM/Q7, then all cells."""
import sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/entry3/code"))
from e3 import load, ends, M, PIP, SCR, ROOT          # noqa: E402,F401
import numpy as np, pandas as pd

ENTRIES = ("E1", "E2a", "E2", "E3")
EXITS = ("RC", "RCfast", "MM", "Q7", "HOLD")
MK = {"RC": 2.0, "RCfast": 1.5}
HALF = [pd.Timestamp(x) for x in ("2022-02-11", "2022-08-01", "2023-02-01", "2023-08-01", "2024-02-01")]


def events(b, k):
    """per shape bar t: {side: (swing bar, price)} for a low (side 1) / high (side -1) that became known at t's close."""
    ev = {1: {}, -1: {}}
    for t, P in enumerate(M["reversal"](b, k)):
        if P and P[-1][3] == t:
            typ, i, price, _ = P[-1]
            ev[1 if typ == "L" else -1][t] = (i, float(price))
    return ev


def rc_trade(W, s, ev, hi):
    b, t = W.B["M15"], W.t; sg = s["side"]
    i = int(np.searchsorted(t, b["end"][s["i"]]))
    entry = W.ao[i] if sg > 0 else W.bo[i]
    stop = s["stop"]; level = stop; steps = []; brk = None; k = None
    for j in range(int(np.searchsorted(b["end"], t[i], side="right")), len(b["c"])):
        if sg * (b["c"][j] - level) < 0:
            q = int(np.searchsorted(t, b["end"][j]))
            if q < hi: brk, k = j, q
            break
        if int(np.searchsorted(t, b["end"][j])) >= hi: break
        e = ev[sg].get(j)
        if e is not None:
            new = e[1] - sg * 0.5 * b["a"][e[0]]
            if np.isfinite(new) and sg * (new - level) > 0:
                level = new; steps.append(dict(known=j, bar=e[0], price=e[1], level=float(new)))
    stop_at = k if k is not None else hi
    hit = (W.bl[i:stop_at] <= stop) if sg > 0 else (W.ah[i:stop_at] >= stop)
    if hit.any():
        j = i + int(np.argmax(hit)); op = W.bo[j] if sg > 0 else W.ao[j]
        ex, how = (min(stop, op) if sg > 0 else max(stop, op)), "stop"
        steps = [x for x in steps if b["end"][x["known"]] <= t[j]]; brk = None
    elif k is not None:
        j, how = k, "cut"; ex = W.bo[j] if sg > 0 else W.ao[j]
    else:
        j, how = hi - 1, "end"; ex = W.bc[j] if sg > 0 else W.ac[j]
    return dict(side=sg, i=i, j=j, entry=entry, exit=ex, pips=sg * (ex - entry) / PIP - 0.5, how=how, stop=stop,
                stopd=sg * (entry - stop) / PIP, steps=steps, brk=brk, level=float(level), sig=s)


def run(W, src, exit_, lo, hi, ev):
    """entry3 run() loop with the exit swapped."""
    b, t = W.B["M15"], W.t
    out, last, taken = [], {}, set()
    for s in sorted(src, key=lambda s: (s["end"], s["dist"])):
        i = int(np.searchsorted(t, b["end"][s["i"]]))
        if not lo <= i < hi: continue
        entry = W.ao[i] if s["side"] > 0 else W.bo[i]
        if s["side"] * (entry - s["stop"]) <= 0: continue
        if (i, s["side"]) in taken: continue
        if any(last.get(q, -1) >= i for q in s["members"]): continue
        if exit_ in MK: u = rc_trade(W, s, ev[exit_], hi)
        else: u = W.ltrade(dict(s, mode="q7" if exit_ == "Q7" else "mm"), "hold" if exit_ == "HOLD" else "tp", hi)
        out.append(u); taken.add((i, s["side"]))
        for q in s["members"]: last[q] = max(last.get(q, -1), u["j"])
    return out


def mfe(W, u):
    i, j, sg = u["i"], u["j"], u["side"]
    best = u["exit"]
    if j > i:
        x = W.bh[i:j].max() if sg > 0 else W.al[i:j].min()
        best = max(best, x) if sg > 0 else min(best, x)
    return max(sg * (best - u["entry"]) / PIP, 0.0)


def frame(W, tr):
    b = W.B["M15"]
    rows = []
    for u in tr:
        rows.append(dict(side=u["side"], i=u["i"], j=u["j"], entry=u["entry"], exit=u["exit"], pips=u["pips"], how=u["how"], stop=u["stop"], stopd=u["stopd"],
                         mfe=mfe(W, u), hold_h=(W.t[u["j"]] - W.t[u["i"]]) / np.timedelta64(1, "h"), steps=len(u.get("steps", [])), signal_bar=u["sig"]["t"], first_low_bar=u["sig"]["i1"]))
    return pd.DataFrame(rows, columns=["side", "i", "j", "entry", "exit", "pips", "how", "stop", "stopd", "mfe", "hold_h", "steps", "signal_bar", "first_low_bar"])


def main(size):
    W, S = load(size); m, t = W.B["M15"], W.t
    assert t[-1] < np.datetime64("2024-02-01", "ns") and m["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    ev = {k: events(m, v) for k, v in MK.items()}
    rng = np.random.default_rng(123)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
    E = ends(t)
    first = W.B["H4"]["end"][14]
    ny = pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    days = []
    for lo, hi in E:
        d = pd.DatetimeIndex(np.unique(ny[max(lo, np.searchsorted(t, first)):hi].normalize()))
        days.append(int((d.dayofweek < 5).sum()))

    def random_totals(d, lo, hi, draws=1000):
        if not len(d): return np.zeros(draws)
        o = opens[(opens >= lo) & (opens < hi)]; N = len(o)
        k = lambda x: np.searchsorted(o, x, side="right") - 1
        dur = np.clip(k(d.j.values.astype(int)) - k(d.i.values.astype(int)), 1, N)
        a = (rng.random((draws, len(d))) * (N - dur + 1)).astype(int)
        bid = np.r_[W.bo[o], W.bc[hi - 1]]; ask = np.r_[W.ao[o], W.ac[hi - 1]]
        return (np.where(d.side.values > 0, bid[a + dur] - ask[a], bid[a] - ask[a + dur]) / PIP - 0.5).sum(axis=1)

    def stats(d, nd, R):
        n = len(d)
        if not n: return dict(trades=0, wins=0, losses=0, net_pips=0.0)
        P = d.pips.values.astype(float); w = d[d.pips > 0]; l = d[d.pips <= 0]
        aw = w.pips.mean() if len(w) else np.nan; al = l.pips.mean() if len(l) else np.nan
        r = (w.mfe / w.stopd)
        f = lambda v, k=1: round(float(v), k)
        return dict(trades=n, wins=len(w), losses=len(l), win_pct=f(100 * len(w) / n), net_pips=f(P.sum()), yen=f(P.sum() * 100, 0),
                    avg_win=f(aw), avg_loss=f(al), largest_win=f(P.max()), median_hold_h=f(d.hold_h.median(), 2),
                    win_mfe_mean_x=f(r.mean(), 2), win_mfe_med_x=f(r.median(), 2), reached_1x=int((d.mfe >= d.stopd).sum()), gave_back=int(((d.mfe >= d.stopd) & (d.pips <= 0)).sum()),
                    breakeven_win_pct=f(100 * -al / (aw - al)) if len(w) and len(l) else np.nan, per_day=f(n / nd, 3), per_week=f(5 * n / nd, 2),
                    without_top5=f(P.sum() - np.sort(P)[::-1][:5].sum()), rand_mean=f(R.mean()), rand_p95=f(np.percentile(R, 95)), p=f((R >= P.sum() - 1e-9).mean(), 3))

    got = {}
    for entry in ENTRIES:
        for x in ("MM", "Q7", "RC", "RCfast", "HOLD"):
            got[entry, x] = [frame(W, run(W, S[entry], x, *E[y], ev)) for y in (0, 1)]
    old = pd.read_csv(ROOT / f"research_pdca/entry3/tables/rows_{size}.csv")
    n_ok = 0
    for entry in ENTRIES:
        for x in ("MM", "Q7"):
            for y in (1, 2):
                d = got[entry, x][y - 1]
                o = old[(old.entry == entry) & (old.target == x) & (old.year.astype(str) == str(y))].iloc[0]
                assert len(d) == o.trades and abs(round(d.pips.sum()) - o.net_pips) <= 0, (size, entry, x, y, len(d), d.pips.sum(), o.trades, o.net_pips)
                n_ok += 1
    print(size, "reproduced entry3 MM/Q7 cells:", n_ok, "E2-MM", len(pd.concat(got["E2", "MM"])), round(pd.concat(got["E2", "MM"]).pips.sum()))
    rows, halves, per = [], [], []
    for entry in ENTRIES:
        for x in EXITS:
            R2 = 0
            for y in (1, 2):
                d = got[entry, x][y - 1]; R = random_totals(d, *E[y - 1]); R2 = R2 + R
                rows.append(dict(size=size, entry=entry, exit=x, year=str(y), **stats(d, days[y - 1], R)))
            d = pd.concat(got[entry, x], ignore_index=True)
            rows.append(dict(size=size, entry=entry, exit=x, year="1+2", **stats(d, sum(days), R2)))
            et = pd.DatetimeIndex(t[d.i.values.astype(int)])
            for q in range(4):
                e = d[(et >= HALF[q]) & (et < HALF[q + 1])]
                halves.append(dict(size=size, entry=entry, exit=x, half=q + 1, start=str(HALF[q].date()), trades=len(e), wins=int((e.pips > 0).sum()), net_pips=round(float(e.pips.sum()), 1)))
            z = d.copy(); z.insert(0, "xexit", x); z.insert(0, "entry_type", entry)
            z["entry_jst"] = [str(pd.Timestamp(t[int(i)]) + pd.Timedelta("9h")) for i in z.i]
            per.append(z)
        # HOLD applied to exactly RC's entries
        same = []
        for y in (0, 1):
            tr = run(W, S[entry], "RC", *E[y], ev)
            same.append(frame(W, [W.ltrade(dict(u["sig"], mode="mm"), "hold", E[y][1]) for u in tr]))
        d = pd.concat(same, ignore_index=True)
        rows.append(dict(size=size, entry=entry, exit="HOLD_on_RC_entries", year="1+2", trades=len(d), wins=int((d.pips > 0).sum()), losses=int((d.pips <= 0).sum()),
                         net_pips=round(float(d.pips.sum()), 1), reached_1x=int((d.mfe >= d.stopd).sum()), gave_back=int(((d.mfe >= d.stopd) & (d.pips <= 0)).sum())))
    pd.DataFrame(rows).to_csv(HERE / f"tables/rows_{size}.csv", index=False)
    pd.DataFrame(halves).to_csv(HERE / f"tables/halves_{size}.csv", index=False)
    pd.concat(per).round(3).to_csv(HERE / f"tables/trades_{size}.csv", index=False)
    print(size, "days", days)
    pd.set_option("display.width", 400)
    print(pd.DataFrame(rows).drop(columns=["size", "yen"]).query("year=='1+2'").to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
