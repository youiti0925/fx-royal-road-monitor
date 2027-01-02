"""round40 の目で見た結果(eye_check.csv)と、所有者に見せるページ(docs/research/round40/index.html)。成績は計算しない。 python page40.py"""
import base64

import lib40 as B
from lib40 import pd

PAGE = B.REPO / "docs/research/round40/index.html"
TAG = "観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません"
NAME = {"T1": "形と昔の線", "T2": "最後の波の帯と形", "T4": "最後の波の帯と昔の線", "T5": "横の線と斜めの線"}
EYE = {  # 作った本人の目。番号: 判定, 理由
    1: ("あやしい", "昔の線の点が2つ並んでいて、せまい。売値と買値の差が損切りの4分の1もある時間"),
    2: ("あやしい", "三尊の左の肩が、右の肩よりだいぶ低い。もう一段上がった後に入っている"),
    3: ("あやしい", "左側のネックが低く、左右がそろわない。入る時には帯の外"),
    4: ("まとも", "平らな線と下がる線がはっきりし、大きい足で抜けた"),
    5: ("おかしい", "土日で値段が飛んで線を越えただけ。左の肩も下げの途中"),
    6: ("あやしい", "抜けた後に大きく戻り、もう一度下がった所。最初の形はもう古い"),
    7: ("まとも", "二番底とネックの抜けがはっきり見える"),
    8: ("まとも", "2本の線がはっきりし、上に抜けた。4時間足は横ばいに近い"),
    9: ("あやしい", "線から少し出ただけで、抜けたように見えにくい"),
    10: ("おかしい", "三尊に見えない。真ん中のもう1つの山を飛ばしている"),
    11: ("おかしい", "10番と同じ形の、戻りの所。三尊に見えない"),
    12: ("あやしい", "左の肩だけ小さくて近い。左右がそろわない"),
    13: ("おかしい", "左の肩が、上げる前の平らな所。三尊ではない。もう波の端の近くまで下がっている"),
    14: ("まとも", "昔の床に下から戻って止められた。線も帯もはっきり。損切りは遠い"),
    15: ("あやしい", "横の線は良い。斜めの線は両端にしか触れていない"),
}
CSS = ("body{margin:0 auto;max-width:600px;padding:8px;font-family:sans-serif;background:#eee;color:#111;line-height:1.6}"
       ".top{background:#111;color:#fff;padding:8px;font-weight:bold;text-align:center;font-size:14px}"
       "section{background:#fff;margin:16px 0;padding:10px}h1{font-size:22px;margin:4px 0}h2{font-size:19px;margin:4px 0}"
       "table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid #ddd;padding:5px 3px;text-align:left;font-size:15px}"
       "td.n,th.n{text-align:right;white-space:nowrap}p,li{font-size:15px;margin:4px 0}"
       "img{width:100%;height:auto;aspect-ratio:1/1;display:block;margin:8px 0;border:1px solid #ccc}")

if __name__ == "__main__":
    p = pd.read_csv(B.OUT / "pictures.csv", encoding="utf-8-sig")
    assert set(p.no) == set(EYE)
    eye = pd.DataFrame([dict(番号=r.no, 入り方=NAME[r.type], 判断の時=r.time, 判定=EYE[r.no][0], 理由=EYE[r.no][1], 見た人="作った本人だけ") for r in p.itertuples()])
    eye.to_csv(B.OUT / "eye_check.csv", index=False, encoding="utf-8-sig")
    print(eye.groupby(["入り方", "判定"]).size().to_string())
    t = pd.read_csv(B.OUT / "table_usdjpy.csv", encoding="utf-8-sig")
    f = pd.read_csv(B.OUT / "five_pairs.csv", encoding="utf-8-sig")

    def cell(d, name, col):
        v = [d[(d.入り方.str.startswith(name)) & (d.利確の線_AIの仮定.str.startswith(k))][col].iloc[0] for k in ("近い", "遠い")]
        a, b = sorted(float(x) for x in v)
        return f"{a:.2f}" if f"{a:.2f}" == f"{b:.2f}" else f"{a:.2f}〜{b:.2f}"
    rows = "".join(f"<tr><td>{n}</td><td class=n>{cell(t, k, '週に')}回</td><td class=n>{cell(f, k, '週に')}回</td></tr>" for n, k in (
        ("大きい波の全体だけ(今まで)", "合計1"), ("＋昔の線で入る", "合計2"), ("＋最後の波で入る", "合計3")))
    q = eye.判定.value_counts()
    head = f"""<div class="top">{TAG}</div>
<section><h1>ドル円だけだと、入り方を全部足しても週0.2回です</h1>
<p>2022年1月〜2025年6月の182週。目標は週1回です。必ず守る決まりは、前と同じ読み方で全部残しました。</p>
<table><tr><th>1週間の機会</th><th class=n>ドル円</th><th class=n>5つの通貨</th></tr>{rows}</table>
<p>5つの通貨は回数を数えただけです。所有者に確認中(ほかの通貨を見てよいか)。</p>
<p>少ない理由: 大きい波の押しが、ドル円では3年半に約30回しかありません。</p></section>
<section><h2>聞きたいこと</h2><ol>
<li>4時間足の最後の1つの波だけに帯を引いて入るのも、大きい波の入り方に数えてよいですか。(下の2番から13番の絵)</li>
<li>ほかの通貨も見てよいですか。</li>
<li>横の線と斜めの線が重なる所だけで入ってよいですか。(下の15番の絵)</li></ol></section>
<section><h2>下の絵について</h2><p>新しい入り方の絵です。12回より多い物はくじで12回、少ない物は全部です。良い物だけを選んでいません。</p>
<p>作った本人が見て、まとも{q.get("まとも", 0)}、あやしい{q.get("あやしい", 0)}、おかしい{q.get("おかしい", 0)}でした。三尊の形に、直す所が多いです。</p></section>"""
    secs = []
    for r in p.itertuples():
        day = pd.Timestamp(r.time) + pd.Timedelta("9h")
        imgs = "".join(f'<img loading="lazy" alt="{a}" src="data:image/webp;base64,{base64.b64encode((B.OUT / "pictures" / f"n{r.no:02d}_{r.type}_{k}.webp").read_bytes()).decode()}">'
                       for a, k in (("4時間足の波", "wave"), ("形と線", "shape"), ("入る所", "entry")))
        secs.append(f'<section><h2>{r.no}番　{"買い" if r.side == "long" else "売り"}　{NAME[r.type]}</h2><p>{day.year}/{day.month}/{day.day} {day:%H:%M}　{EYE[r.no][0]}: {EYE[r.no][1]}</p>{imgs}</section>')
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    PAGE.write_text('<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
                    f"<title>入り方を増やした時の回数</title><style>{CSS}</style></head><body>\n" + head + "\n" + "\n".join(secs) + "\n</body></html>\n", encoding="utf-8")
    print("page MB", round(PAGE.stat().st_size / 1e6, 2), rows)
