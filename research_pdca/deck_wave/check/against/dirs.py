"""向き・深さの列と、見出しの回数を作り直して study の表と比べる。使い方: python dirs.py studyの出力 作業フォルダ"""
from part import *
G, TMP = Path(sys.argv[1]), sys.argv[2]
if __name__ == "__main__":
    W = M.World(TMP); R0 = Rec(W); X = {k: tab(R0, d) for k, d in lists(G).items()}; pickle.dump(X, open(Path(TMP) / "x.pkl", "wb"))
    t = pd.read_csv(DW / "tables/against_entries_big.csv", encoding="utf-8-sig"); nm = {"元": "元の一覧", "斜め": "斜めの線(first)", "near": "三角 near", "long2": "三角 long2 両側"}
    for s_, name in nm.items():
        for lad in LADS[:2]:
            a, b = X[s_, lad], t[(t.set == name) & (t.ladder == lad.replace("-", ">"))].reset_index(drop=True); same = len(a) == len(b) and (a.time == b.time).all() and (a.side == b.side).all(); print(name, lad, len(a), len(b), "並び同じ", same, "向きの違い", {q: int((a[q] != b[f"dir_{q}_same"]).sum()) for q in ("H1", "H4", "D", "W")}, "深さの違い", int((~np.isclose(a.depth, b.depth, atol=1e-6, equal_nan=True)).sum()), "今の深さ", int((~np.isclose(a.now, b.depth_now, atol=1e-6, equal_nan=True)).sum()))
    r8 = pd.concat(X["long2", l] for l in LADS[:2]); g = pd.concat(X[k, l] for k in nm for l in LADS)
    for f, ls in FR.items():
        big = f[0] == "大"
        for who, ks in (("元", ("元",)), ("全部の方法", tuple(nm))):
            d = pd.concat([X[k, l] for l in ls for k in ks]); print(f"\n{f} {who}: 今 {n(d, big)}")
            for q, m in (("日足が逆でない", d.D != -1), ("  うち日足が不明(まだ向きが決まる前)", d.D == 0), ("日足と4時間が同じ", (d.D == 1) & (d.H4 == 1)), ("4時間が逆でなく日足も逆でない", (d.D != -1) & (d.H4 != -1)), ("日足と週足が同じ", (d.D == 1) & (d.W == 1)), ("日足同じ・週足が逆でない", (d.D == 1) & (d.W != -1))): print("   ", q, n(d[m], big))
    d = pd.concat([X["元", l] for l in LADS[:2]]).drop_duplicates(["side", "time"]); q = d.depth.quantile
    print("\n深さ(大2組 元)", len(d), "1割/4分の1/半分/4分の3/9割/最大", [round(q(z), 2) for z in (.1, .25, .5, .75, .9, 1)], "50-61.8%の中", round(((d.depth >= .5) & (d.depth <= .618)).mean(), 3), ">.618", round((d.depth > .618).mean(), 3), ">.786", round((d.depth > .786).mean(), 3), ">1", round((d.depth > 1).mean(), 3))
    print("波の端を後で超えていた(まだ閉じていない上の足の中)", int(d.beyond.sum()), "| 波の端が利確の値段と違う", int((np.abs(d.leg_end - d.target) > 1e-6).sum()), "| 波の高さ÷上の足のATR 1割/半分/9割", d.atr.quantile([.1, .5, .9]).round(1).tolist(), "3倍未満", round((d.atr < 3).mean(), 2))
    big_ = d.fib_big; lo = d.fib_last; print("別の波で測ると: 記録の fib_last(直近の谷から) 真ん中", lo.median(), ">.786", round((lo > .786).mean(), 2), "| fib_big(250本の底から) 真ん中", big_.median(), "50-61.8%", round(((big_ >= .5) & (big_ <= .618)).mean(), 3), ">.786", round((big_ > .786).mean(), 2), "| against の深さと0.05超違う: fib_last", round((np.abs(lo - d.depth) > .05).mean(), 2), "fib_big", round((np.abs(big_ - d.depth) > .05).mean(), 2))
    for w in ("D", "W"):
        i = int(np.nonzero(W.ST[w])[0][0]); print(w, "向きが初めて決まる", W.F[w].end[i], "その後 不明の足", int((W.ST[w][i:] == 0).sum()))
    p = ("2023-08-02", "2022-06-29", "2024-04-08", "2024-03-13", "2023-09-12", "2022-10-10"); r8 = r8.assign(jst=(pd.to_datetime(r8.time) + pd.Timedelta("9h")).dt.strftime("%Y-%m-%d"))
    print("\nround69 の6枚"); print(pd.concat([r8[r8.jst == z].drop_duplicates(["side", "time"]).assign(絵=k + 1) for k, z in enumerate(p)])[["絵", "lad", "side", "time", "H1", "H4", "D", "W", "depth", "now", "leg_start", "leg_end", "bars", "legbars"]].round(3).to_string(index=False))
