"""python -B run.py <base|M30|M15|M5>   (rules: ../PLAN.md). EXPERIMENT. Data < 2024-02-01 (own.load)."""
import sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
for p in ("zone_year2/check", "small_same_entry/code", "clean_v2/code", "exit_chart/code"):
    sys.path.insert(0, str(HERE.parent / p))
import numpy as np, pandas as pd
import own, gen, v2
from own import PIP

gen.DUR.update(M5="5min", M30="30min")
FRAMES = dict(base=(("D", "H4"), ("H4", "H1"), "M15"), M30=(("H4", "H1"), ("M30",), "M5"),
              M15=(("H4", "H1"), ("M15",), "M5"), M5=(("H1", "M15"), ("M5",), "M1"))
LEVELS, EXITS = (0.5, 0.618), ("E1", "E2", "SYM")
DRAWS, GRID, MKT_EXTRA = 1000, 10, 0.5
BASE = (0.5, 0.1)                                           # stop slippage, fill-through (pips)
SENS = [(1.5, 0.1), (0.5, 0.5), (0.5, 1.0)]
CUT = pd.Timestamp("2024-02-01")


class World:
    def __init__(self):
        m = own.load()
        assert m.t.max() < CUT
        self.D = gen.Data(m); self.t = self.D.t; self.N = len(self.t)
        W = own.Walk(self.D)
        self.spread = np.maximum(W.ask[3] - W.bid[3], 0.4 * PIP)
        self.S = {}
        for s in (1, -1):                                   # everything in "buy" form (price * s)
            inn, out = (W.ask, W.bid) if s > 0 else (W.bid, W.ask)
            o, h, l, c = out
            self.S[s] = dict(o=s * o, h=s * (h if s > 0 else l), l=s * (l if s > 0 else h), c=s * c,
                             inO=s * inn[0], inL=s * inn[2 if s > 0 else 1])
        for tf in ("H4", "D"):                              # clean v2: no one-minute Friday bar
            b = self.D.bars(tf)
            ny = pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York")
            keep = np.asarray(~((ny.dayofweek == 4) & (ny.hour >= 17)))
            self.D.B[tf] = {k: v[keep] for k, v in b.items()}
        self._legs, self._sw = {}, {}

    def legs(self, tf, s):
        if (tf, s) not in self._legs:
            self._legs[tf, s] = v2.legs(own.mirror(self.D.bars(tf), s))
        return self._legs[tf, s]

    def swings(self, etf, s):
        if (etf, s) not in self._sw:
            h = own.mirror(self.D.bars(etf), s)["h"]
            V = np.lib.stride_tricks.sliding_window_view(h, 11)
            mid = V[:, 5]
            self._sw[etf, s] = np.flatnonzero((mid > V[:, :5].max(1)) & (mid >= V[:, 6:].max(1))) + 5
        return self._sw[etf, s]

    def minute(self, when):
        return int(np.searchsorted(self.t, np.datetime64(when, "ns")))


def levels(W, htf, s, dirs, etf):
    """clean v2 wave, as known at the close of each entry-frame bar."""
    L, H = own.mirror(W.D.bars(etf), s), own.mirror(W.D.bars(htf), s)
    st, flip, lows, snap, ext, anc = W.legs(htf, s)
    n = len(L["c"])
    ok = np.ones(n, bool)
    for tf in {htf, *dirs}:
        j = np.searchsorted(W.D.bars(tf)["end"], L["end"], side="right") - 1
        ok &= (j >= 0) & (W.legs(tf, s)[0][np.clip(j, 0, None)] == 1)
    J = (np.searchsorted(H["end"], L["end"], side="right") - 1).tolist()
    h, l = L["h"], L["l"]; hl, ll = h.tolist(), l.tolist()
    Hh, Hl, Hc = H["h"], H["l"], H["c"]
    lo_i = np.searchsorted(L["start"], H["start"]); hi_i = np.searchsorted(L["start"], H["end"])
    first_after = hi_i.tolist()
    wbar = (np.searchsorted(H["start"], L["start"], side="right") - 1).tolist()
    out = [None] * n
    state_j = -2; top_h = None; form_i = -1; memo = {}
    for u in range(n):
        j = J[u]
        if j != state_j:
            top_h = int(flip[j] + np.argmax(Hh[flip[j]:j+1])) if j >= 0 and st[j] == 1 else None
            state_j = j; form_i = -1; memo = {}
            if j >= 0:
                s0 = first_after[j]
                if s0 < u: form_i = s0 + int(np.argmax(h[s0:u]))
        if j >= 0 and u >= first_after[j] and (form_i < 0 or hl[u] > hl[form_i]):
            form_i = u
        if top_h is None: continue
        formh = hl[form_i] if form_i >= 0 else -np.inf
        e = ext[j]; k = snap[j]
        newhigh = formh > Hh[e]
        if ("q", newhigh) not in memo:
            memo["q", newhigh] = ((lows[k-1] if k else None) if newhigh
                                  else next((x for x in reversed(lows[:k]) if x < e), None))
        q = memo["q", newhigh]
        if q is None or q < anc[j]: continue
        if ("k", q) not in memo:
            kk = q + int(np.argmax(Hh[q:j+1]))
            memo["k", q] = (float(Hh[kk]), int(lo_i[kk] + np.argmax(h[lo_i[kk]:hi_i[kk]])),
                            float(Hl[q+1:j+1].min()) if j > q else np.inf)
        zc, ic, after_min = memo["k", q]
        a = float(Hl[q]); z, ti = (formh, form_i) if formh > zc else (zc, ic)
        if not z > a: continue
        dead = False
        if u > ti:
            wt = wbar[ti]
            if j > wt:
                if ("c", wt) not in memo: memo["c", wt] = float(Hc[wt+1:j+1].min())
                dead = memo["c", wt] < z - 0.786 * (z - a)
            if not dead:
                dead = l[ti+1:u+1].min() < a or after_min < a or (u >= first_after[j] and l[first_after[j]:u+1].min() < a)
        out[u] = (a, z, ti, q, bool(dead))
    return out, ok


def orders(W, lv, ok, htf, s, etf, level):
    """State machine of the waiting order. Returns one record per pullback that ever had an order."""
    L = own.mirror(W.D.bars(etf), s); X = W.S[s]
    l, c, o = L["l"].tolist(), L["c"].tolist(), L["o"].tolist()
    m0 = np.searchsorted(W.t, L["start"]); m1 = np.searchsorted(W.t, L["end"])
    end = L["end"]
    used, pulls = set(), []
    cur = None; rec = None; done = False; live = False; P = None; visit = False
    lo_y = np.datetime64(own.YEARS[1][0])
    for u in range(len(c)):
        # 1. this bar, with what was decided at the previous close
        if cur is not None and not done:
            if live:
                rec["win"].append((int(m0[u]), int(m1[u])))
                if not visit and l[u] <= P + 1e-9:
                    visit = True
                    k = int(m0[u] + np.argmax(X["l"][m0[u]:m1[u]] <= P + 1e-9))
                    rec.update(touched=True, P=P, tu=u, tk=k, ttime=end[u], vend=end[u], a=rec["na"], z=rec["nz"],
                               buf=rec["nbuf"], sig=None, cancel=int(m1[u]))
                elif visit:
                    rec["cancel"] = int(m1[u])
            elif not visit and P is not None and u > cur[0] and l[u] <= P + 1e-9:
                done = True
        # 2. close of this bar
        g = lv[u]
        key = None if g is None else (g[2], g[3])
        if key != cur:
            if cur is not None and (visit or done): used.add(cur[0])
            cur = key; visit = False; rec = None; P = None; live = False
            done = cur is not None and cur[0] in used
            first = True
        else:
            first = False
        if g is None or done:
            live = False; continue
        a, z, ti, q, dead = g
        if u < ti:
            live = False; continue
        if dead:
            done = True; live = False; continue
        if visit:
            rec["vend"] = end[u]
            if u > rec["tu"] and rec["sig"] is None and ok[u] and c[u] > c[u-1] and c[u] > o[u]:
                k = int(np.searchsorted(W.t, end[u])) - 1
                buf = W.spread[k] + PIP
                if a - buf < c[u] < z: rec["sig"] = u
            live = live and bool(ok[u])                     # after a touch a cancel is final
            continue
        newP = z - level * (z - a)
        if P is None and u > ti and (min(l[ti+1:u+1]) <= newP + 1e-9):
            done = True; live = False; continue
        P = newP
        if c[u] <= P:
            done = True; live = False; continue
        live = bool(ok[u]) and end[u] >= lo_y
        if live:
            k = int(np.searchsorted(W.t, end[u])) - 1
            buf = W.spread[k] + PIP
            if rec is None:
                ib = max(0, u - 1)
                rec = dict(s=s, htf=htf, etf=etf, ptime=end[u], pu=u, pclose=c[u], pa=a, pz=z, pbuf=buf, pP=P, q=int(q),
                           ti=int(ti), win=[], touched=False)
                pulls.append(rec)
            rec.update(na=a, nz=z, nbuf=buf)
    return pulls


def first(i, end, fn):
    a, step = i, 512
    while a < end:
        b = min(end, a + step); m = fn(a, b)
        if m.any(): return a + int(np.argmax(m))
        a, step = b, step * 4
    return None


def walk(W, s, i, stop, target, at_open, slip, thr):
    """(exit price, minute, how). at_open: entered at the minute's open (market) else by a resting order inside it."""
    X = W.S[s]; o, h, l = X["o"], X["h"], X["l"]; tt = target + thr * PIP
    def hit(a, b):
        m = l[a:b] <= stop + 1e-9
        t = h[a:b] >= tt - 1e-9
        if not at_open and a == i: t[0] = False
        return m | t
    k = first(i, W.N, hit)
    if k is None: return X["c"][W.N-1], W.N - 1, "end"
    if l[k] <= stop + 1e-9: return min(o[k], stop - slip * PIP), k, "stop"
    return target, k, "target"


def fill_minute(W, s, P, i, j, thr):
    if j <= i: return None
    m = W.S[s]["inL"][i:j] <= P - thr * PIP + 1e-9
    return i + int(np.argmax(m)) if m.any() else None


def stop_of(a, z, buf, ex):
    return (z - 0.786 * (z - a) if ex == "E2" else a) - buf


def swing_target(W, etf, s, a, z, u, px):
    """nearest confirmed swing high of the entry frame between the wave start and bar u, above px and below z."""
    l = own.mirror(W.D.bars(etf), s)["l"]; h = own.mirror(W.D.bars(etf), s)["h"]
    b, step = u + 1, 256
    while True:
        a0 = max(0, b - step); m = l[a0:b] <= a + 1e-9
        if m.any(): ia = a0 + int(np.flatnonzero(m)[-1]); break
        if a0 == 0: ia = 0; break
        b, step = a0, step * 4
    sw = W.swings(etf, s)
    sw = sw[np.searchsorted(sw, ia):np.searchsorted(sw, u - 5, side="right")]
    v = h[sw]; v = v[(v > px + 1e-9) & (v < z - 1e-9)]
    return float(v.min()) if len(v) else z


def target_of(W, etf, s, ex, a, z, u, px, stop):
    if ex == "E1": return z
    if ex == "E2": return swing_target(W, etf, s, a, z, u, px)
    return px + (px - stop)


def trade(W, s, etf, ex, a, z, buf, u, i, px, at_open, slip, thr, ref=None):
    stop = stop_of(a, z, buf, ex)
    tg = target_of(W, etf, s, ex, a, z, u, px if ref is None else ref, stop)
    if not (stop < px < tg): return None
    x, k, how = walk(W, s, i, stop, tg, at_open, slip, thr)
    return dict(pips=(x - px) / PIP, i=i, k=k, how=how, px=px, stop=stop, target=tg, risk=(px - stop) / PIP)


def year_of(t):
    for y, (a, b) in own.YEARS.items():
        if np.datetime64(a) <= t < np.datetime64(b): return y
    return 0


def once(vis):
    vis = sorted(vis, key=lambda r: (r["ttime"], r["htf"] != "H4" and r["htf"] != "H1", r["htf"] != "H4"))
    keep, last = [], {}
    for r in vis:
        if r["s"] not in last or r["ttime"] > last[r["s"]]:
            keep.append(r); last[r["s"]] = r["vend"]
        else:
            last[r["s"]] = max(last[r["s"]], r["vend"])
    return keep


def cell(W, frame, level, pulls, rng):
    etf = FRAMES[frame][2]
    for r in pulls: r["year"] = year_of(r["ptime"]); r["vyear"] = year_of(r["ttime"]) if r["touched"] else 0
    vis = []
    for y in (1, 2): vis += once([r for r in pulls if r["vyear"] == y])
    rows = []

    def add(kind, ex, r, q, **kw):
        if q is not None:
            rows.append(dict(kind=kind, exit=ex, year=r["vyear"], vid=r["vid"], s=r["s"], htf=r["htf"], ttime=r["ttime"], **q, **kw))

    for vid, r in enumerate(vis):
        r["vid"] = vid; s = r["s"]; a, z, buf, P = r["a"], r["z"], r["buf"], r["P"]
        up = r["tu"] - 1
        for slip, thr in [BASE] + SENS:
            tag = "limit" if (slip, thr) == BASE else f"limit_slip{slip}_thr{thr}"
            k = fill_minute(W, s, P, r["tk"], r["cancel"], thr)
            if k is None: continue
            for ex in EXITS:
                q = trade(W, s, etf, ex, a, z, buf, up, k, P, False, slip, thr)
                add(tag, ex, r, q, sig=r["sig"] is not None)
                if tag == "limit":                          # alternative gap reading
                    op = W.S[s]["inO"][k]
                    if op < P:
                        q2 = trade(W, s, etf, ex, a, z, buf, up, k, op, False, slip, thr)
                        add("gapalt", ex, r, q2 if q2 is not None else q)
                    else:
                        add("gapalt", ex, r, q)
        filled = fill_minute(W, s, P, r["tk"], r["cancel"], BASE[1]) is not None
        L = own.mirror(W.D.bars(etf), s)
        for ex in EXITS:
            if not filled:                                  # what it would have made, filled at L on the touch
                add("unfilled_would", ex, r, trade(W, s, etf, ex, a, z, buf, up, r["tk"], P, False, *BASE), sig=r["sig"] is not None)
            for kind, u in (("mkt_touch", r["tu"]), ("mkt_signal", r["sig"])):
                if u is None: continue
                i = W.minute(L["end"][u] + np.timedelta64(1, "m"))
                if i >= W.N: continue
                px = W.S[s]["inO"][i] + MKT_EXTRA * PIP
                q = trade(W, s, etf, ex, a, z, buf, u, i, px, True, *BASE, ref=L["c"][u])
                if q is not None and not q["px"] < q["target"]: q = None
                add(kind, ex, r, q, filled=filled)

    # random limit orders: pips[pullback, depth]
    pool = [r for r in pulls if r["year"]]
    G = {ex: np.full((len(pool), GRID), np.nan) for ex in EXITS}
    for n, r in enumerate(pool):
        s = r["s"]; a, z, buf, top = r["pa"], r["pz"], r["pbuf"], r["pclose"]
        if not r["win"]: continue
        inL = W.S[s]["inL"]
        lows = [inL[i:j].min() if j > i else np.inf for i, j in r["win"]]
        for ex in EXITS:
            stop = stop_of(a, z, buf, ex)
            for g in range(GRID):
                pr = stop + (g + 0.5) / GRID * (top - stop)
                for (i, j), mn in zip(r["win"], lows):
                    if mn <= pr - BASE[1] * PIP + 1e-9:
                        k = fill_minute(W, s, pr, i, j, BASE[1])
                        q = trade(W, s, etf, ex, a, z, buf, r["pu"], k, pr, False, *BASE)
                        if q is not None: G[ex][n, g] = q["pips"]
                        break
    pick = rng.integers(GRID, size=(len(pool), DRAWS))
    yr = np.array([r["year"] for r in pool]); tch = np.array([r["touched"] for r in pool])
    rand = {}
    for ex in EXITS:
        V = np.take_along_axis(G[ex], pick, axis=1)
        for y in (1, 2):
            for name, m in (("A", yr == y), ("B", (yr == y) & tch)):
                x = V[m]; cnt = (~np.isnan(x)).sum(0)
                rand[ex, y, name] = dict(mean=np.nansum(x, 0) / np.maximum(cnt, 1), n=float(cnt.mean()))
    info = {}
    for y in (1, 2):
        P_ = [r for r in pool if r["year"] == y]
        V_ = [r for r in vis if r["vyear"] == y]
        nf = sum(fill_minute(W, r["s"], r["P"], r["tk"], r["cancel"], BASE[1]) is not None for r in V_)
        info[y] = dict(placed=len(P_), visits=len(V_), filled=nf, signals=sum(r["sig"] is not None for r in V_))
    for r in vis: r.pop("vid")
    return pd.DataFrame(rows), rand, info, vis


def main(frame):
    W = World()
    dirs, waves, etf = FRAMES[frame]
    pulls = {lv: [] for lv in LEVELS}
    for htf in waves:
        for s in (1, -1):
            lev, ok = levels(W, htf, s, dirs, etf)
            for level in LEVELS:
                pulls[level] += orders(W, lev, ok, htf, s, etf, level)
            print(frame, htf, s, {lv: len(p) for lv, p in pulls.items()}, flush=True)
    for level in LEVELS:
        T, rand, info, vis = cell(W, frame, level, pulls[level], np.random.default_rng(91))
        name = f"{frame}_{round(level*1000)}"
        T.round(3).to_csv(HERE / f"tables/trades_{name}.csv.gz", index=False)
        with open(HERE / f"tables/rand_{name}.pkl", "wb") as f:
            pickle.dump(dict(rand=rand, info=info), f)
        print(name, info, T[T.kind == "limit"].groupby(["exit", "year"]).pips.agg(["size", "sum", "mean"]).round(1).to_dict("index"), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
