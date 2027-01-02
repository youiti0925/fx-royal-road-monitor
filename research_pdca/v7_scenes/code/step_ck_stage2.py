"""実験。観測専用 / 売買未使用。手順CK: ほかの項目に頼る項目を、つないだ後の列と事実の列だけから作る(足は読まない)。
式は v7_checks/code/checks.py の関数を呼ぶ(bm2・bm3 の差し替え、K48 は K48_fix の決まり)。勝ち負けは読まない。"""
import re
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
_sp = importlib.util.spec_from_file_location("cks2_checks", Path(__file__).resolve().parents[2] / "v7_checks/code/checks.py")
C = importlib.util.module_from_spec(_sp); sys.modules["cks2_checks"] = C; _sp.loader.exec_module(C)
OK, NG, UNK, WAIT, A = C.OK, C.NG, C.UNK, C.WAIT, C.A


def need(r, *keys):
    miss = [k for k in keys if r.get(k, "") == ""]
    if miss: raise ValueError("材料が空: " + "・".join(miss))


def eight(r):
    """K47 の中の8項目。r = 1行(つないだ項目の列と事実の列)。"""
    need(r, "K01", "K08", "K33", "K36", "K40", "K42", "K45", "損切りの位置", "ダウ", "K15", "三角の線", "逆の型", "逆向きの足",
         "K47_上の逆", "K01_味方の数", "K01_逆の数")                 # 後の3列は step_k47_facts。無ければ止まる
    if r["K47_上の逆"] not in ("有", "無"): raise ValueError("K47_上の逆 が 有・無 でない: " + r["K47_上の逆"])
    friend, foe = int(r["K01_味方の数"]), int(r["K01_逆の数"])
    if r["K08"] == NG and r["K47_上の逆"] == "無": up = A(UNK, "K08は×だが逆向きの上の足が無い(様子見だけ)", C.NEITHER)
    elif r["K08"] == NG: up = A(NG, "K08=×")
    elif r["K08"] == OK: need(r, "上の同じ向き"); up = A(OK, "K08=○で同じ向き") if r["上の同じ向き"] == OK else A(UNK, "K08は○だが同じ向きの上の足が無い", C.NEITHER)
    else: up = A(UNK, f"K08={r['K08']}", C.NOMAT)
    if True:                                            # 三角も線の場面と同じ決まり(自分の線は数えない)
        need(r, "届いた線")
        if r["届いた線"] == OK or r["K36"] == OK: sr = A(OK, "届いた線か役割が変わった線(K36)")
        else:
            need(r, "線なしの答え"); w = r["線なしの答え"]
            sr = A(NG, "上の足の線に届いたが終値で抜けた") if w == NG else A(UNK, "戻りの先が無く、線に届いたか見られない" if "材料" in w else "どの支え・抵抗にも届いていない", C.NOMAT if "材料" in w else C.NEITHER)
    against = "" if r["逆向きの足"] in ("無し", UNK) else r["逆向きの足"]
    k42_why = "(実体より長い)" if against else ""
    型 = C.item_pattern(r["K33"], "逆の型" if r["逆の型"] == OK else "", "")        # 型の味方は K33 だけ(TWO_RULES 23)。「型の抜け」の列は記録
    型["why"] = 型["why"].replace("、型の抜け(M162)=", "")
    足 = C.item_candle(r["K40"], r["K42"], k42_why)
    if r["逆の型"] == UNK and 型["a"] == OK: 型 = A(UNK, "逆の型があるか計算できない: " + r.get("逆の材料の理由", r.get("逆の型_理由", "")), C.NOMAT)
    if r["逆向きの足"] == UNK: 足 = A(UNK, "逆向きの足があるか計算できない: " + r.get("逆の材料の理由", r.get("逆の型_理由", "")), C.NOMAT)
    return {"上の足の向き": up, "ダウの形": A(r["K15"] if r["K15"] in (OK, NG) else UNK, f"ダウの向き(K15)={r['K15']}", C.NEITHER), "支え・抵抗": sr,
            "型": 型, "ローソク足": 足,
            "指標": A(r["K45"], "指標(K45)", C.NEITHER) if r["K45"] in (OK, NG, UNK) else A(UNK, "指標は待ち(スクイーズ)", C.PENDING), "ファンダ": A(OK if friend > foe else NG, f"金利差・中銀: 味方{friend}・逆{foe}") if friend != foe else A(UNK, f"金利差・中銀: 味方と逆が同じ数({friend})", C.NEITHER), "損切りの位置": A(r["損切りの位置"], "損切りと利確の位置", C.NOMAT)}


def facts_text(r):
    """型の抜けと逆の材料の事実(step_ck_facts の文)。K47〜K50 の理由の後ろに付ける。"""
    a = r.get("型の抜けの理由", ""); b = r.get("逆の材料の理由", "")
    if not b and r.get("逆の型_理由"): b = f"逆の型={r['逆の型']}({r['逆の型_理由']})、逆向きの足={r.get('逆向きの足', '')}"
    return (f"。型の抜け: {a}" if a else "") + (f"。逆の材料: {b}" if b else "")


# K47 の 8 項目を主の表の 8 列に出す(空は無し)
K47_COLS = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")


def _col(name):
    def f(r):
        x = eight(r)[name]
        a = x["a"] if x["a"] in (OK, NG) else UNK
        return a, x["why"]
    return f


k47c0, k47c1, k47c2, k47c3, k47c4, k47c5, k47c6, k47c7 = (_col(n) for n in K47_COLS)


def losspos(r):
    """損切りの位置 = つないだ K53 が○ かつ 主の表の 2倍以上が○。K47・K48・K50 はこの後で作る。"""
    need(r, "K53", "2倍以上", "入る値段", "損切り", "利確", "倍率")
    a = OK if r["K53"] == OK and r["2倍以上"] == OK else NG
    return a, f"損切りの置き方={r['K53']}、2倍以上={r['2倍以上']}(入る {r['入る値段']} 損切り {r['損切り']} 利確 {r['利確']} = {r['倍率']}倍)"


def axes3(r):  # K37
    """3つの根拠の軸(step_dp_axes の決まり: 軸○ = その項目が○ で、根拠が入る値段から1時間足ATR1本以内。K30=2個以上、K29=3個とも)。
    距離はつなぎの列(戻りの帯は K31 を決めた表の帯、型は step_fb2 の ax_pat_fb2=M162 まで入れた近さ、役割の線は step_ea_axes)。"""
    need(r, "K31", "K33", "K36", "軸_ATRpips", "軸_型の近さ")
    atr = float(r["軸_ATRpips"])
    def near(item, col, must):
        if r[item] != OK: return NG
        d = r.get(col, "")
        if d == "":
            if must: raise ValueError(f"{item}=○ なのに {col} が無い")
            return NG
        return OK if float(d) <= atr + 1e-9 else NG
    return (near("K31", "軸_戻り距離pips", False),           # 空 = 帯が出せない(step_dp_axes も × にする)
            OK if r["K33"] == OK and r["軸_型の近さ"] == OK else NG,
            near("K36", "軸_役割の線距離pips", True))


def _axis_why(r):
    f, p, l = axes3(r); n = (f, p, l).count(OK)
    return n, f"軸{n}/3(戻りの帯{f}・型{p}・役割の線{l}。項目○で入る値段から1時間足ATR {r['軸_ATRpips']}pips以内)"


def ax_fib(r): return axes3(r)[0], _axis_why(r)[1]


def ax_pat(r): return axes3(r)[1], _axis_why(r)[1]


def ax_flip(r): return axes3(r)[2], _axis_why(r)[1]


def axis_n(r):  # K51 K30
    n, w = _axis_why(r); return str(n), w


def item_n(r):
    need(r, "K31", "K33", "K36"); return str([r["K31"], r["K33"], r["K36"]].count(OK)), "K31・K33・K36 の○の数"


def k29(r):
    n, w = _axis_why(r); return (OK if n == 3 else NG), w


def k30(r):
    n, w = _axis_why(r); return (OK if n >= 2 else NG), w


def todoke(r):
    """届いた線 = つないだ K09_main の届いた物に線があるか(戻りの帯は線に数えない)。三角の行で名前が無く ○× が決まらない時は作らない。"""
    need(r, "K09", "三角の線")                    # 届いた物は空でもよい(何にも届いていない)
    names = [x for x in r["K09_main_届いた物"].split("、") if "の線" in x]
    if names: return OK, "届いた線: " + "、".join(names)
    if r["K09"] == NG or r["三角の線"] != OK or r["K09_main_届いた物"]: return NG, f"届いた線: 無し(K09={r['K09']} 届いた物={r['K09_main_届いた物'] or '無し'})"
    raise ValueError("三角の行で K09=○ なのに、届いた線の名前が step_fa2_cols の K09_main_届いた物 に無い")


def gyaku(r):
    """入る向きと逆の型の抜け。K33_fb2 と同じ読みの列(step_fb2_cols の K33_逆向きの型の抜け)が要る。無ければ作らない。"""
    if r.get("K33_逆向き") not in (OK, NG, "まだ"): raise ValueError("step_fb7_gyaku に K33_逆向きの型の抜け(○×まだ)が無い")
    return r["K33_逆向き"], r.get("K33_逆向き_理由", "")


def nashi(r):
    """届いた線が無い行の 支え・抵抗: 材料(入る時刻の足から。step_ck_facts_all)だけで決める。"""
    need(r, "届いた線")
    if r["届いた線"] == OK: return "", "届いた線があるので使わない"
    for k in ("線を終値で抜けた", "戻りの先"):
        if r.get(k) not in (OK, NG): raise ValueError(f"材料が無い: {k}")
    if r["線を終値で抜けた"] == OK: return NG, "線に届いたが終値で抜けた"
    if r["戻りの先"] == NG: return "分からない(材料が無い)", "戻りの先が無い"
    return UNK, "届いた線が無く、終値で抜けた線も無い"


def sr_with_tri(r):
    """比べる列: 前の形(三角は三角の線だけで ○)。"""
    if r["三角の線"] == OK: return OK, "三角の線"
    return _col("支え・抵抗")(r)


def k47(r):  # K47 K51
    v = eight(r)
    return OK, f"8項目とも記録: " + "".join(f" {a}{sum(x['a'] == a for x in v.values())}" for a in (OK, NG, UNK)) + facts_text(r)


def k48(r):  # K48
    v = eight(r); bad = [k for k, x in v.items() if x["a"] == NG]; un = [f"{k}({x['why']})" for k, x in v.items() if x["a"] != OK and x["a"] != NG]
    if bad: return NG, "割れている: " + "、".join(bad) + facts_text(r)
    if un: return UNK, "×は無いが分からない項目がある: " + "、".join(un) + facts_text(r)
    return OK, "8項目とも○" + facts_text(r)


def axes(r):
    v = eight(r); need(r, "平均線", "オシレーター")
    m, o = r["平均線"], r["オシレーター"]
    d, u = v["ダウの形"]["a"], v["上の足の向き"]["a"]          # ダウの形 = K15 の答え
    dow = A(NG, f"ダウの向き(K15)={d}、上の足の向き={u}") if NG in (d, u) else A(OK, "ダウの向き(K15)も上の足の向きも○") if d == u == OK else A(UNK, f"ダウの向き(K15)={d}、上の足の向き={u}", C.NEITHER)
    return {"ダウ": dow, "線": A(OK, "場面の線"), "平均線": A(m, "足が足りない" if m == UNK else "SMA20の側と傾き", C.NOMAT),
            "オシレーター": A(UNK, "相場の状態からは読めない", C.PENDING if "まだ" in o else C.NEITHER) if o.startswith(UNK) else A(o, "K45の読み"), "値動き": v["ローソク足"]}


def _count(r, want):
    v = eight(r); a = [x["a"] for x in v.values()]
    return str(sum(x == want for x in a) if want else sum(x not in (OK, NG) for x in a)), "K47 の 8 項目の数(比べる列)"


def k47_yes(r): return _count(r, OK)


def k47_no(r): return _count(r, NG)


def k47_unknown(r): return _count(r, "")


def k48_no_against(r):
    """比べる列: 反対が 1 つも無いか(分からない は残ってよい)。K48 の答えではない。"""
    n = int(k47_no(r)[0]); return (OK if n == 0 else NG), f"反対の数 {n}"


def k49_dow_scene(r):
    """比べる列: 前の形のダウの軸(場面の足の形だけ)。"""
    need(r, "ダウ"); a = r["ダウ"] if r["ダウ"] in (OK, NG) else UNK; return a, f"場面の足の形={r['ダウ']}"


k47_dow_before = k49_dow_scene          # K47_ダウ形_前: 前の「ダウの形」(場面の足の形だけ)


def k49(r):  # K49 K51
    ax = axes(r); x = C.k49(ax)[0]
    un = [f"{k}({v['why']})" for k, v in ax.items() if v["a"] == UNK]
    n = sum(v["a"] == OK for v in ax.values()); kubun = "本命" if n >= 5 else "候補" if n >= 3 else "見送り"
    return x["a"], f"区分={kubun}(○の軸 {n}/5)。値段のそばの根拠 {r.get('axis_n', '')}/3。" + x["why"] + (("。分からない軸: " + "、".join(un)) if un else "") + facts_text(r)


def k49_line2(r):
    """比べる列(RULES_STAGE2 の 20 行目): K49 の線の軸を「場面の線のほかに、もう 1 本届いた線があるか」(列 届いた線)にした物。K49 の答えではない。"""
    ax = axes(r); need(r, "届いた線"); t = r["届いた線"]
    ax["線"] = A(t, "場面の線のほかに届いた線") if t in (OK, NG) else A(UNK, "場面の線のほかに届いた線があるかは分からない", C.PENDING)
    x = C.k49(ax)[0]
    return x["a"], "線の軸=場面の線のほかに届いた線があるか。" + x["why"]


def q1(r):
    """K50 の問1: 場面の足の流れと形が同じ向き(上か下)なら ○、ほかは ×(TWO_RULES 34)。材料の列が無ければ作らない。"""
    need(r, "場面の足の流れ", "場面の足の形"); f, s = r["場面の足の流れ"], r["場面の足の形"]
    return A(OK if f == s and f in ("上", "下") else NG, f"場面の足の流れ={f}・形={s}")


def q1_before(r):
    """K50_問1_前: 前の問1(形だけ)。"""
    need(r, "問1_形"); return r["問1_形"], "場面の足の形だけ(前の決め)"


def questions(r):
    v = eight(r); need(r, "K15", "K43", "問4", "K53"); sr, up, c = v["支え・抵抗"], v["上の足の向き"], v["ローソク足"]
    q3 = A(NG, "上の足か入る足が逆") if NG in (up["a"], r["K15"]) else A(OK, "上の足と入る足が同じ向き") if up["a"] == r["K15"] == OK else A(UNK, f"上の足={up['a']}({up['why']})、K15={r['K15']}", C.PENDING)
    q4 = A(r["問4"], "平均線とボリンジャーを計算した値(○×には入れない)", C.NOMAT if r["問4"] == UNK else "")  # step_fc_cols の 問4。k50 は 4 番を数えない
    q6 = A(r["K53"] if r["K53"] in (OK, NG) else UNK, "損切りの位置(K53 だけ。利確の倍率は混ぜない)", C.NOMAT)
    q = [q1(r), C.q_line(sr, r["K43"], ""), q3, q4, A(OK, "K36かローソク足") if OK in (r["K36"], c["a"]) else A(NG, "転換の足が無い"), q6]
    return dict(zip(C.QS, q))


def _qa(r, n):
    v = list(questions(r).values())[n - 1]; return v["a"], v["why"] or "K50 の問の中で使った値"


def qa1(r): return _qa(r, 1)


def qa2(r): return _qa(r, 2)


def qa3(r): return _qa(r, 3)


def qa5(r): return _qa(r, 5)


def qa6(r): return _qa(r, 6)


def chk_q(r):
    """列 問1〜問6 が、K50 の中で使った値(K50 の理由の 問n=)と同じ。"""
    used = dict(re.findall(r"問([1-6])=([^ 。]+)", r["K50_理由"].split("。")[0]))
    return "、".join(f"問{n}: 列 {r[f'問{n}']} / K50 の中 {used.get(n)}" for n in "123456" if r[f"問{n}"] != used.get(n))


def k50(r):  # K50
    q = questions(r); x = C.k50(q)
    un = [f"{k}: {v['why']}" for k, v in q.items() if v["a"] == UNK]
    six = " ".join(f"問{n}={v['a']}" for n, v in enumerate(q.values(), 1))
    return x["a"], f"{six}。" + x["why"] + (("。分からない問: " + "、".join(un)) if un else "") + facts_text(r)


# ---- つないだ後の表の食い違いの確かめ(返すのは違いの文。無ければ空) ----
def chk_axes(r):
    n = int(r["axis_n"]); bad = []
    if (r["K30"] == OK) != (n >= 2): bad.append(f"K30={r['K30']} と軸の数{n}")
    if (r["K29"] == OK) != (n == 3): bad.append(f"K29={r['K29']} と軸の数{n}")
    return "、".join(bad)


def chk_k39(r): return f"K38={r['K38']} なのに K39={r['K39']}" if r["K38"] != OK and r["K39"] not in (NG, C.NA if hasattr(C, "NA") else "対象外") else ""


def chk_k09(r): return "K31=○ なのに K09 が○でない" if r["K31"] == OK and r["K09"] != OK else ""


ITEMS45 = ("K01 K02 K03 K05 K06 K07 K08 K09 K10 K13 K14 K15 K17 K18 K20 K22 K23 K24 K25 K27 K28 K29 K30 K31 K33 K34 K36 K38 K39 K40 K41 K42 K43 K44 K45 K47 K48 K49 K50 K52 K53 K54 K56 K57 K59").split()
COUNTED = ("主", "重ね")


def counted(r): return r["数える組"] in COUNTED            # K23 数えの組は比べる形(別の表)


def chk_k20(r):
    dropped = r["数える組"].startswith("落ちた")
    return "数える側の行に「数えない」" if r.get("K20") == "数えない" and not dropped else ""


def chk_full(r):
    """数える行(組_合わせ が主・重ね)は45項目が全部埋まっている。"""
    miss = [k for k in ITEMS45 if r.get(k, "") == ""] if counted(r) else []
    return "空: " + " ".join(miss) if miss else ""
