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
    if r["三角の線"] == OK: sr = A(OK, "三角の線")
    else:
        need(r, "届いた線")
        if r["届いた線"] == OK or r["K36"] == OK: sr = A(OK, "届いた線か役割が変わった線(K36)")
        else:
            need(r, "線なしの答え"); w = r["線なしの答え"]
            sr = A(NG, "上の足の線に届いたが終値で抜けた") if w == NG else A(UNK, "戻りの先が無く、線に届いたか見られない" if "材料" in w else "どの支え・抵抗にも届いていない", C.NOMAT if "材料" in w else C.NEITHER)
    against = "" if r["逆向きの足"] == "無し" else r["逆向きの足"]
    k42_why = "(実体より長い)" if against else ""
    return {"上の足の向き": up, "ダウの形": A(r["ダウ"], f"場面の足の形={r['ダウ']}", C.NEITHER), "支え・抵抗": sr,
            "型": C.item_pattern(r["K33"], "逆の型" if r["逆の型"] == OK else "", r["型の抜け"]), "ローソク足": C.item_candle(r["K40"], r["K42"], k42_why),
            "指標": A(r["K45"], "指標(K45)", C.NEITHER) if r["K45"] in (OK, NG, UNK) else A(UNK, "指標は待ち(スクイーズ)", C.PENDING), "ファンダ": A(r["K01"], "金利差・中銀(K01)", C.NEITHER), "損切りの位置": A(r["損切りの位置"], "損切りと利確の位置", C.NOMAT)}


def k47(r):
    v = eight(r)
    return OK, f"8項目とも記録: " + "".join(f" {a}{sum(x['a'] == a for x in v.values())}" for a in (OK, NG, UNK))


def k48(r):
    v = eight(r); bad = [k for k, x in v.items() if x["a"] == NG]; un = [f"{k}({x['why']})" for k, x in v.items() if x["a"] != OK and x["a"] != NG]
    if bad: return NG, "割れている: " + "、".join(bad)
    if un: return UNK, "×は無いが分からない項目がある: " + "、".join(un)
    return OK, "8項目とも○"


def axes(r):
    v = eight(r); need(r, "平均線", "オシレーター")
    m, o = r["平均線"], r["オシレーター"]
    return {"ダウ": v["ダウの形"], "線": A(OK, "場面の線"), "平均線": A(m, "足が足りない" if m == UNK else "SMA20の側と傾き", C.NOMAT),
            "オシレーター": A(UNK, "相場の状態からは読めない", C.PENDING if "まだ" in o else C.NEITHER) if o.startswith(UNK) else A(o, "K45の読み"), "値動き": v["ローソク足"]}


def k49(r):
    ax = axes(r); x = C.k49(ax)[0]
    un = [f"{k}({v['why']})" for k, v in ax.items() if v["a"] == UNK]
    return x["a"], x["why"] + (("。分からない軸: " + "、".join(un)) if un else "")


def questions(r):
    v = eight(r); need(r, "問1", "K15", "K43"); sr, up, c = v["支え・抵抗"], v["上の足の向き"], v["ローソク足"]
    q3 = A(NG, "上の足か入る足が逆") if NG in (up["a"], r["K15"]) else A(OK, "上の足と入る足が同じ向き") if up["a"] == r["K15"] == OK else A(UNK, f"上の足={up['a']}({up['why']})、K15={r['K15']}", C.PENDING)
    q = [A(r["問1"], "場面の足の形"), C.q_line(sr, r["K43"], ""), q3, A(OK, "記録だけ"), A(OK, "K36かローソク足") if OK in (r["K36"], c["a"]) else A(NG, "転換の足が無い"), v["損切りの位置"]]
    return dict(zip(C.QS, q))


def k50(r):
    q = questions(r); x = C.k50(q)
    un = [f"{k}: {v['why']}" for k, v in q.items() if v["a"] == UNK]
    return x["a"], x["why"] + (("。分からない問: " + "、".join(un)) if un else "")


# ---- つないだ後の表の食い違いの確かめ(返すのは違いの文。無ければ空) ----
def chk_axes(r):
    n = int(r["axis_n"]); bad = []
    if (r["K30"] == OK) != (n >= 2): bad.append(f"K30={r['K30']} と軸の数{n}")
    if (r["K29"] == OK) != (n == 3): bad.append(f"K29={r['K29']} と軸の数{n}")
    return "、".join(bad)


def chk_k39(r): return f"K38={r['K38']} なのに K39={r['K39']}" if r["K38"] != OK and r["K39"] not in (NG, C.NA if hasattr(C, "NA") else "対象外") else ""


def chk_k09(r): return "K31=○ なのに K09 が○でない" if r["K31"] == OK and r["K09"] != OK else ""
