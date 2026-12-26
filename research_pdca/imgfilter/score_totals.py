"""score.py for a reader that returned total scores only ([file, score, family] in out/answers.json).
The gate, threshold, simulation, tables and verdicts are score.py's own; only the answer reading differs.
Adds the extra lines: all trades, break-even win rate, by pair."""
import hashlib
import json

import common as C  # noqa: F401  (paths, lock closed)

import numpy as np
import pandas as pd

import w2data  # noqa: F401  (puts research_pdca/code on the path before score imports sim)

import score as S


def read_answers(names):
    raw = (C.OUT / "answers.json").read_bytes()
    got = {}
    for name, s, _family in json.loads(raw):
        k = name.removesuffix(".png")
        if k in names and k not in got and isinstance(s, int) and 0 <= s <= 100:
            got[k] = s
    return raw, got


def summary(g, seed_clusters=True):
    r = g.R.values
    res = S.group(g)
    if not len(r):
        return res
    win, loss = r[r > 0], r[r <= 0]
    res["breakeven_win"] = float(-loss.mean() / (win.mean() - loss.mean())) if len(win) and len(loss) else None
    iso = g.signal_close.dt.isocalendar()
    cl = pd.factorize(g.pair + "_" + iso.year.astype(str) + "_" + iso.week.astype(str))[0]
    members = [np.flatnonzero(cl == k) for k in range(cl.max() + 1)]
    rng = np.random.default_rng(C.SEED_BOOT)
    means = [r[np.concatenate([members[k] for k in rng.integers(0, len(members), len(members))])].mean()
             for _ in range(S.N_BOOT)]
    res["mean_R_ci"] = [float(q) for q in np.percentile(means, [2.5, 97.5])]
    return res


def main():
    S.read_answers = read_answers
    # key.csv stores cls as True/False while score.part1 compares with "true": normalise the case only
    part1 = S.part1
    S.part1 = lambda d: part1(d.assign(cls=d.cls.astype(str).str.lower()))
    S.main()
    key = pd.read_csv(C.KEY / "key.csv")
    _, got = read_answers(set(key.image))
    print("missing:", sorted(set(key.image) - set(got)))
    t = pd.read_csv(C.OUT / "part2_trades.csv", parse_dates=["signal_close"])
    extra = {}
    for kind, g in t.groupby("target_kind"):
        g = g.reset_index(drop=True)
        sets = {"accepted": g[g.score >= 60], "rejected": g[g.score < 60], "all": g}
        period = np.where(g.signal_close < pd.Timestamp("2024-01-01"), "2022-23", "2024-25H1")
        extra[kind] = {n: summary(x) for n, x in sets.items()}
        for label, col in (("by_period", period), ("by_pair", g.pair.values)):
            extra[kind][label] = {f"{k}|{n}": summary(x[np.asarray(col)[x.index] == k])
                                  for k in sorted(set(col)) for n, x in sets.items()}
    (C.OUT / "part2_extra.json").write_text(json.dumps(extra, indent=1))
    note = ["", "## Deviations from DESIGN.md", "",
            "- The reader returned one total score and a family name per image, not the five rubric items; the total "
            "is used as the score (threshold 60 unchanged). Answers: out/answers.json, hash in key/answers.sha256.",
            "- Image names are p1_*/p2_* (as in RUBRIC.md), not mixed c001..c220, so the two parts were "
            "distinguishable by file name.",
            "- score.py compared cls with 'true' but key.csv holds 'True'; score_totals.py lowercases it. "
            "No threshold changed.", "",
            "## Part 2: all trades, break-even, by period and pair", "", "```", json.dumps(extra, indent=1), "```"]
    with (C.OUT / "REPORT.md").open("a") as f:
        f.write("\n".join(note) + "\n")
    print((C.OUT / "part1.json").read_text())
    print((C.OUT / "part2.json").read_text() if len(got) == len(key) else "")
    print(json.dumps(extra, separators=(",", ":")))


if __name__ == "__main__":
    main()
