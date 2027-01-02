"""python -B find.py : scene finder (../PREREG.md). Finds moments and writes their fixed levels. NO outcome, NO result is computed.  実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "code"), str(ROOT / "research_pdca/sheet20/code"), str(ROOT / "scripts")]
import conditions_gate                                   # noqa: E402
import gen                                               # noqa: E402  (sheet20, read only)
import dow                                               # noqa: E402
from gen import np, pd, JST, own, reversal               # noqa: E402

VARIANTS = {"D": ("D", "last"), "H": ("H4", "last"), "WD": ("D", "whole"), "WH": ("H4", "whole")}
ZZ = {"D": 3, "H4": 2}
H = pd.Timedelta


def prepare(m1):
    F = gen.frames(m1)
    D, W = gen.daily_weekly(F["H1"])
    D["end"] = D.t + H("22h"); W["end"] = W.t + H("4D22h")            # completed day / week, UTC
    last = m1.t.iloc[-1] + H("1min")
    X = dict(H1=F["H1"], H4=F["H4"], D=D[D.end <= last].reset_index(drop=True), W=W[W.end <= last].reset_index(drop=True), M5=F["M5"])
    X["H1"] = X["H1"][X["H1"].end <= last].reset_index(drop=True)
    X["H4"] = X["H4"][X["H4"].end <= last].reset_index(drop=True)
    X["dir"] = {k: dow.direction(X[k]) for k in ("W", "D", "H4")}
    X["atr4"] = gen.atr(X["H4"])
    piv = {}
    for tf, k in ZZ.items():
        x = X[tf]; arr = np.full((2, len(x)), -1)
        for i, P in enumerate(reversal({"h": x.h.values, "l": x.l.values, "a": gen.atr(x)}, k)):
            for row, s in ((0, "L"), (1, "H")):
                arr[row, i] = next((int(p[1]) for p in reversed(P) if p[0] == s), -1)
        piv[tf] = arr
    X["piv"] = piv
    return X


def h1_of(X, tf, b, sg):
    """H1 bar holding the low (sg 1) / high (sg -1) of bar b of timeframe tf."""
    x, h1 = X[tf], X["H1"]
    start = x.t.iloc[b] - (JST if tf == "H4" else H("0h"))           # H4 t is JST bar start; D t is the JST date
    if tf == "D":
        start = x.t.iloc[b] - H("2h") - H("2D" if x.t.iloc[b].dayofweek == 0 else "0h")     # 07:00 JST = 22:00 UTC the day before
    a = int(np.searchsorted(h1.end.values, np.datetime64(start), "right"))
    z = int(np.searchsorted(h1.end.values, np.datetime64(x.end.iloc[b]), "right"))
    v = (h1.l if sg > 0 else h1.h).values[a:max(z, a + 1)]
    return a + int(np.argmin(sg * v))


def bands(x, width, kinds="HL", k=2, lo=-1e9, hi=1e9):
    """gen.levels() with the member pivots kept. Only pivots priced in [lo, hi] are grouped."""
    h, l = x.h.values, x.l.values; P = []
    for i in range(k, len(x) - k):
        if "H" in kinds and lo <= h[i] <= hi and h[i] >= h[i-k:i+k+1].max(): P.append((h[i], i, "H"))
        if "L" in kinds and lo <= l[i] <= hi and l[i] <= l[i-k:i+k+1].min(): P.append((l[i], i, "L"))
    P.sort(); pr = [p[0] for p in P]; left = list(range(len(P))); out = []
    while left:
        best = None
        for n, a in enumerate(left):
            g = []
            for b in left[n:]:
                if pr[b] - pr[a] > width + 1e-9: break
                g.append(b)
            kept = []
            for b in sorted(g, key=lambda b: P[b][1]):
                if not kept or P[b][1] - P[kept[-1]][1] >= 4: kept.append(b)
            key = (len(kept), len(g), -pr[a])
            if best is None or key > best[0]: best = (key, g, kept)
        _, g, kept = best
        out.append(dict(lo=float(pr[min(g)]), hi=float(pr[max(g)]), n=len(kept), bars=[P[b][1] for b in kept],
                        kinds=[P[b][2] for b in kept]))
        gs = set(g); left = [b for b in left if b not in gs]
    return out


def level_at(X, n4, sg, zlo, zhi):
    """(c): flipped level or 3+ band overlapping [zlo - .5A, zhi + .5A], closed H4 bars of the last 26 weeks. None if neither."""
    H4 = X["H4"]; A = X["atr4"][n4 - 1]
    a = int(np.searchsorted(H4.end.values, np.datetime64(H4.end.iloc[n4 - 1] - H("182D"))))
    w = H4.iloc[a:n4]; c = w.c.values; width = .25 * A
    lo, hi = zlo - .5 * A, zhi + .5 * A; found = []
    hit = lambda q: q["hi"] >= lo - 1e-9 and q["lo"] <= hi + 1e-9
    for q in bands(w, width, "H" if sg > 0 else "L", lo=lo - width, hi=hi + width):
        if q["n"] < 2 or not hit(q): continue
        second = q["bars"][1]
        edge, other = (q["hi"], q["lo"]) if sg > 0 else (q["lo"], q["hi"])
        br = np.flatnonzero(sg * (c[second + 3:] - edge) >= .3 * A)
        if not len(br): continue
        br = second + 3 + int(br[0])
        if (sg * (c[br:] - other) < -.3 * A).any(): continue
        found.append(dict(kind="flip", lo=q["lo"], hi=q["hi"], n=q["n"], touch=[a + b for b in q["bars"] if b < br], brk=a + br))
    for q in bands(w, width, "HL", lo=lo - width, hi=hi + width):
        if q["n"] >= 3 and hit(q):
            found.append(dict(kind="3+", lo=q["lo"], hi=q["hi"], n=q["n"], touch=[a + b for b in q["bars"]], brk=None))
    if not found: return None
    mid = (zlo + zhi) / 2          # shown: a flip before a plain band, then the one nearest the middle of the zone
    best = min(found, key=lambda q: (q["kind"] != "flip", abs((q["lo"] + q["hi"]) / 2 - mid)))
    best["kinds_found"] = sorted({q["kind"] for q in found})
    return best


def trade_levels(X, m1, sc):
    """(e): entry, stop, targets, wall. Only bars closed at T, plus the entry quote."""
    T, sg, A = sc["T"], sc["sg"], sc["atr4"]
    i = int(np.searchsorted(m1.t.values, np.datetime64(T)))
    if i >= len(m1): return None
    entry = float(max(m1.AskOpen.iat[i], m1.BidOpen.iat[i] + .004) if sg > 0 else m1.BidOpen.iat[i])
    H4 = X["H4"].iloc[:sc["n4"]]; D = X["D"].iloc[:sc["nd"]].reset_index(drop=True); W = X["W"].iloc[:sc["nw"]].reset_index(drop=True)
    stop = sc["pb"] - sg * .1 * A
    near = lambda q: q["lo"] if sg > 0 else q["hi"]
    dpiv = [float(v) for j in range(3, len(D) - 3) for v in
            ([D.h[j]] if D.h[j] >= D.h[j-3:j+4].max() else []) + ([D.l[j]] if D.l[j] <= D.l[j-3:j+4].min() else [])]
    big = lambda q: q["n"] >= 3 and any(q["lo"] - 1e-9 <= v <= q["hi"] + 1e-9 for v in dpiv)
    major, src = None, ""
    for days, name in ((35, "4時間足5週の帯"), (182, "4時間足半年の帯")):
        w = H4[H4.t >= (T + JST - H(f"{days}D")).normalize()].reset_index(drop=True)
        c = sorted([q for q in gen.levels(w, .25 * A) if big(q) and sg * (near(q) - entry) > 0], key=lambda q: sg * near(q))
        if c: major, src = c[0], name; break
    t1 = near(major) if major else None
    if t1 is None:
        c = [v for v in dpiv if sg * (v - entry) > 0]
        if c: t1, src = min(c, key=lambda v: sg * v), "日足の山谷"
    walls = []
    if major: walls.append((near(major), "4時間と日足の帯"))
    for x, k, name in ((D, 3, "日足の山谷"), (W, 2, "週足の山谷")):
        v = (x.h if sg > 0 else x.l).values
        c = [float(v[j]) for j in range(k, len(x) - k) if sg * v[j] >= (sg * v[j-k:j+k+1]).max() and sg * (v[j] - entry) > 0]
        if c: walls.append((min(c, key=lambda q: sg * q), name))
    walls.append((float(np.floor(entry) + 1 if sg > 0 else np.ceil(entry) - 1), "きりのいい数字(円)"))
    wall, wname = min(walls, key=lambda q: sg * q[0])
    risk = sg * (entry - stop)
    if risk <= 0: return None
    rr = lambda v: None if v is None else sg * (v - entry) / risk
    return dict(entry=entry, entry_minute=m1.t.iat[i], stop=float(stop), risk=float(risk), t1=t1, t1_src=src, major=major, t2=sc["E"],
                rr1=rr(t1), rr2=rr(sc["E"]), wall=wall, wall_name=wname, wall_pips=sg * (wall - entry) * 100, wall_atr=sg * (wall - entry) / A)


def run(X, m1, v, cache):
    tf, how = VARIANTS[v]; h1 = X["H1"]; x = X[tf]
    o, hh, ll, c = (h1[k].values for k in "ohlc"); end = h1.end.values
    n = {k: np.searchsorted(X[k].end.values, end, "right") for k in ("W", "D", "H4")}
    fun = dict(bars=len(h1), a=0, ab=0, abc=0, d=0, dc=0); scenes = []; armed, last_sg, visit = True, 0, None
    for i in range(1, len(h1)):
        nd, n4, nw = n["D"][i], n["H4"][i], n["W"][i]
        if nd < 1 or n4 < 15: continue
        sd, s4 = X["dir"]["D"]["state"][nd-1], X["dir"]["H4"]["state"][n4-1]
        sw = X["dir"]["W"]["state"][nw-1] if nw else 0
        if sd == 0 or sd != s4 or sw == -sd: visit = None; continue
        sg = int(sd); fun["a"] += 1
        if sg != last_sg: armed, last_sg, visit = True, sg, None
        nt = n["D" if tf == "D" else "H4"][i]
        b = X["piv"][tf][0 if sg > 0 else 1, nt-1] if how == "last" else X["dir"][tf]["origin"][nt-1]
        if b < 0: continue
        s0 = h1_of(X, tf, int(b), sg)
        if s0 >= i: continue
        S = ll[s0] if sg > 0 else hh[s0]
        seg = (hh if sg > 0 else ll)[s0:i+1]; e = s0 + int(np.argmax(sg * seg)); E = (hh if sg > 0 else ll)[e]
        size = sg * (E - S)
        if size <= 0: continue
        z50, z618 = E - sg * .5 * size, E - sg * .618 * size; A = X["atr4"][n4-1]
        away = sg * ((ll[i] if sg > 0 else hh[i]) - z50) > A             # the whole bar is 1 ATR back toward the trend side of the zone
        if e >= i: armed, visit = True, None; continue
        adv = (ll if sg > 0 else hh)[e+1:i+1]; k = e + 1 + int(np.argmin(sg * adv)); pb = (ll if sg > 0 else hh)[k]
        depth = sg * (E - pb) / size
        if not .5 - 1e-9 <= depth <= .786 + 1e-9:
            visit = None
            if depth < .5: armed = True
            continue
        fun["ab"] += 1
        zlo, zhi = min(z50, z618), max(z50, z618)
        key = (int(n4), sg, round(float(zlo), 3), round(float(zhi), 3))
        if key not in cache: cache[key] = level_at(X, int(n4), sg, zlo, zhi)
        lv = cache[key]
        if lv: fun["abc"] += 1
        trig = visit is not None and sg * (c[i] - o[i]) > 0 and sg * (c[i] - (hh if sg > 0 else ll)[i-1]) > 0
        if not trig:
            if away: armed, visit = True, None
            elif visit is None and armed and sg * ((ll[i] if sg > 0 else hh[i]) - z50) <= 0: visit = i      # a new visit of the zone
            continue
        first, visit, armed = visit, None, away
        sc = dict(v=v, T=pd.Timestamp(end[i]), i=i, sg=sg, nd=int(nd), n4=int(n4), nw=int(nw), atr4=float(A), weekly=int(sw), s0=s0, S=float(S), e=e,
                  E=float(E), z50=float(z50), z618=float(z618), pb=float(pb), pb_i=k, first=first, depth=float(depth), level=lv, close=float(c[i]))
        t = trade_levels(X, m1, sc)
        if t is None: continue
        sc.update(t); scenes.append(sc); fun["d"] += 1; fun["dc"] += bool(lv)
    return fun, scenes


def row(X, s):
    h1 = X["H1"]; r = lambda v, k=3: "" if v is None else round(float(v), k)
    lv = s["level"]
    return dict(time_utc=str(s["T"]), time_jst=str(s["T"] + JST), side="buy" if s["sg"] > 0 else "sell", weekly={1: "up", -1: "down", 0: "unknown"}[s["weekly"]],
                leg_start_jst=str(h1.t.iloc[s["s0"]]), leg_start=r(s["S"]), leg_end_jst=str(h1.t.iloc[s["e"]]), leg_end=r(s["E"]),
                zone_50=r(s["z50"]), zone_618=r(s["z618"]), pullback=r(s["pb"]), depth_pct=r(100 * s["depth"], 1),
                level="" if not lv else "+".join(lv["kinds_found"]), level_lo=r(lv and lv["lo"]), level_hi=r(lv and lv["hi"]), level_touches="" if not lv else lv["n"],
                entry=r(s["entry"]), stop=r(s["stop"]), risk_pips=r(100 * s["risk"], 1), target1=r(s["t1"]), target1_from=s["t1_src"], target2=r(s["t2"]),
                rr1=r(s["rr1"], 2), rr2=r(s["rr2"], 2), wall=r(s["wall"]), wall_kind=s["wall_name"], wall_pips=r(s["wall_pips"], 1), wall_atr_h4=r(s["wall_atr"], 2))


def main():
    banner = conditions_gate.require(HERE)
    m1 = gen.load_m1(); X = prepare(m1); cache = {}
    weeks = (pd.Timestamp("2024-02-01") - gen.T0) / H("7D")
    (HERE / "tables").mkdir(exist_ok=True); F = []
    for v in VARIANTS:
        fun, sc = run(X, m1, v, cache)
        pd.DataFrame([row(X, s) for s in sc]).to_csv(HERE / f"tables/scenes_{v}.csv", index=False)
        F.append(dict(variant=v, h1_bars=fun["bars"], a_direction=fun["a"], b_pullback=fun["ab"], c_level=fun["abc"], d_scenes=fun["d"],
                      d_scenes_with_c=fun["dc"], per_week=round(fun["d"] / weeks, 2), per_week_with_c=round(fun["dc"] / weeks, 2), weeks=round(weeks, 1)))
        print(F[-1], flush=True)
    pd.DataFrame(F).to_csv(HERE / "tables/funnel.csv", index=False)
    for k in ("W", "D", "H4"):
        s = X["dir"][k]["state"]; j = int(np.argmax(s != 0))
        print("direction first known", k, str(X[k].end.iloc[j]) if s.any() else "never")


if __name__ == "__main__":
    main()
