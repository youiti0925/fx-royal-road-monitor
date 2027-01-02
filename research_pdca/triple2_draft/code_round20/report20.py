"""round20 の数の表(variants.csv / monthly.csv / scenes_*.csv / targets.csv / counts.md)。勝ち負けは計算しない。"""
import numpy as np
import pandas as pd

import legwave as W
import run20 as R

ORDER, MONTHS, YEARS = R.ORDER, R.MONTHS, R.YEARS
TARGET = {"a": "(a) 今の波の先", "b": "(b) 型の値幅", "c": "(c) 近い強い線", "ab": "(a)か(b)の遠い方"}


def head(cols):
    return ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]


def line(xs):
    return "| " + " | ".join(str(x) for x in xs) + " |"


def med(x):
    return round(float(x.median()), 1) if len(x) else "—"


NUMBERS = [
    ("利確÷損切り 2.0以上、2.0未満は取引しない", "資料", "CORE K56"),
    ("利確は型の値幅、または近い反対側の強い線", "資料", "CORE K57"),
    ("(b) 型の値幅 = ネック + (ネック − 型の一番端)", "資料(値幅の考え) + AIの仮定(端の取り方)", "CORE K57"),
    ("(c) 強い線 = 波の足の確定した山(谷)、左右5本、今の波の先も1つ、期間の初めから全部", "AIの仮定", "資料は「主要な」の決め方を書いていない"),
    ("参考: (c) の山を直近250本から", "AIの仮定", ""),
    ("上の足も同じ向き(T2 i)", "AIの仮定", "今回の指示の案"),
    ("山3つ・谷3つが続けて切り上げ/切り下げ(T2 ii)", "AIの仮定", "今回の指示の案"),
    ("脚の半分より多くが波の足1本なら使わない(T2 iii)。1本の大きさは脚の中の値幅", "AIの仮定", "今回の指示の案"),
    ("待つ12本(入る足)", "調べて決めた(12) + AIの仮定(端から数える)", "先生の図の一番短い形"),
    ("元の27本、左の試しが端側3分の1", "AIの仮定", "round14〜16"),
    ("抜けは 0.3 ATR 超", "資料", "CORE K28"),
    ("二番底の高さの差 ATR×0.5 以内", "資料", "CORE K34"),
    ("損切りは型の端の少し外、ATR×0.5", "所有者", "M164 Q6。入る足の ATR にしたのは AIの仮定"),
    ("右の肩がネックから「ネック〜端」の3分の1以上離れる", "AIの仮定", "round14/15"),
    ("大きい抜け足(ATR×2、ネックから ATR×1)は戻りを待つ", "AIの仮定", "round15/16"),
    ("戻り: 0.3 ATR まで戻る・2回まで・24本まで", "資料(0.3〜1.0、1〜2回 K43) + AIの仮定(24本)", ""),
    ("週の始まりから6時間は使わない、足の間3時間超のすきま", "AIの仮定", "round15/17"),
    ("形の長さ 12〜136本", "調べて決めた", "先生の図"),
    ("ネックの山谷は左右3本、2回の試しは6本以上離れる", "AIの仮定", "round13"),
    ("帯 38.2〜61.8%", "AIの仮定", "資料 K31 は 50〜61.8%。ここは広い"),
    ("脚の高さ ATR×3、波の山谷は左右5本", "AIの仮定", "round18"),
    ("19回目の絵の組: 1.5倍、流れのわずかな物を外す(ATR×0.5)", "AIの仮定", "1.5倍は資料に合わない"),
    ("1分足: 端から1時間以上、損切り10pips以上(T4)", "AIの仮定", "今回の指示の案"),
    ("ドル円、2022-01〜2025-06", "今回の指示", ""),
]


def main():
    data = {n: R.load(n) for n in ORDER}
    stats, months = [], []
    for n in ORDER:
        for key, label, *_ in R.VARIANTS:
            d = data[n]["res"][key]
            f = W.firsts(d)
            vc = f.time.str[:7].value_counts()
            per = [int(vc.get(m, 0)) for m in MONTHS]
            stats.append(dict(ladder=n, variant=key, label=label, scenes=len(f), entries=len(d), per_month=round(len(f) / len(MONTHS), 2),
                              **{"y" + y: int(f.time.str[:4].eq(y).sum()) for y in YEARS}, zero_months=sum(x == 0 for x in per),
                              buy=int((f.side == "long").sum()), sell=int((f.side == "short").sum()), stop_pips=med(f.stop_pips),
                              stop_under10=int((f.stop_pips < 10).sum()), target_pips=med(f.target_pips), target_over_stop=med(f.rr1)))
            months += [dict(ladder=n, variant=key, month=m, scenes=x) for m, x in zip(MONTHS, per)]
        pd.concat([data[n]["res"][k].assign(ladder=n, variant=k) for k in ("PIC19", "R19", "BASE20", "BASE20ii", "B20_a", "B20_ab", "B20_noT2", "B20_T4")]
                  ).to_csv(W.OUT / f"scenes_{n}.csv", index=False, encoding="utf-8-sig")
    t, m = pd.DataFrame(stats), pd.DataFrame(months)
    t.to_csv(W.OUT / "variants.csv", index=False, encoding="utf-8-sig")
    m.to_csv(W.OUT / "monthly.csv", index=False, encoding="utf-8-sig")
    tg = []
    for n in ORDER:
        for (ctx, k), (allc, ok) in data[n]["cand"].items():
            a, p = W.firsts(allc), W.firsts(ok)
            tg.append(dict(ladder=n, context=ctx, target=k, candidate_scenes=len(a), pass_scenes=len(p),
                           median_target_pips_all=med(a.target_pips), median_target_pips_pass=med(p.target_pips),
                           median_stop_pips=med(a.stop_pips), median_ratio_all=round(float(a.rr1.median()), 2) if len(a) else "—",
                           under10pips_all=int((a.target_pips < 10).sum())))
    tg = pd.DataFrame(tg)
    tg.to_csv(W.OUT / "targets.csv", index=False, encoding="utf-8-sig")

    g = t.set_index(["ladder", "variant"])
    L = ["# 20回目の数(勝ち負けは計算していない)", "",
         "ドル円、2022-01 から 2025-06(42か月)。所有者は未確認。場面 = 同じ脚(同じ始まり)は1つ。どの計算も判断の足まで。",
         "土台と19回目の絵の組は、5つの組とも19回目の行と同じになることを確かめた(run20.py run の中)。", "",
         "組: " + "、".join(R.NAME[n] for n in ORDER), "",
         "## 1. 場面の数(かっこは月あたり)", "",
         "1つずつの行は「土台」にその1つだけを入れた物。T4 は1分足の組のための決まりだが、ほかの組にも当てた数を並べた。", ""]
    L += head(["版"] + list(ORDER))
    for key, label, *_ in R.VARIANTS:
        L.append(line([label] + [f"{g.scenes[n, key]} ({g.per_month[n, key]})" for n in ORDER]))
    L += ["", "組どうしは同じ波を見ているので、足し算しないこと。", "",
          "## 2. 年ごと(2022/2023/2024/2025は6月まで)と、場面が0の月", ""]
    L += head(["版"] + list(ORDER))
    for key, label, *_ in R.VARIANTS:
        L.append(line([label] + [f"{g.y2022[n, key]}/{g.y2023[n, key]}/{g.y2024[n, key]}/{g.y2025[n, key]}、0の月{g.zero_months[n, key]}" for n in ORDER]))
    L += ["", "## 3. 月ごと", ""]
    for key in ("BASE20", "BASE20ii", "B20_a"):
        L += ["", "### " + R.VLABEL[key], ""] + head(["組", "年"] + [f"{i}月" for i in range(1, 13)])
        for n in ORDER:
            x = m[(m.ladder == n) & (m.variant == key)].set_index("month").scenes
            for y in YEARS:
                L.append(line([n, y] + [x.get(f"{y}-{i:02d}", "—") for i in range(1, 13)]))
    L += ["", "全部の版の月ごとは monthly.csv。", "", "## 4. 利確の置き方(T1)", "",
          "欄は「2倍以上の場面 / 候補の場面、利確の幅の真ん中pips(候補全部)、比の真ん中」。候補 = 利確の比を見る前まで通った場面。", ""]
    for ctx, title in (("R19", "土台の決まりの上で"), ("BASE20", "BASE20 の決まりの上で")):
        L += ["", "### " + title, ""] + head(["利確"] + list(ORDER))
        for k, name in TARGET.items():
            cells = []
            for n in ORDER:
                r = tg[(tg.ladder == n) & (tg.context == ctx) & (tg.target == k)].iloc[0]
                cells.append(f"{r.pass_scenes}/{r.candidate_scenes}、{r.median_target_pips_all}pips、{r.median_ratio_all}倍")
            L.append(line([name] + cells))
    L += ["", "## 5. 中身", ""]
    L += head(["版", "組", "場面", "買い/売り", "損切り(中央)", "10pips未満", "利確(中央)", "比(中央)"])
    for key in ("PIC19", "R19", "BASE20", "B20_a", "B20_T4"):
        for n in ORDER:
            r = g.loc[(n, key)]
            L.append(line([R.VLABEL[key], n, r.scenes, f"{r.buy}/{r.sell}", r.stop_pips, r.stop_under10, r.target_pips, r.target_over_stop]))
    L += ["", "## 6. 同じ脚の2回目の形(T5。参考の数だけ)", "",
          "BASE20 の1回目の後、同じ始まりの脚の帯の中でもう1つ形ができて、同じ決まりを通った数。1回目の結果は見ていない。", ""]
    L += head(["組", "BASE20の場面", "後でできた形", "うち2倍以上(近い強い線)"])
    for n in ORDER:
        x = data[n]["t5"]
        L.append(line([n, x["scenes"], x["later_shapes"], x["later_shapes_rr2"]]))
    L += ["", "## 7. 数字の出どころ", ""] + head(["数字・決まり", "種類", "元"]) + [line(x) for x in NUMBERS]
    L += ["", "## 8. 注意", "",
          "- (b) 型の値幅は、二番底・二番天井では2倍にならない作り(利確の幅は型の高さより小さく、損切りの幅は型の高さより大きい)。三尊の形だけ、右肩の損切りが近い時に2倍を超える。",
          "- (c) は今の波の先より遠くならない(今の波の先も線の1つなので)。(c) で通る場面は (a) 以下。",
          "- 「近い強い線」を「左右5本の山なら全部」にしたのは AIの仮定。資料の言葉は「主要な」で、ここは所有者に聞く所。",
          "- (c) は期間の初めから全部の山を見るので、2022年は見える山が少ない。",
          "- 資料 K28 の「次の足も同じ向き」は、19回目と同じで入っていない。",
          "- T5 の数え方は19回目の入りの作り(同じ底では1回だけ)の外で別に数えた物。場面の表には入れていない。",
          "- 勝ち負け、利確や損切りに届いたかは、一切計算していない。"]
    L += ["", "## 9. 落ちた場面の絵(plain20.py。全部の組を時刻の順に並べて等間隔)", ""]
    L += head(["絵の名前の頭", "何か", "全部の数", "描いた数"])
    pic = pd.read_csv(W.OUT / "pictures.csv", encoding="utf-8-sig")
    for k, what in (("DROP_LAST2", "19回目の土台では最後の2段で落ち、BASE20 に残る"),
                    ("DROP_TREND", "BASE20 の流れの2つ(i)(iii)で落ちる"),
                    ("DROP_TARGET", "利確を脚の端にすれば残るが、近い強い線だと落ちる(追加で描いた)")):
        x = pic[pic["set"] == k]
        L.append(line([k, what, int(x.scenes_in_set.iloc[0]), len(x)]))
    L += ["", "場面の数は組ごとの場面の足し算(同じ時刻の場面が2つの組に入ることがある)。"]
    (W.OUT / "counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:60]))
    print(tg[tg.context == "BASE20"].to_string(index=False))
