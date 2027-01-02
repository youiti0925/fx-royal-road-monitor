"""3つの根拠・5つの根拠・6つの質問で、どこが減らしているか。読みを替えた時の回数。勝ち負けは計算しない。使い方: python axes.py studyの出力 作業フォルダ"""
from count import *
G, TMP = Path(sys.argv[1]), Path(sys.argv[2]); b = d.lad.isin(BIG); a, B_, c = d.axis_a == 1, d.axis_b == 1, d.axis_c == 1
print("大の入り", int(b.sum()), "A帯の中", round(a[b].mean(), 3), "A50%以上", round(d.axis_a_reached[b].mean(), 3), "A最後の波で帯", round(d.axis_a_last[b].mean(), 3), "B", round(B_[b].mean(), 3), "C", round(c[b].mean(), 3)); print("大きい波の戻り(大)10/25/50/75/90%点", d.fib_big_now[b].quantile([.1, .25, .5, .75, .9]).round(3).tolist(), "最後の波", d.fib_last_now[b].quantile([.25, .5, .75]).round(3).tolist())
print("大: 根拠の数", d["axes"][b].value_counts().sort_index().to_dict(), "| 2つ以上の中身", (a.astype(int).astype(str) + B_.astype(int).astype(str) + c.astype(int).astype(str))[b & (d["axes"] >= 2)].value_counts().to_dict(), "(ABCの順)")
H = pd.Series([1 if x.side == "long" else -1 for x in d.itertuples()], d.index); fb = d.fib_big_now; wid = .5 * d.atr_htf / (H * (d.fib_end - d.fib_start))
tri = d.src.isin(["near", "long2"]); Bo = B_ | tri; line = d.pattern == "LINE"
last = d.axis_a_last == 1; reach = (d.axis_a_reached == 1) & (d.lapsed == 0); out = (fb >= .5 - wid) & (fb <= .618 + wid)
def sh(t, A, B, C): m = (A.astype(int) + B.astype(int) + C.astype(int)); print("  ", t, "2つ以上", n(d[m >= 2]), "3つ", n(d[m >= 3]))
print("K30 の読みを替える(入り, 大/週, 小5分/日, 小全部/日)"); sh("今のまま", a, B_, c); sh("B に三角・ウェッジも(所有者 M162 Q4)", a, Bo, c); sh("A は帯の少し外も(ATR×0.5、幅は例。M162 Q2)", out, B_, c); sh("A は50%に着いた(78.6%を抜けない)", reach, B_, c); sh("A は最後の波で帯の中", last, B_, c); sh("A は大きい波か最後の波で50%以上(抜けない)", reach | ((d.fib_last_now >= .5) & (d.fib_last_now <= .786)), B_, c); sh("C に抜けた線の入りも", a, B_, c | line); sh("Bに三角 + A着いた", reach, Bo, c); sh("Bに三角 + A少し外 + C抜けた線", out, Bo, c | line)
r = d[(d.src == "元") & d.pattern.isin(["DB", "IHS"])]; ins = (r.low_i >= r.p_A) & (r.low_i <= r.p_R); print("型の入り", len(r), "押しの底が型の中", int(ins.sum()), "| 抜けた線の入りで C=0", int((line & ~c).sum()), "/", int(line.sum()), "大", int((line & ~c & b).sum()), "/", int((line & b).sum())); print("Bの印が型の入り以外につく(同じ時刻の別の入り)", int((B_ & ~d.index.isin(r.index)).sum()))
for t, z in (("K49 大", ["five_dow", "line_ok", "five_ma", "five_osc", "five_action"]), ("K50 大", ["q1_trend", "line_ok", "q3_agree", "q5_action", "q6_stop"])): print(t, "はいの割合", d.loc[b, z].mean().round(3).to_dict(), "全部", d[z].mean().round(3).to_dict())
q = d[["line_ok", "q3_agree", "q5_action"]] == 1; print("K50 で q3 を外す(日足と4時間足が同じ=いつもはい)", n(d[q.line_ok & q.q5_action]), "q2 を外す", n(d[q.q3_agree & q.q5_action]), "q5 を外す", n(d[q.line_ok & q.q3_agree]), "q5 は足だけ(転換の線を数えない)", n(d[q.line_ok & q.q3_agree & (d.five_action == 1)]))
print("K49 2つ以下の数", d.five60.value_counts().sort_index().to_dict(), "5つ", n(d[d.five60 == 5]))
kk = RULES["K53"] & RULES["K10"] & RULES["K17"] & RULES["K42"] & RULES["K27"]; print("K27 まで重ねた上に: 今の K30", n(d[kk & (d["axes"] >= 2)]), "| B に三角 + A着いた", n(d[kk & (reach.astype(int) + Bo.astype(int) + c.astype(int) >= 2)]))
br = d.etype == "break"; print("抜けの入りの割合 大", round(br[b].mean(), 3), "| K27 大 切り上げ・同じ向き・たまり", d.loc[b & br, ["rise", "same", "pool"]].mean().round(3).to_dict())
