"""所有者が ○ と答えた24の形に、A と B の条件を当てる(形の点は round42/owner24_points.csv。判断の足より後は読まない)。 python owner46.py"""
from lib46 import *

P, bars = L.Z.load()
o = pd.read_csv(ROOT / "round42/owner24_points.csv")
assert len(o) == 24
out = []
for r in o.itertuples():
    sg = 1 if r.side == "long" else -1
    D = side(bars, "S1", sg)                      # S1 の入る足 = 5分足
    assert L.B.LADDERS["S1"][1] == "M5"
    h, l, c, a = D["h"], D["l"], D["c"], D["a"]
    assert pd.Timestamp(D["end"][r.brk]) == pd.Timestamp(r.time), ("足の番号が合わない", r.number)
    pts, necks = [int(x) for x in r.pts.split(";")], [int(x) for x in str(r.necks).split(";")]
    res = dict(number=r.number, form=r.form, side=r.side, necks=len(necks), lost_A="", lost_B="", b_excess_atr=0.0, b_close=False)
    if r.form == "hs":
        assert len(necks) == 2 and len(pts) == 3
        ok = neck_ok_A(h, l, pts[0], necks[0], necks[1], pts[2])
        res["lost_A"] = "" if ok else "消える"
    else:
        top = h[pts[0]:pts[-1] + 1].max()
        neck = max(h[n] for n in necks)
        x = np.arange(pts[0], pts[-1] + 1)
        if top > neck + 1e-9:
            res.update(lost_B="消える", b_excess_atr=round(float((top - neck) / a[r.brk]), 2), b_close=bool((c[x] > neck + M.BRK * a[x]).any()))
    out.append(res)
d = pd.DataFrame(out)
d.to_csv(OUT / "owner24_check.csv", index=False, encoding="utf-8-sig")
print(d.to_string(index=False))
print(d.groupby("form").size().to_dict(), "A で消える", list(d[d.lost_A != ""].number), "Bひげ で消える", list(d[d.lost_B != ""].number),
      "Bc(終値) で消える", list(d[(d.lost_B != "") & d.b_close].number))
