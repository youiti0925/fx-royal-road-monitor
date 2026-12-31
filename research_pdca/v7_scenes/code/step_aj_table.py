"""実験。観測専用 / READY通知不可 / 売買未使用。手順AJ(D50の続き): step_ai の表に記録の列を足すだけ。K31・K29 の答えは変えない。勝ち負けは数えない。
python -B step_aj_table.py"""
import gzip
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AJ: 手順AI の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。K31・K29 の答えは変えていない。勝ち負けは計算していない)。\n"
        "# k31_f=今のK31が○かつk31_eが○の時だけ○。k29_bc_same=BとCの線の値段の差が1pips以内なら1、超えれば0、どちらか無ければ空。k31_leg_pips=4時間足の波の大きさ。k31_leg_over_h4atr=それが4時間足ATRの何倍か。波が無い行は空。\n")


def read_tab(p):
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


if __name__ == "__main__":
    counts = []
    for name in ("halfyear", "2y_extra", "131"):
        A = read_tab(TAB / ("step_ai_131.csv" if name == "131" else f"step_ai_{name}.csv.gz")); assert A.time_utc.max() < "2024-02-01"
        leg = [None if a == "" else 100 * abs(float(b) - float(a)) for a, b in zip(A.k31_leg_from_px, A.k31_leg_to_px)]
        R = A.assign(k31_f=["○" if k == "○" and e == "○" else "×" for k, e in zip(A.K31, A.k31_e)],
                     k29_bc_same=["" if "" in (b, c) else "1" if abs(float(b) - float(c)) <= .01 + 1e-9 else "0" for b, c in zip(A.k29_pxB, A.k29_pxC)],
                     k31_leg_pips=["" if v is None else f"{v:.1f}" for v in leg],
                     k31_leg_over_h4atr=["" if v is None else f"{v / float(h):.2f}" for v, h in zip(leg, A.k31_h4_atr_pips)])
        assert R[A.columns].equals(A) and len(R) == len(A)
        text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD + R.to_csv(index=False)
        if name == "131": (TAB / "step_aj_131.csv").write_text(text)
        else: (TAB / f"step_aj_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
        counts.append(dict(source=name, rows=len(R), K31_maru=int((R.K31 == "○").sum()), k31_e_maru=int((R.k31_e == "○").sum()), k31_f_maru=int((R.k31_f == "○").sum()),
                           k29_bc_same_1=int((R.k29_bc_same == "1").sum()), k29_bc_both=int((R.k29_bc_same != "").sum()), leg_rows=int((R.k31_leg_pips != "").sum())))
    C = pd.DataFrame(counts); C.to_csv(TAB / "step_aj_counts.csv", index=False); print(C.to_string(index=False))
