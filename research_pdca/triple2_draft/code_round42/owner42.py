"""所有者が ○ と答えた 24 の形(M169・M170)の点を、2回目と同じコードで作り直して、位置を取り出す。絵は描かない。"""
import os
import sys
import lib42 as Z
from lib42 import np, pd
os.environ["TRIPLE2_CACHE"] = str(Z.SCR / "t2cache")
(Z.SCR / "t2cache").mkdir(exist_ok=True)

if __name__ == "__main__":
    for m in ("common", "candles", "lines", "record", "rules", "targets", "finder", "values", "directions", "indicators", "shapes"):
        sys.modules.pop(m, None)
    sys.path[:] = [p for p in sys.path if "big_wave/code" not in p]
    sys.path.insert(0, str(Z.ROOT / "code_round2"))
    import draw_round2 as D
    sides = {s.side: s for s in (D.Side(D.BARS, sign, D.P, D.STATES) for sign in (1, -1))}
    picked, total = D.choose(sides)
    old = pd.read_csv(Z.ROOT / "round2/shapes.csv")
    rows = []
    for n, r in enumerate(picked, 1):
        o = old.iloc[n - 1]
        assert (o.completed_utc, o.side, o.kind) == (r["completed_utc"], r["side"], r["kind"]) and abs(o.height_pips - r["height_pips"]) < 1e-6
        p = r["pat"]
        rows.append(dict(number=n, side=r["side"], form=p["kind"], pts=";".join(map(str, p["pts"])), necks=";".join(map(str, p["necks"])), brk=p["brk"], time=r["completed_utc"]))
    pd.DataFrame(rows).to_csv(Z.OUT / "owner24_points.csv", index=False)
    D.BARS["M5"].to_pickle(Z.SCR / "m5_round2.pkl")
    print(pd.DataFrame(rows).to_string(), D.P.k_m5)
