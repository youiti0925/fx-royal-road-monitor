"""Entries against matched random entries (../PLAN.md). Experiment only.
usage: python run.py <dir with deck_wave intermediate output (m51/ slant/ tri/ long2/ c3/)> <scratch dir>"""
import ctypes, subprocess, sys
from math import erfc, sqrt
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "tables"
sys.path.append(str(ROOT / "research_pdca/deck_wave/code"))
import importlib.util
_spec = importlib.util.spec_from_file_location("confirm_common", ROOT / "research_pdca/confirm_2023/code/common.py")
CF = importlib.util.module_from_spec(_spec)          # not on sys.path: big_wave also has a "common"
_spec.loader.exec_module(CF)
import numpy as np
import pandas as pd
import data as D
import mainline as ML
import tables as T
import scan as S
import slant as SL
import tri_slant as TS
import long2 as N2
import core_rows as C
import asmaterial as AM
import k30why as K

W = Path(sys.argv[1])
SCR = Path(sys.argv[2])
START, MID, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2023-02-01"), pd.Timestamp("2024-02-01")
NDRAW = 1000
LADS = ("H4>M15", "H1>M15", "H1>M5", "M15>M5", "M15>M1", "M5>M1")
BIG, SMALL = LADS[:2], LADS[2:]
SIZES = [(x, (x,)) for x in LADS] + [("big", BIG), ("small", SMALL)]
KS, NS = (1, 2, 3), (12, 48, 192)
MEAS = [f"sym{k}" for k in KS] + [f"move{n}" for n in NS] + [f"sym{k}_nocost" for k in KS]

# ------------------------------------------------ data (nothing after 2024-01-31 is parsed)
M = CF.load(END)
assert M.t.max() < END
m1 = M.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))[["t", "o", "h", "l", "c", "ac"]]
mk = D.Market(m1=m1)
T1 = M.t.values.astype("datetime64[ns]")
arr = lambda k: np.ascontiguousarray(M[k].values, dtype=float)
subprocess.run(["gcc", "-O2", "-shared", "-fPIC", str(HERE / "sim.c"), "-o", str(SCR / "sim.so")], check=True)
sim = ctypes.CDLL(str(SCR / "sim.so")).sym
P = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))
ASKO, BIDO, BH, BL_, AH, AL = (arr(k) for k in ("AskOpen", "BidOpen", "BidHigh", "BidLow", "AskHigh", "AskLow"))
NY_days = lambda t: (pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
                     + pd.Timedelta("7h")).floor("1D")
ALLDAYS = pd.Series(NY_days(T1)).drop_duplicates()
ALLDAYS = ALLDAYS[(ALLDAYS >= START) & (ALLDAYS < END) & (ALLDAYS.dt.weekday < 5)]
NDAY, NWEEK = len(ALLDAYS), (END - START).days / 7


def state_at(tf, times):
    b = mk.bars(tf)
    j = np.searchsorted(b.end, times, side="right") - 1
    return np.where(j >= 0, mk.state(tf, S.P["kd"])[0][np.maximum(j, 0)], 0)


def half_of(t):
    t = pd.DatetimeIndex(t)
    y = np.where(t < MID, 0, 1)
    second = ~t.month.isin([2, 3, 4, 5, 6, 7])
    return y * 2 + second.astype(int)


class Frame:
    """every bar of an entry frame: outcome for both sides + matching keys"""

    def __init__(self, tf):
        b = mk.bars(tf)
        self.b, self.end = b, b.end
        n = len(b.c)
        self.ok = (b.end >= np.datetime64(START)) & (b.end < np.datetime64(END - pd.Timedelta("1min"))) & np.isfinite(b.a)
        start = np.ascontiguousarray(np.searchsorted(T1, b.end), dtype=np.int64)
        start[~self.ok] = len(T1)
        self.val = np.full((2, len(MEAS), n), np.nan, np.float32)
        for si, s in enumerate((1, -1)):
            for mi, k in enumerate(KS):
                dist = np.ascontiguousarray(np.nan_to_num(k * b.a))
                out = np.zeros(n, np.int8)
                sim(ctypes.c_long(n), ctypes.c_long(len(T1)), P(start, ctypes.c_long), P(dist, ctypes.c_double), ctypes.c_int(s),
                    P(ASKO if s > 0 else BIDO, ctypes.c_double), P(BH if s > 0 else AH, ctypes.c_double),
                    P(BL_ if s > 0 else AL, ctypes.c_double), P(out, ctypes.c_byte))
                self.val[si, mi] = np.where(out >= 0, out, np.nan)
                i1 = np.minimum(start, len(T1) - 1)          # diagnostic: add back the part the spread costs
                self.val[si, 6 + mi] = self.val[si, mi] + (ASKO[i1] - BIDO[i1]) / (2 * k * b.a)
            for mi, N in enumerate(NS):
                v = np.full(n, np.nan)
                v[:-N] = s * (b.c[N:] - b.c[:-N]) / b.a[:-N]
                v[~self.ok] = np.nan
                self.val[si, 3 + mi] = v
        self.hour = pd.DatetimeIndex(b.end).hour.values
        self.half = half_of(b.end)
        d, h4 = state_at("D", b.end), state_at("H4", b.end)
        self.agree = np.stack([(d == s) & (h4 == s) for s in (1, -1)])
        self.pools = {}
        self.week = (pd.DatetimeIndex(b.end) - pd.Timestamp("2022-01-02")).days.values // 7

    def pool(self, si, agree, hour, half):
        """agree None = not matched (section D1)"""
        key = (si, agree, hour, half)
        if key not in self.pools:
            base = self.ok & (self.half == half)
            if agree is not None:
                base &= self.agree[si] == agree
            for w in (0, 1, 2, 3, 6, 12):
                x = np.flatnonzero(base & (np.minimum((self.hour - hour) % 24, (hour - self.hour) % 24) <= w))
                if len(x):
                    break
            assert len(x), key
            self.pools[key] = x
        return self.pools[key]


FR = {}
for tf in ("M15", "M5", "M1"):
    FR[tf] = Frame(tf)
    print("frame", tf, len(FR[tf].end), flush=True)


# ------------------------------------------------ measuring one list
def prep(d, scene=True):
    """columns needed: ladder, side, time (, opp). returns rows inside the window, one per scene"""
    d = d.copy()
    d["time"] = pd.to_datetime(d.time)
    d = d[(d.time >= START) & (d.time < END)].sort_values(["time", "ladder"], kind="stable")
    keys = ["side", "opp"] if scene and "opp" in d and d.opp.notna().all() else ["side", "time"]
    d = d.drop_duplicates(keys)
    return d.drop_duplicates(["side", "time"])


def measure(d, unmatched=False, seed=0):
    """d: prepared rows. returns dict meas -> (obs vector, draw matrix n x NDRAW, pool mean, year1 mask, weeks)"""
    n = len(d)
    rng = np.random.default_rng(12345 + seed)
    vals = np.full((len(MEAS), n), np.nan)
    draws = np.full((len(MEAS), n, NDRAW), np.nan, np.float32)
    exp = np.full((len(MEAS), n), np.nan)
    times = d.time.values.astype("datetime64[ns]")
    side = np.where(d.side.values == "long", 0, 1)
    tfs = d.ladder.str.split(">").str[1].values
    year1 = np.asarray(d.time < MID)
    week = np.zeros(n, int)
    groups = {}
    for tf in np.unique(tfs):
        F = FR[tf]
        rows = np.flatnonzero(tfs == tf)
        e = np.searchsorted(F.end, times[rows])
        assert (F.end[e] == times[rows]).all(), "entry time is not a bar end"
        week[rows] = F.week[e]
        for si in (0, 1):
            m = side[rows] == si
            vals[np.ix_(range(len(MEAS)), rows[m])] = F.val[si][:, e[m]]
        for r, j in zip(rows, e):
            si = side[r]
            key = (tf, si, None if unmatched else bool(F.agree[si, j]), int(F.hour[j]), int(F.half[j]))
            groups.setdefault(key, []).append(r)
    for (tf, si, ag, hour, half), rows in groups.items():
        F = FR[tf]
        k = len(rows)
        if unmatched:                      # side drawn at random too
            pools = [F.pool(s, None, hour, half) for s in (0, 1)]
            pick_s = rng.integers(2, size=(k, NDRAW))
            idx = pools[0][rng.integers(len(pools[0]), size=(k, NDRAW))]
            got = np.where(pick_s == 0, F.val[0][:, idx], F.val[1][:, idx])
            pm = (np.nanmean(F.val[0][:, pools[0]], axis=1) + np.nanmean(F.val[1][:, pools[0]], axis=1)) / 2
        else:
            pool = F.pool(si, ag, hour, half)
            idx = pool[rng.integers(len(pool), size=(k, NDRAW))]
            got = F.val[si][:, idx]
            pm = np.nanmean(F.val[si][:, pool], axis=1)
        draws[:, rows, :] = got
        exp[:, rows] = pm[:, None]
    return vals, draws, exp, year1, week


def stats(got, mi):
    """diff vs baseline for one measure; also returns draw statistics for yes-minus-no"""
    vals, draws, exp, year1, week = got
    ok = np.isfinite(vals[mi])
    n = int(ok.sum())
    r = dict(n_y1=int((ok & year1).sum()), n_y2=int((ok & ~year1).sum()), n=n)
    if not n:
        return r, None
    res = {}
    for tag, m in (("", ok), ("_y1", ok & year1), ("_y2", ok & ~year1)):
        if not m.any():
            res[tag] = None
            continue
        x = draws[mi][m]
        cnt = np.isfinite(x).sum(axis=0)
        dm = np.nansum(x, axis=0, dtype=float) / np.maximum(cnt, 1)
        obs = vals[mi][m].mean()
        res[tag] = (obs, dm.mean(), dm)
    obs, base, dm = res[""]
    r.update(value=obs, baseline=base, diff=obs - base,
             p=(1 + int((np.abs(dm - base) >= abs(obs - base) - 1e-12).sum())) / (1 + NDRAW),
             base_p05=np.quantile(dm, .05), base_p95=np.quantile(dm, .95))
    for tag in ("_y1", "_y2"):
        r["diff" + tag] = res[tag][0] - res[tag][1] if res[tag] else np.nan
    res["resid"] = (vals[mi][ok] - exp[mi][ok], week[ok])
    return r, res


def week_p(parts):
    """parts: [(residuals, weeks, weight sign)] -> two sided p with week clusters"""
    total, sums = 0.0, {}
    for resid, week, sign in parts:
        n = len(resid)
        mean = resid.mean()
        total += sign * mean
        for w, x in zip(week, resid - mean):
            sums[w] = sums.get(w, 0.0) + sign * x / n
    v = np.array(list(sums.values()))
    g = len(v)
    if g < 5:
        return np.nan
    se = sqrt((v ** 2).sum() * g / (g - 1))
    return erfc(abs(total) / se / sqrt(2)) if se > 0 else np.nan


def finish(r):
    a, b, p = r.get("diff_y1", np.nan), r.get("diff_y2", np.nan), r.get("p", np.nan)
    same = np.isfinite(a) and np.isfinite(b) and a * b > 0
    enough = r["n_y1"] >= 10 and r["n_y2"] >= 10
    r["eligible"] = int(enough)
    r["verdict"] = ("edge" if a > 0 else "worse") if (enough and same and p <= 0.01) else ""
    return r


ROWS = []
CACHE = {}


def emit(label, d, unmatched=False, size=""):
    n = len(d)
    per = dict(per_week=n / NWEEK, per_day=n / NDAY,
               per_week_y1=(d.time < MID).sum() / ((MID - START).days / 7), per_week_y2=(d.time >= MID).sum() / ((END - MID).days / 7))
    got = measure(d, unmatched, seed=len(ROWS)) if n else None
    out = {}
    for mi, name in enumerate(MEAS):
        r, res = stats(got, mi) if n else (dict(n_y1=0, n_y2=0, n=0), None)
        if res:
            r["p_week"] = week_p([(*res["resid"], 1)])
        ROWS.append(finish(dict(label, size=size, measure=name, entries=len(d), **per, **r)))
        out[name] = res
    return out


def emit_rule(label, yes, no, size):
    a = emit(dict(label, part="yes"), yes, size=size)
    ra_rows = ROWS[-len(MEAS):]
    b = emit(dict(label, part="no"), no, size=size)
    rb_rows = ROWS[-len(MEAS):]
    for mi, name in enumerate(MEAS):
        x, y = a[name], b[name]
        r = dict(label, part="yes-no", size=size, measure=name, entries=len(yes))
        ra, rb = ra_rows[mi], rb_rows[mi]
        r.update(n_y1=min(ra["n_y1"], rb["n_y1"]), n_y2=min(ra["n_y2"], rb["n_y2"]), n=min(ra["n"], rb["n"]))
        if x and y:
            obs = (x[""][0] - x[""][1]) - (y[""][0] - y[""][1])
            dd = (x[""][2] - x[""][1]) - (y[""][2] - y[""][1])
            r.update(diff=obs, p=(1 + int((np.abs(dd) >= abs(obs) - 1e-12).sum())) / (1 + NDRAW),
                     p_week=week_p([(*x["resid"], 1), (*y["resid"], -1)]))
            for tag in ("_y1", "_y2"):
                if x[tag] and y[tag]:
                    r["diff" + tag] = (x[tag][0] - x[tag][1]) - (y[tag][0] - y[tag][1])
        ROWS.append(finish(r))


def check_close(d):
    """list times/prices must match the bid close of the bar that ends at that time"""
    for tf, x in d.groupby(d.ladder.str.split(">").str[1]):
        F = FR[tf]
        e = np.searchsorted(F.end, x.time.values.astype("datetime64[ns]"))
        assert np.abs(F.b.c[e] - x.entry.values).max() < 0.0005, tf


# ------------------------------------------------ A. lists
def before_end(d):
    d = d.copy()
    d["time"] = pd.to_datetime(d.time)
    return d[(d.time >= START) & (d.time < END)]


lists = {k: before_end(v) for k, v in pd.read_pickle(W / "m51/mainline_lists.pkl").items()}
flag2 = before_end(pd.read_pickle(W / "m51/mainline2_lists.pkl")["参考: 旗・三角(本筋に入れていない)"])


def with_dirs(d):
    d = before_end(d)
    t = d.time.values.astype("datetime64[ns]")
    s = np.where(d.side == "long", 1, -1)
    d["main"] = (state_at("D", t) == s) & (state_at("H4", t) == s)
    return d


base_parts = []
for lad in LADS:
    h, l = lad.split(">")
    folder = W / ("m51" if lad == "M5>M1" else "c3")
    f = folder / f"USDJPY_{h}-{l}_base.pkl"
    if not f.exists():
        f = W / "c3" / f"USDJPY_{h}-{l}_base.pkl"
    base_parts.append(pd.read_pickle(f).assign(ladder=lad))
base = pd.concat(base_parts, ignore_index=True)
orig = lists[ML.METHODS[0]]
NAMED = {"original pattern": with_dirs(orig[orig.method == "reversal"]),
         "original line(htf)": with_dirs(orig[orig.method == "line_htf"]),
         "flags(cont_pull)": with_dirs(flag2),
         "continuation(cont)": with_dirs(T.gate(base[base.method == "cont"], **dict(T.BASE, rr=None))),
         "line(entry frame)": with_dirs(T.gate(base[base.method == "line_ltf"], **T.BASE)),
         "triangle near": with_dirs(lists[ML.METHODS[2]]),
         "triangle long2": with_dirs(lists[ML.METHODS[3]]),
         "slant first": with_dirs(lists[ML.METHODS[1]])}
for name, d in NAMED.items():
    check_close(d)
    for sname, lads in SIZES:
        x = d[d.ladder.isin(lads)]
        for direction, m in (("main line", x.main), ("raw", x.main | ~x.main), ("against", ~x.main)):
            emit(dict(section="A", list=name, part=direction), prep(x[m]), size=sname)
    print("A", name, len(d), flush=True)


def load_many(files):
    parts = [pd.read_pickle(W / f).assign(ladder=f"{h}>{l}") for (h, l), f in files]
    return pd.concat([x for x in parts if len(x)], ignore_index=True)


sl = SL.load(W / "slant")
sl = sl[(sl.period == SL.G.USE) & (sl.reading == "first")]
tri = TS.load(W / "tri")
tri = tri[tri.first_plain == 1]
lg = load_many([((h, l), f"{'m51' if (h, l) == ('M5', 'M1') else 'long2'}/USDJPY_{h}-{l}_{'long2' if (h, l) == ('M5', 'M1') else N2.variant('both', 'm039', '07')}.pkl")
                for h, l in SL.BIG + SL.SMALL])
if (W / "m51/USDJPY_M5-M1_htf.pkl").exists():      # slant M5>M1 lives in m51
    extra = load_many([(("M5", "M1"), f"m51/USDJPY_M5-M1_{x}.pkl") for x in ("htf", "ltf")])
    extra = extra[(extra.period == SL.G.USE) & (extra.reading == "first")]
    sl = pd.concat([sl[sl.ladder != "M5>M1"], extra], ignore_index=True)
    tri = pd.concat([tri[tri.ladder != "M5>M1"],
                     load_many([(("M5", "M1"), "m51/USDJPY_M5-M1_tri.pkl")]).query("first_plain == 1")], ignore_index=True)
for name, d, groups_, passed in (("triangle near", tri, "B", lambda x: TS.passed(x)),
                                 ("triangle long2", lg, "BC", lambda x: T.gate(x, **T.BASE)),
                                 ("slant first", sl, "BC", lambda x: T.gate(x, **T.BASE))):
    print("groups", name, d.group.value_counts().to_dict(), flush=True)
    for g in groups_:
        x = d[d.group == g]
        x = before_end(passed(x)) if len(x) else x
        for sname, lads in SIZES:
            y = x[x.ladder.isin(lads)] if len(x) else x
            y = prep(y) if len(y) else pd.DataFrame(columns=["ladder", "side", "time"]).astype({"time": "datetime64[ns]"})
            emit(dict(section="A", list=name, part=f"group {g}"), y, size=sname)

# ------------------------------------------------ B. rules on the main-line lists
core = pd.read_pickle(W / "m51/core_rows_lists.pkl")
all_ = pd.concat([core[n] for n in ML.METHODS], ignore_index=True)
k30 = pd.read_pickle(W / "m51/k30why_rows.pkl")
assert len(k30) == len(all_) and (k30.time.values == all_.time.values).all() and (k30.side.values == all_.side.values).all()
keep = (pd.to_datetime(all_.time) >= START) & (pd.to_datetime(all_.time) < END)
all_, k30 = all_[keep].reset_index(drop=True), k30[keep.values].reset_index(drop=True)
all_ = AM.columns(mk, all_)
all_["time"] = pd.to_datetime(all_.time)
check_close(all_)
B = []   # (rule id, reading, yes mask, applicable mask)
everyone = np.ones(len(all_), bool)


def add(rid, reading, yes, applicable=None):
    ap = everyone if applicable is None else np.asarray(applicable, bool)
    B.append((rid, reading, np.asarray(yes, bool) & ap, ap))


brk = all_.etype == "break"
for tag, m in (("3 signs", all_.signs == 3), ("2 signs", all_.signs == 2), ("<=1 sign", all_.signs <= 1)):
    add("K27", tag, m, brk)
for rid, _, _, readings in AM.build_rules():
    for name, f in readings:
        add(rid, "asmaterial: " + name, f(all_))
for rid, _, name, f in C.READINGS:
    add(rid, "core_rows: " + name, f(all_))
for col, tag in (("axis_a", "ground A (fib zone)"), ("axis_b", "ground B (pattern)"), ("axis_c", "ground C (flip line)")):
    add("K30", tag, all_[col] == 1)
add("K30", "grounds 2+", all_["axes"] >= 2)
add("K30", "grounds 3", all_["axes"] >= 3)
for k, (name, _) in enumerate(K.A_READINGS):
    add("K30-A", "k30why: " + name, k30[f"A{k}"].values.astype(bool))
for k, (name, _) in enumerate(K.C_READINGS):
    add("K30-C", "k30why: " + name, k30[f"C{k}"].values.astype(bool))
for col in ("A_own", "A_own05", "A_own1", "A_flip1", "fib_big", "fib_last", "flip"):
    add("K30-A" if col != "flip" else "K30-C", "k30why: " + col, k30[col].values.astype(bool))
for col, tag in (("last_depth", "last wave"), ("big_depth", "big wave")):
    v = all_[col]
    for name, m in (("<=50", v <= .5), ("50-61.8", (v > .5) & (v <= .618)), ("61.8-78.6", (v > .618) & (v <= .786)), (">78.6", v > .786)):
        add("K53 depth", f"{tag} {name}", m, v.notna())
ihs = (all_.pattern == "IHS") & all_.neck_tilt.notna()
tv = all_.neck_tilt.abs()
for name, m in (("<=0.25", tv <= .25), ("0.25-0.5", (tv > .25) & (tv <= .5)), ("0.5-1", (tv > .5) & (tv <= 1)), (">1", tv > 1)):
    add("neck tilt", name, m, ihs)
for c in (.1, .2, .3):
    add("shape size", f">={c:.0%} of pullback", all_.shape_ratio >= c, all_.shape_ratio.notna())
add("entry type", "break (vs return)", brk)
print("B rules", len(B), "rows", len(all_), flush=True)
for i, (rid, reading, yes, ap) in enumerate(B):
    for sname, lads in (("big", BIG), ("small", SMALL)):
        m = all_.ladder.isin(lads).values
        cols = ["ladder", "side", "time", "opp"]
        emit_rule(dict(section="B", list=rid, reading=reading), prep(all_.loc[m & yes, cols]), prep(all_.loc[m & ap & ~yes, cols]), sname)
    if i % 20 == 0:
        print("B", i, flush=True)

# ------------------------------------------------ C. zone first
V, E = pd.read_pickle(W / "m51/zonefirst.pkl")
pick = lambda d: d[(d.zone == "50-61.8") & (d.margin == 0) & (d.dead_on == "wave")]
V, E = pick(V).copy(), pick(E).copy()
V["time"] = pd.to_datetime(V.from_time)
V = V[(V.time >= START) & (V.time < END)]
E = before_end(E)
E = E[E.inzone == 1]
ZL = [(x, (x,)) for x in LADS if x != "H1>M5"] + [("big", BIG), ("small", SMALL)]
for wave in ("push", "turn", "swing"):
    for sname, lads in ZL:
        v = V[(V.wave == wave) & V.ladder.isin(lads)]
        e = E[(E.wave == wave) & E.ladder.isin(lads)]
        for part, x in (("visit only", v), ("zone+pattern", e), ("zone+pattern+gates", e[e.blocked == ""]),
                        ("zone+pattern+flip", e[e.flip == 1]), ("zone+pattern+flip+gates", e[(e.flip == 1) & (e.blocked == "")])):
            emit(dict(section="C", list=f"zone first ({wave})", part=part), prep(x), size=sname)
    print("C", wave, flush=True)

# ------------------------------------------------ D. reference entries


def rows_from(tf, long_, short_):
    F = FR[tf]
    out = []
    for side, m in (("long", long_), ("short", short_)):
        out.append(pd.DataFrame(dict(ladder=f"ref>{tf}", side=side, time=F.end[m & F.ok])))
    return pd.concat(out, ignore_index=True)


for tf in ("M15", "M5", "M1"):
    F = FR[tf]
    b = F.b
    h4_end = mk.bars("H4").end
    at4 = np.isin(F.end, h4_end)
    if at4.sum() < 1000:                               # H4 closes that fall on a gap: take the first bar after
        j = np.unique(np.searchsorted(F.end, h4_end))
        at4 = np.zeros(len(F.end), bool)
        at4[j[j < len(F.end)]] = True
    emit(dict(section="D", list="1 trend side only", part="vs unconditional"),
         prep(rows_from(tf, at4 & F.agree[0], at4 & F.agree[1])), unmatched=True, size=tf)
    h1 = state_at("H1", F.end)
    sma = pd.Series(b.c).rolling(20).mean().values
    tl, ts = b.l <= sma, b.h >= sma
    first = lambda t: t & ~np.r_[False, t[:-1]]
    emit(dict(section="D", list="2 pullback to 20-bar average (D+H4+H1)", part=""),
         prep(rows_from(tf, first(tl) & F.agree[0] & (h1 == 1), first(ts) & F.agree[1] & (h1 == -1))), size=tf)
    day = mk.bars("D")
    j = np.searchsorted(day.end, F.end, side="left") - 1      # prior completed NY day
    ph, pl = np.where(j >= 0, day.h[np.maximum(j, 0)], np.nan), np.where(j >= 0, day.l[np.maximum(j, 0)], np.nan)
    prev = np.r_[b.c[:1], b.c[:-1]]
    sig = []
    for si, m in enumerate(((b.c > ph) & (prev <= ph), (b.c < pl) & (prev >= pl))):
        m = m & F.agree[si] & F.ok
        k = np.flatnonzero(m)
        k = k[~pd.Series(NY_days(b.t[k])).duplicated().values]
        x = np.zeros(len(F.end), bool)
        x[k] = True
        sig.append(x)
    emit(dict(section="D", list="3 break of prior day high/low", part=""), prep(rows_from(tf, *sig)), size=tf)
    if tf == "M5":
        H = mk.bars("H1")
        hs = pd.Series(H.c).rolling(20).mean().values
        j = np.searchsorted(H.end, F.end, side="left") - 1     # 1h bars closed before this 5m bar closes
        a = np.where(j >= 0, hs[np.maximum(j, 0)], np.nan)
        sig = []
        for s, touch, body in ((1, b.l <= a, (b.c > b.o) & (b.c > prev) & (b.c > a)),
                               (-1, b.h >= a, (b.c < b.o) & (b.c < prev) & (b.c < a))):
            x, armed = np.zeros(len(F.end), bool), False
            for i in range(len(F.end)):
                armed |= bool(touch[i])
                if armed and body[i]:
                    x[i], armed = True, False
            sig.append(x & F.agree[0 if s > 0 else 1])
        emit(dict(section="D", list="4 back from 1h 20-bar average", part=""), prep(rows_from(tf, *sig)), size=tf)
    print("D", tf, flush=True)

out = pd.DataFrame(ROWS)
cols = ["section", "list", "reading", "part", "size", "measure", "entries", "per_week", "per_day", "per_week_y1", "per_week_y2",
        "n_y1", "n_y2", "n", "value", "baseline", "base_p05", "base_p95", "diff", "diff_y1", "diff_y2", "p", "p_week", "eligible", "verdict"]
out[cols].to_csv(OUT / "edge_rows.csv", index=False, encoding="utf-8-sig", float_format="%.5g")
print("done", len(out), "NDAY", NDAY, "NWEEK", NWEEK)
