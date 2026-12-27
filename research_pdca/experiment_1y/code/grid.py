"""4つ目の実験(PLAN.md の fourth experiment)。出口の格子。王道の本番の成績ではない。
使い方: python grid.py         (格子と点検)
        python grid.py null SEED N OUT.npy  (偶然の数)
        python grid.py report A.npy B.npy"""
import sys

import numpy as np
import pandas as pd

import outcome as O
import run as R

sys.path.append(str(R.STUDY.parent / "deck_wave/code"))
import data as D  # noqa: E402  make と atr だけ使う(read_m1 は呼ばない)

ORIG = "元の一覧(反転の型+抜けた線)"
STOPS = ("list", "list1.5", "list2", "atr1", "atr2", "atr3")
TARGETS = ("0.3R", "0.5R", "0.75R", "1.0R", "10%", "20%", "33%")
TIMES = (12, 24, 48, None)
TNAMES = ("12", "24", "48", "none")
CELLS = [(s, t, x) for s in STOPS for t in TARGETS for x in TNAMES]
COSTS = (0.4, 1.0)
SPLIT = pd.Timestamp("2022-08-06")
NEVER = 10 ** 9
LADDERS = {"大2組": R.BIG, **{x: (x,) for x in R.SMALL}}


class Market:
    def __init__(self):
        m = R.read_m1()
        O.check_bars(m.t.values)
        self.t = m.t.values
        self.o, self.h, self.l, self.c = (m[x].values for x in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
        m1 = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))
        self.bars = {tf: D.make(m1, tf) for tf in ("M15", "M5", "M1")}
        self.tn = self.t.astype("datetime64[ns]")                     # 単位をそろえる(速さだけ)
        for b in self.bars.values():
            b.end = b.end.astype("datetime64[ns]")


def one(M, b, e, s, dstop, dtarget, short_spread=None):
    """入り1件の全マス。b.end[e] に b.c[e] で入る。戻り値 (gross_pips[168], risk_pips[168])。open は nan。
    short_spread: 点検用。売りの利確・損切りを spread ぶん下で触れる(pips は値段どおり)。"""
    entry, when = b.c[e], b.end[e]
    i = int(np.searchsorted(M.tn, when))
    atr = b.a[e]
    dist = np.array([dstop, 1.5 * dstop, 2 * dstop, atr, 2 * atr, 3 * atr])
    stop = np.round(entry - s * dist, 6)
    dist = s * (entry - stop)
    tdist = np.empty((6, 7))
    tdist[:, :4] = dist[:, None] * np.array([.3, .5, .75, 1.0])
    tdist[:, 4:] = dtarget * np.array([.10, .20, .33])
    target = np.round(entry + s * tdist, 6)
    shift = short_spread * O.PIP if (short_spread and s < 0) else 0.0
    # 向きをそろえる(売りは上下を逆に)
    st, tg = s * stop, s * target                                   # 売り: -S, -T
    st, tg = st + shift, tg + shift                                  # 点検: bid が spread ぶん手前/先で触れる
    n, L = len(M.t), 1024
    while True:
        j = min(n, i + L)
        hi, lo = (M.h[i:j], M.l[i:j]) if s > 0 else (-M.l[i:j], -M.h[i:j])
        up = np.maximum.accumulate(hi)
        down = np.maximum.accumulate(-lo)
        si = np.searchsorted(down, -st, side="left")
        ti = np.searchsorted(up, tg.ravel(), side="left").reshape(6, 7)
        m = j - i
        if j == n or (si < m).all() or (ti < m).all():
            break
        L *= 8
    si = np.where(si < m, i + si, NEVER)[:, None, None]
    ti = np.where(ti < m, i + ti, NEVER)[:, :, None]
    cut, tpx = np.full(4, NEVER), np.full(4, np.nan)
    for k, bars in enumerate(TIMES):
        if bars is not None and e + bars < len(b.end):
            cut[k] = np.searchsorted(M.tn, b.end[e + bars])
            tpx[k] = b.c[e + bars]
    first = np.minimum(si, ti)                                        # 6,7,1
    hit = first < cut[None, None, :]
    stop_px = stop[:, None, None]
    exit_px = np.where(hit, np.where(si <= ti, stop_px, target[:, :, None]),
                       np.where(cut < NEVER, tpx, np.nan)[None, None, :])
    gross = s * (exit_px - entry) / O.PIP
    if shift:                                                        # 時間切れは ask = bid + spread で買い戻す
        gross = np.where(hit, gross, gross - short_spread)
    risk = np.broadcast_to(dist[:, None, None] / O.PIP, gross.shape)
    return gross.ravel(), risk.ravel()


def load():
    d = pd.read_csv(R.T / "trades.csv", encoding="utf-8-sig", parse_dates=["time"])
    groups = []
    for source, name in ((ORIG, "元"), ("三角 near", "三角near"), ("三角 long2 両側", "三角long2")):
        for lad, members in LADDERS.items():
            x = R.first_per_opp(d[(d.source == source) & d.ladder.isin(members)])
            groups.append((name, lad, x.sort_values("time", kind="stable").reset_index(drop=True)))
    return groups


def index_of(M, r):
    b = M.bars[r.ladder.split(">")[1]]
    e = int(np.searchsorted(b.end, np.datetime64(r.time)))
    assert b.end[e] == np.datetime64(r.time) and abs(b.c[e] - r.entry) < 1e-6 and np.isfinite(b.a[e])
    return b, e


def matrix(M, x, picks=None, short_spread=None):
    g, k = np.empty((len(x), len(CELLS))), np.empty((len(x), len(CELLS)))
    for n, r in enumerate(x.itertuples()):
        s = 1 if r.side == "long" else -1
        b, e = index_of(M, r) if picks is None else picks[n]
        g[n], k[n] = one(M, b, e, s, s * (r.entry - r.stop), s * (r.target - r.entry), short_spread)
    return g, k


def agg(g, k, mask, cost, net_of=None):
    """mask の取引の、マスごとの n, wins, 合計pips, 合計R, 勝ちR, 負けR。net_of: 引く費用(点検で変える)。"""
    c = np.full(len(g), cost) if net_of is None else net_of
    net = g[mask] - c[mask, None]
    r = net / k[mask]
    done = np.isfinite(net)
    win = done & (net > 0)
    return dict(n=done.sum(0), wins=win.sum(0), pips=np.where(done, net, 0).sum(0), R=np.where(done, r, 0).sum(0),
                Rw=np.where(win, r, 0).sum(0), Rl=np.where(done & ~win, r, 0).sum(0))


def tiers(g, k, half1, short=None):
    """A, B, C の真偽[168] と eligible。short=(mask) なら売りの費用を引かない(点検)。"""
    A = B = C = eligible = np.ones(len(CELLS), bool)
    for cost in COSTS:
        net_of = None if short is None else np.where(short, 0.0, cost)
        for mask in (half1, ~half1):
            a = agg(g, k, mask, cost, net_of)
            pos = (a["pips"] > 0) & (a["R"] > 0)
            eligible = eligible & (a["n"] >= 10)
            C = C & pos
            A = A & pos & (a["wins"] >= 0.8 * a["n"] - 1e-9)
        a = agg(g, k, np.ones(len(g), bool), cost, net_of)
        B = B & (a["wins"] >= 0.8 * a["n"] - 1e-9)
    return dict(A=A & eligible, B=B & C & eligible, C=C & eligible, eligible=eligible)


def neighbours():
    orders = ((("list", "list1.5", "list2"), ("atr1", "atr2", "atr3")),
              (("0.3R", "0.5R", "0.75R", "1.0R"), ("10%", "20%", "33%")), (TNAMES,))
    idx = {c: n for n, c in enumerate(CELLS)}
    out = []
    for c in CELLS:
        near = []
        for dim, fams in enumerate(orders):
            for fam in fams:
                if c[dim] in fam:
                    p = fam.index(c[dim])
                    near += [idx[c[:dim] + (fam[q],) + c[dim + 1:]] for q in (p - 1, p + 1) if 0 <= q < len(fam)]
        out.append(near)
    return out


def runs(win, done):
    best = cur = 0
    for w, f in zip(win, done):
        if f:
            cur = 0 if w else cur + 1
            best = max(best, cur)
    return best


def full_row(g, k, half1, j, cost):
    net = g[:, j] - cost
    done = np.isfinite(net)
    v, r = net[done], net[done] / k[done, j]
    win = v > 0
    n, w = len(v), int(win.sum())
    lo, hi = O.wilson(w, n)
    aw, al = (r[win].mean() if w else np.nan), (-r[~win].mean() if n - w else np.nan)
    sv, sr = np.sort(v), np.sort(r)
    eq = np.r_[0, np.cumsum(v)]
    row = {"n": n, "open": int((~done).sum()), "wins": w, "win_rate": w / n if n else np.nan, "ci95_low": lo,
           "ci95_high": hi, "breakeven": al / (aw + al) if w and n - w else np.nan,
           "avg_R": r.mean() if n else np.nan, "total_R": r.sum(), "avg_pips": v.mean() if n else np.nan,
           "total_pips": v.sum(), "longest_losing_run": runs(net > 0, done),
           "worst_loss_pips": min(0.0, sv[0]) if n else np.nan, "max_drawdown_pips": (np.maximum.accumulate(eq) - eq).max(),
           "pips_without_best3": sv[:-3].sum(), "pips_without_worst3": sv[3:].sum(),
           "R_without_best3": sr[:-3].sum(), "R_without_worst3": sr[3:].sum(),
           "median_stop_pips": np.median(k[done, j]) if n else np.nan}
    for name, mask in (("h1", half1), ("h2", ~half1)):
        m = done & mask
        y = net[m]
        row.update({f"{name}_n": len(y), f"{name}_win_rate": (y > 0).mean() if len(y) else np.nan,
                    f"{name}_total_pips": y.sum(), f"{name}_total_R": (y / k[m, j]).sum()})
    return {a: round(float(b), 3) if isinstance(b, (float, np.floating)) else b for a, b in row.items()}


def verify(M, groups, matrices):
    """1つ目の walk と2つ目の表に合うこと。"""
    sweep = pd.read_csv(R.T / "target_sweep.csv", encoding="utf-8-sig")
    rng, checked = np.random.default_rng(1), 0
    for (method, lad, x), (g, k) in zip(groups, matrices):
        for n in rng.choice(len(x), min(8, len(x)), replace=False) if len(x) else []:
            r = x.iloc[n]
            s = 1 if r.side == "long" else -1
            b, e = index_of(M, r)
            for j, (sn, tn, xn) in enumerate(CELLS):
                dist = k[n, j] * O.PIP
                stop = round(r.entry - s * dist, 6)
                td = float(tn[:-1]) * dist if tn.endswith("R") else float(tn[:-1]) / 100 * s * (r.target - r.entry)
                target = round(r.entry + s * td, 6)
                w = O.walk(M.t, M.o, M.h, M.l, r.side, r.time, stop, target)
                end = None if xn == "none" or e + int(xn) >= len(b.end) else pd.Timestamp(b.end[e + int(xn)])
                if end is not None and (w["result"] == "open" or w["exit_time"] > end):
                    want = s * (b.c[e + int(xn)] - r.entry) / O.PIP
                elif w["result"] == "open":
                    want = np.nan
                else:
                    want = s * ((target if w["result"] == "win" else stop) - r.entry) / O.PIP
                assert np.isclose(g[n, j], want, atol=1e-4, equal_nan=True), (method, lad, n, CELLS[j], g[n, j], want)
                checked += 1
        name = {"元": ORIG, "三角near": "三角 near", "三角long2": "三角 long2 両側"}[method]
        lab = "大2組(同じ機会は1回)" if lad == "大2組" else lad
        old = sweep[(sweep.method == name) & (sweep.ladder == lab) & (sweep.target_R.astype(str) == "0.5")]
        if len(x):
            j = CELLS.index(("list", "0.5R", "none"))
            assert int((g[:, j] > 0).sum()) == int(old.wins.iloc[0]), (method, lad)
    return checked


def main():
    M = Market()
    groups = load()
    matrices = [matrix(M, x) for _, _, x in groups]
    print("verified cells", verify(M, groups, matrices))
    near = neighbours()
    days = pd.Series(M.t)
    days = days[(days >= O.START)]
    trading_days = (days + pd.Timedelta("2h")).dt.normalize()         # NY17時ごろで日を切る
    trading_days = trading_days[trading_days.dt.weekday < 5].nunique()
    weeks = (O.END - O.START).days / 7
    grid, best = [], []
    for (method, lad, x), (g, k) in zip(groups, matrices):
        if not len(x):
            continue
        half1 = (x.time < SPLIT).values
        t = tiers(g, k, half1)
        for j, (sn, tn, xn) in enumerate(CELLS):
            for cost in COSTS:
                grid.append(dict(method=method, ladder=lad, stop=sn, target=tn, time_stop=xn, cost=cost,
                                 eligible=bool(t["eligible"][j]), tier_A=bool(t["A"][j]), tier_B=bool(t["B"][j]),
                                 tier_C=bool(t["C"][j]), **full_row(g, k, half1, j, cost)))
        head = dict(method=method, ladder=lad, entries=len(x), per_week=round(len(x) / weeks, 2),
                    per_day=round(len(x) / trading_days, 2), eligible_cells=int(t["eligible"].sum()),
                    A_cells=int(t["A"].sum()), B_cells=int(t["B"].sum()), C_cells=int(t["C"].sum()))
        tier = next((n for n in "ABC" if t[n].any()), None)
        if tier is None:
            best.append(dict(head, tier="none"))
            continue
        worst = np.min([agg(g, k, mask, 1.0)["R"] / np.maximum(agg(g, k, mask, 1.0)["n"], 1)
                        for mask in (half1, ~half1)], axis=0)
        j = max(np.flatnonzero(t[tier]), key=lambda j: (sum(t[tier][q] for q in near[j]), worst[j]))
        region = [q for q in near[j]]
        short = (x.side == "short").values
        for cost in COSTS:
            row = full_row(g, k, half1, j, cost)
            nb = [full_row(g, k, half1, q, cost) for q in region]
            gs, ks = matrix(M, x, short_spread=cost)
            net_of = np.where(short, 0.0, cost)
            chk = agg(gs, ks, np.ones(len(x), bool), cost, net_of)
            h = [agg(gs, ks, mask, cost, net_of) for mask in (half1, ~half1)]
            best.append(dict(head, tier=tier, stop=CELLS[j][0], target=CELLS[j][1], time_stop=CELLS[j][2], cost=cost,
                             neighbours=len(region), neighbours_same_tier=int(sum(t[tier][q] for q in region)),
                             neighbours_C=int(sum(t["C"][q] for q in region)),
                             nb_win_min=min(r["win_rate"] for r in nb), nb_win_max=max(r["win_rate"] for r in nb),
                             nb_pips_min=min(r["total_pips"] for r in nb), nb_pips_max=max(r["total_pips"] for r in nb),
                             **row, shorts=int(short.sum()),
                             askcheck_win_rate=round(float(chk["wins"][j] / chk["n"][j]), 3),
                             askcheck_total_pips=round(float(chk["pips"][j]), 1),
                             askcheck_h1_pips=round(float(h[0]["pips"][j]), 1),
                             askcheck_h2_pips=round(float(h[1]["pips"][j]), 1)))
        # A の全マスの点検
        if t["A"].any():
            still = tiers(*matrix(M, x, short_spread=0.4), half1, short)["A"]
            print(method, lad, "A", int(t["A"].sum()), "A after ask check(0.4 spread, both cost rows)", int((still & t["A"]).sum()),
                  [CELLS[q] for q in np.flatnonzero(t["A"])])
    pd.DataFrame(grid).to_csv(R.T / "exit_grid.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(best).to_csv(R.T / "exit_best.csv", index=False, encoding="utf-8-sig")
    print("trading_days", trading_days, "weeks", round(weeks, 1))
    pd.set_option("display.width", 250)
    print(pd.DataFrame(best).to_csv(index=False))


def null(seed, reps, out):
    M = Market()
    groups = load()
    rng = np.random.default_rng(seed)
    pools = {}
    for tf, b in M.bars.items():
        end = pd.DatetimeIndex(b.end)
        ok = (end >= O.START) & (end < O.END) & np.isfinite(b.a)
        half = np.asarray(end < SPLIT)
        for h1 in (True, False):
            for hour in range(24):
                pools[tf, h1, hour] = np.flatnonzero(ok & (half == h1) & (end.hour == hour))
    res = np.zeros((reps, len(groups), 3), int)
    for rep in range(reps):
        for gi, (_, _, x) in enumerate(groups):
            if len(x) < 20:                                          # 前半後半 10 件に届かない
                continue
            picks = []
            for r in x.itertuples():
                tf = r.ladder.split(">")[1]
                pool = pools[tf, r.time < SPLIT, r.time.hour]
                picks.append((M.bars[tf], int(pool[rng.integers(len(pool))])))
            g, k = matrix(M, x, picks=picks)
            t = tiers(g, k, (x.time < SPLIT).values)
            res[rep, gi] = [t[n].sum() for n in "ABC"]
    np.save(out, res)


def report(files):
    res = np.concatenate([np.load(f) for f in files])
    grid = pd.read_csv(R.T / "exit_grid.csv", encoding="utf-8-sig")
    grid = grid[grid.cost == 0.4]
    rows = []
    groups = [(m, l) for m, l, _ in load()]
    real = np.array([[grid[(grid.method == m) & (grid.ladder == l)][f"tier_{n}"].sum() for n in "ABC"] for m, l in groups])
    everything = [("全部", "全部", res.sum(1), real.sum(0))]
    orig = [i for i, (m, _) in enumerate(groups) if m == "元"]
    everything.append(("元", "全部", res[:, orig].sum(1), real[orig].sum(0)))
    for name, lad, sims, obs in [(m, l, res[:, i], real[i]) for i, (m, l) in enumerate(groups)] + everything:
        for a, n in enumerate("ABC"):
            v = sims[:, a]
            rows.append(dict(method=name, ladder=lad, tier=n, real=int(obs[a]), null_mean=round(v.mean(), 2),
                             null_p95=float(np.percentile(v, 95)), null_share_any=round((v > 0).mean(), 3),
                             p_null_ge_real=round((v >= obs[a]).mean(), 3) if obs[a] else 1.0, reps=len(v)))
    out = pd.DataFrame(rows)
    out.to_csv(R.T / "exit_chance.csv", index=False, encoding="utf-8-sig")
    print(out[(out.real > 0) | (out.null_mean > 0)].to_csv(index=False))


if __name__ == "__main__":
    if sys.argv[1:2] == ["null"]:
        null(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif sys.argv[1:2] == ["report"]:
        report(sys.argv[2:])
    else:
        main()
