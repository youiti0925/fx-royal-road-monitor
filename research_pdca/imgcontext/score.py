"""DESIGN.md sections 6-9, one process.
python score.py prep        -> hashes, reliability, thirds (no outcome)
python score.py sim PAIR    -> trades of one pair
python score.py tables      -> primary, secondary, descriptive"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.pop("PDCA_OPEN_CONFIRM", None)
HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "wave2" / "code"))

import numpy as np
import pandas as pd
from scipy.stats import rankdata

KEY, OUT = HERE / "key", HERE / "out"
SEED_BOOT, N_BOOT = 2026122316, 10000
ITEMS = list("abcde")
TWINS = [f"twin_{x}" for x in ITEMS]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rk(x):
    return rankdata(x) / len(x)


def sp(x, y):
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


def thirds(d, col, by=None):
    """low/mid/high by (col, tie), inside each group of `by`; floor(n/3) at each end."""
    out = pd.Series("mid", index=d.index)
    for _, g in (d.groupby(by) if by else [(0, d)]):
        order = g.sort_values([col, "tie"]).index
        k = len(order) // 3
        out[order[:k]], out[order[len(order) - k:]] = "low", "high"
    return out


def prep():
    assert sha(KEY / "key.csv") == (KEY / "key.sha256").read_text().split()[0]
    assert sha(OUT / "answers.csv") == (OUT / "answers.sha256").read_text().split()[0]
    key = pd.read_csv(KEY / "key.csv")
    ans = pd.read_csv(OUT / "answers.csv")
    assert not ans.file.duplicated().any()
    ans["image"] = ans.file.str.replace(".png", "", regex=False)
    d = key.merge(ans, on="image", how="left")
    valid = d[ITEMS].isin([0, 5, 10, 15, 20]).all(axis=1)
    d["total"] = d[ITEMS].sum(axis=1).where(valid)
    d["context"], d["pattern"] = d.a + d.b + d.e, d.c + d.d
    sess = json.loads((OUT / "sessions.json").read_text())
    d["session"] = (d.image + ".png").map(sess)
    orig = d[(d.is_dup == 0) & valid].copy()
    unread = int(((d.is_dup == 0) & ~valid).sum())
    # reliability
    o = d.set_index("image")
    c = d[(d.is_dup == 1) & valid & d.dup_of.isin(o.index[o.total.notna()])]
    a, b = c.reset_index(drop=True), o.loc[c.dup_of].reset_index()
    same = a.session.values == b.session.values

    def rel(m):
        x, y = a[m], b[m]
        if not len(x):
            return {"pairs": 0}
        r = {"pairs": len(x), "total_mean_abs_diff": float(np.abs(x.total.values - y.total.values).mean()),
             "total_spearman": sp(x.total, y.total)}
        for k in ITEMS:
            dif = np.abs(x[k].values - y[k].values)
            r[k] = {"mean_abs_diff": float(dif.mean()), "within_5": float((dif <= 5).mean())}
        r["items_within_5"] = float(np.mean([r[k]["within_5"] for k in ITEMS]))
        return r
    R = {"all": rel(np.ones(len(a), bool)), "same_reader": rel(same), "cross_reader": rel(~same),
         "designed_kind_counts": c.dup_kind.value_counts().to_dict()}
    R["RELIABLE"] = bool(R["all"]["total_mean_abs_diff"] <= 12.5 and R["all"]["total_spearman"] >= 0.5)
    R["by_session"] = {s: {"n": len(g), "mean": float(g.total.mean()), "sd": float(g.total.std()),
                           "first": g.image.min(), "last": g.image.max()} for s, g in orig.groupby("session")}
    R["unread_originals"] = unread
    R["left_agreement"] = "not available: readers did not return 'left'"
    (OUT / "reliability.json").write_text(json.dumps(R, indent=1))
    assert unread <= 10
    orig["third"] = thirds(orig, "total", "session")
    for t in TWINS:
        orig["pr_" + t] = rk(orig[t])
    orig["twin_total"] = orig[["pr_" + t for t in TWINS]].mean(axis=1)
    orig.to_csv(OUT / "scored.csv", index=False)
    print(json.dumps(R, indent=1))
    print(len(orig), "originals; thirds", orig.third.value_counts().to_dict())


def sim_pair(pair):
    import w2data
    import sim

    d = pd.read_csv(OUT / "scored.csv")
    g = d[d.pair == pair]
    m1 = w2data.load_m1(pair)
    mkt = sim.Market(m1[m1.index < pd.Timestamp("2025-07-01")])
    out, skips = [], {}
    for tr_r in (1.0, 1.5):
        sigs = []
        for r in g.itertuples():
            sc = pd.Timestamp(r.t_decision_utc)
            sigs.append({"signal_close": sc, "side": int(r.side), "stop": float(r.stop), "target_r": tr_r,
                         "deadline": sc + pd.Timedelta(seconds=3 * int(r.width) * w2data.TF_SEC[r.tf]),
                         "meta": {"image": r.image, "target_kind": f"R{tr_r}"}})
        tr, sk = sim.simulate(mkt, sigs, sim.COST_PIPS)
        skips[f"R{tr_r}"] = sk
        out.append(tr)
    f = OUT / f"trades_{pair}.csv"
    assert not f.exists()
    pd.concat(out).to_csv(f, index=False)
    (OUT / f"skips_{pair}.json").write_text(json.dumps(skips))
    print(pair, len(g), "signals; skips", skips)


def clusters(t):
    iso = pd.to_datetime(t.t_decision_utc).dt.isocalendar()
    cl = pd.factorize(iso.year.astype(str) + "_" + iso.week.astype(str))[0]
    return [np.flatnonzero(cl == k) for k in range(cl.max() + 1)]


def draws(t):
    members = clusters(t)
    rng = np.random.default_rng(SEED_BOOT)
    return [np.concatenate([members[k] for k in rng.integers(0, len(members), len(members))]) for _ in range(N_BOOT)]


def wilson(w, n, z=1.96):
    p, den = w / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / den, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [float(mid - half), float(mid + half)]


def group(t):
    n = len(t)
    if not n:
        return {"n": 0}
    r = t.R.values
    win, loss = r[r > 0], r[r <= 0]
    res = {"n": n, "win": len(win) / n, "win_ci": wilson(len(win), n),
           "breakeven": float(-loss.mean() / (win.mean() - loss.mean())) if len(win) and len(loss) else None,
           "mean_R": float(r.mean())}
    if n >= 2:
        t = t.reset_index(drop=True)
        res["mean_R_ci"] = [float(q) for q in np.percentile([r[i].mean() for i in draws(t)], [2.5, 97.5])]
    return res


def pval(v):
    v = np.asarray(v)
    return float(max(min(1.0, 2 * min((v <= 0).mean(), (v >= 0).mean())), 1 / N_BOOT))


def tables():
    d = pd.read_csv(OUT / "scored.csv")
    tr = pd.concat([pd.read_csv(f) for f in sorted(OUT.glob("trades_*.csv"))])
    tr.to_csv(OUT / "trades.csv", index=False)
    skips = {f.stem[6:]: json.loads(f.read_text()) for f in sorted(OUT.glob("skips_*.json"))}
    assert len(skips) == 5
    m = d.merge(tr[tr.target_kind == "R1.0"][["image", "R", "exit_reason", "risk_pips"]], on="image")
    m = m.reset_index(drop=True)
    boot = draws(m)
    R = m.R.values
    rR = R
    # primary
    hi, lo = (m.third == "high").values, (m.third == "low").values
    D = float(R[hi].mean() - R[lo].mean())
    v = [R[i][hi[i]].mean() - R[i][lo[i]].mean() for i in boot]
    ci = [float(q) for q in np.percentile(v, [2.5, 97.5])]
    rel = json.loads((OUT / "reliability.json").read_text())["RELIABLE"]
    if D > 0 and ci[0] > 0 and R[hi].mean() > 0 and rel:
        verdict = "PASS"
    elif D >= 0.15 and (ci[0] <= 0 <= ci[1] or not rel):
        verdict = "DIRECTIONAL"
    else:
        verdict = "NO SIGN"
    groups = {k: group(m[m.third == k]) for k in ("low", "mid", "high")}
    P = {"D": D, "ci": ci, "p": pval(v), "verdict": verdict, "reliable": rel, "n": len(m),
         "dropped": len(d) - len(m), "skips": skips, "thirds": groups}
    (OUT / "primary.json").write_text(json.dumps(P, indent=1))
    # secondary
    pred = {}
    for k in ITEMS + ["context", "pattern", "total"]:
        pred[k] = m.groupby("session")[k].transform(lambda s: rankdata(s) / len(s)).values
    for k in TWINS + ["twin_total"]:
        pred[k] = rankdata(m[k]) / len(m)

    def spear(x, i):
        a, b = rankdata(x[i]), rankdata(rR[i])
        a, b = a - a.mean(), b - b.mean()
        return float(a @ b / np.sqrt((a @ a) * (b @ b)))
    allix = np.arange(len(m))
    names = ["a", "b", "c", "d", "e"] + TWINS + ["context", "pattern", "twin_total"]
    S = {}
    for k in names:
        vals = [spear(pred[k], i) for i in boot]
        col = k
        by = "session" if k in ITEMS + ["context", "pattern"] else None
        th = thirds(m, col, by)
        S[k] = {"stat": spear(pred[k], allix), "ci": [float(q) for q in np.percentile(vals, [2.5, 97.5])],
                "p": pval(vals), "high_minus_low_R": float(R[(th == "high").values].mean() - R[(th == "low").values].mean()),
                "low": group(m[th == "low"]), "high": group(m[th == "high"])}
    X = np.column_stack([np.ones(len(m)), pred["total"], rk(m.twin_total)])
    coef = np.linalg.lstsq(X, R, rcond=None)[0]
    bc = np.array([np.linalg.lstsq(X[i], R[i], rcond=None)[0] for i in boot])
    for k, j in (("picture_beyond_numbers", 1), ("numbers_beyond_picture", 2)):
        S[k] = {"stat": float(coef[j]), "ci": [float(q) for q in np.percentile(bc[:, j], [2.5, 97.5])],
                "p": pval(bc[:, j])}
    assert len(S) == 15
    run = 0.0
    for rank, k in enumerate(sorted(S, key=lambda k: S[k]["p"])):
        run = max(run, min(1.0, S[k]["p"] * (15 - rank)))
        S[k]["p_holm"], S[k]["found"] = run, bool(run <= 0.05)
    S["reader_vs_twin_spearman"] = {f"{a}~{b}": sp(pred[a], pred[b]) for a, b in
                                    list(zip(ITEMS, TWINS)) + [("total", "twin_total")]}
    (OUT / "secondary.json").write_text(json.dumps(S, indent=1))
    # descriptive
    m["period"] = np.where(pd.to_datetime(m.t_decision_utc) < pd.Timestamp("2024-01-01"), "2022-23", "2024-25H1")
    m["year"] = pd.to_datetime(m.t_decision_utc).dt.year
    Q = {"all": group(m), "total_ge60": group(m[m.total >= 60]), "total_lt60": group(m[m.total < 60])}
    for col in ("tf", "family", "pair", "period", "year"):
        Q["all_by_" + col] = {str(k): group(g) for k, g in m.groupby(col)}
        Q["third_by_" + col] = {f"{k}|{t}": group(g) for (k, t), g in m.groupby([col, "third"])}
    m15 = d.merge(tr[tr.target_kind == "R1.5"][["image", "R"]], on="image").reset_index(drop=True)
    Q["R1.5"] = {"all": group(m15), "thirds": {k: group(m15[m15.third == k]) for k in ("low", "mid", "high")},
                 "D": float(m15[m15.third == "high"].R.mean() - m15[m15.third == "low"].R.mean())}
    cols = ["image", "total", "a", "b", "c", "d", "e", "pair", "tf", "family", "side", "R", "exit_reason"]
    Q["best_scored_losers"] = m[m.R <= 0].sort_values(["total", "tie"], ascending=False).head(10)[cols].to_dict("records")
    Q["worst_scored_winners"] = m[m.R > 0].sort_values(["total", "tie"]).head(10)[cols].to_dict("records")
    (OUT / "descriptive.json").write_text(json.dumps(Q, indent=1))
    if verdict == "PASS":
        lows = m[m.third == "high"].groupby("session").total.min()
        T = int(np.ceil(np.median(lows) / 5) * 5)
        found_tw = [k for k in TWINS + ["twin_total"] if S[k]["found"]]
        if S["picture_beyond_numbers"]["found"] and S["picture_beyond_numbers"]["stat"] > 0:
            rule = {"rule": "reader", "take_if_total_ge": T}
        elif found_tw:
            best = max(found_tw, key=lambda k: S[k]["stat"])
            rule = {"rule": best, "cut": float(m[thirds(m, best) == "high"][best].min())}
        else:
            rule = {"rule": None}
        (OUT / "FROZEN_RULE.json").write_text(json.dumps(rule, indent=1))
    print(json.dumps({k: P[k] for k in P}, indent=1))


if __name__ == "__main__":
    {"prep": prep, "sim": lambda: sim_pair(sys.argv[2]), "tables": tables}[sys.argv[1]]()
