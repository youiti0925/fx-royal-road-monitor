"""実験。観測専用 / READY通知不可 / 売買未使用。手順 BN(K12・K43): 1 回 1 行の小さい印の表 tables/step_bn_tfsplit2.csv.gz を作る。勝ち負けは読まない。
  python3 -B step_bn_tfsplit.py            作る(もうあれば止まる)
  python3 -B step_bn_tfsplit.py check      今の元の表と合うか(行が違えば止まる。指紋だけ古い時はそう書く)
場面 = step_dw7_main の 形 e2・c_cf、組_合わせ 主・重ね(数える道具 royal_count と同じ絞り)。
流れ = step_ck_items3 の K08_理由(K08 が見ている物。線の場面では step_bh2_table の k08_d_flow・k08_h4_flow と同じ。三角は step_bh2_table に無いのでここから)。
食い違う = 日足と 4 時間足の流れが上と下で逆。様子見は食い違いに数えない(列 様子見あり)。入る形 = K43 の retest / breakout。
数える時の組分けは step_ed_report が K08_理由 から同じ関数で出す(この表は 1 回ごとに見る用)。"""
import gzip
import hashlib
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
TAB = FOLDER / "tables"
_sp = importlib.util.spec_from_file_location("tfs_bn", FOLDER / "code/step_bn_common.py"); BN = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(BN)
OUT = TAB / "step_bn_tfsplit2.csv.gz"
SOURCES = ("step_dw7_main.csv.gz", "step_ck_items3.csv.gz", "step_bh2_table.csv.gz")


def build(M, C, B):
    """M = 場面の表、C = 45 項目の表、B = step_bh2_table(照らすだけ)。"""
    live = M[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])]
    why = C.set_index("id")["K08_理由"]; bh = B.set_index("id"); rows = []
    for i, form, group in zip(live.id, live["形"], live["組_合わせ"]):
        flows = BN.tf_flows(why[i])
        if flows is None: sys.exit(f"止まる: K08_理由 が読めない {i}")
        if i in bh.index and flows != (bh.at[i, "k08_d_flow"], bh.at[i, "k08_h4_flow"]): sys.exit(f"止まる: step_bh2_table の流れと違う {i}")
        rows.append([i, form, group, BN.ENTRY_NAME[form], *flows, BN.tf_split(flows), "○" if "様子見" in flows else ""])
    return pd.DataFrame(rows, columns=["id", "形", "組_合わせ", "入る形", "日足の流れ", "4時間足の流れ", "上の足", "様子見あり"]), int(live.id.isin(bh.index).sum())


def check(out=OUT, tab=TAB):
    """-> 指紋が変わった元の表の名前。行(id・流れ・組)が今の表と違えば止まる。"""
    with gzip.open(out, "rt", encoding="utf-8") as f:
        seen = dict(line.split()[2:4] for line in f if line.startswith("# 元 "))
    old = [s for s in SOURCES if seen.get(s) != "sha256=" + hashlib.sha256((tab / s).read_bytes()).hexdigest()]
    now = build(*(pd.read_csv(tab / s, comment="#", dtype=str, keep_default_na=False) for s in SOURCES))[0]
    if not now.equals(pd.read_csv(out, comment="#", dtype=str, keep_default_na=False)): sys.exit(f"止まる: {out.name} の行が今の表と違う(古い)。作り直す")
    return old


def main():
    if sys.argv[1:] == ["check"]: old = check(); print("行は今の表と同じ。指紋が変わった元の表:", "、".join(old) if old else "無し"); return
    if OUT.exists(): sys.exit(f"止まる: もうある {OUT}")
    T, n_bh = build(*(pd.read_csv(TAB / s, comment="#", dtype=str, keep_default_na=False) for s in SOURCES))
    m = T[T["組_合わせ"] == "主"]
    head = (f"# 実験。観測専用。作り方 code/step_bn_tfsplit.py。勝ち負けは無い。場面 {len(T)}(主 {len(m)})。step_bh2_table と照らした場面 {n_bh}(違い 0)。\n"
            + "".join(f"# 元 {s} sha256={hashlib.sha256((TAB / s).read_bytes()).hexdigest()}\n" for s in SOURCES))
    with gzip.GzipFile(OUT, "wb", mtime=0) as f: f.write((head + T.to_csv(index=False)).encode("utf-8"))
    print(head.strip())
    for name, x in (("主", m), ("全部", T)):
        print(name, len(x), "食い違う", int((x["上の足"] == "食い違う").sum()), "食い違わない", int((x["上の足"] == "食い違わない").sum()), "様子見あり", int((x["様子見あり"] == "○").sum()))
    print(T.groupby(["入る形", "組_合わせ", "上の足"]).size().to_string())


if __name__ == "__main__":
    main()
