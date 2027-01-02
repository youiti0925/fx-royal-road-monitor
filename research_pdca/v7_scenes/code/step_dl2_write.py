"""実験。観測専用 / READY通知不可 / 売買未使用。手順DL2: step_dl2_build.py の途中の保存を表にして、主の○×と組み直して突き合わせる。勝ち負けは読まない・計算しない。
python -B code/step_dl2_write.py  -> tables/step_dl2_detail.csv.gz, tables/step_dl2_check.csv"""
import pickle, re, sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad")
OK, NG, UNK, NA = "○", "×", "分からない", "対象外"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
EIGHT = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")

got = {}
for p in sorted((SCR / "dl2").glob("c_*.pkl"), key=lambda p: p.stat().st_mtime): got.update(pickle.loads(p.read_bytes()))
ROWS, CF, ITEMS = rd("step_cy_trades.csv.gz"), rd("step_cx2_trirows.csv.gz"), rd("step_ck_items.csv.gz").set_index("id")
DC2 = rd("step_dc2_cols.csv.gz").set_index("id"); DC3 = rd("step_dc3_cols.csv.gz").set_index("id") if (TAB / "step_dc3_cols.csv.gz").exists() else None
K13 = rd("step_cz_k13.csv.gz").set_index("id"); DER = rd("step_bm2_derived.csv.gz").set_index("id")
BM2 = {}
for f in ("bm2_now", "bm2_cf"):
    for p in (SCR / "trirows" / f).glob("tri_*of2.pkl"): BM2.update({(f, k): v for k, v in pickle.loads(p.read_bytes()).items()})
main = set(ITEMS.index[(ITEMS["数える組"] == "主") & (ITEMS.CY != "落ちた")])
jobs = [("line" if r["形"] != "c" else "tri", r) for r in ROWS.to_dict("records")] + [("cf", r) for r in CF.to_dict("records")]
lack = [r["id"] for m, r in jobs if (m, r["id"]) not in got]; assert not lack, (len(lack), lack[:5])

words = {"上": "上げ", "下": "下げ", "崩れた": "決まらない"}
out = []
for m, r in jobs:
    i = r["id"]; g = got[(m, i)]; o = dict(id=i, 組={"line": "線", "tri": "三角", "cf": "三角_確かめ後"}[m], 数える組=r.get("数える組", ""), 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"])
    why = g.get("_why", {}); side = r["向き"]
    # K09
    names = g.get("K09_届いた物", "").split("|") if g.get("K09_届いた物") else []; px = g.get("K09_値段", "").split("|") if names else []
    o["K09_再"] = g.get("K09_再", "")
    for key, jp in (("4時間足の線", "4時間の線"), ("日足の線", "日足の線")): o[f"K09_{jp}"] = " ".join(p for n, p in zip(names, px) if n == key)
    hit = any(n.startswith("戻りの帯") for n in names); dhit = "日足の戻りの帯" in names
    band = g.get("K31C_帯", "")
    if m != "line" and hit:
        x = BM2.get(("bm2_cf" if m == "cf" else "bm2_now", i))
        if x and x.get("k31C_start_px"):
            s_, e_ = float(x["k31C_start_px"]), float(x["k31C_end_px"]); band = "{:.3f}〜{:.3f}".format(*sorted((e_ + .5 * (s_ - e_), e_ + .618 * (s_ - e_))))
    o["K09_戻りの帯"] = (band or "値段なし") if hit else ""
    z = re.search(r"帯([\d.]+)〜([\d.]+)", g.get("K09_日足の帯の中身", "")); o["K09_日足の戻りの帯"] = (f"{z[1]}〜{z[2]}" if z else "値段なし") if dhit else ""
    o["K09_届いた物の名前"] = "・".join(dict.fromkeys(names))
    for k in ("K10_足",) + tuple(f"K14_{a}_{b}" for a in ("場面の足", "4時間", "日") for b in ("崩れていない", "値段")) + tuple(f"K22_{a}_{b}" for a in ("斜めの線", "水平の線", "首の線") for b in ("近い", "距離_5分ATR")):
        o[k] = g.get(k, "")
    o["線の種類_番号"] = g.get("線の種類_番号", "")
    for a in ("場面の線", "役割の帯"):
        for b in ("上の足で引ける", "止め3回以上", "キリ番", "抜け3回未満", "数"): o[f"K23_{a}_{b}"] = g.get(f"K23_{a}_{b}", "")
    o["K23_役割の帯が近い"] = g.get("K23_役割の帯が近い", "")
    for k in ("K27_ため", "K27_損切りがたまる", "K27_上の足と同じ向き"): o[k] = g.get(k, "")
    if why.get("K27"):
        v = [re.search(rf"\({n}\)[^=]*=([○×])", why["K27"]) for n in (1, 2, 3)]
        if all(v): o["K27_ため"], o["K27_上の足と同じ向き"], o["K27_損切りがたまる"] = (x[1] for x in v)
    t = re.search(r"実体([\d.]+)ATR", why.get("K42", ""))
    o["K42_実体_ATR"] = g.get("K42_実体_ATR", t[1] if t else "")
    o["K42_ATR2以上"] = g.get("K42_ATR2以上", OK if "ATR2倍以上" in why.get("K42", "") else NG if why.get("K42") else "")
    for k in ("K43_入り方", "K43_回数", "K43_回数が1か2", "K43_深さ_ATR", "K43_深さが範囲内"): o[k] = g.get(k, "")
    for e in EIGHT: o[f"K47_{e}"] = g.get(f"K47_{e}", "")
    for k in ("K47", "K48", "K49", "K50"): o[f"{k}_再"] = g.get(f"{k}_再", "")
    o["K53_今の線"], o["K53_5分ATR_pips"] = g.get("K53_今の線", ""), g.get("K53_5分ATR_pips", "")
    # K38
    o["K38_三つの型"], o["K38_三つの型_はっきり"] = g.get("K38_三つの型", ""), g.get("K38_三つの型_はっきり", "")
    k38 = ITEMS.K38[i] if m != "cf" else r["K38"]
    o["K38_主"] = k38; o["K38_tri3"] = OK if OK in (k38, o["K38_三つの型_はっきり"]) else NG
    tf, up = g.get("足_場", ""), g.get("足_上", "")
    for col, f, mine in (("K38_trend_場", tf, "K13_場の足"), ("K38_trend_上", up, "K13_上の足")):
        if m != "cf" and i in K13.index and f"{f}_shape2" in K13.columns: w = words.get(K13.at[i, f"{f}_shape2"], K13.at[i, f"{f}_shape2"])
        else: w = g.get(mine, "")
        o[col + "_言葉"] = w
        o[col] = "" if o["K38_tri3"] != OK else ("沿う" if (w == "上げ") == (side == "買い") else "逆") if w in ("上げ", "下げ") else "流れなし"
    o["足_場"], o["足_上"] = tf, up; o["作れなかった所"] = g.get("_err", "")
    out.append(o)
X = pd.DataFrame(out).fillna("")
head = "# 実験。観測専用 / 売買未使用。手順DL2。内訳は数える表の入る時刻で作った。勝ち負けは計算していない。K38_trend は型の向き=入る向き。\n"
import gzip, io
buf = io.StringIO(); buf.write(head); X.to_csv(buf, index=False)
(TAB / "step_dl2_detail.csv.gz").write_bytes(gzip.compress(buf.getvalue().encode(), mtime=0))

# 点検: 内訳から主の○×を組み直す
checks = {}
def chk(item, i, mainv, re_, note=""):
    c = checks.setdefault(item, dict(項目=item, 突き合わせた行=0, 違い=0, 例=[]))
    c["突き合わせた行"] += 1
    if mainv != re_: c["違い"] += 1; len(c["例"]) < 6 and c["例"].append(f"{i} 主{mainv}→組み直し{re_} {note}")
for x in out:
    i = x["id"]
    if x["組"] == "三角_確かめ後" or i not in main: continue
    v = ITEMS.loc[i]; line = x["組"] == "線"
    chk("K09", i, v.K09, x["K09_再"])
    chk("K09名前", i, v.K09, OK if x["K09_届いた物の名前"] else NG)
    if x["K14_場面の足_崩れていない"]: chk("K14", i, v.K14, x["K14_場面の足_崩れていない"])
    if line:
        hit = bool(DER.tri_ids[i].split()) if i in DER.index else False
        chk("K22", i, v.K22, OK if x["線の種類_番号"] == "1" or hit else x["K22_斜めの線_近い"])
        a, d_, near = x["K23_場面の線_数"], x["K23_役割の帯_数"], x["K23_役割の帯が近い"] == "True"
        chk("K23", i, v.K23, NA if not a and not near else OK if a == "4" or (near and d_ == "4") else NG, f"a={a} d={d_} near={near}")
        ro, dp = x["K43_回数が1か2"], x["K43_深さが範囲内"]
        chk("K43", i, v.K43, NG if NG in (ro, dp) else OK if ro == dp == OK else UNK, f"{ro}{dp}")
        chk("K42", i, v.K42, got[("line", i)].get("K42_再", ""))
        if x["K53_今の線"]:
            sg = 1 if x["向き"] == "買い" else -1; stop = float(v.損切り) if v.損切り else None; t = x["線の種類_番号"]
            if stop is not None and t in ("1", "4"):
                d_out = sg * (float(x["K53_今の線"]) - stop); a5 = float(x["K53_5分ATR_pips"]) / 100
                chk("K53", i, v.K53, OK if (d_out >= .5 * a5 - 6e-4 if t == "1" else d_out > 1e-6) else NG, f"外へ{100 * d_out:.2f}pips 5分ATR{x['K53_5分ATR_pips']} 基準{50 * a5:.3f} 許す差0.06")
    k27 = [x[k] for k in ("K27_ため", "K27_損切りがたまる", "K27_上の足と同じ向き")]
    if all(k27): chk("K27", i, v.K27, OK if k27 == [OK] * 3 else NG, "".join(k27))
    for k in ("K47", "K49", "K50"): chk(k, i, v[k], x[f"{k}_再"])
    f = DC2.K48_fix.get(i, "")                                            # K48 の主は step_ck_merge の差し替え(dc2、内訳の表が無い行は dc3)
    if f in ("", "内訳の表が無い"): f = DC3.K48_fix.get(i, "") if DC3 is not None else ""
    chk("K48(差し替えの表と)", i, v.K48, f or x["K48_再"])
# 前の表(DL)の 8 項目と同じか
DL = rd("step_dl_detail.csv.gz").set_index("id")
for x in out:
    i = x["id"]
    if x["組"] != "三角_確かめ後" and i in DL.index and DL.at[i, "K47_上の足の向き"]:
        chk("K47_DLの8項目と", i, "".join(DL.at[i, f"K47_{e}"] for e in EIGHT), "".join(x[f"K47_{e}"] for e in EIGHT))
C = pd.DataFrame([dict(c, 例="; ".join(c["例"])) for c in checks.values()])
C.to_csv(TAB / "step_dl2_check.csv", index=False)
print(len(X), "行", X["組"].value_counts().to_dict(), "作れなかった所", int((X["作れなかった所"] != "").sum()))
print(X.loc[X["作れなかった所"] != "", "作れなかった所"].str[:90].value_counts().head(5).to_string())
print(C.to_string(index=False, max_colwidth=160))
Z = X[X.id.isin(main)]
print("主", len(Z), "K38主○", int((Z.K38_主 == OK).sum()), "tri3○", int((Z.K38_tri3 == OK).sum()), "三つだけで増", int(((Z.K38_tri3 == OK) & (Z.K38_主 != OK)).sum()))
for k in ("K38_trend_場", "K38_trend_上"): print(k, Z[k].value_counts().to_dict())
cf = X[X.組 == "三角_確かめ後"]; print("cf", len(cf), "K38 主○", int((cf.K38_主 == OK).sum()), "tri3○", int((cf.K38_tri3 == OK).sum()))
for k in ("K09_戻りの帯", "K09_日足の戻りの帯"): print(k, int((Z[k] != "").sum()), "値段なし", int((Z[k] == "値段なし").sum()))
print("K23 三角で4条件なし", int(((X.組 != "線") & X.id.isin(ITEMS.index[ITEMS.K23 != NA])).sum()))
