"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
77 場面の入り方・損切り・利確(2 倍)は dride77 のまま、降り方だけを列で並べる。結果表は画面に出さない。
  python -B research_pdca/v9_maride/code/dride79_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M = sc.PIP, sc.EPS, sc.M
RULES = ("a", "e5", "be3", "be0", "e5be3", "e5be0")
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# entry / stop / target(t2) = dride77. 1m from in_utc, BUY Bid / SELL Ask. a = 10 days, stop first (time = life_end / data_end). e5 = close of the bar ending at +5 more than 3 pips against -> out at that close.
# be3 / be0: if a still open at +15 and prog15 < +3 (be0: < 0), from then on out at in_price (0 pips) when touched (from below if the +15 close is under in_price side, from above otherwise). Same bar: stop, then be, then target.
# e5be3 / e5be0: e5 first, else be3 / be0. prog15_pips = +15 close - in_price (+ = trade direction). *_armed: rule attached (regardless of e5)."""


def walk(px, sg, t, price, stop, t2, above):
    """+15 分からの 1 分足。above=True は入った値段より勝ち側にいる(落ちてきたら降りる)。"""
    life = t + pd.Timedelta("10D")
    w = px.iloc[px.index.searchsorted(t + 15 * M):px.index.searchsorted(life)]
    fav = (w.High if sg > 0 else w.Low).to_numpy()
    adv = (w.Low if sg > 0 else w.High).to_numpy()
    hs = sg * (adv - stop) <= EPS
    hb = (sg * (adv - price) <= EPS) if above else (sg * (fav - price) >= -EPS)
    ht = sg * (fav - t2) >= -EPS
    hit = np.flatnonzero(hs | hb | ht)
    if not len(hit):
        return None
    j = int(hit[0])
    why, level = ("stop", stop) if hs[j] else (("be", price) if hb[j] else ("target", t2))
    return why, round(float(sg * (level - price) / PIP), 2) + 0.0, int((w.index[j] + M - t) / M), w.index[j]


def main():
    d = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["in_utc"])
    key = pd.read_csv(sc.TAB / "dride77_key.csv", comment="#", parse_dates=["in_utc"])
    d = d.merge(key, on=["side", "in_utc"], validate="one_to_one")
    feat = pd.read_csv(sc.TAB / "dride77_features.csv", comment="#", parse_dates=["in_utc"])
    f = d.merge(feat[["side", "in_utc", "stop_pips", "prog15_pips"]], on=["side", "in_utc"], suffixes=("", "_f"))
    assert len(d) == 77 == len(f) and np.allclose(f.R_pips, f.stop_pips) and np.allclose(f.prog15_pips, f.prog15_pips_f)
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    res = []
    for q in d.sort_values("name").to_dict("records"):
        s, t = q["side"], q["in_utc"]
        sg = 1 if s == "BUY" else -1
        px = one[s]
        price, stop, t2 = q["in_price"], q["stop"], q["t2"]
        a = sc.outcome(dict(side=s, in_utc=t, status="ok", in_price=price, stop=stop, target=t2), px)
        why = a["reason"] if a["reason"] in ("stop", "target") else "time"
        base = (why, a["pips"], a["minutes"], a["out_utc"])
        ended = lambda n: why != "time" and a["out_utc"] < t + n * M
        c = {n: float(px.Close.iat[px.index.searchsorted(t + n * M) - 1]) for n in (5, 15)}
        g5, g15 = sg * (c[5] - price), sg * (c[15] - price)
        cut = not ended(5) and g5 < -3 * PIP - EPS
        v = {"a": base, "e5": ("e5", round(g5 / PIP, 2), 5, t + 4 * M) if cut else base}
        armed = {}
        for k, limit in (("be3", 3 * PIP), ("be0", 0.0)):
            armed[k] = int(not ended(15) and g15 < limit - EPS)
            v[k] = base
            if armed[k]:
                v[k] = walk(px, sg, t, price, stop, t2, g15 >= -EPS) or base
            v["e5" + k] = v["e5"] if cut else v[k]
        row = dict(name=q["name"], side=s, in_utc=t, prog15_pips=round(g15 / PIP, 1) + 0.0, be3_armed=armed["be3"], be0_armed=armed["be0"])
        for k in RULES:
            row.update({f"{k}_reason": v[k][0], f"{k}_pips": v[k][1], f"{k}_minutes": v[k][2]})
        row.update(a_out_utc=v["a"][3], be3_out_utc=v["be3"][3])
        res.append(row)
    r = pd.DataFrame(res)
    ref = pd.read_csv(sc.TAB / "dride77_result.csv", comment="#", parse_dates=["in_utc"])
    j = r.merge(ref, on=["side", "in_utc"], suffixes=("", "_77"))
    assert len(j) == 77
    for k, name in (("a", None), ("e5", "cut")):
        old = j[f"{k}_reason_77"].replace({"cut": "e5", "life_end": "time", "data_end": "time"})
        same = (j[f"{k}_reason"] == old).all() and np.allclose(j[f"{k}_pips"], j[f"{k}_pips_77"]) and (j[f"{k}_minutes"] == j[f"{k}_minutes_77"]).all()
        print(f"{k} same as dride77: {bool(same)}")
    with open(sc.TAB / "dride79_result.csv", "w", encoding="utf-8") as fh:
        fh.write(RESULT + "\n")
        r.to_csv(fh, index=False)
    with open(sc.TAB / "dride79_key.csv", "w", encoding="utf-8") as fh:
        r[["name", "side", "in_utc"]].to_csv(fh, index=False)
    print("rows", len(r), "| be3_armed", int(r.be3_armed.sum()), "be0_armed", int(r.be0_armed.sum()))


if __name__ == "__main__":
    main()
