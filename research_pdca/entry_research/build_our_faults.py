"""our_measures.csv に、欠点の印と一言をつけて our_faults.csv を作る。勝ち負けは計算しない。
印のしきい値は AI の物差し(資料の根拠はまだ無い)。数字そのものは our_measures.csv にある。
"""
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
m = pd.read_csv(HERE / "our_measures.csv", encoding="utf-8-sig")
sc = pd.read_csv(REPO / "research_pdca/triple2_draft/round4/ai_off_scenes.csv", encoding="utf-8-sig").set_index("scene_id")
m["dow_h1_csv"] = [sc.loc[s, "dow_h1"] for s in m.scene_id]
m["dow_d_csv"] = [sc.loc[s, "dow_d"] for s in m.scene_id]
short = m.side == "売り"
hour = pd.to_datetime(m.time_japan).dt.hour
F = {
 "A_型が小さい(20pips未満)": m.pattern_pips < 20,
 "A2_型が短い(16本=80分以下)": m.pattern_bars <= 16,
 "A3_型が4時間足の1本分の半分より小さい": m.pattern_over_atr4 < 0.5,
 "B_型が5分足の本当の山谷より内側(5pips以上)": m.prior_extreme_beyond_pattern_pips >= 5,
 "C_追いかけ(ネックから型の45%以上離れて入る)": m.entry_past_neck_over_pattern_pct >= 45,
 "D_抜けてから18本=90分以上たって入る": m.bars_break_to_entry >= 18,
 "E_帯(50〜61.8%)に届いていない": m.entry_vs_band == "帯に届く前",
 "E2_帯から50pips以上はなれている": m.entry_to_band_pips >= 50,
 "F_戻りが一度70%より深く入った後": m.retrace_deepest_pct > 70,
 "G_4時間足が直前3本で逆向きに1本分以上動いた": m.h4_last3_against_over_atr4 >= 1.0,
 "H_1時間足の向きが逆(csvの印)": (short & (m.dow_h1_csv == "上昇")) | (~short & (m.dow_h1_csv == "下降")),
 "I_波が小さい(300pips未満 か 4時間足10本以下)": (m.wave_pips < 300) | (m.wave_h4_bars <= 10),
 "J_転換の線の所で入っていない(線なし か 48pips以上先)": m.entry_to_flip_pips.isna() | (m.entry_to_flip_pips >= 48),
 "K_損切りが型の一番外より内側": m.stop_inside_pattern,
 "K2_損切りが12pips以下": m.stop_pips <= 12,
 "L_利確が損切りの5倍以上": m.target_over_stop >= 5,
 "L2_利確が型の高さの5倍以上": m.target_over_pattern >= 5,
 "L3_利確の線が絵に入らない": ~m.target_in_picture,
 "M_朝5時〜9時前(日本時間)": (hour >= 5) & (hour < 9),
}
for k, v in F.items():
    m[k] = v.astype(int)
dup = {11: "3番と同じ(時刻も値段も同じ)", 20: "4番と同じ", 21: "5番と同じ", 7: "6番と同じ型(25分後)", 13: "12番と同じ底(10分後)"}
m["N_重複"] = [dup.get(n, "") for n in m.number]
# 目で見た判断(絵を開いて書いた。数字で確かめていない物は「目」と書く)
eye = {
 6: "目: 4時間足は3週間ずっと安値と高値を切り上げている。上げている最中に売っている",
 7: "目: 6番と同じ。上げている最中の売り", 8: "目: 6番と同じ。上げている最中の売り",
 9: "目: 6番と同じ。帯の上に出たり入ったりの横ばい",
 16: "目: 4時間足で直前の戻り高値を上に抜けた直後。下げの流れが続いていると言えない",
 4: "目: 月曜朝の窓(週末のすき間)で型が切れている", 20: "目: 月曜朝の窓で型が切れている",
 23: "目: 4時間足は何日も横ばい。波も帯も絵でほとんど見えない",
 19: "目: 波が1日分しかなく、帯が線1本の細さ",
 12: "目: 4時間足は急落(1本で帯を突き抜けた)の直後", 13: "目: 12番と同じ", 14: "目: 12番と同じ",
}
m["目で見たこと"] = [eye.get(n, "") for n in m.number]
say = {
 1: "5分足は一本調子の上げで、型は山の後の小さい棚(10pips・80分)。ネックを7pips抜けた先で売っており、型の高さの7割ぶん追いかけている。転換の線は48pips上。",
 2: "値段は帯を一度つけて落ちた後で、帯から169pips下。そこで9pips・60分の小さい山2つを売っている。帯でも転換の線でもない所。",
 3: "帯から66pips下。型の山は5分足の本当の高値より23pips低く、ネックを抜けて90分横ばいの後に入る。損切り(11.8pips)は型の頭より内側。4時間足は直前3本で95pips上げている。",
 4: "4時間足は大きい陽線1本で帯に飛び込んだ直後で、止まった形がない。5分足の型は13pipsで、月曜朝の窓で切れている。抜けてから2時間後に入る。",
 5: "ネックが右下がりの斜め線で、頭から36pips落ちた後の安値を売っている。損切りは頭より内側。利確は91pipsで絵の外。",
 6: "4時間足は3週間上げ続けている最中。5分足は12pips・50分の山2つで、長い陰線の先(ネックから7.5pips下)で売っている。",
 7: "6番と同じ型を25分後にもう一度売っている。利確は損切りの7倍(115pips)で絵の外。",
 8: "6番と同じ上げの最中。型の山は5分足の高値より7pips低い所の小さい戻り(14pips・70分)。利確は絵の外。",
 9: "三尊の左肩が4本ぶんしかなく形がいびつ。抜けて2時間半後に入り、損切りは44pipsと広いのに頭より内側。4時間足は帯の上で横ばい。",
 10: "帯から67pips下(帯に届いた後に落ちた所)。右上がりのネックを下から触った所で売り、利確は176pips(損切りの7.8倍)で絵の外。",
 11: "3番と同じ入り方(時刻も値段も同じ)。波の取り方を変えただけで帯の中になった。欠点は3番と同じ。",
 12: "急落の後の小さい戻りの中の底2つ(19pips・45分)。本当の安値より32pips上。ネックを12pips抜けた陽線の先で買い、利確は381pips(損切りの11.5倍)。",
 13: "12番と同じ底を10分後にもう一度。ネックが右下がりの斜め線で、線から38pips(型の2倍)離れて買っている。利確は380pips。",
 14: "逆三尊の形はあるが、ひげの長い足が多く、急落直後。損切りは頭より内側、利確は368pips(損切りの16倍)。",
 15: "帯にまだ8pips届いていない。4時間足は直前3本で153pips上げていて、戻りが止まっていない。波は4時間足10本ぶんの短い下げ。5分足の型自体は上げの天井にできている。",
 16: "5分足はすでに下げた後で、その途中の小さい戻り(12pips・50分)を売っている。本当の高値は46pips上。4時間足は戻り高値を上に抜けた直後。転換の線は782pips先。",
 17: "横ばいの中の13pipsの型。本当の高値は17pips上。損切り9.8pips、利確23pipsと全部が小さい。4時間足は直前3本で81pips上げている。",
 18: "5分足は底から上げた後の高い所の小休止(15pips)。本当の安値は45pips下。ネックを9pips抜けた陽線の先で買っている。波は270pipsと小さい。",
 19: "波が116pips・4時間足5本しかなく、帯の幅が14pips。型(16pips)が帯と同じ大きさ。抜けて2時間半後、大きい陰線で落ちてきた所で買っている。",
 20: "4番と同じ(時刻も値段も同じ)。",
 21: "5番と同じ(時刻も値段も同じ)。",
 22: "ひげだらけの80分の三尊。本当の高値は9pips上。長い陰線の先(ネックから11.5pips下)で売り、損切りは頭より内側。波は4時間足5本の急落。",
 23: "型の高さが5.6pips。波は97pipsで、戻りは一度98%まで戻っている(波が消えている)。何日も横ばいの中で、陽線1本の先を買っている。",
 24: "4時間足は直前3本で175pips上げ(1本分の3倍)、帯に着いたばかりで止まった形がない。5分足の型は18pips・80分。型の場所自体は上げの天井。",
}
m["一言"] = [say[n] for n in m.number]
m.to_csv(HERE / "our_faults.csv", index=False, encoding="utf-8-sig")
print("場面", len(m))
for k in F:
    print(f"{k}\t{int(m[k].sum())}\t" + " ".join(str(n) for n in m.number[m[k] == 1]))
m["n_faults"] = m[list(F)].sum(axis=1)
print(m[["number", "n_faults"]].T.to_string())
u = m[~m.number.isin([11, 20, 21])]
print("重ならない入り方", len(u))
for k in F:
    print(f"U {k}\t{int(u[k].sum())}")
core = ["A_型が小さい(20pips未満)","B_型が5分足の本当の山谷より内側(5pips以上)","C_追いかけ(ネックから型の45%以上離れて入る)","D_抜けてから18本=90分以上たって入る","E_帯(50〜61.8%)に届いていない","G_4時間足が直前3本で逆向きに1本分以上動いた","I_波が小さい(300pips未満 か 4時間足10本以下)"]
print((m[core].sum(axis=1)).tolist())
print(m[["pattern_pips","pattern_bars","pattern_over_wave_pct","stop_pips","target_over_stop","entry_to_band_pips","pattern_over_atr4"]].describe().round(1).to_string())
