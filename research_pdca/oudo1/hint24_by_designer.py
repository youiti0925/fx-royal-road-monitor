"""実験。観測専用 / READY通知不可 / 売買未使用。HINT_PLAN_3 の決まり「B は H・J と合わせた 24 個の中で比べる」を 1 回だけ行う(AI 設計者)。
判定の中身は step_fq2.py の two_stage をそのまま使い、列だけ 18 → 24 にする。B5 は記録だけ(数は減らさず 24 のまま)。
決まりは数える前(2027-01-02 03:04Z のコミット f7cf3f1)に HINT_PLAN_3.md へ書いた。プログラムは数えた後に書き、初めは登録に名前が無く門で止まったので、この調査のフォルダに置いた。"""
import sys, hashlib
import numpy as np, pandas as pd
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v7_scenes/code"))
import step_fq_hint_join as f
SHA = "1d2f8fa0efd4644ac4e27e161ac9d2204e08f86eb118703079efaaecf1b4689f"; B = [f"B{i}" for i in range(1, 7)]
if hashlib.sha256((f.TAB / "step_hb_ways3.csv.gz").read_bytes()).hexdigest() != SHA: sys.exit("止まる: ボリンジャーの表が固定した時と違う")
old = f.scenes
def scenes():
    m = old(); t = pd.read_csv(f.TAB / "step_hb_ways3.csv.gz", dtype=str, keep_default_na=False)[["id", "入る時刻_utc", "向き"] + B]
    x = m.merge(t, on="id", suffixes=("", "_b"), validate="1:1")
    if len(x) != len(m) or (x["入る時刻_utc"].str[:16] != x["入る時刻_utc_b"].str[:16]).any() or (x["向き"] != x["向き_b"]).any(): sys.exit("止まる: 場面が合わない")
    return x.drop(columns=["入る時刻_utc_b", "向き_b"])
f.scenes = scenes; f.COLS = f.COLS + B
import step_fq2 as q
out = f.TAB / "ROYAL1_HINT24.csv"
if out.exists(): sys.exit("止まる: もう 1 回やってある")
sys.path.insert(0, str(f.ROOT / "scripts")); import study_gate, conditions_gate  # noqa: E401
study_gate.require(f.FOLDER.parent / "oudo1"); conditions_gate.require(f.FOLDER)
S = q.Study(); t = pd.read_csv(f.TAB / "step_fq_first_real.csv", dtype=str, keep_default_na=False).set_index("id")
def resid(ids):
    z = t.loc[ids]; w, s = (pd.to_numeric(z[c], errors="coerce").to_numpy(float) for c in ("損切り幅", "差_pips"))
    return z["先に得"].map({"○": 1.0, "×": 0.0}).to_numpy(float) - np.clip((w - s) / (2 * w), 0, .5)
ok, z1, order, (v, lines, d1, d2) = q.two_stage(S.Y1, S.Y2, resid(S.Y1.ids), resid(S.Y2.ids), [q.K])
o = pd.DataFrame([{"順": n, "列": q.COLS[a], "前の年の差_点": round(100 * d1[a], 2), "前の年の値": round(float(z1[a]), 2),
    "残した": "○" if n <= q.K else "×", "後の年の値": round(float(v[a]), 2) if n <= q.K else "", "線": round(lines[q.K], 2) if n <= q.K else "", "合格": ("○" if int(a) in ok[q.K] else "×") if n <= q.K else ""} for n, a in enumerate(order, 1)])
o.to_csv(out, index=False); print(o.to_string(index=False))
