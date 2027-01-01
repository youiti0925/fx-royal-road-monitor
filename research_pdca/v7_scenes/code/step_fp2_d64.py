"""実験・観測専用。手順FP2 の 5: D64 の 15 項目と要素が、今どの表のどの列にあるかを主の行で数える。勝ち負けは読まない。"""
import sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"
import pandas as pd
s = importlib.util.spec_from_file_location("fpd", H / "code" / "step_fp_defects.py")
src = (H / "code" / "step_fp_defects.py").read_text(encoding="utf-8")
head = src[:src.index("main, G, SRC = joined()")]            # 表をつなぐ所だけ使う(step_fp_defects の出力は書き直さない)
ns = {"__file__": str(H / "code" / "step_fp_defects.py")}; exec(compile(head, "fp_head", "exec"), ns)
main, G, SRC = ns["joined"]()
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
P = main.index[(main.組_合わせ == "主") & main.形.isin(["e2", "c_cf"])]
def table(name):
    if name == "主の列": return None
    t = rd(name + ".csv.gz").set_index("id")
    return t
ITEMS = "K05 K06 K13 K14 K20 K22 K23 K25 K27 K31 K33 K38 K40 K42 K45".split()
EL = [("K05", "円の組の印", "step_dl_detail", "K05_円の組"), ("K06", "急落中の印", "step_dl_detail", "K06_急な向き"), ("K06", "通常の判定を切る", "step_dl_detail", "K06_通常の判定が無効")]
EL += [("K13", f"足ごとの分類 {a}", "step_dl_detail", f"K13_{a}") for a in ("W", "D", "H4", "H1", "M15", "M5")]
EL += [("K14", f"上の足の崩れ({a})", "step_dl2_detail", f"K14_{a}_崩れていない") for a in ("4時間", "日")]
EL += [("K20", "消えた線", "step_dq2_k20", "K20_need")]
EL += [("K22", f"線の種類 {a}", "step_dl2_detail", f"K22_{a}の線_近い") for a in ("斜め", "水平", "首")]
EL += [("K23", f"4 条件 {a}", "step_dl2_detail", f"K23_場面の線_{a}") for a in ("上の足で引ける", "止め3回以上", "キリ番", "抜け3回未満")]
EL += [("K25", "どちらへ抜けたか", "step_fa2_cols", "K25_main"), ("K27", "抜ける前に幅が縮んだか", "step_fo_cols", "K27_値幅が縮んだ"), ("K27", "上の足と同じ向き", "step_fo_cols", "K27_上の足と同じ向き"), ("K27", "線の向こうに注文", "step_fo_cols", "K27_線の向こうに注文"),
       ("K31", "61.8% を通り過ぎた", "step_bi3_table", "k31C_past618_fix"), ("K33", "下の足の反転の型", "step_fs_cols", "K33_main"), ("K38", "三つの山・三つの底", "step_dl2_detail", "K38_三つの型"), ("K38", "三つの型(はっきり)", "step_dl2_detail", "K38_三つの型_はっきり"),
       ("K40", "上の足の帯だけ(帯の名前)", "step_fg_k40", "帯の名前"), ("K42", "ATR の 2 倍", "step_dl2_detail", "K42_ATR2以上"), ("K45", "スクイーズの待ち(相場の状態)", "step_dl_detail", "K45_相場の状態")]
out = []
def add(k, el, tab, c, v):
    n = v.value_counts().to_dict(); o, x = int(n.get("○", 0)), int(n.get("×", 0)); other = {a or "(空)": int(b) for a, b in n.items() if a not in ("○", "×")}
    top = dict(sorted(other.items(), key=lambda z: -z[1])[:6])
    out.append({"項目": k, "要素": el, "表": tab, "列": c, "主の行": len(P), "○": o, "×": x, "ほか": top, "片方だけ": "○" if (o == 0) != (x == 0) else ""})
for k in ITEMS: add(k, "項目の答え", SRC, k, G.get(k, pd.Series("", index=main.index)).reindex(P).fillna(""))
for k, el, tab, c in EL:
    if not c: out.append({"項目": k, "要素": el, "表": "無い", "列": "", "主の行": len(P), "○": 0, "×": 0, "ほか": {}, "片方だけ": ""}); continue
    t = rd(tab + ".csv.gz").set_index("id")
    add_f = T / f"step_dw6_add4__{tab}.csv"
    if add_f.exists():
        a = pd.read_csv(add_f, comment="#", dtype=str, keep_default_na=False)
        if "列" in a.columns: a = a.pivot(index="id", columns="列", values="値")
        else: a = a.set_index("id")
        t = pd.concat([t, a[~a.index.isin(t.index)]])
    if c not in t.columns: out.append({"項目": k, "要素": el, "表": tab, "列": c + "(列が無い)", "主の行": len(P), "○": 0, "×": 0, "ほか": {}, "片方だけ": ""}); continue
    add(k, el, tab, c, t[c].reindex(P).fillna("(表に無い)"))
WHY = {("K13", "項目の答え"): "○ だけ。記録の項目(足ごとに分類して使った山谷を描く、が要求。× にする条件が資料の文に無い=AI の読み)。分類そのものは下の 6 列で上・下・レンジに分かれる",
       ("K05", "円の組の印"): "全行 True。数える通貨がドル円だけ",
       ("K38", "三つの山・三つの底"): "型の名前の列(○× でない)。空=その型が無い",
       ("K40", "上の足の帯だけ(帯の名前)"): "名前の列。帯は 4時間と日足だけ。空=○ でない",
       ("K31", "61.8% を通り過ぎた"): "前の表の列。入る時刻で作り直した版かは未確認"}
for r in out: r["理由"] = WHY.get((r["項目"], r["要素"]), "")
pd.DataFrame(out).to_csv(T / "step_fp2_d64.csv", index=False)
print(SRC, len(P))
for r in out: print(r["項目"], r["要素"], r["表"], r["列"], r["○"], r["×"], r["ほか"])
