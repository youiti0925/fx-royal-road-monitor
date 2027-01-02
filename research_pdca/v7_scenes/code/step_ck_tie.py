"""実験。観測専用。決め 92 で答えは同じまま向きの字だけ替わる K07・K13 の行(tables/step_bi_tie_diff.csv)を、内訳の列と理由の文に入れる部品。
step_ck_join4(内訳)と step_wd19_v10(文)が同じ読みを使う。答えは変えない(違う答えの行があれば止まる)。勝ち負けは読まない。"""
import re
import pandas as pd

K07 = (("週", "週"), ("日", "日"), ("4時間", "4時間"), ("1時間", "1時間"))                          # 表の字, 内訳の名前
K13 = (("週", "W", "週"), ("日", "D", "日"), ("4時間", "H4", "4h"), ("1時間", "H1", "1h"), ("15分", "M15", "15m"), ("5分", "M5", "5m"))  # 表の字, 内訳の名前, 文の字
WORD = "(上|下|様子見|レンジ|崩れた)"


def read(tab):
    """-> {(id, 項目): {表の字: 向き}}"""
    p = tab / "step_bi_tie_diff.csv"
    if not p.exists(): return {}
    D = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); out = {}
    for r in D[D.項目.isin(["K07", "K13"])].itertuples():
        assert r.前 == r.後, ("K07・K13 の答えが替わる行がある", r.id, r.項目)
        pat = rf"(週|日|4時間|1時間){WORD}" if r.項目 == "K07" else rf"(週|日|4時間|1時間|15分|5分)={WORD}"
        v = dict(re.findall(pat, r.理由の数字.split(": ", 1)[-1] if r.項目 == "K07" else r.理由の数字))
        assert len(v) == (4 if r.項目 == "K07" else 6), ("向きが読めない", r.id, r.項目, r.理由の数字[:60])
        out[r.id, r.項目] = (r.後, v)
    return out


def breakdown(item, v, old):
    """内訳の字の向きだけを替える。無い欄(三角の確かめ後の行など)はそのまま。"""
    names = [(a, f"K07_{b}") for a, b in K07] if item == "K07" else [(a, f"K13_{b}") for a, b, _ in K13]
    for a, n in names: old = re.sub(rf"(?<![\w]){n}=\S*", f"{n}={v[a]}", old)
    return old


def sentence(item, v, old):
    """理由の文の向きの並びだけを替える。並びが無い文があれば止まる。"""
    if item == "K07": head, body = "流れは", "・".join(f"{a}{v[a]}" for a, _ in K07)
    else: head, body = "並びは", "・".join(f"{c}{v[a]}" for a, _b, c in K13)
    new, n = re.subn(rf"{head}.*?(?=→[^→]*$)", head + body, old)
    assert n == 1, ("向きの並びが無い文", item, old)
    return new
