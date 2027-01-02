"""python -B confirm.py dry        warm-up only (data stops 2025-07-01): plumbing, counts only, writes nothing.
python -B confirm.py scenes     facts only for the confirmation period (no outcome).
python -B confirm.py run        the ONE outcome run (refuses a second one).
python -B confirm.py baseline   random-entry p (run.baseline, unchanged).
python -B confirm.py check      cut-off check of 20 random E2+X3 trades.
Rule: ../../small_final/CONFIRM_E2_PREREG.md. 実験 / EXPERIMENT; study_gate NOT passed. Observation only.
run.py and broad.py are imported unchanged; only loader, period limits, assert, year label and hole list differ."""
import sys, gzip
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "scripts")]
import conditions_gate                                   # noqa: E402
BANNER = conditions_gate.require(HERE)                   # first
sys.path[:0] = [str(ROOT / "research_pdca/small_final/code"), str(ROOT / "research_pdca/broad_scenes/code")]
import run, broad                                        # noqa: E402
from run import gen, np, pd                              # noqa: E402

MODE = sys.argv[1]
TAB = HERE / "tables"
WARM, START = pd.Timestamp("2025-01-01"), pd.Timestamp("2025-07-01")
END = START if MODE == "dry" else pd.Timestamp("2026-12-19")
HEAD = f"# {BANNER}\n# 実験(王道の検証ではない)。study_gate 不合格のまま(通していない)。観測専用 / 売買未使用。確かめ期間 2025-07-01..2026-12-18、1回だけ。\n"


def load_m1():
    parts = []
    for y in (2025, 2026):
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            parts.append(pd.read_csv(f))
    m = pd.concat(parts)
    m["t"] = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    m = m[(m.t >= WARM) & (m.t < END)]
    return m.sort_values("t").reset_index(drop=True)


gen.load_m1, gen.T0, gen.TEND = load_m1, WARM, END


class _NoLimit:
    """run.Market.__init__ asserts data < 2024-02-01; its only use of pd.Timestamp is that limit."""
    def __getattr__(self, k): return getattr(pd, k)
    def Timestamp(self, *_): return pd.Timestamp.max


def market():
    run.pd = _NoLimit()
    try: return run.Market()
    finally: run.pd = pd


def holes(m1):
    """gaps > 60 min that are not the normal weekend."""
    t = m1.t; d = t.diff(); out = []
    for i in np.flatnonzero((d > pd.Timedelta("60min")).values):
        a, b = t.iat[i - 1], t.iat[i]
        if a.dayofweek == 4 and a.hour >= 20 and b.dayofweek == 6 and b - a < pd.Timedelta("52h"): continue
        out.append((a + pd.Timedelta("1min"), b))
    return out


_window = run.window


def window_all_holes(M, T):
    """run.window (unchanged) applied once per hole."""
    w = None
    for h in HOLES:
        run.HOLE = h; w = _window(M, T)
        if w is None: return None
    return w


def build_scenes(m1):
    broad.CAL = gen.calendar()[["utc", "Event"]]; broad.YL = gen.yields(); broad.CAL_END = broad.CAL.utc.max()
    X, fun, sc = broad.build(m1, m1.t.iloc[-1] + pd.Timedelta("1min"), "SMALL")
    C = broad.Ctx(X, "SMALL")
    first = START if MODE != "dry" else WARM
    ttf = X["M15"].end
    rows = [dict(broad.facts(C, s), scan_no=k) for k, s in enumerate(sc) if pd.Timestamp(ttf.iloc[s["i"]]) >= first]
    return pd.DataFrame(rows), X, sc


def as_read(df):
    import io
    return pd.read_csv(io.StringIO(df.to_csv(index=False)), dtype=str, keep_default_na=False)


def scenes():
    return pd.read_csv(TAB / "scenes_SMALL.csv", dtype=str, keep_default_na=False, comment="#")


def save(df, name):
    with open(TAB / name, "w", encoding="utf-8") as f:
        f.write(HEAD); df.to_csv(f, index=False)


run.TAB, run.HEAD, run.scenes, run.Y2 = TAB, HEAD, scenes, pd.Timestamp.max   # one period, labelled year 1
m1 = load_m1()
HOLES = holes(m1)
run.window = window_all_holes

if MODE == "dry":
    D, _, _ = build_scenes(m1); d = as_read(D); M = market(); R, sk = run.all_trades(M, d); mk = run.masks(d)
    for x in ("X3", "XT", "XM"): run.stats(R[mk["E0"][R.scene.values] & np.isfinite(R[f"{x}_pips"])], x)
    print("dry (warm-up only): scenes", len(d), "priced", len(R), "skipped", sk, {k: int(v.sum()) for k, v in mk.items()})

elif MODE == "scenes":
    D, _, _ = build_scenes(m1); save(D, "scenes_SMALL.csv"); d = scenes(); mk = run.masks(d)
    print("calendar ends", gen.calendar().utc.max(), "| yields end", [str(y.index.max().date()) for y in gen.yields()])
    print("period scenes", len(d), {k: int(v.sum()) for k, v in mk.items()}, "| K03 unknown", int((d.K03_us_event_60min == "").sum()))
    H = pd.DataFrame([dict(missing_from=a, missing_to=b, length=str(b - a)) for a, b in HOLES if b > START]); save(H, "holes.csv"); print(H.to_string(index=False))

elif MODE == "run":
    assert not (TAB / "trades.csv").exists(), "already run once"
    d = scenes(); M = market(); R, skipped = run.all_trades(M, d); mk = run.masks(d)
    save(R, "trades.csv"); print("scenes", len(d), "priced", len(R), "skipped (hole / no minute)", skipped)
    days = pd.DatetimeIndex((m1.t[m1.t >= START] + pd.Timedelta("2h")).dt.normalize().unique())
    wd_all = int(np.busday_count("2025-07-01", "2026-12-19")); wd_data = int((days.dayofweek < 5).sum())
    rows = []; monthly = None
    for en, x in (("E2", "X3"), ("E2", "XT"), ("E2", "XM"), ("E3", "X3"), ("E0", "X3"), ("E1", "X3")):
        q = R[mk[en][R.scene.values] & np.isfinite(R[f"{x}_pips"])]
        if en == "E3" and not len(q): continue
        s = run.stats(q, x); o = run.stats(q.drop_duplicates("leg", keep="first"), x)
        end_cut = sum(run.deadline(pd.Timestamp(t)) > pd.Timestamp(M.t[-1]) for t in q.entry_time)
        rows.append(dict(entry=en, exit=x, **s, per_weekday=round(len(q) / wd_all, 3), per_weekday_with_data=round(len(q) / wd_data, 3),
                         left_out_no_target=int((mk[en][R.scene.values] & ~np.isfinite(R[f"{x}_pips"])).sum()),
                         limit_past_data_end=int(end_cut), one_per_leg_trades=o["trades"], one_per_leg_wins=o["wins"], one_per_leg_losses=o["losses"],
                         one_per_leg_win_rate=o["win_rate"], one_per_leg_net=o["net_pips"]))
        if (en, x) == ("E2", "X3"):
            monthly = q.groupby(q.entry_time.str[:7])[f"{x}_pips"].agg(trades="size", wins=lambda p: int((p > 0).sum()), net_pips="sum").round(1).reset_index()
            sk = []
            for i in np.flatnonzero(mk[en]):
                if i not in set(R.scene): sk.append(d.time_utc.iat[i])
            print("E2 scenes skipped for holes:", len(sk), sk)
    C = pd.DataFrame(rows); save(C, "combos.csv"); save(monthly, "monthly_E2_X3.csv")
    save(pd.DataFrame([dict(entry="E2", exit="X3")]), "chosen.csv")
    print("weekdays", wd_all, "with data", wd_data)
    for r in rows: print(r)
    print(monthly.to_string(index=False))

elif MODE == "baseline":
    run.Market = (lambda C: lambda: (setattr(run, "pd", _NoLimit()), C(), setattr(run, "pd", pd))[1])(run.Market)
    run.baseline()
    B = run.read("random_baseline.csv"); save(B[B.year == 1].drop(columns="year"), "random_baseline.csv")

elif MODE == "check":
    d = scenes(); R = run.read("trades.csv"); mk = run.masks(d)
    q = R[mk["E2"][R.scene.values] & np.isfinite(R.X3_pips)]
    pick = np.sort(np.random.default_rng(run.SEED).choice(len(q), min(20, len(q)), replace=False))
    cal_all, yl_all = gen.calendar()[["utc", "Event"]], gen.yields(); broad.CAL_END = cal_all.utc.max()
    broad.CAL, broad.YL = cal_all, yl_all
    _, _, full = broad.build(m1, m1.t.iloc[-1] + pd.Timedelta("1min"), "SMALL")
    rows = []
    for k in pick:
        r = q.iloc[k]; s = d.iloc[r.scene]; T = pd.Timestamp(s.time_utc); n = int(s.scan_no)
        broad.CAL = cal_all[cal_all.utc <= T + pd.Timedelta("60min")]; broad.YL = tuple(y[y.index < T] for y in yl_all)
        X, _, sc = broad.build(m1[m1.t < T].reset_index(drop=True), T, "SMALL")
        same_list = [(a["i"], a["sg"]) for a in sc] == [(a["i"], a["sg"]) for a in full[:n + 1]]
        f = broad.facts(broad.Ctx(X, "SMALL"), sc[-1])
        diff = [c for c in f if str(f[c]) != s[c]]
        xt = pd.Timestamp(r.X3_exit_time)
        m = m1[(m1.t >= T - pd.Timedelta("5D")) & (m1.t <= xt)].reset_index(drop=True)
        pips, e = run.plain(m, T, {c: str(f.get(c, "")) for c in ("side", "stop", "target1", "target2")}, "X3", float(f["atr_dir_pips"]) / 100)
        rows.append(dict(scene=int(r.scene), time_utc=s.time_utc, scene_list_identical=int(same_list), facts_differ=" ".join(diff),
                         pips_main=r.X3_pips, pips_second=pips, pips_same=int(abs(r.X3_pips - pips) < .011), entry_same=int(abs(e - r.entry) < 1e-9)))
    O = pd.DataFrame(rows); save(O, "cutcheck.csv")
    bad = O[(O.scene_list_identical == 0) | (O.facts_differ != "") | (O.pips_same == 0) | (O.entry_same == 0)]
    print("identical", len(O) - len(bad), "of", len(O))
    if len(bad): print(bad.to_string(index=False))
