"""The owner's other ideas against random entries (../PLAN.md). Experiment only.
usage: python run.py <dir with deck_wave intermediate m51/> <scratch dir>
Stick, fill code and week clustering copied/reused from ../../edge_vs_random/code."""
import ctypes, subprocess, sys, importlib.util
from math import erfc, sqrt
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "tables"
sys.path.append(str(ROOT / "research_pdca/deck_wave/code"))
_spec = importlib.util.spec_from_file_location("confirm_common", ROOT / "research_pdca/confirm_2023/code/common.py")
CF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CF)
import numpy as np
import pandas as pd
import data as D
import mainline as ML
import scan as S
import filters as FL
import both as BO
import zonefirst as Z

W, SCR = Path(sys.argv[1]), Path(sys.argv[2])
START, MID, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2023-02-01"), pd.Timestamp("2024-02-01")
NDRAW = 1000
BIG, SMALL = ("H4>M15", "H1>M15"), ("H1>M5", "M15>M5", "M15>M1", "M5>M1")

M = CF.load(END)
assert M.t.max() < END
m1 = M.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))[["t", "o", "h", "l", "c", "ac"]]
mk = D.Market(m1=m1)
T1 = M.t.values.astype("datetime64[ns]")
NM = len(T1)
arr = lambda k: np.ascontiguousarray(M[k].values, dtype=float)
AO, AH, AL, AC, BOp, BH, BL_, BC = (arr(k) for k in ("AskOpen", "AskHigh", "AskLow", "AskClose",
                                                     "BidOpen", "BidHigh", "BidLow", "BidClose"))
P = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))
for src, so in ((HERE / "two.c", "two.so"), (ROOT / "research_pdca/edge_vs_random/code/sim.c", "sim.so")):
    subprocess.run(["gcc", "-O2", "-shared", "-fPIC", str(src), "-o", str(SCR / so)], check=True)
two_c, sym_c = ctypes.CDLL(str(SCR / "two.so")).two, ctypes.CDLL(str(SCR / "sim.so")).sym


def ny_of(t):
    return pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)


def half_of(t):
    t = pd.DatetimeIndex(t)
    return np.where(t < MID, 0, 1) * 2 + (~t.month.isin([2, 3, 4, 5, 6, 7])).astype(int)


def week_of(t):
    return (pd.DatetimeIndex(t) - pd.Timestamp("2022-01-02")).days.values // 7


def week_p(resid, week):
    mean = resid.mean()
    sums = pd.Series(resid - mean).groupby(week).sum().values / len(resid)
    g = len(sums)
    if g < 5:
        return np.nan
    se = sqrt((sums ** 2).sum() * g / (g - 1))
    return erfc(abs(mean) / se / sqrt(2)) if se > 0 else np.nan


def stats(vals, draws, exp, year1, week):
    """vals (n,), draws (n, NDRAW), exp (n,) pool mean"""
    ok = np.isfinite(vals) & np.isfinite(exp)
    r = dict(n=int(ok.sum()), n_y1=int((ok & year1).sum()), n_y2=int((ok & ~year1).sum()))
    if not r["n"]:
        return r
    for tag, m in (("", ok), ("_y1", ok & year1), ("_y2", ok & ~year1)):
        if not m.any():
            continue
        x = draws[m]
        cnt = np.isfinite(x).sum(axis=0)
        dm = np.nansum(x, axis=0, dtype=float) / np.maximum(cnt, 1)
        obs, base = vals[m].mean(), dm.mean()
        r["diff" + tag] = obs - base
        if not tag:
            r.update(value=obs, baseline=base,
                     p=(1 + int((np.abs(dm - base) >= abs(obs - base) - 1e-12).sum())) / (1 + NDRAW))
    r["p_week"] = week_p(vals[ok] - exp[ok], week[ok])
    return r


ROWS = []


def money(pips, year1):
    ok = np.isfinite(pips)
    r = {}
    if not ok.any():
        return r
    r["mean_pips"] = pips[ok].mean()
    for tag, m in (("y1", ok & year1), ("y2", ok & ~year1)):
        r[f"trades_{tag}"] = int(m.sum())
        r[f"total_pips_{tag}"] = pips[m].sum()
        r[f"mean_pips_{tag}"] = pips[m].mean() if m.any() else np.nan
    return r


def add_row(label, measure, st, tested=True, extra=None):
    r = dict(label, measure=measure, tested=int(tested), **st, **(extra or {}))
    a, b = r.get("diff_y1", np.nan), r.get("diff_y2", np.nan)
    enough = r.get("n_y1", 0) >= 10 and r.get("n_y2", 0) >= 10
    r["eligible"] = int(enough and tested)
    hit = enough and tested and a * b > 0 and r.get("p", 1) <= 0.01 and r.get("p_week", 1) <= 0.01
    r["verdict"] = ("edge" if a > 0 else "worse") if hit else ""
    r["money"] = "yes" if r.get("mean_pips_y1", -1) > 0 and r.get("mean_pips_y2", -1) > 0 else "no"
    ROWS.append(r)


# ================================================================ A. contraction, two-sided orders
class AF:
    def __init__(self, tf):
        b = mk.bars(tf)
        self.tf, self.b, self.end = tf, b, b.end
        self.ok = (b.end >= np.datetime64(START)) & (b.end < np.datetime64(END - pd.Timedelta("1min")))
        self.start = np.searchsorted(T1, b.end).astype(np.int64)
        self.hour = pd.DatetimeIndex(b.end).hour.values
        self.half = half_of(b.end)
        self.week = week_of(b.end)


AFR = {tf: AF(tf) for tf in ("M1", "M5", "M15", "H1", "H4")}


def orders(F, idx, width, buy, sell, height, variant_stop):
    """orders placed at bars idx. returns per target: side, pnl(price), stop distance of the filled side"""
    n = len(idx)
    stop_long, stop_short = variant_stop
    last = idx + 3 * width
    nbar = len(F.end)
    valid = last < nbar
    i0 = np.ascontiguousarray(F.start[idx], dtype=np.int64)
    i1 = np.ascontiguousarray(np.where(valid, np.searchsorted(T1, F.end[np.minimum(last, nbar - 1)]), -1), dtype=np.int64)
    out = {}
    for tname in ("1x", "2x", "sym"):
        if tname == "sym":
            tl, ts = buy + (buy - stop_long), sell - (stop_short - sell)
        else:
            k = int(tname[0])
            tl, ts = buy + k * height, sell - k * height
        side, pnl = np.zeros(n, np.int8), np.zeros(n)
        a = [np.ascontiguousarray(x, dtype=float) for x in (buy, sell, stop_long, stop_short, tl, ts)]
        two_c(ctypes.c_long(n), P(i0, ctypes.c_long), P(i1, ctypes.c_long), *[P(x, ctypes.c_double) for x in a],
              *[P(x, ctypes.c_double) for x in (AO, AH, AL, AC, BOp, BH, BL_, BC)], P(side, ctypes.c_byte), P(pnl, ctypes.c_double))
        risk = np.where(side > 0, buy - stop_long, stop_short - sell)
        v = valid & F.ok[idx]
        out[tname] = dict(fill=np.where(v, side != 0, np.nan), win=np.where(v & (side != 0), pnl > 0, np.nan),
                          R=np.where(v & (side != 0), pnl / risk, np.nan), pips=np.where(v & (side != 0), pnl / 0.01, np.nan))
    return out


def pools_for(F, eligible):
    g = pd.DataFrame(dict(h=F.hour, y=F.half))[eligible]
    return {k: v.index.values for k, v in g.groupby(["h", "y"])}


def draw(F, pools, idx, rng):
    out = np.zeros((len(idx), NDRAW), int)
    for r, e in enumerate(idx):
        h, y = F.hour[e], F.half[e]
        for w in (0, 1, 2, 3, 6, 12):
            c = [pools[(x, y)] for x in {(h + d) % 24 for d in range(-w, w + 1)} if (x, y) in pools]
            if c:
                break
        c = np.concatenate(c)
        out[r] = c[rng.integers(len(c), size=NDRAW)]
    return out


def emit_A(label, F, idx, lst, bas, rng_label, expansion=None):
    """lst: dict target -> arrays(n); bas: dict target -> arrays(n, NDRAW)"""
    year1 = F.end[idx] < np.datetime64(MID)
    week = F.week[idx]
    nweeks = dict(signals=len(idx))
    if expansion:
        for name, (v, d, tested) in expansion.items():
            add_row(dict(label, exit=""), name, stats(v, d, np.nanmean(d, axis=1), year1, week), tested, nweeks)
    for t in ("sym", "1x", "2x"):
        for meas in ("fill", "win", "R", "pips"):
            if meas == "fill" and t != "sym":
                continue
            v, d = lst[t][meas], bas[t][meas]
            with np.errstate(invalid="ignore"):
                exp = np.nansum(d, axis=1) / np.isfinite(d).sum(axis=1)
            extra = dict(nweeks)
            if meas in ("win", "R"):
                extra.update(money(lst[t]["pips"], year1))
                bp = bas[t]["pips"]
                extra["base_pips"] = np.nanmean(np.where(np.isfinite(lst[t]["pips"])[:, None], bp, np.nan))
            add_row(dict(label, exit=t), meas, stats(v, d, exp, year1, week), tested=meas != "pips", extra=extra)


seed = 0
for tf in ("M15", "H1", "H4"):
    F = AFR[tf]
    b = F.b
    n = len(b.c)
    for N in (8, 16, 32):
        hi = pd.Series(b.h).rolling(N).max().values
        lo = pd.Series(b.l).rolling(N).min().values
        R = hi - lo
        med = pd.Series(R).rolling(500).median().values
        nh = pd.Series(b.h).rolling(N).max().shift(-N).values      # bars e+1 .. e+N
        nl = pd.Series(b.l).rolling(N).min().shift(-N).values
        elig = F.ok & np.isfinite(med) & (R > 0) & (np.arange(n) + 3 * N < n)
        allidx = np.flatnonzero(elig)
        buy, sell = hi + 0.1 * R, lo - 0.1 * R
        allo = orders(F, allidx, N, buy[allidx], sell[allidx], R[allidx], (lo[allidx], hi[allidx]))
        full = {t: {m: np.full(n, np.nan) for m in ("fill", "win", "R", "pips")} for t in allo}
        for t in allo:
            for m in allo[t]:
                full[t][m][allidx] = allo[t][m]
        exp_usual, exp_pips = (nh - nl) / med, (nh - nl) / 0.01
        pools = pools_for(F, elig)
        for q in (0.1, 0.2):
            thr = pd.Series(R).rolling(500).quantile(q).values
            sig, last = [], -10 ** 9
            for e in np.flatnonzero(elig & (R <= thr)):
                if e - last >= N:
                    sig.append(e)
                    last = e
            idx = np.array(sig, int)
            seed += 1
            di = draw(F, pools, idx, np.random.default_rng(seed))
            emit_A(dict(section="A", list=f"contraction {tf} N={N} <={int(q*100)}%", size=tf), F, idx,
                   {t: {m: full[t][m][idx] for m in full[t]} for t in full},
                   {t: {m: full[t][m][di] for m in full[t]} for t in full}, None,
                   expansion={"next range / usual": (exp_usual[idx], exp_usual[di], True),
                              "next range pips": (exp_pips[idx], exp_pips[di], False),
                              "contraction range pips": (R[idx] / 0.01, R[di] / 0.01, False)})
        print("A", tf, N, flush=True)

# ---------------------------------------------------------------- A. triangles
LADS = ("H4>M15", "H1>M5", "M15>M1")      # one per entry frame: the shapes do not depend on the upper frame
tri = []
for lad in LADS:
    d = BO.find(mk, *lad.split(">"))
    d = d[d.kind.isin(BO.TRIANGLES) & (d.first_plain == 1)]
    tri.append(d.assign(ladder=lad, frame=lad.split(">")[1]))
    print("tri", lad, len(d), flush=True)
tri = pd.concat(tri, ignore_index=True)
tri["time"] = pd.to_datetime(tri.time)
tri = tri[(tri.time >= START) & (tri.time < END)].reset_index(drop=True)
given = pd.read_csv(ROOT / "research_pdca/deck_wave/tables/both_scenes_big.csv", encoding="utf-8-sig", parse_dates=["time"])
given = given[given.kind.isin(BO.TRIANGLES) & (given.first_plain == 1) & (given.time >= START) & (given.time < END)]
mine = tri[tri.frame == "M15"]
given = given.drop_duplicates(["kind", "time"])
key = ["kind", "time"]
mg = mine.merge(given[key + ["atr03_buy_trigger", "atr03_sell_trigger"]], on=key, suffixes=("", "_g"))
check = dict(given=len(given), rebuilt=len(mine), matched=len(mg),
             max_trigger_diff=float(np.abs(mg.atr03_buy_trigger - mg.atr03_buy_trigger_g).max()))
print("triangle check", check, flush=True)

parts = {}   # ladder -> dict(idx, list outcomes, baseline outcomes)
for li, lad in enumerate(LADS):
    F = AFR[lad.split(">")[1]]
    d = tri[tri.ladder == lad]
    idx = np.searchsorted(F.end, d.time.values.astype("datetime64[ns]"))
    assert (F.end[idx] == d.time.values).all()
    width = d.width_bars.values.astype(int)
    hi, lo, height = d.high.values, d.low.values, (d.high - d.low).values
    seed += 1
    rng = np.random.default_rng(seed)
    elig = F.ok & (np.arange(len(F.end)) >= 100)
    di = draw(F, pools_for(F, elig), idx, rng)
    flat, wflat = di.ravel(), np.repeat(width, NDRAW)
    # own window of the random bar, same length
    rh, rl = np.empty(len(flat)), np.empty(len(flat))
    for w in np.unique(width):
        m = wflat == w
        rh[m] = pd.Series(F.b.h).rolling(int(w), min_periods=1).max().values[flat[m]]
        rl[m] = pd.Series(F.b.l).rolling(int(w), min_periods=1).min().values[flat[m]]
    shape = lambda o: {t: {m: v.reshape(di.shape) for m, v in o[t].items()} for t in o}
    R = hi - lo
    lst = orders(F, idx, width, hi + .1 * R, lo - .1 * R, R, (lo, hi))
    rr = rh - rl
    bas = shape(orders(F, flat, wflat, rh + .1 * rr, rl - .1 * rr, rr, (rl, rh)))
    parts[("outer", lad)] = (F, idx, lst, bas)
    buy, sell = d.atr03_buy_trigger.values, d.atr03_sell_trigger.values
    low_line, up_line = d.lower.values, d.upper.values
    lst = orders(F, idx, width, buy, sell, height, (low_line, up_line))
    shift = F.b.c[flat] - np.repeat(F.b.c[idx], NDRAW)
    rep = lambda x: np.repeat(x, NDRAW) + shift
    bas = shape(orders(F, flat, wflat, rep(buy), rep(sell), np.repeat(height, NDRAW), (rep(low_line), rep(up_line))))
    parts[("lines", lad)] = (F, idx, lst, bas)
    print("tri orders", lad, flush=True)


class Pooled:
    def __init__(self, items):
        self.end = np.concatenate([F.end[i] for F, i, _, _ in items])
        self.week = week_of(self.end)


for variant in ("outer", "lines"):
    for size, lads in [("M15 (big)", LADS[:1]), ("M5", LADS[1:2]), ("M1", LADS[2:]), ("small (M5+M1)", LADS[1:])]:
        items = [parts[(variant, x)] for x in lads]
        G = Pooled(items)
        cat = lambda k: {t: {m: np.concatenate([it[k][t][m] for it in items]) for m in items[0][k][t]} for t in items[0][k]}
        emit_A(dict(section="A", list=f"triangle {variant}", size=size), G, np.arange(len(G.end)), cat(2), cat(3), None)

# ================================================================ B. several days
day = mk.bars("D")
F = AFR["M15"]
n = len(F.end)
dstate = mk.state("D", S.P["kd"])[0]
jd = np.searchsorted(day.end, F.end, side="right") - 1
fdir = np.where(jd >= 0, dstate[np.maximum(jd, 0)], 0)
datr = np.where(jd >= 0, day.a[np.maximum(jd, 0)], np.nan)
# NY trading day + clock time of every minute
ny1 = ny_of(T1) + pd.Timedelta("7h")
nyday1 = ny1.floor("1D")
days = pd.DatetimeIndex(nyday1.unique())
days = days[days.weekday < 5]
tod = (ny1 - nyday1).values
nyf = ny_of(F.end) + pd.Timedelta("7h")
fday = np.searchsorted(days.values, nyf.floor("1D").values)
ftod = (nyf - nyf.floor("1D")).values
ny1v = ny1.values
start = np.where(F.ok, F.start, NM).astype(np.int64)
i_in = np.minimum(start, NM - 1)
HS, KS = (1, 3, 5, 10, 20), (1, 2)
BM = [f"move{h}" for h in HS] + [f"pips{h}" for h in HS] + [f"sym{k}" for k in KS] + [f"sympips{k}" for k in KS]
val = np.full((2, len(BM), n), np.nan, np.float32)
for si, s in enumerate((1, -1)):
    for hi_, H in enumerate(HS):
        t = fday + H
        ok = F.ok & (t < len(days))
        target = days.values[np.minimum(t, len(days) - 1)] + ftod
        x = np.searchsorted(ny1v, target)          # minute that starts at that time
        ok &= x < NM
        x = np.clip(x - 1, 0, NM - 1)              # close of the minute just before it
        val[si, hi_] = np.where(ok, s * (BC[x] - F.b.c) / datr, np.nan)
        pnl = (BC[x] - AO[i_in]) if s > 0 else (BOp[i_in] - AC[x])
        val[si, 5 + hi_] = np.where(ok, pnl / 0.01, np.nan)
    for ki, k in enumerate(KS):
        dist = np.ascontiguousarray(np.nan_to_num(k * datr))
        out = np.zeros(n, np.int8)
        sym_c(ctypes.c_long(n), ctypes.c_long(NM), P(start, ctypes.c_long), P(dist, ctypes.c_double), ctypes.c_int(s),
              P(AO if s > 0 else BOp, ctypes.c_double), P(BH if s > 0 else AH, ctypes.c_double),
              P(BL_ if s > 0 else AL, ctypes.c_double), P(out, ctypes.c_byte))
        val[si, 10 + ki] = np.where(out >= 0, out, np.nan)
        val[si, 12 + ki] = np.where(out >= 0, (2 * out - 1) * dist / 0.01, np.nan)
    print("B values", s, flush=True)

bpool = {}


def pool_B(si, agree, hour, half):
    key = (si, agree, hour, half)
    if key not in bpool:
        base = F.ok & np.isfinite(datr) & (F.half == half)
        if agree is not None:
            base &= (fdir == (1 if si == 0 else -1)) == agree
        for w in (0, 1, 2, 3, 6, 12):
            x = np.flatnonzero(base & (np.minimum((F.hour - hour) % 24, (hour - F.hour) % 24) <= w))
            if len(x):
                break
        assert len(x), key
        bpool[key] = x
    return bpool[key]


def emit_B(name, d, size):
    """d: columns side, time"""
    global seed
    d = d.copy()
    d["time"] = pd.to_datetime(d.time)
    d = d[(d.time >= START) & (d.time < END)].sort_values("time").drop_duplicates(["side", "time"])
    e = np.searchsorted(F.end, d.time.values.astype("datetime64[ns]"), side="right") - 1
    si = np.where(d.side.values == "long", 0, 1)
    keep = F.ok[e] & np.isfinite(datr[e])
    e, si = e[keep], si[keep]
    m = len(e)
    seed += 1
    rng = np.random.default_rng(seed)
    vals = val[si, :, e].T
    year1 = F.end[e] < np.datetime64(MID)
    week = F.week[e]
    out = {}
    for mode in ("dir", "uncond"):
        draws, exp = np.full((len(BM), m, NDRAW), np.nan, np.float32), np.full((len(BM), m), np.nan)
        for r in range(m):
            h, y = int(F.hour[e[r]]), int(F.half[e[r]])
            if mode == "dir":
                ag = bool(fdir[e[r]] == (1 if si[r] == 0 else -1))
                p = pool_B(int(si[r]), ag, h, y)
                draws[:, r] = val[si[r]][:, p[rng.integers(len(p), size=NDRAW)]]
                exp[:, r] = np.nanmean(val[si[r]][:, p], axis=1)
            else:
                p = pool_B(0, None, h, y)
                ix = p[rng.integers(len(p), size=NDRAW)]
                draws[:, r] = np.where(rng.integers(2, size=NDRAW) == 0, val[0][:, ix], val[1][:, ix])
                exp[:, r] = (np.nanmean(val[0][:, p], axis=1) + np.nanmean(val[1][:, p], axis=1)) / 2
        out[mode] = (draws, exp)
    for mi, meas in enumerate(BM):
        if meas.startswith(("pips", "sympips")):
            continue
        pm = mi + 5 if meas.startswith("move") else mi + 2
        extra = dict(signals=m, long_share=float((si == 0).mean()) if m else np.nan, **money(vals[pm], year1))
        for mode in ("dir", "uncond"):
            bp = out[mode][0][pm][np.isfinite(vals[pm])]
            extra["base_pips" if mode == "dir" else "uncond_pips"] = np.nanmean(bp) if bp.size else np.nan
        for side, tag in ((0, "long"), (1, "short")):
            x = vals[pm][(si == side) & np.isfinite(vals[pm])]
            extra[f"{tag}_n"], extra[f"{tag}_pips"] = len(x), x.mean() if len(x) else np.nan
        std = stats(vals[mi], out["dir"][0][mi], out["dir"][1][mi], year1, week)
        stu = stats(vals[mi], out["uncond"][0][mi], out["uncond"][1][mi], year1, week)
        extra.update(uncond=stu.get("baseline"), filter_earns=std.get("baseline", np.nan) - stu.get("baseline", np.nan))
        add_row(dict(section="B", list=name, size=size, exit=meas), "vs same direction", std, True, extra)
        add_row(dict(section="B", list=name, size=size, exit=meas), "vs unconditional", stu, True, extra)
    print("B", name, m, flush=True)


core = pd.read_pickle(W / "m51/core_rows_lists.pkl")
core = pd.concat([core[x] for x in ML.METHODS], ignore_index=True)
core["time"] = pd.to_datetime(core.time)
core = core[(core.time >= START) & (core.time < END)]
scene = lambda d: d.sort_values(["time", "ladder"], kind="stable").drop_duplicates(["side", "opp"]).drop_duplicates(["side", "time"])
emit_B("1 big-wave main line", scene(core[core.ladder.isin(BIG)]), "big")

V, _ = pd.read_pickle(W / "m51/zonefirst.pkl")
V = V[(V.zone == "50-61.8") & (V.margin == 0) & (V.dead_on == "wave")]
for wave in ("push", "turn", "swing"):
    emit_B(f"2a zone touch H4 wave ({wave})", V[(V.wave == wave) & (V.ladder == "H4>M15")].rename(columns=dict(from_time="time")), "big")

dv = []
for s in (1, -1):
    sh = S.Shapes(mk, "D", "M15", s, dict(S.P), FL.News(mk.pair))
    k = np.clip(sh.j, 0, None)
    ok = (sh.j >= 0) & (sh.st[k] == 1)
    for wave in ("push", "turn", "swing"):
        vs, _ = Z.visits(sh, Z.waves(sh, wave), ok, "50-61.8", 0.0, "wave")
        dv += [dict(wave=wave, side="long" if s > 0 else "short", time=v["from_time"]) for v in vs]
dv = pd.DataFrame(dv)
for wave in ("push", "turn", "swing"):
    emit_B(f"2b zone touch daily wave ({wave})", dv[dv.wave == wave], "daily")


def push_ref():
    """per daily bar: index of the push low (return high) reference under data.states, and flip flag"""
    k = S.P["kd"]
    ph, pl = D.pivots(day.h, day.l, k)
    st, since = mk.state("D", k)
    ref = np.full(len(day.c), -1)
    ext = -1
    for i in range(len(day.c)):
        s = st[i]
        if not s:
            continue
        if i == 0 or st[i - 1] != s:
            ext = since[i] + int(np.argmax(day.h[since[i]:i + 1]) if s > 0 else np.argmin(day.l[since[i]:i + 1]))
        elif (s > 0 and day.h[i] > day.h[ext]) or (s < 0 and day.l[i] < day.l[ext]):
            ext = i
        piv = pl if s > 0 else ph
        piv = piv[piv + k <= i]
        x = np.searchsorted(piv, ext) - 1
        ref[i] = piv[x] if x >= 0 else -1
    return ref, st


ref, st = push_ref()
h4 = mk.bars("H4")
prev = np.r_[h4.c[:1], h4.c[:-1]]
for name, ev in (("3a after new daily push low/high", np.r_[False, (ref[1:] != ref[:-1]) | (st[1:] != st[:-1])] & (ref >= 0) & (st != 0)),
                 ("3b after daily direction flip", np.r_[False, st[1:] != st[:-1]] & (st != 0))):
    rows = []
    for i in np.flatnonzero(ev):
        s = st[i]
        j = np.flatnonzero((h4.end > day.end[i]) & ((h4.c - h4.o) * s > 0) & ((h4.c - prev) * s > 0))
        if len(j):
            t = h4.end[j[0]]
            now = np.searchsorted(day.end, t, side="right") - 1
            if st[now] == s:
                rows.append(dict(side="long" if s > 0 else "short", time=t))
    emit_B(name, pd.DataFrame(rows), "daily")

mon = F.end[(pd.DatetimeIndex(F.end).weekday == 0) & (pd.DatetimeIndex(F.end).hour == 0) & (pd.DatetimeIndex(F.end).minute == 0) & F.ok]
x = fdir[np.searchsorted(F.end, mon)]
emit_B("4 every Monday in daily direction", pd.DataFrame(dict(side=np.where(x > 0, "long", "short"), time=mon))[x != 0], "ref")

# ================================================================ C. sessions


def session(t):
    t = pd.DatetimeIndex(t)
    h, ny = t.hour, ny_of(t).hour
    return np.select([ny == 17, h < 7, (h >= 7) & (h < 13), (h >= 13) & (h < 21)], ["rollover", "Tokyo", "London", "New York"], "other")


def state_at(tf, times):
    b = mk.bars(tf)
    j = np.searchsorted(b.end, times, side="right") - 1
    return np.where(j >= 0, mk.state(tf, S.P["kd"])[0][np.maximum(j, 0)], 0)


class CFr:
    def __init__(self, tf):
        A = AFR[tf]
        b = A.b
        n = len(b.c)
        self.end, self.ok, self.hour, self.half, self.week = A.end, A.ok & np.isfinite(b.a), A.hour, A.half, A.week
        start = np.ascontiguousarray(np.where(self.ok, A.start, NM), dtype=np.int64)
        self.val = np.full((2, 6, n), np.nan, np.float32)
        for si, s in enumerate((1, -1)):
            for ki, k in enumerate((1, 2, 3)):
                dist = np.ascontiguousarray(np.nan_to_num(k * b.a))
                out = np.zeros(n, np.int8)
                sym_c(ctypes.c_long(n), ctypes.c_long(NM), P(start, ctypes.c_long), P(dist, ctypes.c_double), ctypes.c_int(s),
                      P(AO if s > 0 else BOp, ctypes.c_double), P(BH if s > 0 else AH, ctypes.c_double),
                      P(BL_ if s > 0 else AL, ctypes.c_double), P(out, ctypes.c_byte))
                self.val[si, ki] = np.where(out >= 0, out, np.nan)
                self.val[si, 3 + ki] = np.where(out >= 0, (2 * out - 1) * dist / 0.01, np.nan)
        d, h4_ = state_at("D", b.end), state_at("H4", b.end)
        self.agree = np.stack([(d == s) & (h4_ == s) for s in (1, -1)])
        self.ses = session(b.end)
        self.pools = {}

    def pool(self, si, agree, hour, half, ses):
        key = (si, agree, hour, half, ses)
        if key not in self.pools:
            base = self.ok & (self.half == half) & (self.ses == ses) & (self.agree[si] == agree)
            for w in (0, 1, 2, 3, 6, 12):
                x = np.flatnonzero(base & (np.minimum((self.hour - hour) % 24, (hour - self.hour) % 24) <= w))
                if len(x):
                    break
            assert len(x), key
            self.pools[key] = x
        return self.pools[key]


CFR = {tf: CFr(tf) for tf in ("M15", "M5", "M1")}
lists_C = {("main-line small entries", "small"): scene(core[core.ladder.isin(SMALL)]),
           ("main-line big entries", "big"): scene(core[core.ladder.isin(BIG)])}
for wave in ("push", "turn", "swing"):
    for size, lads in (("small", SMALL), ("big", BIG)):
        z = V[(V.wave == wave) & V.ladder.isin(lads)].rename(columns=dict(from_time="time")).copy()
        z["time"] = pd.to_datetime(z.time)
        z = z[(z.time >= START) & (z.time < END)].sort_values(["time", "ladder"]).drop_duplicates(["side", "time"])
        lists_C[(f"zone touch ({wave})", size)] = z
for (name, size), d in lists_C.items():
    n = len(d)
    times = d.time.values.astype("datetime64[ns]")
    side = np.where(d.side.values == "long", 0, 1)
    tfs = d.ladder.str.split(">").str[1].values
    seed += 1
    rng = np.random.default_rng(seed)
    vals, draws, exp = np.full((6, n), np.nan), np.full((6, n, NDRAW), np.nan, np.float32), np.full((6, n), np.nan)
    ses, week = np.empty(n, object), np.zeros(n, int)
    for r in range(n):
        C = CFR[tfs[r]]
        j = np.searchsorted(C.end, times[r])
        assert C.end[j] == times[r]
        si = side[r]
        ses[r], week[r] = C.ses[j], C.week[j]
        if not C.ok[j] or ses[r] == "other":
            continue
        vals[:, r] = C.val[si][:, j]
        p = C.pool(int(si), bool(C.agree[si, j]), int(C.hour[j]), int(C.half[j]), ses[r])
        draws[:, r] = C.val[si][:, p[rng.integers(len(p), size=NDRAW)]]
        exp[:, r] = np.nanmean(C.val[si][:, p], axis=1)
    year1 = d.time.values < np.datetime64(MID)
    for sn in ("Tokyo", "London", "New York", "rollover"):
        m = ses == sn
        for ki, k in enumerate((1, 2, 3)):
            extra = dict(signals=int(m.sum()), **money(vals[3 + ki][m], year1[m]))
            bp = draws[3 + ki][m & np.isfinite(vals[3 + ki])]
            extra["base_pips"] = np.nanmean(bp) if bp.size else np.nan
            add_row(dict(section="C", list=f"{name} / {sn}", size=size, exit=f"sym{k}"), "win",
                    stats(vals[ki][m], draws[ki][m], exp[ki][m], year1[m], week[m]), True, extra)
    print("C", name, size, n, flush=True)

out = pd.DataFrame(ROWS)
cols = ["section", "list", "size", "exit", "measure", "tested", "eligible", "verdict", "money", "signals", "n", "n_y1", "n_y2",
        "value", "baseline", "diff", "diff_y1", "diff_y2", "p", "p_week", "mean_pips", "base_pips", "trades_y1", "trades_y2",
        "mean_pips_y1", "mean_pips_y2", "total_pips_y1", "total_pips_y2", "uncond", "uncond_pips", "filter_earns",
        "long_share", "long_n", "long_pips", "short_n", "short_pips"]
out[cols].to_csv(OUT / "edge2_rows.csv", index=False, encoding="utf-8-sig", float_format="%.5g")
(SCR / "tri_check.txt").write_text(str(check))
print("done", len(out))
