"""EXPERIMENT (実験; no study_gate). Base rates of continuation after a pullback. Rules: ../PREREG.md
python -B base.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/wave_pick2/code"))
import numpy as np, pandas as pd
from wx import live_x                      # noqa: E402
from wp import reversal, far               # noqa: E402
import own                                 # noqa: E402

RULES = ("R2x", "R3x", "Z2", "Z3", "H1x")
LEVELS = (23.6, 38.2, 50.0, 61.8)
OUT = ("touch", "close", "sym", "sym0")
BACK, K, NSIM = 0.786, 0.25, 500
Y2 = np.datetime64("2023-02-01", "ns")
END = np.datetime64("2024-02-01", "ns")


def m1_data():
    m = own.load()
    assert m.t.max() < pd.Timestamp("2024-02-01")
    return m[m.t >= pd.Timestamp("2022-02-11")].reset_index(drop=True)


def m5_bars(m):
    g = m.groupby(m.t.dt.floor("5min").values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    d = {k: g[k].values.astype(float) for k in "ohlc"}
    s = pd.DatetimeIndex(g.index)
    d["start"] = s.values.astype("datetime64[ns]"); d["end"] = d["start"] + np.timedelta64(5, "m")
    ny = s.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    d["day"], d["tod"] = ny.normalize().values, ((ny - ny.normalize()) // pd.Timedelta("5min")).values
    return d


def make_bars(m):
    """same filters as scene4 core.load_bars, from an M1 frame"""
    B = {}
    for tf in ("H4", "H1"):
        b = own.bars(m, tf)
        keep = np.asarray(pd.DatetimeIndex(b["end"]) <= pd.Timestamp("2024-02-01"))
        if tf == "H4":
            ny = pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York")
            keep &= ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        B[tf] = {k: v[keep] for k, v in b.items()}
    return B


def zig_states(b, k):
    """per bar: list of watched legs dict(side, s=(bar, price), e=(bar, price))"""
    out = []
    for i, P in enumerate(reversal(b, k)):
        legs = []
        if len(P) >= 2:
            s, e = P[-2], P[-1]
            side = 1 if e[0] == "H" else -1
            legs.append(dict(side=side, s=(s[1], float(s[2])), e=(e[1], float(e[2]))))
        if len(P) >= 1:
            t, q, p, _ = P[-1]
            side = 1 if t == "L" else -1
            if i > q: legs.append(dict(side=side, s=(q, float(p)), e=far(b, side, q + 1, i)))
        out.append(legs)
    return out


def states(B):
    W = {}
    for name, k in (("R2x", 2.0), ("R3x", 3.0)):
        W[name] = ("H4", [[w] if w else [] for w in live_x(B["H4"], k)])
    W["Z2"], W["Z3"] = ("H4", zig_states(B["H4"], 2.0)), ("H4", zig_states(B["H4"], 3.0))
    W["H1x"] = ("H1", [[w] if w else [] for w in live_x(B["H1"], 3.0)])
    return W


def events(m5, b, S):
    """-> events, dropped counts. Uses for each event only bars up to the touch bar."""
    N = len(m5["c"])
    x = np.searchsorted(b["end"], m5["start"], side="right") - 1        # last closed bar before each M5 bar
    first = np.searchsorted(x, np.arange(len(b["c"])), side="left")     # first M5 bar that sees state i
    last = np.searchsorted(x, np.arange(len(b["c"])), side="right")
    H, L = m5["h"], m5["l"]
    cur, out, seen_ev = {}, [], set()
    drop = dict(early=0, newhigh=0, through=0)
    for i, legs in enumerate(S):
        lo, hi = first[i], last[i]
        if lo >= hi: continue
        for w in legs:
            sg, q = w["side"], w["s"][0]
            key = (sg, q)
            x_ = H if sg > 0 else -L                       # signed: with the wave = up
            y_ = L if sg > 0 else -H
            E = sg * w["e"][1]; Sx = sg * w["s"][1]
            # end bar: the M5 bar inside the extreme bar (or later, up to this close) that made E
            a = int(np.searchsorted(m5["start"], b["start"][w["e"][0]]))
            z = int(np.searchsorted(m5["start"], b["end"][i]))
            hit = np.flatnonzero(x_[a:z] >= E - 1e-9)
            if not len(hit): continue
            e = a + int(hit[0])
            if key in cur and cur[key][0] > E + 1e-9: E, e = cur[key]      # M5 end seen earlier is higher
            n = e + 1
            while n < hi:
                # walk to the next new extreme
                nx = np.flatnonzero(x_[n:hi] > E + 1e-9)
                stop = n + int(nx[0]) if len(nx) else hi
                size = E - Sx
                if size > 0:
                    for f in LEVELS:
                        ek = (key, round(E, 5), f)
                        if ek in seen_ev: continue
                        lv = E - f / 100 * size
                        t = np.flatnonzero(y_[e + 1:min(stop + 1, hi)] <= lv + 1e-9)
                        if not len(t): continue
                        j = e + 1 + int(t[0]); seen_ev.add(ek)
                        if j < lo: drop["early"] += 1
                        elif x_[j] > E + 1e-9: drop["newhigh"] += 1
                        elif y_[j] <= E - BACK * size + 1e-9: drop["through"] += 1
                        else: out.append(dict(j=j, e=e, side=sg, wave=(sg, q), level=f, E=E, S=Sx, size=size))
                if stop >= hi: break
                E, e, n = x_[stop], stop, stop + 1
            cur[key] = (E, e)
    return out, drop


class Boot:
    def __init__(self, m5, seed=123):
        pc = np.r_[m5["o"][0], m5["c"][:-1]]
        rng = np.random.default_rng(seed)
        self.Y = {}
        year = 1 + (m5["start"] >= Y2)
        days, start_of = np.unique(m5["day"], return_index=True)
        stop_of = np.r_[start_of[1:], len(pc)]
        for y in (1, 2):
            ids = [d for d in range(len(days)) if year[start_of[d]] == y and stop_of[d] - start_of[d] > 200]
            pick = rng.choice(ids, 6000)
            idx = np.concatenate([np.arange(start_of[d], stop_of[d]) for d in pick])
            ln = stop_of[pick] - start_of[pick]
            st = np.r_[0, np.cumsum(ln)[:-1]]
            C = np.cumsum((m5["c"] - pc)[idx]); P = np.r_[0, C[:-1]]
            self.Y[y] = dict(h=P + (m5["h"] - pc)[idx], l=P + (m5["l"] - pc)[idx], c=C, P=P, st=st[:2000], ln=ln[:2000], tod=m5["tod"][idx])


def race(up, dn, hi_, lo_, n):
    """up/dn: levels (start = 0). hi_(rows, k0, k1), lo_: values at steps k0..k1. -> +1 up first, -1 down first, 0 none/tie"""
    res = np.zeros(n[0], int); live = np.arange(n[0]); k0, w = 0, 256
    while len(live) and k0 < n[1]:
        k1 = min(k0 + w, n[1])
        a = hi_(live, k0, k1) > up + 1e-9; b = lo_(live, k0, k1) < dn - 1e-9
        ia = np.where(a.any(1), a.argmax(1), 10 ** 9); ib = np.where(b.any(1), b.argmax(1), 10 ** 9)
        done = (ia < 10 ** 9) | (ib < 10 ** 9)
        res[live[done]] = np.sign(ib[done] - ia[done])
        live = live[~done]; k0, w = k1, min(w * 2, 4096)
    return res


def measure(m5, h4_last, boot, ev, seed=123):
    """adds real / boot chance / flip chance to each event"""
    rng = np.random.default_rng(seed)
    cache = {}
    N = len(m5["c"])
    for u in ev:
        ck = (u["j"], u["side"], round(u["E"], 5), round(u["size"], 5), u["level"])
        if ck in cache: u.update(cache[ck]); continue
        j, sg, E, size, f = u["j"], u["side"], u["E"], u["size"], u["level"]
        c0 = sg * m5["c"][j]
        rem = N - j - 1
        lv = E - f / 100 * size
        yj = sg * (m5["l"] if sg > 0 else m5["h"])[j]
        xj = sg * (m5["h"] if sg > 0 else m5["l"])[j]
        bars = dict(touch=(E - c0, E - BACK * size - c0), close=(E - c0, E - BACK * size - c0),
                    sym=(lv + K * size - c0, lv - K * size - c0), sym0=(K * size, -K * size))
        if not (yj > lv - K * size and xj < lv + K * size): bars.pop("sym")
        r = {}
        rh = sg * (m5["h" if sg > 0 else "l"][j + 1:] - m5["c"][j])
        rl = sg * (m5["l" if sg > 0 else "h"][j + 1:] - m5["c"][j])
        rc = sg * (m5["c"][j + 1:] - m5["c"][j])
        cl = h4_last[np.searchsorted(h4_last, j, side="right"):] - j - 1      # offsets of H4 closes after j
        Y = boot.Y[1 + int(m5["start"][j] >= Y2)]
        d = rng.integers(0, len(Y["st"]), NSIM)
        s0 = Y["st"][d] + np.minimum(m5["tod"][j] + 1, Y["ln"][d] - 1)
        base = Y["P"][s0]
        H_, L_, C_ = Y["h"], Y["l"], Y["c"]
        assert s0.max() + rem < len(C_)

        def vals(arr, rows, k0, k1):
            return arr[s0[rows][:, None] + np.arange(k0, k1)] - base[rows][:, None]
        for o in OUT:
            if o not in bars:
                r[o] = (0, np.nan, np.nan); continue
            up, dn = bars[o]
            if o == "close":
                real = race(up, dn, lambda _, a, b: rc[cl[a:b]][None], lambda _, a, b: rc[cl[a:b]][None], (1, len(cl)))[0]

                def v(rows, k0, k1):
                    z = sg * (C_[s0[rows][:, None] + cl[k0:k1]] - base[rows][:, None]); return z
                sim = race(up, dn, v, v, (NSIM, len(cl)))
                mir = race(up, dn, lambda _, a, b: -rc[cl[a:b]][None], lambda _, a, b: -rc[cl[a:b]][None], (1, len(cl)))[0]
            else:
                real = race(up, dn, lambda _, a, b: rh[a:b][None], lambda _, a, b: rl[a:b][None], (1, rem))[0]
                top, bot = (H_, L_) if sg > 0 else (L_, H_)
                sim = race(up, dn, lambda rows, a, b: sg * vals(top, rows, a, b), lambda rows, a, b: sg * vals(bot, rows, a, b), (NSIM, rem))
                mir = race(up, dn, lambda _, a, b: -rl[a:b][None], lambda _, a, b: -rh[a:b][None], (1, rem))[0]
            na, nb = (sim == 1).sum(), (sim == -1).sum()
            pb = na / (na + nb) if na + nb else np.nan
            two = [z for z in (real, mir) if z]
            pf = np.mean([z == 1 for z in two]) if two else np.nan
            r[o] = (int(real), float(pb), float(pf))
        cache[ck] = r; u.update(r)


def pb_tail(ps, k):
    """P(X >= k), P(X <= k) for independent Bernoulli(ps)"""
    d = np.zeros(len(ps) + 1); d[0] = 1
    for n, p in enumerate(ps):
        d[1:n + 2] = d[1:n + 2] * (1 - p) + d[:n + 1] * p; d[0] *= 1 - p
    return float(min(1, d[k:].sum())), float(min(1, d[:k + 1].sum()))


def cell(E, o):
    V = [u[o] for u in E if u[o][0] != 0 and np.isfinite(u[o][1])]
    n = len(V)
    if not n: return dict(n=0)
    real = np.array([v[0] == 1 for v in V]); k = int(real.sum())
    out = dict(n=n, cont=k, back=n - k, share=100 * k / n, waves=len({u["wave"] for u in E if u[o][0] != 0}))
    for nm, c in (("boot", 1), ("flip", 2)):
        ps = np.array([v[c] for v in V]); ps = np.where(np.isfinite(ps), ps, 0.5)
        up, dn = pb_tail(ps, k)
        out[nm] = 100 * ps.mean()
        out["p_" + nm] = up if o in ("touch", "close") else min(1, 2 * min(up, dn))
    if o == "sym0":
        up, dn = pb_tail(np.full(n, 0.5), k); out["p_half"] = min(1, 2 * min(up, dn))
    return out


def run(m, rules=RULES, seed=123):
    B = make_bars(m); m5 = m5_bars(m); W = states(B)
    h4_last = np.searchsorted(m5["end"], B["H4"]["end"], side="right") - 1
    h4_last = np.unique(h4_last[h4_last >= 0])
    boot = Boot(m5, seed)
    ALL, drops = {}, {}
    for rule in rules:
        tf, S = W[rule]
        ev, drop = events(m5, B[tf], S)
        measure(m5, h4_last, boot, ev, seed)
        ALL[rule], drops[rule] = ev, drop
        print(rule, "events", len(ev), "dropped", drop, flush=True)
    for rule, ev in ALL.items():
        for u in ev:
            u["year"] = 1 + int(m5["start"][u["j"]] >= Y2)
            u["age_h"] = float((m5["end"][u["j"]] - m5["end"][u["e"]]) / np.timedelta64(1, "h"))
            u["touch_time"] = m5["start"][u["j"]]
            u["larger"] = ""
            if rule in ("R2x", "H1x"):
                i = int(np.searchsorted(B["H4"]["end"], m5["start"][u["j"]], side="right")) - 1
                big = W["R3x"][1][i] if i >= 0 else []
                if big: u["larger"] = "with" if big[0]["side"] == u["side"] else "against"
    return B, m5, ALL, drops


AGES = (("<12h", 0, 12), ("12-48h", 12, 48 + 1e-9), (">48h", 48 + 1e-9, 1e9))


def tables(ALL):
    rows = []
    for rule, ev in ALL.items():
        for f in LEVELS:
            E = [u for u in ev if u["level"] == f]
            firsts, seen_ = [], set()
            for u in sorted(E, key=lambda u: u["j"]):
                if u["wave"] not in seen_: seen_.add(u["wave"]); firsts.append(u)
            splits = [("main", "all", E)]
            splits += [("age", nm, [u for u in E if lo <= u["age_h"] < hi]) for nm, lo, hi in AGES]
            if rule in ("R2x", "H1x"):
                splits += [("larger", s, [u for u in E if u["larger"] == s]) for s in ("with", "against")]
            splits += [("first_of_wave", "all", firsts)]
            for split, group, G in splits:
                for o in OUT:
                    if split == "first_of_wave" and o not in ("touch", "sym0"): continue
                    for yn, ys in (("year1", (1,)), ("year2", (2,)), ("both", (1, 2))):
                        rows.append(dict(rule=rule, level=f, split=split, group=group, outcome=o, period=yn, **cell([u for u in G if u["year"] in ys], o)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    m = m1_data()
    B, m5, ALL, drops = run(m)
    T = tables(ALL)
    T.round(dict(share=1, boot=1, flip=1)).to_csv(HERE / "tables/cells.csv", index=False)
    pd.DataFrame([dict(rule=r, **d) for r, d in drops.items()]).to_csv(HERE / "tables/dropped.csv", index=False)
    rows = [dict(rule=r, level=u["level"], touch_utc=str(u["touch_time"])[:16], year=u["year"], side=u["side"], start=round(u["side"] * u["S"], 3),
                 end=round(u["side"] * u["E"], 3), age_h=round(u["age_h"], 1), larger=u["larger"],
                 **{o: u[o][0] for o in OUT}, **{o + "_chance": round(u[o][1], 3) for o in OUT}) for r, ev in ALL.items() for u in ev]
    pd.DataFrame(rows).to_csv(HERE / "tables/events.csv", index=False)
    print("done")
