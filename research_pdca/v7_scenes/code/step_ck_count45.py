"""実験。観測専用 / 売買未使用。手順CK: つないだ後の 1 枚の表。45 項目ごとに ○ × 対象外 まだ 分からない の数。勝ち負けは読まない。
python -B step_ck_count45.py [つないだ表.csv.gz] -> tables/step_ck_count45.csv
数える = 組_合わせ が 主・重ね / 主 = 組_合わせ が 主 / 三角だけ = 組_三角だけ が 主・重ね。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd

TAB = Path(__file__).resolve().parents[1] / "tables"
ITEMS = ("K01 K02 K03 K05 K06 K07 K08 K09 K10 K13 K14 K15 K17 K18 K20 K22 K23 K24 K25 K27 K28 K29 K30 K31 K33 K34 K36 K38 K39 K40 "
         "K41 K42 K43 K44 K45 K47 K48 K49 K50 K52 K53 K54 K56 K57 K59").split()
WORDS = ("○", "×", "対象外", "まだ", "分からない")


def count(X):
    assert len(ITEMS) == 45
    miss = [c for c in ITEMS + ["組_合わせ" if "組_合わせ" in X else "数える組"] if c not in X]
    assert not miss and "組_三角だけ" in X, ("列が無い", miss)
    main = X["組_合わせ" if "組_合わせ" in X else "数える組"]
    groups = {"数える": main.isin(["主", "重ね"]), "主": main == "主", "三角だけ": X["組_三角だけ"].isin(["主", "重ね"])}
    rows = []
    for k in ITEMS:
        r, mark = {"項目": k}, []
        for g, sel in groups.items():
            v = X.loc[sel, k]
            for w in WORDS: r[f"{g}_{w}"] = int((v == w).sum())
            r[f"{g}_ほか(空を含む)"] = int((~v.isin(WORDS)).sum())
            zero = [w for w in ("○", "×") if r[f"{g}_{w}"] == 0]
            if zero: mark.append(f"{g}:{'と'.join(zero)}が0")
        r["印"] = " / ".join(mark)
        rows.append(r)
    return pd.DataFrame(rows), {g: int(s.sum()) for g, s in groups.items()}


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else TAB / "step_ck_items3.csv.gz"
    T, n = count(pd.read_csv(src, comment="#", dtype=str, keep_default_na=False))
    out = TAB / "step_ck_count45.csv"
    out.write_text("# 実験。観測専用。45 項目の答えの数(勝ち負けは読まない)。作り方 code/step_ck_count45.py。行の数: "
                   + " ".join(f"{g}={v}" for g, v in n.items()) + "\n" + T.to_csv(index=False))
    print("行の数", n); print("○か×が0の項目", int((T["印"] != "").sum()))
    for r in T[T["印"] != ""].itertuples(): print(" ", r.項目, r.印)
