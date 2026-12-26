"""2: 所有者が ○ の形と、点検役が見た今の場面を比べる。境目の数字は作らない。○の範囲の外に出る性質と、その場面の数だけ出す。
同じ場面が何回も点検されているので、場面(向き・時刻・足・形)で1つにまとめ、答えは一番悪い物と、割れたかを残す。"""
import lib42 as Z
from lib42 import np, pd
import json

RANK = {"まとも": 0, "あやしい": 1, "おかしい": 2}
HS = ["size_atr", "size_atr4", "bars_first_to_break", "hours_first_to_break", "bars_min_leg", "bars_max_leg", "leg_ratio", "left_above_head", "right_above_head", "shoulder_diff", "left_own_depth",
      "right_own_depth", "neck_slope_over_size", "lead_over_size", "decision_above_neck_atr", "skipped_deeper_right", "skipped_swing", "unmarked_lows", "neck_points", "wave_deepest", "wave_now"]
JA = dict(size_atr="形の高さ(入る足のATR)", size_atr4="形の高さ(4時間足のATR)", bars_first_to_break="左の点から抜けまで(本)", hours_first_to_break="左の点から抜けまで(時間)", bars_min_leg="短い方の脚(本)", bars_max_leg="長い方の脚(本)",
          leg_ratio="左右の脚の長さの比", left_above_head="左の肩の頭からの離れ(高さ比)", right_above_head="右の肩の頭からの離れ(高さ比)", shoulder_diff="左右の肩の差(高さ比)", left_own_depth="左の肩と首の差(高さ比)", right_own_depth="右の肩と首の差(高さ比)",
          neck_slope_over_size="2つの首の点の差(高さ比)", lead_over_size="形の前の動き(高さ比)", decision_above_neck_atr="判断の時、2点を結ぶ首からの離れ(ATR)", skipped_deeper_right="頭と右の肩の間の、もっと高い山の数", skipped_swing="飛ばした山の振れ(高さ比)",
          unmarked_lows="印の無い山の数", neck_points="首の点の数", wave_deepest="大きい波の中の場所(一番深い戻り)", wave_now="大きい波の中の場所(判断の時)")


def dedupe(d):
    d = d.assign(bad=d.verdict.map(RANK), tf=d.tf.fillna("?"))
    g = d.sort_values("bad").groupby(["side", "time", "tf", "family", "kind"], dropna=False)
    out = g.tail(1).copy()
    n = g.bad.agg(["min", "max", "size"]).reset_index()
    return out.merge(n, on=["side", "time", "tf", "family", "kind"]).assign(answers=lambda x: x["size"], split=lambda x: x["min"] != x["max"])


def auc(x, y):
    a, b = x.dropna(), y.dropna()
    if len(a) < 3 or len(b) < 3:
        return np.nan, np.nan, np.nan
    d = lambda p, q: ((p.values[:, None] > q.values[None]).mean() + 0.5 * (p.values[:, None] == q.values[None]).mean())
    real = d(a, b)
    z = np.r_[a, b]
    rng = np.random.default_rng(42)
    null = []
    for _ in range(4000):
        rng.shuffle(z)
        null.append(abs(d(pd.Series(z[:len(a)]), pd.Series(z[len(a):])) - 0.5))
    return real, float((np.sum(np.array(null) >= abs(real - 0.5) - 1e-12) + 1) / 4001), len(a) + len(b)


def main():
    d = pd.read_csv(Z.OUT / "all_scenes.csv", encoding="utf-8-sig")
    if "kind" not in d:
        d["kind"] = np.nan
    own24, own11 = d[d["round"] == 2], d[d["round"] == 16]
    u = dedupe(d[d.judge == "別の点検役"])
    print("点検役の答え", len(d[d.judge == "別の点検役"]), "→ 別々の場面", len(u), "答えが割れた場面", int(u.split.sum()), "/ 2回以上見た場面", int((u.answers > 1).sum()))
    raw = d[d.judge == "別の点検役"]
    fam = raw.assign(tf=raw.tf.fillna("?")).groupby(["family", "tf"]).verdict.value_counts().unstack(fill_value=0).reset_index()
    tot = fam.groupby("family")[["まとも", "あやしい", "おかしい"]].sum().reset_index().assign(tf="合計")
    al = pd.DataFrame([dict(family="全部", tf="合計", **fam[["まとも", "あやしい", "おかしい"]].sum())])
    fam = pd.concat([fam, tot, al], ignore_index=True)
    fam["答え"] = fam[["まとも", "あやしい", "おかしい"]].sum(axis=1)
    fam["まともでない割合"] = (1 - fam.まとも / fam.答え).round(2)
    fam["別々の場面"] = [len(u) if r.family == "全部" else int(((u.family == r.family) & ((u.tf == r.tf) | (r.tf == "合計"))).sum()) for r in fam.itertuples()]
    fam = fam[["family", "tf", "まとも", "あやしい", "おかしい", "答え", "まともでない割合", "別々の場面"]]
    fam.to_csv(Z.OUT / "verdicts_by_family.csv", index=False, encoding="utf-8-sig")
    print(fam.to_string())
    maker = d[(d["round"] == 40)]
    out = []
    for f, cols in (("三尊", HS), ("二番底・天井", ["size_atr", "size_atr4", "bars_first_to_break", "hours_first_to_break", "bars_min_leg", "lead_over_size", "decision_above_neck_atr", "wave_deepest", "wave_now"])):
        a, o11, t = own24[own24.family == f], own11[own11.family == f], u[u.family == f]
        m = maker[maker.family == f]
        for c in cols:
            x = a[c].dropna()
            both = pd.concat([x, o11[c].dropna()])
            y = t[c]
            lo, hi = x.min(), x.max()
            outs = (y < lo) | (y > hi)
            r, p, n = auc(t[t.bad > 0][c], t[t.bad == 0][c])
            out.append(dict(形=f, 性質=JA.get(c, c), 所有者24_数=len(x), 所有者24_一番小さい=lo, 所有者24_真ん中=x.median(), 所有者24_一番大きい=hi, 所有者11_範囲=f"{o11[c].min():.2f}〜{o11[c].max():.2f}" if o11[c].notna().any() else "", 今の場面_数=int(y.notna().sum()),
                            今_まともの真ん中=t[t.bad == 0][c].median(), 今_まともでないの真ん中=t[t.bad > 0][c].median(), 範囲の外=int(outs.sum()), 範囲の外_まとも=int((outs & (t.bad == 0)).sum()), 範囲の外_まともでない=int((outs & (t.bad > 0)).sum()),
                            両方の所有者の範囲の外=int(((y < both.min()) | (y > both.max())).sum()), 範囲の外_40回目=int(((m[c] < lo) | (m[c] > hi)).sum()), 順位の差_0_5なら差なし=r, 並べ替えのp=p))
    c = pd.DataFrame(out)
    c["p×比べた数"] = (c.並べ替えのp * c.並べ替えのp.notna().sum()).clip(upper=1)
    f = c.select_dtypes("float").columns
    c[f] = c[f].round(3)
    c.to_csv(Z.OUT / "compare.csv", index=False, encoding="utf-8-sig")
    print(c.drop(columns=["所有者11_範囲"]).to_string())
    h = u[u.family == "三尊"]
    h = h.assign(bug1=h.neck_points < 2, late=h.decision_above_neck_atr > own24[own24.family == "三尊"].decision_above_neck_atr.max(), early=(h.neck_points == 2) & (h.decision_above_neck_atr < 0))
    print(pd.crosstab([h.bug1, h.late, h.early], h.bad).to_string())
    print(h[h.bug1 | h.late | h.early][["round", "side", "time", "tf", "kind", "verdict", "answers", "split", "decision_above_neck_atr", "neck_points", "reason"]].to_string())
    print(u[u.split][["side", "time", "tf", "family", "min", "max", "answers"]].to_string())
    pd.to_pickle(u, Z.SCR / "unique.pkl")


if __name__ == "__main__":
    main()
