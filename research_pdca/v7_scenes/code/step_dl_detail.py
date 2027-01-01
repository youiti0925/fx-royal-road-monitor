"""実験。観測専用 / READY通知不可 / 売買未使用。手順DL: 45項目の内訳を、もうある表から読んでつなぐだけ(足から作り直さない)。勝ち負けは読まない・計算しない。
python -B code/step_dl_detail.py  -> tables/step_dl_detail.csv.gz・tables/step_dl_check.csv・tables/step_dl_k38_cover.csv・notes/step_dl.md
内訳は主の答えと同じ表・同じ入る時刻の物だけ。組み直した ○× が主と違っても合わせない(数と例を出すだけ)。"""
import ast, gzip, re
from pathlib import Path
import pandas as pd

H = Path(__file__).resolve().parents[1]; T = H / "tables"
OK, NG, NA, UNK, WAIT = "○", "×", "対象外", "分からない", "まだ"
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
X = rd("step_ck_items.csv.gz"); assert X.id.is_unique
R = rd("step_ck_reasons.csv.gz"); TXT = {(i, k): (a, n) for i, k, a, n in zip(R.id, R["item"], R.answer, R.numbers)}
stale_reason = [(i, k) for (i, k), (a, _) in TXT.items() if k in X.columns and a != X.set_index("id").at[i, k]] if False else []
Xi = X.set_index("id")
long = Xi[[k for k in Xi.columns if re.fullmatch(r"K\d\d", k)]].stack()
assert all(TXT[(i, k)][0] == v for (i, k), v in long.items()), "step_ck_reasons と step_ck_items の版が違う(まとめの途中)"
B = rd("step_bn_items2.csv.gz").set_index("id"); TT = rd("step_cl_items_tri.csv.gz").set_index("id")
K13 = rd("step_cz_k13.csv.gz").set_index("id")
K23 = pd.concat([rd("step_cz_k23.csv.gz"), rd("step_cz_k23_add.csv.gz")]).set_index("id")
DC = rd("step_dc_cols.csv.gz").set_index("id"); DC2 = rd("step_dc2_cols.csv.gz").set_index("id")
if (T / "step_dc3_cols.csv.gz").exists():
    d3 = rd("step_dc3_cols.csv.gz").set_index("id")
    if "K30_n" in d3: DC2 = pd.concat([DC2[DC2.K30_n != ""], d3[(d3.K30_n != "") & ~d3.index.isin(DC2.index[DC2.K30_n != ""])], DC2[(DC2.K30_n == "") & ~DC2.index.isin(d3.index[d3.K30_n != ""])]]).fillna("")
CM = rd("step_cm_trades.csv.gz").set_index("id")
EIGHT = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")
AXES = ("ダウ", "線", "平均線", "オシレーター", "値動き")
TF6 = ("W", "D", "H4", "H1", "M15", "M5")

def pick(m, s, d=""):
    g = re.search(m, s); return g[1] if g else d

out = []; rec = {}                                   # rec[item] = [(id, 主, 組み直し or None, 内訳の文)]
def check(k, i, main, got, why=""): rec.setdefault(k, []).append((i, main, got, why))
for x in X.to_dict("records"):
    i = x["id"]; tri = x["形"] == "c"; sg = None; o = {"id": i, "形": x["形"], "数える組": x["数える組"], "CY": x["CY"], "入る時刻_utc": x["入る時刻_utc"]}
    tri_same = tri and i in B.index and B.at[i, "time_utc"][:16] == x["入る時刻_utc"][:16]
    why = (lambda k: B.at[i, k + "_why"] if tri_same and k + "_why" in B.columns else "") if tri else (lambda k: TXT[(i, k)][1])
    num = lambda k: TXT[(i, k)][1]
    o["内訳の元"] = ("step_bn_items2・step_cl_items_tri" if tri_same else "三角で入る時刻が違う(内訳なし)") if tri else "step_ck_reasons"
    side = B.at[i, "side"] if tri_same else CM.at[i, "向き"] if i in CM.index else ""
    # K01
    s = why("K01"); parts = re.split(r" / (?=中銀の姿勢:|通貨の強さ:|リスクの向き:)", s[s.find("金利:"):].split("。集めていない: ")[0]) if "金利:" in s else []
    if len(parts) == 4:
        v = ["合う" if "入る向きに味方" in p else "逆" if "入る向きに逆" in p else UNK for p in parts]
        o.update(zip(("K01_金利", "K01_中銀", "K01_通貨の強さ", "K01_リスク"), v)); g, b = v.count("合う"), v.count("逆")
        check("K01", i, x["K01"], UNK if g + b == 0 else OK if g > b else NG, f"合う{g} 逆{b}")
    else: check("K01", i, x["K01"], None)
    o["K05_円の組"] = "True"
    # K06
    st = pick(r"1時間足の急な向き=(急落|急騰|なし)", why("K06")) or pick(r"K06_state=(急落|急騰|なし)", why("K06"))
    if st and side:
        o["K06_急な向き"] = st; o["K06_通常の判定が無効"] = str(st == "急落")
        check("K06", i, x["K06"], NG if st == "急落" and side == "買い" else OK, f"{st}・{side}")
    else: check("K06", i, x["K06"], None)
    # K07
    g = re.search(r"週(\S+) 日(\S+) 4時間(\S+) 1時間([^\s。)]+)", why("K07"))
    if g: o.update(zip(("K07_週", "K07_日", "K07_4時間", "K07_1時間"), g.groups())); check("K07", i, x["K07"], OK, g[0])
    else: check("K07", i, x["K07"], None)
    # K09
    s = why("K09")
    if s.startswith("届いた線:"):
        body = s.split(":", 1)[1].strip(); got = [] if body.startswith("無し") else re.findall(r"([^、]+?) (\d+\.\d+)", body)
        o["K09_届いた数"] = str(len(got)); o["K09_名前"] = "|".join(n for n, _ in got); o["K09_値段"] = "|".join(v for _, v in got)
        o["K09_足"] = "|".join(sorted({f for n, _ in got for f in re.findall(r"日足|4時間足|週足|1時間足", n)}))
        check("K09", i, x["K09"], OK if got else NG, body[:60])
    else: check("K09", i, x["K09"], None)
    # K10
    s = why("K10"); g = re.search(r"先 ([\d.]+)pips\((.+?) ([\d.]+)\)。場面の足のATR×3=([\d.]+)pips", s)
    if g:
        d, a3 = float(g[1]), float(g[4])
        o.update(K10_距離_pips=g[1], K10_壁の種類=g[2], K10_壁の値段=g[3], K10_ATR_pips=f"{a3 / 3:.2f}", K10_距離_ATR=f"{d / (a3 / 3):.2f}" if a3 else "", K10_ATRの足="場面の足(何分足かは表に無い)")
        check("K10", i, x["K10"], NG if d <= a3 + 1e-9 else OK, f"{d}pips / ATR×3={a3}")
    else: check("K10", i, x["K10"], None)
    # K13(step_cz_k13)
    if i in K13.index:
        r = K13.loc[i]
        for f in TF6: o[f"K13_{f}"], o[f"K13_{f}_nearly_same"] = r[f"{f}_shape2"], r[f"{f}_nearly_same"]
        six = pick(r"6つの足の並び: (.+)", "" if tri else why("K13"))
        o["K13_まとめの6語と一致"] = "" if not six else str(six.split("・") == [{"上": "上げ", "下": "下げ", "崩れた": "決まらない"}.get(r[f"{f}_shape"], r[f"{f}_shape"]) for f in TF6])
        check("K13", i, x["K13"], r["K13_new"], "・".join(r[f"{f}_shape2"] for f in TF6))
    else: check("K13", i, x["K13"], None)
    # K14(場面の足だけ)
    s = why("K14"); g = re.search(r"押し安値/戻り高値 ([\d.]*)\(崩れていない=(.)", s) or re.search(r"直近の(?:戻り高値|押し安値) ([\d.]+)", s)
    if g and "崩れていない=" in s:
        o.update(K14_場面の足_値段=g[1], K14_場面の足_崩れていない=g[2]); check("K14", i, x["K14"], g[2], s[:60])
    elif g:
        held = NG if re.search(r"割った|超えた(?!い)", s.split(")", 1)[-1]) and "ていない" not in s else OK
        o.update(K14_場面の足_値段=g[1], K14_場面の足_崩れていない=held); check("K14", i, x["K14"], held, s[:60])
    else: check("K14", i, x["K14"], None)
    # K22
    check("K22", i, x["K22"], None)
    # K23(条件は何個かまで)
    if i in K23.index and not tri:
        r = K23.loc[i]
        o.update(K23_場面の線_値段=r.a_px, K23_場面の線_4条件の数=r.a_n, K23_役割の帯_値段=r.d_px, K23_役割の帯_4条件の数=r.d_n, K23_役割の帯が近い=r.near)
        near = r.near == "True"
        check("K23", i, x["K23"], NA if not r.a_n and not near else OK if r.a_n == "4" or (near and r.d_n == "4") else NG, f"a={r.a_n} d={r.d_n} near={r.near}")
    else: check("K23", i, x["K23"], None)
    # K27(三角だけ文に3つある)
    s = why("K27") if tri else ""; v = [pick(rf"\({n}\)[^=]*=([○×])", s) for n in (1, 2, 3)]
    if all(v): o.update(zip(("K27_ため", "K27_上の足と同じ向き", "K27_損切りがたまる"), v)); check("K27", i, x["K27"], OK if v == [OK] * 3 else NG, " ".join(v))
    else: check("K27", i, x["K27"], None)
    # K30
    if not tri and i in DC2.index and DC2.at[i, "K30_n"] != "":
        r = DC2.loc[i]; o.update(K30_軸の数=r.K30_n, K30_型=r["K30_型"], K30_役割=r["K30_役割"], K30_戻り50=r["K30_戻り50"])
        check("K30", i, x["K30"], OK if int(float(r.K30_n)) >= 2 else NG, f"数{r.K30_n}")
    else:
        if tri and i in TT.index and tri_same: o["K30_軸の数"] = TT.at[i, "k30C_n"]; check("K30", i, x["K30"], OK if TT.at[i, "k30C_n"] and int(float(TT.at[i, "k30C_n"])) >= 2 else NG, f"数{TT.at[i, 'k30C_n']}")
        else: check("K30", i, x["K30"], None)
    # K40
    d = None
    if not tri and why("K40").startswith("{"):
        d = ast.literal_eval(re.sub(r"np\.\w+\(([^()]*)\)", r"\1", why("K40"))); p = "K40_harami_"
        o.update(K40_足の時刻=d.get(p + "candle_t", ""), K40_足の種類=d.get(p + "candle_name", ""), K40_足の分足=d.get(p + "candle_tf", ""), K40_帯の種類=d.get(p + "zone_kind", ""), K40_帯_下=str(d.get(p + "zone_lo", "")), K40_帯_上=str(d.get(p + "zone_hi", "")))
        check("K40", i, x["K40"], OK if d.get(p + "candle_t") else NG, d.get(p + "candle_name", ""))
    elif tri_same and i in TT.index:
        r = TT.loc[i]; o.update(K40_足の時刻=r.K40_candle_t, K40_足の種類=r.K40_candle_name, K40_足の分足=r.K40_candle_tf, K40_帯の種類=r.K40_zone_kind, K40_帯_下=r.K40_zone_lo, K40_帯_上=r.K40_zone_hi)
        check("K40", i, x["K40"], OK if r.K40_candle_t else NG, r.K40_candle_name)
    else: check("K40", i, x["K40"], None)
    # K42(三角だけ何ATRかがある)
    s = why("K42") if tri else ""; g = re.search(r"実体([\d.]+)ATR", s)
    if g: o.update(K42_実体_ATR=g[1], K42_ATR2以上=str(float(g[1]) >= 2)); check("K42", i, x["K42"], OK if float(g[1]) >= 1 else NG, s[:80])
    else: check("K42", i, x["K42"], None)
    # K43
    g = re.search(r"戻って返した=([^、]+)、深さ=(\S+)", why("K43")) if not tri else None
    if g:
        o.update(K43_戻りの回数が1か2=g[1], K43_深さが範囲内=g[2]); v = (g[1], g[2])
        check("K43", i, x["K43"], NG if NG in v else OK if v == (OK, OK) else UNK, g[0])
    elif tri_same:
        o["K43_入り方"] = B.at[i, "entry_strategy"]; check("K43", i, x["K43"], NA if B.at[i, "entry_strategy"] == "breakout" else None, "entry_strategy=" + B.at[i, "entry_strategy"])
    else: check("K43", i, x["K43"], None)
    # K45
    s = why("K45"); st = pick(r"状態=([^\s]+)", s); v = pick(r"指標は(味方|逆|決まらない)", s)
    if st and v:
        o.update(K45_相場の状態=st, K45_指標の答え=v, K45_RSI=pick(r"RSI([\d.]+)", s.split("→")[-1]), K45_MACD=pick(r"MACD([+\-\d.]+)/", s), K45_シグナル=pick(r"シグナル([+\-\d.]+)/", s), K45_ヒスト=pick(r"ヒスト([+\-\d.]+)", s), K45_BB=pick(r"BB=(\S+)", s))
        check("K45", i, x["K45"], WAIT if st == "スクイーズ" else {"味方": OK, "逆": NG, "決まらない": UNK}[v], f"状態={st} 指標={v}")
    else: check("K45", i, x["K45"], None)
    # K49・K50(まとめの理由の文。三角にもある)
    s = num("K49"); g = {a: pick(rf"{a}(○|×|分からない)", s) for a in AXES}
    if all(g.values()):
        n = list(g.values()).count(OK); u = list(g.values()).count(UNK)
        h = re.search(r"○は(\d)(?:〜(\d))?個", s); hi = int(h[2] or h[1])
        assert int(h[1]) == n, (i, s)
        o.update({f"K49_{a}": v for a, v in g.items()}); o.update(K49_軸の数=str(n), K49_軸の数_多い場合=str(hi), K49_区分="5(本命)" if n == 5 else "3〜4(候補)" if n >= 3 else "2以下" if hi <= 2 else "分からないがあり決まらない")
        check("K49", i, x["K49"], OK if n >= 3 else NG if hi <= 2 else UNK, f"○{n} 多い場合{hi}")
    else: check("K49", i, x["K49"], None)
    s = num("K50"); q = dict(re.findall(r"(?<![\d.])([1-6])(○|×|分からない|まだ)", s.split("。")[0]))
    if len(q) == 6:
        o.update({f"K50_問{n}": q[n] for n in "123456"}); w = [q[n] for n in "12356"]
        check("K50", i, x["K50"], NG if NG in w else OK if all(a == OK for a in w) else UNK, " ".join(w))
    else: check("K50", i, x["K50"], None)
    # K47: 数は理由の文。8項目は同じ入る時刻の表で、数が文と同じ行だけ
    g = re.search(r"○(\d+) ×(\d+) 分からない(\d+)", num("K47"))
    if g:
        o.update(K47_味方の数=g[1], K47_逆の数=g[2], K47_分からない数=g[3])
        src = None
        if tri: src = TT.loc[i] if tri_same and i in TT.index else None
        elif i in CM.index and CM.at[i, "K47_50の時刻"][:16] == x["入る時刻_utc"][:16]: src = CM.loc[i]
        vals = [src[f"K47_{e}"] for e in EIGHT] if src is not None else []
        if vals and (vals.count(OK), vals.count(NG), vals.count(UNK)) == tuple(map(int, g.groups())):
            o.update({f"K47_{e}": v for e, v in zip(EIGHT, vals)}); o["K47_8項目の元"] = "step_cl_items_tri" if tri else "step_cm_trades"
        else: o["K47_8項目の元"] = "同じ時刻の8項目が無い" if not vals else "数がまとめと違うので入れない"
        check("K47", i, x["K47"], OK if sum(map(int, g.groups())) == 8 else NG, g[0])
    else: check("K47", i, x["K47"], None)
    # K52
    if i in DC.index:
        r = DC.loc[i]; o.update(K52_損切りが決まった時刻=r["損切りの山谷が確定した時刻"], K52_利確が決まった時刻=r["利確の壁が確定した時刻"]); check("K52", i, x["K52"], r.K52_fix, r.K52_理由[:60])
    else: check("K52", i, x["K52"], None)
    # K53
    s = why("K53"); e, stop, tp = (float(x[c]) if x[c] else None for c in ("入る値段", "損切り", "利確"))
    g = re.search(r"今の線 ([\d.]+) の外へ (-?[\d.]+)pips\(斜めの線は 5分足ATR×0.5=([\d.]+)pips", s); n = re.search(r"直近の5分足の山谷 ([\d.]+) の外に損切り ([\d.]+)", s)
    kind = CM.at[i, "線の種類"] if i in CM.index else ""
    if n:
        o.update(K53_根拠の構造="二つの山・底の首で入る形の直近の5分足の山谷", K53_構造の値段=n[1])
        check("K53", i, x["K53"], OK if side and (1 if side == "買い" else -1) * (float(n[1]) - float(n[2])) > 1e-9 else NG if side else None, s[:80])
    elif g:
        o.update(K53_根拠の構造="今の線(線の種類 " + (kind or "不明") + ")", K53_構造の値段=g[1], K53_外へ_pips=g[2])
        p, a = float(g[2]), float(g[3])
        got = (OK if p >= a - .05 else NG) if kind.startswith("斜めの線") else (OK if p > 0 else NG) if kind.startswith("水平の線") else None
        check("K53", i, x["K53"], got, f"種類{kind} 外へ{p} 基準{a}")
    else: check("K53", i, x["K53"], None)
    # K56
    if None not in (e, stop, tp) and abs(e - stop) > 1e-9:
        m = abs(tp - e) / abs(e - stop); o["K56_何倍"] = f"{m:.2f}"; check("K56", i, x["K56"], OK if m >= 2 - 1e-6 else NG, f"{m:.3f}倍")
    else: check("K56", i, x["K56"], None)
    # K57
    if i in DC.index:
        r = DC.loc[i]; o.update(K57_利確の壁の種類=r["利確の壁の種類"], K57_値幅測定の値段=r["値幅測定の値段"], K57_値幅の作り方=r["値幅の作り方"], K57_利確と値幅測定=r["利確と値幅測定"])
        check("K57", i, x["K57"], OK if any(k != "1時間足の小さい山谷" for k in r["利確の壁の種類"].split("・")) else NG, r["利確の壁の種類"])
    else: check("K57", i, x["K57"], None)
    out.append(o)

O = pd.DataFrame(out).fillna(""); assert len(O) == len(X)
head = "# 実験。観測専用 / 売買未使用。手順DL。45項目の内訳(もうある表をつないだだけ)。空=同じ時刻の内訳が無い。勝ち負けは読んでいない。\n"
(T / "step_dl_detail.csv.gz").write_bytes(gzip.compress((head + O.to_csv(index=False)).encode(), mtime=0))
main = set(X[(X["数える組"] == "主") & (X.CY != "落ちた")].id); assert len(main) == 1729
S = []
for k in sorted(rec):
    m = [r for r in rec[k] if r[0] in main]; have = [r for r in m if r[2] is not None]; bad = [r for r in have if r[1] != r[2]]
    S.append(dict(item=k, 主の行=len(m), 内訳あり=len(have), 内訳なし=len(m) - len(have), 違い=len(bad), 全行の違い=sum(r[2] is not None and r[1] != r[2] for r in rec[k]),
                  違いの組="; ".join(f"{a}→{b}:{n}" for (a, b), n in pd.Series([(r[1], r[2]) for r in bad]).value_counts().items()) if bad else "",
                  例=" / ".join(f"{r[0]} 主{r[1]} 組み直し{r[2]} [{r[3]}]" for r in bad[:3])))
S = pd.DataFrame(S); S.to_csv(T / "step_dl_check.csv", index=False)

# ---- K38 の一覧 ----
names = {}
for i in main:
    if Xi.at[i, "形"] == "c": v = [TT.at[i, "K38_name"]] if i in TT.index else []
    else: v = list(re.findall(r"首の型=([^、]+)、線の型=(\S+)", TXT[(i, "K38")][1])[0])
    names[i] = [a.split("(")[0] for a in v]
def count(keys):
    hit = [i for i in main if any(any(k in a for k in keys) for a in names[i])]
    return len(hit), sum(Xi.at[i, "K38"] == OK for i in hit)
neckc = "v7_reading/code/read.py:528 necks"; slant = "v7_reading/code/read.py:513・v6/code/v6h.py:63(2本の斜めの線の組)"
k33n = "数える(首を終値で抜けた時)"; k30n = "数える(首がはっきりした抜け)"
tri33 = "三角の行だけ数える(step_cx2_k33tri)。線の行は数えない"; tri30 = "数える(型の抜け pattern_break、形がはっきりした時)"
K38 = []
for nm, keys, st, code, a33, a30 in (
    ("二つの山・二つの底", ("二つの山", "二つの底"), "見分ける", neckc, k33n, k30n), ("三尊・逆三尊", ("三尊",), "見分ける", neckc, k33n, k30n),
    ("三つの山・三つの底(CORE K33 の triple)", ("三つの山", "三つの底"), "見分けるプログラムはあるが、主の K38 の材料に入っていない(step_db_k38_list は別の表で 159 行)", "code/step_cg_facts.py・step_cg_build.py", k33n, k30n),
    ("上昇・下降フラッグ", ("フラッグ",), "見分ける", slant, "数えない", tri30), ("上昇・下降・対称三角", ("三角",), "見分ける", slant + "・code/step_bl_scan.py", tri33, tri30),
    ("ウェッジ", ("ウェッジ",), "見分ける", slant, "数えない", tri30)):
    n, ok = count(keys); K38.append(dict(型=nm, 状態=st, コード=code, K33の型の軸=a33, K30の型の軸=a30, 主の行で名前が出た数=n, うちK38が丸=ok))
n43 = sum(Xi.at[i, "K43"] == OK for i in main)
for nm in ("抜けて戻る形(break-and-return)", "第2波の入り"):
    K38.append(dict(型=nm, 状態="型の名前としては作っていない(入り方として K43 の列で見る。CORE K43 が retest=second wave)", コード="step_ck_build.py:225(step_bb2/bb3_table.py)",
                    K33の型の軸="数えない", K30の型の軸="数えない", 主の行で名前が出た数=f"K43が丸 {n43}", うちK38が丸=""))
pd.DataFrame(K38).to_csv(T / "step_dl_k38_cover.csv", index=False)

# ---- notes ----
u = X[X.id.isin(main) & (X.K02 == UNK)]
month = u["入る時刻_utc"].str[:7].value_counts().sort_index()
ev = pd.read_csv(H.parent / "funda_data/data/k02_k03_events.csv"); ev = ev[ev.group == "named_in_K02"]
r0 = pd.read_csv(H.parent / "official_remarks/data/remarks.csv"); r1 = pd.read_csv(T / "step_bg2_remarks.csv", comment="#")
rng = lambda s: f"{s.dropna().min()[:10]}〜{s.dropna().max()[:10]}({len(s)}件)"
k47 = O[O.id.isin(main)]["K47_8項目の元"].value_counts().to_dict()
k13m = O[O.id.isin(main)]["K13_まとめの6語と一致"].value_counts().to_dict()
txt = f"""# 手順DL:45 項目の内訳(実験・観測専用。勝ち負けは読んでいない。足から作り直していない)
表:tables/step_dl_detail.csv.gz({len(O)} 行・鍵 id)、組み直しの点検:tables/step_dl_check.csv、型の一覧:tables/step_dl_k38_cover.csv。
元:線の行は step_ck_reasons(まとめと同じ計算)+ step_cz_k13・k23・dc・dc2、三角は step_bn_items2・step_cl_items_tri(入る時刻が同じ行だけ)。まとめを作り直したら `python -B code/step_dl_detail.py`(理由の表と版が違うと止まる)。

## 組み直しと主の違い(主 1,729 行)
| 項目 | 内訳あり | 内訳なし | 違い |
|---|---|---|---|
""" + "".join(f"| {r.item} | {r.内訳あり} | {r.内訳なし} | {r.違い} |\n" for r in S.itertuples()) + "\n違いの例(合わせていない):\n" + "".join(f"- {r.item}({r.違いの組}):{r.例}\n" for r in S.itertuples() if r.違い) + f"""
- K05 は円の組の印だけ(全部 True)。K56 は入る値段・損切り・利確の割り算。
- K47 の 8 項目の元(主):{k47}。数が同じでも中身が同じとは限らない。
- K49 の「分からない」を多い場合に足すかは理由で決まる(checks.py:344)ので、多い場合の数は理由の文の「○は n〜m 個」を使った(軸からの独立な確かめではない)。
- K10 の違いは距離と ATR×3 が同じに見える行(文の数は小数1桁に丸めてある)。
- K09 の違いは、主が○だが文の線が「無し」の行。_k09 は値段の無い当たりを文に出さないので、帯の名前と値段は持ってこられない。
- K13:step_cz_k13 の古い言葉 6 語がまとめの文と一致した行(主の線の行):{k13m}。

## 古い版しか無い物(持ってきていない)・作り直しが要る物
- K14 の 4時間・日(線も三角も):step_bt_k14.py:row の k14_h4_held_fix・k14_d_held_fix(手順CKは計算して保存していない)。古い版は step_cl_items の bi_k14_*。
- K22 の線の種類ごと:step_bi2_table.py:k22(古い版は step_db_join の k22_*_場)。
- K23 の 4 条件それぞれ:step_cz_k23.py:one(B5.count5 の中の 4 つ。保存は何個かだけ)。step_dc_cols の K23_* は利確の壁の4条件で、入る線ではないので使っていない。
- K27 の 3 つの兆し(線の行):step_ck_build.py:_k27 → step_bi_table.py:k27_cols(古い版は step_db_join の k27_*_場)。三角は文にあるので入れた。
- K42 の何 ATR・2 以上(線の行):step_bi_table.py:k42_since の k42_from_break_2atr・k42_max_body_atr。三角は文にあるので入れた。
- K43 の入り方(線の行)・深さの値・回数:step_bb2_table.py:columns(entry_strategy・k43_returns)、step_bb3_table.py:columns(深さ)。古い版は step_cm_trades の entry_strategy_bv。
- K09 の 1 時間足で届いた物:列が無い(step_ck_build.py:_k09 は 4時間足・日足だけ)。三角の K09 の名前は無い。
- K10 の ATR が何分足か:step_ck_build.py:price_stage が保存していない。
- K30 の内訳が無い行(三角の軸ごと、dc2/dc3 に無い線の行):step_dc2_cols.py:main。

## K02 の予定表
- 指標:funda_data/data/k02_k03_events.csv の named_in_K02、{rng(ev.date_local)}。出どころは source の列(各中銀・統計の公式ページ)。
- 要人発言:official_remarks/data/remarks.csv、{rng(r0.date_local)}+ tables/step_bg2_remarks.csv、{rng(r1.date_local)}。出どころは federalreserve.gov・boj.or.jp・mof.go.jp・金融庁(step_bg2_coverage.csv)。FOMC 会見の時刻は step_cx2a_fomc_times.csv。
- 集めていない物:ECB・BOE の発言、地区連銀総裁、議事要旨など(v7_guard/code/d05_06.py の NOT_COVERED、step_bg2_coverage.csv)。
- 主で「分からない」{len(u)} 行(時刻が分からない発言がある日など)の月ごと:""" + "、".join(f"{a} {b}" for a, b in month.items()) + "\n"
(H / "notes/step_dl.md").write_text(txt, encoding="utf-8")
print(S[["item", "内訳あり", "内訳なし", "違い", "違いの組"]].to_string(index=False)); print(k47, k13m, len(u)); print(pd.DataFrame(K38)[["型", "主の行で名前が出た数", "うちK38が丸"]].to_string(index=False))
