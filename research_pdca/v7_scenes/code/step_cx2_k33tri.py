"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2 三角の K33_tri(FIX_HISTORY 238)。○× の列だけ。入る・入らないは変えない。勝ち負けは読まない。
首の型(二つの山・底、三尊)が成立していれば ○。無ければ三角の抜けの K28 に従う: 0.3ATR に届き次の足も同じ向き=○ / 0.3 に届かない・次の足がまだ=まだ / 次の足が戻った=×。
首の型の答えと K28 の文は step_bn_items(入る時刻=抜けた足の終わりで作った表)。
python -B code/step_cx2_k33tri.py -> tables/step_cx2_k33tri.csv.gz(鍵は id。step_cy_trades の三角の行)"""
import gzip
from pathlib import Path
import pandas as pd

TAB = Path(__file__).resolve().parents[1] / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def k28_step(why):
    """-> (K33 に使う答え, 段の名前)"""
    if "届いた足は無い" in why: return "まだ", "0.3ATRに届かない"
    if "次の足はまだ" in why: return "まだ", "次の足がまだ"
    if "次の足は戻った" in why: return "×", "次の足が戻った"
    if "次の足は同じ向き" in why and "0.3ATRに届いた足" in why: return "○", "0.3ATRに届き次の足も同じ向き"
    assert "抜けていない" in why, why
    return "まだ", "抜けていない"


def main():
    X = rd("step_cy_trades.csv.gz"); X = X[X["形"] == "c"]; B = rd("step_bn_items.csv.gz").set_index("id"); rows = []
    for r in X.itertuples():
        b = B.loc[r.id]; ans, step = k28_step(b.K28_why)
        assert b.K28 == r.K28
        if b.K33 == "○": assert "(成立)" in b.K33_why; ans, why = "○", "首の型が成立"
        else: why = ("首の型は候補のまま" if b.K33 == "まだ" else "入る向きの首の型が無い") + "。三角の抜け: " + step
        rows.append(dict(id=r.id, 入る時刻_utc=r.入る時刻_utc, K33=r.K33, 首の型の答え=b.K33, K28=r.K28, K28の段=step, K33_tri=ans, 理由=why))
    R = pd.DataFrame(rows); assert len(R) == 106 and R.id.is_unique
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2 K33_tri(三角の行)。K33=元の列。作り方 code/step_cx2_k33tri.py。勝ち負けは計算していない。\n"
    (TAB / "step_cx2_k33tri.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print(len(R), "K33_tri", R.K33_tri.value_counts().to_dict()); print(R.groupby(["首の型の答え", "K28の段", "K28", "K33_tri"]).size().to_string())


if __name__ == "__main__":
    main()
