"""Writes README.md from tables/main.csv. python -B readme.py"""
from pathlib import Path
import pandas as pd
H = Path(__file__).resolve().parents[1]
d = pd.read_csv(H / "tables/main.csv"); d["year"] = d.year.astype(str)
N = {"middle": "中間の読み方", "chan=k3low": "チャネルの山谷を小さく(左右3本)", "chan=k8low": "チャネルの山谷を大きく(左右8本)",
     "chan=k5high": "高値側を基準に線を引く", "strength=atr2": "逆行の強さ ATR2倍(弱め)", "strength=atr5": "逆行の強さ ATR5倍(強め)",
     "strength=half": "逆行の強さ チャネル幅の半分", "tl=env": "オレンジ線を全部の高値の上に", "tl=p3": "オレンジ線を大きい山で",
     "stop=swing": "損切りを直前の小さい谷に", "stop=low3": "損切りを底の3pips外に", "tp=orange": "利確の線をオレンジに平行で作る",
     "tp=ext": "利確の線を下げ幅の水平線で作る", "day=False": "上限・下抜けの後も続ける", "streak=2": "2連敗でやめる",
     "streak=0": "連敗の制限なし", "wall=single": "壁=日足の高値1つ"}
W = {"two": "壁あり", "off": "壁なし", "single": ""}

def yen(v): return f"{v:+,.0f} 円"

def line(r):
    g = d[(d.reading == r.reading) & (d.wall == r.wall)].set_index("year")
    return (f"- {N[r.reading]} {W[r.wall]}: {r.entries} 回、{r.wins} 勝 {r.losses} 敗、勝率 {r.win_pct}%(とんとんに必要 {r.breakeven_win_pct}%)、"
            f"{r.pips:+.0f} pips、{yen(r.yen_10k)}。年1 {g.loc['1'].pips:+.0f} / 年2 {g.loc['2'].pips:+.0f}。"
            f"1日 {r.per_day} 回(週 {r.per_week})。最大の負け {r.worst_pips}、最大の落ち込み {r.max_dd_pips:.0f}。"
            f"損切り平均 {r.stop_pips}、利確平均 {r.tp_pips}(中央 {r.tp_median})、費用 {r.cost_pips}。"
            f"でたらめ甲 平均 {r.randA_mean:+.0f} / 95% {r.randA_p95:+.0f} / p={r.randA_p}、乙 {r.randB_mean:+.0f} / {r.randB_p95:+.0f} / p={r.randB_p}")

b = d[d.year == "both"]
m = b[(b.reading == "middle") & (b.wall == "two")].iloc[0]
flag = lambda x: int(((x.randA_p < .05).sum() + (x.randB_p < .05).sum()))
y = d[d.year != "both"]
txt = f"""# 3 つの足のスキャルピング(1H チャネル → 5M オレンジ線 → 1M で抜け) — 実験

**実験。検証ではない。** study_gate は通していない。決まりの穴はすべて AI の仮定。2 年は何度も使った数字で、何の確認にもならない。
観測専用 / READY通知不可 / 売買未使用。ドル円のみ、2022-02-11〜2024-01-31、1 万通貨。他の 5 通貨は試していない。

## 先に数字(中間の読み方・壁あり)
- {m.entries} 回、{m.wins} 勝 {m.losses} 敗、勝率 {m.win_pct}%、{m.pips:+.0f} pips、{yen(m.yen_10k)}。
- とんとんに必要な勝率 {m.breakeven_win_pct}%。利確平均 {m.tp_pips} pips(中央 {m.tp_median})に対して損切り平均 {m.stop_pips} pips。
- 費用は 1 回 {m.cost_pips} pips(スプレッド平均 {m.spread_pips}、中央 0.5 + 追加 0.5)。費用を戻すと {m.pips_before_cost:+.0f} pips = 値動きの取り分より費用が大きい。
- 利確の幅が費用より小さい回: {m.tp_below_cost_pct}%。
- 1 日 {m.per_day} 回(週 {m.per_week})。2 回以上の日は {m.days_2plus_pct}%。**目標(小さい波は 1 日数回)に届かない。**
- でたらめより損は少ないが、偶然の範囲(甲 p={m.randA_p}、乙 p={m.randB_p})。
- 合計がプラスの行は「高値側を基準」の 2 行だけ。年1 +530 台、年2 −480 前後で続いていない。

## 見ている物・見ていない物
- 見ている: 1H の平行チャネル(直近 2 つの山谷)、5M の逆行の大きさと線、1M の抜け、直近の底の損切り、1H チャネルを分けたピンクの線で利確、4H/日足の壁、上限・下抜けで終了、連敗。
- 見ていない: 経済指標・ニュース、時間帯、他の 5 通貨、手で線を合わせ直す目、秒単位の値(約定は抜けた次の 1 分の始値)。

## 全部の行(落としていない。1 万通貨、pips は費用込み)
""" + "\n".join(line(r) for r in b.itertuples()) + f"""

## 比べの数
- 2 年合計: 33 行 × でたらめ 2 種 = 66 個。p<0.05 は {flag(b)} 個(偶然だけでも約 3 個出る)。
- 年ごと: 132 個。p<0.05 は {flag(y)} 個(「高値側を基準」の年1 の甲。偶然だけでも約 7 個)。
- 甲 = 同じ年・方向・時刻で、チャネル内のどの分でも。乙 = さらに 5M の強い逆行の最中。
- でたらめ側の損切りは本物より浅い(中間の壁ありで 甲 {m.randA_stop_pips} / 乙 {m.randB_stop_pips} pips、本物 {m.stop_pips})。同じ作り方でも幅は揃っていない。

## 仮定で結果がどれだけ動くか
- 2 年合計は {b.pips.min():+.0f}〜{b.pips.max():+.0f} pips。回数は {b.entries.min()}〜{b.entries.max()} 回(1 日 {b.per_day.min()}〜{b.per_day.max()})。勝率 {b.win_pct.min()}〜{b.win_pct.max()}%。
- 回数を一番増やすのは「オレンジ線を全部の高値の上に」と「上限・下抜けの後も続ける」。どちらも損が大きくなる。
- 壁の決まりはほとんど効いていない(中間で {m.entries} 回対 {int(b[(b.reading=='middle')&(b.wall=='off')].entries.iloc[0])} 回)。この定義が弱いだけかもしれない。
- 「チャネル幅の半分」は 43 回しかなく、何も言えない。

## 絵の正直な見立て(docs/research/round103/scene_1〜8.png、中間の読み方から seed 103 で無作為)
- 1H のチャネルが 5 枚目の絵のように人が引いた線に見える: 場面 2 と 6。場面 8 はまあまあ。
- 場面 1・3・4・5・7 は、山谷が 2 つだけで短いか、ほぼ横ばい。人なら引かないかもしれない。
- オレンジ線は 2 点を結んだだけ。場面 5 は本当の一番上(直近 24 本の外)より下から引いている。場面 6 は短い戻りの 2 点。
- 利確の線が近すぎる: 場面 1(1.5)、3(0.6)、5(1.5)、8(1.0 pips)。8 枚目の絵(損切り幅より先)とは違う。
- 場面 1 は早朝でスプレッド 3.0 pips。

## 実行の途中で直したこと
- 最初の実行は、右上がりの利確の線を期限なしで伸ばしていて 1 件が 2 年残り、途中で落ちた。「1H の線を終値で抜けたら決済」を足した(PREREG.md 追記 1)。絵の 8 場面には影響しない。

## 所有者だけが決められること(絵 1 枚ずつ)
1. 場面 3: 利確の線が 0.6 pips 先です。この線で利確しますか、1 本先にしますか。
2. 資料 8 枚目のピンクの帯: どの点から引いた線ですか(場面 6 のピンクは 1H チャネルを分けた線です。これで合っていますか)。
3. 場面 4: この 1H の黄色い帯を、あなたは引きますか(点が 2 つ、1 日分)。
4. 場面 5: オレンジの線は、一番上の高値から引くべきですか。
5. 場面 8: この下げは「強い下落」に入りますか。

## 読んだ物・読んでいない物
SOURCES.md のとおり。15 枚の絵は全部開いた。14 枚目の LINE / オープンチャットには触れていない。CORE.csv は冒頭だけで、王道の必須項目は入れていない。

## ファイル
RULES.csv / ASSUMPTIONS.csv(読み方の候補と質問つき)/ PREREG.md / code/(lib.py, pictures.py, run.py, check_lookahead.py)/ tables/(main.csv, trades_middle_*.csv, scenes_seed103.csv)
- 先読みの点検: データを 2 日付で切っても、入る場面の一覧は同じ(check_lookahead.py。決済の部分は点検していない)。
"""
(H / "README.md").write_text(txt, encoding="utf-8")
