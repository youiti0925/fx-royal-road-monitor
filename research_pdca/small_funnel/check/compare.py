"""点検役の一覧と作った側の一覧を行ごとに比べ、回数を自分で数える。成績は計算しない。使い方: python compare.py 作業フォルダ 作った側の置き場"""
from build import *
SF = Path(sys.argv[2]); m, F, ST = get(TMP); D = {}
START_ = np.datetime64("2022-01-07"); dd = day(F["M5"].t[F["M5"].t >= START_]); DAYS = pd.DatetimeIndex(sorted({x for x in dd if x.weekday() < 5})); print("平日", len(DAYS))
NAME = {("H1>M5", "now"): "H1_base", ("M15>M5", "now"): "M15_base", ("M15>M1", "now"): "m1d_M15_now", ("M15>M1", "afterR"): "m1d_M15_afterR", ("M5>M1", "now"): "m1d_M5_now", ("M5>M1", "afterR"): "m1d_M5_afterR",
        ("H1>M5", "afterR"): "v_H1_neckR=右の底まで", ("M15>M5", "afterR"): "v_M15_neckR=右の底まで"}
for (lad, nk), f in NAME.items():
    d = D[lad, nk] = pd.read_pickle(TMP / f"{lad.replace('>', '-')}_{nk}.pkl"); b = pd.read_pickle(SF / f"{f}.pkl")
    b = b[b.method.isin(["reversal"] if nk == "afterR" and lad.endswith("M5") else ["reversal", "line_htf"])]; me = d[d.method.isin(b.method.unique())]
    key = lambda x: (x.side, str(x.time), x.etype, x.method, x.pattern); A = {key(x): x for x in me.itertuples()}; B_ = {key(x): x for x in b.itertuples()}; k = A.keys() & B_.keys()
    pr = sum(max(abs(getattr(A[z], c) - getattr(B_[z], c)) for c in ("entry", "stop", "target")) > 2e-5 for z in k); g = lambda x: x.rr_top >= 2 and not (x.pull_over or x.news or x.fall or x.band)
    gd = [z for z in k if bool(A[z].ok) != g(B_[z])]; op = sum(str(pd.Timestamp(A[z].opp)) != B_[z].opp for z in k if A[z].ok)
    print(lad, nk, "自分", len(A), "一覧", len(B_), "同じ", len(k), "| 値段の違い", pr, "決まりの違い", len(gd), [(z[0], z[1], round(A[z].rr, 4), B_[z].rr_top) for z in gd[:3]], "押しの底の違い", op, "| 自分だけ", len(A.keys() - k), "一覧だけ", len(B_.keys() - k))


def one(lads, nk):
    d = pd.concat([D[l, nk] for l in lads]); d = d[d.ok].sort_values(["time", "ladder", "method", "etype"], kind="stable"); return d.drop_duplicates(["side", "time"])


def legid(d, ht):
    ch = np.cumsum(np.r_[1, np.diff(ST[ht]) != 0]); return ch[np.searchsorted(F[ht].end, d.time.values.astype("datetime64[ns]"), side="right") - 1]


def sh(x):
    n = pd.Series(1, index=day(x.time)).groupby(level=0).sum().reindex(DAYS, fill_value=0); return "/".join(f"{(n == q).mean():.0%}" for q in (0, 1, 2)) + f"/{(n >= 3).mean():.0%}", int((~day(x.time).isin(DAYS)).sum())


if __name__ == "__main__":
    print("\n目標: 小さい波は1日数回(M200)")
    for name, lads, ht in (("5分足で入る2組", ("H1>M5", "M15>M5"), None), ("15分>1分", ("M15>M1",), "M15"), ("5分>1分", ("M5>M1",), "M5"), ("1分足の2組", ("M15>M1", "M5>M1"), "M15")):
        for nk in ("now", "afterR"):
            for k in (0, 5, 10, 15):
                d = one(lads, nk)
                if k: d = d[(d.spread > 1e-9) & (d.stop_w / d.spread >= k - 1e-6)]
                o = d.drop_duplicates(["side", "opp"]); f = d.drop_duplicates(["side", "top_time"]); r = lambda x: f"{len(x)}={len(x) / len(DAYS):.2f}"
                t = f"{name} {nk} 差の{k}倍 入り {r(d)} 機会 {r(o)} 最初 {r(f)}"
                if ht: q = d.assign(leg=legid(d, ht)); t += f" 流れごと {r(q.drop_duplicates(['side', 'leg']))}"
                print(t, "| 機会 0/1/2/3+ の日", *sh(o))
    print("\n流れ(上の足の向きが変わるまで)")
    for lad, ht in (("M15>M1", "M15"), ("M5>M1", "M5")):
        d = one((lad,), "now"); st = ST[ht]; ch = np.cumsum(np.r_[1, np.diff(st) != 0]); s0 = int(np.searchsorted(F[ht].end, START_, side="right")); L = pd.DataFrame(dict(leg=ch[s0:], st=st[s0:])); size = L.groupby("leg").size()
        q = d.assign(leg=legid(d, ht)); n = q.groupby("leg").size(); no = q.drop_duplicates(["side", "opp"]).groupby("leg").size(); fp = q.drop_duplicates(["side", "top_time"]).groupby("leg").size(); w = 15 if ht == "M15" else 5
        for nm, z in (("入り", n), ("機会", no), ("押しごと最初", fp)): print(lad, "流れ全部", len(size), "入りのある流れ", len(z), "|", nm, "ある流れだけの 1割/半分/9割/最大", *z.quantile([.1, .5, .9, 1]).values, "全部の流れの真ん中", z.reindex(size.index, fill_value=0).median(), "平均", round(z.mean(), 2))
        print("   流れの長さ(時間) 真ん中", size.median() * w / 60, "9割", size.quantile(.9) * w / 60, "| 入りのある流れ", size[size.index.isin(n.index)].median() * w / 60, "| 1日の流れ", round(len(size) / len(DAYS), 2), "| 上位1割の流れが持つ機会の割合", round(no.sort_values(ascending=False).head(len(size) // 10).sum() / no.sum(), 2))
