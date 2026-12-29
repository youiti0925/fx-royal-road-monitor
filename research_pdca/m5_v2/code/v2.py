"""m5_v2 (実験; observation only). Scenes = scenes_v2 (fixed pullback point). Entries: M5 pattern neck return, and support/resistance flip.
NO outcome: nothing after the entry (or after the cancel) is read for any decision or printed.
python -B v2.py           build tables/{patterns,flips}.csv, funnel.csv, years.csv
python -B v2.py cut A B   rebuild entries A..B-1 of the fixed 20 with all later minutes removed (tables/cut_A.csv)
Every number marked AI below is listed in ../README.md (AI の仮定)."""
import sys
from bisect import bisect_right
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "research_pdca/scenes_v2/code")]
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(HERE)
import broad                                              # noqa: E402  (read only)
import dow                                                # noqa: E402
from broad import np, pd, gen, reversal, JST              # noqa: E402

SEED = 20261229
BUF = .01            # AI: "just outside" = spread + 1 pip
ORDER_BARS = 12      # AI: resting order at the neck lives 12 M5 bars
RUN_X = 1.0          # AI: cancel if price ran past the neck by more than this x pattern height
GAP_MIN = 60         # AI: a hole of more than 60 minutes between bars = market gap
MAX_SPREAD = 3.0     # AI
MIN_H = dict(BIG=15.0, SMALL=10.0)   # AI
ZONE = .03           # AI: flip zone = line +- 3 pips
BACK = 12            # AI: a neck break older than 12 M5 bars at the scene time is not used
LIFE = 288           # AI: a scene looks for M5 breaks / flip signs for 24 hours of M5 bars
WHY = dict(height="型が低すぎる", gap="週末・市場の切れ目をまたぐ", wrong_side="注文を置く時にもう線の向こう", ran="首の先へ走りすぎた(遅い)",
           target="利確の所に先に届いた", trend="向きが変わった", expired="12本で首まで戻らなかった", week="週の終わり/始まりの1時間",
           spread="スプレッドが3pipsより広い", nosign="線まで戻らない/反転の足が出ない", failed="線の向こうで実体が終わった", rr="見送り(RR 不足)")


class D:
    """arrays shared by both entry types."""
    def __init__(self, m1, asof):
        X = self.X = broad.prepare(m1, asof)
        u = "datetime64[ns]"
        self.t = m1.t.values.astype(u)
        self.m = {k: m1[k].values for k in ("BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow")}
        self.end = {k: X[k].end.values.astype(u) for k in ("W", "D", "H4", "H1", "M15", "M5")}
        x = X["M5"]
        self.o, self.h, self.l, self.c = (x[k].values for k in "ohlc"); self.a = X["atr"]["M5"]; self.n = len(x)
        self.mirror = (-self.h, -self.l, -self.c, -self.o)                               # sells are read upside down
        self.start = self.end["M5"] - np.timedelta64(5, "m")
        self.hole = np.r_[False, np.diff(self.start) > np.timedelta64(GAP_MIN, "m")]     # hole before this bar
        self.P = []                                                                     # confirmed M5 zigzag pivots known at each bar
        for P in reversal({"h": self.h, "l": self.l, "a": self.a}, 2.0):
            self.P.append(tuple((p[0], int(p[1]), float(p[2])) for p in P[-4:]))
        self.sw = dow.pivots(X["H1"])                                                   # H1 swings, 5 bars each side

    def minute(self, when):
        return int(np.searchsorted(self.t, when, "left"))

    def direction(self, size, k):
        """direction of the direction timeframe as known at the close of M5 bar k."""
        tf = broad.SIZES[size]["dtf"]
        nd = int(np.searchsorted(self.end[tf], self.end["M5"][k], "right"))
        return int(self.X["dir"][tf]["state"][nd - 1]) if nd >= 15 else 0

    def leg(self, size, s):
        """same definition as scenes_v2 leg_pullback (checked against its table in main), with matched time units."""
        ttf, dtf = broad.SIZES[size]["ttf"], broad.SIZES[size]["dtf"]
        x, te, i, sg = self.X[ttf], self.end[ttf], s["i"], s["sg"]
        s0 = broad.extreme_bar(self.X, size, int(self.X["dir"][dtf]["origin"][s["nd"] - 1]), sg)
        if s0 > i - 1: return None
        cut = lambda b: self.minute(te[b])
        a = cut(s0 - 1) if s0 else 0
        z, z1, nm = cut(s0), cut(i - 1), cut(i)
        m = self.m; fc, ac = ("BidHigh", "BidLow") if sg > 0 else ("BidLow", "BidHigh")
        mS = a + int(np.argmin(sg * m[ac][a:z]))
        mf = m[fc][mS + 1:z1]
        if not len(mf): return None
        k = mS + 1 + len(mf) - 1 - int(np.argmax((sg * mf)[::-1]))
        F = float(mf[k - mS - 1]); S = float((x.l if sg > 0 else x.h).iat[s0])
        if sg * (F - S) <= 0: return None
        adv = m[ac][k + 1:nm]
        j = k + 1 + int(np.argmin(sg * adv))
        return dict(S=S, F=F, fm=k, pb=float(adv[j - k - 1]), pbm=j)


def scenes(d, size):
    fun, sc = broad.scan(d.X, size); out = []
    ttf = broad.SIZES[size]["ttf"]
    for n, s in enumerate(sc):
        g = d.leg(size, s)
        T = d.end[ttf][s["i"]]
        tbar = int(np.searchsorted(d.end["M5"], T, "right")) - 1
        out.append(dict(scene=n, size=size, sg=s["sg"], T=T, tbar=tbar, leg=g))
    return out


# ---------------- time / spread rules ----------------
def week_edge(t):
    """t = UTC minute. Last hour before the weekly close (Fri 17:00 New York) or first hour after the open (Sun 17:00)."""
    ny = pd.Timestamp(t).tz_localize("UTC").tz_convert("America/New_York")
    return (ny.dayofweek == 4 and ny.hour >= 16) or (ny.dayofweek == 6 and ny.hour <= 17)


def gap_between(d, a, b):
    return bool(d.hole[a + 1:b + 1].any())


def finish(d, r, km):
    """common part once there is an entry at minute km: time and spread rules, stop, target, RR."""
    sg, m = r["sg"], d.m
    spread = max(float(m["AskOpen"][km] - m["BidOpen"][km]), .004)
    stop = r["end"] - sg * (spread + BUF)
    e = r["entry"]; risk = sg * (e - stop)
    r.update(km=km, time_utc=pd.Timestamp(d.t[km]), spread_pips=round(100 * spread, 1), stop=round(stop, 3),
             stop_pips=round(100 * risk, 1), target=r["F"], target_pips=round(100 * sg * (r["F"] - e), 1))
    r["rr"] = round(sg * (r["F"] - e) / risk, 2) if risk > 0 else np.nan
    if week_edge(d.t[km]): r["drop"] = "week"
    elif 100 * spread > MAX_SPREAD + 1e-9: r["drop"] = "spread"
    elif sg * (r["F"] - e) <= 0: r["drop"] = "target"
    elif not r["rr"] >= 2: r["drop"] = "rr"
    else: r["drop"] = ""
    return r


# ---------------- entry 1: M5 double / (inverse) head and shoulders ----------------
def shapes_at(d, i, sg, first_after, pb):
    """neck break (K28) at M5 bar i for side sg. -> (kind, level, end, deepest, pts) or None. Mirrored for sells."""
    if i + 1 >= d.n or i < 20: return None
    lo, cl, op = (d.l, d.c, d.o) if sg > 0 else (d.mirror[0], d.mirror[2], d.mirror[3])
    if cl[i] <= op[i]: return None
    q = d.P[i - 1]; want = "H" if sg > 0 else "L"
    if len(q) < 2: return None
    k = len(q) - 1
    if q[k][0] != want: k -= 1
    if k < 1: return None
    N, L1 = q[k], q[k - 1]; neck = sg * N[2]; iN = N[1]; a = d.a[i]
    if iN >= i or L1[1] <= first_after: return None
    i2 = iN + 1 + int(np.argmin(lo[iN + 1:i + 1])); v2 = lo[i2]; v1 = sg * L1[2]; pbs = sg * pb
    found = []
    if k >= 3:                                              # head and shoulders first: the fuller shape (AI)
        LS, N1 = q[k - 3], q[k - 2]; vs, n1 = sg * LS[2], sg * N1[2]
        if (LS[1] > first_after and v1 < min(vs, v2) - .5 * a and abs(vs - v2) <= a and abs(n1 - neck) <= a and abs(v1 - pbs) <= .5 * a):
            found.append(("hs", max(n1, neck), v2, v1, [("LS", LS[1], vs), ("N1", N1[1], n1), ("head", L1[1], v1), ("N2", iN, neck), ("RS", i2, v2)]))
    if abs(v2 - v1) <= .5 * a and abs(min(v1, v2) - pbs) <= .5 * a:
        found.append(("double", neck, v2, min(v1, v2), [("L1", L1[1], v1), ("neck", iN, neck), ("L2", i2, v2)]))
    for kind, level, end, deep, pts in found:
        thr = level + .3 * a
        if cl[i] >= thr and (cl[iN + 1:i] < thr).all() and cl[i + 1] > cl[i]:
            return dict(kind=kind, neck=sg * level, end=sg * end, deep=sg * deep, pts=[(nm, b, sg * v) for nm, b, v in pts])
    return None


def pattern_order(d, r):
    """the resting order at the neck. Sets r['drop'] and r['cancel_bar'] / entry."""
    size, sg, i, j, neck = r["size"], r["sg"], r["brk"], r["conf"], r["neck"]
    height = sg * (neck - r["deep"]); r["height_pips"] = round(100 * height, 1)
    first = min(b for _, b, _ in r["pts"])
    place = max(j, r["tbar"]); r["place_bar"] = place
    def stop_at(why, bar, minute=None):
        r.update(drop=why, cancel_bar=int(bar), cancel_min=minute)
        return r
    if 100 * height < MIN_H[size] - 1e-9: return stop_at("height", j)
    if gap_between(d, first, j + 1 if j + 1 < d.n else j): return stop_at("gap", j)
    m = d.m
    a = d.minute(d.end["M5"][place])
    z = d.minute(d.end["M5"][place + ORDER_BARS]) if place + ORDER_BARS < d.n else len(d.t)    # causal: the bar may not be closed yet
    if a >= len(d.t): return stop_at("expired", place)
    b0 = d.minute(d.start[i])
    ask_like = lambda k: max(m["AskOpen"][k], m["BidOpen"][k] + .004) if sg > 0 else m["BidOpen"][k]
    fav = m["BidHigh"] if sg > 0 else m["BidLow"]
    bar_of = lambda k: int(np.searchsorted(d.end["M5"], d.t[k], "right"))
    seg = sg * fav[b0:a]
    best = float(seg.max()) if len(seg) else -1e18           # furthest price so far (side-signed)
    def ran_or_target():
        if best - sg * neck > RUN_X * height + 1e-9: return "ran"
        if best >= sg * r["F"] - 1e-9: return "target"
        return None
    w = ran_or_target()
    if w: return stop_at(w, place)
    if sg * (ask_like(a) - neck) <= 0: return stop_at("wrong_side", place, a)
    seen = place
    for k in range(a, z):
        bk = bar_of(k)
        while seen < bk - 1:                                 # direction re-read at every M5 close
            seen += 1
            if d.direction(size, seen) != sg: return stop_at("trend", seen)
        px = max(m["AskLow"][k], m["BidLow"][k] + .004) if sg > 0 else m["BidHigh"][k]
        if sg * (px - neck) <= 1e-9:
            fb = bar_of(k)
            r.update(entry=neck, fill_bar=fb, ran_pips=round(100 * (best - sg * neck), 1))
            finish(d, r, k)
            if gap_between(d, first, fb - 1) or d.t[k] - d.end["M5"][fb - 1] > np.timedelta64(GAP_MIN, "m"): r["drop"] = "gap"
            return r
        best = max(best, sg * fav[k])
        w = ran_or_target()
        if w: return stop_at(w, bk, k)
    return stop_at("expired", min(place + ORDER_BARS, d.n - 1))


def patterns(d, size, sc):
    """every pattern whose break lies in a scene window; a break bar belongs to the earliest scene that sees it."""
    out, seen = [], set()
    for s in sc:
        g = s["leg"]
        if g is None: continue
        sg, tbar = s["sg"], s["tbar"]
        after = int(np.searchsorted(d.end["M5"], d.t[g["fm"]], "right"))      # M5 bar holding the leg end
        for i in range(max(tbar - BACK, after + 1, 20), min(tbar + LIFE + 1, d.n - 1)):
            if (sg, i + 1) in seen: continue
            if i > tbar and (d.direction(size, i) != sg or sg * ((d.h[i] if sg > 0 else d.l[i]) - g["F"]) >= 0): break
            p = shapes_at(d, i, sg, after, g["pb"])
            if p is None: continue
            seen.add((sg, i + 1))
            r = dict(type="pattern", size=size, scene=s["scene"], sg=sg, T=s["T"], tbar=tbar, F=g["F"], fm=g["fm"], S=g["S"], pb=g["pb"],
                     brk=i, conf=i + 1, **p)
            out.append(pattern_order(d, r))
    return out


# ---------------- entry 2: support / resistance flip ----------------
def flip_path(d, r, i):
    """after the break at M5 bar i: return to the zone, reversal sign, entry at the next open."""
    size, sg, line, tbar = r["size"], r["sg"], r["line"], r["tbar"]
    lo, hi, cl, op = (d.l, d.h, d.c, d.o) if sg > 0 else d.mirror
    L = sg * line; touch = None; left = bool(cl[i] > L + ZONE)
    def stop_at(why, bar):
        r.update(drop=why, cancel_bar=int(bar), touch_bar=touch)
        return r
    for k in range(i + 1, min(max(i, tbar) + LIFE, d.n)):
        if d.direction(size, k) != sg: return stop_at("trend", k)
        if hi[k] >= sg * r["F"] - 1e-9: return stop_at("target", k)
        if cl[k] < L - ZONE: return stop_at("failed", k)
        if k >= i + 2 and left and lo[k] <= L + ZONE:        # bar i+1 confirms the break; a return comes after it
            if touch is None: touch = k
        left = left or cl[k] > L + ZONE
        if touch is None or k < tbar: continue
        if cl[k] > op[k] and cl[k] > L and min(lo[k], lo[k - 1]) <= L + ZONE:
            km = d.minute(d.end["M5"][k])
            if km >= len(d.t): return stop_at("nosign", k)
            entry = float(d.m["AskOpen"][km] if sg > 0 else d.m["BidOpen"][km])
            r.update(entry=round(entry, 3), sign_bar=k, touch_bar=touch, fill_bar=k + 1,
                     end=float(sg * min(lo[touch:k + 1])), dist_line_pips=round(100 * sg * (entry - line), 1))
            r["height_pips"] = round(float(100 * sg * (entry - r["end"])), 1)
            finish(d, r, km)
            if gap_between(d, i, k) or d.t[km] - d.end["M5"][k] > np.timedelta64(GAP_MIN, "m"): r["drop"] = "gap"
            return r
    return stop_at("nosign", min(max(i, tbar) + LIFE, d.n - 1) - 1)


def flips(d, size, sc):
    """H1 swing high (buy) / low (sell) inside the pullback, broken on M5 (K28). One try per line."""
    H1 = d.X["H1"]; he = d.end["H1"]; out, seen = [], set()
    tops, bots = sorted(d.sw[0]), sorted(d.sw[1])
    hp = {1: H1.h.values, -1: H1.l.values}
    known_at = {q: int(np.searchsorted(d.end["M5"], he[q + 5], "right")) - 1 for q in tops + bots if q + 5 < len(H1)}
    lines_found = set()
    for s in sc:
        g = s["leg"]
        if g is None: continue
        sg, tbar = s["sg"], s["tbar"]
        fbar = int(np.searchsorted(he, d.t[g["fm"]], "right"))                 # H1 bar holding the leg end
        sw = tops if sg > 0 else bots
        for q in sw[bisect_right(sw, fbar):]:
            if q + 5 >= len(H1): break
            known = known_at[q]                                                # M5 bar at which the swing is confirmed
            if known > tbar + LIFE: break
            line = float(hp[sg][q])
            if sg * (g["F"] - line) <= 0 or sg * (line - g["pb"]) <= 0 or (sg, q) in seen: continue
            lines_found.add((sg, q))
            i = None
            for k in range(known + 1, min(tbar + LIFE, d.n - 1)):
                if sg * (d.c[k] - line) >= .3 * d.a[k] and sg * (d.c[k] - d.o[k]) > 0 and sg * (d.c[k + 1] - d.c[k]) > 0:
                    i = k
                    break
            if i is None or i < tbar - LIFE or d.direction(size, i) != sg: continue
            seen.add((sg, q))
            r = dict(type="flip", size=size, scene=s["scene"], sg=sg, T=s["T"], tbar=tbar, F=g["F"], fm=g["fm"], S=g["S"], pb=g["pb"],
                     brk=i, conf=i + 1, line=line, neck=line, q=int(q), kind="flip")
            out.append(flip_path(d, r, i))
    entries = set()
    for r in sorted(out, key=lambda r: (r["brk"], r["q"])):          # two lines, same entry minute = one entry
        if "km" in r:
            key = (r["sg"], r["km"])
            if key in entries: r["drop"] = "same_minute"
            entries.add(key)
    return out, len(lines_found)


# ---------------- run ----------------
def run(m1, asof):
    d = D(m1, asof); res = {}
    for size in ("BIG", "SMALL"):
        sc = scenes(d, size)
        P = patterns(d, size, sc); F, nl = flips(d, size, sc)
        res[size] = dict(scenes=sc, pattern=P, flip=F, lines=nl)
    return d, res


def load():
    m1 = gen.load_m1()
    assert m1.t.max() < pd.Timestamp("2024-02-01") and m1.t.min() >= pd.Timestamp("2022-02-11")
    return m1


KEEP = ["size", "type", "kind", "scene", "time_jst", "side", "entry", "stop", "target", "stop_pips", "target_pips", "rr", "height_pips", "spread_pips", "line", "neck", "dist_line_pips", "drop"]


def row(r):
    o = {k: r.get(k, "") for k in KEEP}
    o.update(side="buy" if r["sg"] > 0 else "sell", neck=round(r["neck"], 3), time_jst=str(r["time_utc"] + JST)[:16] if "km" in r else "")
    if "km" in r and r["type"] == "pattern": o["entry"] = round(r["entry"], 3)
    return o


def key(r):
    return f"{r['size']}|{r['type']}|{r['kind']}|{r['sg']}|{r['time_utc']}|{r['scene']}|{r['entry']:.3f}|{r['stop']:.3f}|{r['target']:.3f}|{r['rr']}"


def twenty(res):
    """fixed seed: 20 entries (RR >= 2) spread over size and type."""
    out = []
    for n, (size, typ) in enumerate((("BIG", "pattern"), ("SMALL", "pattern"), ("BIG", "flip"), ("SMALL", "flip"))):
        E = sorted([r for r in res[size][typ] if r["drop"] == ""], key=lambda r: r["km"])
        pick = np.random.default_rng([SEED, n]).choice(len(E), min(6 if n == 1 else 5, len(E)), replace=False)   # BIG pattern has only 4
        out += [E[k] for k in sorted(pick)]
    return out


def main(argv):
    m1 = load()
    d, res = run(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    T = HERE / "tables"
    head = f"# {BANNER}\n# 実験。結果(勝ち負け)は計算していない。観測専用 / READY通知不可 / 売買未使用。\n"

    def save(name, df):
        with open(T / name, "w", encoding="utf-8") as f:
            f.write(head); df.to_csv(f, index=False)

    if argv[:1] == ["cut"]:
        E = twenty(res); rows = []
        for n in range(int(argv[1]), min(int(argv[2]), len(E))):
            r = E[n]; end = r["time_utc"] + pd.Timedelta("1min")          # the entry minute is the last row kept
            part = m1[m1.t < end].reset_index(drop=True)
            d2, res2 = run(part, end)
            same = [q for q in res2[r["size"]][r["type"]] if q["drop"] == "" and key(q) == key(r)]
            rows.append(dict(n=n, entry=key(r), rows_left=len(part), identical=bool(same)))
            print(rows[-1], flush=True)
        save(f"cut_{argv[1]}.csv", pd.DataFrame(rows))
        return
    # the fast leg() against the scenes_v2 table
    for size in ("BIG", "SMALL"):
        t = pd.read_csv(ROOT / f"research_pdca/scenes_v2/tables/scenes_{size}.csv")
        sc = res[size]["scenes"]; assert len(t) == len(sc)
        bad = sum(1 for s, v, p in zip(sc, t.whole_leg_end, t.pullback_extreme)
                  if s["leg"] is not None and (abs(s["leg"]["F"] - v) > 6e-4 or abs(s["leg"]["pb"] - p) > 6e-4))
        print(size, "scenes", len(sc), "no leg", sum(s["leg"] is None for s in sc), "leg differs from scenes_v2:", bad)
    weeks = (pd.Timestamp("2024-02-01") - pd.Timestamp("2022-02-11")).days / 7
    fun, yrs, allrows = [], [], []
    order = dict(pattern=["height", "gap", "trend", "ran", "target", "wrong_side", "expired"], flip=["trend", "target", "failed", "nosign", "gap"])
    after = ["week", "spread", "target", "rr"]
    for size in ("BIG", "SMALL"):
        for typ in ("pattern", "flip"):
            L = res[size][typ]
            r = dict(size=size, type=typ, scenes=len(res[size]["scenes"]), scenes_with_leg=sum(s["leg"] is not None for s in res[size]["scenes"]))
            if typ == "flip": r["H1_lines_in_pullback"] = res[size]["lines"]
            r["found"] = len(L)
            left = len(L)
            filled = [q for q in L if "km" in q]
            for w in order[typ]:
                n = sum(q["drop"] == w and "km" not in q for q in L) + (sum(q["drop"] == "gap" and "km" in q for q in L) if w == "gap" else 0)
                r[f"drop_{w}"] = n; left -= n
            r["filled"] = left
            assert left == sum(q["drop"] != "gap" for q in filled)
            if typ == "flip":
                n = sum(q["drop"] == "same_minute" for q in L); r["drop_same_minute"] = n; left -= n
            for w in ("week", "spread"):
                n = sum(q["drop"] == w for q in filled); r[f"drop_{w}"] = n; left -= n
            r["drop_fill_beyond_target"] = sum(q["drop"] == "target" and "km" in q for q in L); left -= r["drop_fill_beyond_target"]
            r["entries_all_rules_before_RR"] = left
            r["RR_ge_1"] = sum(q["drop"] in ("", "rr") and q["rr"] >= 1 for q in filled)
            r["RR_ge_2"] = sum(q["drop"] == "" for q in filled)
            r["per_week_RR2"] = round(r["RR_ge_2"] / weeks, 2); r["per_week_RR1"] = round(r["RR_ge_1"] / weeks, 2)
            fun.append(r)
            for y in (2022, 2023, 2024):
                e = [q for q in filled if (q["time_utc"] + JST).year == y]
                yrs.append(dict(size=size, type=typ, year=y, entries_before_RR=sum(q["drop"] in ("", "rr") for q in e),
                                RR_ge_1=sum(q["drop"] in ("", "rr") and q["rr"] >= 1 for q in e), RR_ge_2=sum(q["drop"] == "" for q in e)))
            allrows += [row(q) for q in L]
            if typ == "pattern":
                r["HS_found"] = sum(q["kind"] == "hs" for q in L); r["HS_RR_ge_2"] = sum(q["kind"] == "hs" and q["drop"] == "" for q in L)
    save("funnel.csv", pd.DataFrame(fun)); save("years.csv", pd.DataFrame(yrs))
    A = pd.DataFrame(allrows); save("orders.csv", A)
    print(pd.DataFrame(fun).T.to_string()); print(pd.DataFrame(yrs).to_string(index=False))
    ok = A[A["drop"] == ""]
    print("RR>=2 both sizes, distinct minute+side:", len(ok.drop_duplicates(["time_jst", "side"])), "of", len(ok), "weeks", round(weeks, 1))
    print("alone (a filled or found item failing the rule regardless of order):")
    for size in ("BIG", "SMALL"):
        P = res[size]["pattern"]
        print(size, "height", sum(100 * q["sg"] * (q["neck"] - q["deep"]) < MIN_H[size] - 1e-9 for q in P),
              "spread", sum("km" in q and q["spread_pips"] > MAX_SPREAD for t in ("pattern", "flip") for q in res[size][t]))
    pass
    pass


if __name__ == "__main__":
    main(sys.argv[1:])
