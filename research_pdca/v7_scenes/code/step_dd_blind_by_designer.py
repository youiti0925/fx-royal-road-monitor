"""先を隠した 48 枚の答え合わせ(AI 設計の別計算。決まりは FIX_HISTORY 245。王道の勝ち負けではない)"""
import glob, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; T = R / "research_pdca/v7_scenes/tables"
look = pd.read_csv(T / "LOOK_STEP_DD_BLIND.csv"); assert len(look) == 48 and look.reason.notna().all(), "答えを先に書く"
look["pic"] = look.picture.str.extract(r"(DD_B\d+)")[0]
key = pd.read_csv(T / "step_dd_blind_key_after.csv", comment="#"); print(list(key.columns))
m = []
for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
    d = pd.read_csv(f); d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m.append(d[d.t < "2024-02-01"])
m = pd.concat(m).sort_values("t").drop_duplicates("t").set_index("t")
tr = pd.read_csv(T / "step_cy_trades.csv.gz", comment="#").drop_duplicates("id").set_index("id")
out = []
for k in key.itertuples():
    r = tr.loc[k.id]; sg = 1 if r["向き"] == "買い" else -1; p = "Bid" if sg > 0 else "Ask"; S = pd.Timestamp(k.S)
    e, st, tp = float(r["入る値段"]), float(r["損切り"]), float(r["利確"]); w = abs(e - st)
    now = m.loc[:S - pd.Timedelta("1min")].iloc[-1][p + "Close"]; a = m.loc[S:S + pd.Timedelta(days=10)]
    hi, lo = (a[p + "High"], a[p + "Low"]) if sg > 0 else (-a[p + "Low"], -a[p + "High"])
    up = sg * now + w; dn = max(sg * now - w, sg * st)
    u, d = (hi >= up - 1e-9).values, (lo <= dn + 1e-9).values; iu = int(np.argmax(u)) if u.any() else 10**9; idn = int(np.argmax(d)) if d.any() else 10**9
    res = "決まらない" if iu == idn == 10**9 else ("伸びる" if iu < idn else "伸びない")
    u2, d2 = (hi >= sg * tp - 1e-9).values, (lo <= sg * st + 1e-9).values; i2 = int(np.argmax(u2)) if u2.any() else 10**9; j2 = int(np.argmax(d2)) if d2.any() else 10**9
    out.append(dict(pic=k.name, period=k.period, now_w=round(sg * (now - e) / w, 2), dn_w=round((sg * now - dn) / w, 2), res=res, minutes=min(iu, idn), end="利確" if i2 < j2 else "損切り"))
o = look.merge(pd.DataFrame(out), on="pic"); o["hit"] = o.expect == o.res
o.to_csv(T / "step_dd_blind_result_by_designer.csv", index=False)
print("48 枚:実際", o.res.value_counts().to_dict(), " 私の答えが当たった", int(o.hit.sum()))
print(pd.crosstab([o.period, o.call], o.res)); print(pd.crosstab(o.call, o.end))
print(o[["pic", "call", "now_w", "dn_w", "res", "minutes", "end"]].to_string(index=False))
