"""実験。観測専用 / 売買未使用。両側に仕掛ける形(手順 TW)の結果の表を、決めてある組ごとに前の年・後の年でまとめるだけ(1 回。AI 設計者)。組:全部 / 両側とも 2 倍 / 2 倍の側だけ置く。横に、主の三角。"""
import sys, json
from pathlib import Path
V = Path(__file__).resolve().parents[1] / "v7_scenes"; sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "scripts")]
import study_gate, conditions_gate  # noqa: E401
study_gate.require(Path(__file__).resolve().parent); conditions_gate.require(V)
import numpy as np, pandas as pd  # noqa: E401
T = pd.read_csv(V / "tables/ROYAL1_TW.csv.gz", comment="#", dtype=str, keep_default_na=False)
L = {r["name"]: r["enter"] for r in pd.read_csv(V / "LOOKED.csv", dtype=str).to_dict("records")}
out = {}


def put(name, D):
    for y, k in (("前の年", D.t < "2023-02-01"), ("後の年", D.t >= "2023-02-01")):
        d = D[k]; n = len(d)
        days = d.t.str[:10]; g = d.R.groupby(days).agg(["sum", "count"]).to_numpy(float); rng = np.random.default_rng(20270103)
        b = [(lambda s: s[:, 0].sum() / s[:, 1].sum())(g[rng.integers(0, len(g), len(g))]) for _ in range(2000)] if len(g) > 1 else [np.nan]
        out[f"{name}・{y}"] = dict(回=n, 勝=int((d.p > 0).sum()), 平均R=round(d.R.mean(), 3), 幅=[round(float(x), 3) for x in np.percentile(b, [2.5, 97.5])], pips=round(d.p.sum(), 1))


def rows(pre, mask):
    d = T[mask & (T[pre + "出た値段"] != "") & T[pre + "当たった側"].isin(["up", "down"])]
    s = np.where(d[pre + "当たった側"] == "up", 1, -1); e, x, q = (d[pre + c].astype(float) for c in ("入った値段", "出た値段", "損切り"))
    p = s * (x - e) * 100
    return pd.DataFrame(dict(t=d[pre + "当たった時刻"], p=p, R=p / ((e - q).abs() * 100), look=[L.get(f"TW_{i}_{u}", "") for i, u in zip(d["id"], d[pre + "当たった側"])]))


put("全部", rows("", T["組_全部"] == "○")); put("両側とも2倍", rows("", T["組_両側2倍"] == "○"))
O = rows("片_", T["組_2倍の側だけ"] == "○"); put("2倍の側だけ", O); put("2倍の側だけのうち目で入る", O[O.look == "yes"]); put("2倍の側だけのうち目で入らない", O[O.look == "no"])
Path(V / "tables/ROYAL1_TW_SUM.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
for k, v in out.items(): print(k, v)
