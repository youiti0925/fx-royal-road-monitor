"""python -B prep.py TMPDIR : per-trade numbers of the 51 ALL entries (exit XA) -> ../tables/review.csv, plus a drawing bundle in TMPDIR.
Pictures-only review (実験; observation only). No rule is changed. Development years only (v3 loader)."""
import pickle, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
V = ROOT / "research_pdca/v3_count"
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(V)
sys.path.insert(0, str(V / "code"))
import v3g                                                # noqa: E402
import score                                              # noqa: E402  (read only: Market = same prices as the scored run)
from v3g import np, pd, JST                               # noqa: E402

H = pd.Timedelta("1h")
m1 = v3g.load()
assert m1.t.max() < pd.Timestamp("2024-02-01")
M = score.Market(m1)
c, res = v3g.run(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
d = c.d
E = pd.read_csv(V / "tables/entries.csv", comment="#"); E = E[E.in_all == 1].sort_values("time_utc").reset_index(drop=True)
T = pd.read_csv(V / "tables/trades.csv", comment="#"); T = T[(T["set"] == "entry") & (T.in_all == 1)]
recs = {}
for g, (L, _) in res.items():
    for r in L:
        if r["drop"] == "":
            recs[(r["size"], r["type"], "buy" if r["sg"] > 0 else "sell", str(r["time_utc"])[:19])] = r

rows, bundle, nl, nw = [], [], 0, 0
for e in E.to_dict("records"):
    r = recs[(e["size"], e["type"], e["side"], e["time_utc"])]
    assert abs(r["line"] - e["line"]) < 1e-6 and abs(r["stop"] - e["stop"]) < 1e-6 and abs(r["target1"] - e["target1"]) < 1e-6
    q = T[(T["size"] == e["size"]) & (T.type == e["type"]) & (T.side == e["side"]) & (T.time_utc == e["time_utc"])].set_index("exit")
    assert len(q) == 3
    a, b = q.loc["XA"], q.loc["XB"]
    sg = r["sg"]; S = M.side[sg]
    et = pd.Timestamp(e["time_utc"]); i0 = int(np.searchsorted(M.t, np.datetime64(et)))
    xt = pd.Timestamp(a.exit_time_utc); ix = int(np.searchsorted(M.t, np.datetime64(xt)))
    ent = float(S["entry"][i0]); stop = sg * float(a.stop); risk = ent - stop
    assert abs(sg * ent - float(a.entry_fill)) < 6e-4
    win = float(a.net_pips) > 0
    if win: nw += 1; name = f"W{nw:02d}"
    else: nl += 1; name = f"L{nl:02d}"
    # favourable before the stop: the stop minute itself is not counted (same minute = stop)
    hi = S["fav"][i0:ix + 1] if a.reason != "stop" else S["fav"][i0:ix]
    mfe = max(0.0, 100 * (float(hi.max()) - ent)) if len(hi) else 0.0
    mae = 100 * (ent - float(S["adv"][i0:ix + 1].min()))
    end = pd.Timestamp(M.t[-1])

    def after(h):
        t = et + h * H
        if t > end: return ""
        j = int(np.searchsorted(M.t, np.datetime64(t))) - 1
        return round(100 * (float(S["cl"][j]) - ent), 1)

    j24 = int(np.searchsorted(M.t, np.datetime64(et + 24 * H)))
    mae24 = 100 * (ent - float(S["adv"][i0:j24].min()))
    hit1r = hit_t = ""
    if not win:
        z = int(np.searchsorted(M.t, np.datetime64(xt + 24 * H), "right"))
        later = S["fav"][ix + 1:z]
        hit1r = int(len(later) > 0 and later.max() >= ent + risk - 1e-9)
        hit_t = int(len(later) > 0 and later.max() >= sg * float(a.target) - 1e-9)
    k = r["sign_bar"]
    n1 = int(np.searchsorted(d.end["H1"], d.end["M5"][k], "right"))
    atr5 = 100 * float(d.a[k]); atr1 = 100 * float(c.X["atr"]["H1"][n1 - 1])
    sess = e["session"]
    o = dict(name=name, result="win" if win else "loss", size=e["size"], type=e["type"], side=e["side"], time_utc=e["time_utc"], time_jst=e["time_jst"],
             line=e["line"], entry_fill=float(a.entry_fill), stop=float(a.stop), target1=float(a.target), plus1R=round(sg * (ent + risk), 3),
             stop_pips=float(a.stop_pips), rr=e["rr"], XA_pips=float(a.net_pips), XB_pips=float(b.net_pips), XA_reason=a.reason,
             exit_time_utc=a.exit_time_utc, exit_time_jst=str(xt + JST)[:16], exit_price=float(a.exit_price), minutes_to_exit=int((xt - et) / pd.Timedelta("1min")),
             mfe_pips_before_exit=round(mfe, 1), mfe_R=round(mfe / (100 * risk), 2), mae_pips_until_exit=round(mae, 1), mae_pips_24h=round(mae24, 1),
             after_1h_pips=after(1), after_4h_pips=after(4), after_24h_pips=after(24), spread_pips=e["spread_pips"],
             m5_atr_pips=round(atr5, 1), stop_over_m5_atr=round(float(a.stop_pips) / atr5, 2), h1_atr_pips=round(atr1, 1),
             sign_body_over_m5_atr=e["K41_body_atr"], k41_name=e["K41_names"] if isinstance(e["K41_names"], str) else "名前なし",
             k36_held=int(e["K36_touches"]), session=sess, later24h_plus1R=hit1r, later24h_target1=hit_t)
    rows.append(o)
    dtf = v3g.DTF[r["size"]]
    pbar = r["fbar"] + 1 + int(np.argmin(sg * (d.l if sg > 0 else d.h)[r["fbar"] + 1:k + 1]))
    qt = c.X["M5"].t.iat[r["q"]] if r["type"] == "pattern" else c.X[r["line_tf"]].t.iat[r["q"]]
    bundle.append(dict(o, sg=sg, brk=int(r["brk"]), sign_bar=int(k), line_tf=r["line_tf"], kind=r["kind"], data_end=str(end),
                       legS=float(r["S"]), legF=float(r["F"]), legS_t=c.X[dtf].t.iat[r["leg"]["s"]], legF_t=c.X["M5"].t.iat[r["fbar"]],
                       pb=float((d.l if sg > 0 else d.h)[pbar]), pb_t=c.X["M5"].t.iat[pbar], line_t=qt))
R = pd.DataFrame(rows)
with open(HERE / "tables/review.csv", "w", encoding="utf-8") as f:
    f.write(f"# {BANNER}\n# 実験・負けた回の見直し。観測専用 / READY通知不可 / 売買未使用。\n"); R.to_csv(f, index=False)
keep = ["t", "end", "o", "h", "l", "c"]
with open(Path(sys.argv[1]) / "bundle.pkl", "wb") as f:
    pickle.dump(dict(trades=bundle, M5=c.X["M5"][keep], H1=c.X["H1"][keep]), f)
print(R[["name", "time_jst", "XA_pips", "minutes_to_exit", "mfe_R", "stop_over_m5_atr", "later24h_plus1R", "later24h_target1"]].to_string(index=False))
L = R[R.result == "loss"]
print("median stop/atr all", R.stop_over_m5_atr.median(), "losses", L.stop_over_m5_atr.median(), "later+1R", int(L.later24h_plus1R.sum()), "later target", int(L.later24h_target1.sum()), len(L))
