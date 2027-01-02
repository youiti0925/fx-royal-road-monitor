"""2つ目の実験(1つ目の結果を見た後に決めた。PLAN.md の second experiment)。王道の本番の成績ではない。
同じ入り・同じ損切りで、利確だけ損の k 倍に置き直す。期間と足は run.py と同じ。使い方: python sweep.py"""
import numpy as np
import pandas as pd

import outcome as O
import run as R

KS = (0.5, 1.0, 1.5, 2.0, 3.0)
COSTS = {"04": 0.4, "10": 1.0}                        # AI の仮定


def mfe_price(t, h, l, side, when, stop):
    """損切りに当たる足より前の足で、一番有利に進んだ値段(無ければ None)。"""
    s = 1 if side == "long" else -1
    i = int(np.searchsorted(t, np.datetime64(pd.Timestamp(when))))
    hit = l[i:] <= stop if s > 0 else h[i:] >= stop
    end = i + int(np.argmax(hit)) if hit.any() else len(t)
    if end == i:
        return None
    return h[i:end].max() if s > 0 else l[i:end].min()


def sweep(d, t, o, h, l):
    """入り1件 × 利確の置き方1つ = 1行。"""
    rows = []
    for k_id, r in enumerate(d.itertuples()):
        s = 1 if r.side == "long" else -1
        risk = s * (r.entry - r.stop)
        best = mfe_price(t, h, l, r.side, r.time, r.stop)
        for k in (*KS, "list"):
            target = r.target if k == "list" else round(float(r.entry + s * k * risk), 6)
            w = O.walk(t, o, h, l, r.side, r.time, r.stop, target)
            reached = best is not None and s * (best - target) >= 0
            assert reached == (w["result"] == "win"), (r.time, r.side, k)   # 2つの読みが合う
            row = dict(id=k_id, target_mult=str(k), result=w["result"])
            for tag, cost in COSTS.items():
                row[f"pips_{tag}"], row[f"R_{tag}"] = O.score(w["result"], r.side, r.entry, r.stop, target, cost)
            rows.append(row)
    return pd.DataFrame(rows)


def stats(x, mult):
    x = x.sort_values("time", kind="stable")
    wins, losses = int((x.result == "win").sum()), int((x.result == "loss").sum())
    n = wins + losses
    lo, hi = O.wilson(wins, n)
    k = x.rr.mean() if mult == "list" else float(mult)
    r = dict(entries=len(x), wins=wins, losses=losses, open=len(x) - n,
             win_rate=wins / n if n else np.nan, ci95_low=lo, ci95_high=hi)
    for tag, cost in COSTS.items():
        v = x[f"R_{tag}"].dropna().sort_values(ascending=False)
        r[f"breakeven_{tag}"] = (1 + (cost / x.risk_pips).mean()) / (1 + k)
        r[f"avg_R_{tag}"], r[f"total_R_{tag}"] = v.mean(), v.sum()
        r[f"total_R_{tag}_without_best3"] = v.iloc[3:].sum()
        for side in ("long", "short"):
            r[f"{side}_total_R_{tag}"] = x.loc[x.side == side, f"R_{tag}"].sum()
    for side in ("long", "short"):
        y = x[x.side == side]
        r[f"{side}_n"], r[f"{side}_wins"] = len(y), int((y.result == "win").sum())
    r["longest_losing_run"] = O.losing_run(x.result)
    if mult != "list":                                  # 損切りの前に k 倍へ届いた回数と割合(全件が分母)
        r["reached_n"], r["reached_share"] = wins, wins / len(x)
    return {a: round(b, 3) if isinstance(b, float) else b for a, b in r.items()}


def main():
    d = R.trades().reset_index(drop=True)               # 1つ目の入り(同じ確かめ付き)
    m = R.read_m1()
    res = sweep(d, m.t.values, *(m[c].values for c in ("BidOpen", "BidHigh", "BidLow")))
    base = d[["source", "ladder", "side", "time", "opp", "risk_pips", "rr", "result"]]
    lst = res[res.target_mult == "list"].set_index("id").result
    assert (lst == base.result).all()                   # list の行は1つ目と同じ
    full = res.join(base.drop(columns="result"), on="id")
    rows = []
    for size, method, lad, x in R.groups(d):
        ids = R.first_per_opp(x).index
        for mult in (*map(str, KS), "list"):
            y = full[full.id.isin(ids) & (full.target_mult == mult)]
            head = dict(size=size, method=method, ladder=lad, target_R=mult,
                        rule="list(資料の形に近い)" if mult == "list" else "参考: K56(2倍以上)未満" if float(mult) < 2
                        else "参考: 倍率の利確(K57 の形ではない)")
            rows.append(dict(head, **stats(y, mult)) if len(y) else dict(head, entries=0))
    out = pd.DataFrame(rows)
    out.to_csv(R.T / "target_sweep.csv", index=False, encoding="utf-8-sig")
    print(out[out.entries > 0][["size", "method", "ladder", "target_R", "entries", "wins", "losses", "open", "win_rate",
                                "ci95_low", "ci95_high", "breakeven_04", "breakeven_10", "avg_R_04", "total_R_04",
                                "total_R_10", "total_R_04_without_best3", "longest_losing_run", "long_n", "long_wins",
                                "long_total_R_04", "short_n", "short_wins", "short_total_R_04"]].to_csv(index=False))


if __name__ == "__main__":
    main()
