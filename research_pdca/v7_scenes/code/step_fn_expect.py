"""実験。観測専用 / 売買未使用。手順FN(2・3): つないだ表を、FIX 242〜305 に書いた数と照らす/royal_count.py が読む列があるかを照らす。勝ち負けは読まない。
python -B step_fn_expect.py <表> <出力の名前の後ろ>   -> tables/step_fn_expect<後ろ>.csv, step_fn_columns<後ろ>.csv"""
import re
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False, comment="#")
# (項目, 節, 種類, 数, 見る行)。○・×=その答えの行の数 / 差=変わると書いた行の数(比べる相手が前の回と違う事がある)
FIX = [("K03", 298, "×", 45, "主"), ("K06", 300, "差", 127, "線"), ("K10", 297, "差", 6, "全部"), ("K14", 303, "差", 5, "全部"), ("K24", 303, "差", 95, "全部"),
       ("K25", 305, "○", 1502, "主の線"), ("K27", 305, "○", 133, "主の線"), ("K29", 260, "○", 1, "主"), ("K30", 260, "○", 25, "主"), ("K31", 303, "○", 39, "主の線"),
       ("K36", 281, "○", 95, "主"), ("K38", 292, "○", 281, "主"), ("K39", 304, "○", 189, "主"), ("K48", 244, "○", 7, "線"), ("K53", 305, "差", 7, "主"),
       ("K57", 280, "○", 1116, "主")]
MUST = "K01 K02 K03 K05 K06 K07 K08 K09 K10 K13 K14 K15 K17 K18 K20 K22 K23 K24 K25 K27 K28 K29 K30 K31 K33 K34 K36 K38 K39 K40 K41 K42 K43 K44 K45 K47 K48 K49 K50 K52 K53 K54 K56 K57".split()


def main(table, tail):
    new = rd(table).set_index("id"); old = rd(TAB / "step_ck_items.csv.gz").set_index("id"); M = rd(TAB / "step_dw7_main.csv.gz").set_index("id")
    ids = M.index.intersection(new.index); form, group = M.loc[ids, "形"], M.loc[ids, "組_合わせ"]
    sets = {"主": ids[group == "主"], "主の線": ids[(group == "主") & (form == "e2")], "線": ids[form == "e2"], "全部": ids[form.isin(["e2", "c_cf"])]}
    text = (ROOT / "docs/research/FIX_HISTORY.md").read_text(encoding="utf-8")
    sec = {int(m[1]): m[2] for m in re.finditer(r"^## (\d+)\.(.*?)(?=^## \d+\.|\Z)", text, re.M | re.S) if 242 <= int(m[1]) <= 305}
    main_ = sets["主"].intersection(old.index); rows = []
    for k in [c for c in MUST if c in new.columns]:
        d = [i for i in main_ if k in old.columns and new.at[i, k] != old.at[i, k]]
        said = " ".join(str(n) for n, body in sec.items() if k in body)
        base = dict(項目=k, 前の回との違い_主=len(d), 前の主の丸=int((old.loc[main_, k] == "○").sum()) if k in old.columns else "", 今の主の丸=int((new.loc[sets["主"], k] == "○").sum()), FIXで名前が出る節=said, 例=" ".join(d[:5]))
        hits = [f for f in FIX if f[0] == k]
        if not hits:
            rows.append(base | dict(FIXの数="", 今の数="", 説明="違いなし" if not d else "節はあるが数は未照合" if said else "付かない(どの節にも出ない)"))
        for _, n, kind, want, where in hits:
            s = sets[where]
            got = int((new.loc[s, k] == kind).sum()) if kind != "差" else sum(new.at[i, k] != old.at[i, k] for i in s.intersection(old.index))
            rows.append(base | dict(FIXの数=f"{n}節 {where}の{kind} {want}", 今の数=got, 説明=("合う" if got == want else "合わない") if kind != "差" else "書いた数以上(中身は未照合)" if got >= want else "合わない"))
    R = pd.DataFrame(rows); R.to_csv(TAB / f"step_fn_expect{tail}.csv", index=False)
    print(R.説明.value_counts().to_dict())
    for r in R[R.説明.str.startswith(("合わない", "付かない"))].to_dict("records"): print(r["項目"], r["説明"], r["FIXの数"], "今", r["今の数"], "違い", r["前の回との違い_主"], r["例"])

    assert 'EXEMPT = ("K59",)' in (HERE / "code/royal_count.py").read_text(encoding="utf-8")
    plan = set(rd(TAB / "step_ck_plan3.csv")["項目"]); marks = rd(TAB / "step_ee_marks.csv.gz")
    want = [("45項目の表", c, c in plan, c in new.columns) for c in MUST + ["利確", "損切り", "入る値段", "入る時刻_utc", "数える組"]]
    want += [("場面の表 dw7", c, "", c in M.reset_index().columns) for c in ["id", "形", "組_合わせ", "組_三角だけ", "向き", "入る値段", "損切り", "利確", "入る時刻_utc"]]
    want += [("印の表 ee_marks", c, "", c in marks.columns) for c in ["id", "形", "根拠の数"]]
    C = pd.DataFrame(want, columns=["読む表", "列", "plan3にある", "表にある"]); C.to_csv(TAB / f"step_fn_columns{tail}.csv", index=False)
    print("plan3 に無い", list(C[C.plan3にある.astype(str) == "False"].列), "表に無い", C[~C.表にある][["読む表", "列"]].values.tolist())
    names = M.index[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])]
    print("数える行", len(names), "印の表に無い", sorted(set(names) - set(marks.id))[:8], "45項目の表に無い", sorted(set(names) - set(new.index))[:8])


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else "")
