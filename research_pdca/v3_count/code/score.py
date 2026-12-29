"""v3_count STEP 2 (実験; observation only): scores tables/{entries,dropped}.csv exactly as ../PREREG.md says.
python -B code/score.py --dry         counts only (reads no price)
python -B code/score.py trades        -> tables/trades.csv
python -B code/score.py report        -> tables/report_{main,dropped}.csv, REPORT.txt
python -B code/score.py random        -> tables/report_random.csv
python -B code/score.py facts         -> tables/report_facts.csv
python -B code/score.py cutoff 0 5    (then 5 10, 10 15, 15 20) -> tables/report_cutoff_A.csv
Every step rewrites tables/REPORT.txt from the report files that exist. AI assumptions: ../README.md."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(ROOT / "research_pdca/v3_count")     # first action: no result without the item count (printed)

import io                                                 # noqa: E402
import numpy as np                                        # noqa: E402
import pandas as pd                                       # noqa: E402

TABLES = HERE / "tables"
SEED = 20270103
COST = .5                                                 # pips per trade (PREREG)
FLOOR = .004                                              # ask = max(ask, bid + .004) (PREREG)
DAYS = 3                                                  # time limit, trading days (PREREG)
HOLE = (pd.Timestamp("2023-06-30 20:59"), pd.Timestamp("2023-07-09 21:16"))
Y2 = pd.Timestamp("2023-02-01")
SPAN = {"1": ("2022-02-11", "2023-02-01"), "2": ("2023-02-01", "2024-02-01"), "both": ("2022-02-11", "2024-02-01")}
EXITS = ("XA", "XB", "XC")
DRAWS = 1000
NEVER = 10 ** 9
GROUPS = ("BIG flip", "BIG pattern", "SMALL flip", "SMALL pattern", "BIG", "SMALL", "ALL")
FACTS = ["K36_held2", "K28_break_ok", "K41_named_reversal", "K42_confirm", "K31_band", "K09_zone", "K10_wall_within3",
         "K13_W_rel", "K13_D_rel", "K13_H4_rel", "K13_H1_rel", "K45", "K47_agree", "K47_against", "K49_3plus", "K49_count",
         "K50_judge", "K50_count", "dir_owner", "weekly_warmup", "session", "rr_band"]


# ---------------- tables ----------------
def read(name, **kw):
    return pd.read_csv(TABLES / name, comment="#", **kw)


def save(df, name):
    with open(TABLES / name, "w", encoding="utf-8") as f:
        f.write(f"# {BANNER}\n# 実験。王道の検証ではありません。観測専用 / READY通知不可 / 売買未使用。\n")
        df.to_csv(f, index=False)


def orders():
    """entries + dropped, one list. set = 'entry' or the drop reason."""
    E = read("entries.csv"); E.insert(0, "set", "entry"); E.insert(1, "row", range(len(E)))
    D = read("dropped.csv").drop(columns=["drop_reason"]).rename(columns={"drop": "set"}); D.insert(1, "row", range(len(D)))
    return pd.concat([E, D[E.columns]], ignore_index=True)


# ---------------- market ----------------
def load_minutes():
    sys.path.append(str(ROOT / "research_pdca/sheet20/code"))
    import gen                                            # the development loader
    m = gen.load_m1()
    assert m.t.max() < pd.Timestamp("2024-02-01") and m.t.min() >= pd.Timestamp("2022-02-11")
    return m


class Market:
    def __init__(self, m):
        self.t = m.t.values.astype("datetime64[ns]")
        bid = {k: m[f"Bid{k}"].values for k in ("Open", "High", "Low", "Close")}
        ask = {k: np.maximum(m[f"Ask{k}"].values, bid[k] + FLOOR) for k in bid}
        self.side = {}
        for sg in (1, -1):                                # signed prices: a sell reads like a buy
            X, O = (bid, ask) if sg > 0 else (ask, bid)   # X = exit side, O = entry side
            self.side[sg] = dict(entry=sg * O["Open"], op=sg * X["Open"], cl=sg * X["Close"],
                                 fav=X["High"] if sg > 0 else -X["Low"], adv=X["Low"] if sg > 0 else -X["High"])


def deadline(entry):
    """3 trading days after entry (trading day = 17:00 New York to 17:00)."""
    ny = entry.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    d = np.busday_offset(np.datetime64(ny.date()), DAYS, roll="forward")
    z = pd.Timestamp(d) + (ny - ny.normalize()) - pd.Timedelta("7h")
    return z.tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)


def meets_hole(entry):
    return entry < HOLE[1] and deadline(entry) > HOLE[0]


def window(M, T):
    """-> (i0, i1, reason_if_no_exit_hit) or None (hole / no minute)."""
    i0 = int(np.searchsorted(M.t, np.datetime64(T), "left"))
    if i0 >= len(M.t): return None
    et = pd.Timestamp(M.t[i0]); dl = deadline(et)
    if meets_hole(et): return None
    return i0, int(np.searchsorted(M.t, np.datetime64(dl), "left")), "time" if pd.Timestamp(M.t[-1]) >= dl - pd.Timedelta("1min") else "data_end"


def first(mask, start=0):
    if start >= len(mask): return NEVER
    i = int(np.argmax(mask[start:]))
    return start + i if mask[start + i] else NEVER


def sim(S, i0, i1, late, e, stop, target, x):
    """signed prices. -> (net pips, exit minute index, mean exit price, reason). Same minute = stop."""
    op, cl, fav, adv = (S[k][i0:i1] for k in ("op", "cl", "fav", "adv"))
    last = len(cl) - 1
    if x == "XB": target = e + (e - stop)
    a = first(adv <= stop + 1e-9)
    one = e + (e - stop)

    def done(legs):
        price = sum(p for p, _, _ in legs) / len(legs)
        why = "+".join(w for _, w, _ in legs) if len(legs) > 1 else legs[0][1]
        return round(100 * (price - e) - COST, 2), i0 + max(q for _, _, q in legs), price, why
    stopped = lambda q: (min(stop, op[q]), "stop", q)
    if x != "XC" or target <= one + 1e-9:                 # XC with a target nearer than 1R = all out at the target
        b = first(fav >= target - 1e-9)
        if a < NEVER and a <= b: return done([stopped(a)])
        if b < NEVER: return done([(target, "target", b)])
        return done([(cl[last], late, last)])
    b = first(fav >= one - 1e-9)
    if a < NEVER and a <= b: return done([stopped(a)])
    if b == NEVER: return done([(cl[last], late, last)])
    half = (one, "half1R", b)
    if fav[b] >= target - 1e-9: return done([half, (target, "target", b)])
    a2 = first(adv <= e + 1e-9, b + 1); c2 = first(fav >= target - 1e-9, b + 1)
    if a2 < NEVER and a2 <= c2: return done([half, (min(e, op[a2]), "breakeven", a2)])
    if c2 < NEVER: return done([half, (target, "target", c2)])
    return done([half, (cl[last], late, last)])


# ---------------- trades ----------------
def trades(M=None):
    M = M or Market(load_minutes())
    for f in TABLES.glob("report_*.csv"): f.unlink()      # no stale reports beside new trades
    rows = []
    for r in orders().to_dict("records"):
        sg = 1 if r["side"] == "buy" else -1; T = pd.Timestamp(r["time_utc"])
        base = {k: r[k] for k in ("set", "row", "size", "type", "kind", "side", "time_utc", "time_jst", "in_all")}
        base["year"] = 1 if T < Y2 else 2
        w = window(M, T)
        S = M.side[sg]
        for x in EXITS:
            o = dict(base, exit=x, status="ok", entry_fill="", stop=r["stop"], target="", exit_time_utc="", exit_price="", reason="",
                     stop_pips="", net_pips="")
            if w is None: o["status"] = "skipped_hole"; rows.append(o); continue
            i0, i1, late = w
            e = float(S["entry"][i0]); stop = sg * r["stop"]; target = sg * r["target1"]
            o.update(entry_fill=round(sg * e, 3), stop_pips=round(100 * (e - stop), 1),
                     target=round(sg * (e + (e - stop)) if x == "XB" else r["target1"], 3))
            if e - stop <= 0: o["status"] = "skipped_no_risk"
            elif x != "XB" and target <= e: o["status"] = "skipped_target_behind"
            else:
                pips, j, price, why = sim(S, i0, i1, late, e, stop, target, x)
                o.update(net_pips=pips, exit_time_utc=str(pd.Timestamp(M.t[j]))[:19], exit_price=round(sg * price, 4), reason=why)
            rows.append(o)
    R = pd.DataFrame(rows); save(R, "trades.csv")
    print("rows", len(R), R.status.value_counts().to_dict())


# ---------------- report ----------------
def group_mask(q, g):
    if g == "ALL": return q.in_all == 1
    p = g.split()
    return (q["size"] == p[0]) & (q.type == p[1] if len(p) > 1 else True)


def stats(q, year):
    """q = rows of one group and exit (status ok and skipped)."""
    if year != "both": q = q[q.year == int(year)]
    skipped = int((q.status != "ok").sum())
    q = q[q.status == "ok"]
    v = q.net_pips.astype(float).values; n = len(v); w = v[v > 0]; l = v[v <= 0]
    a, z = map(pd.Timestamp, SPAN[year]); weeks = (z - a).days / 7; days = int(np.busday_count(a.date(), z.date()))
    s = q.stop_pips.astype(float).values
    return dict(trades=n, skipped=skipped, wins=len(w), losses=len(l), win_pct=round(100 * len(w) / n, 1) if n else "",
                net_pips=round(float(v.sum()), 1), yen=int(round(v.sum() * 100)), avg_win=round(float(w.mean()), 1) if len(w) else "",
                avg_loss=round(float(l.mean()), 1) if len(l) else "", net_wo_best5=round(float(np.sort(v)[:-5].sum()), 1) if n > 5 else 0.0,
                stop_med=round(float(np.median(s)), 1) if n else "", stop_max=round(float(s.max()), 1) if n else "",
                per_week=round(n / weeks, 2), per_day=round(n / days, 3))


def report():
    R = read("trades.csv")
    for name, sets in (("main", ("entry",)), ("dropped", ("K08", "rr", "G1"))):
        rows = []
        for s in sets:
            for g in GROUPS:
                for x in EXITS:
                    q = R[(R["set"] == s) & (R.exit == x)]
                    q = q[group_mask(q, g)]
                    if not len(q): continue
                    for y in SPAN: rows.append(dict(set=s, group=g, exit=x, year=y, **stats(q, y)))
        save(pd.DataFrame(rows), f"report_{name}.csv")


# ---------------- random baseline ----------------
def random_baseline(M=None):
    M = M or Market(load_minutes())
    R = read("trades.csv"); O = orders()
    O = O[O["set"] == "entry"].set_index("row")
    bucket = M.t.astype("datetime64[m]").astype(np.int64) // 5
    opens = np.flatnonzero(np.r_[True, np.diff(bucket) != 0])        # first minute of every M5 bar
    day = M.t[opens].astype("datetime64[D]")
    pools, out = {}, []
    for x in ("XA", "XB"):
        rng = np.random.default_rng([SEED, EXITS.index(x)])
        q = R[(R["set"] == "entry") & (R.exit == x) & (R.in_all == 1) & (R.status == "ok")]
        draws = {1: np.zeros(DRAWS), 2: np.zeros(DRAWS)}; real = {1: 0., 2: 0.}; n = {1: 0, 2: 0}
        for r in q.itertuples():
            o = O.loc[r.row]; sg = 1 if r.side == "buy" else -1
            i00 = int(np.searchsorted(M.t, np.datetime64(pd.Timestamp(r.time_utc)), "left"))
            e0 = float(M.side[sg]["entry"][i00]); risk = e0 - sg * o.stop; gain = sg * o.target1 - e0
            d = np.datetime64(r.time_utc[:10])
            if d not in pools:
                P = opens[np.searchsorted(day, d, "left"):np.searchsorted(day, d, "right")]
                pools[d] = [(i, w) for i, w in ((i, window(M, pd.Timestamp(M.t[i]))) for i in P) if w is not None]
            pool = pools[d]
            pick = rng.integers(0, len(pool), DRAWS); val = np.zeros(len(pool))
            for k in np.unique(pick):
                i, (i0, i1, late) = pool[k]; e = float(M.side[sg]["entry"][i0])
                val[k] = sim(M.side[sg], i0, i1, late, e, e - risk, e + gain, x)[0]
            draws[r.year] += val[pick]; real[r.year] += float(r.net_pips); n[r.year] += 1
        for y in (1, 2):
            v = draws[y]
            out.append(dict(group="ALL", exit=x, year=y, trades=n[y], real_net=round(real[y], 1), random_mean=round(float(v.mean()), 1),
                            random_p05=round(float(np.quantile(v, .05)), 1), random_p95=round(float(np.quantile(v, .95)), 1),
                            p=round((1 + int((v >= real[y] - 1e-9).sum())) / (DRAWS + 1), 4), draws=DRAWS))
    save(pd.DataFrame(out), "report_random.csv")


# ---------------- facts with / without ----------------
def facts():
    R = read("trades.csv"); O = orders()
    O = O[O["set"] == "entry"].set_index("row")
    O["K49_3plus"] = (O.K49_count >= 3).astype(int)
    rows = []
    for x in ("XA", "XB"):
        q = R[(R["set"] == "entry") & (R.exit == x) & (R.in_all == 1) & (R.status == "ok")]
        for fact in FACTS:
            val = O.loc[q.row, fact].astype(str).values
            for v in sorted(set(val)):
                for side, mask in (("with", val == v), ("without", val != v)):
                    g = q[mask]; a = stats(g, "both") if len(g) else None
                    rows.append(dict(fact=fact, value=v, side=side, exit=x, trades=len(g), win_pct=a["win_pct"] if a else "",
                                     net_pips=a["net_pips"] if a else 0, net_y1=round(float(g[g.year == 1].net_pips.sum()), 1),
                                     net_y2=round(float(g[g.year == 2].net_pips.sum()), 1)))
    save(pd.DataFrame(rows), "report_facts.csv")


# ---------------- cut-off check ----------------
def plain(m, T, sg, stop, target, x):
    """separate plain loop over minutes (already cut at the exit minute). -> net pips."""
    buy = sg > 0
    cols = [m[f"{s}{k}"].tolist() for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")]
    ts = list(m.t)
    i = next(k for k, t in enumerate(ts) if t >= T)
    end = deadline(ts[i])
    bo, bh, bl, bc, ao, ah, al, ac = cols
    e = max(ao[i], bo[i] + FLOOR) if buy else bo[i]
    one = e + (e - stop)
    if x == "XB": target = one
    two = x == "XC" and sg * (target - one) > 1e-9
    half = None; price = None; last = None
    while i < len(ts) and ts[i] < end:
        if buy: o, h, low, c = bo[i], bh[i], bl[i], bc[i]
        else: o, h, low, c = (max(a[i], b[i] + FLOOR) for a, b in ((ao, bo), (ah, bh), (al, bl), (ac, bc)))
        worst, best = (low, h) if buy else (h, low)
        level = e if half is not None else stop
        if sg * (worst - level) <= 1e-9 and not (half is not None and i == half):
            price = min(level, o) if buy else max(level, o); break
        if two and half is None and sg * (best - one) >= -1e-9: half = i
        if sg * (best - target) >= -1e-9: price = target; break
        last = c; i += 1
    if price is None: price = last
    p = 100 * sg * (price - e)
    if half is not None: p = (100 * sg * (one - e) + p) / 2
    return round(p - COST, 2)


def same(a, b):
    try: return abs(float(a) - float(b)) < 1e-9
    except ValueError: return a == b


def rebuild(m1, r):
    """entry facts rebuilt with every minute after the entry minute removed. -> list of differing columns."""
    sys.path.insert(0, str(HERE / "code"))
    import v3g
    T = pd.Timestamp(r["time_utc"]); end = T + pd.Timedelta("1min")
    sg = 1 if r["side"] == "buy" else -1
    c, res = v3g.run(m1[m1.t < end].reset_index(drop=True), end, only=(r["size"], r["type"]))
    hit = [q for q in res[(r["size"], r["type"])][0] if q["drop"] == "" and q["sg"] == sg and q["time_utc"] == T]
    if not hit: return ["entry not found"]
    new = pd.read_csv(io.StringIO(pd.DataFrame([v3g.fact_row(c, hit[0])]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0]
    return [k for k in new.index if not same(new[k], r[k])]


def cutoff(a, b):
    R = read("trades.csv")
    E = read("entries.csv", dtype=str, keep_default_na=False)
    ok = R[(R["set"] == "entry") & (R.status == "ok") & (R.in_all == 1) & (R.exit == "XA")]
    pick = np.sort(np.random.default_rng(SEED).choice(ok.row.values, min(20, len(ok)), replace=False))[a:b]
    m1 = load_minutes()
    rows = []
    for n, k in enumerate(pick, a):
        r = E.iloc[k].to_dict()
        diff = rebuild(m1, r)
        T = pd.Timestamp(r["time_utc"]); sg = 1 if r["side"] == "buy" else -1
        o = dict(n=n, time_jst=r["time_jst"], side=r["side"], entry_identical=not diff, differs="/".join(diff))
        for x in EXITS:
            t = R[(R["set"] == "entry") & (R.row == k) & (R.exit == x)].iloc[0]
            part = m1[(m1.t >= T) & (m1.t <= pd.Timestamp(t.exit_time_utc))].reset_index(drop=True)
            got = plain(part, T, sg, float(r["stop"]), float(r["target1"]), x)
            o[f"{x}_identical"] = abs(got - float(t.net_pips)) < .011
        rows.append(o); print(o, flush=True)
    save(pd.DataFrame(rows), f"report_cutoff_{a}.csv")


# ---------------- text ----------------
def yen(v):
    return f"{int(v):+,}円"


def line(r):
    if not r.trades: return f"0回(飛ばした {r.skipped})"
    return (f"{r.trades}回 {r.wins}勝{r.losses}敗 勝率{r.win_pct}% {r.net_pips:+.1f}pips {yen(r.yen)} / 平均勝ち{r.avg_win} 平均負け{r.avg_loss}"
            f" / 上位5回抜き{r.net_wo_best5:+.1f} / 損切り まん中{r.stop_med} 最大{r.stop_max} / 週{r.per_week}回 1日{r.per_day}回"
            + (f" / 飛ばした{r.skipped}" if r.skipped else ""))


def text():
    out = [BANNER, "実験。王道の検証ではありません。観測専用 / READY通知不可 / 売買未使用。",
           "USDJPY 2022-02-11..2024-01-31。2年とも何回も使った期間(きれいな試しではない)。費用0.5pips。1万通貨 1pips=100円。"]
    has = lambda n: (TABLES / n).is_file()
    name = {"1": "1年目", "2": "2年目", "both": "2年合計"}
    cuts = sorted(TABLES.glob("report_cutoff_*.csv"))
    if has("report_main.csv"):
        M = read("report_main.csv", dtype={"year": str}, keep_default_na=False)
        get = lambda g, x, y: next((r for r in M[(M.group == g) & (M.exit == x) & (M.year == y)].itertuples()), None)
        out += ["", "■ 判定(先に決めた線)"]
        P = read("report_random.csv") if has("report_random.csv") else None
        n = get("ALL", "XA", "both").trades
        if n < 100: out.append(f"ALL は {n}回。100回未満なので「回数不足」(数字がどうでも)。")
        a1, a2, ab = (get("ALL", "XA", y) for y in ("1", "2", "both"))
        p = {} if P is None else {r.year: r.p for r in P[P.exit == "XA"].itertuples()}
        money = a1.net_pips > 0 and a2.net_pips > 0 and ab.net_wo_best5 > 0 and len(p) == 2 and max(p.values()) <= .10
        out.append(f"お金(XA): 1年目{a1.net_pips:+.1f} 2年目{a2.net_pips:+.1f} 上位5回抜き(2年){ab.net_wo_best5:+.1f} "
                   + (f"でたらめ比べ p={p[1]} / {p[2]}" if p else "でたらめ比べ 未実行")
                   + (" → 未判定" if P is None else " → 線は" + ("超えた" if money else "超えない")) + ("(ただし回数不足)" if n < 100 else ""))
        b1, b2 = get("ALL", "XB", "1"), get("ALL", "XB", "2")
        win = all(r.trades and float(r.win_pct) >= 70 and r.net_pips > 0 for r in (b1, b2))
        out.append(f"勝率(XB): 1年目{b1.win_pct}% {b1.net_pips:+.1f}pips / 2年目{b2.win_pct}% {b2.net_pips:+.1f}pips → 線は"
                   + ("超えた" if win else "超えない") + ("(ただし回数不足)" if n < 100 else ""))
        out.append("回数の目標: 大きい波は週1回、小さい波は1日数回。")
        for x, label in (("XA", "利確1まで(資料)"), ("XB", "損切りと同じ幅で利確(AIの仮定)"), ("XC", "半分1倍・残り建値と利確1(AIの仮定)")):
            out += ["", f"■ {x} {label}"]
            for g in GROUPS:
                for y in SPAN:
                    r = get(g, x, y)
                    out.append(f"{g} {name[y]}: " + (line(r) if r else "0回"))
        if P is not None:
            out += ["", "■ でたらめ比べ(同じ日・同じ向き・同じ幅、1000回)"]
            out += [f"{r.exit} {r.year}年目: 本物{r.real_net:+.1f} でたらめ平均{r.random_mean:+.1f} (5%〜95% {r.random_p05:+.1f}〜{r.random_p95:+.1f}) p={r.p}"
                    for r in P.itertuples()]
    if has("report_dropped.csv"):
        D = read("report_dropped.csv", dtype={"year": str}, keep_default_na=False)
        out += ["", "■ 見送った物を同じ数え方で(比べるだけ)"]
        label = dict(K08="上の足が逆で見送り", rr="RR2未満で見送り", G1="最初の抜けでないので見送り")
        for r in D[(D.group == "ALL")].itertuples():
            if r.trades: out.append(f"{label[r.set]} {r.exit} {name[r.year]}: {r.trades}回 {r.wins}勝{r.losses}敗 勝率{r.win_pct}% {r.net_pips:+.1f}pips {yen(r.yen)}")
    if has("report_facts.csv"):
        F = read("report_facts.csv", keep_default_na=False)
        out += ["", "■ 条件ごと(ALL・2年。見るだけ。ここから決まりは選ばない)"]
        for (fact, v, x), g in F.groupby(["fact", "value", "exit"], sort=False):
            w = {r.side: r for r in g.itertuples()}
            s = lambda r: f"{r.trades}回" + (f" 勝率{r.win_pct}% {float(r.net_pips):+.1f}pips" if r.trades else "")
            out.append(f"{fact}={v} {x}: ある {s(w['with'])} / ない {s(w['without'])}")
    if cuts:
        C = pd.concat([read(f.name) for f in cuts])
        bad = C[~(C.entry_identical & C.XA_identical & C.XB_identical & C.XC_identical)]
        out += ["", f"■ 後ろを消した点検: {len(C)}件のうち違い {len(bad)}件(20件で完了)"]
    (TABLES / "REPORT.txt").write_text("\n".join(out) + "\n", encoding="utf-8")


def dry():
    O = orders()
    hole = O.time_utc.map(lambda t: meets_hole(pd.Timestamp(t)))
    for s, g in O.groupby("set", sort=False):
        print(s, "rows", len(g), "in ALL", int(g.in_all.sum()), "skipped (hole)", int(hole[g.index].sum()))
    print("would score", int((~hole).sum()), "rows x", len(EXITS), "exits. Nothing after an entry was read.")


def main(argv):
    step = argv[0] if argv else ""
    if step == "--dry": return dry()
    steps = dict(trades=trades, report=report, random=random_baseline, facts=facts)
    if step in steps: steps[step]()
    elif step == "cutoff": cutoff(int(argv[1]), int(argv[2]))
    else: sys.exit(__doc__)
    text()
    print("done:", step)


if __name__ == "__main__":
    main(sys.argv[1:])
