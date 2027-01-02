"""実験。観測専用 / READY通知不可 / 売買未使用。手順CE: 比べる列。止める条件にしない。主の答えは変えない。勝ち負けは計算しない。
型の向きは AI の仮の決め方: 底の型(二つの底・逆三尊)=買い、山の型(二つの山・三尊)=売り、下降ウェッジ・上昇三角・上昇フラッグ=買い、
上昇ウェッジ・下降三角・下降フラッグ=売り。対称三角・名前なし・抜け失敗の型(底を割った/山を超えた)=対象外。"""
import gzip
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
R = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
DIR = {"二つの底": "買い", "逆三尊": "買い", "下降ウェッジ": "買い", "上昇三角": "買い", "上昇フラッグ": "買い",
       "二つの山": "売り", "三尊": "売り", "上昇ウェッジ": "売り", "下降三角": "売り", "下降フラッグ": "売り"}
EIGHT = ["上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置"]
mark = lambda name, side: "対象外" if name not in DIR else "○" if DIR[name] == side else "×"

main = R("step_bm3_items.csv.gz"); tri = R("step_bm3_items_tri.csv.gz")
der = R("step_bm3_derived.csv.gz").set_index("id")
af = pd.concat([R(f"step_af_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
bc = pd.concat([R(f"step_bc_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
bc5 = pd.concat([R(f"step_bc5_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
items = pd.concat([R(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
trin = tri.set_index("id").pattern_name
LNAME = dict(a="場面の水平・首の線", b="次の壁", c1h="利確の候補(1時間足の山谷)", c4h="利確の候補(4時間足の山谷)", cyen="利確の候補(1円のキリ番)", d="役割が替わった線")


def k23(i, ans):
    a, c = af.loc[i], bc5.loc[i]
    why = items.at[i, "K23_why"]
    kind = "首の線" if "首の線" in why else "水平の線" if "水平の線" in why else ""
    rt = a.rep_type
    if a.k23_tf == "":
        scene, rel = "", "場面に水平の線・首の線が無い(斜めだけ)"
    else:
        scene = f"{kind} {float(a.k23_px):.3f}({a.k23_tf})"
        main_flat = (rt == "4" and kind == "水平の線") or (rt in ("2", "3") and kind == "首の線")
        rel = "場面の主の線と同じ種類" if main_flat else f"場面の主の線は{'斜め' if rt == '1' else '首' if rt in ('2', '3') else '水平'} {float(a.rep_line_px):.3f}。この線は同じ場面の別の線(線の組 {a.line_kinds})"
    used = [k for k in c["bc5_K23_any4_lines_1_k05"].split("+") if k]
    ansl = " + ".join(f"{LNAME[k]} {float(bc.at[i, f'bc_{k}_px']):.3f}" for k in used)
    only_other = bool(used) and not ({"a", "d"} & set(used))
    return dict(K23_a_n_main=c["bc5_a_n_1_k05"], K23_text_line=scene, K23_text_line_rel=rel, K23_answer_lines=ansl or "4条件そろう線が無い",
                K23_answer_from_target_or_wall_only="○" if only_other else ("×" if used else "対象外"),
                K23_text_vs_answer=("食い違う(文の線は4つ○、主は×。主は一瞬のひげを除いて数え直した別の列)" if items.at[i, "K23"] == "○" else "対象外") if ans != "○" else ("食い違う(文の線は4つそろわず、別の線で○)" if "a" not in used else "同じ線を含む"))


rows = []
for src, X in (("線", main), ("三角", tri)):
    for r in X.to_dict("records"):
        i, side = r["id"], r["side"]
        k38n = der.at[i, "K38_name"] if src == "線" else r["pattern_name"]
        o = dict(id=i, src=src, side=side, K38_name=k38n, K38_dir=mark(k38n, side), K47_型=r["K47_型"])
        o["K38dir_vs_K47型"] = "対象外" if o["K38_dir"] == "対象外" else "同じ" if o["K38_dir"] == o["K47_型"] else f"違う(向き{o['K38_dir']}・型{o['K47_型']})"
        k25n = ""
        if src == "線":
            own = der.at[i, "K25_own_tri"].split()
            k25n = " ".join(sorted({trin[t] for t in own})) if own else der.at[i, "pattern_name"]
        neck = k38n.split("(")[0] in ("二つの山", "二つの底", "三尊", "逆三尊")
        both = src == "線" and neck and bool(k25n)
        o["K25_name"] = k25n
        o["both_names"] = "○" if both else "×"
        o["name_dirs_conflict"] = "対象外" if not both else "対象外" if k38n not in DIR or k25n not in DIR else "○" if DIR[k38n] != DIR[k25n] else "×"
        o["K48_all8"] = "○" if all(r[f"K47_{c}"] == "○" for c in EIGHT) else "×"
        o["K48_main"] = r["K48"]
        if src == "線": o.update(k23(i, r["K23"]))
        else: o.update(K23_text_line="三角の平らな辺" if r["K23"] != "対象外" else "", K23_text_line_rel="三角の行", K23_answer_lines="", K23_answer_from_target_or_wall_only="対象外", K23_text_vs_answer="対象外")
        o["K23"] = r["K23"]
        rows.append(o)
T = pd.DataFrame(rows)
assert len(T) == 9585 + 397 and T.id.is_unique
head = "# 実験。観測専用 / 売買未使用。手順CE の比べる列。止める条件ではない。主の答えは変えない。型の向きは AI の仮(code/step_ce_cols.py)。\n"
(TAB / "step_ce_cols.csv.gz").write_bytes(gzip.compress((head + T.to_csv(index=False)).encode(), mtime=0))
for s, X in T.groupby("src"):
    print("==", s, len(X))
    for c in ("K38_dir", "K38dir_vs_K47型", "both_names", "name_dirs_conflict", "K48_all8", "K48_main", "K23", "K23_answer_from_target_or_wall_only", "K23_text_vs_answer"):
        print(c, X[c].value_counts().to_dict())
print("K47_型", T.K47_型.value_counts().to_dict())
print("X1684", T[T.id == "X1684"].iloc[0].to_dict())
