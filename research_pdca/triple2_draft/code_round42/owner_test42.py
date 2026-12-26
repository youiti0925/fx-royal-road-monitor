"""所有者が ○ と答えた 24 の形(5分足)と、16回目の 11(15分足)を、今の見つけ方と直した見つけ方が見つけるか。
波は見ない(2回目の形は波の中とは限らない)。形の中心(頭・底)と探し始めの足だけを渡し、所有者の絵の抜けの足までの値だけで見る。
「見つかる」= 抜けの足(その前後3本。ただし絵の足まで)で、同じ頭の形が首を終値で抜けたと判定される。"""
import lib42 as Z
from lib42 import np, pd, View, F
import finder42 as G

VERS = {"元のまま": (), "交互": ("alt",), "交互+斜めの首": ("alt", "line"), "交互+斜めの首+右の肩は一番高い山": ("alt", "line", "right")}


def first_break(V, A, s0, stop, fix, K):
    """s0 より後で A が一番低い、とした時の最初の抜け(元の finder の順で t を進める)。"""
    h, l, c, a = V.h, V.l, V.c, V.a
    for t in range(A + 1, stop + 1):
        if l[t] < l[A]:
            return None
        x = G.find_shape(h, l, a, V.sh, V.sl, t, A, s0, fix, K)
        if x is None:
            continue
        line, nb, q, p, form, n1 = x
        if not (c[t] >= line(t) + F.BRK * a[t] and F.MINLEN <= t - p <= F.MAXLEN):
            continue
        b0 = (q if form == "hs" and "line" in fix else nb) + 1
        z = np.arange(b0, t)
        if len(z) and (c[z] - F.BRK * a[z] >= line(z)).any():
            continue
        return dict(t=t, form=form, p=p, q=q, n1=n1, n2=nb)
    return None


def main():
    P, b = Z.bars()
    out = []
    o = pd.read_csv(Z.OUT / "owner24_points.csv")
    V = {(s, k): View(b, "M5", s, k) for s in (1, -1) for k in (3, 5)}
    for r in o.itertuples():
        s = 1 if r.side == "long" else -1
        pts, necks = [int(x) for x in r.pts.split(";")], [int(x) for x in str(r.necks).split(";")]
        for K in (3, 5):
            v = V[(s, K)]
            A = min(pts, key=lambda i: v.l[i])
            A = pts[0] + int(np.argmin(v.l[pts[0]:r.brk + 1]))
            s0 = pts[0] - 1                                # 左の点から探す(その前の押しは知らないので)
            for name, fix in VERS.items():
                x = first_break(v, A, s0 - 0, r.brk, fix, K)
                out.append(dict(number=r.number, 形=r.form, 山谷の左右の本数=K, 版=name, 見つかる=bool(x), 抜けの足のずれ=None if x is None else x["t"] - r.brk, 見つけた形=None if x is None else x["form"],
                                点が同じ=bool(x and x["p"] == pts[0] and x["q"] == pts[-1])))
    d = pd.DataFrame(out)
    d.to_csv(Z.OUT / "owner24_found.csv", index=False, encoding="utf-8-sig")
    g = d.assign(同じ足=d.抜けの足のずれ == 0, 同じ形=d.見つけた形 == d.形.replace("triple", "double"))
    g["三尊"] = np.where(g.形 == "hs", "三尊13", "二番底・3回11")
    print(g.groupby(["三尊", "山谷の左右の本数", "版"], sort=False)[["見つかる", "同じ足", "同じ形", "点が同じ"]].sum().to_string())
    print(d[(d.山谷の左右の本数 == 3) & d.版.isin(["元のまま", "交互+斜めの首"])].pivot(index="number", columns="版", values=["見つかる", "抜けの足のずれ", "見つけた形"]).to_string())


if __name__ == "__main__":
    main()
