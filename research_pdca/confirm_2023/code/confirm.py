"""確認の本番。1 回だけ走らせる。"""
from common import *
sys.path.append(str(ROOT / "research_pdca/deck_wave/code"))
import data as D, scan as S

assert not (OUT / "summary.csv").exists(), "もう数えた。2 回目は走らせない"
mk = Mk(load())
d = pd.read_csv(OUT / "entries.csv", encoding="utf-8-sig", parse_dates=["time"])
m1 = mk.M.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))[["t", "o", "h", "l", "c", "ac"]]
dm = D.Market(m1=m1)
state = {tf: (dm.bars(tf).end, dm.state(tf, S.P["kd"])[0]) for tf in ("D", "H4")}
days = pd.Series(mk.M.t[(mk.M.t >= START)])
days = (days + pd.Timedelta("2h")).dt.normalize()
trading_days = days[(days.dt.weekday < 5) & (days < END)].nunique()
weeks = (END - START).days / 7
MID = pd.Timestamp("2023-08-01")


def wilson(w, n, z=1.959964):
    p = w / n
    q = 1 + z * z / n
    m = (p + z * z / (2 * n)) / q
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / q
    return m - h, m + h


summ, losses, trades = [], [], []
rng = np.random.default_rng(7)
for form, (tf, sm, tfn, ts, lads) in FORMS.items():
    x0 = pick(d, lads)
    ends, cl = mk.bars[tf]
    E = pd.DatetimeIndex(ends)
    ok = np.asarray((E >= START) & (E < END - pd.Timedelta("1min")))
    at = {t: np.where(np.searchsorted(state[t][0], ends, side="right") > 0,
                      state[t][1][np.maximum(np.searchsorted(state[t][0], ends, side="right") - 1, 0)], 0) for t in state}
    pool = {s: np.flatnonzero(ok & (at["D"] == s) & (at["H4"] == s)) for s in (1, -1)}
    pars = []
    for r in x0.itertuples():
        s = 1 if r.side == "long" else -1
        ds = sm * s * (r.entry - r.stop)
        pars.append((s, ds, tfn(ds, s * (r.target - r.entry))))
    for reading, extra in (("a", 0.0), ("b", 0.6)):
        t = run(mk, x0, form, extra).sort_values("time", kind="stable")
        trades.append(t.assign(form=form, reading=reading))
        v = t.dropna(subset=["net"])
        net = v.net.values
        n, w = len(net), int((net > 0).sum())
        lo, hi = wilson(w, n)
        streak = cur = 0
        for q in net:
            cur = 0 if q > 0 else cur + 1
            streak = max(streak, cur)
        # でたらめな時刻(日足と4時間足が向きに合う所)、同じ出口
        W, Tot = [], []
        for _ in range(500):
            y = []
            for s, ds, dt in pars:
                e = int(pool[s][rng.integers(len(pool[s]))])
                y.append(mk.trade(tf, ends[e], s, cl[e], ds, dt, ts, extra)[0])
            y = np.array(y)
            y = y[np.isfinite(y)]
            W.append((y > 0).mean())
            Tot.append(y.sum())
        W, Tot = np.array(W), np.array(Tot)
        h1 = v.time < MID
        summ.append(dict(form=form, reading=reading, entries=len(t), n=n, wins=w, losses=n - w, unresolved=len(t) - n,
                         win_rate=w / n, ci_low=lo, ci_high=hi, total_pips=net.sum(),
                         h1_n=int(h1.sum()), h1_wins=int((v.net[h1] > 0).sum()), h1_pips=v.net[h1].sum(),
                         h2_n=int((~h1).sum()), h2_wins=int((v.net[~h1] > 0).sum()), h2_pips=v.net[~h1].sum(),
                         worst=net.min(), losing_run=streak, without_best3=np.sort(net)[:-3].sum(),
                         mean_win=net[net > 0].mean(), mean_loss=net[net <= 0].mean() if n > w else np.nan,
                         per_week=len(t) / weeks, per_day=len(t) / trading_days,
                         rand_win=W.mean(), rand_win_p5=np.quantile(W, .05), rand_win_p95=np.quantile(W, .95),
                         rand_total=Tot.mean(), rand_total_p95=np.quantile(Tot, .95),
                         p_win=np.mean(W >= w / n - 1e-9), p_total=np.mean(Tot >= net.sum())))
        losses.append(v[v.net <= 0].assign(form=form, reading=reading))
out = pd.DataFrame(summ)
pd.concat(trades).to_csv(OUT / "trades.csv", index=False, encoding="utf-8-sig")
pd.concat(losses).to_csv(OUT / "losses.csv", index=False, encoding="utf-8-sig")
out.round(3).to_csv(OUT / "summary.csv", index=False, encoding="utf-8-sig")
for r in out.round(3).to_dict("records"):
    print(r)
main = out[out.form == "H1>M5(主)"].set_index("reading")
passed = (main.win_rate >= 0.8).all() and main.total_pips["b"] > 0
print("判定:", "確かめられた" if passed else "確かめられなかった", "trading_days", trading_days, "weeks", round(weeks, 1))
L = pd.concat(losses)
print(L[L.reading == "a"][["form", "time", "side", "etype", "pattern", "kind", "stop_pips", "target_pips", "net", "exit_time"]].to_string(index=False))
