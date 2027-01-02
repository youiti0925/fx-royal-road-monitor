"""python -B trend.py  (rules: ../PLAN.md). Experiment. Data < 2024-02-01 (own.load via v2.World)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "clean_v2/code"))
import numpy as np, pandas as pd
import v2, own
from own import PIP

START, CUT = own.YEARS[1][0], pd.Timestamp("2024-02-01")
COST, DRAWS, MONTH = 0.5, 1000, 365.25 / 12
RULES = ["always_long", "R1", "R2", "R3", "R4", "R5-20", "R5-60", "R6", "R7D", "R7H4"]

W = v2.World()
D, X = W.D, W.X
t = D.t; N = len(t)
assert t.max() < np.datetime64("2024-02-01")
WK = own.Walk(D)
BO, BH, BL, BC = WK.bid; AO, AH, AL, AC = WK.ask
DB, H4 = W.B[True]["D"], W.B[True]["H4"]
i0 = int(np.searchsorted(t, np.datetime64(START)))
# H1 marks
mk = np.unique(np.searchsorted(t, D.B["H1"]["end"]) - 1)
mk = mk[mk >= i0]
mt = t[mk]
PERIODS = {"y1": own.YEARS[1], "y2": own.YEARS[2]}
QS = {}
for q in pd.period_range("2022Q1", "2024Q1", freq="Q"):
    QS[str(q)] = (max(START, q.start_time), min(CUT, (q + 1).start_time))


def fillmin(end):
    return np.searchsorted(t, end + np.timedelta64(1, "m"))


def sma_state(c, n):
    m = pd.Series(c).rolling(n).mean().values
    return np.where(np.isnan(m), 0, np.sign(c - np.nan_to_num(m))).astype(int)


def mom_state(c, n):
    s = np.zeros(len(c), int); s[n:] = np.sign(c[n:] - c[:-n]); return s


def states():
    """rule -> (decision bar ends, state after each)."""
    d1, h1 = own.direction(DB)[0], own.direction(H4)[0]
    jd = np.searchsorted(DB["end"], H4["end"], side="right") - 1
    d_on_h4 = np.where(jd >= 0, d1[np.clip(jd, 0, None)], 0)
    c = DB["c"]
    return {"always_long": (DB["end"], np.ones(len(c), int)),
            "R1": (DB["end"], d1), "R2": (H4["end"], h1),
            "R3": (H4["end"], np.where(d_on_h4 == h1, h1, 0)),
            "R4": (DB["end"], sma_state(c, 200)), "R5-20": (DB["end"], mom_state(c, 20)),
            "R5-60": (DB["end"], mom_state(c, 60)), "R6": (DB["end"], sma_state(c, 20)),
            "R7D": (DB["end"], own.direction(DB, 3)[0]), "R7H4": (H4["end"], own.direction(H4, 3)[0])}


def changes(end, st, delay=0):
    """[(minute, position)], the first one is the position taken at START."""
    st = np.asarray(st)
    if delay: st = np.r_[np.zeros(delay, int), st[:-delay]]
    before = np.flatnonzero(end <= np.datetime64(START))
    out = [(i0, int(st[before[-1]]) if len(before) else 0)]
    for j in np.flatnonzero(end > np.datetime64(START)):
        i = int(fillmin(end[j]))
        if i < N and st[j] != out[-1][1]: out.append((i, int(st[j])))
    return out


def segments(ch):
    """(side, entry minute, entry px, exit minute, exit px) real prices."""
    out = []
    for n, (a, s) in enumerate(ch):
        if s == 0: continue
        b = ch[n+1][0] if n + 1 < len(ch) else N
        px = AO[a] if s > 0 else BO[a]
        ex = (BO[b] if s > 0 else AO[b]) if b < N else (BC[-1] if s > 0 else AC[-1])
        out.append((s, a, px, b, ex))
    return out


def seg_value(seg):
    """value of one segment at each H1 mark, pips (cost included from entry on)."""
    s, a, px, b, ex = seg
    v = np.zeros(len(mk))
    lo, hi = np.searchsorted(mk, a), np.searchsorted(mk, b)
    liq = BC if s > 0 else AC
    v[lo:hi] = s * (liq[mk[lo:hi]] - px) / PIP - COST
    v[hi:] = s * (ex - px) / PIP - COST
    return v


def bounds(a, b):
    """mark index range of a period; lo-1 is the reference mark (equity 0 if lo == 0)."""
    end = mk + 0
    return int(np.searchsorted(mt, np.datetime64(a))), int(np.searchsorted(mt, np.datetime64(b)))


def measure(segs, V, a, b):
    lo, hi = bounds(a, b)
    E = V.sum(0) if len(V) else np.zeros(len(mk))
    base = E[lo-1] if lo else 0.0
    e = np.r_[0.0, E[lo:hi] - base]
    tm = np.r_[np.datetime64(a, "ns"), mt[lo:hi]]
    peak = np.maximum.accumulate(e)
    under, longest, tp = None, 0.0, tm[0]
    for k in range(1, len(e)):
        if e[k] >= peak[k] - 1e-9:
            longest = max(longest, (tm[k] - tp) / np.timedelta64(1, "D")) if e[k-1] < peak[k-1] - 1e-9 else longest
            tp = tm[k]
        else:
            longest = max(longest, (tm[k] - tp) / np.timedelta64(1, "D"))
    pieces = []
    for v, s in zip(V, segs):
        if s[1] < (mk[hi-1] + 1) and s[3] > (mk[lo-1] if lo else -1):
            pieces.append(v[hi-1] - (v[lo-1] if lo else 0.0))
    assert abs(sum(pieces) - e[-1]) < 1e-6
    held = np.zeros(len(mk), int); longs = held.copy(); shorts = held.copy()
    for s in segs:
        x, y = np.searchsorted(mk, s[1]), np.searchsorted(mk, s[3])
        if s[3] >= N: y = len(mk)
        held[x:y] += 1; (longs if s[0] > 0 else shorts)[x:y] += 1
    months = (b - a).days / MONTH
    return dict(long_pct=round(100 * (longs[lo:hi] > 0).mean()), short_pct=round(100 * (shorts[lo:hi] > 0).mean()),
                flat_pct=round(100 * (held[lo:hi] == 0).mean()), pips=round(e[-1]), per_month=round(e[-1] / months),
                maxdd=round(float((peak - e).max())), underwater_days=round(float(longest)),
                trades=len(pieces), worst=round(min(pieces)) if pieces else 0,
                wo_best=round(e[-1] - max(pieces)) if pieces else 0, max_lots=int(held[lo:hi].max()))


def total(ch_start, moves, a, b, carried):
    """period pips: start position, [(minute, pos)] changes; matches measure()."""
    lo, hi = bounds(a, b)
    s = ch_start; val = 0.0
    if s:
        if carried: px = BC[mk[lo-1]] if s > 0 else AC[mk[lo-1]]
        else: px = AO[i0] if s > 0 else BO[i0]; val -= COST
    for i, n in moves:
        if s: val += s * ((BO[i] if s > 0 else AO[i]) - px) / PIP
        s = n
        if s: px = AO[i] if s > 0 else BO[i]; val -= COST
    if s: val += s * ((BC if s > 0 else AC)[mk[hi-1]] - px) / PIP
    return val


def controls(end, ch, a, b, real, rng):
    carried = a > START
    first = int(mk[bounds(a, b)[0]-1]) if carried else i0
    last = int(mk[bounds(a, b)[1]-1])
    cand = fillmin(end[end > np.datetime64(START)])
    cand = cand[(cand > first) & (cand <= last)]
    start = [s for i, s in ch if i <= first][-1]
    moves = [(i, s) for i, s in ch if first < i <= last]
    assert abs(total(start, moves, a, b, carried) - real) < 1.0, (total(start, moves, a, b, carried), real)
    seq = [s for _, s in moves]
    R = np.array([total(start, list(zip(np.sort(rng.choice(cand, len(seq), replace=False)), seq)), a, b, carried)
                  for _ in range(DRAWS)])
    mi = np.array([i for i, _ in ch]); ps = np.array([s for _, s in ch])
    P = ps[np.searchsorted(mi, cand, side="right") - 1]
    S = np.empty(DRAWS)
    for n in range(DRAWS):
        Q = np.roll(P, rng.integers(len(P)))
        j = np.flatnonzero(Q[1:] != Q[:-1]) + 1
        if carried:     # the shifted series is taken up at the reference mark
            px0 = int(Q[0]); mv = list(zip(cand[j], Q[j]))
            v = total(px0, mv, a, b, True) - (COST if px0 else 0)
        else:
            v = total(int(Q[0]), list(zip(cand[j], Q[j])), a, b, False)
        S[n] = v
    return dict(rand_mean=round(R.mean()), rand_p95=round(np.quantile(R, .95)), p=round(float((R >= real - 1e-6).mean()), 3),
                shift_mean=round(S.mean()), shift_p=round(float((S >= real - 1e-6).mean()), 3))


def lateness(rule, ch):
    rows = []
    segs = {s[1]: s for s in segments(ch)}
    for n, (i, d) in enumerate(ch):
        if n == 0 or d == 0: continue
        left = next((ch[m][0] for m in range(n, 0, -1) if ch[m-1][1] == d and ch[m][1] != d), None)
        if left is None: continue
        s, a, px, b, ex = segs[i]
        ext = BL[left:i+1].min() if d > 0 else BH[left:i+1].max()
        rows.append(dict(rule=rule, time=pd.Timestamp(t[i]), side=d, year="y1" if pd.Timestamp(t[i]) < own.YEARS[2][0] else "y2",
                         gone=d * (px - ext) / PIP, kept=d * (ex - px) / PIP - COST))
    return rows


def combo(ch, visits, one):
    mi = np.array([i for i, _ in ch]); ps = np.array([s for _, s in ch])
    segs, last, stops = [], -1, 0
    for v in visits:
        when = v["start"]
        if not (np.datetime64(START) <= when < np.datetime64(CUT)): continue
        i = X.minute(when)
        if i >= N: continue
        s = v["s"]; n = int(np.searchsorted(mi, i, side="right")) - 1
        if n < 0 or ps[n] != s or (one and i < last): continue
        S = X.SIDE[s]
        stop = v["bars"][0]["a"] - (X.spread[int(np.searchsorted(t, when)) - 1] + PIP)
        px = S["fill"][i]
        if px <= stop or S["o"][i] <= stop: continue
        kc = next((int(mi[m]) for m in range(n + 1, len(mi)) if ps[m] != s), N)
        ex, k, how = X.walk(s, i, stop, kc, None)
        b = N if how == "end" else int(k)
        stops += how == "stop"
        segs.append((s, i, s * px, b, s * ex))
        last = b
    return segs, stops


def touches():
    vis = sorted(W.visits(v2.V2), key=lambda v: v["htf"], reverse=True)   # H4 first on a tie
    vis.sort(key=lambda v: v["start"])
    keep, last = [], {}
    for v in vis:
        if v["s"] not in last or v["start"] > last[v["s"]]:
            keep.append(v); last[v["s"]] = v["end"]
        else:
            last[v["s"]] = max(last[v["s"]], v["end"])
    return keep


def main():
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    ST = states()
    # look-ahead check on the direction state
    for tf, b in (("D", DB), ("H4", H4)):
        for k in (3, 5):
            full = own.direction(b, k)[0]
            for cut in (len(full) // 2, len(full) * 4 // 5):
                assert (own.direction({x: b[x][:cut] for x in b}, k)[0] == full[:cut]).all()
    for r in ("R4", "R5-20", "R5-60"):
        e, s = ST[r]; nz = np.flatnonzero(s != 0)
        print(r, "first non-flat bar", e[nz[0]] if len(nz) else None)
    mq = []
    for q, (a, b) in QS.items():
        x, y = np.searchsorted(t, np.datetime64(a)), np.searchsorted(t, np.datetime64(b)) - 1
        mq.append(dict(q=q, open=BO[x], close=BC[y], change=round((BC[y] - BO[x]) / PIP), high=BH[x:y+1].max(), low=BL[x:y+1].min()))
    mq = pd.DataFrame(mq); mq.to_csv(HERE / "tables/market_quarters.csv", index=False); print(mq.to_string(index=False))

    visits = touches()
    rng = np.random.default_rng(1)
    years, quarters, late, comb, flips = [], [], [], [], []
    for r in RULES:
        end, st = ST[r]
        ch = changes(end, st); segs = segments(ch); V = np.array([seg_value(s) for s in segs])
        ch1 = changes(end, st, 1); s1 = segments(ch1); V1 = np.array([seg_value(s) for s in s1])
        flips += [dict(rule=r, time=pd.Timestamp(t[i]), position=s, price=BO[i]) for i, s in ch]
        for y, (a, b) in PERIODS.items():
            row = dict(rule=r, year=y, flips=sum(1 for i, _ in ch[1:] if a <= pd.Timestamp(t[i]) < b), **measure(segs, V, a, b))
            row["delay1_pips"] = measure(s1, V1, a, b)["pips"]
            if r != "always_long": row.update(controls(end, ch, a, b, V.sum(0)[bounds(a, b)[1]-1] - (V.sum(0)[bounds(a, b)[0]-1] if bounds(a, b)[0] else 0), rng))
            years.append(row)
        for q, (a, b) in QS.items():
            quarters.append(dict(rule=r, q=q, flips=sum(1 for i, _ in ch[1:] if a <= pd.Timestamp(t[i]) < b), **measure(segs, V, a, b)))
        if r == "always_long": continue
        late += lateness(r, ch)
        for name, one in (("every touch", False), ("max 1 lot", True)):
            cs, stops = combo(ch, visits, one)
            CV = np.array([seg_value(s) for s in cs]) if cs else np.zeros((0, len(mk)))
            for y, (a, b) in PERIODS.items():
                m = measure(cs, CV, a, b)
                ent = [s for s in cs if a <= pd.Timestamp(t[s[1]]) < b]
                pn = [s[0] * (s[4] - s[2]) / PIP - COST for s in ent]
                comb.append(dict(rule=r, kind=name, year=y, entries=len(ent), per_week=round(len(ent) / ((b - a).days / 7), 2),
                                 pips=m["pips"], per_month=m["per_month"], maxdd=m["maxdd"], max_lots=m["max_lots"],
                                 per_entry=round(float(np.mean(pn)), 1) if pn else 0, win_pct=round(100 * np.mean([p > 0 for p in pn])) if pn else 0,
                                 worst=round(min(pn)) if pn else 0, wo_best=m["wo_best"],
                                 stopped=sum(1 for s in ent if s[3] < N and s[3] not in {i for i, _ in ch})))
        print(r, "done", flush=True)
    years = pd.DataFrame(years); quarters = pd.DataFrame(quarters); late = pd.DataFrame(late); comb = pd.DataFrame(comb)
    years.to_csv(HERE / "tables/years.csv", index=False); quarters.to_csv(HERE / "tables/quarters.csv", index=False)
    late.round(1).to_csv(HERE / "tables/flips_lateness.csv", index=False); comb.to_csv(HERE / "tables/combo.csv", index=False)
    pd.DataFrame(flips).to_csv(HERE / "tables/positions.csv", index=False)
    ls = late.groupby(["rule", "year"]).agg(n=("gone", "size"), gone_med=("gone", "median"), kept_med=("kept", "median"),
                                            kept_mean=("kept", "mean"), kept_pos=("kept", lambda x: 100 * (x > 0).mean())).round().reset_index()
    ls.to_csv(HERE / "tables/lateness.csv", index=False)
    print(years.to_string(index=False)); print(ls.to_string(index=False)); print(comb.to_string(index=False))
    for c in ("pips", "long_pct", "short_pct", "flips", "maxdd"):
        print("== quarter", c); print(quarters.pivot(index="rule", columns="q", values=c).loc[RULES].to_string())
    q = quarters[quarters.q != "2024Q1"]
    print("positive full quarters of 8:", q.groupby("rule").pips.apply(lambda x: int((x > 0).sum())).loc[RULES].to_dict())
    al = q[q.rule == "always_long"].set_index("q").pips
    print("quarters beating always long:", {r: int((q[q.rule == r].set_index("q").pips > al).sum()) for r in RULES[1:]})


if __name__ == "__main__":
    main()
