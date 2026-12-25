"""round23 の数の表。variants.csv・monthly.csv・scenes_BASE23.csv・counts.md。勝ち負けは計算しない。
python report23.py"""
import pandas as pd

import entry23 as G

MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
NAME = {"S1": "1時間足の波→5分足", "S6": "1時間足の波→15分足", "S2": "30分足の波→5分足", "S5": "4時間足の波→15分足"}
GROUPS = {"S1": ["S1"], "S6": ["S6"], "S2": ["S2"], "S5": ["S5"], "S1+S6": ["S1", "S6"], "4組": list(G.ORDER)}
FORMS = {"C3": ["C3"], "C2": ["C2"], "C3+C2": ["C3", "C2"]}


def table(head, rows):
    return "\n".join(["| " + " | ".join(str(h) for h in head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def stats(d):
    n = len(d)
    m = d.time.str[:7].value_counts() if n else pd.Series(dtype=int)
    out = dict(scenes=n, per_month=round(n / 42, 2), per_year=round(n / 3.5, 1))
    for y, k in (("2022", "y2022"), ("2023", "y2023"), ("2024", "y2024"), ("2025", "y2025_half")):
        out[k] = int(d.time.str.startswith(y).sum()) if n else 0
    out.update(zero_months=sum(1 for x in MONTHS if not m.get(x, 0)),
               buys=int((d.side == "long").sum()) if n else 0, sells=int((d.side == "short").sum()) if n else 0)
    for k, c, dg in (("stop_median", "stop_pips", 1), ("target_median", "target_pips", 1), ("rr_median", "rr", 2), ("minutes_median", "minutes", 0)):
        out[k] = round(float(d[c].median()), dg) if n else None
    tp, sp = (d.target_pips, d.stop_pips) if n else (pd.Series(dtype=float),) * 2
    out.update(target_lt50=int((tp < 50).sum()), target_50_100=int(((tp >= 50) & (tp <= 100)).sum()), target_gt100=int((tp > 100).sum()),
               stop_lt10=int((sp < 10).sum()), stop_10_15=int(((sp >= 10) & (sp <= 15)).sum()), stop_gt15=int((sp > 15).sum()),
               zone_edge=int(d.zone_edge.sum()) if n else 0)
    return out


def main():
    c = {n: pd.read_pickle(G.cache_file(n)) for n in G.ORDER}
    var, mon, base = [], [], None
    for fname, flags in G.FILTERS.items():
        got = {(n, f): G.passing(c[n][c[n].form == f], **flags) for n in G.ORDER for f in ("C3", "C2")}
        for g, ladders in GROUPS.items():
            for form, fs in FORMS.items():
                parts = [got[n, f] for n in ladders for f in fs]
                d = parts[0] if len(parts) == 1 else G.union(parts)
                var.append(dict(ladder=g, form=form, filters=fname, **stats(d)))
                m = d.time.str[:7].value_counts() if len(d) else pd.Series(dtype=int)
                mon += [dict(ladder=g, form=form, filters=fname, month=k, scenes=int(m.get(k, 0))) for k in MONTHS]
                if fname.startswith("全部(") and g == "S1+S6" and form == "C3+C2":
                    base = d
    var = pd.DataFrame(var)
    var.to_csv(G.OUT / "variants.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(mon).to_csv(G.OUT / "monthly.csv", index=False, encoding="utf-8-sig")
    base.insert(0, "number", range(1, len(base) + 1))
    base.to_csv(G.OUT / "scenes_BASE23.csv", index=False, encoding="utf-8-sig")

    get = lambda g, f, x: var[(var.ladder == g) & (var.form == f) & (var.filters == x)].iloc[0]
    out = ["# 23回目の数(小さい版に足切りを足した。勝ち負けは計算していない)", "",
           "観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません", "",
           "ドル円、2022-01 から 2025-06(42か月)。所有者は未確認。帯38.2〜61.8%、利確は損切りの2倍以上。どの計算も判断の足まで。",
           "足切りなしの C3 と C2 は、4つの組とも22回目と同じ行(確認済み)。", ""]
    out += ["## 月あたりの場面(かっこは42か月の数)", ""]
    for form in FORMS:
        out += [f"### {form}", "", table(["足切り"] + list(GROUPS), [[x] + [
            f"{get(g, form, x).per_month:.2f} ({get(g, form, x).scenes})" for g in GROUPS] for x in G.FILTERS]), ""]
    cols = [("数", "scenes"), ("月", "per_month"), ("年", "per_year"), ("2022", "y2022"), ("2023", "y2023"), ("2024", "y2024"),
            ("25前半", "y2025_half"), ("0の月", "zero_months"), ("買", "buys"), ("売", "sells"), ("損切", "stop_median"), ("利確", "target_median"),
            ("利/損", "rr_median"), ("底から分", "minutes_median"), ("利50未満", "target_lt50"), ("利50-100", "target_50_100"),
            ("利100超", "target_gt100"), ("損10未満", "stop_lt10"), ("損10-15", "stop_10_15"), ("損15超", "stop_gt15"), ("帯の端", "zone_edge")]
    fmt = lambda v: "—" if pd.isna(v) else (int(v) if float(v) == int(v) else v)
    for x in ("なし(22回目のまま)", "全部(F1+F2 3本+F3 40%+F4)", "全部・F4 は山谷の差だけ"):
        out += [f"## 中身: {x}(損切・利確は pips の真ん中の値)", "",
                table(["組 / 形"] + [a for a, _ in cols], [[f"{g} {f}"] + [fmt(get(g, f, x)[k]) for _, k in cols]
                                                        for g in GROUPS for f in FORMS]), ""]
    m = base.time.str[:7].value_counts()
    out += ["## BASE23(S1+S6、C3+C2、全部の足切り)の月ごと", "",
            table(["年"] + [f"{i}月" for i in range(1, 13)],
                  [[y] + [int(m.get(f"{y}-{i:02d}", 0)) if f"{y}-{i:02d}" in MONTHS else "" for i in range(1, 13)]
                   for y in (2022, 2023, 2024, 2025)]), "",
            "0の月: " + "、".join(x for x in MONTHS if not m.get(x, 0)), "",
            "内訳: " + "、".join(f"{a} {b}" for a, b in base.groupby(["ladder", "form"]).size().reset_index().apply(
                lambda r: (f"{r.iloc[0]} {r.iloc[1]}", r.iloc[2]), axis=1)),
            f"同じ押し(同じ向き・同じ脚の端の時刻)が2回数えられている数: {same_pull(base)}", ""]
    (G.OUT / "counts.md").write_text("\n".join(out) + "\n" + (G.B.HERE / "counts23_tail.md").read_text(encoding="utf-8"), encoding="utf-8")
    print("\n".join(out))


def same_pull(d):
    """段ごとに足の番号が違うので時刻で見る: 同じ向きで脚の先の値が同じ物。"""
    return int(d.duplicated(["side", "wave_end"]).sum())


if __name__ == "__main__":
    main()
