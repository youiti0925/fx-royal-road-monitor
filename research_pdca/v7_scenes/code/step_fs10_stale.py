"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS10: 値の欄の元の表が、その項目の答えの元の表と違う物を並べ、理由の文の値と照らす。
元の表は変えない。勝ち負けは読まない。  python -B step_fs10_stale.py
つないだ後の確かめ: python -B step_fs10_stale.py --merged [表]  食い違い・無い列が 1 つでもあれば 0 以外で終わる。  --selftest: わざと 1 行古い値を入れて止まる事を確かめる。"""
import collections
import gzip
import re
import sys
from pathlib import Path
import step_ck_join3 as J
import pandas as pd
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
AXIS = ("軸_型の値段", "軸_型_距離pips", "軸_型の近さ")
VALUES = ("K38_型の向き", "K38_入る向きと型の向きが同じ", "K38_dir", "型の線までATR") + AXIS


def source_name():
    return J.SW.FS                                  # 名前は step_ck_swap.py の 1 か所だけ


def state_word(t):
    if "抜け失敗" in t: return "抜け失敗"
    if "まだ抜けていない" in t: return "抜けていない"
    m = re.search(r"確かめ(?:済み|前)\(([^)]+)\)", t)
    if m: return m[1]
    return "型なし" if t.startswith("見る型が無い") else ""


def check_merged(X, S):
    """X=つないだ後の表、S=型の項目の答えの元の表(どちらも id が index)。-> [(列, 違う行の id か None=列が無い)]
    型の名前・種類・状態は元の表の理由(K38_理由・K33_理由・K25_理由)から取る。つないだ表の理由は言葉の文で、決まった形が無い。"""
    out = []
    def diff(col, want, when=None):
        if col not in X: out.append((col, None)); return
        bad = X[col] != want
        if when is not None: bad &= when
        if bad.any(): out.append((col, list(X.index[bad])))
    need = [c for c in ("K38_理由", "K38") if c not in X] + [c for c in ("K33_理由", "K38_理由", "K25_理由") if c not in S]
    if need: return [(c, None) for c in need]
    S = S.reindex(X.index).fillna("")
    name = S.K38_理由.str.extract(r"^見る型=([^(]+)\(")[0].fillna("")
    line = name.str.contains("三角|ウェッジ|フラッグ")
    if "K38_name" in X: diff("K38_name", X.K38_name.where(X.K38_name.str.split("(", regex=False).str[0] == name, name))
    else: out.append(("K38_name", None))
    if "K38_name" in X:                    # 名前が、つないだ表の K38 の言葉の文に出てくる(古い名前が文か欄に残ると止まる)
        said = pd.Series([n.split("(")[0] in t for n, t in zip(X.K38_name, X.K38_理由)], index=X.index)
        if (~said & (X.K38_name != "")).any(): out.append(("K38_理由に K38_name の名前が無い", list(X.index[~said & (X.K38_name != "")])))
    diff("K38_main", X.K38)
    for c in VALUES: diff(c, S[c]) if c in S else out.append((c, None))
    if "K38_kind" in X:
        ok = (X.K38_kind == "型なし") & (name == "") | line & X.K38_kind.isin(["線の型", "三角の行"]) | (X.K38_kind == "首の型") & (name != "") & ~line
        diff("K38_kind", X.K38_kind.where(ok, "違う"))
    else: out.append(("K38_kind", None))
    broke, d = S.K38_理由.str.contains("崩れた"), S.K38_dir if "K38_dir" in S else None
    side = pd.Series(["型なし" if not n else "どちらへも抜ける型" if l else "崩れた" if b else "同じ" if k == "○" else "逆" for n, l, b, k in zip(name, line, broke, d)], index=X.index)
    diff("K38_side", side)
    want = S.K33_理由.map(state_word)
    if "K33_main_状態" in X:
        got = X.K33_main_状態.map(lambda s: (lambda t: "型なし" if t == "入る向きの型が無い" else "確かめ済み" if t.startswith("三角の線の抜け") else t)((re.search(r"状態=([^。]+)", s) or [None, s])[1]))
        same = (got == want) | (got == "確かめ済み") & want.isin(["はっきり抜けた", "戻って返した", "抜けた後に線へ戻った", "終値で抜けた", "確かめ済み"])
        out.extend([("K33_main_状態", list(X.index[(want != "") & ~same]))] if ((want != "") & ~same).any() else [])
    else: out.append(("K33_main_状態", None))
    st = S.K25_理由.str.extract(r"状態=([^、)]+)")[0].fillna("")
    for c in ("K25_内訳", "K25_state"):
        if c in X: diff(c, st, (st != "") & (X[c] != ""))
        else: out.append((c, None))
    return out


def merged(path):
    X = J.load(path.parent, path.name.split(".")[0]) if path.exists() else None
    if X is None: print("つないだ後の表が無い", path); sys.exit(2)
    S = pd.read_csv(TAB / f"{source_name()}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    bad = check_merged(X.set_index("id", drop=False), S)
    for c, ids in bad: print("列が無い" if ids is None else f"食い違い {len(ids)}行 {ids[:3]}", c)
    print("照らした元", source_name(), "/ 問題の列", len(bad)); sys.exit(1 if bad else 0)


def selftest():
    """食い違いの無い小さい表を元の表から作り → 通る事。1 行だけ前の型の名前・1 行だけ前の状態にする → それぞれ止まる事を見る。"""
    S = pd.read_csv(TAB / f"{source_name()}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
    X = S[[c for c in ("id", "K38_name", *VALUES) if c in S]].copy()
    name = S.K38_理由.str.extract(r"^見る型=([^(]+)\(")[0].fillna(""); line = name.str.contains("三角|ウェッジ|フラッグ")
    X["K38"] = X["K38_main"] = S.K38_main; X["K38_name"] = name; X["K38_理由"] = ["見分ける型かを見る決まり。" + n + "→" + a for n, a in zip(name, S.K38_main)]
    X["K38_kind"] = ["型なし" if not n else "線の型" if l else "首の型" for n, l in zip(name, line)]
    X["K38_side"] = ["型なし" if not n else "どちらへも抜ける型" if l else "崩れた" if "崩れた" in w else "同じ" if k == "○" else "逆" for n, l, w, k in zip(name, line, S.K38_理由, X.K38_dir)]
    X["K33_main_状態"] = S.K33_理由.map(state_word)
    X["K25_内訳"] = X["K25_state"] = S.K25_理由.str.extract(r"状態=([^、)]+)")[0].fillna("")
    clean = check_merged(X, S); ok = not clean
    print("直した表の問題の列", clean)
    i = X.index[name != ""][0]
    for col, old in (("K38_name", "古い名前"), ("K33_main_状態", "抜けていない")):
        k = X.index[(name != "") & (X[col] != old) & (X[col] != "")][0]
        Y = X.copy(); Y.at[k, col] = old; dirty = check_merged(Y, S)
        print(f"1 行だけ前の値 {col} {k}: 問題の列", dirty)
        ok &= (col, [k]) in dirty and all(ids == [k] for _c, ids in dirty)
    sys.exit(0 if ok else 1)


if "--selftest" in sys.argv: selftest()
if "--merged" in sys.argv:
    merged(Path(sys.argv[sys.argv.index("--merged") + 1]) if len(sys.argv) > sys.argv.index("--merged") + 1 else TAB / "step_ck_items3.csv.gz")
READERS = ["step_ed_report.py", "royal_count.py", "step_ft_judge.py", "step_rc_run_r29.py", "step_rc_forms.py", "step_rc2_forms.py", "step_rc3_near.py", "step_rc3_s6h.py", "step_rc4_both.py",
           "step_fq_first.py", "step_fq2.py", "step_fq_hint_join.py", "step_fq_pic.py"]
SRC_OK = {"K33", "K34", "K38", "K39"}                                  # 答えの正しい元は step_fs9_cols(照らし済み)
P = pd.read_csv(TAB / "step_ck_plan3.csv", comment="#", dtype=str, keep_default_na=False)
rd = lambda n: J.load(TAB, n).set_index("id", drop=False)
M = rd("step_dw7_main"); ids = list(M.id); shape = M.形; main = M.組_合わせ == "主"
F = rd("step_fs9_cols").reindex(ids)


def col(table, name):
    """つなぎと同じ読み(足した行・置き直しを含む)で、1 列を id 順に。"""
    t = pd.concat([rd(x) for x in table.split("+")]); t = t[~t.index.duplicated()]
    return t[name].reindex(ids).fillna("")


def cur(item, kind="値"):
    """設定の表の今の元。形ごと。-> (値の Series, 元の書き方)"""
    out = pd.Series("", index=ids, dtype=object); src = []
    for p in P[(P.項目 == item) & (P.種類 == kind)].to_dict("records"):
        need = [i for i in ids if shape[i] == p["形"]]; tab = p["元の表"]
        tab = {"@型の表": "step_dn3_k33", "@K34の表": "step_ck_k34", "@軸の表": "step_dn3_axes"}.get(tab, tab)
        out.loc[need] = col(tab, p["列"]).loc[need]; src.append(f"{p['形']}={tab}:{p['列']}")
    return out, " ".join(src)


def answer(item):
    if item in SRC_OK: return F[f"{item}_main"], F[f"{item}_理由"]
    a, why = pd.Series("", index=ids, dtype=object), pd.Series("", index=ids, dtype=object)
    for p in P[(P.項目 == item) & (P.種類 == "答え")].to_dict("records"):
        need = [i for i in ids if shape[i] == p["形"]]; a.loc[need] = col(p["元の表"], p["列"]).loc[need]
        if p["理由の表"] not in ("", "@土台"):
            for c in p["理由の列"].split("+")[:1]:
                t = rd(p["理由の表"].split("+")[0]) if "+" in p["理由の表"] else rd(p["理由の表"])
                if "item" in t: t = t[t["item"] == item]
                why.loc[need] = t[c].reindex(need).fillna("")
    return a, why


def ans_src(item):
    if item in SRC_OK: return "step_fs9_cols(設定の表はまだ step_fs4_cols)"
    return " ".join(f"{p['形']}={p['元の表']}" for p in P[(P.項目 == item) & (P.種類 == "答え")].to_dict("records")) or "step_ck_stage2"


readers = {f: (H / "code" / f).read_text() for f in READERS if (H / "code" / f).exists()}
used = lambda c: ",".join(f[:-3] for f, s in readers.items() if f'"{c}"' in s)
OUT = []


def add(item, name, now, right, bad=None, note="", show=None, newer="答え・理由の側"):
    r = dict(項目=item, 値の列=name, 答えの元=ans_src(item), 今の元=now, 正しい元=right, 食い違い行数="照らさない", うち主="", 例="", 新しい方=newer if bad is not None else "", 注=note, 数えた後に読む=used(name))
    if bad is not None:
        x = [i for i in ids if bad[i]]
        r.update(食い違い行数=len(x), うち主=sum(main[i] for i in x), 例=" ".join(f"{i}({show(i)})" if show else i for i in x[:3]))
    OUT.append(r)


names = F.K38_理由.str.extract(r"^見る型=([^(]+)\(")[0].fillna("")
isline = names.str.contains("三角|ウェッジ|フラッグ")
base = lambda s: s.str.split("(", regex=False).str[0]
way = M.向き


def pair(name, v, w, right, note=""):
    now_v, now = v
    add("K38", name, now, right, now_v != w, note, lambda i: f"{now_v[i] or '空'}→{w[i] or '空'}")


for name in ("K38_name", "K38_main", "K38_型の向き", "K38_入る向きと型の向きが同じ"):
    v, now = cur(name); pair(name, (base(v) if name == "K38_name" else v, now), F[name if name != "K38_main" else "K38_main"], f"step_fs9_cols:{name}")
v = col("step_ee_marks", "K38_dir"); pair("K38_dir", (v, "step_ee_marks:K38_dir(数える時の印の表)"), F.K38_dir, "step_fs9_cols:K38_dir")
v, now = cur("K38_kind")
want = pd.Series(["型なし" if not n else ("線の型" if shape[i] == "e2" else "三角の行") if isline[i] else "首の型" for i, n in zip(ids, names)], index=ids)
add("K38", "K38_kind", now, "作り直しが要る(step_fs9_cols:K38_理由 の型から)", (v != want) & ~(isline & v.isin(["線の型", "三角の行"])), show=lambda i: f"{v[i]}→{want[i]}")
v, now = cur("K38_side")
broke = F.K38_理由.str.contains("崩れた")
side = {i: "型なし" if not n else "どちらへも抜ける型" if isline[i] else "崩れた" if broke[i] else "同じ" if F.K38_dir[i] == "○" else "逆" for i, n in zip(ids, names)}
side = pd.Series(side)
add("K38", "K38_side", now, "作り直しが要る(型から。首の型=同じ・逆・崩れた、線=どちらへも)", v != side, show=lambda i: f"{v[i]}→{side[i]}")
v, now = cur("型の線までATR"); fb = col("step_fb_cols", "K38_型の名前")
add("K38", "型の線までATR", now, "作り直しが要る(見る型の線から測る)", (v != "") & (base(fb) != names), "数字そのものは理由に無いので、型の名前が違う行を数えた", lambda i: f"{fb[i]}→{names[i] or '空'}")
# K33 の状態
v, now = cur("K33_main_状態"); why = F.K33_理由


def state_of(t):
    if "抜け失敗" in t: return "抜け失敗"
    if "まだ抜けていない" in t: return "抜けていない"
    m = re.search(r"確かめ(?:済み|前)\(([^)]+)\)", t)
    if m: return m[1]
    return "型なし" if t.startswith("見る型が無い") else ""


def col_state(s):
    m = re.search(r"状態=([^。]+)", s); s = m[1] if m else s
    return "型なし" if s == "入る向きの型が無い" else "確かめ済み" if s.startswith("三角の線の抜け") else s


want = why.map(state_of); got = v.map(col_state)
bad = (want != "") & (got != want) & ~((got == "確かめ済み") & want.isin(["はっきり抜けた", "戻って返した", "抜けた後に線へ戻った", "終値で抜けた", "確かめ済み"]))
add("K33", "K33_main_状態", now, "作り直しが要る(step_fs9_cols:K33_理由 の抜けの状態)", bad, "理由に抜けの状態が無い行(形が弱い・逆の型)は数えない", lambda i: f"{got[i]}→{want[i]}")
# 軸B(K29・K30 の入力)
v, now = cur("軸_型の近さ"); w = F.軸_型の近さ
add("K29/K30", "軸_型の近さ", now, "step_fs9_cols:軸_型の近さ(見る型の値段)", (v == "○") != (w == "○"), "K29・K30 の二段の入力。○かどうかの違いだけ数えた", lambda i: f"{v[i] or '空'}→{w[i] or '空'}")
axis = (v == "○") & (F.K33_main == "○"), (w == "○") & (F.K33_main == "○")
add("K29/K30", "軸B(K33○かつ近い)", "軸_型の近さ(今)×K33(fs9)", "step_fs9_cols", axis[0] != axis[1], "K29・K30・axis_n の軸の数が変わりうる行")
# 反転の足・戻り
k41 = col("step_fp3_tri", "K41_name"); v, now = cur("K41_name"); c = shape != "e2"
add("K41", "K41_name", now, "c・c_cf は step_fp3_tri:K41_name", c & (v != k41), show=lambda i: f"{v[i] or '空'}→{k41[i] or '空'}")
v, now = cur("K24_cross"); a24 = answer("K24")[0]; old = col("step_fd_cols", "K24_main")
add("K24", "K24_cross", now, "c・c_cf は作り直し(step_fp3_tri に同じ列が無い)", c & (v != "") & (old != a24), "元の表どうしの K24 の答えが違う行を数えた", lambda i: f"fd {old[i]}/今 {a24[i]}")
v, now = cur("k28_gap_pips"); a28, w28 = answer("K28"); dec = col("step_fd_cols", "k28_dec_gap_pips")
gap = w28.str.extract(r"抜け幅(-?[\d.]+)pips")[0].fillna("")
num = lambda s: pd.to_numeric(s, errors="coerce")
add("K28", "k28_gap_pips", now, "差し替え不要(理由と並べる幅は step_fd_cols:k28_dec_gap_pips)", (gap != "") & (dec != "") & ((num(dec) - num(gap)).abs() > .051),
    f"古いのではなく別の足: 欄は外へ出た足の幅、理由は決めた足の幅(k28_dec_gap_pips)。欄の値と理由の値が違う行 {int(((gap != '') & (v != '') & ((num(v) - num(gap)).abs() > .051)).sum())}", newer="同じ")
# K25
a25, w25 = answer("K25"); st = w25.str.extract(r"状態=([^、)]+)")[0].fillna("")
for name in ("K25_内訳", "K25_state"):
    v, now = cur(name)
    add("K25", name, now, "step_fa2_cols:K25_main_理由 の状態", (st != "") & (v != "") & (v != st), f"両方ある {int(((st != '') & (v != '')).sum())} 行を照らした", lambda i: f"{v[i]}/理由{st[i]}")
v, now = cur("K25_from"); fix = col("step_cx2b_cols", "K25_fix"); line = col("step_dn_cols", "K25_line")
said = pd.Series([fix[i] if v[i] == "K25_fix" else line[i] if v[i] == "K25_line" else "" for i in ids], index=ids)
add("K25", "K25_from", now, "step_fa2_cols の決め方(K25_fix か K25_line のどちらかが×なら×)", (said != "") & (said != a25), "今の決まり(どちらか×なら×・抜け無しはまだ)では欄の表だけで答えが決まらない行", lambda i: f"{v[i]}={said[i]}/今{a25[i]}")
# K36・K01・逆向きの足
v, now = cur("K36_kept"); a36 = answer("K36")[0]
add("K36", "K36_kept", now, "(前の決め方の答え。残すなら列名に前)", v != a36, "今の K36 と違うのは決め方が替わったため", lambda i: f"{v[i]}/今{a36[i]}")
n1, now = cur("K01_味方の数"); n2 = cur("K01_逆の数")[0]; a01 = answer("K01")[0]
for name, x in (("K01_味方の数", n1), ("K01_逆の数", n2)):
    add("K01", name, now.replace("K01_味方の数", name), "同じ(step_k47_facts)", a01.isin(["○", "×"]) & ((num(n1) > num(n2)).map({True: "○", False: "×"}) != a01), "味方>逆=○ が今の答えと合うか")
v, now = cur("逆向きの足"); w = col("step_fc_cols", "逆向きの足_line_理由"); said = w.str.startswith("逆向きの").map({True: "有", False: "無し"})
add("K47", "逆向きの足", now, "値は今のまま。逆向きの足_line_理由(step_fc_cols)を作り直す", (w != "") & (v != said), "値(fc2)が直した後で、古いのは理由の方", lambda i: f"{v[i]}/理由{said[i]}", newer="値の欄")
v, now = cur("型の抜けの理由"); Z = pd.read_csv(TAB / "step_fs8_names.csv.gz", comment="#", dtype=str, keep_default_na=False)
new = Z.drop_duplicates(["id", "前の名前"]).set_index(["id", "前の名前"]).新しい名前.to_dict()
m = v.str.extract("(上昇三角|下降三角|対称三角|上昇ウェッジ|下降ウェッジ)")[0].fillna("")
add("K47", "型の抜けの理由", now, "名前は step_fs8_names から", pd.Series([bool(m[i]) and new.get((i, m[i]), m[i]) != m[i] for i in ids], index=ids), "型の名前だけ", lambda i: f"{m[i]}→{new[(i, m[i])]}")
# 照らさない列(前の答え・比べる列)
for p in P[P.種類 == "値"].drop_duplicates("項目").項目:
    if p.endswith("_前") or "fb2" in p or p.startswith(("K39_左右", "K20_k28")):
        item = re.match(r"(K\d\d|axis_n)", p)
        add(item[1] if item else p, p, cur(p)[1], "(わざと別の値: 前の答え・比べる列)", note="照らさない")
Z = pd.DataFrame(OUT)
n = pd.to_numeric(Z.食い違い行数, errors="coerce"); Z = Z.assign(_n=n.fillna(-1)).sort_values("_n", ascending=False, kind="stable").drop(columns="_n")
(TAB / "step_fs10_stale.csv").write_text("# 実験。観測専用 / 売買未使用。手順FS10(code/step_fs10_stale.py)。値の欄と答え・理由の食い違い。勝ち負けは無い。\n" + Z.to_csv(index=False))
print(Z[["値の列", "食い違い行数", "うち主", "数えた後に読む"]].to_string(index=False)); print(Z[pd.to_numeric(Z.食い違い行数, errors="coerce") > 0][["値の列", "例"]].to_string(index=False))
