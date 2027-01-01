"""実験。観測専用 / READY通知不可 / 売買未使用。手順EC(1): 数えるプログラムに渡す表を作る。値動きは読まない。勝ち負けは出さない。
元は tables/step_dw5_main.csv.gz だけ。3通り: 主(線1,661・三角35)/K23数えの主(利確_K23数え)/三角だけの主65。欠けがあれば止まる。
python -B step_ec_input.py  -> tables/step_ec_input.csv.gz"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sp = importlib.util.spec_from_file_location("ecpg", ROOT / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
COLS = ["id", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "形", "組"]
SETS = (("主", "組_合わせ", "利確", 1696), ("K23数えの主", "組_合わせ_K23数え", "利確_K23数え", 1657), ("三角だけの主", "組_三角だけ", "利確", 65))


def main():
    X = pd.read_csv(TAB / "step_dw5_main.csv.gz", comment="#", dtype=str, keep_default_na=False); assert X.id.is_unique and len(X) == 2888
    parts = []
    for name, group, tp, n in SETS:
        z = X[X[group] == "主"].copy(); z["利確"] = z[tp]; z["組"] = name
        assert len(z) == n, (name, len(z), n)
        parts.append(z[COLS])
    R = pd.concat(parts, ignore_index=True)
    empty = {c: int((R[c].str.strip() == "").sum()) for c in COLS}; assert not any(empty.values()), ("欠けがある", empty)
    assert set(R["向き"]) == {"買い", "売り"} and set(R["形"]) == {"e2", "c_cf"}, (set(R["向き"]), set(R["形"]))
    t = pd.to_datetime(R["入る時刻_utc"], format="%Y-%m-%dT%H:%M"); assert t.min() >= pd.Timestamp("2022-02-11") and t.max() < pd.Timestamp("2024-02-01")
    bad = []
    for r in R.itertuples():
        ok, *_ = gate.check(1 if r.向き == "買い" else -1, float(r.入る値段), float(r.損切り), float(r.利確))   # 側が逆なら止まる
        if not ok: bad.append((r.組, r.id))
    assert not bad, ("2倍に足りない行がある", bad[:5], len(bad))
    assert not R.duplicated(["組", "id"]).any()
    head = "# 実験。観測専用 / 売買未使用。手順EC: 数えるプログラムへの入力(3通りを 組 で分ける。足し合わせない)。作り方 code/step_ec_input.py。勝ち負けは無い。\n"
    (TAB / "step_ec_input.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), R.groupby(["組", "形"], sort=False).size().to_dict(), "欠け 0・2倍割れ 0")


if __name__ == "__main__":
    main()
