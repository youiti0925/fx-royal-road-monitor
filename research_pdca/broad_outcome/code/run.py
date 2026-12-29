"""python -B run.py            all outcome tables of ../PREREG.md (実験 / EXPERIMENT; study_gate NOT passed)
python -B run.py --check     cut-off check: 30 random scenes per size recomputed by a second plain loop."""
import sys, csv, gzip
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "code"), str(ROOT / "scripts"), str(ROOT / "research_pdca/sheet20/code")]
import conditions_gate                                   # noqa: E402
BANNER = conditions_gate.require(HERE)                   # first: no outcome without the item count
import gen                                               # noqa: E402  (sheet20, read only: the dev-window minute loader)
from gen import np, pd                                   # noqa: E402
import facts                                             # noqa: E402

TAB = HERE / "tables"
HEAD = f"# {BANNER}\n# 実験(王道の検証ではない)。study_gate 不合格のまま。観測専用 / READY通知不可 / 売買未使用。同じ2年を何十回も使った数字。\n"
SIZES = dict(BIG=10, SMALL=3)
HOLE = (pd.Timestamp("2023-06-30 20:59"), pd.Timestamp("2023-07-09 21:16"))
Y2 = pd.Timestamp("2023-02-01")
SEED, NSH, FLOOR, COST = 20261229, 2000, .004, .5
EX = ("X1", "X2", "X3")


def save(df, name):
    with open(TAB / name, "w", encoding="utf-8") as f:
        f.write(HEAD)
        df.to_csv(f, index=False)


def scenes(size):
    return pd.read_csv(ROOT / f"research_pdca/broad_scenes/tables/scenes_{size}.csv", dtype=str, keep_default_na=False)


# ---------------- trades ----------------
def market():
    m = gen.load_m1()
    bid = {k: m[f"Bid{k}"].values for k in ("Open", "High", "Low", "Close")}
    ask = {k: np.maximum(m[f"Ask{k}"].values, bid[k] + FLOOR) for k in bid}
    return dict(t=m.t.values, bid=bid, ask=ask)


def deadline(entry, days):
    ny = entry.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    d = np.busday_offset(np.datetime64(ny.date()), days, roll="forward")
    z = pd.Timestamp(d) + (ny - ny.normalize()) - pd.Timedelta("7h")
    return z.tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)


def first(mask, start=0):
    if start >= len(mask): return 10 ** 9
    i = int(np.argmax(mask[start:]))
    return start + i if mask[start + i] else 10 ** 9


def trade(M, s, days):
    """-> dict or None(hole). All prices are in signed space (x sg), so a buy and a sell read the same."""
    t = M["t"]; sg = 1 if s["side"] == "buy" else -1
    T = pd.Timestamp(s["time_utc"]); i0 = int(np.searchsorted(t, np.datetime64(T), "left"))
    if i0 >= len(t): return None
    entry_t = pd.Timestamp(t[i0]); dl = deadline(entry_t, days)
    if entry_t < HOLE[1] and dl > HOLE[0] or T >= HOLE[0] and T < HOLE[1]: return "hole"
    i1 = int(np.searchsorted(t, np.datetime64(dl), "left"))
    trunc = bool(dl > pd.Timestamp(t[-1]) + pd.Timedelta("1min"))
    X, O_ = (M["bid"], M["ask"]) if sg > 0 else (M["ask"], M["bid"])
    e = sg * float(O_["Open"][i0])
    op = sg * X["Open"][i0:i1]; cl = sg * X["Close"][i0:i1]
    fav = X["High"][i0:i1] if sg > 0 else -X["Low"][i0:i1]
    adv = X["Low"][i0:i1] if sg > 0 else -X["High"][i0:i1]
    stop = sg * float(s["stop"])
    tg = {k: (sg * float(s[f"target{k}"]) if s[f"target{k}"] != "" else None) for k in (1, 2)}
    ok = {k: v is not None and v > e + 1e-9 for k, v in tg.items()}
    a = first(adv <= stop + 1e-9)
    b = {k: first(fav >= tg[k] - 1e-9) if ok[k] else 10 ** 9 for k in (1, 2)}
    last = len(cl) - 1

    def one(k):                    # all out at target k
        if a < 10 ** 9 and a <= b[k]: return min(stop, op[a]), "stop", a
        if b[k] < 10 ** 9: return tg[k], f"target{k}", b[k]
        return cl[last], "time", last

    pips = lambda x: 100 * (x - e)
    r = dict(entry_time=str(entry_t), entry=round(sg * e, 3), risk=round(100 * (e - stop), 1), truncated=int(trunc), t1_ok=int(ok[1]), t2_ok=int(ok[2]))

    def put(tag, legs):            # legs = [(price, reason, bar)]
        r[f"{tag}_pips"] = round(sum(pips(x) for x, _, _ in legs) / len(legs) - COST, 2)
        r[f"{tag}_exit"] = "+".join(w for _, w, _ in legs)
        r[f"{tag}_exit_time"] = str(pd.Timestamp(t[i0 + max(q for _, _, q in legs)]))
    for tag, k in (("X1", 1), ("X2", 2)):
        if ok[k]: put(tag, [one(k)])
        else: r.update({f"{tag}_pips": np.nan, f"{tag}_exit": "left out", f"{tag}_exit_time": ""})
    if ok[1] and ok[2]:
        if a < 10 ** 9 and a <= min(b[1], b[2]):
            legs = [(min(stop, op[a]), "stop", a)] * 2
        elif b[1] < a:                             # target 1 first (or with target 2, no stop yet)
            if b[2] <= b[1] and b[2] < 10 ** 9:
                legs = [(tg[1], "target1", b[1]), (tg[2], "target2", b[2])]
            else:
                be = max(stop, e)
                a2 = first(adv <= be + 1e-9, b[1] + 1); c2 = first(fav >= tg[2] - 1e-9, b[1] + 1)
                if a2 < 10 ** 9 and a2 <= c2: h = (min(be, op[a2]), "breakeven", a2)
                elif c2 < 10 ** 9: h = (tg[2], "target2", c2)
                else: h = (cl[last], "time", last)
                legs = [(tg[1], "target1", b[1]), h]
        elif b[2] < a:                             # target 2 nearer than target 1: its half is out, the stop stays
            legs = [one(1), (tg[2], "target2", b[2])]
        else:
            legs = [one(1), one(2)]
    elif ok[2]: legs = [one(2)]
    elif ok[1]: legs = [one(1)]
    else: legs = None
    r["t2_nearer"] = int(ok[1] and ok[2] and tg[2] < tg[1])
    if legs: put("X3", legs)
    else: r.update(X3_pips=np.nan, X3_exit="left out", X3_exit_time="")
    return r


def all_trades(M, size):
    d = scenes(size); rows, holes, keep = [], [], []
    for i, s in enumerate(d.to_dict("records")):
        r = trade(M, s, SIZES[size])
        if r == "hole": holes.append(dict(size=size, scene=i, time_utc=s["time_utc"], side=s["side"])); continue
        if r is None: holes.append(dict(size=size, scene=i, time_utc=s["time_utc"], side="no minute after it")); continue
        rows.append(dict(scene=i, time_utc=s["time_utc"], side=s["side"], stop=s["stop"], target1=s["target1"], target2=s["target2"], **r)); keep.append(i)
    R = pd.DataFrame(rows)
    cl = ["|".join((s.side, s.whole_leg_start, s.whole_leg_end)) if s.whole_leg_end != "" else f"own{i}" for i, s in d.iterrows()]
    R["cluster"] = pd.factorize(np.array(cl)[keep])[0]
    R["year"] = np.where(pd.to_datetime(R.entry_time) < Y2, 1, 2)
    return d.iloc[keep].reset_index(drop=True), R, holes


# ---------------- summaries ----------------
def stats(p):
    p = np.asarray(p, float); p = p[np.isfinite(p)]
    w, l = p[p > 0], p[p <= 0]
    aw = w.mean() if len(w) else 0.; al = -l.mean() if len(l) else 0.
    return dict(trades=len(p), wins=len(w), losses=len(l), win_rate=round(100 * len(w) / len(p), 1) if len(p) else np.nan,
                breakeven=round(100 * al / (aw + al), 1) if aw + al > 0 else np.nan, net_pips=round(p.sum(), 1), yen=int(round(p.sum() * 100)),
                avg_pips=round(p.mean(), 2) if len(p) else np.nan, avg_win=round(aw, 1), avg_loss=round(al, 1),
                net_without_best5=round(np.sort(p)[:-5].sum(), 1) if len(p) > 5 else np.nan)


def max_open(R, x):
    q = R[np.isfinite(R[f"{x}_pips"])]
    ev = sorted([(a, 1) for a in q.entry_time] + [(b, -1) for b in q[f"{x}_exit_time"]], key=lambda z: (z[0], z[1]))
    return int(np.max(np.cumsum([v for _, v in ev]))) if ev else 0


def baseline(data):
    rows, ex = [], []
    for size, (d, R, holes) in data.items():
        for x in EX:
            for year, q in (("all", R), (1, R[R.year == 1]), (2, R[R.year == 2])):
                s = stats(q[f"{x}_pips"])
                weeks = dict(all=102.7, **{}).get(year) or (50.9 if year == 1 else 51.9)
                days = np.busday_count("2022-02-11", "2024-02-01") if year == "all" else np.busday_count("2022-02-11", "2023-02-01") if year == 1 else np.busday_count("2023-02-01", "2024-02-01")
                rows.append(dict(size=size, exit=x, year=year, left_out=int((~np.isfinite(q[f"{x}_pips"])).sum()), **s,
                                 per_week=round(s["trades"] / weeks, 2), per_weekday=round(s["trades"] / int(days), 2), max_open_at_once=max_open(q, x)))
            for k, v in R[f"{x}_exit"].value_counts().items():
                ex.append(dict(size=size, exit=x, how=k, n=int(v)))
    save(pd.DataFrame(rows), "baseline.csv"); save(pd.DataFrame(ex), "exit_reasons.csv")


def shuffles(cluster, rng_seed=SEED):
    """NSH index rows: leg-end clusters in random order, laid end to end."""
    n = len(cluster); cl = pd.factorize(cluster)[0]; k = cl.max() + 1
    rank = np.argsort(np.random.default_rng(rng_seed).random((NSH, k)), axis=1)
    return np.argsort(rank[:, cl] * n + np.arange(n), axis=1)


def diff_p(v, win, idx):
    nt = v.sum(); nf = len(v) - nt; tot = win.sum()
    real = (v @ win) / nt - (tot - v @ win) / nf
    s = v[idx] @ win
    sh = s / nt - (tot - s) / nf
    return (1 + int((np.abs(sh) >= abs(real) - 1e-12).sum())) / (NSH + 1)


def per_fact(data):
    out, tests = [], []
    for size, (d, R, _) in data.items():
        F = facts.facts_for(scenes(size), size)
        keep = R.scene.values
        cache = {}
        for f in F:
            v = f["v"][keep]
            row = dict(size=size, fact=f["name"], column=f["col"], good_side={1: "TRUE", 0: "FALSE", None: ""}[f["good"]], note=f["note"])
            for x in EX:
                p = R[f"{x}_pips"].values
                for year in ("all", 1, 2):
                    ym = np.ones(len(R), bool) if year == "all" else R.year.values == year
                    for lab, val in (("T", 1), ("F", 0)):
                        s = stats(p[ym & (v == val)])
                        pre = f"{x}_y{year}_{lab}_"
                        row.update({pre + "n": s["trades"], pre + "w": s["wins"], pre + "l": s["losses"], pre + "winrate": s["win_rate"],
                                    pre + "net": s["net_pips"], pre + "avg": s["avg_pips"]})
            p = R.X3_pips.values; m = np.isfinite(p) & np.isfinite(v)
            u = v[m]; nt, nf = int(u.sum()), int(len(u) - u.sum())
            row.update(unknown=int((~np.isfinite(v)).sum()), constant=int(f["constant"]))
            if nt and nf:
                win = (p[m] > 0).astype(float)
                key = m.tobytes()
                if key not in cache: cache[key] = shuffles(R.cluster.values[m])
                row["X3_cluster_p"] = round(diff_p(u, win, cache[key]), 4)
                # first scene of each leg end
                fm = np.flatnonzero(m)[np.unique(R.cluster.values[m], return_index=True)[1]]
                fv = v[fm]; fw = (p[fm] > 0).astype(float)
                for lab, val in (("T", 1), ("F", 0)):
                    s = stats(p[fm][fv == val])
                    row.update({f"first_{lab}_n": s["trades"], f"first_{lab}_w": s["wins"], f"first_{lab}_l": s["losses"],
                                f"first_{lab}_winrate": s["win_rate"], f"first_{lab}_net": s["net_pips"], f"first_{lab}_avg": s["avg_pips"]})
                if 0 < fv.sum() < len(fv):
                    idx = np.argsort(np.random.default_rng(SEED).random((NSH, len(fv))), axis=1)
                    row["first_p"] = round(diff_p(fv, fw, idx), 4)
            d1, d2 = (row[f"X3_y{y}_T_winrate"] - row[f"X3_y{y}_F_winrate"] for y in (1, 2))
            same = bool(np.isfinite(d1) and np.isfinite(d2) and d1 * d2 > 0)
            enough = min(nt, nf) >= 30
            row.update(diff_y1=round(d1, 1), diff_y2=round(d2, 1), diff_all=round(row["X3_yall_T_winrate"] - row["X3_yall_F_winrate"], 1),
                       n30=int(enough), flag=int(same and enough and row.get("X3_cluster_p", 1) < .05))
            out.append(row)
        tested = [r for r in out if r["size"] == size and not r["constant"]]
        tests.append(dict(size=size, facts=len(F), tested=len(tested), tested_with_30_each=sum(r["n30"] for r in tested),
                          chance_flags=round(.05 * len(tested), 1), chance_flags_30=round(.05 * sum(r["n30"] for r in tested), 1),
                          flags=sum(r["flag"] for r in tested), p_below_005=sum(r.get("X3_cluster_p", 1) < .05 for r in tested if r["n30"])))
    A = pd.DataFrame(out)
    lead = ["size", "fact", "column", "good_side", "flag", "n30", "constant", "unknown", "X3_cluster_p", "first_p", "diff_all", "diff_y1", "diff_y2"]
    A = A[lead + [c for c in A.columns if c not in lead]]
    save(A, "per_fact.csv"); save(A[A.flag == 1], "flags.csv"); save(pd.DataFrame(tests), "flag_count.csv")


# ---------------- ○ score, groups, rule ----------------
def marks(size, keep):
    """-> names, ○ matrix (trades x scored facts), group of each."""
    F = [f for f in facts.facts_for(scenes(size), size) if f["good"] is not None and not f["constant"]]
    M = np.column_stack([f["v"][keep] == f["good"] for f in F]).astype(int)
    return [f["name"] for f in F], M, np.array([f["group"] for f in F])


def spearman_p(score, y):
    a = pd.Series(score).rank().values; b = pd.Series(y).rank().values
    a = a - a.mean(); b = b - b.mean(); den = np.sqrt((a @ a) * (b @ b))
    real = float(a @ b / den)
    idx = np.argsort(np.random.default_rng(SEED).random((NSH, len(a))), axis=1)
    sh = a[idx] @ b / den
    return round(real, 3), round((1 + int((np.abs(sh) >= abs(real) - 1e-12).sum())) / (NSH + 1), 4)


def scores(data):
    bands, trend, groups, rule, cand_rows, sc_rows, axis = [], [], [], [], [], [], []
    for size, (d, R, _) in data.items():
        names, M, grp = marks(size, R.scene.values)
        score = M.sum(1); ok3 = np.isfinite(R.X3_pips.values)
        cuts = np.unique(np.quantile(score[ok3], [.2, .4, .6, .8], method="lower"))
        band = np.searchsorted(cuts, score, "left")

        def rows_for(mask, x, **lab):
            out = []
            for year in ("all", 1, 2):
                ym = mask & (np.ones(len(R), bool) if year == "all" else R.year.values == year)
                out.append(dict(size=size, exit=x, year=year, **lab, **stats(R[f"{x}_pips"].values[ym])))
            return out
        for x in EX:
            for b in np.unique(band[ok3]):
                v = score[ok3 & (band == b)]
                bands += rows_for(band == b, x, band=int(b) + 1, score_from=int(v.min()), score_to=int(v.max()))
        fm = np.flatnonzero(ok3)[np.unique(R.cluster.values[ok3], return_index=True)[1]]
        p = R.X3_pips.values
        for what, y in (("win", (p[fm] > 0).astype(float)), ("pips", p[fm])):
            rho, pv = spearman_p(score[fm], y)
            trend.append(dict(size=size, against=what, scenes=len(fm), spearman=rho, shuffle_p=pv))
        for g in (facts.G_DIR, facts.G_PLACE, facts.G_SHAPE, facts.G_EXIT, facts.G_HELP, facts.G_RISK):
            c = M[:, grp == g].sum(1); total = int((grp == g).sum())
            for k in np.unique(c):
                groups += rows_for(c == k, "X3", group=g, count=int(k), of=total)
        for k in range(4):
            axis += rows_for(d.K30_axis_count.values == str(k), "X3", axis_count=k)
        # one rule, chosen on year 1 only
        cand = [(f"score >= {S}", score >= S) for S in np.unique(score)]
        cand += [(f"group {g} full ({int((grp == g).sum())} of {int((grp == g).sum())})", M[:, grp == g].sum(1) == (grp == g).sum())
                 for g in (facts.G_DIR, facts.G_PLACE, facts.G_SHAPE, facts.G_EXIT, facts.G_HELP, facts.G_RISK)]
        y1 = R.year.values == 1
        ev = []
        for name, mask in cand:
            s = stats(p[mask & y1]); ev.append((s["trades"], s["win_rate"], name, mask))
            cand_rows.append(dict(size=size, rule=name, year=1, **s))
        best = max((e for e in ev if e[0] >= 30), key=lambda e: (e[1], e[0]))
        for x in EX:
            for row in rows_for(best[3], x, rule=best[2]):
                if row["year"] == "all": continue
                row["role"] = "chosen on year 1" if row["year"] == 1 else "year 2 check"
                q = R[best[3] & (R.year.values == row["year"])]
                row["per_week"] = round(row["trades"] / (50.9 if row["year"] == 1 else 51.9), 2)
                row["scenes_taken"] = len(q)
                rule.append(row)
        T = R[["scene", "time_utc", "year"]].copy(); T.insert(0, "size", size); T["score"] = score; T["band"] = band + 1
        for g in (facts.G_DIR, facts.G_PLACE, facts.G_SHAPE, facts.G_EXIT, facts.G_HELP, facts.G_RISK):
            T[g] = M[:, grp == g].sum(1)
        for j, nm in enumerate(names): T["o_" + nm] = M[:, j]
        sc_rows.append(T)
    save(pd.DataFrame(bands), "score_bands.csv"); save(pd.DataFrame(trend), "score_trend.csv"); save(pd.DataFrame(groups), "groups.csv")
    save(pd.DataFrame(rule), "rule.csv"); save(pd.DataFrame(cand_rows), "rule_candidates_year1.csv"); save(pd.DataFrame(axis), "axis_count.csv")
    for T in sc_rows: save(T, f"score_{T['size'].iat[0]}.csv")


# ---------------- second, independent recompute ----------------
def raw_minutes():
    """plain csv reading; stops at 2024-02. rows: (datetime, bid o h l c, ask o h l c)."""
    from datetime import datetime
    out = []
    for y in (2022, 2023, 2024):
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            h = f.readline().strip().split(",")
            ix = [h.index(a + b) for a in ("Bid", "Ask") for b in ("Open", "High", "Low", "Close")]
            for line in f:
                if (int(line[6:10]), int(line[:2])) >= (2024, 2): break
                c = line.strip().split(",")
                t = datetime(int(line[6:10]), int(line[:2]), int(line[3:5]), int(line[11:13]), int(line[14:16]))
                if t >= datetime(2022, 2, 11): out.append((t, *[float(c[i]) for i in ix]))
    out.sort()
    return out


def plain(rows, times, s, days):
    from bisect import bisect_left
    from datetime import datetime, timedelta, timezone
    from zoneinfo import ZoneInfo
    NY, U = ZoneInfo("America/New_York"), timezone.utc
    buy = s["side"] == "buy"
    i = bisect_left(times, datetime.fromisoformat(s["time_utc"]))
    ny = times[i].replace(tzinfo=U).astimezone(NY).replace(tzinfo=None) + timedelta(hours=7)
    day, n = ny, 0
    while n < days:
        day += timedelta(days=1)
        n += day.weekday() < 5
    end = (day - timedelta(hours=7)).replace(tzinfo=NY).astimezone(U).replace(tzinfo=None)
    r0 = rows[i]
    entry = max(r0[5], r0[1] + FLOOR) if buy else r0[1]
    stop = float(s["stop"]); t = {k: float(s[f"target{k}"]) if s[f"target{k}"] else None for k in (1, 2)}
    good = lambda v: v is not None and ((v - entry) if buy else (entry - v)) > 1e-9

    def run(parts):
        """parts: list of target prices, one per unit part. breakeven after target 1 when X3."""
        x3 = len(parts) == 2
        live = {k: v for k, v in parts}; got = []; st = stop; j = i; lastc = None; armed = False
        while j < len(rows) and times[j] < end and live:
            q = rows[j]
            o, h, l, c = q[1:5] if buy else [max(q[5 + z], q[1 + z] + FLOOR) for z in range(4)]
            lastc = c
            if (l <= st + 1e-9) if buy else (h >= st - 1e-9):
                px = min(st, o) if buy else max(st, o)
                got += [px] * len(live); live = {}; break
            for k in list(live):
                v = live[k]
                if (h >= v - 1e-9) if buy else (l <= v + 1e-9):
                    got.append(v); del live[k]
                    if x3 and k == 1 and 2 in live: armed = True
            if armed: st = max(st, entry) if buy else min(st, entry); armed = False
            j += 1
        got += [lastc] * len(live)
        return round(sum(100 * ((x - entry) if buy else (entry - x)) for x in got) / len(got) - COST, 2)
    res = {}
    for x, k in (("X1", 1), ("X2", 2)):
        res[x] = run([(k, t[k])]) if good(t[k]) else None
    parts = [(k, t[k]) for k in (1, 2) if good(t[k])]
    res["X3"] = run(parts) if parts else None
    return res


def check():
    rows = raw_minutes(); times = [r[0] for r in rows]
    out = []
    for size, days in SIZES.items():
        with open(TAB / f"trades_{size}.csv", encoding="utf-8") as f:
            saved = {int(r["scene"]): r for r in csv.DictReader(x for x in f if not x.startswith("#"))}
        d = scenes(size).to_dict("records")
        for k in np.sort(np.random.default_rng(SEED).choice(sorted(saved), 30, replace=False)):
            a = plain(rows, times, d[k], days)
            for x in EX:
                v = saved[k][f"{x}_pips"]
                same = (a[x] is None and v == "") or (a[x] is not None and v != "" and abs(float(v) - a[x]) < .011)
                out.append(dict(size=size, scene=int(k), exit=x, main=v, second=a[x], same=int(same)))
    R = pd.DataFrame(out); save(R, "cutcheck.csv")
    print(R.groupby(["size", "exit"]).same.agg(["sum", "count"]).to_string()); print(R[R.same == 0].to_string() if (R.same == 0).any() else "no differences")


def main():
    if "--check" in sys.argv: return check()
    M = market(); data = {}; holes = []
    for size in SIZES:
        d, R, h = all_trades(M, size); data[size] = (d, R, h); holes += h
        save(R, f"trades_{size}.csv")
        print(size, len(R), "trades;", len(h), "skipped; truncated", int(R.truncated.sum()), "; T2 nearer", int(R.t2_nearer.sum()), flush=True)
    save(pd.DataFrame(holes), "skipped_holes.csv")
    baseline(data); scores(data); print("baseline + scores done", flush=True)
    per_fact(data); print("per fact done")


if __name__ == "__main__":
    main()
