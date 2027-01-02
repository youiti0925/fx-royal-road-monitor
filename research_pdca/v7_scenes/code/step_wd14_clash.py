"""実験。観測専用。同じ場面の別の項目の文が、同じ値段・同じ事について逆を言う組を機械で探す(文だけを読む。勝ち負けは読まない)。
python3 -B code/step_wd14_clash.py [--break]。--break は作った 1 組を足して、見つかるかを見る。"""
import sys, re, collections
sys.dont_write_bytecode = True
from pathlib import Path
import pandas as pd

H = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(H / "code")); import step_ck_swap as SW
w = pd.read_csv(H / f"tables/{SW.WORDS}.csv.gz", comment="#", dtype=str, keep_default_na=False)
S = collections.defaultdict(dict)
for i, k, s in zip(w.id, w["項目"], w["理由_言葉"]): S[i][k] = s
if "--break" in sys.argv: S["R0007"]["K14"] = "111.111を割った"; S["R0007"]["K54"] = "111.111は割っていない"
NEG = r"割っていない|割れていない|抜けていない|届いていない|触れていない|戻っていない|破られていない|割らない|届かない"
POS = r"割った|割れた|抜けた|届いた|触れた|破られた|割って|抜けて|届き"
price = re.compile(r"(?<![\d.])\d{2,3}\.\d{3}(?![\d.])")
g = collections.defaultdict(list)
for i, d in S.items():
    said = collections.defaultdict(lambda: collections.defaultdict(list))
    for k, s in d.items():
        for c in re.split(r"[。]|→", s):
            neg = re.search(NEG, c); pos = re.search(POS, re.sub(NEG, "", c))
            if bool(neg) == bool(pos): continue                      # 両方ある節は人の文として条件付きなので別に数えない
            for p in price.findall(c): said[p]["neg" if neg else "pos"].append((k, c, (neg or pos)[0]))
    for p, x in said.items():
        for a in x.get("pos", []):
            for b in x.get("neg", []):
                if a[0] != b[0]: g[(a[0], a[2], b[0], b[2])].append((i, p, a[1], b[1]))
    # 値段が書かれない組(同じ事を指す言葉)
    has = lambda k, t: k in d and re.search(t, d[k])
    for name, a, ta, b, tb in (("4時間足の帯", "K31", "触れて返した|帯の中か", "K09", "4時間足の戻りの帯[^。]*(届いていない|無い)"),
                               ("戻り", "K43", r"戻り(は|が)?\d+回", "K40", "まだ戻っていない"), ("戻り", "K43", r"戻り(は|が)?\d+回", "K24", "まだ戻っていない"),
                               ("戻り", "K24", "まだ戻っていない", "K40", "の足が[^。]*触れた"), ("確かめの足", "K28", "確かめの足がまだ無い", "K33", "抜け確かめ済み"),
                               ("帯の反転の足", "K40", "の足が[^。]*触れた", "K49", "帯の反転足も無"), ("帯の反転の足", "K42", "→○", "K49", "抜け確かめ足も帯の反転足も無")):
        if has(a, ta) and has(b, tb): g[(a, name, b, "逆")].append((i, "", d[a], d[b]))
print("組", len(g), "行", sum(len(v) for v in g.values()))
for key, v in sorted(g.items(), key=lambda x: -len(x[1])):
    print(key, len(v), "行", len({x[0] for x in v}), "場面")
    for x in v[:3]: print("    ", x[0], x[1], "|", x[2][:70], "|", x[3][:70])
