"""python -B tally.py : totals (run after pics.py). 実験; study_gate has not passed. Rules: ../PREREG.md"""
from tp import *

TB = HERE / "tables"
EXITS = ("X0", "P1-full", "P1-half", "P2", "P3")


def row(tf, y, name, v):
    P, g = v[:, 0], v[:, 1]; win, loss = P[P > 0], P[P <= 0]
    return dict(frame=tf, year=y, rule=name, rides=len(P), wins=len(win), losses=len(loss), win_pct=round(100 * len(win) / len(P), 1),
                pips=round(P.sum()), yen=round(P.sum() * 100), avg_win=round(win.mean(), 1), avg_loss=round(loss.mean(), 1),
                given_back=round(g.sum()))


def main():
    X = TP(); rng = np.random.default_rng(117); rows, rides, ctl = [], [], []
    for (tf, y), rs in X.rides.items():
        res = [X.results(r) for r in rs]
        opts = [X.control(r) for r in rs]
        D = np.empty((1000, len(rs), 2))
        for k, (r, o) in enumerate(zip(rs, opts)):
            D[:, k] = o[rng.integers(len(o), size=1000)]
        x0 = np.array([r["x0"] for r in rs])
        dist = {"R": D, "R-half": (D + x0[None]) / 2}
        for name, d in dist.items():
            each = pd.DataFrame([row(tf, y, name, v) for v in d])
            m = each.mean(numeric_only=True).round(1).to_dict()
            tot = d[:, :, 0].sum(1)
            ctl.append(dict(m, frame=tf, year=y, rule=name, pips_p5=round(np.percentile(tot, 5)), pips_p95=round(np.percentile(tot, 95)),
                            rides_with_no_profit_bar=sum(not any(q["open"] > 0 for q in r["rows"]) for r in rs)))
        has = [r for r in rs if r["L1"]]
        dist_atr = [r["side"] * (r["L1"]["price"] - r["entry"]) / r["atr"] for r in has]
        for name in EXITS:
            z = row(tf, y, name, np.array([q[name] for q in res]))
            total = sum(q[name][0] for q in res)
            for c, d in dist.items():
                tot = d[:, :, 0].sum(1)
                if name != "X0":
                    z["p_vs_" + c] = round(float((tot >= total - 1e-9).mean()), 3)
                    z["pct_of_" + c + "_below"] = round(100 * float((tot < total - 1e-9).mean()), 1)
            z.update(with_target=len(has), reached=sum(r["m1"] is not None for r in rs), reached_2nd=sum(r["m2"] is not None for r in rs),
                     breakeven_exits=sum(r["be"] is not None for r in rs), median_target_atr=round(float(np.median(dist_atr)), 2))
            rows.append(z)
        for r, q in zip(rs, res):
            rides.append(dict(frame=tf, year=y, side=r["side"], entry_utc=X.W.t[r["i"]], exit_utc=X.W.t[r["j"]], entry=r["entry"],
                              L1=r["L1"] and r["L1"]["price"], L2=r["L2"] and r["L2"]["price"],
                              reached=r["m1"] is not None, reached2=r["m2"] is not None,
                              target_atr=r["L1"] and round(r["side"] * (r["L1"]["price"] - r["entry"]) / r["atr"], 2),
                              **{n: round(q[n][0], 1) for n in EXITS}))
    pd.DataFrame(rows).to_csv(TB / "exits.csv", index=False)
    pd.DataFrame(ctl).to_csv(TB / "control.csv", index=False)
    pd.DataFrame(rides).to_csv(TB / "rides.csv", index=False)
    pd.set_option("display.width", 300)
    print(pd.DataFrame(rows).T.to_string()); print(pd.DataFrame(ctl).T.to_string())
    d = pd.DataFrame(rides)
    d["ta"] = d.target_atr.astype(float)
    print(d.groupby(["frame", "year"]).ta.describe())
    print("target<1ATR:", d[d.ta < 1].groupby(["frame", "year"]).size().to_dict())
    print("by side with target:", d.groupby(["frame", "year", "side"]).L1.apply(lambda s: f"{s.notna().sum()}/{len(s)}").to_dict())
    for (k, g) in d.groupby(["frame", "year"]):
        a = g[g.L1.isna()]; b = g[g.L1.notna()]
        print(k, "no-target rides", len(a), round(a.X0.sum()), "| with target", len(b), "X0", round(b.X0.sum()), "P1f", round(b["P1-full"].sum()),
              "| top5 X0 rides", round(g.X0.nlargest(5).sum()), "their P1f", round(g.loc[g.X0.nlargest(5).index, "P1-full"].sum()))


if __name__ == "__main__":
    main()
