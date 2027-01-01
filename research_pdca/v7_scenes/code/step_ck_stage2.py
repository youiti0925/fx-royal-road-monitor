"""実験。観測専用 / 売買未使用。手順CK: ほかの項目に頼る項目を、つないだ後の列と事実の列だけから作る(足は読まない)。
式は v7_checks/code/checks.py の関数を呼ぶ(bm2・bm3 の差し替え、K48 は K48_fix の決まり)。勝ち負けは読まない。"""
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
    need(r, "K01", "K08", "K33", "K36", "K40", "K42", "K45", "損切りの位置", "ダウ", "三角の線", "型の抜け", "逆の型", "逆向きの足")
    if r["K08"] == NG: up = A(NG, "K08=×")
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
    型 = C.item_pattern(r["K33"], "逆の型" if r["逆の型"] == OK else "", r["型の抜け"])
    足 = C.item_candle(r["K40"], r["K42"], k42_why)
    if r["逆の型"] == UNK and 型["a"] == OK: 型 = A(UNK, "逆の型があるか計算できない: " + r.get("逆の材料の理由", ""), C.NOMAT)
    if r["逆向きの足"] == UNK: 足 = A(UNK, "逆向きの足があるか計算できない: " + r.get("逆の材料の理由", ""), C.NOMAT)
    return {"上の足の向き": up, "ダウの形": A(r["ダウ"], f"場面の足の形={r['ダウ']}", C.NEITHER), "支え・抵抗": sr,
            "型": 型, "ローソク足": 足,
            "指標": A(r["K45"], "指標(K45)", C.NEITHER) if r["K45"] in (OK, NG, UNK) else A(UNK, "指標は待ち(スクイーズ)", C.PENDING), "ファンダ": A(r["K01"], "金利差・中銀(K01)", C.NEITHER), "損切りの位置": A(r["損切りの位置"], "損切りと利確の位置", C.NOMAT)}


def facts_text(r):
    """型の抜けと逆の材料の事実(step_ck_facts の文)。K47〜K50 の理由の後ろに付ける。"""
    a = r.get("型の抜けの理由", ""); b = r.get("逆の材料の理由", "")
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


def sr_with_tri(r):
    """比べる列: 前の形(三角は三角の線だけで ○)。"""
    if r["三角の線"] == OK: return OK, "三角の線"
    return _col("支え・抵抗")(r)


def k47(r):
    v = eight(r)
    return OK, f"8項目とも記録: " + "".join(f" {a}{sum(x['a'] == a for x in v.values())}" for a in (OK, NG, UNK)) + facts_text(r)


def k48(r):
    v = eight(r); bad = [k for k, x in v.items() if x["a"] == NG]; un = [f"{k}({x['why']})" for k, x in v.items() if x["a"] != OK and x["a"] != NG]
    if bad: return NG, "割れている: " + "、".join(bad) + facts_text(r)
    if un: return UNK, "×は無いが分からない項目がある: " + "、".join(un) + facts_text(r)
    return OK, "8項目とも○" + facts_text(r)


def axes(r):
    v = eight(r); need(r, "平均線", "オシレーター")
    m, o = r["平均線"], r["オシレーター"]
    d, u = v["ダウの形"]["a"], v["上の足の向き"]["a"]
    dow = A(NG, f"場面の足の形={d}、上の足の向き={u}") if NG in (d, u) else A(OK, "場面の足の形も上の足の向きも○") if d == u == OK else A(UNK, f"場面の足の形={d}、上の足の向き={u}", C.NEITHER)
    return {"ダウ": dow, "線": A(OK, "場面の線"), "平均線": A(m, "足が足りない" if m == UNK else "SMA20の側と傾き", C.NOMAT),
            "オシレーター": A(UNK, "相場の状態からは読めない", C.PENDING if "まだ" in o else C.NEITHER) if o.startswith(UNK) else A(o, "K45の読み"), "値動き": v["ローソク足"]}


def k49_dow_scene(r):
    """比べる列: 前の形のダウの軸(場面の足の形だけ)。"""
    x = eight(r)["ダウの形"]; return x["a"] if x["a"] in (OK, NG) else UNK, x["why"]


def k49(r):
    ax = axes(r); x = C.k49(ax)[0]
    un = [f"{k}({v['why']})" for k, v in ax.items() if v["a"] == UNK]
    n = sum(v["a"] == OK for v in ax.values()); kubun = "本命" if n >= 5 else "候補" if n >= 3 else "見送り"
    return x["a"], f"区分={kubun}(○の軸 {n}/5)。値段のそばの根拠 {r.get('axis_n', '')}/3。" + x["why"] + (("。分からない軸: " + "、".join(un)) if un else "") + facts_text(r)


def questions(r):
    v = eight(r); need(r, "問1", "K15", "K43", "問4", "K53"); sr, up, c = v["支え・抵抗"], v["上の足の向き"], v["ローソク足"]
    q3 = A(NG, "上の足か入る足が逆") if NG in (up["a"], r["K15"]) else A(OK, "上の足と入る足が同じ向き") if up["a"] == r["K15"] == OK else A(UNK, f"上の足={up['a']}({up['why']})、K15={r['K15']}", C.PENDING)
    q4 = A(r["問4"], "平均線とボリンジャーを計算した値(○×には入れない)", C.NOMAT if r["問4"] == UNK else "")  # step_fc_cols の 問4。k50 は 4 番を数えない
    q6 = A(r["K53"] if r["K53"] in (OK, NG) else UNK, "損切りの位置(K53 だけ。利確の倍率は混ぜない)", C.NOMAT)
    q = [A(r["問1"], "場面の足の形"), C.q_line(sr, r["K43"], ""), q3, q4, A(OK, "K36かローソク足") if OK in (r["K36"], c["a"]) else A(NG, "転換の足が無い"), q6]
    return dict(zip(C.QS, q))


def k50(r):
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
