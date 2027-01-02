"""実験。観測専用 / READY通知不可 / 売買未使用。手順EA(2)(3): 3つの根拠の表の K36 を K36_turn に入れ替える。勝ち負けは読まない。
元は tables/step_dt_axes.csv.gz(書き換えない)。K31・K33_main・距離の決まり(1時間足ATR 1本)は変えない。ax_flip の帯は K36_turn が ○ の時だけ。前の答えは _前 の列。
主 = step_dw4_target3 の 組_合わせ_3回。python -B step_ea_axes.py  -> tables/step_ea_axes.csv.gz"""
import gzip
from pathlib import Path
import numpy as np
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
OK, NG = "○", "×"


def main():
    A = rd("step_dt_axes.csv.gz"); K = rd("step_ea_k36.csv.gz"); assert list(A.id) == list(K.id) and len(A) == 2888
    A["組_3回"] = rd("step_dw4_target3.csv.gz").set_index("id").組_合わせ_3回.reindex(A.id).values; assert A.組_3回.notna().all()
    for c in ("K36", "ax_flip", "flip_dist_pips", "flip_dist_atr", "flip_src", "axis_n", "K30_axes", "K29_axes", "item_n"): A[c + "_前"] = A[c]
    A["K36"] = K.K36_turn.values; on = A.K36 == OK
    assert (A.K36_前[on] == OK).all(), "前は ○ でないのに ○ になった行がある(帯の距離を作る必要がある)"
    A.loc[~on, "ax_flip"] = NG
    A.loc[~on, ["flip_dist_pips", "flip_dist_atr", "flip_src"]] = ""
    for i in np.flatnonzero(on.values):                                   # ○ のままの行は、帯と距離が前と同じかを確かめる
        lo, hi, px = float(K.band_lo.iat[i]), float(K.band_hi.iat[i]), float(A.入る値段.iat[i])
        assert A.flip_dist_pips.iat[i] != "" and abs(float(A.flip_dist_pips.iat[i]) - 100 * max(lo - px, px - hi, 0.0)) <= .11, ("帯が前と違う", A.id.iat[i])
    n = sum((A["ax_" + a] == OK).astype(int) for a in ("fib", "pat", "flip"))
    A["axis_n"] = n.astype(str); A["K30_axes"] = np.where(n >= 2, OK, NG); A["K29_axes"] = np.where(n == 3, OK, NG)
    A["item_n"] = sum((A[k] == OK).astype(int) for k in ("K31", "K33_main", "K36")).astype(str)
    changed = K.K36_kept.values != K.K36_turn.values
    other = (~changed) & (A.axis_n != A.axis_n_前).values
    print("K36 が変わった行", int(changed.sum()), "変わっていない行で axis_n が違う", int(other.sum()), list(A.id[other][:8]))
    assert not other.any()
    head = "# 実験。観測専用 / 売買未使用。手順EA。step_dt_axes の K36 を K36_turn に入れ替えた表(前の値は _前)。作り方 code/step_ea_axes.py。勝ち負けは計算していない。\n"
    (TAB / "step_ea_axes.csv.gz").write_bytes(gzip.compress((head + A.to_csv(index=False)).encode(), mtime=0))
    m = A[A.組_3回 == "主"]; k = K[K.id.isin(m.id)]
    print("主", len(m))
    print("K36 前(kept)", k.K36_kept.value_counts().to_dict(), "後(turn)", k.K36_turn.value_counts().to_dict())
    for c in ("axis_n", "K30_axes", "K29_axes", "ax_flip"):
        print(c, "前", m[c + "_前"].value_counts().sort_index().to_dict(), "後", m[c].value_counts().sort_index().to_dict())


if __name__ == "__main__":
    main()
