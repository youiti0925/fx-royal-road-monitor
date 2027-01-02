"""実験・観測専用。手順FX: 開いている不具合を、done_when の条件ごとに調べる。勝ち負けは読まない。DEFECTS.csv は書かない。
--plan  今ある材料の列で(plan3 の元の表に、三角の K24・K41 は step_fp3_tri を重ねる)
--check つないだ step_ck_items3.csv.gz で(無ければ止まる)。材料と違う値の行も数える
機械の条件は 1 つずつ「わざと間違えた列で × になる」試しを毎回回す(列=試し)。出力 tables/step_fx_defects.csv"""
import re, sys, glob, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]
import numpy as np, pandas as pd
OK, NG = "○", "×"
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
rd = lambda p: pd.read_csv(p if Path(p).is_absolute() else T / p, comment="#", dtype=str, keep_default_na=False)
num = lambda s: pd.to_numeric(s, errors="coerce")

def materials():
    src = (H / "code/step_fp_defects.py").read_text(encoding="utf-8"); head = src[:src.index("main, G, SRC = joined()")]
    ns = {"__file__": str(H / "code/step_fp_defects.py")}; exec(compile(head, "fp_head", "exec"), ns)
    J = ns["J"]; orig = J.pick
    def pick(tab, p, need, bad, what, cache):
        t = orig(tab, p, [], bad, what, cache)
        if t is None: return None
        miss = [i for i in need if i not in t.index]; return t.reindex(t.index.union(miss)).fillna("") if miss else t
    J.pick = pick; got = J.build(J.TAB)[2]; J.pick = orig
    return got

def context(mode):
    main = rd("step_dw7_main.csv.gz").set_index("id", drop=False); ix = main.index
    tb = lambda f: rd(f).drop_duplicates("id").set_index("id").reindex(ix).fillna("")
    mat = {}
    if mode == "plan":                                 # 材料はつなぐ前の試しだけ(つないだ表の照らしは TABLE_SOURCES)
        mat = {c: pd.Series(v, dtype=object).reindex(ix).fillna("") for c, v in materials().items()}
        tri = rd("step_fp3_tri.csv.gz").set_index("id")
        for k, c in (("K24", "K24_main"), ("K41", "K41_main")):
            v = mat.get(k, pd.Series("", index=ix)).copy(); v.loc[tri.index] = tri[c]; mat[k] = v
    if mode == "check":
        p = T / "step_ck_items3.csv.gz"
        if not p.exists(): raise SystemExit("step_ck_items3.csv.gz がまだ無い。--plan を使う")
        t = rd(p).drop_duplicates("id").set_index("id").reindex(ix).fillna(""); G = {c: t[c] for c in t.columns}
    else: G = mat
    items = list(rd("step_dk3_cover.csv").項目); assert len(items) == 45
    blank = pd.Series("", index=ix, dtype=object)
    x = {"mode": mode, "main": main, "主": main.組_合わせ == "主", "形": main.形, "項目一覧": items}
    for k in items: x[k] = G.get(k, blank).copy()
    x["K43_理由"] = G.get("K43_理由", blank).copy()
    x["材料"] = {k: mat.get(k, blank) for k in items}
    # 読み先は今の表。作り直しで名前が替わる表は step_ck_swap.py から取る
    SW = L("fxsw", "step_ck_swap.py"); cur = lambda n: tb(f"{n}.csv.gz")
    k14, wk, fr, gb4, fsn, ex = (cur(n) for n in (SW.K14T, SW.WK, SW.FR, SW.GB, SW.FS, SW.EXTRA))
    p4, fs0, gbk = cur("step_fp4_d48"), cur("step_fs_cols"), cur("step_gb_k31")
    for n, c in (("K14_抜けた幅", "K14_抜けた幅pips"), ("K14_割った足", "K14_割った足"), ("K14_値段", "K14_main_値段")): x[n] = k14[c].copy()
    x["K24_時刻"] = wk.K24_時刻.str[:16]
    for n in ("戻りの始まり", "離れた足"): x[n] = fr[n].str[:16]
    x["K41_足の時刻"] = wk.K41_足の時刻.str[:16]
    x["K43_戻り足"] = fr.K43_戻って触れた足.copy(); x["K24_帯pips"] = fr.帯の幅_pips.copy(); x["K24_away_pips"] = ex.K24_離れた幅pips.copy()
    x["K40_足の時刻"] = gb4.K40_足の時刻.str[:16]; x["K40_先からの距離_pips"] = ex.K40_先からの距離.copy()
    x["D48_理由"] = p4.D48_理由.reindex(wk.index).fillna("")       # 表は足が違う行だけ(step_fp4_d48)
    for n in ("端", "500本", "1000本"): x["K31_" + n] = gbk["K31_" + n].copy()
    x["帯下"], x["帯上"] = gb4.K31_帯の下端.copy(), gb4.K31_帯の上端.copy()
    x["K31_始点_t"], x["K31_端_t"] = gb4.K31_波の始まりの時刻.str[:16], gb4.K31_波の終わりの時刻.str[:16]
    x["首"] = fs0.首の線の場面.copy()
    for k in ("K33", "K34", "K38", "K39"): x[k + "_首理由"] = fsn[k + "_理由"].copy()
    x["K38_首決め"] = fsn.K38_決め.copy()
    x["首_線の種類"] = tb("step_fc2_cols.csv.gz")["K53_線の種類"].copy()
    x["元"] = sources(items, main) if mode == "check" else x["材料"]
    x["D64"] = d64_table(x, SW)
    return x

def sources(items, main):
    """つないだ表の元(TABLE_SOURCES.csv が指す表と列)から 45 項目を並べ直す。表の名前はそこから読むので、替わっても動く。"""
    p = H / "TABLE_SOURCES.csv"
    if not p.exists(): raise SystemExit("TABLE_SOURCES.csv がまだ無い(つないだ後に出る)。--plan を使う")
    S = pd.read_csv(p, comment="#", dtype=str).fillna(""); ix = main.index; cf = ix.str.endswith("_cf"); got = {}
    out = {k: pd.Series("", index=ix, dtype=object) for k in items}
    for r in S[S.column.isin(items)].itertuples():
        w = r.where.split("=")[-1] if "=" in r.where else ""
        m = cf if w == "c_cf" else ((main.形 == w) & ~cf).values if w else np.ones(len(ix), bool)
        key = (r.source, r.key)
        if key not in got: got[key] = pd.read_csv(ROOT / r.source, comment="#", dtype=str).fillna("").drop_duplicates(r.key).set_index(r.key)
        out[r.column].loc[ix[m]] = got[key][r.source_column].reindex(ix[m]).fillna("").values
    return out

# D64 の要素: (項目, 要素, 表(swap の名前か表そのものの名前), 列)
D64_EL = [("K05", "円の組の印", "step_dl_detail", "K05_円の組"), ("K06", "急落中の印", "step_dl_detail", "K06_急な向き"), ("K06", "通常の判定を切る", "step_dl_detail", "K06_通常の判定が無効")] \
    + [("K13", "足ごとの分類 " + t, "step_dl_detail", "K13_" + t) for t in ("W", "D", "H4", "H1", "M15", "M5")] \
    + [("K14", "上の足の崩れ(" + n + ")", "step_dl2_detail", f"K14_{c}_崩れていない") for n, c in (("4時間", "4時間"), ("日", "日"))] \
    + [("K20", "消えた線(要る数)", "step_dq2_k20", "K20_need"), ("K20", "消えた線(本数)", "TR3", "K20_消えた線")] \
    + [("K22", "線の種類 " + n, "step_dl2_detail", c) for n, c in (("斜め", "K22_斜めの線_近い"), ("水平", "K22_水平の線_近い"), ("首", "K22_首の線_近い"))] \
    + [("K23", "4 条件 " + c, "step_dl2_detail", "K23_場面の線_" + c) for c in ("上の足で引ける", "止め3回以上", "キリ番", "抜け3回未満")] \
    + [("K25", "どちらへ抜けたか", "FS", "K25_main")] + [("K27", c, "step_fo_cols", "K27_" + c) for c in ("値幅が縮んだ", "上の足と同じ向き", "線の向こうに注文")] \
    + [("K31", "61.8% を通り過ぎた", "step_gb_k31", "K31_61_8超_入る時刻"), ("K33", "下の足の反転の型", "FS", "K33_main"), ("K38", "三つの山・三つの底", "step_dl2_detail", "K38_三つの型"),
       ("K38", "三つの型(はっきり)", "step_dl2_detail", "K38_三つの型_はっきり"), ("K40", "上の足の帯だけ(帯の名前)", "GB", "K40_帯の名前"), ("K42", "ATR の 2 倍", "step_dl2_detail", "K42_ATR2以上"),
       ("K45", "スクイーズの待ち(相場の状態)", "step_dl_detail", "K45_相場の状態")]

D64_EL_WHY = {("K05", "円の組の印"): "全行 True。数える通貨がドル円(円の組)だけ"}
TF_JA = {"W": "週", "D": "日", "H4": "4h", "H1": "1h", "M15": "15m", "M5": "5m"}
def d64_now(k, e, c):
    """要素の今の値(つないだ表の答え・理由・内訳から。1 行 = 主の 1 場面)。今の表に元が無い要素は None。"""
    why = c[k + "_理由"]; br = c.get(k + "_内訳", pd.Series("", index=c.index))
    part = lambda key: br.str.extract(key + r"=([^ ]*)")[0].fillna("")
    pick = lambda cond, a, b: pd.Series(np.where(cond, a, b), index=c.index)
    if k == "K05": return pick(why.str.contains("円売り"), "円の組", "")
    if e == "急落中の印": return part("K06_印")
    if e == "通常の判定を切る": v = part("K06_印"); return pick(v == "", "", pick(v == "急落", "True", "False"))
    if k == "K13":
        t = TF_JA[e.split()[-1]]; v = why.str.extract(r"並びは(?:[^→]*?・)??" + t + r"([^・→]+)")[0].fillna("")
        return v.str.replace("レンジ上抜け", "レンジを上へ抜けた").str.replace("レンジ下抜け", "レンジを下へ抜けた")
    if e == "消えた線(要る数)":
        near = why.str.extract(r"そばは(\d+)本")[0]
        return pick(why.str.contains("当てる所が無い"), "対象外", pick(near.isna(), "", pick(near.fillna("0").astype(int) > 0, NG, OK)))
    if e == "消えた線(本数)":
        n = why.str.extract(r"消えた線(\d+)本")[0]; return pick(n.isna(), "", pick(n == "0", "0本", "1本以上"))
    if e == "線の種類 斜め": return c.K22
    if k == "K23":
        v = part("場面の線_条件" + str(["上の足で引ける", "止め3回以上", "キリ番", "抜け3回未満"].index(e.split()[-1]) + 1))
        return pick((v == "") & why.str.contains("場面の水平の線は無い|抜けた辺は平らでない|平らな辺は4条件がそろわない"), "関係ない(場面に水平の線が無い)", v)
    if k == "K25": return br
    if k == "K27": return part("K27_" + e)
    if k == "K31": return c["K31_61_8超_入る時刻"]
    if k == "K33": return c.K33
    if k == "K38":
        t = pick(c.K38_name.isin(["三つの山", "三つの底"]), c.K38_name, "三つの型でない")
        return t if e == "三つの山・三つの底" else pick(t == "三つの型でない", t, c.K38)
    if k == "K40":
        v = br.str.extract(r"K40_帯の名前=(.*?) K40_帯_下")[0]
        return pick(v.isna(), "", pick(v.fillna("") == "", "当たる反転の足なし", v.fillna("")))
    if k == "K45": return part("K45_状態")
    return None

def d64_table(x, SW):
    """要素ごとに、今の値の元・主の分かれ方・両方あるか・欠けた行・古い記録の列と違う行。"""
    ids = x["main"].index[x["主"]]; got = {}; R = []; vals_ = {}
    c = rd("step_ck_items3.csv.gz").drop_duplicates("id").set_index("id").reindex(ids).fillna("")
    for k, e, tab, col in D64_EL:
        n = getattr(SW, tab) if tab.isupper() else tab
        if n not in got:
            q_ = next((q for q in (T / f"{n}.csv.gz", T / f"{n}.csv") if q.exists()), None)
            got[n] = rd(q_.name).drop_duplicates("id").set_index("id") if q_ else None
            if n == "step_dl2_detail" and (T / "step_fx_d64_add.csv").exists():      # 後から増えた場面の 5 要素(code/step_fx_d64_add.py。元の表に無い行だけ足す)
                add = rd("step_fx_d64_add.csv").set_index("id"); got[n] = pd.concat([got[n], add[~add.index.isin(got[n].index)]])
        t = got[n]
        old = t[col].reindex(ids).fillna("") if t is not None and col in t.columns else pd.Series("", index=ids)
        now = d64_now(k, e, c)
        if now is None:
            v = old; src = f"{n}:{col}" + ("+step_fx_d64_add" if n == "step_dl2_detail" and (T / "step_fx_d64_add.csv").exists() else ""); kind = "古い記録(今の答えの元に無い)"; miss = list(ids[v == ""]); diff = ""
        else:
            v = now; src = "step_ck_items3(答え・理由・内訳)"; kind = "今の表"; miss = list(ids[v == ""])
            cmp_ = old.replace("True", "円の組") if k == "K05" else old if e != "三つの山・三つの底" else pd.Series(np.where(old.str.startswith("三つの"), old.str[:4], "三つの型でない"), index=ids)
            both = (cmp_ != "") & (cmp_ != "(空)")
            diff = "比べる古い列が無い" if not both.any() or e in ("三つの型(はっきり)", "どちらへ抜けたか", "消えた線(本数)") else str(int((both & (cmp_ != v)).sum()))
            if diff not in ("0", "比べる古い列が無い"): kind = "今の表(古い記録と違う行あり)"
        vals_[k, e] = v; cn = v[v != ""].value_counts(); vals = {str(a): int(b) for a, b in cn.items()}
        ox = OK in vals or NG in vals; two = (OK in vals and NG in vals) if ox else len(vals) >= 2
        why = "・".join(f"{i}: {c.at[i, k + '_理由'][:60]}" for i in miss[:3])
        R.append((k, e, src, kind, f"{n}:{col}", diff, len(ids), int((v != "").sum()), len(miss), why,
                  str(dict(list(vals.items())[:6])) + (f" ほか{len(vals) - 6}種" if len(vals) > 6 else ""), "○×" if ox else "分類", OK if two else NG, D64_EL_WHY.get((k, e), "")))
    t = pd.DataFrame(R, columns=["項目", "要素", "今の値の元", "区分", "古い記録の列", "古い記録と違う行", "主の行", "値のある行", "欠けた行", "欠けた行の理由(3つ)", "値", "型", "両方あるか", "片方の理由"])
    t.to_csv(T / "step_fx_d64.csv", index=False); x["D64表"] = t; x["D64値"] = vals_
    return {(r.項目, r.要素): r for r in t.itertuples()}

def d64_seen(x):
    """(d) 絵で見て合った場面(step_fx_d15 の good。項目の単位)のうち、要素の値ごとの数。要素そのものが絵に描いてあるかは分からない。"""
    z = rd("step_fx_d15_seen.csv"); out = {}
    for key, r in x["D64"].items():
        ids = z.id[z["item"] == r.項目].unique(); v = x["D64値"][key].reindex(ids).dropna(); v = v[v != ""]
        out[key] = (int((v == OK).sum()), int((v == NG).sum()), int(v.nunique()), int(len(v)))
    return out

# ---------------- 重い材料(足から) ----------------
def d71_text():
    """決め 87・64 の文だけから書いた作り方(step_fr8_cols.text_only)の全部の行。-> {id: (答え, 深さ, 回数)}"""
    S = L("fxfr8", "step_fr8_cols.py"); E = S.F7.env(); return {i: S.text_only(E, i) for i in E["M"].index}

def heavy(x):
    x["K43_文だけ"] = d71_text()
    A = L("fxa", "step_cx2_trirows3.py").D.A; _m1, _c, d = A.load(); main = x["main"]
    d3 = rd("step_fp3_d03.csv"); order = []
    for r in d3.itertuples():
        tf = r.K14_足; e = int(np.searchsorted(d.end[tf], np.datetime64(r.端の足, "ns"), "left")); mins = {"M5": 5, "M15": 15, "H1": 60, "H4": 240}[tf]
        a, z = d.n_at("M1", d.end[tf][e] - np.timedelta64(mins, "m")), d.n_at("M1", d.end[tf][e]); _o, h, l, _cl = d.arr["M1"]
        sg = 1 if main.at[r.id, "向き"] == "買い" else -1
        pull, new = (int(np.argmin(l[a:z])), int(np.argmax(h[a:z]))) if sg > 0 else (int(np.argmax(h[a:z])), int(np.argmin(l[a:z])))
        order.append((r.id, pull, new))
    x["D03_順"] = pd.DataFrame(order, columns=["id", "戻り", "端"]).set_index("id")
    touch = {}
    px = num(main["入る値段"]); lo, hi = num(x["帯下"]), num(x["帯上"])
    for i in main.index[(x["K31"] == OK) & ((px < lo - 1e-9) | (px > hi + 1e-9))]:
        n = d.n_at("M15", np.datetime64(main.at[i, "入る時刻_utc"][:16], "ns")); h, l = d.arr["M15"][1][n - 24:n], d.arr["M15"][2][n - 24:n]
        side = px[i] > hi[i] if main.at[i, "向き"] == "買い" else px[i] < lo[i]
        touch[i] = bool(((l <= hi[i] + 1e-9) & (h >= lo[i] - 1e-9)).any() and side)
    x["帯に触れて返した"] = touch
    BD = L("fxbd", "step_bd_table.py"); H4h, H4l = d.arr["H4"][1], d.arr["H4"][2]; end = d.end["H4"]; over = {}
    for i in main.index[x["K31"].isin([OK, NG])]:
        st, et = x["K31_始点_t"][i], x["K31_端_t"][i]
        if not (st and et): continue
        t = np.datetime64(main.at[i, "入る時刻_utc"][:16], "ns"); sg = BD.read.wave_big(d, "H4", t)["dir"]
        s = int(np.searchsorted(end, np.datetime64(st, "ns"), "left")); e = int(np.searchsorted(end, np.datetime64(et, "ns"), "left"))
        ext = H4h if sg > 0 else H4l; px_end = float(ext[e])
        over[i] = float(sg * ((ext[s:e].max() if sg > 0 else ext[s:e].min()) - px_end)) if e > s else 0.0
    x["D65表"] = d65_table(x)
    k47 = pd.concat([rd("step_dl2_detail.csv.gz"), rd("step_dw6_add4__step_dl2_detail.csv")], ignore_index=True).fillna(""); cols = [c for c in k47.columns if c.startswith("K47_") and c != "K47_再"]
    if not cols: raise SystemExit("K47 の記録の列が無い")
    x["K47_記録"] = k47.drop_duplicates("id").set_index("id").reindex(main.index[x["主"]]).fillna("")[cols]
    x["K31_超え"] = pd.Series(over)
    N_ = L("fxn", "step_dn5_k40.py"); src, it = N_.setup_targets()
    rep = pd.concat([rd(f"items45_{q}.csv.gz") for q in ("halfyear", "2y_extra")]).set_index("id").rep_line_id
    typ = {}
    for i in main.index[x["首_線の種類"] == "首の山谷"]:
        o_ = it.loc[i]; q = N_.F.context.targets[src[i]][(o_.time_utc, o_.side)]; q = q[q.line_id == rep[i]]
        typ[i] = str(q["name"].iloc[0]).replace("の首", "") if len(q) else "?"
    x["首_型"] = typ

# ---------------- D65: 決まり 1・4・14・25・30・34 の要素 → プログラム・列・行数・無い物 ----------------
def where(name, key):
    for n, line in enumerate((H / "code" / name).read_text(encoding="utf-8").splitlines(), 1):
        if key in line: return f"code/{name}:{n}"
    raise AssertionError(("探す文が無い", name, key))
def d65_table(x):
    main = x["main"][x["主"]]; L_ = main[main.形 == "e2"]; ids = main.id; filled = lambda s: int((s.fillna("") != "").sum())
    rc2 = rd("step_rc2_forms.csv.gz"); rc2 = rc2[rc2.id.isin(ids) & (rc2.入る値段 != "") & (rc2.損切り != "")]; n2 = rc2.形.value_counts().to_dict()
    s6h = rd("step_rc3_s6h.csv.gz"); b4 = rd("step_rc4_both.csv.gz"); bj = rd("step_bj_e2.csv.gz").drop_duplicates("id").set_index("id").reindex(L_.id).fillna("")
    same_t = int((bj.e2_t.str[:16].values == L_.入る時刻_utc.str[:16].values).sum()); ee = rd("step_ee_marks.csv.gz").drop_duplicates("id").set_index("id").reindex(ids)
    dd = pd.concat([pd.read_csv(f, comment="#", usecols=["id"], dtype=str) for f in sorted(T.glob("step_dd_all_after_*.csv.gz"))])
    N = len(main); later = f"本物の行は 0(数えた後に作る。入力の主 {N} 場面)"; R = []
    def add(no, el, at_, col, n, of, lack=""): R.append((no, el, at_, col, str(n), of, lack))
    add(1, "1a 主の損切り(直近の山谷の外)", where("step_ei.py", "def line_stops"), "step_dw7_main 損切り", filled(main.損切り), f"主 {N}")
    add(1, "1b 越えた目印の損切りを置き直す", where("step_ei.py", "def repair"), "step_dw7_main 直した理由", filled(main.直した理由), f"主 {N}(当たった行だけ)")
    add(1, "1c 別の損切り s5・s6b・s6h(比べる形)", where("step_rc_run_r29.py", "def tables_now"), "step_rc2_forms・step_rc3_s6h 損切り", f"s5 {n2.get('s5', 0)}・s6b {n2.get('s6b', 0)}・s6h {filled(s6h[s6h.id.isin(ids)].損切り)}", f"主 {N}")
    add(1, "1d 直す前の損切り s6_old(比べる形)", where("step_rc_run_r29.py", "def old_rows"), "step_dw7_main 損切り_前(実行の時に組む)", filled(main.損切り_前), f"主 {N}")
    add(4, "4a 主は損切りか利確まで持つ xA", where("royal_count.py", '"xA"'), "ROYAL1_TRADES(まだ無い)", 0, later)
    add(4, "4b 形で降りる xB・xC・xD", where("step_rc_forms.py", "SHAPES = "), "ROYAL1_COMPARE_legs(まだ無い)", 0, later)
    add(4, "4c 降りた後の入り直し hold・same", where("step_ed_engine.py", "def trade("), "同上(1 回だけ)", 0, later)
    add(4, "4d 勢いが無ければ降りる", where("step_pm_prob.py", "def apply("), "ROYAL1_PM_LEGS(まだ無い)。入った後の記録は step_dd_all_after_*", 0, later)
    add(4, "4e 得のうちに利確する", where("step_pm_prob.py", "def fit("), "ROYAL1_PM_CELLS の得の側のマス(まだ無い)", 0, later)
    add(4, "4f 利確・損切りを値動きから確率で決める", where("step_pm_prob.py", "def hold_value("), "ROYAL1_PM_CELLS・PM_RESULT(まだ無い)", 0, later)
    add(14, "14a 三角の両側の入る値段・損切り・利確", where("step_rc4_both.py", "def plan("), "step_rc4_both up_計画_*・down_計画_*", int(((b4.up_計画_線 != "") & (b4.down_計画_線 != "")).sum()), f"{len(b4)}(抜ける前の計画に使える {int((b4.抜ける前の計画として使える == OK).sum())}・両側 2 倍 {int((b4.両側の計画が2倍以上 == OK).sum())})")
    add(14, "14b 両側に仕掛けた時の結果を出す", where("step_tw_both.py", "def place("), "step_tw4_plans → ROYAL1_TW(まだ無い)", len(rd("step_tw4_plans.csv.gz")), "計画の数")
    add(14, "14c 三角以外の 2 本の線", "無い", "無い(step_rc4_both は三角・ウェッジだけ)", 0, "", "平行・水平の両側が無い")
    add(25, "25a 20 本平均線の反対へ出たら降りる xC", where("step_ed_engine.py", "20本平均線との差"), "ROYAL1_COMPARE_legs(まだ無い)", 0, later)
    add(25, "25b 乗り直しを続ける", where("step_pm_prob.py", "def ride("), "ROYAL1_PM_LEGS の xR(まだ無い)", 0, later)
    add(25, "25c 平均線で勢いが無い時を見分ける", where("step_pm_prob.py", "self.b2"), "PM の状態 b2(数える時に作る)", 0, later)
    add(30, "30a 主の線の場面は 1 分足の底→山→押し→越えで入る", where("step_bj_e2.py", "def e2_find"), "step_dw7_main 形=e2 入る時刻", len(L_), f"主の線 {len(L_)}(step_bj_e2 と時刻が同じ {same_t})")
    add(30, "30b 別の入る位置 e0・e1(比べる形)", where("step_rc2_forms.py", '"e0"'), "step_rc2_forms 形=e0・e1", f"e0 {n2.get('e0', 0)}・e1 {n2.get('e1', 0)}", f"主 {N}")
    add(30, "30c 線から入る値段までの離れ", where("step_ee_marks.py", '"線からの離れ_ATR"'), "step_ee_marks 線からの離れ_ATR", filled(ee["線からの離れ_ATR"]), f"主 {N}")
    add(30, "30d 三角の主も 1 分足で位置を選ぶ", "無い", "無い(5 分足の確かめの次の 1 分足)", 0, f"主の三角 {N - len(L_)}", "三角に 1 分足の位置の選びが無い")
    add(34, "34a 負けの 4 つの分けの表", where("step_rv_tables.py", "BUNRUI = "), "BUNRUI_royal1(空欄を人が書く)", 0, later)
    add(34, "34b 入った後 5・15・30 分の進み方", where("step_rv_m1.py", "def measure"), "step_rv_m1 の出力(まだ無い)", 0, later)
    add(34, "34c 入る前の 1 分足の反応と勢い", where("step_bj_table.py", "o.update(j3="), "step_bj_e2 e2_j1〜e2_j6", filled(bj.e2_j3), f"主の線 {len(L_)}")
    add(34, "34d 入る前の反応・勢いを勝ちと負けで比べる", where("step_ej_before.py", "def judge"), "step_bj_e2 e2_j1〜e2_j6(結果の表はまだ無い)", 0, later)
    t = pd.DataFrame(R, columns=["決まり", "要素", "プログラム", "列・形", "値のある行数", "元の行数", "無い物"]); t.to_csv(T / "step_fx_d65.csv", index=False); return t

# ---------------- 機械の条件。-> (満たさない id の一覧, 調べた行の数) ----------------
def c_d03(x):
    o = x["D03_順"]; bad = list(o.index[o.戻り >= o.端]); return bad, len(o)
def c_d14_col(x):
    m = x["K14"] == NG; return list(m.index[m & num(x["K14_抜けた幅"]).isna()]), int(m.sum())
def c_d14_nostop(x):
    """幅で止めていない = 0.2 pips 未満で割った行も × のまま。"""
    w = num(x["K14_抜けた幅"]); m = (w > 0) & (w < .2); return list(m.index[m & (x["K14"] != NG)]), int(m.sum())
def c_d21(x):
    m = x["K24"] == OK; t, back, away = x["K24_時刻"], x["戻りの始まり"], x["離れた足"]
    return list(m.index[m & ((t == "") | (back == "") | (away == "") | (back <= away) | (t < back))]), int(m.sum())
def c_d21_k43(x):
    m = x["K43"] == OK; return list(m.index[m & (x["K43_戻り足"] == "")]), int(m.sum())
def c_d35(x):
    m = x["K40"] == OK; return list(m.index[m & (x["K40_先からの距離_pips"] == "")]), int(m.sum())
def c_d36(x):
    m = x["K14"] == NG; return list(m.index[m & (x["K14_割った足"] == "")]), int(m.sum())
def c_d39_wide(x):
    m = x["K31_端"] == OK; return list(m.index[m & ((x["K31_500本"] == "") | (x["K31_1000本"] == ""))]), int(m.sum())
def c_d45(x):
    m = x["K24"] == OK; away, back = x["離れた足"], x["戻りの始まり"]
    return list(m.index[m & ((away == "") | (back <= away))]), int(m.sum())
def c_d48_why(x):
    m = (x["K24"] == OK) & (x["K40"] == OK) & (x["K24_時刻"] != x["K40_足の時刻"]); return list(m.index[m & (x["D48_理由"] == "")]), int(m.sum())
def c_d48_k41(x):
    m = x["K40"] == OK; return list(m.index[m & (x["K41_足の時刻"] != x["K40_足の時刻"])]), int(m.sum())
def c_d48_same(x):
    why = x["D48_理由"]; m = (x["K24"] == OK) & (x["K40"] == OK) & (x["K24_時刻"] != x["K40_足の時刻"]); same = m & why.str.contains("。同じ帯"); return list(m.index[same & ~why.str.contains("選び方も違う")]), int(same.sum())
def c_d50_31(x):
    main = x["main"]; px = num(main["入る値段"]); lo, hi = num(x["帯下"]), num(x["帯上"]); m = x["K31"] == OK
    out = m & ~((px >= lo - 1e-9) & (px <= hi + 1e-9)); return [i for i in main.index[out] if not x["帯に触れて返した"].get(i, False)], int(m.sum())
def c_d50_29(x):
    m = x["K29"] == OK; return list(m.index[m & (x["K31"] != OK)]), int(m.sum())
def c_d61_empty(x):
    A = pd.DataFrame({k: x[k] for k in x["項目一覧"]}); return list(A.index[A.eq("").any(axis=1)]), len(A)
def c_d61_one(x):
    return [k for k in ("K47", "K48", "K50") if k != "K47" and not ((x[k] == OK).any() and (x[k] == NG).any())], 2
def c_d61_k47(x):
    r = x["K47_記録"]; return list(r.index[r.eq("").any(axis=1) | (x["K47"].reindex(r.index) != OK)]), len(r)
def b_d61k47(x):
    r = x["K47_記録"].copy(); r.iloc[0, 0] = ""; x["K47_記録"] = r
def c_d61_k56(x):
    main = x["main"]; px, st, tp = (num(main[c]) for c in ("入る値段", "損切り", "利確")); sg = np.where(main.向き == "買い", 1, -1); rr = (sg * (tp - px)) / (sg * (px - st))
    m = x["K56"].isin([OK, NG]); return list(m.index[m & ((x["K56"] == OK) != (rr >= 2 - 1e-6))]), int(m.sum())
def c_d61_mat(x):
    """つないだ表の値が、TABLE_SOURCES の元の表の列と違う行(--plan では材料そのもの=0)。"""
    bad = set()
    for k in x["項目一覧"]: bad |= set(x[k].index[x[k] != x["元"][k]])
    return sorted(bad), len(x["main"])
D64_ITEMS = "K05 K06 K13 K14 K20 K22 K23 K25 K27 K31 K33 K38 K40 K42 K45".split()
D64_WHY = {"K13": "足ごとに分類して使った山谷を描くのが要求で、× の条件が資料に無い(AI の読み)"}
def c_d64(x):
    return [k for k in D64_ITEMS if k not in D64_WHY and not ((x[k] == OK).any() and (x[k] == NG).any())], len(D64_ITEMS)
def c_d64_two(x):
    return [f"{k}:{e}" for (k, e), r in x["D64"].items() if r.両方あるか != OK and not r.片方の理由], len(x["D64"])
def c_d64_rows(x):
    return [f"{k}:{e}" for (k, e), r in x["D64"].items() if r.欠けた行], len(x["D64"])
def c_d64_seen(x):
    """○× の要素は、値のある側ごとに見た場面が 1 以上。分類の要素は、値が 2 種以上あれば 2 種以上を見ている(1 種なら 1 場面)。"""
    bad = []
    for (k, e), r in x["D64"].items():
        o, n, kinds, num_ = x["D64見た"][k, e]
        if r.型 == "○×": good = (o >= 1 or f"'{OK}'" not in r.値) and (n >= 1 or f"'{NG}'" not in r.値)
        else: good = kinds >= (2 if r.両方あるか == OK else 1)
        if not good: bad.append(f"{k}:{e}")
    return bad, len(x["D64"])
def c_d64_el(x):
    bad = [f"{k}:{e}" for (k, e), r in x["D64"].items() if not r.値のある行]; return bad, len(x["D64"])
def c_d65(x):
    """所有者の決まり 1・4・14・25・30・34 の要素のうち、形か列が無い物。"""
    t = x["D65表"]; return list(t.要素[t.無い物 != ""]), len(t)
def c_d70_same(x):
    m = x["首"] == OK; bad = []
    for i in m.index[m]:
        got = {g[0] for k in ("K33", "K34", "K38", "K39") for g in [re.findall(r"見る型=([^(]+\(\w+足\))", x[k + "_首理由"][i])] if g}
        if len(got) != 1: bad.append(i)
    return bad, int(m.sum())
def c_d70_type(x):
    """決め 53: 首の型が形の決まりを通らない時は別の型を見てよい。その行は文に「決め 53」と出す。"""
    bad = [i for i, t in x["首_型"].items() if x["首"][i] != OK or (f"見る型={t}(" not in x["K38_首理由"][i] and "決め 53" not in x["K38_首理由"][i] + x["K38_首決め"][i])]
    return bad, len(x["首_型"])

def c_d71(x):
    """つないだ表の K43 が文だけの作り方と全行同じで、理由の文の深さ(=◯本分)も同じ。"""
    bad = []
    for i, (a, d, _n) in x["K43_文だけ"].items():
        m = re.search(r"=([\d.]+)本分", x["K43_理由"].get(i, ""))
        if x["K43"].get(i, "") != a or (float(m[1]) if m else None) != (float(d) if d else None): bad.append(i)
    return bad, len(x["K43_文だけ"])

def c_k31_over(x):
    o = x["K31_超え"]; return list(o.index[o > 0.03 + 1e-9]), len(o)          # 設計者の決め: 3 pips 以内のずれは残す(値は円)
def b_k31_over(x):
    o = x["K31_超え"].copy(); o[o.index[o <= 0.03][0]] = 1.0; x["K31_超え"] = o
# ---------------- わざと間違える ----------------
def put(x, key, i, v):
    s = x[key].copy(); s[i] = v; x[key] = s
SKIP = set()                                           # 今すでに × の行(壊す行に選ばない)
def first(x, m): return next(i for i in m.index[m] if i not in SKIP)
def b_d03(x):
    o = x["D03_順"].copy(); o.iloc[0] = [9, 1]; x["D03_順"] = o
def b_d14c(x): put(x, "K14_抜けた幅", first(x, x["K14"] == NG), "")
def b_d14n(x): w = num(x["K14_抜けた幅"]); put(x, "K14", first(x, (w > 0) & (w < .2)), OK)
def b_d21(x): put(x, "K24_時刻", first(x, x["K24"] == OK), "")
def b_d21k(x): put(x, "K43_戻り足", first(x, x["K43"] == OK), "")
def b_d35(x): put(x, "K40_先からの距離_pips", first(x, x["K40"] == OK), "")
def b_d36(x): put(x, "K14_割った足", first(x, x["K14"] == NG), "")
def b_d39w(x): put(x, "K31_500本", first(x, x["K31_端"] == OK), "")
def b_d45(x): put(x, "離れた足", first(x, x["K24"] == OK), "9999")
def b_d48w(x): put(x, "D48_理由", first(x, (x["K24"] == OK) & (x["K40"] == OK) & (x["K24_時刻"] != x["K40_足の時刻"])), "")
def b_d48k(x): put(x, "K41_足の時刻", first(x, x["K40"] == OK), "")
def b_d48s(x): put(x, "D48_理由", first(x, (x["K24"] == OK) & (x["K40"] == OK) & (x["K24_時刻"] != x["K40_足の時刻"])), "x。同じ帯。")
def b_d50a(x):
    i = first(x, x["K31"] == OK); put(x, "帯下", i, "0"); put(x, "帯上", i, "1"); x["帯に触れて返した"] = dict(x["帯に触れて返した"], **{i: False})
def b_d50b(x): i = first(x, x["K31"] != OK); put(x, "K29", i, OK)
def b_d61e(x): put(x, "K01", next(i for i in x["main"].index if i not in set(c_d61_empty(x)[0])), "")
def b_d61o(x):
    good = [k for k in ("K48", "K50") if k not in c_d61_one(x)[0]]
    if good: x[good[0]] = pd.Series(NG, index=x["main"].index)
    else: x["K48"] = pd.Series(np.where(np.arange(len(x["main"])) % 2, OK, NG), index=x["main"].index)
def b_d61k(x): i = first(x, x["K56"] == OK); put(x, "K56", i, NG)
def b_d61m(x): i = x["main"].index[0]; put(x, "K01", i, "わざと")
def b_d64(x): x[next(k for k in D64_ITEMS if k not in D64_WHY and k not in c_d64(x)[0])] = pd.Series(OK, index=x["main"].index)
def b_d64e(x):
    k = next(iter(x["D64"])); x["D64"] = dict(x["D64"]); x["D64"][k] = x["D64"][k]._replace(値のある行=0)
def _d64(x, key, **kw): x["D64"] = dict(x["D64"]); x["D64"][key] = x["D64"][key]._replace(**kw)
def b_d64two(x): _d64(x, next(k for k, r in x["D64"].items() if r.両方あるか == OK), 両方あるか=NG, 片方の理由="")
def b_d64rows(x): _d64(x, next(k for k, r in x["D64"].items() if not r.欠けた行), 欠けた行=1)
def b_d64seen(x):
    x["D64見た"] = dict(x["D64見た"]); x["D64見た"][next(f for f in x["D64"] if f"{f[0]}:{f[1]}" not in SKIP)] = (0, 0, 0, 0)
def b_d71(x): put(x, "K43", first(x, x["K43"] == OK), NG)
def b_d71d(x): i = first(x, x["K43"] == OK); put(x, "K43_理由", i, re.sub(r"=[\d.]+本分", "=9.87本分", x["K43_理由"][i]))
def b_d65(x):
    t = x["D65表"].copy(); t.loc[t.index[t.無い物 == ""][0], "無い物"] = "わざと"; x["D65表"] = t
def b_d70s(x): put(x, "K34_首理由", first(x, x["首"] == OK), "見る型=でたらめ(H9足)")
def b_d70t(x): i = next(i for i in x["首_型"] if i not in SKIP); put(x, "K38_首理由", i, "見る型=でたらめ("); put(x, "K38_首決め", i, "")

CHECKS = [  # (不具合, 条件, 調べ方, 関数, 間違える関数, 満たさない時に足りない物)
 ("D03", "端の足から戻り高値を取る行は、1 分足で戻りが先・端が後", "step_fp3_d03 の行の端の足の中の 1 分足", c_d03, b_d03, "戻りを端の足より前から取り直す"),
 ("D14", "K14× の行に越えた幅の数字がある", "K14T の K14_抜けた幅pips", c_d14_col, b_d14c, "幅の列を埋める"),
 ("D14", "越えた幅で止めていない(0.2pips 未満で割った行も ×)", "同じ列と K14", c_d14_nostop, b_d14n, "止め方を戻す"),
 ("D21", "K24○ は離れた足の後に戻りがあり、その後に反転の足がある", "K24_時刻(WK)・戻りの始まり・離れた足(FR)", c_d21, b_d21, "K24 を作り直す"),
 ("D21", "K43○ は線まで戻って触れた足がある", "FR の K43_戻って触れた足", c_d21_k43, b_d21k, "戻っていない ○ を直す"),
 ("D35", "K40○ の行に、帯からの距離(pips)がある", "EXTRA の K40_先からの距離", c_d35, b_d35, "距離の列を埋める"),
 ("D36", "K14× の行に、割った足(絵の印の元)がある", "K14T の K14_割った足", c_d36, b_d36, "割った足を出す"),
 ("D39", "端の行に、500・1000 本に広げた始点が並んでいる", "step_gb_k31 K31_端・K31_500本・K31_1000本", c_d39_wide, b_d39w, "広げた始点の列"),
 ("D45", "K24○ は帯の外で閉じて離れ、その後に戻っている(決め 64)", "FR の離れた足・戻りの始まり", c_d45, b_d45, "離れていない ○ を直す"),
 ("D48", "K24○・K40○ で足が違う行は、理由の文がある", "step_fp4_d48 D48_理由", c_d48_why, b_d48w, "python3 -B code/step_fp4_d48.py で作り直す"),
 ("D48", "K40○ の行で、K41 が見た足は K40 の足", "WK の K41_足の時刻と GB の K40_足の時刻", c_d48_k41, b_d48k, "K41 を作り直す"),
 ("D48", "同じ帯で足が違う行は、選び方の違いが理由の文にある(設計者の決め: X3530 は今のまま)", "D48_理由 の「同じ帯」", c_d48_same, b_d48s, "理由の文"),
 ("D39", "始点と端の間に、端より 3 pips より先の値段が無い", "4 時間足の高値(安値)を始点から端の手前まで見る", c_k31_over, b_k31_over, "K31 の波の直し(BD の step_gb_k31)"),
 ("D50", "始点と端の間に、端より 3 pips より先の値段が無い", "同じ", c_k31_over, b_k31_over, "K31 の波の直し(BD の step_gb_k31)"),
 ("D50", "K31○ は、入る値段が帯の中か、帯に触れて返した", "GB の K31 の帯と 15 分足 24 本", c_d50_31, b_d50a, "K31 を直す"),
 ("D50", "K29○ は K31 も ○(今の値段の近く)", "K29 と K31", c_d50_29, b_d50b, "K29 を直す"),
 ("D61", "45 項目に空の答えが無い", "45 項目の列", c_d61_empty, b_d61e, "空の行を埋める列"),
 ("D61", "K47 の 8 項目の記録がそろう(欠けた行 0)。K47 は 8 項目を記録する決まりなので、そろえば必ず ○。× は記録が欠けた時だけ=片方しか出ない理由", "K47 の記録の列", c_d61_k47, b_d61k47, "欠けた記録を埋める"),
 ("D61", "K48・K50 に ○ と × の両方がある(K47 は別の行)", "45 項目の列", c_d61_one, b_d61o, "項目の作り直しか、片方しか出ない理由"),
 ("D61", "K56 が入る値段・損切り・利確の 2 倍と合う", "step_dw7_main の値段と K56", c_d61_k56, b_d61k, "K56 を入る値段で付け直す"),
 ("D61", "つないだ表の値が、直した列(材料)と同じ", "45 項目を TABLE_SOURCES の元の表と比べる", c_d61_mat, b_d61m, "つなぎ直し"),
 ("D64", "15 項目に ○ と × の両方がある(K13 は理由あり)", "45 項目の列", c_d64, b_d64, "片方だけの理由"),
 ("D64", "要求の要素ごとの列に値がある", "今の表から数えた step_fx_d64.csv", c_d64_el, b_d64e, "列を作る"),
 ("D64", "要素ごとに ○ と × の両方(分類の列は値が 2 種以上)。無ければ理由", "step_fx_d64.csv の両方あるか・片方の理由", c_d64_two, b_d64two, "片方の理由"),
 ("D64", "要素の値が主の行で欠けていない", "step_fx_d64.csv の欠けた行", c_d64_rows, b_d64rows, "古い記録しか無い要素の欠け"),
 ("D65", "決まり 1・4・14・25・30・34 の要素ごとに、形か列がある", "step_fx_d65.csv(数えた後に並べる道具と入る前の列)", c_d65, b_d65, "表の「無い物」の行"),
 ("D71", "K43 の答えと理由の深さが、文だけから書いた作り方と全行同じ", "step_fr8_cols.text_only", c_d71, b_d71, "つなぎ直す(K43 の出どころと言葉の表)"),
 ("D71", "同じ(深さだけ壊す試し)", "step_fr8_cols.text_only", c_d71, b_d71d, "言葉の表を作り直す"),
 ("D70", "首の線の場面は K33・K34・K38・K39 が同じ型の点を見る", "FS の理由の文の見る型", c_d70_same, b_d70s, "4 項目の型をそろえる"),
 ("D70", "首の線の場面の型が首の型と同じ。違う行は文に「決め 53」", "場面の線の名前と FS の K38_理由・K38_決め", c_d70_type, b_d70t, "首の行の漏れを足す"),
]

# ---------------- 絵の記録(設計者が書いた表だけを読む。絵が描き替わっていない事は PIC_SEEN の指紋で見る) ----------------
def looks():
    PS = importlib.util.spec_from_file_location("ps", ROOT / "scripts/pic_seen.py"); P = importlib.util.module_from_spec(PS); PS.loader.exec_module(P)
    seen_ = P.load(); t = rd("DEFECT_LOOK_BY_DESIGNER.csv")
    t["今の絵"] = [(ROOT / r.picture).exists() and P.sha(ROOT / r.picture) in seen_.get(r.picture, ()) for r in t.itertuples()]
    return t
def drawn():
    """step_fx の絵の記録: (絵, 場面, 項目) -> 絵に見せた答え、絵 -> 場面の並び(上から)。"""
    p = rd("step_fx_pic_scenes.csv"); shown = {(r.絵, r.id, r.項目): r.見せた答え for r in p.itertuples()}
    return shown, {k: list(dict.fromkeys(g.id)) for k, g in p.groupby("絵", sort=False)}
def scenes(text, pic, order):
    """DEFECT_LOOK の場面の書き方 -> 場面の番号。「4 場面」「2 場面(1 段目・3 段目)」は絵の記録から出す。出せなければ None(照らせない)。"""
    m = re.match(r"\s*(\d+)\s*場面", text)
    if not m: return text.split()
    ids = order.get(pic, []); rows = [int(n) - 1 for n in re.findall(r"(\d+)\s*段目", text)]
    got = [ids[k] for k in rows if k < len(ids)] if rows else ids
    return got if len(got) == int(m[1]) else None
def judge(x, t):
    """絵の例の 1 場面ずつを今の答えと照らす。項目が 2 つの行は、絵の記録がその場面に付けた項目だけで照らし、記録が無ければ 2 つとも合う時だけ数える。"""
    shown, order = drawn(); R = []
    for r in t[t.defect.isin(PIC)].itertuples():
        items = r.item.split()
        for col, want in (("scenes_ok", OK), ("scenes_ng", NG)):
            ids = scenes(getattr(r, col), r.picture, order)
            if ids is None: R.append((r.defect, r.picture, want, getattr(r, col), "", "", False, "照らせない(場面の番号が出せない)", r.match, r.今の絵)); continue
            for i in ids:
                mine = [k for k in items if (r.picture, i, k) in shown] or items
                cur = {k: x[k].get(i, "") for k in items}; saw = {k: shown[r.picture, i, k] for k in mine if (r.picture, i, k) in shown}
                if any(cur[k] != v for k, v in saw.items()): why = "絵の答えと今の答えが違う"
                elif all(cur[k] == want for k in mine): why = ""
                elif any(cur[k] == want for k in mine): why = "項目で答えが割れる(どちらの例か記録に無い)"
                else: why = "今の答えが違う"
                R.append((r.defect, r.picture, want, i, " ".join(f"{k}={cur[k]}" for k in items), " ".join(f"{k}={v}" for k, v in saw.items()), not why, why, r.match, r.今の絵))
    return pd.DataFrame(R, columns=["不具合", "絵", "絵の側", "場面", "今の答え", "絵に見せた答え", "今の答えが合う", "合わない理由", "match", "絵が今のまま"])
def tally(j):
    q = j[(j.match == "yes") & j.絵が今のまま & j.今の答えが合う]
    return [len(set(zip(q.絵[q.絵の側 == w], q.場面[q.絵の側 == w]))) for w in (OK, NG)]
# 要る ○・× の場面の数。D45・D50・D70 は done_when の数。ほかは done_when に数が無いので設計の仮(D03 は固定 12 枚の代わりに 2+2)
PIC = {"D03": (2, 2), "D14": (1, 1), "D21": (1, 1), "D35": (4, 0), "D36": (0, 1), "D39": (1, 1), "D45": (6, 0), "D48": (1, 1), "D50": (6, 6), "D70": (3, 3)}
ASK = [("D03", "K14 を判定する足", "決め 27: 場面の足のまま。5 分足で見た答えは比べる列"), ("D35", "帯から遠い足の ○ の決め方", "今のまま ○。距離の列で比べる"),
       ("D39", "始点の範囲", "今の 250 本。広げた時の答えは比べる列(BD が足す)"), ("D48", "X3530(同じ帯で足が違う)", "足の違いの理由の文があるので今のまま"), ("D70", "首の型と違う型を見る行", "決め 53 を優先。4 項目が同じ型なら ○。文に「決め 53」")]
def run(mode):
    x = context(mode); heavy(x); rows = []; tried = 0
    for d, cond, how, f, brk, need in CHECKS:
        bad, n = f(x); SKIP.clear(); SKIP.update(bad); y = dict(x); brk(y); bad2, _ = f(y)
        assert set(bad2) - set(bad) if d != "D61" or f is not c_d61_one else bad2, ("試しが × にならない", d, cond); tried += 1
        rows.append((d, cond, "機械: " + how, OK if not bad else NG, f"{len(bad)}/{n}", " ".join(map(str, bad[:3])), "" if not bad else need))
    LK = looks(); J = judge(x, LK); J.to_csv(T / "step_fx_look_check.csv", index=False)
    # わざと答えを 1 つ逆にする: 数えていた場面が数から落ちる
    r = J[(J.match == "yes") & J.絵が今のまま & J.今の答えが合う].iloc[0]; k = next(a.split("=")[0] for a in r.今の答え.split() if a.endswith("=" + r.絵の側))
    y = dict(x); put(y, k, r.場面, NG if r.絵の側 == OK else OK); z = judge(y, LK)
    assert sum(tally(J[J.不具合 == r.不具合])) - 1 == sum(tally(z[z.不具合 == r.不具合])), ("答えを逆にしても数が減らない", r.不具合, r.場面)
    print("絵の照らし: 答えを逆にして落ちた", r.不具合, r.場面, k, "| 合わない場面", int((~J.今の答えが合う).sum()), "/", len(J))
    for d, (no, nn) in PIC.items():
        q = LK[LK.defect == d]; o, g = tally(J[J.不具合 == d]); good = o >= no and g >= nn
        notes = [f"{Path(r.picture).name}={r.match}" for r in q.itertuples() if r.match != "yes"] + [f"{Path(r.picture).name}=見た後に描き替え/未読" for r in q[~q.今の絵].itertuples()]
        bad = J[(J.不具合 == d) & ~J.今の答えが合う]
        if len(bad): notes.append("今の答えと違う " + " ".join(f"{a}({b})" for a, b in zip(bad.場面, bad.今の答え)))
        rows.append((d, f"絵: 設計者が yes と書いた ○ {no}・× {nn} 場面以上", "DEFECT_LOOK_BY_DESIGNER.csv と PIC_SEEN の指紋", OK if good else NG, f"○{o}/{no} ×{g}/{nn}", " ".join(notes), "" if good else "この数の絵の行"))
    N, info = L("fxd15", "step_fx_d15.py").run(x)          # D15 は全部の LOOK の表から(指紋・見た時の答え = 今の答え)
    for r in N.to_dict("records"):
        rows.append(("D15", r["項目"], "絵: step_fx_d15(LOOK の表の全部)", OK if not r["足りない計"] else NG, f"○{r['見た○']} ×{r['見た×']}", "",
                     f"○ {r['足りない○']}・× {r['足りない×']} 足りない" if r["足りない計"] else ""))
    print("見直し: 場面", info["見直しの場面"], "絵", info["見直しの絵"], f"(tables/step_fx_recheck_{mode}.csv) 見た時の答えが分からない", info["見た時の答えが分からない場面"])
    rc = rd(f"step_fx_recheck_{mode}.csv")
    for r in rc.itertuples(): print("  見直しが要る絵", r.id, r.項目, Path(r.絵).name, r.見た時の答え, "→", r.今の答え) if r.Index < 20 else None
    x["D64見た"] = d64_seen(x); bad, n = c_d64_seen(x); SKIP.clear(); SKIP.update(bad); y = dict(x); b_d64seen(y); assert set(c_d64_seen(y)[0]) - set(bad), "D64 の絵の試しが × にならない"
    q = x["D64表"]
    for c, a in (("見た場面", 3), ("見た○", 0), ("見た×", 1), ("見た値の種類", 2)): q[c] = [x["D64見た"][r.項目, r.要素][a] for r in q.itertuples()]
    q.to_csv(T / "step_fx_d64.csv", index=False)
    rows.append(("D64", "要素ごとに、見て合った場面が値の両側にある(項目の単位の絵)", "絵: step_fx_d15 の見た場面と要素の値", OK if not bad else NG, f"{len(bad)}/{n}", " ".join(bad[:3]), "" if not bad else "この要素の値の絵: " + " ".join(bad)))
    rows.append(("D15", "情報: 見た時と今で答えが違う場面(上の数には入れていない)", "step_fx_recheck", "情報", f"{len(rc)}", " ".join(f"{r.id}:{r.項目}:{Path(r.絵).name}" for r in rc.head(3).itertuples()), "" if not len(rc) else "見直しが要る絵(全部は step_fx_recheck の表)"))
    for d, q, ans in ASK: rows.append((d, q, "決め(設計者): " + ans, "決め", "", "", ""))
    m = x["K24"] == OK; away = num(x["K24_away_pips"]); w = num(x["K24_帯pips"])
    thin = m & (away <= 1.5 * w + 0.05)
    rows.append(("D45", "情報: 離れた幅が帯の幅の 1.5 倍以下の K24○(答えは変えない)", "K24_away_pips と帯の幅(1 倍より大きいのは決まり)", "情報", f"{int(thin.sum())}/{int(m.sum())}", " ".join(m.index[thin][:3]), f"帯の幅が出ない行 {int((m & w.isna()).sum())}"))
    o = x["K31_超え"]; tiny = o[(o > 0.001) & (o <= 0.03 + 1e-9)]
    rows.append(("D39", "情報: 端より 3 pips 以内だけ先の値段がある行(決めとして残す)", "同じ", "情報", str(len(tiny)), " ".join(tiny.index), ""))
    X = pd.DataFrame(rows, columns=["不具合", "条件", "調べ方", "結果", "行の数", "例", "足りない物"]).sort_values("不具合", kind="stable")
    X.to_csv(T / "step_fx_defects.csv", index=False)
    print(mode, "機械の条件", len(CHECKS), "試しで×になった", tried)
    for r in X[X.不具合 != "D15"].itertuples():
        if r.結果 == "決め": continue
        print(r.不具合, r.結果, r.行の数, r.条件[:40], "|", str(r.例)[:60] if r.結果 == NG else "")
    q = X[(X.不具合 == "D15") & (X.結果 == NG) & X.条件.str.match("K")]; print("D15 足りない", len(q), "/45", " ".join(f"{r.条件}({r.足りない物})" for r in q.itertuples()))

if __name__ == "__main__":
    run({"--plan": "plan", "--check": "check"}[sys.argv[1]])
