"""実験。観測専用 / 売買未使用。つなぎ step_ck_join4 の二段の「届いた線」(決め 95)。ほかの二段の式は step_ck_stage2 のまま。勝ち負けは読まない。
届いた線 = K09 の届いた物のうち、支え・抵抗の線か、役割が変わった帯(4 時間足・日足)。戻りの帯は数えない。名前の字(「の線」)でなく種類で見る。"""
import re

OK, NG = "○", "×"
KIND = re.compile(r"^(4時間足|日足)の(線|役割が変わった帯)")


def kinds(text):
    """届いた物の文 -> 支え・抵抗に数える物だけ。知らない種類があれば止まる(黙って落とさない)。"""
    out = []
    for x in filter(None, text.split("、")):
        if KIND.match(x): out.append(x)
        elif not re.match(r"^(4時間足|日足)の戻りの帯", x): raise ValueError(f"届いた物の種類が分からない: {x}")
    return out


# K47 K48 K50(この下の関数がこの項目を決める所か部品)
def todoke(r):
    for k in ("K09", "三角の線"):
        if r.get(k, "") == "": raise ValueError(f"材料が無い: {k}")
    names = kinds(r["K09_main_届いた物"])
    if names: return OK, "届いた線: " + "、".join(names)
    if r["K09"] == NG or r["三角の線"] != OK or r["K09_main_届いた物"]: return NG, f"届いた線: 無し(K09={r['K09']} 届いた物={r['K09_main_届いた物'] or '無し'})"
    raise ValueError("三角の行で K09=○ なのに、届いた線の名前が step_fa2_cols の K09_main_届いた物 に無い")
