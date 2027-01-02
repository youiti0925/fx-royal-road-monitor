"""5つ目の実験(PLAN.md の fifth experiment)。王道の本番の成績ではない。期間の外の値段は読んですぐ捨てる。
使い方: python more.py 作業用の置き場"""
import ctypes
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

import outcome as O
import run as R

sys.path.append(str(R.STUDY.parent / "deck_wave/code"))
import data as D  # noqa: E402  Market(m1=...) で使う(read_m1 は呼ばない)
import filters as F  # noqa: E402
import scan as S  # noqa: E402
import zonefirst as Z  # noqa: E402

PIP = O.PIP
SPLIT = pd.Timestamp("2022-08-06")
COSTS = (0.4, 1.0)
BUF = S.P["buf"]                       # 0.5 ATR(M164)
STOPM = (1.0, 1.5, 2.0)
TARGETS = ("10%", "20%", "33%", "0.3R", "0.5R")
TIMES = ("none", "48")
CELLS = [(m, t, x) for m in STOPM for t in TARGETS for x in TIMES]
BIG_W, SMALL_W = ("H4>M15", "H1>M15"), ("M15>M5", "M15>M1", "M5>M1")


def load_market():
    cols = ["DateTime"] + [a + b for a in ("Bid", "Ask") for b in ("Open", "High", "Low", "Close")]
    parts = []
    for year in (2022, 2023):                                   # ほかの年は開かない
        d = pd.read_csv(R.DATA / f"USDJPY_m1_{year}.csv.gz", usecols=cols)
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.t < O.END])
    m = pd.concat(parts).sort_values("t").reset_index(drop=True)
    O.check_bars(m.t.values)
    m1 = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))
    mk = D.Market(m1=m1[["t", "o", "h", "l", "c", "ac"]])
    return mk, m


class Sim:
    def __init__(self, mk, m, work):
        so = Path(work) / "sim.so"
        subprocess.run(["gcc", "-O3", "-shared", "-fPIC", "-o", str(so), str(Path(__file__).with_name("sim.c"))], check=True)
        self.f = ctypes.CDLL(str(so)).first_exit
        arr = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
        self.f.argtypes = [arr, arr, arr, ctypes.c_long, ctypes.c_long, ctypes.c_double, ctypes.c_double,
                           ctypes.POINTER(ctypes.c_long), ctypes.POINTER(ctypes.c_double)]
        self.t = m.t.values.astype("datetime64[ns]")
        self.n = len(m)
        bid = {k: m["Bid" + k].values.astype(float) for k in ("Open", "High", "Low", "Close")}
        ask = {k: m["Ask" + k].values.astype(float) for k in ("Open", "High", "Low", "Close")}
        self.spread_close, self.side = {}, {}
        c = np.ascontiguousarray
        for cost in COSTS:
            a = {k: bid[k] + np.maximum(ask[k] - bid[k], cost * PIP) for k in bid}
            self.spread_close[cost] = a["Close"] - bid["Close"]
            # 買いは bid で出る。売りは ask で出る(上下を逆にする)
            self.side[cost, 1] = (c(bid["Open"]), c(bid["High"]), c(bid["Low"]))
            self.side[cost, -1] = (c(-a["Open"]), c(-a["Low"]), c(-a["High"]))
        self.bars = {tf: mk.bars(tf) for tf in ("M15", "M5", "M1")}
        for b in self.bars.values():
            b.end = b.end.astype("datetime64[ns]")
        self.iend = {tf: np.searchsorted(self.t, b.end) for tf, b in self.bars.items()}

    def trades(self, tf, e, s, dstop, dtarget, cost):
        """入り(入る足 e, 向き s, 損切り幅, 利確幅)の配列 → pips[件, 30]。open は nan。"""
        b, iend = self.bars[tf], self.iend[tf]
        out = np.full((len(e), len(CELLS)), np.nan)
        at, px = ctypes.c_long(), ctypes.c_double()
        nb = len(b.end)
        for r in range(len(e)):
            k, sg, ds, dt = int(e[r]), int(s[r]), float(dstop[r]), float(dtarget[r])
            i = int(iend[k])
            bidc = b.c[k]
            sp = self.spread_close[cost][i - 1]
            entry = bidc + sp if sg > 0 else bidc
            o, h, l = self.side[cost, sg]
            cut, tpx = None, np.nan
            if k + 48 < nb:
                cut = int(iend[k + 48])
                q = b.c[k + 48]
                tpx = q if sg > 0 else q + self.spread_close[cost][cut - 1]
            j = 0
            for m in STOPM:
                stop = round(bidc - sg * m * ds, 6)
                for tn in TARGETS:
                    dist = float(tn[:-1]) * m * ds if tn.endswith("R") else float(tn[:-1]) / 100 * dt
                    target = round(bidc + sg * dist, 6)
                    self.f(o, h, l, self.n, i, sg * stop, sg * target, ctypes.byref(at), ctypes.byref(px))
                    a, p = at.value, sg * px.value
                    none = sg * (p - entry) / PIP if a >= 0 else np.nan
                    out[r, j] = none
                    out[r, j + 1] = none if (cut is None or (0 <= a < cut)) else sg * (tpx - entry) / PIP
                    j += 2
        return out


# ---------------------------------------------------------------- 入り

def zone_entries(mk):
    """E1(2つの損切り)と E2。start/end は訪問の重なりを見るため。"""
    rows = []
    for lad in Z.LADDERS:
        htf, ltf = lad.split(">")
        for s in (1, -1):
            sh = S.Shapes(mk, htf, ltf, s, dict(S.P), F.News(mk.pair))
            L = sh.L
            ok = Z.direction_ok(sh)
            cont = np.r_[False, (L.c[1:] > L.c[:-1]) & (L.c[1:] > L.o[1:])]
            for wave in Z.WAVES:
                w = Z.waves(sh, wave)
                vs, _ = Z.visits(sh, w, ok, "50-61.8", 0.0, "wave")
                for v in vs:
                    u = v["touch"]
                    after = np.arange(u + 1, v["stop"])
                    hit = after[cont[after] & ok[after] & (w["top"][after] == v["top"])]
                    for kind, t in (("E1", u), ("E2", int(hit[0]) if len(hit) else -1)):
                        if t < 0 or not L.a[t] > 0:
                            continue
                        a, z, entry = w["start"][t], w["end"][t], L.c[t]
                        for stopread, level in (("s786", z - Z.DEAD * (z - a)), ("sstart", a)):
                            stop = level - BUF * L.a[t]
                            if not (entry > stop and z > entry):
                                continue
                            rows.append(dict(kind=kind, wave=wave, stopread=stopread, ladder=lad, tf=ltf, s=s, e=t,
                                             dstop=entry - stop, dtarget=z - entry, start=v["from_time"],
                                             end=v["to_time"]))
    d = pd.DataFrame(rows)
    d["time"] = [mk.bars(tf).end[e] for tf, e in zip(d.tf, d.e)]
    return d


def ma_entries(mk):
    rows = []
    for tf in ("M15", "M5", "M1"):
        B = mk.bars(tf)
        for s in (1, -1):
            L = D.mirror(B, s)
            sma = pd.Series(L.c).rolling(20).mean().values
            ok = np.ones(len(L.c), bool)
            for h in ("D", "H4", "H1"):
                b = mk.bars(h)
                n = np.searchsorted(b.end.astype("datetime64[ns]"), L.end.astype("datetime64[ns]"), side="right") - 1
                ok &= (n >= 0) & (mk.state(h, S.P["kd"])[0][np.clip(n, 0, None)] * s == 1)
            with np.errstate(invalid="ignore"):
                below, above = L.c < sma, L.c > sma
            peak, low, first = np.nan, np.inf, -1
            for t in range(len(L.c)):
                if below[t]:
                    if first < 0:
                        first, low = t, np.inf
                    low = min(low, L.l[t])
                elif above[t]:
                    if first >= 0:
                        low = min(low, L.l[t])
                        stop, entry = low - BUF * L.a[t], L.c[t]
                        if ok[t] and entry > stop and peak > entry:
                            rows.append(dict(kind="E4", wave="-", stopread="pullback", ladder=tf, tf=tf, s=s, e=t,
                                             dstop=entry - stop, dtarget=peak - entry, start=L.end[first],
                                             end=L.end[t]))
                        first, peak = -1, L.h[t]
                    else:
                        peak = L.h[t] if peak != peak else max(peak, L.h[t])
                elif first >= 0:
                    low = min(low, L.l[t])
    d = pd.DataFrame(rows)
    d["time"] = [mk.bars(tf).end[e] for tf, e in zip(d.tf, d.e)]
    return d


def list_entries(mk):
    t = pd.read_csv(R.T / "trades.csv", encoding="utf-8-sig", parse_dates=["time", "opp"])
    t = t[t.source == "元の一覧(反転の型+抜けた線)"].copy()
    t["tf"] = t.ladder.str.split(">").str[1]
    t["s"] = np.where(t.side == "long", 1, -1)
    e = []
    for r in t.itertuples():
        b = mk.bars(r.tf)
        k = int(np.searchsorted(b.end.astype("datetime64[ns]"), np.datetime64(r.time, "ns")))
        assert b.end[k] == np.datetime64(r.time) and abs(b.c[k] - r.entry) < 1e-6
        e.append(k)
    t["e"] = e
    t["dstop"], t["dtarget"] = t.s * (t.entry - t.stop), t.s * (t.target - t.entry)
    t["kind"], t["wave"], t["stopread"] = "E3", "-", "list"
    return t[["kind", "wave", "stopread", "ladder", "tf", "s", "e", "dstop", "dtarget", "time", "opp"]]


def once(d, opp=False):
    """同じ機会は最初の1件。"""
    d = d.sort_values(["time", "ladder"], kind="stable")
    if opp:
        return d.drop_duplicates(["s", "opp"])
    keep, last = [], {}
    for i, s, t, a, b in zip(d.index, d.s, d.time, d.start, d.end):
        if s not in last or a > last[s]:
            keep.append(i)
            last[s] = b
        else:
            last[s] = max(last[s], b)
    return d.loc[keep]


def rows_of(mk):
    """(行の名前の dict, 大小, 取引)。"""
    z = zone_entries(mk)
    z = z[(z.time >= O.START) & (z.time < O.END)].reset_index(drop=True)
    for (kind, wave, stopread), x in z.groupby(["kind", "wave", "stopread"]):
        for size, lads in (("big", BIG_W), ("small", SMALL_W)):
            y = x[x.ladder.isin(lads)]
            for lad in lads:
                yield dict(entry=kind, wave=wave, stop_reading=stopread, ladder=lad), size, once(y[y.ladder == lad])
            yield dict(entry=kind, wave=wave, stop_reading=stopread, ladder=size + "_group"), size, once(y)
    t = list_entries(mk)
    for size, lads in (("big", R.BIG), ("small", R.SMALL)):
        y = t[t.ladder.isin(lads)]
        for lad in lads:
            yield dict(entry="E3", wave="-", stop_reading="list", ladder=lad), size, once(y[y.ladder == lad], True)
        yield dict(entry="E3", wave="-", stop_reading="list", ladder=size + "_group"), size, once(y, True)
    m = ma_entries(mk)
    m = m[(m.time >= O.START) & (m.time < O.END)].reset_index(drop=True)
    for lad, size, tfs in (("M15", "big", ("M15",)), ("M5", "small", ("M5",)), ("M1", "small", ("M1",)),
                           ("small_group", "small", ("M5", "M1"))):
        yield dict(entry="E4", wave="-", stop_reading="pullback", ladder=lad), size, once(m[m.tf.isin(tfs)])


# ---------------------------------------------------------------- 数える

def stats(v, half1):
    """v: pips[件](時刻順)。"""
    done = np.isfinite(v)
    y = v[done]
    n, w = len(y), int((y > 0).sum())
    lo, hi = O.wilson(w, n)
    aw = y[y > 0].mean() if w else np.nan
    al = -y[y <= 0].mean() if n - w else np.nan
    run = best = 0
    for x in y > 0:
        run = 0 if x else run + 1
        best = max(best, run)
    r = dict(n=n, open=int((~done).sum()), wins=w, win_rate=w / n if n else np.nan, ci95_low=lo, ci95_high=hi,
             breakeven=al / (aw + al) if w and n - w else np.nan, total_pips=y.sum(),
             worst_loss_pips=min(0.0, y.min()) if n else np.nan, longest_losing_run=best,
             total_without_best3=np.sort(y)[:-3].sum())
    for name, mask in (("h1", half1), ("h2", ~half1)):
        x = v[done & mask]
        r.update({f"{name}_n": len(x), f"{name}_win_rate": (x > 0).mean() if len(x) else np.nan,
                  f"{name}_total_pips": x.sum()})
    return r


def flags(g, half1):
    """g: {cost: pips[件,30]} → 印 A[30]。"""
    A = np.ones(len(CELLS), bool)
    for g_ in g.values():
        done = np.isfinite(g_)
        for mask in (half1, ~half1):
            d = done[mask]
            y = np.where(d, g_[mask], 0.0)
            n = d.sum(0)
            A &= (n >= 10) & ((y > 0).sum(0) >= 0.8 * n - 1e-9) & (y.sum(0) > 0)
    return A


def neighbours(j):
    m, t, x = CELLS[j]
    out = [(STOPM[q], t, x) for q in (STOPM.index(m) - 1, STOPM.index(m) + 1) if 0 <= q < 3]
    fam = TARGETS[:3] if t in TARGETS[:3] else TARGETS[3:]
    out += [(m, fam[q], x) for q in (fam.index(t) - 1, fam.index(t) + 1) if 0 <= q < len(fam)]
    out.append((m, t, "48" if x == "none" else "none"))
    return [CELLS.index(c) for c in out]


class Pools:
    def __init__(self, mk, sim):
        self.p = {}
        for tf, b in sim.bars.items():
            end = pd.DatetimeIndex(b.end)
            inside = np.asarray((end >= O.START) & (end < O.END)) & np.isfinite(b.a)
            for s in (1, -1):
                ok = inside.copy()
                for h in ("D", "H4"):
                    H = mk.bars(h)
                    n = np.searchsorted(H.end.astype("datetime64[ns]"), b.end, side="right") - 1
                    ok &= (n >= 0) & (mk.state(h, S.P["kd"])[0][np.clip(n, 0, None)] * s == 1)
                half = np.asarray(end < SPLIT)
                for h1 in (True, False):
                    self.p[tf, s, h1, -1] = np.flatnonzero(ok & (half == h1))
                    for hour in range(24):
                        self.p[tf, s, h1, hour] = np.flatnonzero(ok & (half == h1) & (end.hour == hour))

    def draw(self, x, rng):
        e = np.empty(len(x), int)
        keys = list(zip(x.tf, x.s, x.time < SPLIT, x.time.dt.hour))
        for r, (tf, s, h1, hour) in enumerate(keys):
            pool = self.p[tf, s, h1, hour]
            if not len(pool):
                pool = self.p[tf, s, h1, -1]
            if not len(pool):
                raise ValueError(f"no random pool {tf} {s} {h1}")
            e[r] = pool[rng.integers(len(pool))]
        return e


def pips_of(sim, x, cost, e=None):
    e = x.e.values if e is None else e
    out = np.full((len(x), len(CELLS)), np.nan)
    for tf in x.tf.unique():
        m = (x.tf == tf).values
        out[m] = sim.trades(tf, e[m], x.s.values[m], x.dstop.values[m], x.dtarget.values[m], cost)
    return out


def main(work, part, parts):
    mk, raw = load_market()
    sim = Sim(mk, raw, work)
    pools = Pools(mk, sim)
    days = pd.Series(sim.t[sim.t >= np.datetime64(O.START)])
    days = (days + pd.Timedelta("2h")).dt.normalize()
    tdays = days[days.dt.weekday < 5].nunique()
    weeks = (O.END - O.START).days / 7
    grid = []
    for idx, (name, size, x) in enumerate(rows_of(mk)):
        if idx % parts != part or not len(x):
            continue
        x = x.sort_values("time", kind="stable").reset_index(drop=True)
        half1 = (x.time < SPLIT).values
        real = {c: pips_of(sim, x, c) for c in COSTS}
        A = flags(real, half1)
        reps = 200 if len(x) <= 1000 else 50
        rng = np.random.default_rng([5, idx])
        tot = {c: np.zeros((reps, len(CELLS))) for c in COSTS}
        win = {c: np.zeros((reps, len(CELLS))) for c in COSTS}
        rA = np.zeros((reps, len(CELLS)), bool)
        for k in range(reps):
            e = pools.draw(x, rng)
            g = {c: pips_of(sim, x, c, e) for c in COSTS}
            rA[k] = flags(g, half1)
            for c in COSTS:
                done = np.isfinite(g[c])
                y = np.where(done, g[c], 0)
                tot[c][k] = y.sum(0)
                win[c][k] = (y > 0).sum(0) / np.maximum(done.sum(0), 1)
        for j, (m, t, tx) in enumerate(CELLS):
            for c in COSTS:
                st = stats(real[c][:, j], half1)
                grid.append(dict(
                    name, size=size, idx=idx, entries=len(x), per_week=len(x) / weeks, per_day=len(x) / tdays,
                    target_per="1/week (M202)" if size == "big" else "several/day (M200)",
                    stop_mult=m, target=t, time_stop=tx, cost=c, **st, flag_A=bool(A[j]),
                    neighbours=len(neighbours(j)), neighbours_A=int(A[neighbours(j)].sum()), row_A_cells=int(A.sum()),
                    rand_win_rate=win[c][:, j].mean(), rand_total_pips=tot[c][:, j].mean(),
                    rand_p_win_ge=(win[c][:, j] >= st["win_rate"] - 1e-12).mean(),
                    rand_p_total_ge=(tot[c][:, j] >= st["total_pips"] - 1e-9).mean(),
                    rand_flag_share=rA[:, j].mean(), rand_row_A_mean=rA.sum(1).mean(),
                    rand_row_A_p=(rA.sum(1) >= A.sum()).mean() if A.sum() else 1.0, rand_reps=reps))
        print(idx, name, len(x), "A", int(A.sum()), flush=True)
    pd.DataFrame(grid).to_pickle(Path(work) / f"grid{part}.pkl")


def merge(work):
    g = pd.concat([pd.read_pickle(Path(work) / f"grid{p}.pkl") for p in (0, 1)])
    g = g.sort_values(["idx", "stop_mult", "target", "time_stop", "cost"], kind="stable").drop(columns="idx").round(3)
    g.to_csv(R.T / "more_entries_grid.csv", index=False, encoding="utf-8-sig")
    key = ["entry", "wave", "stop_reading", "ladder"]
    best = []
    for _, x in g.groupby(key, sort=False):
        cell = ["stop_mult", "target", "time_stop"]
        a = x.groupby(cell, sort=False).agg(A=("flag_A", "first"), nb=("neighbours_A", "first"),
                                            worst=("total_pips", "min"), wr=("win_rate", "min"),
                                            h1=("h1_total_pips", "min"), h2=("h2_total_pips", "min"),
                                            a1=("h1_win_rate", "min"), a2=("h2_win_rate", "min"))
        a["pos"] = (a[["h1", "h2"]].min(axis=1) > 0)
        a["minwr"] = a[["a1", "a2"]].min(axis=1)
        a["pos80"] = a.pos & (a.wr >= 0.8)
        # A → 全体80%以上で半分ごとプラス → 半分ごとプラス → どれでも、の順。同じ段は隣の A、次に悪い方の勝率
        pick = a.sort_values(["A", "pos80", "pos", "nb", "minwr", "worst"], ascending=False, kind="stable").index[0]
        best.append(x[(x.stop_mult == pick[0]) & (x.target == pick[1]) & (x.time_stop == pick[2])])
    b = pd.concat(best)
    b.to_csv(R.T / "more_entries_best.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 300)
    print(b[b.cost == 0.4][key + ["entries", "per_week", "per_day", "stop_mult", "target", "time_stop", "win_rate",
                                  "total_pips", "flag_A", "row_A_cells", "rand_win_rate", "rand_total_pips",
                                  "rand_p_total_ge"]].to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1] == "merge":
        merge(sys.argv[2])
    else:
        main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
