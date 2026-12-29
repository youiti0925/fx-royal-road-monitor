"""v3 (実験; observation only). Joins m5_v2 (M5 entries) + upper_fix (leg, direction, walls) + missing_items (events, candles, checklists)
+ dir_warmup (weekly/daily direction, M446). NO outcome: nothing after the entry minute is read or printed.
python -B v3.py                build tables/{orders,funnel,frequency}.csv
python -B v3.py cut A B        rebuild entries A..B-1 of the fixed 20 with all later minutes removed
AI assumptions are listed in ../README.md."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "research_pdca/upper_fix/code"), str(ROOT / "research_pdca/missing_items/code"),
                str(ROOT / "research_pdca/dir_warmup/code"), str(ROOT / "research_pdca/m5_v2/code")]
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(HERE)
import v2                                                 # noqa: E402  (read only: bars, neck shapes, week/gap rules)
import upper, items, warm, dow                            # noqa: E402  (read only)
from v2 import np, pd, JST                                # noqa: E402

SEED = 20261229
Z = .03              # zone = line +- 3 pips (task F1)
BUF = .01            # "just outside" = spread + 1 pip (AI)
LIFE = 288           # a broken line / neck waits 24 h of M5 bars for the sign bar (AI)
MAX_SPREAD = 3.0     # AI
MIN_H = dict(BIG=15.0, SMALL=10.0)   # AI (patterns only, from m5_v2)
DTF = dict(BIG="H4", SMALL="H1")
HTF = dict(BIG="D", SMALL="H4")                   # must not be opposite
RETR = .618
LTF = dict(BIG=("H1",), SMALL=("H1", "M15"))      # flip lines
TRIG = dict(BIG="H1", SMALL="M15")                # indicator / Dow-low timeframe (AI)
WORD = upper.WORD


class C:
    def __init__(self, m1, asof):
        d = self.d = v2.D(m1, asof)
        X = self.X = d.X
        Dw, Ww = warm.build(asof)                                   # D / W from 2015, cut at asof
        self.wd = {k: (x.end.values.astype("datetime64[ns]"), dow.direction(x)["state"]) for k, x in (("D", Dw), ("W", Ww))}
        self.st = {k: (d.end[k], X["dir"][k]["state"]) for k in ("H4", "H1")}
        self.st.update(self.wd)
        self.events, self.macro = items.load_events(), items.load_macro()
        self.legc = {}
        self.wbars = dict(D=Dw, W=Ww)
        self.bars = dict(H4=X["H4"], H1=X["H1"], D=Dw)             # leg sources: D from 2015 (direction only, M446)
        self.tfend = {k: v.end.values.astype("datetime64[ns]") for k, v in self.bars.items()}

    def legof(self, tf, n):
        if (tf, n) not in self.legc: self.legc[(tf, n)] = upper.leg(self.bars[tf].iloc[:n])
        return self.legc[(tf, n)]

    def side(self, tf, k):
        """M447 (designer): direction = direction of the upper_fix leg; retraced by more than 61.8% -> 決めない (0).
        -> (+1/-1/0, retraced share, leg direction). Closed tf bars + the M5 bars of the forming tf bar."""
        d = self.d; end = self.tfend[tf]
        n = int(np.searchsorted(end, d.end["M5"][k], "right"))
        if n < 30: return 0, np.nan, 0
        g = self.legof(tf, n); up = g["up"]
        k0 = int(np.searchsorted(d.end["M5"], end[n - 1], "right"))
        F, pb = up * g["E"], up * g["deepest"]                      # side-signed
        lo, hi = mirror(d, up)[0][k0:k + 1], mirror(d, up)[1][k0:k + 1]
        if len(hi):
            j = int(np.argmax(hi))
            if hi[j] > F: F, pb = float(hi[j]), float(lo[j + 1:].min()) if j + 1 < len(lo) else float(hi[j])
            else: pb = min(pb, float(lo.min()))
        ret = (F - pb) / (F - up * g["S"]) if F > up * g["S"] else 1.0
        return (0 if ret > RETR else up), round(float(ret), 3), up

    def state(self, tf, when):
        end, st = self.st[tf]
        n = int(np.searchsorted(end, when, "right"))
        return int(st[n - 1]) if n >= 15 else 0

    def dirk(self, size, k):
        return self.side(DTF[size], k)[0]

    def leg(self, size, k):
        """upper_fix leg on the closed direction bars known at the close of M5 bar k."""
        tf = DTF[size]
        n = int(np.searchsorted(self.d.end[tf], self.d.end["M5"][k], "right"))
        return None if n < 30 else self.legof(tf, n)

    def flow(self, size, sg, k):
        """-> (S, F = flow extreme up to bar k, fbar = M5 bar of F, pb = deepest after F, leg) or a reason string."""
        g = self.leg(size, k)
        if g is None: return "noleg"
        if g["up"] != sg: return "legdir"
        d, tf = self.d, DTF[size]
        j0 = int(np.searchsorted(d.end["M5"], (self.X[tf].t.iat[g["e"]] - JST).to_datetime64(), "right"))
        if j0 > k: return "noleg"
        ext = d.h if sg > 0 else d.l
        fbar = j0 + int(np.argmax(sg * ext[j0:k + 1]))
        F = float(ext[fbar])
        adv = (d.l if sg > 0 else d.h)[fbar + 1:k + 1]
        if not len(adv): return "nopull"
        pb = float(adv.min() if sg > 0 else adv.max())
        return dict(S=g["S"], F=F, fbar=fbar, pb=pb, leg=g)


def mirror(d, sg):
    return (d.l, d.h, d.c, d.o) if sg > 0 else d.mirror


def entry_at(c, r, k):
    """market entry at the first minute after M5 bar k. None if there is no such minute."""
    d = c.d
    km = d.minute(d.end["M5"][k])
    if km >= len(d.t): return None
    sg = r["sg"]; m = d.m
    e = float(m["AskOpen"][km] if sg > 0 else m["BidOpen"][km])
    spread = max(float(m["AskOpen"][km] - m["BidOpen"][km]), .004)
    return km, e, spread


def levels_for(c, r, k, km, e, spread):
    """stop (F3), targets (F4) for a sign bar k of line/neck record r."""
    d, sg, L, i = c.d, r["sg"], r["line"], r["brk"]
    g = c.flow(r["size"], sg, k)                                     # the flow extreme may have moved on since the break
    if not isinstance(g, str): r.update(F=g["F"], S=g["S"], fbar=g["fbar"], pb=g["pb"], leg=g["leg"])
    lo, hi = mirror(d, sg)[0], mirror(d, sg)[1]                      # side-signed: hi = favourable
    peak = i + int(np.argmax(hi[i:k]))                               # extreme after the break, before the sign bar
    ret = float(lo[peak + 1:k + 1].min()) if peak < k else float(lo[k])
    edge = sg * L - Z
    stop_s = min(ret, edge) - (spread + BUF)
    old_s = ret - (spread + BUF)
    t_recent = float(hi[peak])
    r.update(sign_bar=int(k), km=km, time_utc=pd.Timestamp(d.t[km]), entry=round(e, 3), spread_pips=round(100 * spread, 1),
             stop=round(sg * stop_s, 3), ret_ext=round(sg * ret, 3), zone_edge=round(sg * edge, 3), peak_bar=peak,
             recent=round(sg * t_recent, 3), flow=round(r["F"], 3),
             dist_line_pips=round(100 * sg * (e - L), 1))
    r["target1"] = round(L + sg * r["height"], 3) if r["type"] == "pattern" else r["recent"]
    risk = sg * e - stop_s
    r["stop_pips"] = round(100 * risk, 1)
    r["t1_pips"] = round(100 * sg * (r["target1"] - e), 1)
    r["t2_pips"] = round(100 * sg * (r["flow"] - e), 1)
    r["rr"] = round(sg * (r["target1"] - e) / risk, 2)
    r["rr_flow"] = round(sg * (r["flow"] - e) / risk, 2)
    r["rr_oldstop"] = round(sg * (r["target1"] - e) / (sg * e - old_s), 2) if sg * e - old_s > 0 else np.nan


def gates(c, r):
    """time / spread / F5 / K56, in this order. Sets r['drop'] and the records."""
    d, sg = c.d, r["sg"]
    T = d.end["M5"][r["sign_bar"]]; Tt = pd.Timestamp(T)
    F = upper.slice_frames({k: c.X[k] for k in ("H1", "H4")}, Tt)
    dirs = {k: c.state(k, T) for k in ("W", "D", "H4", "H1")}
    hs = c.side(HTF[r["size"]], r["sign_bar"])
    crisis = upper.sharp_move(dict(H1=F["H1"].iloc[-100:].reset_index(drop=True), H4=F["H4"]))
    k3 = items.k03(Tt, c.events)
    r.update(dirs=dirs, htf_side=hs[0], htf_retr=hs[1], k06=crisis["crisis"], k06_atr=round(float(max(crisis["fall_atr"], crisis["rise_atr"])), 1), k03=k3["value"],
             k03_names="/".join(k3["n"]["窓の中"]))
    if d.hole[r["brk"] + 1:r["sign_bar"] + 1].any() or d.t[r["km"]] - T > np.timedelta64(60, "m"): r["drop"] = "gap"
    elif v2.week_edge(d.t[r["km"]]): r["drop"] = "week"
    elif r["spread_pips"] > MAX_SPREAD + 1e-9: r["drop"] = "spread"
    elif hs[0] == -sg: r["drop"] = "K08"
    elif crisis["block"] == sg: r["drop"] = "K06"
    elif k3["value"] == "yes": r["drop"] = "K03"
    elif not r["rr"] >= 2: r["drop"] = "rr"
    else: r["drop"] = ""
    return r


def follow(c, r):
    """after the break: wait for the return and the reversal-sign bar (F1, F2)."""
    d, sg, i, size = c.d, r["sg"], r["brk"], r["size"]
    lo, hi, cl, op = mirror(d, sg); L = sg * r["line"]
    left = bool(cl[i] > L + Z); touched = None; f1 = None; end = min(i + LIFE, d.n)

    def stop_at(why, k):
        r.update(drop=why, end_bar=int(k), touch_bar=touched, f1=f1)
        return r
    for k in range(i + 1, end):
        if c.dirk(size, k) != sg: return stop_at("trend", k)
        if r["type"] == "pattern" and hi[k] >= L + r["height"] - 1e-9: return stop_at("ran", k)
        if cl[k] < L - Z: return stop_at("failed", k)
        if k >= i + 2 and left and lo[k] <= L + Z:
            if touched is None: touched = k
            if lo[k] >= L - Z and cl[k] > L and cl[k] > op[k]:
                got = entry_at(c, r, k)
                if got is None: return stop_at("nosign", k)
                km, e, spread = got
                if abs(e - r["line"]) <= Z + 1e-9:
                    levels_for(c, r, k, km, e, spread)
                    r.update(touch_bar=touched, f1=f1, end_bar=k)
                    return gates(c, r)
                if f1 is None: f1 = int(k)                                  # sign bar, but the next open is outside the zone
        left = left or cl[k] > L + Z
    k = end - 1
    return stop_at("outzone" if f1 is not None else "nosign_touch" if touched is not None else "noreturn", k)


def flips(c, size):
    """swing highs (buy) / lows (sell), 5 bars each side, on H1 (and M15 for SMALL), first M5 body break (K28) after the swing is known."""
    d = c.d; out = []; fun = dict(swings=0, undecided_retraced=0, broke_with_direction=0, legdir=0, noleg=0, nopull=0, not_in_pullback=0)
    cl, op, a = d.c, d.o, d.a
    for tf in LTF[size]:
        x = c.X[tf]; he = x.end.values.astype("datetime64[ns]")
        T, B = dow.pivots(x)
        for sg, S, price in ((1, T, x.h.values), (-1, B, x.l.values)):
            for q in sorted(S):
                if q + 5 >= len(x): continue
                fun["swings"] += 1
                known = int(np.searchsorted(d.end["M5"], he[q + 5], "right")) - 1
                line = float(price[q]); i = None
                a0, z = known + 1, min(known + 1 + 2000, d.n - 1)     # a line is watched for about a week (AI)
                if a0 >= z: continue
                thr = sg * line + .3 * a[a0:z]
                hit = (sg * cl[a0:z] >= thr) & (sg * (cl[a0:z] - op[a0:z]) > 0) & (sg * (cl[a0 + 1:z + 1] - cl[a0:z]) > 0) \
                    & (sg * cl[a0 - 1:z - 1] < thr)
                w = np.flatnonzero(hit)
                if not len(w): continue
                i = a0 + int(w[0])
                why = c.side(DTF[size], i + 1)
                if why[0] != sg:
                    fun["undecided_retraced"] += why[0] == 0 and why[2] == sg
                    continue
                fun["broke_with_direction"] += 1
                g = c.flow(size, sg, i)
                if isinstance(g, str): fun[g] += 1; continue
                if not (he[q] > d.end["M5"][g["fbar"]] and sg * (g["F"] - line) > 0 and sg * (line - g["S"]) > 0):
                    fun["not_in_pullback"] += 1; continue
                r = dict(size=size, type="flip", kind="flip", sg=sg, line=round(line, 3), line_tf=tf, q=int(q), brk=i, F=g["F"], S=g["S"],
                         pb=g["pb"], leg=g["leg"], fbar=g["fbar"], height=None, pts=None)
                out.append(follow(c, r))
    return out, fun


def patterns(c, size):
    """M5 double / (inverse) head and shoulders (m5_v2.shapes_at), searched at every M5 close."""
    d = c.d; out = []; fun = dict(neck_break_candidates=0, legdir=0, noleg=0, nopull=0, height=0, gap_in_shape=0)
    seen = set()
    for sg in (1, -1):
        lo, hi, cl, op = mirror(d, sg)
        bull = np.flatnonzero((cl[:-1] > op[:-1]) & (cl[1:] > cl[:-1]))
        want = "H" if sg > 0 else "L"
        for i in bull:
            i = int(i)
            if i < 20 or i + 1 >= d.n: continue
            q = d.P[i - 1]; k = len(q) - 1
            if len(q) < 2: continue
            if q[k][0] != want: k -= 1
            if k < 1: continue
            iN = q[k][1]; thr = sg * q[k][2] + .3 * d.a[i]
            if not (cl[i] >= thr and iN < i and (cl[iN + 1:i] < thr - 0).all()) and k < 3: continue
            if not (cl[i] >= thr and (cl[iN + 1:i] < thr).all()) and k < 3: continue
            if c.dirk(size, i + 1) != sg: continue
            g = c.flow(size, sg, i)
            if isinstance(g, str):
                if cl[i] >= thr and (cl[iN + 1:i] < thr).all(): fun[g] += 1
                continue
            p = v2.shapes_at(d, i, sg, g["fbar"], g["pb"])
            if p is None or (sg, i) in seen: continue
            seen.add((sg, i))
            fun["neck_break_candidates"] += 1
            height = sg * (p["neck"] - p["deep"])
            if 100 * height < MIN_H[size] - 1e-9: fun["height"] += 1; continue
            first = min(b for _, b, _ in p["pts"])
            if d.hole[first + 1:i + 2].any(): fun["gap_in_shape"] += 1; continue
            r = dict(size=size, type="pattern", kind=p["kind"], sg=sg, line=round(p["neck"], 3), line_tf="M5", q=int(first), brk=i, F=g["F"], S=g["S"],
                     pb=g["pb"], leg=g["leg"], fbar=g["fbar"], height=float(height), deep=p["deep"], pts=p["pts"], shoulder=round(p["end"], 3))
            out.append(follow(c, r))
    return out, fun


def one_per_minute(L):
    """two lines giving the same side at the same minute = one entry (H1 line kept)."""
    seen = set()
    for r in sorted([r for r in L if r["drop"] == ""], key=lambda r: (r["km"], r["line_tf"] != "H1", r["brk"], r["q"])):
        if (r["sg"], r["km"]) in seen: r["drop"] = "same_minute"
        seen.add((r["sg"], r["km"]))


def records(c, r):
    """record-only conditions at the decision time (never gates)."""
    d, sg, size = c.d, r["sg"], r["size"]
    k = r.get("sign_bar", r.get("end_bar")); T = pd.Timestamp(d.end["M5"][k])
    F = upper.slice_frames({q: c.X[q] for q in ("W", "D", "H4", "H1", "M15")}, T)
    price = r.get("entry", float(d.c[k]))
    dirs = {q: c.state(q, d.end["M5"][k]) for q in ("W", "D", "H4", "H1")}
    k13 = {q: upper.structure(F[q].iloc[-300:].reset_index(drop=True))["word"] for q in ("H4", "H1")}
    for q in ("W", "D"):                                            # warm-up bars: record only
        x = c.wbars[q]; k13[q] = upper.structure(x[x.end <= T].iloc[-300:].reset_index(drop=True))["word"]
    dtf = DTF[size]
    st13 = upper.structure(F[dtf].iloc[-300:].reset_index(drop=True))["state"]
    dow_dir = st13 if st13 in (1, -1) else 0
    walls = upper.walls(F, price, sg)
    g = r["leg"]
    depth = 100 * sg * (r["F"] - r["pb"]) / (sg * (r["F"] - r["S"]))
    m5 = c.X["M5"].iloc[max(0, k - 299):k + 1].reset_index(drop=True)
    cand = items.candle(m5, len(m5) - 1, items.atr(m5))
    m15 = F["M15"].iloc[-300:].reset_index(drop=True)
    cand15 = items.candle(m15, len(m15) - 1, items.atr(m15))
    x = F[TRIG[size]].iloc[-600:].reset_index(drop=True)
    k45 = items.k45(x, sg)
    zones = [dict(lo=q["lo"], hi=q["hi"], name=f"4H帯{q['lo']:.2f}-{q['hi']:.2f}") for q in upper.levels(F, "H4")]
    k9 = items.k09(sg, zones, r["pb"], float(c.X["atr"]["H4"][len(F["H4"]) - 1]))
    funda = items.k01(T, sg, c.macro)
    w = walls["level_atr_H1"]
    risk = dict(value="no" if w is not None and w <= 3 else "yes", note="壁がH1 ATR×3以内" if w is not None and w <= 3 else "近い壁なし")
    rev = items.reversal_candle(cand, sg)
    sides = {q: c.side(q, k) for q in ("D", "H4", "H1")}
    htf = sides[HTF[size]][0]
    k47 = items.k47(sg, htf, dow_dir, k9["value"], 1 if r["type"] == "pattern" else 0, "agree" if rev else "none", k45, funda, risk)
    ma = items.ma_side(x, sg)
    pa = bool(rev or r["type"] == "flip")
    k49 = items.k49(sg, dow_dir, k9["value"], ma, k45["n"]["オシレーターの軸"], pa)
    k50 = items.k50(sg, dow_dir, k9["value"], htf, sides[dtf][0], ma, k45["n"]["ボリンジャー"], r["type"] == "flip", rev, r.get("stop"), r.get("ret_ext"))
    return dict(dirs=dirs, sides=sides, k13=k13, walls=walls, depth=round(float(depth), 1), cand=cand, cand15=cand15, k42=items.confirm(cand, sg),
                k45=k45, k09=k9, k01=funda, k47=k47, k49=k49, k50=k50, leg=g, T=T)


def stamp(rec):
    """record values as one string (for the cut check)."""
    n47, n49, n50 = rec["k47"]["n"], rec["k49"]["n"], rec["k50"]["n"]
    return (f"{rec['sides']}|{rec['dirs']}|{rec['k13']}|{rec['walls']['level']}|{rec['walls']['round']}|{rec['depth']}|{rec['cand']['names']}|{rec['cand15']['names']}|"
            f"{rec['k45']['value']}|{rec['k09']['value']}|{rec['k01']['value']}|{n47['賛成']}-{n47['反対']}|{n49['数']}|{n50['判定']}")


def key(c, r):
    return (f"{r['size']}|{r['type']}|{r['kind']}|{r['sg']}|{r['time_utc']}|{r['line']:.3f}|{r['entry']:.3f}|{r['stop']:.3f}|{r['target1']:.3f}|"
            f"{r['flow']:.3f}|{r['rr']}|{r['drop']}|{stamp(records(c, r))}")


def run(m1, asof, only=None):
    c = C(m1, asof); res = {}
    for size in ("BIG", "SMALL"):
        for typ, fn in (("flip", flips), ("pattern", patterns)):
            if only and (size, typ) != only: continue
            L, fun = fn(c, size); one_per_minute(L)
            res[(size, typ)] = (L, fun)
    return c, res


def cutset(res):
    """the sampled entries plus random other flips up to 20 (patterns are too few to fill their places)."""
    out = twenty(res); used = {(r["km"], r["sg"], r["size"], r["type"]) for r in out}
    rest = sorted([r for s in ("BIG", "SMALL") for r in res[(s, "flip")][0] if r["drop"] == "" and (r["km"], r["sg"], r["size"], r["type"]) not in used],
                  key=lambda r: (r["km"], r["sg"]))
    pick = np.random.default_rng([SEED, 9]).choice(len(rest), 20 - len(out), replace=False)
    return out + [rest[k] for k in sorted(pick)]


def twenty(res):
    out = []
    for n, (size, typ, want) in enumerate((("BIG", "flip", 6), ("SMALL", "flip", 6), ("BIG", "pattern", 4), ("SMALL", "pattern", 4))):
        E = sorted([r for r in res[(size, typ)][0] if r["drop"] == ""], key=lambda r: (r["km"], r["sg"]))
        pick = np.random.default_rng([SEED, n]).choice(len(E), min(want, len(E)), replace=False) if E else []
        out += [E[k] for k in sorted(pick)]
    return out


KEEP = ["size", "type", "kind", "line_tf", "time_jst", "side", "line", "entry", "dist_line_pips", "stop", "stop_pips", "target1", "t1_pips", "rr",
        "flow", "t2_pips", "spread_pips", "k03", "k06", "htf_side", "drop"]
ORDER = ["trend", "ran", "failed", "noreturn", "nosign_touch", "outzone", "nosign", "gap", "week", "spread", "K08", "K06", "K03", "rr", "same_minute"]


def row(r):
    o = {k: r.get(k, "") for k in KEEP}
    o.update(side="buy" if r["sg"] > 0 else "sell", time_jst=str(r["time_utc"] + JST)[:16] if "km" in r else "")
    return o


def main(argv):
    m1 = v2.load()
    T = HERE / "tables"
    head = f"# {BANNER}\n# 実験。結果(勝ち負け)は計算していない。観測専用 / READY通知不可 / 売買未使用。\n"

    def save(name, df):
        with open(T / name, "w", encoding="utf-8") as f:
            f.write(head); df.to_csv(f, index=False)

    c, res = run(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    if argv[:1] == ["cut"]:
        E = cutset(res); rows = []
        keys = {n: key(c, E[n]) for n in range(int(argv[1]), min(int(argv[2]), len(E)))}
        for n in range(int(argv[1]), min(int(argv[2]), len(E))):
            r = E[n]; end = r["time_utc"] + pd.Timedelta("1min")          # the entry minute is the last row kept
            part = m1[m1.t < end].reset_index(drop=True)
            c2, res2 = run(part, end, only=(r["size"], r["type"]))
            same = [q for q in res2[(r["size"], r["type"])][0] if q["drop"] == "" and q["km"] == r["km"] and q["sg"] == r["sg"]]
            got = key(c2, same[0]) if same else ""
            rows.append(dict(n=n, entry=keys[n], rows_left=len(part), identical=got == keys[n]))
            print(n, r["size"], r["type"], got == keys[n], flush=True)
        save(f"cut_{argv[1]}.csv", pd.DataFrame(rows))
        return
    weeks = (pd.Timestamp("2024-02-01") - pd.Timestamp("2022-02-11")).days / 7
    fun_rows, freq, allrows = [], [], []
    for (size, typ), (L, fun) in res.items():
        r = dict(size=size, type=typ, **fun, followed=len(L))
        for w in ORDER: r[f"drop_{w}"] = sum(q["drop"] == w for q in L)
        r["entries"] = sum(q["drop"] == "" for q in L)
        r["f1_sign_but_open_outside"] = sum(q.get("f1") is not None for q in L)
        r["rr_drop_that_flow_target_would_pass"] = sum(q["drop"] == "rr" and q["rr_flow"] >= 2 for q in L)
        r["rr_drop_only_because_zone_edge_stop"] = sum(q["drop"] == "rr" and q["rr_oldstop"] >= 2 for q in L)
        fun_rows.append(r)
        allrows += [row(q) for q in L]
        if typ == "pattern":
            r["HS_followed"] = sum(q["kind"] == "hs" for q in L); r["HS_entries"] = sum(q["kind"] == "hs" and q["drop"] == "" for q in L)
            r["entries_if_stop_beyond_shoulder"] = sum(
                q["drop"] in ("", "rr") and q["sg"] * (q["target1"] - q["entry"])
                >= 2 * (q["sg"] * (q["entry"] - q["shoulder"]) + q["spread_pips"] / 100 + BUF) for q in L)
        r["entries_with_higher_tf_undecided"] = sum(q["drop"] == "" and q["htf_side"] == 0 for q in L)
    A = pd.DataFrame(allrows)
    E = A[A["drop"] == ""].copy()
    span = {2022: (pd.Timestamp("2022-02-11"), pd.Timestamp("2023-01-01")), 2023: (pd.Timestamp("2023-01-01"), pd.Timestamp("2024-01-01")),
            2024: (pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01"))}
    for size in ("BIG", "SMALL", "BOTH"):
        e = E if size == "BOTH" else E[E["size"] == size]
        e = e.drop_duplicates(["time_jst", "side"])
        for y in (2022, 2023, 2024, "all"):
            a, z = span[y] if y != "all" else (pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01"))
            n = len(e) if y == "all" else int(e.time_jst.str.startswith(str(y)).sum())
            days = int(np.busday_count(a.date(), z.date())); w = (z - a).days / 7
            freq.append(dict(size=size, year=y, entries=n, per_week=round(n / w, 2), per_day=round(n / days, 3)))
    rec_rows = []                                                   # record-only facts of every entry
    for (size, typ), (L, _) in res.items():
        for q in L:
            if q["drop"]: continue
            x = records(c, q); k = x["cand"]; w = x["walls"]["level_atr_H1"]
            rec_rows.append(dict(size=size, type=typ, time_jst=str(q["time_utc"] + JST)[:16], side=q["sg"], line=q["line"],
                                 sign_body_atr=round(k["body"], 2), sign_opposite_pin=int(k["pin"] == -q["sg"]), k42_confirm=int(x["k42"]),
                                 depth_pct=x["depth"], wall_atr_h1=w, wall_within_3=int(w is not None and w <= 3), stop_pips=q["stop_pips"],
                                 m166_h4=x["dirs"]["H4"], m166_h1=x["dirs"]["H1"], m166_d=x["dirs"]["D"],
                                 k47_against=x["k47"]["n"]["反対"], k49=x["k49"]["n"]["数"], k50=x["k50"]["value"]))
    R = pd.DataFrame(rec_rows); save("entry_records.csv", R)
    prim = np.where(R["size"] == "BIG", R.m166_h4, R.m166_h1)
    print("records: n", len(R), "body<0.2", int((R.sign_body_atr < .2).sum()), "opposite pin", int(R.sign_opposite_pin.sum()), "K42", int(R.k42_confirm.sum()),
          "depth<38.2", int((R.depth_pct < 38.2).sum()), "depth 50-61.8", int(R.depth_pct.between(50, 61.8).sum()), "wall<=3ATR", int(R.wall_within_3.sum()),
          "stop<5", int((R.stop_pips < 5).sum()), "M166 opposite", int((prim == -R.side).sum()), "K47 any against", int((R.k47_against > 0).sum()),
          "k49<=2", int((R.k49 <= 2).sum()), "k50 no", int((R.k50 == "no").sum()), "buys", int((R.side > 0).sum()))
    save("funnel.csv", pd.DataFrame(fun_rows)); save("orders.csv", A); save("frequency.csv", pd.DataFrame(freq))
    print(pd.DataFrame(fun_rows).T.to_string()); print(pd.DataFrame(freq).to_string(index=False)); print("weeks", weeks)


if __name__ == "__main__":
    main(sys.argv[1:])
