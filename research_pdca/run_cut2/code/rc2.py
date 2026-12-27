"""EXPERIMENT (study gate not passed). Near stop at the neckline and 'no force' exits on top of run_cut's RC. Rules: ../PREREG.md
python -B rc2.py SIZE"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/run_cut/code"))
from rc import load, ends, events, mfe, PIP, HALF, ENTRIES, M          # noqa: E402,F401
import numpy as np, pandas as pd

ROWS = {"RC": (False, None, False), "RC+N": (True, None, False), "RC+N+F1": (True, "F1", False), "RC+N+F2": (True, "F2", False),
        "RC+N+F3": (True, "F3", False), "RC+N+W": (True, None, True), "RC+N+F3+W": (True, "F3", True)}


def hist_of(b):
    c = pd.Series(b["c"])
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    h = macd - macd.ewm(span=9, adjust=False).mean()
    h.iloc[:34] = np.nan
    return h.values


def flow(m1, b, s):
    """situation2 A24dir: > 0 with the trade, < 0 against, nan unknown."""
    i = int(np.searchsorted(m1["end"], b["end"][s["i1"]], side="right")) - 1
    return (b["c"][s["i1"]] - m1["c"][i - 1440]) * s["side"] if i >= 1440 else np.nan


def trade(W, s, entry_type, row, ev, hist, hi):
    use_n, F, _ = ROWS[row]
    use_n = use_n and entry_type != "E1"
    b, t = W.B["M15"], W.t; sg = s["side"]
    i = int(np.searchsorted(t, b["end"][s["i"]]))
    entry = W.ao[i] if sg > 0 else W.bo[i]
    stop = s["stop"]; level = stop; steps = []; brk = None; k = None; why = None
    neck = s["neck"]
    dist = sg * (entry - (stop if entry_type == "E1" else neck))        # N distance (price)
    je = int(np.searchsorted(b["end"], t[i], side="right"))
    n1 = je - s["i1"]
    ext = b["h"] if sg > 0 else b["l"]
    best, seen = 0.0, i
    run_ext, newx = None, {}
    for j in range(je, len(b["c"])):
        c = b["c"][j]
        q = int(np.searchsorted(t, b["end"][j]))
        stairs = sg * (c - level) < 0
        back = use_n and sg * (c - neck) < 0
        # bookkeeping for F
        newx[j] = run_ext is not None and sg * (ext[j] - run_ext) > 0
        if run_ext is None or newx[j]: run_ext = ext[j]
        upto = min(q, hi)
        if upto > seen:
            x = W.bh[seen:upto].max() if sg > 0 else W.al[seen:upto].min()
            best = max(best, sg * (x - entry)); seen = upto
        fired = False
        if F == "F1":
            if j == je + n1: fired = not (sg * ((ext[je + 1:j + 1].max() if sg > 0 else ext[je + 1:j + 1].min()) - ext[je]) > 0)
        elif F == "F2":
            if j - 2 >= je:
                x = sg * hist[j - 3:j + 1]
                fired = bool(x[3] < x[2] < x[1] < x[0]) and not any(newx[q_] for q_ in (j - 2, j - 1, j))
        elif F == "F3":
            fired = best > 0 and best >= dist and sg * (c - (entry + sg * best / 2)) < 0
        if stairs or back or fired:
            if q < hi:
                brk, k = j, q
                if stairs and not (back and sg * (neck - level) > 0): why = "stairs"
                elif back: why = "neck"
                else: why = F
            break
        if q >= hi: break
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
        j, how = k, why; ex = W.bo[j] if sg > 0 else W.ao[j]
    else:
        j, how = hi - 1, "end"; ex = W.bc[j] if sg > 0 else W.ac[j]
    hs = sg * hist[s["i"]]
    return dict(side=sg, i=i, j=j, entry=entry, exit=ex, pips=sg * (ex - entry) / PIP - 0.5, how=how, stop=stop, neck=neck,
                stopd=sg * (entry - stop) / PIP, nd=dist / PIP, steps=steps, brk=brk, level=float(level), sig=s,
                macd_side=bool(hs > 0))


def run(W, src, entry_type, row, ev, hist, lo, hi, m1):
    b, t = W.B["M15"], W.t
    out, last, taken = [], {}, set()
    for s in sorted(src, key=lambda s: (s["end"], s["dist"])):
        i = int(np.searchsorted(t, b["end"][s["i"]]))
        if not lo <= i < hi: continue
        if ROWS[row][2] and flow(m1, b, s) < 0: continue
        entry = W.ao[i] if s["side"] > 0 else W.bo[i]
        if s["side"] * (entry - s["stop"]) <= 0: continue
        if (i, s["side"]) in taken: continue
        if any(last.get(q, -1) >= i for q in s["members"]): continue
        u = trade(W, s, entry_type, row, ev, hist, hi)
        out.append(u); taken.add((i, s["side"]))
        for q in s["members"]: last[q] = max(last.get(q, -1), u["j"])
    return out


def frame(W, tr):
    cols = ["side", "i", "j", "entry", "exit", "pips", "how", "stop", "neck", "stopd", "nd", "mfe", "hold_h", "steps", "macd_side"]
    rows = [dict({k: u[k] for k in ("side", "i", "j", "entry", "exit", "pips", "how", "stop", "neck", "stopd", "nd", "macd_side")},
                 mfe=mfe(W, u), hold_h=(W.t[u["j"]] - W.t[u["i"]]) / np.timedelta64(1, "h"), steps=len(u["steps"])) for u in tr]
    return pd.DataFrame(rows, columns=cols)


def m1_bars():
    return load("tiny")[0].B["M15"]


def main(size):
    m1 = m1_bars()                       # load("tiny") also points watch_lines at tiny; load(size) after it
    W, S = load(size); m, t = W.B["M15"], W.t
    assert t[-1] < np.datetime64("2024-02-01", "ns") and m["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    assert m1["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    ev, hist = events(m, 2.0), hist_of(m)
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

    def stats(d, nd_, R):
        n = len(d)
        if not n: return dict(trades=0, wins=0, losses=0, net_pips=0.0)
        P = d.pips.values.astype(float); w = d[d.pips > 0]; l = d[d.pips <= 0]
        f = lambda v, k=1: round(float(v), k)
        return dict(trades=n, wins=len(w), losses=len(l), win_pct=f(100 * len(w) / n), net_pips=f(P.sum()), yen=f(P.sum() * 100, 0),
                    avg_win=f(w.pips.mean()) if len(w) else np.nan, avg_loss=f(l.pips.mean()) if len(l) else np.nan, largest_loss=f(P.min()),
                    med_nd=f(d.nd.median()), nd_le1=int((d.nd <= 1).sum()), med_stopd=f(d.stopd.median()),
                    gave_back=int(((d.mfe >= d.stopd) & (d.pips <= 0)).sum()), gave_back_n=int(((d.mfe >= d.nd) & (d.mfe > 0) & (d.pips <= 0)).sum()),
                    per_day=f(n / nd_, 3), per_week=f(5 * n / nd_, 2), without_top5=f(P.sum() - np.sort(P)[::-1][:5].sum()),
                    rand_mean=f(R.mean()), rand_p95=f(np.percentile(R, 95)), p=f((R >= P.sum() - 1e-9).mean(), 3),
                    how=" ".join(f"{k}:{v}" for k, v in d.how.value_counts().items()), macd_on_side=int(d.macd_side.sum()))

    got = {(e, r): [frame(W, run(W, S[e], e, r, ev, hist, *E[y], m1)) for y in (0, 1)] for e in ENTRIES for r in ROWS}
    # reproduction of run_cut RC, trade by trade
    old = pd.read_csv(ROOT / f"research_pdca/run_cut/tables/trades_{size}.csv")
    for e in ENTRIES:
        a = pd.concat(got[e, "RC"]); o = old[(old.entry_type == e) & (old.xexit == "RC")]
        assert len(a) == len(o) and (a.i.values == o.i.values).all() and (a.j.values == o.j.values).all() and np.allclose(a.pips, o.pips, atol=2e-3), (e, len(a), len(o))
    a = pd.concat(got["E2", "RC"]); print(size, "reproduced run_cut RC trade by trade; E2", len(a), round(a.pips.sum()))
    rows, halves, per = [], [], []
    for e in ENTRIES:
        for r in ROWS:
            R2 = 0
            for y in (1, 2):
                d = got[e, r][y - 1]; R = random_totals(d, *E[y - 1]); R2 = R2 + R
                rows.append(dict(size=size, entry=e, row=r, year=str(y), **stats(d, days[y - 1], R)))
            d = pd.concat(got[e, r], ignore_index=True)
            rows.append(dict(size=size, entry=e, row=r, year="1+2", **stats(d, sum(days), R2)))
            et = pd.DatetimeIndex(t[d.i.values.astype(int)])
            for q in range(4):
                x = d[(et >= HALF[q]) & (et < HALF[q + 1])]
                halves.append(dict(size=size, entry=e, row=r, half=q + 1, start=str(HALF[q].date()), trades=len(x), wins=int((x.pips > 0).sum()), net_pips=round(float(x.pips.sum()), 1)))
            z = d.copy(); z.insert(0, "row", r); z.insert(0, "entry_type", e)
            z["entry_jst"] = [str(pd.Timestamp(t[int(i)]) + pd.Timedelta("9h")) for i in z.i]
            per.append(z)
    pd.DataFrame(rows).to_csv(HERE / f"tables/rows_{size}.csv", index=False)
    pd.DataFrame(halves).to_csv(HERE / f"tables/halves_{size}.csv", index=False)
    pd.concat(per).round(3).to_csv(HERE / f"tables/trades_{size}.csv", index=False)
    print(size, "days", days)


if __name__ == "__main__":
    main(sys.argv[1])
