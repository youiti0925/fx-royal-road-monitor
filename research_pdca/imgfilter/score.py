"""Runs only after answers exist. Hashes the answers, applies the Part 1 gate, then (and only then) simulates the
Part 2 trades. Writes out/."""
import hashlib
import json

import common as C

import numpy as np
import pandas as pd
from scipy.stats import rankdata

ITEMS = ("trend", "equal", "neck", "major", "size")
N_BOOT = 10000


def read_answers(names):
    raw = (C.ANS / "answers.jsonl").read_bytes()
    got = {}
    for line in raw.decode().splitlines():
        try:
            a = json.loads(line)
            v = [a[k] for k in ITEMS]
            if a["image"] in names and a["image"] not in got and all(x in (0, 5, 10, 15, 20) for x in v):
                got[a["image"]] = int(sum(v))
        except (ValueError, KeyError, TypeError):
            continue
    return raw, got


def wilson(w, n, z=1.96):
    if not n:
        return None
    p, d = w / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(float(mid - half), 3), round(float(mid + half), 3)]


def auc(score, truth):
    r = rankdata(score)
    n1 = int(truth.sum())
    n0 = len(truth) - n1
    return float((r[truth].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def part1(d):
    s = d.score.fillna(-1)
    true = d.cls == "true"
    keep = np.where(d.score.isna(), ~true, s >= 60)  # missing answer = error
    d = d.assign(keep=keep)
    neg = d.origin.str.match(r"N\d")
    res = {"kept_true": int(d[true].keep.sum()), "rejected_false": int((~d[~true].keep).sum()),
           "rejected_hard_neg": int((~d[neg].keep).sum()), "missing": int(d.score.isna().sum())}
    res["pass"] = res["kept_true"] >= 40 and res["rejected_false"] >= 35 and res["rejected_hard_neg"] >= 15
    res["rejection_by_origin"] = {k: [int((~g.keep).sum()), len(g)] for k, g in d[~true].groupby("origin")}
    res["keep_by_family_noise"] = {f"{f}@{n}": [int(g.keep.sum()), len(g)]
                                   for (f, n), g in d[true].groupby(["family", "noise"])}
    res["auc_score"] = auc(s.values, true.values)
    res["auc_quality"] = auc(d.quality.values, true.values)
    return res


def outcomes(d):
    import sim
    import w2data
    import xlib

    out = []
    for pair, g in d.groupby("pair"):
        xlib.use_pair(pair)
        m1 = w2data.load_m1(pair)
        mkt = sim.Market(m1[m1.index < w2data.SPLITS["TEST"][1]])
        for tr_r in (1.0, 1.5):
            sigs = []
            for r in g.itertuples():
                sc = pd.Timestamp(r.t_decision_utc)
                sigs.append({"signal_close": sc, "side": int(r.side), "stop": float(r.stop), "target_r": tr_r,
                             "deadline": sc + pd.Timedelta(seconds=3 * int(r.width) * w2data.TF_SEC[r.tf]),
                             "meta": {"image": r.image, "pair": pair, "target_kind": f"R{tr_r}"}})
            tr, skips = sim.simulate(mkt, sigs, sim.COST_PIPS)
            print(pair, tr_r, "skips", skips)
            out.append(tr)
    return pd.concat(out, ignore_index=True)


def group(g):
    n, w = len(g), int((g.R > 0).sum())
    return {"n": n, "win": w / n if n else None, "win_ci": wilson(w, n), "mean_R": float(g.R.mean()) if n else None}


def bootstrap(t, col, thr):
    """Resample pair x ISO-week clusters; interval of (mean R accepted - rejected) and of Spearman(col, R)."""
    iso = t.signal_close.dt.isocalendar()
    cl = pd.factorize(t.pair + "_" + iso.year.astype(str) + "_" + iso.week.astype(str))[0]
    members = [np.flatnonzero(cl == k) for k in range(cl.max() + 1)]
    rng = np.random.default_rng(C.SEED_BOOT)
    x, r = t[col].values.astype(float), t.R.values
    diff, rho = [], []
    for _ in range(N_BOOT):
        ix = np.concatenate([members[k] for k in rng.integers(0, len(members), len(members))])
        xs, rs = x[ix], r[ix]
        a = xs >= thr
        if a.any() and (~a).any():
            diff.append(rs[a].mean() - rs[~a].mean())
        if np.ptp(xs) > 0 and np.ptp(rs) > 0:
            rho.append(np.corrcoef(rankdata(xs), rankdata(rs))[0, 1])
    return [None if not v else [float(q) for q in np.percentile(v, [2.5, 97.5])] for v in (diff, rho)]


def table(t, col, thr):
    a, rej = t[t[col] >= thr], t[t[col] < thr]
    third = pd.qcut(t[col].rank(method="first"), 3, labels=["low", "mid", "high"])
    ci_d, ci_r = bootstrap(t, col, thr)
    return {"threshold": float(thr), "accepted": group(a), "rejected": group(rej),
            "diff_mean_R": float(a.R.mean() - rej.R.mean()) if len(a) and len(rej) else None, "diff_ci": ci_d,
            "spearman": float(np.corrcoef(rankdata(t[col]), rankdata(t.R))[0, 1]), "spearman_ci": ci_r,
            "thirds": {k: group(t[third == k]) for k in ("low", "mid", "high")}}


def verdict(x):
    if min(x["accepted"]["n"], x["rejected"]["n"]) < 20:
        return "INCONCLUSIVE (group comparison)"
    d, ci = x["diff_mean_R"], x["diff_ci"]
    if d > 0 and ci[0] > 0:
        return "SUPPORTED"
    if d >= 0.15 and x["spearman"] > 0:
        return "DIRECTIONAL"
    return "NO SIGN"


def main():
    key = pd.read_csv(C.KEY / "key.csv")
    raw, got = read_answers(set(key.image))
    digest = hashlib.sha256(raw).hexdigest()
    hf = C.KEY / "answers.sha256"
    if hf.exists() and hf.read_text().strip() != digest:
        raise SystemExit("answers changed after first scoring")
    hf.write_text(digest + "\n")
    key["score"] = key.image.map(got)
    C.OUT.mkdir(exist_ok=True)
    p1 = part1(key[key.part == 1])
    (C.OUT / "part1.json").write_text(json.dumps(p1, indent=1))
    lines = ["# Image filter: results", "", "## Part 1 (gate)", "", "```", json.dumps(p1, indent=1), "```", ""]
    if len(got) != len(key):
        (C.OUT / "REPORT.md").write_text("\n".join(lines + [f"Only {len(got)} valid answers: Part 2 not run."]))
        raise SystemExit(f"only {len(got)} of {len(key)} valid answers; no outcome opened")
    d = key[key.part == 2]
    tr = outcomes(d).merge(d[["image", "score", "quality", "tf", "family", "block"]], on="image")
    tr.to_csv(C.OUT / "part2_trades.csv", index=False)
    res = {"valid": bool(p1["pass"])}
    for kind, t in tr.groupby("target_kind"):
        t = t.reset_index(drop=True)
        # B quality has no fixed threshold: its median splits the group comparison
        res[kind] = {"score": table(t, "score", 60), "quality_median_split": table(t, "quality", t.quality.median()),
                     "dropped": int(len(d) - len(t))}
        res[kind]["verdict"] = verdict(res[kind]["score"])
        early = t.signal_close < pd.Timestamp("2024-01-01")
        acc = np.where(t.score >= 60, "accepted", "rejected")
        res[kind]["descriptive"] = {
            name: {f"{k}|{a}": group(g) for (k, a), g in t.groupby([np.asarray(key_), acc])}
            for name, key_ in (("period", np.where(early, "2022-23", "2024-25H1")), ("tf", t.tf),
                               ("family", t.family))}
    (C.OUT / "part2.json").write_text(json.dumps(res, indent=1))
    head = "## Part 2" if p1["pass"] else "## NOT VALID - Part 1 failed"
    lines += [head, "", "```", json.dumps(res, indent=1), "```"]
    (C.OUT / "REPORT.md").write_text("\n".join(lines) + "\n")
    print("Part 1 pass:", p1["pass"], "| verdict R1.0:", res["R1.0"]["verdict"])


if __name__ == "__main__":
    main()
