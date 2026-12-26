"""絵で気になった2種類が何回あるか。落とす決まりは足さない(M170)。数えるだけ。"""
import pandas as pd
from total import WEEKS, Z, HERE, clean

mk = Z.Market()
L = mk.bars("M15")
out = []
for name, p in (("今", {}), ("2つ外す", dict(atlow=0, rswing=0))):
    d = clean(mk, Z.find(mk, (("H4", "M15"),), p))
    d = d[d.rr_top >= 2].drop_duplicates(["side", "time", "entry", "stop"]).copy()
    q = (d.p_Hd - d.p_A) / (d.p_R - d.p_Hd)
    d["lop"] = (q > 4) | (q < 0.25)
    # 戻りの入りで、抜けた後に、首から利確までの半分以上をもう動いていた物(判断の足まで)
    s = d.side.map({"long": 1, "short": -1})
    far = [((L.h[b + 1:i + 1].max() if k > 0 else -L.l[b + 1:i + 1].min()) - k * n) / (k * (g - n)) if e == 2 else 0
           for b, i, k, n, g, e in zip(d.break_i, d.i, s, d.neck, d.target_top, d.etype)]
    d["moved"] = pd.Series(far, index=d.index) >= 0.5
    o = Z.opportunities
    for lab, x in (("全部", d), ("左右の間が4倍以上違う三尊", d[d.lop]), ("もう半分以上動いた後の戻り", d[d.moved]),
                   ("どちらでもない", d[~d.lop & ~d.moved]), ("損の幅10pips未満", d[(d.entry - d.stop).abs() < 0.10])):
        out.append(dict(case=name, kind=lab, entries=len(x), opp=o(x), opp_week=round(o(x) / WEEKS, 2)))
t = pd.DataFrame(out); t.to_csv(HERE / "odd.csv", index=False); print(t.to_string(index=False))
