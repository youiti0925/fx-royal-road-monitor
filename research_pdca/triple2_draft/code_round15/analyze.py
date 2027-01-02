"""round15: まとも と おかしい の分け具合。features.csv だけを読む。勝ち負けは使わない。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "round15"
# 特徴: (日本語の名前, 目の理由から見て「よい」向き。+ は大きい方がよい、- は小さい方がよい、0 はどちらも)
FEAT = {
    "hours_ext_to_entry": ("底(天井)から入るまでの時間(時間)", 1),
    "bars_ext_to_entry": ("底(天井)から入るまでの本数", 1),
    "shape_span_bars": ("形の長さ(本。12回目の絵は測れない)", 1),
    "span_over_leg": ("形の長さ ÷ 戻りの最後の動きの長さ", 1),
    "straight_range3_atr": ("底へ向かう動きの大きさ(直前の中くらい足3本)", -1),
    "straight_range6_atr": ("底へ向かう動きの大きさ(同6本)", -1),
    "straight_range12_atr": ("底へ向かう動きの大きさ(同12本)", -1),
    "largest_bar_share": ("最後の動きのうち一番大きい1本の割合", -1),
    "wick_atr": ("底(天井)の足のひげの長さ", -1),
    "break_bar_atr": ("抜けた足の大きさ", -1),
    "entry_from_neck_atr": ("入る値段とネックの遠さ", -1),
    "depth": ("戻りの深さ(大きい波の何割)", 0),
    "right_test_height": ("2回目の底の高さ(0=底と同じ、1=ネック)", -1),
    "left_test_height": ("1回目(左)の底の高さ(同じ物差し)", -1),
    "mid_higher_low": ("中くらいの足で安値が切り上がった(1=はい)", 1),
    "days_since_wave_end": ("大きい波の端からの日数", -1),
    "shape_height_wave_atr": ("形の高さ(大きい足のふだんの幅で割る)", 1),
    "hours_since_week_open": ("週の始まりからの時間", 1),
}


def bal(x, good, sign, thr):
    keep = np.isnan(x) | (sign * x >= sign * thr)
    return (keep[good].mean() + (~keep[~good]).mean()) / 2, keep


def cuts(x):
    v = np.unique(x[~np.isnan(x)])
    return (v[1:] + v[:-1]) / 2


def best_single(x, good):
    ok = ~np.isnan(x)
    x, good = x[ok], good[ok]
    res = max(((bal(x, good, s, t)[0], s, t) for s in (1, -1) for t in cuts(x)), key=lambda r: r[0])
    pair = x[good][:, None] - x[~good][None, :]
    auc = ((pair > 0).sum() + 0.5 * (pair == 0).sum()) / pair.size
    return res, auc


def rules(d):
    out = []
    for f, (_, s) in FEAT.items():
        x = d[f].values.astype(float)
        for sign in ((s,) if s else (1, -1)):
            for t in cuts(x):
                out.append((f, sign, t, np.isnan(x) | (sign * x >= sign * t)))
    return out


def search(d, min_keep=0.8, n=4, width=300):
    """まとも を min_keep 以上残して、おかしい を一番多く落とす4つまでの組(幅を限った総当たり)。"""
    good = (d.verdict == "まとも").values
    R = rules(d)
    K = np.array([r[3] for r in R])
    G, B = K[:, good], K[:, ~good]
    need = int(np.ceil(min_keep * good.sum() - 1e-9))
    beam = [((), np.ones(good.sum(), bool), np.ones((~good).sum(), bool))]
    best = None
    for depth in range(1, n + 1):
        cand = {}
        for ids, g, b in beam:
            ng, nb = (G & g), (B & b)
            sg, sb = ng.sum(1), nb.sum(1)
            ok = np.nonzero(sg >= need)[0]
            order = ok[np.lexsort((-sg[ok], sb[ok]))][:width]
            for j in order:
                key = tuple(sorted(ids + (int(j),)))
                cand[(ng[j].tobytes(), nb[j].tobytes())] = (key, ng[j], nb[j])
        beam = sorted(cand.values(), key=lambda c: (c[2].sum(), -c[1].sum()))[:width]
        top = beam[0]
        score = (top[2].sum(), -top[1].sum())
        if best is None or score < best[0]:
            best = (score, top[0])
    return [R[j][:3] for j in dict.fromkeys(best[1])]


def apply(d, rs):
    keep = np.ones(len(d), bool)
    for f, s, t in rs:
        x = d[f].values.astype(float)
        keep &= np.isnan(x) | (s * x >= s * t)
    return keep


def tally(d, keep):
    return {v: (int(keep[d.verdict.values == v].sum()), int((d.verdict == v).sum())) for v in ("まとも", "あやしい", "おかしい")}


def main():
    d = pd.read_csv(OUT / "features.csv", encoding="utf-8-sig")
    u = d[d.used].reset_index(drop=True)
    rank = []
    for f, (name, sign) in FEAT.items():
        r = dict(feature=f, name=name)
        for tag, s in (("", u), ("all_", d)):
            two = s[s.verdict != "あやしい"]
            x, good = two[f].values.astype(float), (two.verdict == "まとも").values
            (acc, sg, t), auc = best_single(x, good)
            _, keep = bal(x, good, sg, t)
            ok = ~np.isnan(x)
            r.update({tag + "n_good": int((ok & good).sum()), tag + "n_bad": int((ok & ~good).sum()),
                      tag + "med_good": np.nanmedian(x[good]), tag + "med_bad": np.nanmedian(x[~good]),
                      tag + "med_mid": np.nanmedian(s[s.verdict == "あやしい"][f].astype(float)),
                      tag + "dir": "以上" if sg > 0 else "以下", tag + "thr": t,
                      tag + "keep_good": int((keep & good & ok).sum()), tag + "drop_bad": int((~keep & ~good & ok).sum()),
                      tag + "bal": acc, tag + "auc": auc, tag + "same_way": bool(sign == 0 or sg == sign)})
        rank.append(r)
    rank = pd.DataFrame(rank).sort_values("bal", ascending=False)
    rank.round(3).to_csv(OUT / "rank.csv", index=False, encoding="utf-8-sig")
    print(rank[["feature", "n_good", "n_bad", "med_good", "med_mid", "med_bad", "dir", "thr", "keep_good", "drop_bad", "bal", "auc", "all_bal", "same_way"]].round(2).to_string(index=False))

    two = u[u.verdict != "あやしい"].reset_index(drop=True)
    for mk in (0.9, 0.8, 0.7):
        for n in (1, 2, 3, 4):
            rs = search(two, mk, n)
            print(mk, n, [(f, "以上" if s > 0 else "以下", round(float(t), 3)) for f, s, t in rs], "unique", tally(u, apply(u, rs)), "all", tally(d, apply(d, rs)))
    # 1件ずつ抜いて選び直す(しきい値の当てはめ過ぎを見る)
    for mk in (0.8,):
        kept = []
        for i in range(len(two)):
            rs = search(two.drop(i).reset_index(drop=True), mk, 4, width=150)
            kept.append(bool(apply(two.iloc[[i]], rs)[0]))
        print("LOO", mk, tally(two, np.array(kept)))
    print(pd.crosstab(u.depth_group, u.verdict))
    print(pd.crosstab(d.depth_group, d.verdict))
    print(pd.crosstab(u.mid_higher_low, u.verdict))
    print(u.groupby(["ladder", "verdict"]).size())


if __name__ == "__main__":
    main()
