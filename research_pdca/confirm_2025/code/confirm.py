"""python -B confirm.py dev|confirm   (rules: ../PREREG.md). Experiment. study_gate.py not passed.
dev     = 2022-02-11..2024-01-31 through the same wrapper; must reproduce the published numbers.
confirm = entries from 2025-07-01 UTC to the last bar. Run once.
No source file of the earlier studies is edited: the few date literals are replaced in memory (load())."""
import sys, types, gzip, io, inspect, textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
for p in ("zone_year2/check", "exit_chart/code", "clean_v2/code", "big_trend/code", "entry2/code", "direction_fix/code"):
    sys.path.append(str(RP / p))
import numpy as np, pandas as pd
import own
from own import PIP

MODE = sys.argv[1]
assert MODE in ("dev", "confirm")
MONTH, DRAWS = 365.25 / 12, 1000
YEARFILES = (2022, 2023, 2024) if MODE == "dev" else (2022, 2023, 2024, 2025, 2026)


def load_m1():
    """own.load() with the year list and the cut as parameters."""
    cut = pd.Timestamp("2024-02-01") if MODE == "dev" else None
    parts = []
    for y in YEARFILES:
        buf = io.StringIO()
        with gzip.open(own.ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            buf.write(f.readline())
            for line in f:
                if cut is not None and (int(line[6:10]), int(line[:2])) >= (cut.year, cut.month):
                    break
                buf.write(line)
        buf.seek(0)
        parts.append(pd.read_csv(buf))
    m = pd.concat(parts)
    m["t"] = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    return m.sort_values("t").reset_index(drop=True)


M1 = load_m1()
own.load = lambda: M1.copy()
if MODE == "confirm":
    assert not M1.t.duplicated().any()
    own.CUT = (M1.t.iloc[-1] + pd.Timedelta("1min")).ceil("D")
    own.YEARS = {1: (pd.Timestamp("2025-07-01"), own.CUT)}
YEARS, CUT = own.YEARS, own.CUT


def load(name, path, reps):
    """import a module with literal lines replaced (in memory only)."""
    src = (RP / path).read_text()
    for old, new in reps:
        assert src.count(old) == 1, (name, old)
        src = src.replace(old, new)
    m = types.ModuleType(name); m.__file__ = str(RP / path); sys.modules[name] = m
    exec(compile(src, m.__file__, "exec"), m.__dict__)
    return m


load("run", "exit_chart/code/run.py", [('assert D.m.t.max() < pd.Timestamp("2024-02-01")', 'assert D.m.t.max() < own.CUT')])
import v2
T = load("trend", "big_trend/code/trend.py", [
    ('START, CUT = own.YEARS[1][0], pd.Timestamp("2024-02-01")', 'START, CUT = own.YEARS[1][0], own.CUT'),
    ('assert t.max() < np.datetime64("2024-02-01")', 'assert t.max() < np.datetime64(own.CUT)'),
    ('PERIODS = {"y1": own.YEARS[1], "y2": own.YEARS[2]}', 'PERIODS = {}')])
C_ = load("common", "direction_fix/code/common.py", [
    ('assert W.D.t.max() < np.datetime64("2024-02-01")', 'assert W.D.t.max() < np.datetime64(own.CUT)')])
E2 = C_.E2


def patched(fn, reps, ns):
    src = textwrap.dedent(inspect.getsource(fn))
    for old, new in reps:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    env = dict(ns); exec(src, env)
    return env[fn.__name__]


# only the registered exits are computed: no X0 (and no X1 for B)
exits = patched(v2.World.exits, [("def put(name, stop, tg):\n", "def put(name, stop, tg):\n            if name not in self.want: return\n"),
                                 ('if C > x["L"]:', 'if False:')], v2.__dict__)
# entry2.evaluate with the chart reading only (same pool, same draws); also hand back the drawn minutes
evaluate = patched(E2.evaluate, [
    ('("own", "20", "40", "chart", "4h_b", "4h_w", "24h_b", "24h_w", "72h_b", "72h_w")', '("chart",)'),
    ('pips_own=res["own"][0], pips20=res["20"][0], pips40=res["40"][0], ', ''),
    ("return d, res", 'res["R_i"] = R_i\n    return d, res')], E2.__dict__)


def maxdd(p):
    c = np.r_[0, np.cumsum(p)]
    return float((np.maximum.accumulate(c) - c).max())


def quarter(times):
    return pd.DatetimeIndex(times).to_period("Q").astype(str)


def shape(label, Wf, want, Wk):
    Wf.want = want; Wf.exits = types.MethodType(exits, Wf); Wf.cache_exit = {}
    E, Tr = Wf.trades(v2.V2)
    S = {s: E2.Side(Wf, s) if label.startswith("A") else C_.Side(Wf, s) for s in (1, -1)}
    # G frame exactly as entry2.candidates builds it (no other candidate is computed)
    d = pd.DataFrame([dict(s=r.s, u=r.u, inval=float(r.bar["a"]), ext=float(r.bar["z"]), frame=r.htf, level=np.nan)
                      for r in Wf.entries(v2.V2).itertuples()])
    d["time"] = S[1].M["end"][d.u.values]; d["year"] = 0
    for y, (a, b) in YEARS.items():
        d.loc[(d.time >= a) & (d.time < b), "year"] = y
    d = d[d.year > 0].drop_duplicates(["s", "u"]).sort_values(["time", "s"]).reset_index(drop=True)
    d, res = evaluate(Wf, S, Wk, "G", d, np.random.default_rng(3))
    R_i = res["R_i"]
    rand = {}
    can = d.pips.notna().values
    rand["X2"] = res["chart"][1]
    if "X1" in want:
        # X1 on the same random bars: own stop distance, near and far target distances of the real trade
        bars = {(v["s"], v["htf"], x["u"]): (v, x) for v in Wf.visits(v2.V2) for x in v["bars"]}
        R1 = np.full((len(d), DRAWS), np.nan)
        real1 = Tr[Tr.exit == "X1"].set_index(["s", "u"]).pips
        for n, r in enumerate(d.itertuples()):
            if (r.s, r.u) not in real1.index: continue
            v, x = bars[r.s, r.frame, r.u]
            p = Wf.X.places(v, x)
            px = r.s * r.fill; st = r.s * r.stop
            tg = [p["q2"], p["z"]] if p["q2"] < p["z"] else [p["z"]]
            i = np.full(1, r.i); ri = R_i[n]
            def val(ix):
                f = Wk.S[r.s]["fill"][ix]
                return np.mean([Wk.walk(r.s, ix, f - (px - st), f + (q - px))[0] for q in tg], axis=0)
            assert abs(val(i)[0] - real1.loc[(r.s, r.u)]) < 1e-6, ("X1 walker", r.time)
            R1[n] = val(ri)
        rand["X1"] = R1
    return d, E, Tr, rand


def early(Wf, E, exit_name):
    """reference only: random early bar after the touch (part23.strict, rng 1), values from World.exits."""
    rng = np.random.default_rng(1)
    out = {}
    for y in YEARS:
        V = []
        for r in E[E.year == y].itertuples():
            v = r.vis
            bars = [x for x in v["bars"][1:] if x["ok"] and x["time"] < np.datetime64(YEARS[y][1])
                    and Wf.valid(v, x, v2.V2) and Wf.X.minute(x["time"]) < Wf.X.N]
            res = np.array([Wf.exits(v, x, True).get(exit_name, {}).get("pips", np.nan) for x in bars])
            up = np.array([x["up"] for x in bars])
            assert bars[int(up.argmax())]["u"] == r.u
            V.append((up, res))
        rate = np.concatenate([u for u, _ in V]).mean()
        picks = []
        for up, res in V:
            hit = rng.random((1000, len(up))) < rate
            picks.append(np.where(hit.any(1), hit.argmax(1), -1))
        real = np.array([res[up.argmax()] for up, res in V])
        A = np.stack([np.where(k >= 0, res[np.clip(k, 0, None)], np.nan) for k, (up, res) in zip(picks, V)])
        tot = np.nansum(A, 0)
        out[y] = dict(real=float(np.nansum(real)), early=float(tot.mean()), p=float((tot >= np.nansum(real) - 1e-9).mean()))
    return out


def r6():
    end, st = T.states()["R6"]
    ch = T.changes(end, st); segs = T.segments(ch)
    V = np.array([T.seg_value(s) for s in segs])
    return end, st, ch, segs, V


def main():
    Wk = E2.Walker(T.W)
    A = v2.World(); B = C_.World("F1")
    shapes = [("A", A, ("X2", "X1")), ("B", B, ("X2",))]
    out = {lab: shape(lab, W, want, Wk) for lab, W, want in shapes}
    end, st, ch, segs, V = r6()
    if MODE == "dev":
        for lab, e, n, pips in (("A", "X2", (52, 70), (1149, 920)), ("A", "X1", (52, 70), (963, 593)), ("B", "X2", (73, 99), (1097, 1278))):
            t = out[lab][2]; t = t[t.exit == e]
            got_n = tuple(int((t.year == y).sum()) for y in (1, 2)); got = tuple(round(t[t.year == y].pips.sum()) for y in (1, 2))
            print("REPRO", lab, e, got_n, got)
            assert got_n == n and got == pips
        d = out["B"][0]
        got = tuple(round(d[d.year == y].pips.sum()) for y in (1, 2)); print("REPRO B entry2.evaluate chart", got); assert got == (1097, 1278)
        got = tuple(T.measure(segs, V, *YEARS[y])["pips"] for y in (1, 2)); print("REPRO C R6", got); assert got == (3626, 1496)
        for lab, W, filt in (("A", A, "F0"), ("B", B, "F1")):
            ref = pd.read_csv(RP / "direction_fix/tables/strict_G.csv").query("filter==@filt and reading=='chart'").set_index("year")
            e = early(W, out[lab][1], "X2")
            for y in (1, 2):
                print("REPRO early", lab, y, round(e[y]["early"]), int(ref.early_pips[y]), round(e[y]["p"], 3), ref.p_pips[y])
                assert abs(round(e[y]["early"]) - ref.early_pips[y]) <= 1 and abs(e[y]["p"] - ref.p_pips[y]) < 0.0015
        print("dev reproduction OK")
        return

    a, b = YEARS[1]
    weeks, months = (b - a).days / 7, (b - a).days / MONTH
    print("period", a, b, "last bar", M1.t.iloc[-1], "weeks", round(weeks, 2), "months", round(months, 2))
    summ, qrows = [], []

    def base(label, n, p, p_order_dd, times, side, pnl):
        q = pd.Series(pnl).groupby(np.asarray(quarter(times))).agg(["size", "sum"])
        for k, r in q.iterrows():
            qrows.append(dict(shape=label, quarter=k, n=int(r["size"]), pips=round(r["sum"])))
        return dict(shape=label, n=n, per_week=round(n / weeks, 2), win_pct=round(100 * float((pnl > 0).mean()), 1),
                    pips=round(p), per_month=round(p / months), pct_of_1100=round(100 * p / months / 1100, 1),
                    worst=round(float(pnl.min())), maxdd=round(p_order_dd),
                    wo_best5=round(float(np.sort(pnl)[:-5].sum())),
                    long_n=int((side > 0).sum()), long_pips=round(float(pnl[side > 0].sum())),
                    short_n=int((side < 0).sum()), short_pips=round(float(pnl[side < 0].sum())))

    for lab, W, want in shapes:
        d, E, Tr, rand = out[lab]
        for ex in want:
            t = Tr[Tr.exit == ex].sort_values("k", kind="stable")
            pnl = t.pips.values
            keys = set(zip(t.s, t.u))
            sel = np.array([(r.s, r.u) in keys for r in d.itertuples()])
            assert sel.sum() == len(t)
            R = rand[ex][sel]; assert not np.isnan(R).any()
            tot = R.sum(0)
            row = base(f"{lab} {ex}", len(t), pnl.sum(), maxdd(pnl), t.time.values, t.s.values, pnl)
            er = early(W, E, ex)[1]
            row.update(entries=len(d), open_at_end=int((t.k == Wk.N - 1).sum()), rand_mean=round(float(tot.mean())),
                       rand_p95=round(float(np.quantile(tot, .95))), p=round(float((tot >= pnl.sum() - 1e-9).mean()), 3),
                       early_mean=round(er["early"]), early_p=round(er["p"], 3))
            row["verdict"] = "PASS" if pnl.sum() > 0 and pnl.sum() > tot.mean() and row["p"] <= .10 else "FAIL"
            summ.append(row)
            t.drop(columns="k").round(3).to_csv(HERE / f"tables/trades_{lab}_{ex}.csv", index=False)
    # C
    m = T.measure(segs, V, a, b)
    pnl = np.array([s[0] * (s[4] - s[2]) / PIP - T.COST for s in segs])
    side = np.array([s[0] for s in segs]); times = T.t[[s[1] for s in segs]]
    assert abs(pnl.sum() - m["pips"]) < 3, (pnl.sum(), m["pips"])
    real = V.sum(0)[T.bounds(a, b)[1] - 1]
    ctl = T.controls(end, ch, a, b, real, np.random.default_rng(1))
    row = base("C R6", len(segs), m["pips"], m["maxdd"], times, side, pnl)
    row.update(entries=len(segs), open_at_end=int(sum(s[3] >= T.N for s in segs)), rand_mean=ctl["rand_mean"], rand_p95=ctl["rand_p95"],
               p=ctl["p"], shift_mean=ctl["shift_mean"], shift_p=ctl["shift_p"], flips=len(ch) - 1)
    row["verdict"] = "PASS" if m["pips"] > 0 and m["pips"] > ctl["rand_mean"] and ctl["p"] <= .10 and ctl["shift_p"] <= .10 else "FAIL"
    summ.append(row)
    pd.DataFrame([dict(side=s[0], entry=pd.Timestamp(T.t[s[1]]), entry_px=s[2], exit=pd.Timestamp(T.t[min(s[3], T.N - 1)]), exit_px=s[4],
                       pips=round(p, 1), open_at_end=s[3] >= T.N) for s, p in zip(segs, pnl)]).to_csv(HERE / "tables/holdings_C.csv", index=False)
    # C quarters: marked to market, as in big_trend
    qrows[:] = [r for r in qrows if r["shape"] != "C R6"]
    for q in pd.period_range(pd.Period(a, "Q"), pd.Period(b - pd.Timedelta("1D"), "Q"), freq="Q"):
        x, y = max(a, q.start_time), min(b, (q + 1).start_time)
        qrows.append(dict(shape="C R6", quarter=str(q), n=sum(1 for s in segs if x <= pd.Timestamp(T.t[s[1]]) < y),
                          pips=T.measure(segs, V, x, y)["pips"]))
    s = pd.DataFrame(summ); s.to_csv(HERE / "tables/summary.csv", index=False)
    q = pd.DataFrame(qrows); q.to_csv(HERE / "tables/quarters.csv", index=False)
    print(s.T.to_string()); print(q.pivot(index="shape", columns="quarter", values="pips").to_string())
    print(q.pivot(index="shape", columns="quarter", values="n").to_string())


if __name__ == "__main__":
    main()
