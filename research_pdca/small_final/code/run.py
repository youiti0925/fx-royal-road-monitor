"""python -B run.py            12 combinations (../PREREG.md). 実験 / EXPERIMENT; study_gate NOT passed. Nothing after 2024-01-31.
python -B run.py --baseline   random-entry p for the chosen combination.
python -B run.py --check A B  cut-off check of sampled trades A..B-1 (of 30)."""
import sys, csv, gzip
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "research_pdca/sheet20/code"), str(ROOT / "research_pdca/zone_scenes/code"),
                str(ROOT / "research_pdca/broad_scenes/code")]
import conditions_gate                                   # noqa: E402
BANNER = conditions_gate.require(HERE)                   # first: no outcome without the item count
import gen, dow                                          # noqa: E402  (read only; loader stops before 2024-02)
from gen import np, pd                                   # noqa: E402

TAB = HERE / "tables"
HEAD = f"# {BANNER}\n# 実験(王道の検証ではない)。study_gate 不合格のまま。観測専用 / 売買未使用。同じ2年を何度も使った数字。\n"
HOLE = (pd.Timestamp("2023-06-30 20:59"), pd.Timestamp("2023-07-09 21:16"))
Y2 = pd.Timestamp("2023-02-01")
FLOOR, COST, DAYS, SEED = .004, .5, 3, 20261229
ENTRIES, EXITS = ("E0", "E1", "E2", "E3"), ("X3", "XT", "XM")
HELP = [f"{t}_{c}" for t in ("h1", "h4") for c in ("sma20", "sma75", "macd_sign", "macd_slope", "macd_hist_slope")]
NEVER = 10 ** 9


def save(df, name):
    with open(TAB / name, "w", encoding="utf-8") as f:
        f.write(HEAD); df.to_csv(f, index=False)


def read(name):
    return pd.read_csv(TAB / name, comment="#")


def scenes():
    return pd.read_csv(ROOT / "research_pdca/broad_scenes/tables/scenes_SMALL.csv", dtype=str, keep_default_na=False)


def masks(d):
    e1 = (d.K07_h4_dir == "same") & (d.K53_beyond_786 == "no")
    e2 = e1 & (d[HELP] == "with").all(axis=1)
    e3 = e2 & (d.K03_us_event_60min == "no") & (d.range24h_ge_2_daily_atr == "no")
    return dict(E0=np.ones(len(d), bool), E1=e1.values, E2=e2.values, E3=e3.values)


# ---------------- market ----------------
class Market:
    def __init__(self):
        m = gen.load_m1()
        assert m.t.max() < pd.Timestamp("2024-02-01")
        self.t = m.t.values
        bid = {k: m[f"Bid{k}"].values for k in ("Open", "High", "Low", "Close")}
        ask = {k: np.maximum(m[f"Ask{k}"].values, bid[k] + FLOOR) for k in bid}
        self.side = {}
        for sg in (1, -1):                       # signed space: a sell reads like a buy
            X, O = (bid, ask) if sg > 0 else (ask, bid)
            self.side[sg] = dict(entry=sg * O["Open"], op=sg * X["Open"], cl=sg * X["Close"],
                                 fav=X["High"] if sg > 0 else -X["Low"], adv=X["Low"] if sg > 0 else -X["High"])
        g = m.groupby(m.t.dt.floor("15min")).agg(h=("BidHigh", "max"), l=("BidLow", "min"))
        start = g.index.values; end = start + np.timedelta64(15, "m")
        self.m15_start, self.m15_end = start, end
        T, L = dow.pivots(g)                     # 5 bars each side
        self.sw = {}
        for sg, S, v in ((1, L, g.l.values), (-1, T, -g.h.values)):
            j = np.array(sorted(S))
            conf = end[j + 5]
            self.sw[sg] = (conf, np.searchsorted(self.t, conf, "left"), v[j])


def deadline(entry):
    ny = entry.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    d = np.busday_offset(np.datetime64(ny.date()), DAYS, roll="forward")
    z = pd.Timestamp(d) + (ny - ny.normalize()) - pd.Timedelta("7h")
    return z.tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)


def window(M, T):
    """-> (i0, i1) minute index range of the trade window, or None (hole / no data)."""
    i0 = int(np.searchsorted(M.t, np.datetime64(T), "left"))
    if i0 >= len(M.t): return None
    et = pd.Timestamp(M.t[i0]); dl = deadline(et)
    if (et < HOLE[1] and dl > HOLE[0]) or (HOLE[0] <= T < HOLE[1]): return None
    return i0, int(np.searchsorted(M.t, np.datetime64(dl), "left"))


def first(mask, start=0):
    if start >= len(mask): return NEVER
    i = int(np.argmax(mask[start:]))
    return start + i if mask[start + i] else NEVER


def x3(S, i0, i1, e, stop, t1, t2):
    """-> (pips after cost, last exit minute index, reason) or None. Same logic as broad_outcome/code/run.py."""
    tg = {1: t1, 2: t2}
    ok = {k: v is not None and v > e + 1e-9 for k, v in tg.items()}
    if not (ok[1] or ok[2]): return None
    op, cl, fav, adv = (S[k][i0:i1] for k in ("op", "cl", "fav", "adv"))
    a = first(adv <= stop + 1e-9)
    b = {k: first(fav >= tg[k] - 1e-9) if ok[k] else NEVER for k in (1, 2)}
    last = len(cl) - 1

    def one(k):
        if a < NEVER and a <= b[k]: return min(stop, op[a]), "stop", a
        if b[k] < NEVER: return tg[k], f"target{k}", b[k]
        return cl[last], "time", last
    if ok[1] and ok[2]:
        if a < NEVER and a <= min(b[1], b[2]): legs = [(min(stop, op[a]), "stop", a)] * 2
        elif b[1] < a:
            if b[2] <= b[1] and b[2] < NEVER: legs = [(tg[1], "target1", b[1]), (tg[2], "target2", b[2])]
            else:
                be = max(stop, e)
                a2 = first(adv <= be + 1e-9, b[1] + 1); c2 = first(fav >= tg[2] - 1e-9, b[1] + 1)
                if a2 < NEVER and a2 <= c2: h = (min(be, op[a2]), "breakeven", a2)
                elif c2 < NEVER: h = (tg[2], "target2", c2)
                else: h = (cl[last], "time", last)
                legs = [(tg[1], "target1", b[1]), h]
        elif b[2] < a: legs = [one(1), (tg[2], "target2", b[2])]
        else: legs = [one(1), one(2)]
    else: legs = [one(2)] if ok[2] else [one(1)]
    pips = sum(100 * (p - e) for p, _, _ in legs) / len(legs) - COST
    return round(pips, 2), i0 + max(q for _, _, q in legs), "+".join(w for _, w, _ in legs)


def trail(M, sg, i0, i1, T, e, stop, A, momentum):
    """XT (momentum=False) / XM (True)."""
    S = M.side[sg]; op, cl, adv = S["op"], S["cl"], S["adv"]
    conf, idx, lvl = M.sw[sg]
    lo = int(np.searchsorted(conf, np.datetime64(T), "right")); hi = int(np.searchsorted(idx, i1, "left"))
    events = [(int(idx[k]), float(lvl[k]), False) for k in range(lo, hi)]
    if momentum:
        q = int(np.searchsorted(M.m15_start, M.t[i0], "left")) + 7
        if q < len(M.m15_end):
            z = int(np.searchsorted(M.t, M.m15_end[q], "left"))
            if z <= i1 and M.m15_end[q] <= M.t[-1] + np.timedelta64(1, "m"):
                events.append((z, None, True)); events.sort(key=lambda v: (v[0], v[2]))
    risk = e - stop; pos = i0; cur = stop; moved = False
    done = lambda j: (round(100 * (min(cur, op[j]) - e) - COST, 2), j, "trail" if moved else "stop")
    for m, v, check in events:
        if not check and not (v > cur + 1e-9 and v - .1 * A > cur): continue
        if m > pos:
            j = first(adv[pos:m] <= cur + 1e-9)
            if j < NEVER: return done(pos + j)
            pos = m
        if check:
            if cl[m - 1] - e < .5 * risk - 1e-9: return round(100 * (cl[m - 1] - e) - COST, 2), m - 1, "no momentum"
        else: cur, moved = v - .1 * A, True
    j = first(adv[pos:i1] <= cur + 1e-9)
    if j < NEVER: return done(pos + j)
    return round(100 * (cl[i1 - 1] - e) - COST, 2), i1 - 1, "time"


def parts(M, s):
    sg = 1 if s["side"] == "buy" else -1
    stop = sg * float(s["stop"]); A = float(s["atr_dir_pips"]) / 100
    t = [sg * float(s[f"target{k}"]) if s[f"target{k}"] != "" else None for k in (1, 2)]
    return sg, stop, A, t


def all_trades(M, d):
    rows = []; skipped = 0
    for i, s in enumerate(d.to_dict("records")):
        T = pd.Timestamp(s["time_utc"]); w = window(M, T)
        if w is None: skipped += 1; continue
        i0, i1 = w; sg, stop, A, t = parts(M, s); e = float(M.side[sg]["entry"][i0])
        et = pd.Timestamp(M.t[i0])
        leg = f"{s['side']}|{s['whole_leg_start']}|{s['whole_leg_end']}" if s["whole_leg_end"] != "" else f"own{i}"
        base = dict(scene=i, time_utc=s["time_utc"], side=s["side"], entry_time=str(et), entry=round(sg * e, 3),
                    stop=s["stop"], risk_pips=round(100 * (e - stop), 1), leg=leg, year=1 if et < Y2 else 2)
        for x, r in (("X3", x3(M.side[sg], i0, i1, e, stop, *t)), ("XT", trail(M, sg, i0, i1, T, e, stop, A, False)),
                     ("XM", trail(M, sg, i0, i1, T, e, stop, A, True))):
            if r is None: base.update({f"{x}_pips": np.nan, f"{x}_exit": "left out", f"{x}_exit_time": ""})
            else: base.update({f"{x}_pips": r[0], f"{x}_exit": r[2], f"{x}_exit_time": str(pd.Timestamp(M.t[r[1]]))})
        rows.append(base)
    return pd.DataFrame(rows), skipped


# ---------------- summaries ----------------
def stats(q, x):
    p = q[f"{x}_pips"].values
    w, l = p[p > 0], p[p <= 0]
    aw = w.mean() if len(w) else 0.; al = -l.mean() if len(l) else 0.
    by = q.sort_values([f"{x}_exit_time", "entry_time"])[f"{x}_pips"].values
    run = worst = 0
    for v in by:
        run = run + 1 if v <= 0 else 0; worst = max(worst, run)
    cum = np.concatenate([[0], np.cumsum(by)]); dd = float((np.maximum.accumulate(cum) - cum).max())
    ev = sorted([(a, 1) for a in q.entry_time] + [(b, -1) for b in q[f"{x}_exit_time"]])
    return dict(net_pips=round(p.sum(), 1), yen=int(round(p.sum() * 100)), trades=len(p), wins=len(w), losses=len(l),
                win_rate=round(100 * len(w) / len(p), 1) if len(p) else np.nan,
                breakeven=round(100 * al / (aw + al), 1) if aw + al > 0 else np.nan, avg_win=round(aw, 1), avg_loss=round(al, 1),
                max_open=int(np.max(np.cumsum([v for _, v in ev]))) if ev else 0, worst_loss_run=worst, max_drawdown_pips=round(dd, 1),
                net_without_best5=round(np.sort(p)[:-5].sum(), 1) if len(p) > 5 else np.nan)


def main():
    M = Market(); d = scenes(); R, skipped = all_trades(M, d); mk = masks(d)
    save(R, "trades.csv"); print("scenes", len(d), "priced", len(R), "skipped (hole / no minute)", skipped)
    days = {1: int(np.busday_count("2022-02-11", "2023-02-01")), 2: int(np.busday_count("2023-02-01", "2024-02-01"))}
    rows = []
    for en in ENTRIES:
        for x in EXITS:
            q = R[mk[en][R.scene.values] & np.isfinite(R[f"{x}_pips"])]
            one = q.drop_duplicates("leg", keep="first")
            for y in (1, 2):
                a = q[q.year == y]; s = stats(a, x); o = stats(one[one.year == y], x)
                rows.append(dict(entry=en, exit=x, year=y, **s, per_weekday=round(s["trades"] / days[y], 2),
                                 one_per_leg_trades=o["trades"], one_per_leg_wins=o["wins"], one_per_leg_losses=o["losses"],
                                 one_per_leg_win_rate=o["win_rate"], one_per_leg_net=o["net_pips"], one_per_leg_yen=o["yen"]))
    C = pd.DataFrame(rows); save(C, "combos.csv")
    y1 = C[C.year == 1]; ok = y1[y1.net_without_best5 > 0]
    if len(ok):
        b = ok.sort_values("net_pips", ascending=False).iloc[0]; chosen = (b.entry, b.exit)
    else: chosen = ("none", "none")
    save(pd.DataFrame([dict(entry=chosen[0], exit=chosen[1], passing_year1=len(ok))]), "chosen.csv")
    print(C.to_string(index=False)); print("CHOSEN:", chosen, "| passing year-1 filter:", len(ok))


def baseline():
    M = Market(); d = scenes(); R = read("trades.csv"); ch = read("chosen.csv").iloc[0]
    if ch.entry == "none": return print("none chosen")
    en, x = ch.entry, ch.exit
    q = R[masks(d)[en][R.scene.values] & np.isfinite(R[f"{x}_pips"])]
    rng = np.random.default_rng(SEED); N = 1000
    bar_date = M.m15_start.astype("datetime64[D]")
    draws = {1: np.zeros(N), 2: np.zeros(N)}; real = {1: 0., 2: 0.}; win = {}
    recs = d.to_dict("records")
    for r in q.itertuples():
        s = recs[r.scene]; sg, stop, A, t = parts(M, s)
        i00 = int(np.searchsorted(M.t, np.datetime64(r.entry_time.replace(" ", "T")), "left")); e0 = float(M.side[sg]["entry"][i00])
        day = np.datetime64(r.entry_time[:10])
        pool = M.m15_start[np.searchsorted(bar_date, day, "left"):np.searchsorted(bar_date, day, "right")]
        pool = [(T, w) for T, w in ((T, window(M, pd.Timestamp(T))) for T in pool) if w is not None]
        pick = rng.integers(0, len(pool), N); val = np.full(len(pool), np.nan)
        for k in np.unique(pick):
            T, (i0, i1) = pool[k]; e = float(M.side[sg]["entry"][i0]); st = e - (e0 - stop)
            if x == "X3":
                z = x3(M.side[sg], i0, i1, e, st, *[None if v is None else e + (v - e0) for v in t])
            else:
                z = trail(M, sg, i0, i1, pd.Timestamp(T), e, st, A, x == "XM")
            val[k] = z[0]
        draws[r.year] += val[pick]; real[r.year] += getattr(r, f"{x}_pips")
    out = []
    for y in (1, 2):
        v = draws[y]
        out.append(dict(entry=en, exit=x, year=y, real_net=round(real[y], 1), random_mean=round(v.mean(), 1), random_p05=round(np.quantile(v, .05), 1),
                        random_p95=round(np.quantile(v, .95), 1), p=round((1 + int((v >= real[y] - 1e-9).sum())) / (N + 1), 4), draws=N))
    save(pd.DataFrame(out), "random_baseline.csv"); print(pd.DataFrame(out).to_string(index=False))


# ---------------- cut-off check ----------------
def events_until(T):
    """US release UTC times up to T+60min; rows after are dropped by date before parsing."""
    out = []
    lim = str((T + pd.Timedelta("2D")).date())
    with open(ROOT / "research_pdca/news_surprise/data/events.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["date"] <= lim: out.append((r["date"] + " " + r["ny_time"], r["series"]))
    u = pd.to_datetime([a for a, _ in out]).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
    e = pd.DataFrame(dict(utc=u, Event=[b for _, b in out]))
    return e[e.utc <= T + pd.Timedelta("60min")]


def plain(m, T, s, x, A):
    """separate plain loop over minutes (already truncated at the exit time). -> pips."""
    buy = s["side"] == "buy"; sg = 1 if buy else -1
    ts = [v.to_pydatetime() for v in m.t]
    bo, bh, bl, bc = (m[f"Bid{k}"].tolist() for k in ("Open", "High", "Low", "Close"))
    ao, ah, al, ac = (m[f"Ask{k}"].tolist() for k in ("Open", "High", "Low", "Close"))
    ask = lambda a, b: [max(p, q + FLOOR) for p, q in zip(a, b)]
    ao, ah, al, ac = ask(ao, bo), ask(ah, bh), ask(al, bl), ask(ac, bc)
    i0 = next(i for i, v in enumerate(ts) if v >= T.to_pydatetime())
    e = ao[i0] if buy else bo[i0]
    O, H, L, C = (bo, bh, bl, bc) if buy else (ao, ah, al, ac)
    up = lambda i: sg * ((H if buy else L)[i] - e); dn = lambda i: (L if buy else H)[i]
    stop = float(s["stop"]); end = deadline(pd.Timestamp(ts[i0])).to_pydatetime()
    bars = {}
    for i, v in enumerate(ts):                       # M15 bid bars from the truncated minutes only
        k = v.replace(minute=v.minute - v.minute % 15, second=0)
        h, l = bars.get(k, (-1e9, 1e9)); bars[k] = (max(h, bh[i]), min(l, bl[i]))
    keys = sorted(bars)
    val = [bars[k][1] if buy else -bars[k][0] for k in keys]
    from datetime import timedelta
    sw = []
    for j in range(5, len(keys) - 5):
        if val[j] < min(val[j-5:j]) and val[j] <= min(val[j+1:j+6]):
            conf = keys[j+5] + timedelta(minutes=15)
            if conf > T.to_pydatetime(): sw.append((conf, sg * val[j]))
    after = [k for k in keys if k >= ts[i0]]
    check_at = after[7] + timedelta(minutes=15) if len(after) > 7 else None
    live = [1, 2]; got = []; st = stop; k = 0; checked = False; i = i0; be_next = False
    tg = {n: (float(s[f"target{n}"]) if s[f"target{n}"] else None) for n in (1, 2)}
    good = [n for n in (1, 2) if tg[n] is not None and sg * (tg[n] - e) > 1e-9]
    live = good[:] if x == "X3" else [0]
    last_c = None
    while i < len(ts) and ts[i] < end and live:
        if x == "XM" and not checked and check_at and ts[i] >= check_at:
            checked = True
            if sg * (last_c - e) < .5 * sg * (e - stop) - 1e-9:
                got += [last_c]; live = []; break
        if x != "X3":
            while k < len(sw) and sw[k][0] <= ts[i]:
                lv = sw[k][1]; k += 1
                if sg * (lv - st) > 1e-9 and sg * (lv - sg * .1 * A - st) > 0: st = lv - sg * .1 * A
        if sg * (dn(i) - st) <= 1e-9:
            got += [min(st, O[i]) if buy else max(st, O[i])] * len(live); live = []; break
        if x == "X3":
            hit1 = False
            for n in list(live):
                if up(i) >= sg * (tg[n] - e) - 1e-9:
                    got.append(tg[n]); live.remove(n); hit1 |= n == 1
            if hit1 and 2 in live: st = max(st, e) if buy else min(st, e)
        last_c = C[i]; i += 1
    if live and x == "XM" and not checked and check_at and end >= check_at and sg * (last_c - e) < .5 * sg * (e - stop) - 1e-9:
        pass                                          # the check needs the next minute; same close either way
    got += [last_c] * len(live)
    return round(sum(100 * sg * (p - e) for p in got) / len(got) - COST, 2), round(e, 3)


def check(a, b):
    import broad
    d = scenes(); R = read("trades.csv"); ch = read("chosen.csv").iloc[0]
    en, x = (ch.entry, ch.exit) if ch.entry != "none" else ("E0", "XT")
    mk = masks(d); q = R[mk[en][R.scene.values] & np.isfinite(R[f"{x}_pips"])]
    pick = np.sort(np.random.default_rng(SEED).choice(len(q), min(30, len(q)), replace=False))[a:b]
    m1 = gen.load_m1()
    empty = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    rows = []
    for k in pick:
        r = q.iloc[k]; s = d.iloc[r.scene]; T = pd.Timestamp(s.time_utc)
        cut = m1[m1.t < T].reset_index(drop=True)          # entry: nothing after the decision time
        X, _, sc = broad.build(cut, T, "SMALL")
        broad.CAL = events_until(T); broad.YL = (empty, empty); broad.CAL_END = pd.Timestamp("2100-01-01")
        f = broad.facts(broad.Ctx(X, "SMALL"), sc[-1])
        cols = ["time_utc", "side", "stop", "target1", "target2", "atr_dir_pips", "K07_h4_dir", "K53_beyond_786", "K03_us_event_60min",
                "range24h_ge_2_daily_atr"] + HELP
        diff = []
        for c in cols:
            u, v = str(f.get(c, "")), s[c]
            try: same = abs(float(u) - float(v)) < 1e-9
            except ValueError: same = u == v
            if not same: diff.append(f"{c}:{u}/{v}")
        xt = pd.Timestamp(r[f"{x}_exit_time"])
        m = m1[(m1.t >= T - pd.Timedelta("5D")) & (m1.t <= xt + pd.Timedelta("0min"))].reset_index(drop=True)  # exit: nothing after the exit minute
        pips, e = plain(m, T, {c: (f.get(c, "") if f.get(c, "") == "" else str(f.get(c))) for c in ("side", "stop", "target1", "target2")}, x, float(f["atr_dir_pips"]) / 100)
        rows.append(dict(scene=int(r.scene), time_utc=s.time_utc, combo=f"{en}+{x}", entry_facts_differ=" ".join(diff), entry_set_same=int(bool(mk[en][r.scene]) and not diff),
                         pips_main=r[f"{x}_pips"], pips_second=pips, pips_same=int(abs(r[f"{x}_pips"] - pips) < .011), entry_same=int(abs(e - r.entry) < 1e-9)))
    O = pd.DataFrame(rows); save(O, f"cutcheck_{a}.csv")
    print("identical", int(((O.entry_set_same == 1) & (O.pips_same == 1) & (O.entry_same == 1)).sum()), "of", len(O))
    bad = O[(O.entry_set_same == 0) | (O.pips_same == 0) | (O.entry_same == 0)]
    if len(bad): print(bad.to_string(index=False))


if __name__ == "__main__":
    if "--check" in sys.argv: check(int(sys.argv[2]), int(sys.argv[3]))
    elif "--baseline" in sys.argv: baseline()
    else: main()
