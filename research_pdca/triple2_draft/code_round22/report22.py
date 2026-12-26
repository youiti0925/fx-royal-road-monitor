"""round22 の数の表。counts.md・variants.csv・monthly.csv。勝ち負けは計算しない。
python report22.py"""
import pandas as pd

import entry22 as E

MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
NAME = {"S1": "1時間足の波→5分足", "S2": "30分足の波→5分足", "S6": "1時間足の波→15分足",
        "S7": "15分足の波→5分足", "S5": "4時間足の波→15分足"}


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def stats(d):
    n = len(d)
    pct = lambda x: round(float(x.mean() * 100)) if n else None
    med = lambda x, k=1: round(float(x.median()), k) if n else None
    out = dict(scenes=n, per_month=round(n / 42, 2), y2022=0, y2023=0, y2024=0, y2025_half=0)
    for y, key in zip(("2022", "2023", "2024", "2025"), ("y2022", "y2023", "y2024", "y2025_half")):
        out[key] = int(d.time.str.startswith(y).sum()) if n else 0
    out.update(per_year=round(n / 3.5, 1), buys=int((d.side == "long").sum()) if n else 0, sells=int((d.side == "short").sum()) if n else 0)
    if not n:
        return out
    lv = d.over_1atr.dropna()
    out.update(stop_pips_median=med(d.stop_pips), target_pips_median=med(d.target_pips), rr_median=med(d.rr, 2),
               minutes_median=med(d.minutes, 0), stop_under_10_pct=pct(d.stop_pips < 10), outside_zone_pct=pct(d.outside_zone),
               over_1atr_pct=round(float(lv.mean() * 100)) if len(lv) else None,
               mid_against_pct=pct(d.mid_slope_against > 0), mid_slope_median=med(d.mid_slope_against, 3),
               low_in_last3_pct=pct(d.low_in_last3), both_pct=pct((d.mid_slope_against > 0) & d.low_in_last3))
    return out


def main():
    data = {n: E.load(n) for n in E.ORDER}
    var, mon = [], []
    for n in E.ORDER:
        for z in E.ZONES:
            for v in E.VARIANTS:
                d = data[n][z, v]
                var.append(dict(ladder=n, zone=E.ZLABEL[z], variant=v, name=E.VNAME[v], **stats(d)))
                m = d.time.str[:7].value_counts() if len(d) else pd.Series(dtype=int)
                mon += [dict(ladder=n, zone=E.ZLABEL[z], variant=v, month=k, scenes=int(m.get(k, 0))) for k in MONTHS]
    var = pd.DataFrame(var)
    var.to_csv(E.OUT / "variants.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(mon).to_csv(E.OUT / "monthly.csv", index=False, encoding="utf-8-sig")
    parts = [E.OUT / f"funnel_{n}.csv" for n in E.ORDER]
    fun = pd.concat([pd.read_csv(p, encoding="utf-8-sig") for p in (parts if parts[0].exists() else [E.OUT / "funnel.csv"])])
    fun.to_csv(E.OUT / "funnel.csv", index=False, encoding="utf-8-sig")
    for p in parts:
        p.unlink(missing_ok=True)

    get = lambda n, z, v: var[(var.ladder == n) & (var.zone == E.ZLABEL[z]) & (var.variant == v)].iloc[0]
    f = lambda x: "—" if pd.isna(x) else (int(x) if float(x) == int(x) else x)
    out = []
    for z in E.ZONES:
        out += [f"## 月あたりの場面(帯{E.ZLABEL[z]}。かっこは42か月の数)", "",
                table(["入り方"] + list(E.ORDER), [[E.VNAME[v]] + [f"{get(n, z, v).per_month:.2f} ({get(n, z, v).scenes})" for n in E.ORDER]
                                                  for v in E.VARIANTS]), ""]
    cols = [("月", "per_month"), ("年", "per_year"), ("2022", "y2022"), ("2023", "y2023"), ("2024", "y2024"), ("25前半", "y2025_half"),
            ("買", "buys"), ("売", "sells"), ("損切pips", "stop_pips_median"), ("利確pips", "target_pips_median"), ("利/損", "rr_median"),
            ("底から分", "minutes_median"), ("損10未満%", "stop_under_10_pct"), ("帯の外%", "outside_zone_pct"), ("山よりATR超%", "over_1atr_pct")]
    knife = [("中の足が逆向き%", "mid_against_pct"), ("傾き÷ATR(中央)", "mid_slope_median"), ("直近3本に底%", "low_in_last3_pct"), ("両方%", "both_pct")]
    for title, cs in (("中身", cols), ("落ちている途中の印", knife)):
        for n in E.ORDER:
            out += [f"## {title}: {n} {NAME[n]}(帯38.2〜61.8%)", "",
                    table(["入り方"] + [a for a, _ in cs], [[v] + [f(get(n, "z38", v)[k]) for _, k in cs] for v in E.VARIANTS]), ""]
    out += ["## どこで減るか(帯38.2〜61.8%)", "", "帯まで戻った押し → 入りの形が出た押し(利確2倍の決まりなし)→ 利確が2倍以上 = 場面。", "",
            table(["入り方"] + list(E.ORDER), [[v] + [
                "{} → {} → {}".format(*fun[(fun.ladder == n) & (fun.variant == v)].iloc[0][["pulls_in_zone", "entries_without_rr", "entries"]])
                for n in E.ORDER] for v in E.VARIANTS]), ""]
    head = (E.B.HERE / "counts_head.md").read_text(encoding="utf-8")
    tail = (E.B.HERE / "counts_tail.md").read_text(encoding="utf-8")
    (E.OUT / "counts.md").write_text(head + "\n" + "\n".join(out) + "\n" + tail, encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
