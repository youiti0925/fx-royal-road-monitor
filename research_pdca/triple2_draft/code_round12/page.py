"""round12: 数のまとめと絵のページ(docs/research/round12/lines.html)。成績は計算しない。"""
import base64
import io
from collections import Counter

import pandas as pd
from PIL import Image

import audit as A
from eye_blind import CAUGHT, EYE

PAGE = A.HERE.parents[2] / "docs/research/round12/lines.html"
TYPE = {"flipped": "前に抜けた所が反対側に", "same": "抜けていない山や谷", "shelf": "横に止まっていた所", "none": "無し"}
NAME = {"F": "赤", "S": "青", "R": "緑"}


def img(path):
    b = io.BytesIO()
    Image.open(path).convert("RGB").quantize(48).save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def main():
    assert set(CAUGHT) == {n for n, v in EYE.items() if v[0] == "yes"}
    t = pd.read_csv(A.OUT / "flipline.csv", encoding="utf-8-sig")
    t["eye_type"] = [EYE[n][2] for n in t.no]
    t["eye_note"] = [EYE[n][3] for n in t.no]
    t["eye_caught"] = [CAUGHT.get(n, "") for n in t.no]
    t.to_csv(A.OUT / "flipline.csv", index=False, encoding="utf-8-sig")
    y = t[t.eye_verdict == "yes"]
    print("eye caught", {k: int(y.eye_caught.fillna("").str.contains(k).sum()) for k in "FSR"},
          "none", int((y.eye_caught.fillna("") == "").sum()), Counter(y.eye_type))
    for typ, z in y.groupby("eye_type"):
        print(typ, len(z), {k: int(z.eye_caught.fillna("").str.contains(k).sum()) for k in "FSR"})
    for lad in ("L0", "L1"):
        z = y[y.ladder == lad]
        print(lad, len(z), {k: int(z.eye_caught.fillna("").str.contains(k).sum()) for k in "FSR"})

    def cnt(k, th):
        return int((t[k + "_atr"] <= th).sum()), t[f"chance_{k}_{th}"].sum()

    rows = "".join(
        "<tr><td>{}</td>{}</tr>".format(label, "".join("<td>{}<small>(でたらめなら{:.0f})</small></td>".format(*cnt(k, th)) for th in A.THR))
        for k, label in (("flip", "赤:前の作りの線"), ("simple", "青:単純な線"), ("round", "緑:キリ・前日・前週")))
    secs = []
    for r in t.itertuples():
        v, level, typ, note = EYE[r.no]
        judge = {"yes": "ある", "no": "ない", "unclear": "どちらとも言えない"}[v]
        got = "・".join(NAME[c] for c in CAUGHT.get(r.no, "")) or "どれも通っていない"
        extra = f" / 値段 {level} / {note} / 線: {got}" if v == "yes" else f" / {note}"
        kind = "大きい波" if r.ladder == "L0" else "細かい版"
        secs.append(f'<h2 id="n{r.no}">{r.no}番({kind}の {r.scene} 番)</h2>'
                    f'<p>黒丸の所に横の線を引けるか: <b>{judge}</b>{extra}</p>'
                    f'<img src="{img(A.OUT / "pictures" / f"{r.no:02d}_lines.png")}" alt="{r.no}番 線あり">'
                    f'<details><summary>線の無い絵</summary><img loading="lazy" src="{img(A.OUT / "pictures" / f"{r.no:02d}_clean.png")}" alt="{r.no}番 線なし"></details>')
    ny = int((t.eye_verdict == "yes").sum())
    red = int(y.eye_caught.fillna("").str.contains("F").sum())
    nav = " ".join(f'<a href="#n{i}">{i}</a>' for i in t.no)
    html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>昔の天井が床に変わった線の点検</title>
<style>body{{font-family:sans-serif;margin:16px;max-width:1400px;background:#fff;color:#111}}img{{width:100%;height:auto}}
table{{border-collapse:collapse}}td,th{{border:1px solid #999;padding:4px 10px}}nav a{{display:inline-block;padding:2px 6px}}</style></head><body>
<h1>昔の天井が床に変わった線の点検(39場面)</h1>
<p><b>黒丸(戻りの端)に横の線を引ける:{ny} / 39。そのうち前の作りの線(赤)が通っていたのは {red}。</b></p>
<p>勝ち負けは計算していません。どの絵も、入ると決めた時より後の足はありません。目の判定は AI 1人で、所有者の確認ではありません。
黒丸が見えた状態で判定したので「引ける」は多めに出ている可能性があります。</p>
<h2>黒丸の近くに線がある場面の数(39場面のうち)</h2>
<table><tr><th>線</th><th>とても近い</th><th>近い</th><th>少し離れても可</th></tr>{rows}</table>
<p>「でたらめなら」は、戻りを待つ帯の中のどこでもよい値段を置いた時に当たる数です。青と緑は線が多く、でたらめとあまり変わりません。
近さは足1本のふだんの値幅の 4分の1・半分・1本分です(AI が決めた区切り)。</p>
<nav>{nav}</nav>
{''.join(secs)}
</body></html>
"""
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    PAGE.write_text(html, encoding="utf-8")
    print("MB", PAGE.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
