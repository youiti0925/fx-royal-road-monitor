"""実験。観測専用 / READY通知不可 / 売買未使用。PREREG_ROYAL1 追記 38C・39:ボリンジャーの 8 列を 1 回だけ結果と照らす(AI 設計者)。
決まりと表は照らす前にコミット a954847 で固定。置き場所だけ、調査フォルダ oudo1 の中へ移した(登録に名前が無い物は門が止めるため。hint24 と同じ)。計算は変えていない。"""
import sys, hashlib
import numpy as np, pandas as pd
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v7_scenes/code"))
import step_fq_hint_join as f
SHA = "9ec942d4f31f49b1a8a55cde11cd93e596dcc80a86ab5e70c61859f43627b35b"; C = ["I323", "I324", "I326", "I327", "I329", "I330", "I331", "I332"]
OUT = f.TAB / "ROYAL1_BB8.csv"
if OUT.exists(): sys.exit("止まる: もう 1 回やってある")
if hashlib.sha256((f.TAB / "step_jc_bb.csv.gz").read_bytes()).hexdigest() != SHA: sys.exit("止まる: 表が固定した時と違う")
sys.path.insert(0, str(f.ROOT / "scripts")); import study_gate, conditions_gate  # noqa: E401
study_gate.require(f.FOLDER.parent / "oudo1"); conditions_gate.require(f.FOLDER)
m = f.scenes()[["id", "入る時刻_utc"]]
m = m.merge(pd.read_csv(f.TAB / "step_jc_bb.csv.gz", dtype=str, keep_default_na=False)[["id"] + C], on="id", validate="1:1")
t = pd.read_csv(f.TAB / "step_fq_first_real.csv", dtype=str, keep_default_na=False)[["id", "先に得", "差_pips", "損切り幅"]]
tr = pd.read_csv(f.TAB / "ROYAL1_TRADES.csv.gz", dtype=str, keep_default_na=False)
ex = next(c for c in tr.columns if c.startswith("出た時刻")); m = m.merge(t, on="id", validate="1:1").merge(tr.drop_duplicates("id")[["id", ex]], on="id", how="left", validate="1:1")
if len(m) != 1693 or (m[ex].fillna("") == "").any(): sys.exit(f"止まる: 行か出た時刻が足りない {len(m)}")
w, s = (pd.to_numeric(m[c], errors="coerce").to_numpy(float) for c in ("損切り幅", "差_pips"))
r = m["先に得"].map({"○": 1.0, "×": 0.0}).to_numpy(float) - np.clip((w - s) / (2 * w), 0, .5)
late = (m["入る時刻_utc"] >= f.SPLIT).to_numpy(); early = ~late & (m[ex].str[:10] < f.SPLIT).to_numpy()
week = pd.to_datetime(m["入る時刻_utc"]).dt.strftime("%G-%V").to_numpy(); rng = np.random.default_rng(20270103)
def stat(k, hi, lo, null=False):
    k = k & ~np.isnan(r); hi, lo = hi & k, lo & k; y = np.where(np.isnan(r), 0, r)
    x = hi / max(hi.sum(), 1) - lo / max(lo.sum(), 1); c = y[hi | lo].mean() if (hi | lo).any() else 0
    U = pd.Series(x * (y - c)).groupby(week).sum().to_numpy(); d, sd = float(y @ x), float(np.sqrt((U ** 2).sum()))
    p = float((1 + (np.abs((rng.integers(0, 2, (4000, len(U))) * 2 - 1) @ U) >= abs(d) - 1e-12).sum()) / 4001) if null else None
    return d, d / sd if sd else 0., int(hi.sum()), int(lo.sum()), p
R = []
for c in C:
    v = pd.to_numeric(m[c].replace("分からない", ""), errors="coerce").to_numpy(float); c1, c2 = f.cuts(v[early]); hi, lo = v > c2, v <= c1
    d, z, a, b, _ = stat(early, hi, lo); k = late & ~np.isnan(r); a2, b2 = int((k & hi).sum()), int((k & lo).sum())
    R.append({"列": c, "区切り": f"{c1}/{c2}", "前の年の差_点": round(100 * d, 1), "前の年の値": round(z, 2), "前_上": a, "前_下": b, "後_上": a2, "後_下": b2, "回数": "足りる" if min(a, b, a2, b2) >= 30 else "不足", "_": (hi, lo, d)})
good = sorted((x for x in R if x["回数"] == "足りる"), key=lambda x: -abs(x["前の年の値"]))
for x in good[:2]:
    hi, lo, d = x["_"]; e, z, _, _, p = stat(late, hi, lo, True)
    x |= {"後の年の差_点": round(100 * e, 1), "後の年の割合×2": round(min(1, 2 * p), 4), "答え": "残る" if 2 * p <= .05 and e * d > 0 else "残らない"}
o = pd.DataFrame(R).drop(columns="_"); o["答え"] = o["答え"].fillna("前の年で上位 2 に入らず"); o.loc[o["回数"] == "不足", "答え"] = "回数不足"
o.to_csv(OUT, index=False); print(o.to_string(index=False))
