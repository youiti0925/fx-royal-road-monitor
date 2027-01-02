"""EXPERIMENT (study gate not passed). run_cut2 RC+N with the K56 room test put back against the neckline. Rules: ../PREREG.md
python -B rc3.py SIZE"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/run_cut2/code"))
sys.path.insert(0, str(ROOT / "research_pdca/rr_place/code"))
from rc2 import load, ends, events, hist_of, flow, trade, m1_bars, mfe, PIP, HALF, ROWS as R2ROWS   # noqa: E402,F401
from common import swing_points, places, nearer               # noqa: E402
import numpy as np, pandas as pd

ENTRIES = ("E2a", "E2", "E3")
# row: (run_cut2 exit row, K filter: None / True = taken / False = refused)
ROWS = {"RC+N": ("RC+N", None), "RC+N+K": ("RC+N", True), "RC+N+K+W": ("RC+N+W", True), "RC+N+K+F3": ("RC+N+F3", True),
        "RC+N+K+F3+W": ("RC+N+F3+W", True), "RC+N+notK": ("RC+N", False)}


def room_of(W, s, pts, i, S=None, k=None):
    """K values of one signal at entry minute i. S, k: bands and number of closed line bars (cut-off check)."""
    b, t = W.B["M15"], W.t; sg = s["side"]
    entry = W.ao[i] if sg > 0 else W.bo[i]
    if k is None: k = int(np.searchsorted(W.B["H4"]["end"], t[i], side="right"))
    t1, t2 = places(W, s, entry, W.S4 if S is None else S, pts, k)
    place = nearer(sg, t1, t2)
    rn = sg * (entry - s["neck"]) / PIP + 0.5
    floor = 0.5 * b["a"][s["i"]] / PIP
    risk = max(rn, floor)
    room = np.nan if place is None else sg * (place - entry) / PIP
    ok = bool(place is not None and room >= 2 * risk)
    ok_nofloor = bool(place is not None and rn > 0 and room >= 2 * rn) or bool(place is not None and rn <= 0)
    return dict(t1=t1, t2=t2, place=place, room=float(room), risk_neck=float(rn), floor=float(floor), risk=float(risk), ok=ok, ok_nofloor=ok_nofloor)


def run(W, src, entry_type, row, ev, hist, lo, hi, m1, info):
    base, kf = ROWS[row]
    b, t = W.B["M15"], W.t
    out, last, taken = [], {}, set()
    for s in sorted(src, key=lambda s: (s["end"], s["dist"])):
        i = int(np.searchsorted(t, b["end"][s["i"]]))
        if not lo <= i < hi: continue
        if R2ROWS[base][2] and flow(m1, b, s) < 0: continue
        entry = W.ao[i] if s["side"] > 0 else W.bo[i]
        if s["side"] * (entry - s["stop"]) <= 0: continue
        K = info(s, i)
        if kf is not None and K["ok"] != kf: continue
        if (i, s["side"]) in taken: continue
        if any(last.get(q, -1) >= i for q in s["members"]): continue
        u = trade(W, s, entry_type, base, ev, hist, hi); u["K"] = K
        out.append(u); taken.add((i, s["side"]))
        for q in s["members"]: last[q] = max(last.get(q, -1), u["j"])
    return out


def setup(size):
    m1 = m1_bars()                       # load("tiny") also points watch_lines at tiny; load(size) after it
    W, S = load(size); m, t = W.B["M15"], W.t
    assert t[-1] < np.datetime64("2024-02-01", "ns") and m["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    assert m1["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    ev, hist = events(m, 2.0), hist_of(m)
    pts = swing_points(W.B["H4"])
    cache = {}

    def info(s, i):
        key = id(s)
        if key not in cache: cache[key] = room_of(W, s, pts, i)
        return cache[key]
    return m1, W, S, ev, hist, info


def frame(W, tr):
    rows = []
    for u in tr:
        K = u["K"]; m = mfe(W, u)
        past = bool(K["place"] is not None and m >= K["room"] - 1e-6)
        beyond = bool(K["place"] is not None and u["side"] * (u["exit"] - K["place"]) > 0)
        rows.append(dict({k: u[k] for k in ("side", "i", "j", "entry", "exit", "pips", "how", "stop", "neck", "stopd", "nd")}, mfe=m,
                         place=K["place"], t1=K["t1"], t2=K["t2"], room=K["room"], risk=K["risk"], risk_neck=K["risk_neck"], floor=K["floor"],
                         k_ok=K["ok"], k_ok_nofloor=K["ok_nofloor"], past=past, beyond=beyond))
    cols = ["side", "i", "j", "entry", "exit", "pips", "how", "stop", "neck", "stopd", "nd", "mfe", "place", "t1", "t2", "room", "risk", "risk_neck", "floor", "k_ok", "k_ok_nofloor", "past", "beyond"]
    return pd.DataFrame(rows, columns=cols)


def main(size):
    m1, W, S, ev, hist, info = setup(size)
    m, t = W.B["M15"], W.t
    old = pd.read_csv(ROOT / f"research_pdca/run_cut2/tables/trades_{size}.csv")
    E = ends(t)
    got = {}
    # reproduction first
    for e in ("E2", "E2a", "E3"):
        got[e, "RC+N"] = [frame(W, run(W, S[e], e, "RC+N", ev, hist, *E[y], m1, info)) for y in (0, 1)]
        a = pd.concat(got[e, "RC+N"]); o = old[(old.entry_type == e) & (old.row == "RC+N")] if False else old[(old.entry_type == e) & (old["row"] == "RC+N")]
        assert len(a) == len(o) and (a.i.values == o.i.values).all() and (a.j.values == o.j.values).all() and np.allclose(a.pips, o.pips, atol=2e-3), (e, len(a), len(o))
        print(size, "reproduced run_cut2 RC+N trade by trade:", e, len(a), "trades", round(a.pips.sum()), "pips", flush=True)
    rng = np.random.default_rng(123)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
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
                    avg_win=f(w.pips.mean()) if len(w) else np.nan, avg_loss=f(l.pips.mean()) if len(l) else np.nan, avg=f(P.mean(), 2),
                    med_risk=f(d.risk.median()), med_room=f(d.room.median()) if d.room.notna().any() else np.nan,
                    no_place=int(d.place.isna().sum()), no_place_net=f(d[d.place.isna()].pips.sum()),
                    floored=int((d.floor > d.risk_neck).sum()), floor_flips=int((d.k_ok != d.k_ok_nofloor).sum()),
                    win_past=int(w.past.sum()), win_beyond=int(w.beyond.sum()),
                    gave_back=int(((d.mfe >= d.risk) & (d.pips <= 0)).sum()), loss_over_risk=int((-l.pips > l.risk).sum()),
                    room_ge_2far=int((d.room >= 2 * (d.stopd + 0.5)).sum()), med_farstop=f(d.stopd.median()),
                    per_day=f(n / nd_, 3), per_week=f(5 * n / nd_, 2), without_top5=f(P.sum() - np.sort(P)[::-1][:5].sum()),
                    rand_mean=f(R.mean()), rand_p95=f(np.percentile(R, 95)), p=f((R >= P.sum() - 1e-9).mean(), 3),
                    how=" ".join(f"{k}:{v}" for k, v in d.how.value_counts().items()))

    rows, halves, per = [], [], []
    for e in ENTRIES:
        for r in ROWS:
            if (e, r) not in got:
                got[e, r] = [frame(W, run(W, S[e], e, r, ev, hist, *E[y], m1, info)) for y in (0, 1)]
            T2 = 0
            for y in (1, 2):
                d = got[e, r][y - 1]; R = random_totals(d, *E[y - 1]); T2 = T2 + R
                rows.append(dict(size=size, entry=e, row=r, year=str(y), **stats(d, days[y - 1], R)))
            d = pd.concat(got[e, r], ignore_index=True)
            rows.append(dict(size=size, entry=e, row=r, year="1+2", **stats(d, sum(days), T2)))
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
