"""実験。観測専用 / READY通知不可 / 売買未使用。手順AI(D50の続き): step_ah の表に列 k31_e を足すだけ。K31・K29 の答えは変えない。勝ち負けは数えない。
python -B step_ai_table.py"""
import gzip
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順AI: 手順AH の列は全部そのまま。足した列 k31_e=k31_b が○ または k31_d05 が○(帯が無い行は空)。AI の仮の決め方。K31・K29 の答えは変えていない。勝ち負けは計算していない。\n"


def read_tab(p):
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


if __name__ == "__main__":
    counts = []
    for name in ("halfyear", "2y_extra", "131"):
        A = read_tab(TAB / ("step_ah_131.csv" if name == "131" else f"step_ah_{name}.csv.gz")); assert A.time_utc.max() < "2024-02-01"
        R = A.assign(k31_e=["" if b == "" else "○" if "○" in (b, d) else "×" for b, d in zip(A.k31_b, A.k31_d05)])
        assert R[A.columns].equals(A) and len(R) == len(A)
        text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD + R.to_csv(index=False)
        if name == "131": (TAB / "step_ai_131.csv").write_text(text)
        else: (TAB / f"step_ai_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
        q = R.K31 == "○"; e = R.k31_e == "○"
        counts.append(dict(source=name, rows=len(R), K31_maru=int(q.sum()), k31_b=int((R.k31_b == "○").sum()), k31_d05=int((R.k31_d05 == "○").sum()), k31_e=int(e.sum()),
                           k31_e_and_K31=int((e & q).sum()), K31_maru_e_batsu=int((q & ~e).sum()), e_maru_K31_not_maru=int((e & ~q).sum())))
    C = pd.DataFrame(counts); C.to_csv(TAB / "step_ai_counts.csv", index=False); print(C.to_string(index=False))
