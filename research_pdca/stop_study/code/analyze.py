"""Outcomes (experiment window only). Writes ../tables/."""
from lib import *

NR = 1000
T_ = STUDY / "tables"
save = lambda t, n: t.to_csv(T_ / n, index=False, encoding="utf-8-sig", float_format="%.4f")
q = lambda x, p: float(np.nanquantile(x, p)) if np.isfinite(x).any() else np.nan


def main():
    w = W(); mk = w.mk; N = w.N
    d = pd.read_pickle(SCR / "levels.pkl")
    d["i"] = np.searchsorted(w.T, d.time.values.astype("datetime64[ns]"))
    assert (d.i < N).all()
    rng = np.random.default_rng(85)
    state = {tf: (mk.bars(tf).end, mk.state(tf, S.P["kd"])[0]) for tf in ("D", "H4")}

    def actual(g, stop, close, tf):
        net = np.empty(len(g)); x = np.empty(len(g), np.int64); k = np.empty(len(g), int)
        for s in (1, -1):
            m = (g.s == s).values
            if m.any():
                net[m], x[m], k[m] = w.trade(s, tf, g.i.values[m], g.e.values[m], stop[m], g.target.values[m], close)
        return net, x, k

    where, wick, mae, alt, trades, shuf_rows = [], [], [], [], [], []
    rand_tot = np.full((len(ALTS), len(LADDERS), 2, NR), np.nan)
    real_tot = np.full((len(ALTS), len(LADDERS), 2), np.nan)
    for li, lad in enumerate(LADDERS):
        g = d[d.ladder == lad].reset_index(drop=True)
        tf = g.tf[0]; n = len(g); s = g.s.values
        ds0 = s * (g.ref - g.lv_cur).values
        rrT = s * (g.target - g.ref).values
        net0, x0, k0 = actual(g, g.lv_cur.values, False, tf)
        H = int(np.median((x0 - g.i.values + 1)[k0 > 0]))
        # ---- 1. where
        hp = ds0 / P; ha = ds0 / g.atr.values; hf = ds0 / g.height.values
        row = dict(ladder=lad, n=n, usual_hold_min=H, spread_pips=g.spread.median() / P)
        for nm, v in (("pips", hp), ("atr", ha), ("of_height", hf), ("target_over_stop", rrT / ds0)):
            row.update({f"{nm}_p25": q(v, .25), f"{nm}_med": q(v, .5), f"{nm}_p75": q(v, .75)})
        row["n_with_height"] = int(np.isfinite(hf).sum())
        row.update({f"behind: {k}": v for k, v in g.behind.value_counts().items()})
        where.append(row)
        # random bars
        bars = mk.bars(tf); E = pd.DatetimeIndex(bars.end)
        at = {t: np.where(np.searchsorted(state[t][0], bars.end, side="right") > 0,
              state[t][1][np.maximum(np.searchsorted(state[t][0], bars.end, side="right") - 1, 0)], 0) for t in state}
        re_ = np.empty((NR, n), np.int64)
        for y in (1, 2):
            lo, hi = (pd.Timestamp("2022-02-11"), MID) if y == 1 else (MID, pd.Timestamp("2024-02-01"))
            ok = np.asarray((E >= lo) & (E < hi - pd.Timedelta("1min")))
            for side in (1, -1):
                m = (g.year.values == y) & (s == side)
                if m.any():
                    pool = np.flatnonzero(ok & (at["D"] == side) & (at["H4"] == side))
                    re_[:, m] = pool[rng.integers(len(pool), size=(NR, m.sum()))]
        ri = np.searchsorted(w.T, bars.end[re_]); rref = bars.c[re_]

        def random(dist, close):
            net = np.empty((NR, n)); x = np.empty((NR, n), np.int64); k = np.empty((NR, n), int)
            for side in (1, -1):
                m = s == side
                if m.any():
                    sh = (NR, int(m.sum()))
                    stop = rref[:, m] - side * dist[m]; tgt = rref[:, m] + side * rrT[m]
                    a, b, c_ = w.trade(side, tf, ri[:, m].ravel(), re_[:, m].ravel(), stop.ravel(), tgt.ravel(), close)
                    net[:, m], x[:, m], k[:, m] = a.reshape(sh), b.reshape(sh), c_.reshape(sh)
            return net, x, k

        def after_stop(i, x, k, side, stop, tgt):
            """of stopped trades: target touched by i+2H / x+2H / i+5H, overshoot (pips) for the first."""
            m = k == 1
            res = {}
            over = np.full(len(i), np.nan)
            for nm, end in (("2H_entry", i + 2 * H), ("2H_stop", x + 2 * H), ("5H_entry", i + 5 * H)):
                hit = np.zeros(len(i), bool)
                for sd in (1, -1):
                    mm = m & (side == sd)
                    if mm.any():
                        xt, worst = w.touch(sd, x[mm], tgt[mm], np.minimum(np.maximum(end[mm], x[mm]), N))
                        hit[mm] = xt >= 0
                        if nm == "2H_entry":
                            over[np.flatnonzero(mm)[xt >= 0]] = sd * (stop[mm][xt >= 0] - worst[xt >= 0]) / P
                res[nm] = hit
            return res, over

        # ---- MAE with no stop
        def excursion(i, side, ref, level):
            hit = np.zeros(len(i), bool); worst = np.full(len(i), np.nan)
            for sd in (1, -1):
                m = side == sd
                if m.any():
                    xt, wo = w.touch(sd, i[m], level[m], np.minimum(i[m] + 5 * H, N))
                    hit[m] = xt >= 0; worst[m] = wo
            return hit, side * (ref - worst) / P      # adverse pips from the signal close

        R_i, R_s, R_ref = ri.ravel(), np.tile(s, NR), rref.ravel()
        marks = dict(R1=ds0, R2=2 * ds0, list=rrT)
        exc = {}
        for nm, dist in marks.items():
            hit, adv = excursion(g.i.values, s, g.ref.values, g.ref.values + s * dist)
            rhit, radv = excursion(R_i, R_s, R_ref, R_ref + R_s * np.tile(dist, NR))
            exc[nm] = (hit, adv, rhit, radv)
            a_, hh = adv[hit] / (g.atr.values[hit] / P), adv[hit] / (g.height.values[hit] / P)
            row = dict(ladder=lad, reached=nm, n=n, winners=int(hit.sum()), random_reach_share=rhit.mean(), share=hit.mean())
            for u, v in (("pips", adv[hit]), ("atr", a_), ("of_height", hh)):
                row.update({f"{u}_p{int(p*100)}": q(v, p) for p in (.5, .75, .9, .95)})
            mae.append(row)

        # ---- alternatives
        for ai, name in enumerate(ALTS):
            close = name == "close"
            stop = g["lv_" + name].values
            dist = s * (g.ref.values - stop)
            net, x, k = actual(g, stop, close, tf)
            rnet, rx, rk = random(dist, close)
            got, over = after_stop(g.i.values, x, k, s, stop, g.target.values)
            rgot, _ = after_stop(R_i, rx.ravel(), rk.ravel(), R_s, R_ref - R_s * np.tile(dist, NR),
                                 R_ref + R_s * np.tile(rrT, NR))
            # width shuffle
            sh = np.empty((NR, n))
            unit = dist / g.atr.values
            perm = np.empty((NR, n))
            for y in (1, 2):
                m = g.year.values == y
                perm[:, m] = rng.permuted(np.tile(unit[m], (NR, 1)), axis=1)
            sdist = perm * g.atr.values
            for side in (1, -1):
                m = s == side
                if m.any():
                    a, _, _ = w.trade(side, tf, np.tile(g.i.values[m], NR), np.tile(g.e.values[m], NR),
                                      (g.ref.values[m] - side * sdist[:, m]).ravel(), np.tile(g.target.values[m], NR), close)
                    sh[:, m] = a.reshape(NR, int(m.sum()))
            t = g[["ladder", "side", "time", "etype", "pattern", "year", "ref", "target", "behind"]].copy()
            t["alt"], t["stop"], t["fallback"], t["net"], t["kind"] = name, stop, g["fb_" + name], net, k
            t["exit_time"] = pd.to_datetime(np.where(x >= 0, w.T[np.maximum(x, 0)], np.datetime64("NaT", "ns")))
            t["stopped_then_target"], t["overshoot_pips"] = got["2H_entry"].astype(int), over
            trades.append(t)
            for y in (1, 2):
                m = g.year.values == y
                v = net[m][np.isfinite(net[m])]
                rt = np.nansum(rnet[:, m], axis=1); st = np.nansum(sh[:, m], axis=1)
                rand_tot[ai, li, y - 1] = rt; real_tot[ai, li, y - 1] = v.sum()
                row = dict(ladder=lad, alt=name, year=y, entries=int(m.sum()), n=len(v), open=int(m.sum()) - len(v),
                           fallback=int(g["fb_" + name][m].sum()), stop_pips_med=np.median(dist[m]) / P,
                           stop_atr_med=np.median(unit[m]), win=(v > 0).mean(), exp_pips=v.mean(), total=v.sum(),
                           total_extra06=v.sum() - 0.6 * len(v),
                           rand_win=np.nanmean(np.where(np.isfinite(rnet[:, m]), rnet[:, m] > 0, np.nan)),
                           rand_exp=np.nansum(rnet[:, m]) / np.isfinite(rnet[:, m]).sum(), rand_total=rt.mean(),
                           rand_total_p95=np.quantile(rt, .95), p_rand=(rt >= v.sum()).mean(),
                           shuf_total=st.mean(), p_shuf=(st >= v.sum()).mean())
                for hz, (hit, adv, rhit, radv) in exc.items():
                    worst_dist = adv[m][hit[m]] * P
                    row[f"saved_{hz}"] = (worst_dist < dist[m][hit[m]]).mean() if hit[m].any() else np.nan
                    mm = np.tile(m, NR) & rhit
                    row[f"rand_saved_{hz}"] = (radv[mm] * P < np.tile(dist, NR)[mm]).mean() if mm.any() else np.nan
                lose = m & (k == 1)
                row["stopped"] = int(lose.sum())
                for hz in got:
                    row[f"then_target_{hz}"] = got[hz][lose].mean() if lose.any() else np.nan
                    rl = np.tile(m, NR) & (rk.ravel() == 1)
                    row[f"rand_then_target_{hz}"] = rgot[hz][rl].mean()
                alt.append(row)
            if name == "cur":
                for y in (1, 2, 0):
                    m = (g.year.values == y) if y else np.ones(n, bool)
                    lose = m & (k == 1); hit = lose & got["2H_entry"]
                    o = over[hit]
                    short = lose & (s < 0)
                    spread_only = 0
                    for j in np.flatnonzero(short):
                        spread_only += mk.m1h[x[j]] < stop[j]
                    row = dict(ladder=lad, year=y or "both", losers=int(lose.sum()), then_target_2H=int(hit.sum()),
                               share=got["2H_entry"][lose].mean(), share_2H_after_stop=got["2H_stop"][lose].mean(),
                               share_5H=got["5H_entry"][lose].mean(), over_p25=q(o, .25), over_med=q(o, .5),
                               over_p75=q(o, .75), over_p90=q(o, .9), over_atr_med=q(o / (g.atr.values[hit] / P), .5),
                               short_losers=int(short.sum()), short_stopped_by_spread_only=int(spread_only))
                    for lim in (1, 2, 3, 5):
                        row[f"over_le_{lim}pips"] = int((o <= lim).sum())
                    wick.append(row)
        print(lad, "H", H, flush=True)
    save(pd.DataFrame(where), "where.csv"); save(pd.DataFrame(wick), "wick.csv"); save(pd.DataFrame(mae), "mae.csv")
    A = pd.DataFrame(alt); save(A, "alternatives.csv")
    save(pd.concat(trades), "trades.csv")
    # chance: each random set treated as if it were the real one
    mean = rand_tot.mean(axis=3, keepdims=True)
    rows = []
    for nm, rule, rr in (("beats random mean both years", lambda t: t > mean, None),
                         ("positive and beats random mean both years", lambda t: (t > mean) & (t > 0), None),
                         ("beats random 95% point both years", lambda t: t > np.quantile(rand_tot, .95, axis=3, keepdims=True), None)):
        luck = rule(rand_tot).all(axis=2).sum(axis=(0, 1))
        real = rule(real_tot[..., None]).all(axis=2)[..., 0]
        cells = [f"{ALTS[a]} {LADDERS[l]}" for a, l in zip(*np.nonzero(real))]
        rows.append(dict(rule=nm, cells=len(ALTS) * len(LADDERS), real=int(real.sum()), luck_mean=luck.mean(), luck_p95=np.quantile(luck, .95),
                         p=(luck >= real.sum()).mean(), which="; ".join(cells)))
    save(pd.DataFrame(rows), "chance.csv")
    print(pd.DataFrame(rows).to_string())


main()
