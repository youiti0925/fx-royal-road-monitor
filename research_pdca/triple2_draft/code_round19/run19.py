"""使い方: python run19.py run <段>  (段ごと) / python run19.py report。勝ち負けは計算しない。
python run19.py repro <段> = 切り替えを全部 round18 と同じにして round18 の場面の行と同じか(S1〜S4)。"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import legwave as W
F = W.F

MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
YEARS = ("2022", "2023", "2024", "2025")
ORDER = ("S1", "S2", "S3", "S4", "S5", "S6")
NAME = {"S1": "S1 波=1時間足→入る=5分足(上=4時間足)", "S2": "S2 波=30分足→5分足(上=4時間足)",
        "S3": "S3 波=15分足→1分足(上=1時間足)", "S4": "S4 波=1時間足→1分足(上=4時間足)",
        "S5": "S5 波=4時間足→5分足(上=日足)", "S6": "S6 波=1時間足→15分足(上=4時間足)"}
# 版: (入りの決まりの切り替え, chosen の引数)。round18 以外はすべて「損切りを先に越えた物は使わない」が入る
V1, V4 = {"w1": 12}, {"r2": False}
VARIANTS = [
    ("R18", "18回目のまま(穴を直す前)", {}, dict(hole=False)),
    ("BASE", "基本(18回目+穴を直す)", {}, {}),
    ("V1", "V1 待つ12本", V1, {}),
    ("V2", "V2 損切りを近い方に", {}, dict(v2=True)),
    ("V3_15", "V3 利確÷損切り1.5以上", {}, dict(rr=1.5)),
    ("V3_10", "V3 利確÷損切り1以上", {}, dict(rr=1.0)),
    ("V4", "V4 大きい足でもすぐ入る", V4, {}),
    ("V5", "V5 帯を78.6%まで", {}, dict(zone="wide")),
    ("TREND", "流れの強さを足す", {}, dict(strong=True)),
    ("V14", "V1+V4(2以上)", dict(V1, **V4), {}),
    ("V14_15", "V1+V4(1.5以上)", dict(V1, **V4), dict(rr=1.5)),
    ("V14_10", "V1+V4(1以上)", dict(V1, **V4), dict(rr=1.0)),
    ("V145", "V1+V4+V5(2以上)", dict(V1, **V4), dict(zone="wide")),
    ("V145_15", "V1+V4+V5(1.5以上)", dict(V1, **V4), dict(rr=1.5, zone="wide")),
    ("PIC", "絵の組: V1+V4、1.5以上、流れの強さ", dict(V1, **V4), dict(rr=1.5, strong=True)),
]
VLABEL = {k: v for k, v, _, _ in VARIANTS}
# 外して数える決まり: (名前, 切り替える入りの決まり, chosen で切り替える物)
RULES = [("端から27本待つ", ("w1",), ()), ("左の試しが端側3分の1", ("third",), ()), ("右の肩がネックから離れる", ("r1",), ()),
         ("抜けた足が大きい/遠い時は戻りを待つ", ("r2",), ()), ("戻りの入りはネックの近く", ("w2",), ()),
         ("週末の決まり", ("r3",), ("gap",)), ("抜けは0.3ATR", ("brk",), ()), ("形の長さ12〜136本", ("span",), ()),
         ("最初の抜けだけ", ("first",), ()), ("損切りを先に越えていない(今回の直し)", (), ("hole",)),
         ("利確÷損切り2以上", (), ("rr",))]


def pkl(name):
    return F.CACHE / f"res19_{name}.pkl"


def scene_count(ev, **kw):
    return len(W.firsts(W.chosen(ev, **kw)))


def funnel(L):
    """形ができた脚 → 決まりを全部外した入り → 1つだけ/1つ以外を足した時の脚の数。帯は38.2〜61.8%。"""
    lo, hi = W.ZONES["base"]
    raw, shaped18 = set(), set()
    for s in (1, -1):
        cache = L.cache[s]
        for seg, t, j, p, i0, e5, low, tall, trend, strong, ret in L.recs[s]:
            if not (tall and trend and lo <= ret <= hi):
                continue
            if t not in cache:
                cache[t] = W.geometry(L.D[s], low, e5, t)
            g = cache[t]
            if g is not None:
                raw.add((s, p))
                if g[5] and g[6]:
                    shaped18.add((s, p))
    memo = {}

    def legs(on):
        state = {k: (W.FULL[k] if k in on else W.OFF[k]) for k in W.FULL}
        key = tuple(state.values())
        if key not in memo:
            memo[key] = L.events(state)
        return scene_count(memo[key], gap="gap" in on, hole="hole" in on, rr=2.0 if "rr" in on else None)

    everything = {x for _, a, b in RULES for x in a + b}
    none, full = legs(set()), legs(everything)
    stages = lambda s: sum(1 for k in L.stages if k[0] == "base" and k[1] == s)
    rows = []
    for label, a, b in RULES:
        mine = set(a + b)
        only, but = legs(mine), legs(everything - mine)
        rows.append(dict(ladder=L.name, rule=label, legs=stages("legs"), tall=stages("tall"), trend=stages("trend"),
                         zone=stages("zone"), shape_raw=len(raw), shape_with_third_r1=len(shaped18), no_rules=none,
                         only_this=only, removed_alone=none - only, all_but_this=but, all_rules=full,
                         removed_last=but - full))
    return rows, dict(entry_rules=legs(everything - {"rr"}), full=full)


def run(name):
    P = F.params()
    L = W.Ladder(P, F.all_bars(P), name)
    ev_memo, res = {}, {}
    for key, _, flags, opt in VARIANTS:
        k = tuple(sorted(flags.items()))
        if k not in ev_memo:
            ev_memo[k] = L.events(flags)
        d = W.chosen(ev_memo[k], **opt)
        d.insert(1, "ladder", name)
        d.insert(2, "variant", key)
        res[key] = d
    fr, extra = funnel(L)
    assert extra["full"] == len(W.firsts(res["BASE"])), "funnel と基本の数が違う"
    with open(pkl(name), "wb") as f:
        pickle.dump(dict(res=res, v14_all=W.chosen(ev_memo[tuple(sorted(dict(V1, **V4).items()))], rr=None), funnel=fr, extra=extra, recs=L.recs, stages=L.stages), f)
    print(name, {k: len(W.firsts(v)) for k, v in res.items()}, extra, flush=True)


def load(name):
    with open(pkl(name), "rb") as f:
        return pickle.load(f)


def repro(name):
    P = F.params()
    L = W.Ladder(P, F.all_bars(P), name)
    d = W.chosen(L.events(), hole=False)
    old = pd.read_csv(W.OUT.parent / "round18" / f"scenes_{name}.csv", encoding="utf-8-sig")
    cols = ["side", "kind", "i", "time", "entry", "stop", "rr1", "start_p", "end_i", "low_i", "neck_i", "test1_i", "low2_i"]
    same = len(old) == len(d) and all((old[c].values == d[c].values).all() for c in cols)
    print(name, "round18 と同じ行:", bool(same), "行", len(old), len(d))


def stat(name, key, d):
    f = W.firsts(d)
    month = f.time.str[:7].value_counts()
    per = [int(month.get(m, 0)) for m in MONTHS]
    med = lambda x: round(float(x.median()), 2) if len(x) else np.nan
    r = dict(ladder=name, variant=key, label=VLABEL[key], scenes=len(f), entries=len(d), per_month=round(len(f) / len(MONTHS), 2),
             **{"y" + y: int(f.time.str[:4].eq(y).sum()) for y in YEARS}, zero_months=sum(x == 0 for x in per),
             max_month=max(per), buy=int((f.side == "long").sum()), sell=int((f.side == "short").sum()),
             stop_pips=med(f.stop_pips), stop_min=round(float(f.stop_pips.min()), 1) if len(f) else np.nan,
             stop_under5=int((f.stop_pips < 5).sum()), stop_under10=int((f.stop_pips < 10).sum()),
             target_pips=med(f.target_pips), target_over_stop=med(f.rr1), hours=med(f.hours))
    return r, per


def report():
    stats, months, funnels, data = [], [], [], {}
    for name in ORDER:
        data[name] = load(name)
        funnels += data[name]["funnel"]
        for key, *_ in VARIANTS:
            r, per = stat(name, key, data[name]["res"][key])
            stats.append(r)
            months += [dict(ladder=name, variant=key, month=m, scenes=n) for m, n in zip(MONTHS, per)]
        pd.concat([data[name]["res"][k] for k in ("BASE", "V14", "V14_15", "V145", "PIC")]).to_csv(
            W.OUT / f"scenes_{name}.csv", index=False, encoding="utf-8-sig")
    t = pd.DataFrame(stats)
    fu = pd.DataFrame(funnels)
    m = pd.DataFrame(months)
    t.to_csv(W.OUT / "variants.csv", index=False, encoding="utf-8-sig")
    fu.to_csv(W.OUT / "funnel.csv", index=False, encoding="utf-8-sig")
    m.to_csv(W.OUT / "monthly.csv", index=False, encoding="utf-8-sig")
    g = lambda n, k: t[(t.ladder == n) & (t.variant == k)].iloc[0]
    head = lambda cols: ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    line = lambda xs: "| " + " | ".join(str(x) for x in xs) + " |"
    L = ["# 19回目の数(勝ち負けは計算していない)", "",
         "ドル円、2022-01 から 2025-06(42か月)。所有者は未確認。場面 = 同じ脚(同じ始まり)は1つ。どの計算も判断の足まで。", "",
         "組: " + "、".join(NAME[n] for n in ORDER), "",
         "## 1. 脚が場面になるまで(基本。帯38.2〜61.8%)", ""]
    L += head(["段"] + list(ORDER))
    for col, label in (("legs", "脚"), ("tall", "高さがATR×3以上"), ("trend", "流れも合う"), ("zone", "帯に来た"),
                       ("shape_raw", "2回の試しとネックができた"), ("shape_with_third_r1", "うち左の試し・右の肩の決まりも満たす"),
                       ("no_rules", "決まりを全部外すとネックを終値で越えた")):
        L.append(line([label] + [fu[fu.ladder == n][col].iloc[0] for n in ORDER]))
    L.append(line(["入りの決まりを全部満たした"] + [data[n]["extra"]["entry_rules"] for n in ORDER]))
    L.append(line(["利確÷損切り2以上(場面)"] + [data[n]["extra"]["full"] for n in ORDER]))
    L += ["", "## 2. 決まり1つずつ(脚の数)", "",
          "「単独」= 決まりを全部外した状態にその1つだけ入れると減る数。「最後」= ほかを全部入れた状態で、その1つを足すと減る数。",
          "マイナスは、その決まりがあると後の入りが選ばれて、かえって増えるという意味。欄は 単独 / 最後。", ""]
    L += head(["決まり"] + list(ORDER))
    for label, _, _ in RULES:
        x = fu[fu.rule == label].set_index("ladder")
        L.append(line([label] + [f"{x.removed_alone[n]} / {x.removed_last[n]}" for n in ORDER]))
    L += ["", "## 3. 版ごとの場面の数(かっこは月あたり)", ""]
    L += head(["版"] + list(ORDER))
    for key, label, *_ in VARIANTS:
        L.append(line([label] + [f"{g(n, key).scenes} ({g(n, key).per_month})" for n in ORDER]))
    L += ["", "## 4. 年ごとの場面の数(2022 / 2023 / 2024 / 2025は6月まで)、0の月", ""]
    L += head(["版"] + list(ORDER))
    for key, label, *_ in VARIANTS:
        L.append(line([label] + [f"{g(n, key).y2022}/{g(n, key).y2023}/{g(n, key).y2024}/{g(n, key).y2025}、0の月{g(n, key).zero_months}"
                                 for n in ORDER]))
    L += ["", "## 5. 月ごと(絵の組)", ""]
    L += head(["組", "年"] + [f"{i}月" for i in range(1, 13)])
    for n in ORDER:
        x = m[(m.ladder == n) & (m.variant == "PIC")].set_index("month").scenes
        for y in YEARS:
            L.append(line([n, y] + [x.get(f"{y}-{i:02d}", "—") for i in range(1, 13)]))
    L += ["", "全部の版の月ごとは monthly.csv。", "", "## 6. 利確と損切りの比(V3。場面の数の内訳)", ""]
    L += head(["元の版", "比"] + list(ORDER))
    for base, k15, k10 in (("BASE", "V3_15", "V3_10"), ("V14", "V14_15", "V14_10")):
        L.append(line([VLABEL[base], "2以上"] + [g(n, base).scenes for n in ORDER]))
        L.append(line([VLABEL[base], "1.5〜2で増える分"] + [g(n, k15).scenes - g(n, base).scenes for n in ORDER]))
        L.append(line([VLABEL[base], "1〜1.5で増える分"] + [g(n, k10).scenes - g(n, k15).scenes for n in ORDER]))
    L += ["", "(127%の線は参考の列 ext127 と絵の薄い点線だけ。数える決まりには使っていない。)", "",
          "## 7. V2 の損切り幅(同じ入り(V1+V4、比は問わない。脚ごとに最初の1回)で比べる。pips)", ""]
    L += head(["組", "入り", "今の損切り(中央)", "V2(中央)", "今 5pips未満", "今 10pips未満", "V2で近くなった", "V2を5pipsで止めた", "V2 10pips未満"])
    for n in ORDER:
        ev = data[n]["v14_all"]
        f = W.firsts(ev)
        L.append(line([n, len(f), round(f.stop_pips.median(), 1), round(f.stop_v2_pips.median(), 1), int((f.stop_pips < 5).sum()),
                       int((f.stop_pips < 10).sum()), int(f.v2_uses_dip.sum()), int(f.v2_floored.sum()), int((f.stop_v2_pips < 10).sum())]))
    L += ["", "## 8. 中身(絵の組)", ""]
    L += head(["組", "場面", "入る回数", "買い/売り", "損切り(中央)", "最小", "5pips未満", "10pips未満", "利確(中央)", "比(中央)", "端から(時間)"])
    for n in ORDER:
        r = g(n, "PIC")
        L.append(line([n, r.scenes, r.entries, f"{r.buy}/{r.sell}", r.stop_pips, r.stop_min, r.stop_under5, r.stop_under10,
                       r.target_pips, r.target_over_stop, r.hours]))
    L += ["", "## 9. 数字の出どころ", ""]
    L += head(["数字", "種類", "元"])
    for row in NUMBERS:
        L.append(line(row))
    L += ["", "## 10. 資料とのずれ・注意", ""] + ["- " + x for x in NOTES]
    (W.OUT / "counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


NUMBERS = [
    ("利確÷損切り 2.0以上", "資料", "CORE K56(2.0未満は取引しない)"),
    ("利確÷損切り 1.5、1.0", "AIの仮定", "K56 と合わない。数を見るだけ"),
    ("抜けは 0.3 ATR 超", "資料", "CORE K28"),
    ("損切りは型の端の少し外、ATR×0.5", "所有者", "M164 Q6。どの足のATRかは未決(入る足にした: AIの仮定)"),
    ("二番底の高さの差 ATR×0.5 以内", "資料", "CORE K34"),
    ("形の長さ 12〜136本", "調べて決めた", "先生の図の形の長さ"),
    ("待つ27本", "AIの仮定", "round16。目で分かれた本数"),
    ("待つ12本(V1)", "調べて決めた(12) + AIの仮定(端から数える)", "先生の図の一番短い形"),
    ("帯 38.2〜61.8%", "AIの仮定", "資料 K31 は 50〜61.8%。ここは広い"),
    ("帯 38.2〜78.6%(V5)", "AIの仮定", "78.6% は資料 K53 の崩れる位置"),
    ("脚の高さ ATR×3、山谷の左右5本", "AIの仮定", "round18"),
    ("ネックの山谷は左右3本、2回の試しは6本以上離れる", "AIの仮定", "round13"),
    ("左の試しが端側3分の1、右の肩の高さ3分の1", "AIの仮定", "round14/15"),
    ("大きい足 ATR×2、ネックから ATR×1、戻りは ATR×1 以内", "AIの仮定", "round15/16"),
    ("戻り: 0.3 ATR 離れて、0.3 ATR まで戻る、2回まで、24本まで", "資料(0.3〜1.0・1〜2回 K43) + AIの仮定(24本)", ""),
    ("週の始まりから6時間、足の間3時間超のすきま", "AIの仮定", "round15/17"),
    ("損切りの下限 5pips(V2、M1/M5で入る組)", "AIの仮定", "今回の指示の案"),
    ("V2 の「押しの底」の決め方", "AIの仮定", "抜けた足の手前の一番近い小さい底。戻りの入りは戻りの底。損切りは近い方"),
    ("利確=脚の端", "AIの仮定", "資料 K57 は型の値幅か近い強い線"),
    ("127%の線(参考)", "AIの仮定", "資料に無い"),
    ("流れの強さ: 直近の山2つ・谷2つの差が波の足のATR×0.5以上", "AIの仮定", "今回の指示の案"),
    ("S5 の中くらいの足=1時間足、S6=30分足", "AIの仮定", "絵と左の試しの決まりに使う"),
    ("ドル円、2022-01〜2025-06", "今回の指示", ""),
]
NOTES = [
    "5pipsの下限は V2 だけ。今の損切りには下限が無く、絵の組でも S3 と S4 に 5pips未満の場面がある(第8節)。",
    "資料 K28 の「次の足も同じ向き」は、この入り方(round13 からの流れ)には入っていない。今回も入れていない。",
    "V2 の損切りは、所有者の「型の端の少し外」(M164)とは違う位置。使うなら所有者の決定が要る。",
    "1.5倍・1倍は資料 K56(2倍未満はしない)に合わない。",
    "利確の「脚の端」は「すぐ抜ける」に合わせた案。所有者は未確認。",
    "組どうしは同じ波を見ている物があり、場面は重なる。足し算しないこと。",
    "勝ち負け、利確や損切りに届いたかは、一切計算していない。",
]


if __name__ == "__main__":
    a = sys.argv[1:]
    W.OUT.mkdir(parents=True, exist_ok=True)
    if a[0] == "run":
        run(a[1])
    elif a[0] == "repro":
        repro(a[1])
    else:
        report()
