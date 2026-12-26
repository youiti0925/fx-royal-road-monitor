"""Test (c): owner label pack (80 blinded TRAIN charts), threshold fit on odd numbers, check on even numbers.
usage: python pack.py make | python pack.py fit [labels.csv]"""
import copy
import itertools
import math
import sys

import numpy as np
import pandas as pd

import chartlib
import det_geo
import trade
import w2data
from events import FAMILIES, REVERSAL, same_place

PACK = w2data.OUT / "pack"
QUOTA = {"ens": 40, "near": 20, "old_only": 10, "loose_only": 10}


def overlaps(e, evs):
    x = e.span()
    return any(min(x[1], o.span()[1]) - max(x[0], o.span()[0]) > 0.3 * (x[1] - x[0]) for o in evs)


def pools():
    out = {k: [] for k in QUOTA}
    for pair in w2data.PAIRS:
        b, _, ev = trade.events_for(pair, "H1", "TRAIN")
        confirmed = {(e.family, e.t_forming) for e in ev["E"]}
        new_ok = ev["B"] + ev["C"] + ev["E"]
        add = lambda pool, e: out[pool].append((pair, b, e, (e.family, e.t_forming) in confirmed))
        for e in ev["E"]:
            add("ens", e)
        for e in ev["NEAR"]:
            if e.family in REVERSAL:
                add("near", e)
        for e in ev["A82"]:
            if e.family in REVERSAL and len(e.parts) >= 3 and not overlaps(e, new_ok):
                add("old_only", e)
        for e in ev["LOOSE"]:
            if not overlaps(e, ev["E"]):
                add("loose_only", e)
    return out


def pick(rng, pool, n, key):
    """n items, round-robin over pair then strata of `key`."""
    by = {}
    for i in rng.permutation(len(pool)).tolist():
        by.setdefault((pool[i][0], key(pool[i][2])), []).append(pool[i])
    groups = [by[k] for k in sorted(by, key=str)]
    out = []
    while len(out) < n and any(groups):
        for g in groups:
            if g and len(out) < n:
                out.append(g.pop())
    return out


def features(b, e):
    """Raw values needed to re-apply the three fitted thresholds (reversal shapes)."""
    if e.upper is not None:
        return {"eq": np.nan, "rise": np.nan, "others_ok": True, "subs": e.subscores}
    names = ("LS", "N1", "H", "N2", "RS") if "H" in e.parts else ("T1", "NL", "T2")
    if not all(n in e.parts for n in names):
        return {"eq": np.nan, "rise": np.nan, "others_ok": False, "subs": {}}

    class P:
        def __init__(self, i, price, kind):
            self.i, self.price, self.kind = i, price, kind
    top = e.side < 0
    kinds = ("HLHLH" if top else "LHLHL")[:len(names)]
    pts = [P(e.parts[n][0], e.parts[n][1], k) for n, k in zip(names, kinds)]
    r = det_geo.reversal(b, pts, e.atr, e.t_forming if e.detector != "E" else pts[-1].i + 1)
    if r is None:
        return {"eq": np.nan, "rise": np.nan, "others_ok": False, "subs": {}}
    others = all(v for k, v in r["cond"].items() if k not in ("G3", "G5", "q"))
    return {"eq": r["val"]["eq"], "rise": r["val"]["rise"], "others_ok": bool(others), "subs": r["subs"]}


def make():
    rng = np.random.default_rng(w2data.SEED)
    pl = pools()
    items = []
    qkey = lambda e: int(min(4, e.quality * 5))
    for name, n in QUOTA.items():
        key = qkey if name == "ens" else (lambda e: e.family)
        items += [(name,) + x for x in pick(rng, pl[name], n, key)]
    PACK.mkdir(parents=True, exist_ok=True)
    keys = []
    for no, j in enumerate(rng.permutation(len(items)).tolist(), 1):
        src, pair, b, e, pip_ok = items[j]
        xs = [v[0] for v in e.parts.values()]
        first, last = min(xs), max(xs)
        w = max(10, last - first)
        a, z = min(first - 5, last - 3 * w), last + 21
        fig, ax = chartlib.plt.subplots(figsize=(14, 7.5), dpi=80)
        a, z = chartlib.candles(ax, b, a, z)
        chartlib.shape(ax, b, e, a, z)
        ax.set_xticklabels([])
        ax.set_yticklabels([])
        ax.set_title(f"No.{no:02d}", fontsize=14)
        ax.legend(loc="upper left", fontsize=9)
        fig.tight_layout()
        fig.savefig(PACK / f"{no:02d}.png")
        chartlib.plt.close(fig)
        f = features(b, e)
        keys.append({"no": no, "source": src, "pair": pair, "family": e.family, "quality": round(e.quality, 4),
                     "t_forming_utc": str(pd.Timestamp(int(b.t[e.t_forming]), unit="s")), "eq": f["eq"],
                     "rise": f["rise"], "others_ok": f["others_ok"], "pip_confirmed": pip_ok,
                     **{k: f["subs"].get(k, np.nan) for k in ("s_eq", "s_sym", "s_tr", "s_clean", "s_scale")}})
    pd.DataFrame(keys).sort_values("no").to_csv(PACK / "key_do_not_show.csv", index=False)
    lab = PACK / "labels.csv"
    if not lab.exists():
        lab.write_text("no,label,memo\n" + "".join(f"{i},,\n" for i in range(1, len(items) + 1)))
    (PACK / "README.md").write_text(
        "# 形の判定のお願い (オーナー用)\n\n"
        f"画像 01.png から {len(items):02d}.png を順に見て、`labels.csv` の label 欄に記入してください。\n\n"
        "- ○ = 自分ならこれを (図に付いた部品の) 形と呼ぶ\n- × = 呼ばない\n- △ = 微妙\n\n"
        "一言メモ (例: 「手前の上げが足りない」「山が離れすぎ」) があれば memo 欄へ。\n"
        "`key_do_not_show.csv` は答え合わせ用です。記入が終わるまで開かないでください。\n")
    print({k: len(v) for k, v in pl.items()}, "pack:", pd.DataFrame(keys).source.value_counts().to_dict())


def quality(r, k_eq, k_tr):
    s = [1 - r.eq / k_eq, r.s_sym, min(1, r.rise / (2 * k_tr)), r.s_clean, r.s_scale]
    return 0.0 if min(s) <= 0 else math.exp(sum(map(math.log, s)) / len(s))


def adopt(r, k_eq, k_tr, q_min):
    if r.source == "old_only" or not r.pip_confirmed:
        return False
    if not np.isfinite(r.eq):  # triangles: only q_min applies
        return r.quality >= q_min
    return bool(r.others_ok) and r.eq <= k_eq and r.rise >= k_tr and quality(r, k_eq, k_tr) >= q_min


def evaluate(df, k):
    d = df[df.label.isin(["○", "×"])]
    y = (d.label == "○").values
    p = np.array([adopt(r, *k) for r in d.itertuples()], bool)
    po = float(np.mean(p == y)) if len(d) else np.nan
    pe = float(p.mean() * y.mean() + (1 - p.mean()) * (1 - y.mean())) if len(d) else np.nan
    full = np.array([adopt(r, *k) for r in df.itertuples()], bool)
    return {"agree": po, "kappa": (po - pe) / (1 - pe) if pe < 1 else np.nan,
            "yes_in_adopted": float(np.mean(df.label[full] == "○")) if full.any() else np.nan,
            "no_in_adopted": float(np.mean(df.label[full] == "×")) if full.any() else np.nan,
            "yes_in_rejected": float(np.mean(df.label[~full] == "○")) if (~full).any() else np.nan,
            "n": len(df), "n_adopted": int(full.sum())}


def fit(path=None):
    lab = pd.read_csv(path or PACK / "labels.csv")
    if lab.label.isna().all():
        print("no owner labels yet: stage (c) is pending")
        return
    df = pd.read_csv(PACK / "key_do_not_show.csv").merge(lab, on="no")
    odd, even = df[df.no % 2 == 1], df[df.no % 2 == 0]
    grid = list(itertools.product((.15, .2, .25, .3, .35), (1.0, 1.25, 1.5, 2.0, 2.5), (.3, .4, .5, .6, .7)))
    default = (0.25, 1.5, 0.5)
    best = max(grid, key=lambda k: (evaluate(odd, k)["agree"], -sum(abs(a - b) for a, b in zip(k, default))))
    res = evaluate(even, best)
    ok = (res["yes_in_adopted"] >= .75 and res["no_in_adopted"] <= .10 and res["yes_in_rejected"] <= .20
          and res["kappa"] >= .6)
    txt = f"fitted k_eq, k_tr, q_min (odd numbers, grid {len(grid)}): {best}\neven numbers: {res}\nRESULT: {'PASS' if ok else 'FAIL'}\n"
    (PACK / "fit_result.txt").write_text(txt)
    print(txt)


if __name__ == "__main__":
    make() if sys.argv[1] == "make" else fit(*sys.argv[2:])
