"""round21 の数の表。counts.md(数の部分)・variants.csv・monthly.csv。勝ち負けは計算しない。
python report21.py"""
import numpy as np
import pandas as pd

import entry21 as E

MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
YEARS = ("2022", "2023", "2024", "2025")
NAME = {"S1": "S1 1時間足の波→5分足", "S2": "S2 30分足の波→5分足", "S6": "S6 1時間足の波→15分足",
        "S7": "S7 15分足の波→5分足", "S5": "S5 4時間足の波→15分足", "S4": "S4 1時間足の波→1分足"}
BASE = ("z38", "ANY")


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def main():
    data = {n: E.load(n) for n in E.ORDER}
    var, mon = [], []
    for n in E.ORDER:
        for (z, rule), d in data[n]["res"].items():
            month = d.time.str[:7].value_counts().reindex(MONTHS, fill_value=0)
            legs = d.drop_duplicates(["side", "start_p"]) if len(d) else d
            var.append(dict(ladder=n, zone=E.ZLABEL[z], candle_rule=E.RULES[rule], scenes=len(d), per_month=round(len(d) / 42, 2),
                            scene_legs=len(legs), scene_legs_per_month=round(len(legs) / 42, 2), zero_months=int((month == 0).sum()),
                            **{"y" + y: int(d.time.str.startswith(y).sum()) for y in YEARS},
                            buys=int((d.side == "long").sum()), sells=int((d.side == "short").sum()),
                            stop_pips_median=round(float(d.stop_pips.median()), 1), target_pips_median=round(float(d.target_pips.median()), 1),
                            rr_median=round(float(d.rr.median()), 2), minutes_median=round(float(d.minutes.median())),
                            stop_under_10=int((d.stop_pips < 10).sum()), **data[n]["funnel"][z, rule]))
            mon += [dict(ladder=n, zone=E.ZLABEL[z], candle_rule=E.RULES[rule], month=m, scenes=int(v)) for m, v in month.items()]
    var, mon = pd.DataFrame(var), pd.DataFrame(mon)
    var.to_csv(E.OUT / "variants.csv", index=False, encoding="utf-8-sig")
    mon.to_csv(E.OUT / "monthly.csv", index=False, encoding="utf-8-sig")

    base = {n: data[n]["res"][BASE] for n in E.ORDER}
    out = ["## 1. 帯 × 足の決まり: 月あたりの場面(かっこは3年半の数)", ""]
    rows = []
    for z in E.ZONES:
        for rule in E.RULES:
            rows.append([E.ZLABEL[z], E.RULES[rule]] + [f"{len(data[n]['res'][z, rule]) / 42:.2f} ({len(data[n]['res'][z, rule])})" for n in E.ORDER])
    out += [table(["帯", "足の決まり"] + list(E.ORDER), rows), "", "組: " + "、".join(NAME[n] for n in E.ORDER),
            "組どうしは同じ波を見ているので足し算しない。", ""]

    out += ["## 2. どこで減るか(帯38.2〜61.8%、4種類のどれか。42か月の合計 / かっこは月あたり)", "",
            "「脚」= 波の始まりが同じもの1本。「押し」= その脚の先が新しくなるたびの戻り1回。", ""]
    f = {n: data[n]["funnel"][BASE] for n in E.ORDER}
    steps = [("脚", "legs"), ("脚: 流れが合う・高さ・急な1本でない", "trend"), ("脚: 帯まで戻った", "zone_legs"), ("押し: 帯まで戻った", "zone_pulls"),
             ("脚: 帯の中で反転の足が出た", "candle_legs"), ("押し: 反転の足が出た", "candle_pulls"), ("脚: 利確が2倍以上", "rr_legs"),
             ("押し: 利確が2倍以上 = 場面", "rr_pulls"), ("参考: 最初の1本だけ見て2倍未満なら見送った場合の場面", "first_only_rr")]
    out += [table(["段"] + list(E.ORDER), [[a] + [f"{f[n][k]} ({f[n][k] / 42:.1f})" for n in E.ORDER] for a, k in steps]), ""]
    rows = []
    for n in E.ORDER:
        c = base[n].groupby(["side", "start_p"]).size()
        rows.append([n, len(c), f"{c.mean():.2f}", int((c == 1).sum()), int((c == 2).sum()), int((c >= 3).sum()),
                     f"{f[n]['zone_pulls'] / max(f[n]['zone_legs'], 1):.2f}"])
    out += ["1本の脚で何回入るか:", "", table(["組", "場面がある脚", "1脚あたりの場面", "1回の脚", "2回", "3回以上", "帯まで戻った押し/脚"], rows), ""]

    out += ["## 3. 年ごとと、場面が0の月(基本)", ""]
    rows = []
    for n in E.ORDER:
        r = var[(var.ladder == n) & (var.zone == E.ZLABEL["z38"]) & (var.candle_rule == E.RULES["ANY"])].iloc[0]
        rows.append([n, r.y2022, r.y2023, r.y2024, r.y2025, r.zero_months, f"{r.buys}/{r.sells}"])
    out += [table(["組", "2022", "2023", "2024", "2025(6月まで)", "0の月(42中)", "買い/売り"], rows), ""]

    out += ["## 4. 月ごと(基本)", ""]
    for n in E.ORDER:
        m = base[n].time.str[:7].value_counts().reindex(MONTHS, fill_value=0)
        rows = [[y] + [m.get(f"{y}-{i:02d}", "—") for i in range(1, 13)] for y in YEARS]
        out += [f"### {NAME[n]}", "", table(["年"] + [f"{i}月" for i in range(1, 13)], rows), ""]

    out += ["## 5. 足の種類の割合(基本。1つの足が2種類のこともあるので合計は100%を超える)", ""]
    rows = []
    for n in E.ORDER:
        d = base[n]
        rows.append([n, len(d)] + [f"{d.types.str.split('+').map(lambda x: k in x).mean() * 100:.0f}%" for k in E.TYPES]
                    + [f"{(d.body_atr >= 1).mean() * 100:.0f}%", f"{(d.body_atr >= 2).mean() * 100:.0f}%", f"{d.range_atr.median():.2f}"])
    out += [table(["組", "場面", "ピンバー", "包み足", "はらみ上抜け", "大陽線/大陰線", "実体ATR×1以上", "ATR×2以上", "足の高さ÷ATR(中央)"], rows), ""]

    out += ["## 6. 中身(基本。中央は真ん中の値)", ""]
    rows = []
    for n in E.ORDER:
        d = base[n]
        rows.append([n, f"{d.stop_pips.median():.1f}", f"{d.target_pips.median():.1f}", f"{d.rr.median():.2f}", f"{d.minutes.median():.0f}",
                     f"{(d.stop_pips < 10).mean() * 100:.0f}%", f"{(d.bars_from_low <= 1).mean() * 100:.0f}%",
                     ("—" if n == "S7" else f"{d.mid_still_falling.mean() * 100:.0f}%"), f"{d.leg_pips.median():.0f}"])
    out += [table(["組", "損切りpips", "利確pips", "利確÷損切り", "押しの底から入るまで(分)", "損切り10pips未満",
                   "底から1本以内で入る", "中くらいの足がまだ下げ中(印)", "脚の大きさpips"], rows), "",
            "「中くらいの足がまだ下げ中」= 中くらいの足の直近の閉じた足が陰線で、脚の先より後の一番安い所を更新している(売りは逆)。決まりには使っていない。"
            " S7 は中くらいの足が入る足と同じ5分足なので出していない。", ""]

    u = pd.concat([base[n].assign(ladder=n) for n in E.ORDER]).sort_values("time")
    rows = []
    for label, group in (("S1+S7+S6", ("S1", "S7", "S6")), ("6組全部", E.ORDER)):
        count = 0
        for side, g in u[u.ladder.isin(group)].groupby("side"):
            t = pd.to_datetime(g.time)
            last = None
            for x in t:
                if last is None or x - last > pd.Timedelta("1h"):
                    count += 1
                    last = x
        rows.append([label, count, f"{count / 42:.1f}"])
    out += ["## 7. 組を重ねた時(同じ向きで1時間以内の物は1つ)", "", table(["組", "場面", "月あたり"], rows), ""]

    path = E.OUT / "counts.md"
    head = (E.HERE / "counts_head.md").read_text(encoding="utf-8")
    tail = (E.HERE / "counts_tail.md").read_text(encoding="utf-8")
    path.write_text(head + "\n" + "\n".join(out) + "\n" + tail, encoding="utf-8")
    print("\n".join(out[:12]))


if __name__ == "__main__":
    main()
