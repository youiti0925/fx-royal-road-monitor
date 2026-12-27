"""3つ目の実験(探索。PLAN.md の third experiment)。王道の本番の成績ではない。入る決まりは選ばない。
期間と足は run.py と同じ。使い方: python factors.py mainline2_lists.pkl がある所"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

import outcome as O
import run as R
import sweep as S

sys.path.append(str(R.STUDY.parent / "deck_wave/code"))
import data as D  # make と atr だけ使う(read_m1 は呼ばない)

ORIG = "元の一覧(反転の型+抜けた線)"
LADDERS = {"大2組(機会ごと1回)": R.BIG, **{x: (x,) for x in R.SMALL}}
TARGETS = ("1.0", "2.0", "list")
KEY = ["source", "ladder", "side", "time", "etype", "pattern"]
SPLIT = pd.Timestamp("2022-08-06")
UNKNOWN = ("不明", "対象外")
SHUFFLES, SEED, MIN_N = 2000, 1, 5
IN, NO = "資料にある", "資料にない"
MATERIAL = {
    "向き(買い/売り)": NO, "週足の向き": IN + " K07", "日足の向き": IN + " K07 K08", "4時間足の向き": IN + " K07 K08",
    "1時間足の向き": IN + " K07", "そろった足の数": IN + " K07(数えるのは AI)",
    "日足20平均の上下": IN + " K50(20本は AI)", "日足20平均(取引の向きから)": IN + " K50(20本は AI)",
    "日足200平均の上下": IN + " K50(200本は AI)", "日足200平均(取引の向きから)": IN + " K50(200本は AI)",
    "大きい波の戻し": IN + " K31", "最後の波の戻し": IN + " K31", "K27の印": IN + " K27(測り方は AI)",
    "入り方": IN + " K43", "型の種類": IN + " K33 K38", "首の傾き": IN + " K35(数字は AI)", "型の大きさ÷押し": NO,
    "損切り(pips)": NO, "損切り÷ATR": NO, "一覧の利益÷損": IN + " K56(2倍の下限だけ)", "時間帯": NO, "曜日": NO,
    "前の日の高値安値まで": IN + " K10(前の日を使うのは AI)", "直近8本の値幅": IN + " K27のため(測り方は AI)", "月": NO}


def entries(m51, m):
    d = R.trades()
    d = d[d.source == ORIG].reset_index(drop=True)
    x = pd.read_pickle(Path(m51) / "mainline2_lists.pkl")[ORIG].copy()
    x["source"], x["time"] = ORIG, pd.to_datetime(x.time)
    x = x[KEY + ["dir_W", "dir_D", "dir_H4", "dir_H1", "big_depth", "shape_ratio"]]
    n = len(d)
    d = d.merge(x, on=KEY, how="left", validate="one_to_one")
    assert len(d) == n and d.dir_D.notna().all()
    bars = {tf: D.make(m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c")), tf)
            for tf in ("D", "M15", "M5", "M1")}
    day = bars["D"]
    sma = {k: pd.Series(day.c).rolling(k).mean().values for k in (20, 200)}
    rows = []
    for r in d.itertuples():
        b = bars[r.ladder.split(">")[1]]
        e = int(np.searchsorted(b.end, np.datetime64(r.time)))
        assert b.end[e] == np.datetime64(r.time) and abs(b.c[e] - r.entry) < 1e-6
        j = int(np.searchsorted(day.end, np.datetime64(r.time), side="right")) - 1   # 閉じた日足だけ
        s = 1 if r.side == "long" else -1
        level = day.h[j] if s > 0 else day.l[j]
        row = dict(atr_pips=b.a[e] / O.PIP, range8_atr=(b.h[e - 7:e + 1].max() - b.l[e - 7:e + 1].min()) / b.a[e],
                   prior_R=s * (level - r.entry) / (s * (r.entry - r.stop)))
        for k, v in sma.items():
            row[f"sma{k}"] = v[j]
        rows.append(row)
    return pd.concat([d, pd.DataFrame(rows)], axis=1)


def factors(x):
    """足の組1つぶん(機会ごと1回の後)の要因。数の区切りはこの組の真ん中の値。"""
    s = np.where(x.side == "long", 1, -1)
    lab = lambda v: pd.Series(v, index=x.index, dtype=object)
    rel = lambda col: lab(np.where(x[col] == "不明", "不明", np.where((x[col] == "上") == (s > 0), "同じ", "逆")))
    f = {"向き(買い/売り)": lab(x.side), "週足の向き": rel("dir_W"), "日足の向き": rel("dir_D"),
         "4時間足の向き": rel("dir_H4"), "1時間足の向き": rel("dir_H1")}
    f["そろった足の数"] = lab(sum((f[k] == "同じ").astype(int) for k in
                              ("週足の向き", "日足の向き", "4時間足の向き", "1時間足の向き")).astype(str))
    for k in (20, 200):
        avg, above = x[f"sma{k}"], x.entry > x[f"sma{k}"]
        f[f"日足{k}平均の上下"] = lab(np.where(avg.isna(), "不明", np.where(above, "上", "下")))
        f[f"日足{k}平均(取引の向きから)"] = lab(np.where(avg.isna(), "不明", np.where(above == (s > 0), "同じ", "逆")))
    def cut(v, edges, names, none="不明"):
        return pd.cut(v, [-np.inf, *edges, np.inf], labels=names).astype(object).fillna(none)
    depth = ["<=50", "50-61.8", "61.8-78.6", ">78.6"]
    f["大きい波の戻し"] = cut(x.big_depth, [.5, .618, .786], depth)
    f["最後の波の戻し"] = cut(x.last_depth, [.5, .618, .786], depth)
    base = R.buckets(x)
    f["K27の印"], f["首の傾き"], f["入り方"] = lab(base["K27"]), lab(base["neck_tilt"]), lab(x.etype)
    f["型の種類"] = lab(x.pattern)
    for name, v in (("型の大きさ÷押し", x.shape_ratio), ("損切り(pips)", x.risk_pips),
                    ("損切り÷ATR", x.risk_pips / x.atr_pips), ("一覧の利益÷損", x.rr), ("直近8本の値幅", x.range8_atr)):
        med = v.median()
        f[name] = lab(np.where(v.isna(), "対象外", np.where(v <= med, "真ん中以下", "真ん中超")))
    hour = x.time.dt.hour
    f["時間帯"] = lab(np.select([hour < 7, hour < 13, hour < 21], ["東京", "ロンドン", "ニューヨーク"], "その他"))
    ny = x.time.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    f["曜日"] = lab(np.array(list("月火水木金土日"))[ny.dt.weekday])
    f["前の日の高値安値まで"] = lab(np.where(x.prior_R <= 0, "もう越えた", np.where(x.prior_R < 2, "2R未満", "2R以上")))
    f["月"] = lab(x.time.dt.strftime("%Y-%m"))
    assert set(f) == set(MATERIAL)
    return f


def tests_of(groups):
    """数える (要因, 区分)。2つに分かれる要因は片方だけ。"""
    seen = {}
    for _, f in groups.values():
        for name, v in f.items():
            seen.setdefault(name, set()).update(set(v) - set(UNKNOWN))
    out = []
    for name, vals in seen.items():
        vals = sorted(vals)
        out += [(name, v) for v in (vals[:1] if len(vals) == 2 else vals if len(vals) > 2 else [])]
    return out


def diffs(groups, tests, values):
    """values[組] = (件数 × 並べ方 × 利確) の R(open は nan)。戻り値 = (組, 前後半, 要因, 並べ方, 利確) の差。"""
    out = []
    for lad, (x, f) in groups.items():
        V = values[lad]
        per_half = []
        for half in (x.time < SPLIT, x.time >= SPLIT):
            h = half.values
            A = np.stack([(f[n] == v).values[h] for n, v in tests]).astype(float)          # 区分
            B = np.stack([(~f[n].isin(UNKNOWN) & (f[n] != v)).values[h] for n, v in tests]).astype(float)
            ok = (~np.isnan(V[h])).astype(float)
            val = np.nan_to_num(V[h])
            na, nb = (np.einsum("ti,ipk->tpk", M, ok) for M in (A, B))
            sa, sb = (np.einsum("ti,ipk->tpk", M, val) for M in (A, B))
            with np.errstate(invalid="ignore", divide="ignore"):
                d = sa / na - sb / nb
            d[(na < MIN_N) | (nb < MIN_N)] = np.nan
            per_half.append(d)
        out.append(per_half)
    return np.array(out)


def flags(d):
    """(要因, 並べ方, 利確) ごとの そろう組の数(+と−)、印、緩い印。"""
    pos = ((d[:, 0] > 0) & (d[:, 1] > 0)).sum(0)
    neg = ((d[:, 0] < 0) & (d[:, 1] < 0)).sum(0)
    clean = ((pos >= 2) & (neg == 0)) | ((neg >= 2) & (pos == 0))
    return pos, neg, clean, (pos >= 2) | (neg >= 2)


def main(m51):
    m = R.read_m1()
    d = entries(m51, m)
    res = S.sweep(d, m.t.values, *(m[c].values for c in ("BidOpen", "BidHigh", "BidLow")))
    res["R"] = res["R_04"]
    wide = res.pivot(index="id", columns="target_mult", values=["result", "R"])
    groups, table = {}, []
    for lad, lads in LADDERS.items():
        x = R.first_per_opp(d[d.ladder.isin(lads)])
        f = factors(x)
        groups[lad] = (x, f)
        for t in TARGETS:
            result, val = wide["result"][t].loc[x.index], wide["R"][t].loc[x.index].astype(float)
            for name, lab in f.items():
                for bucket in sorted(set(lab)):
                    k = lab == bucket
                    w, l = int((result[k] == "win").sum()), int((result[k] == "loss").sum())
                    lo, hi = O.wilson(w, w + l)
                    table.append(dict(ladder=lad, target=t, factor=name, material=MATERIAL[name], bucket=bucket,
                                      n=int(k.sum()), wins=w, losses=l, open=int(k.sum()) - w - l,
                                      win_rate=w / (w + l) if w + l else np.nan, ci95_low=lo, ci95_high=hi,
                                      total_R=val[k].sum(), avg_R=val[k].mean()))
    save = lambda t, n: t.to_csv(R.T / n, index=False, encoding="utf-8-sig")
    save(pd.DataFrame(table).round(3), "factors_onefactor.csv")
    d.drop(columns=["result", "exit_time", "gap", "same_bar", "pips_03", "R_03", "pips_10", "R_10", "hold_min",
                    "entry_vs_close_pips"]).to_csv(R.T / "factors_entries.csv", index=False, encoding="utf-8-sig")

    tests = tests_of(groups)
    base = {lad: np.stack([wide["R"][t].loc[x.index].astype(float).values for t in TARGETS], 1)
            for lad, (x, _) in groups.items()}
    real = diffs(groups, tests, {k: v[:, None, :] for k, v in base.items()})
    pos, neg, clean, loose = (a[:, 0, :] for a in flags(real))
    rng = np.random.default_rng(SEED)
    count = {"clean": [], "loose": [], "all3": []}
    for _ in range(SHUFFLES // 200):
        shuffled = {}
        for lad, (x, _) in groups.items():
            v = np.repeat(base[lad][:, None, :], 200, 1)
            for half in (x.time < SPLIT, x.time >= SPLIT):
                idx = np.flatnonzero(half.values)
                order = np.argsort(rng.random((len(idx), 200)), axis=0)
                v[idx] = base[lad][idx][order]
            shuffled[lad] = v
        _, _, c, lo_ = flags(diffs(groups, tests, shuffled))
        count["clean"] += list(c.sum(0))
        count["loose"] += list(lo_.sum(0))
        count["all3"] += list(c.all(2).sum(0))
    rows = []
    for k, (name, bucket) in enumerate(tests):
        for q, t in enumerate(TARGETS):
            row = dict(factor=name, bucket=bucket, material=MATERIAL[name], target=t, ladders_plus=int(pos[k, q]),
                       ladders_minus=int(neg[k, q]),
                       verdict=("差+" if pos[k, q] else "差−") if clean[k, q] else
                       "逆の組あり" if loose[k, q] else "安定した差なし",
                       testable_ladders=int((~np.isnan(real[:, :, k, 0, q])).all(1).sum()))
            for i, lad in enumerate(groups):
                row[f"{lad} 前半"], row[f"{lad} 後半"] = real[i, 0, k, 0, q], real[i, 1, k, 0, q]
            rows.append(row)
    fl = pd.DataFrame(rows).round(3)
    save(fl, "factors_flags.csv")
    chance = []
    for q, t in enumerate(TARGETS):
        chance += [dict(target=t, rule=kind, flagged=int(got[:, q].sum()))
                   for kind, got in (("clean", clean), ("loose", loose))]
    for row in chance:
        q = TARGETS.index(row["target"])
        c = np.array(count[row["rule"]])[q::3]
        row.update(chance_mean=c.mean(), chance_p95=np.percentile(c, 95), share_at_least=(c >= row["flagged"]).mean())
    c = np.array(count["all3"])
    n3 = int(clean.all(1).sum())
    chance.append(dict(target="3つ全部", rule="clean", flagged=n3, chance_mean=c.mean(),
                       chance_p95=np.percentile(c, 95), share_at_least=(c >= n3).mean()))
    testable = fl[fl.testable_ladders >= 2]
    info = dict(factors=len(MATERIAL), factors_tested=testable.factor.nunique(), tests=len(tests),
                tests_testable={t: int((testable.target == t).sum()) for t in TARGETS})
    print(info)
    print("untestable factors", sorted(set(MATERIAL) - set(testable.factor)))
    ch = pd.DataFrame(chance).round(3)
    save(ch, "factors_chance.csv")
    print(ch.to_csv(index=False))
    print(fl[fl.verdict.str.startswith("差")].drop(columns="material").to_csv(index=False))

    shorts = []
    for lad, (x, f) in groups.items():
        for t in TARGETS:
            result, val = wide["result"][t].loc[x.index], wide["R"][t].loc[x.index].astype(float)
            for side in ("short", "long"):
                base_side = x.side == side
                cells = [("全部", base_side)]
                cells += [(f"日足={a} 週足={b}", base_side & (x.dir_D == a) & (x.dir_W == b))
                          for a in ("上", "下", "不明") for b in ("上", "下", "不明")]
                cells += [("週足が逆(足すと消える)", base_side & (f["週足の向き"] == "逆")),
                          ("週足が逆でない(残る)", base_side & (f["週足の向き"] != "逆"))]
                for name, k in cells:
                    if not k.sum():
                        continue
                    w, l = int((result[k] == "win").sum()), int((result[k] == "loss").sum())
                    lo, hi = O.wilson(w, w + l)
                    shorts.append(dict(ladder=lad, target=t, side=side, cell=name, n=int(k.sum()), wins=w, losses=l,
                                       win_rate=w / (w + l) if w + l else np.nan, ci95_low=lo, ci95_high=hi,
                                       total_R=val[k].sum(), first=str(x.time[k].min()), last=str(x.time[k].max())))
    sh = pd.DataFrame(shorts).round(3)
    save(sh, "factors_shorts.csv")
    print(sh[sh.side == "short"].drop(columns=["ci95_low", "ci95_high"]).to_csv(index=False))
    for lad, (x, f) in groups.items():
        print(lad, len(x), {k: int((f["週足の向き"] == k).sum()) for k in ("同じ", "逆", "不明")},
              "sma200 known", int(x.sma200.notna().sum()), "sma20 known", int(x.sma20.notna().sum()))


if __name__ == "__main__":
    main(sys.argv[1])
