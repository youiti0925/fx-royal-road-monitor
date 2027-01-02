"""実験。観測専用 / 売買未使用。step_ck_stage2.py の eight() の、ファンダの理由の文だけを直した物(答えは同じ)。step_ck_stage2.py は変えていない。"""
from step_ck_stage2 import need, A, C, OK, NG, UNK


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
            "指標": A(r["K45"], "指標(K45)", C.NEITHER) if r["K45"] in (OK, NG, UNK) else A(UNK, "指標は待ち(スクイーズ)", C.PENDING), "ファンダ": A(OK if friend > foe else NG, f"ファンダ 4 つ(金利差・中銀・通貨の強さ・リスク): 味方{friend}・逆{foe}") if friend != foe else A(UNK, f"ファンダ 4 つ(金利差・中銀・通貨の強さ・リスク): 味方と逆が同じ数({friend})", C.NEITHER), "損切りの位置": A(r["損切りの位置"], "損切りと利確の位置", C.NOMAT)}
