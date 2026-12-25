"""round24 の数。per_pair.csv・weekly.csv・scenes_<PAIR>.csv・counts.md・holes.csv・overlap.csv。勝ち負けは計算しない。
python report24.py"""
import sys
from itertools import combinations
from pathlib import Path

sys.dont_write_bytecode = True
import pair as PR

import pandas as pd

MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
WEEKS = pd.date_range("2022-01-03", "2025-06-23", freq="7D")      # 丸1週間の月曜(182週)
CONFIG = dict(f1=True, f2="k3", f3=0.4, f4a=True)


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


def get_cands(pair, name):
    return pd.read_pickle(Path(PR.SCRATCH) / f"cands24_{pair}_{name}.pkl")


def scenes(pair, ladders, forms):
    import entry24 as G
    parts = [G.passing(c[c.form == f], **CONFIG) for c in (get_cands(pair, n) for n in ladders) for f in forms]
    return parts[0] if len(parts) == 1 else G.union(parts)


def save(d, name):
    """最初の列の名前が注意書き(中身は空)。"""
    d = d.copy()
    d.insert(0, PR.LABEL, "")
    d.to_csv(PR.OUT / name, index=False, encoding="utf-8-sig")


def currency_side(pair, side):
    """買う通貨と売る通貨。"""
    a, b = pair[:3], pair[3:]
    s = 1 if side == "long" else -1
    return {(a, s), (b, -s)}


CUR = {"JPY": "円", "USD": "米ドル", "EUR": "ユーロ", "GBP": "ポンド", "AUD": "豪ドル"}


def reproduce():
    """ドル円が23回目の「全部・F4は山谷の差だけ」と全部の組・形・列で同じか。"""
    ref = pd.read_csv(PR.REPO / "research_pdca/triple2_draft/round23/variants.csv", encoding="utf-8-sig")
    ref = ref[ref.filters == "全部・F4 は山谷の差だけ"]
    groups = {"S1": ["S1"], "S6": ["S6"], "S2": ["S2"], "S5": ["S5"], "S1+S6": ["S1", "S6"], "4組": ["S1", "S6", "S2", "S5"]}
    forms = {"C3": ["C3"], "C2": ["C2"], "C3+C2": ["C3", "C2"]}
    n = bad = 0
    for g, ls in groups.items():
        for f, fs in forms.items():
            got = stats(scenes("USDJPY", ls, fs))
            r = ref[(ref.ladder == g) & (ref.form == f)].iloc[0]
            for k, v in got.items():
                n += 1
                if not (v is None and pd.isna(r[k])) and abs(float(v) - float(r[k])) > 1e-9:
                    bad += 1
                    print("DIFF", g, f, k, v, r[k])
    print("reproduce: cells", n, "different", bad)
    assert bad == 0
    return n


def main():
    PR.OUT.mkdir(parents=True, exist_ok=True)
    cells = reproduce()
    holes = pd.concat([pd.read_csv(Path(PR.SCRATCH) / f"holes_{p}.csv") for p in PR.PAIRS])
    save(holes, "holes.csv")
    rows, got, mon = [], {}, []
    for p in PR.PAIRS:
        d = scenes(p, ["S1", "S6"], ["C3", "C2"])
        d.insert(0, "number", range(1, len(d) + 1))
        d.insert(1, "pair", p)
        got[p] = d
        save(d, f"scenes_{p}.csv")
        m = d.time.str[:7].value_counts()
        x = stats(d)
        rows.append(dict(pair=p, name=PR.JA[p], scenes=x["scenes"], per_month=x["per_month"], per_year=x["per_year"],
                         y2022=x["y2022"], y2023=x["y2023"], y2024=x["y2024"], y2025_half=x["y2025_half"],
                         buys=x["buys"], sells=x["sells"], stop_pips_median=x["stop_median"], target_pips_median=x["target_median"],
                         target_over_stop_median=x["rr_median"], minutes_low_to_entry_median=x["minutes_median"],
                         data_holes=int((holes.pair == p).sum()), zero_months=x["zero_months"],
                         zero_month_list=" ".join(k for k in MONTHS if not m.get(k, 0))))
    per = pd.DataFrame(rows)
    save(per, "per_pair.csv")
    alld = pd.concat(got.values()).assign(t=lambda d: pd.to_datetime(d.time)).sort_values(["t", "pair"]).reset_index(drop=True)
    # 週
    wk = (alld.t - pd.to_timedelta(alld.t.dt.weekday, unit="D")).dt.normalize()
    w = pd.DataFrame(dict(week_monday=WEEKS))
    for p in PR.PAIRS:
        w[p] = [int(((wk == k) & (alld.pair == p)).sum()) for k in WEEKS]
    w["all_pairs"] = w[list(PR.PAIRS)].sum(axis=1)
    hs = [(pd.Timestamp(r.last_minute_before), pd.Timestamp(r.first_minute_after)) for r in holes[holes.pair == "USDJPY"].itertuples()]
    w["has_data_hole"] = [any(a < k + pd.Timedelta(days=5) and b > k and (b - a) > pd.Timedelta(hours=100) for a, b in hs) for k in WEEKS]
    save(w.assign(week_monday=w.week_monday.dt.strftime("%Y-%m-%d")), "weekly.csv")
    outside = int((~wk.isin(WEEKS)).sum())
    dist = lambda x: [int((x == 0).sum()), int((x == 1).sum()), int((x == 2).sum()), int((x >= 3).sum())]
    # 重なり: 4時間以内で、同じ通貨を同じ向き(別の通貨の組どうし)
    ov = []
    recs = list(alld.itertuples())
    for i, a in enumerate(recs):
        for b in recs[i + 1:]:
            if b.t - a.t > pd.Timedelta(hours=4):
                break
            if a.pair == b.pair:
                continue
            same = currency_side(a.pair, a.side) & currency_side(b.pair, b.side)
            if same:
                (c, s), = same
                ov.append(dict(currency=c, direction="買い" if s > 0 else "売り", pair_a=a.pair, number_a=a.number, time_a=a.time,
                               side_a=a.side, pair_b=b.pair, number_b=b.number, time_b=b.time, side_b=b.side,
                               minutes_apart=round((b.t - a.t).total_seconds() / 60)))
    ov = pd.DataFrame(ov)
    save(ov, "overlap.csv")
    involved = set(zip(ov.pair_a, ov.number_a)) | set(zip(ov.pair_b, ov.number_b)) if len(ov) else set()
    # つながった重なりを1つにまとめた時の数(参考)
    root = {(r.pair, r.number): (r.pair, r.number) for r in recs}
    def find(x):
        while root[x] != x:
            x = root[x]
        return x
    for r in ov.itertuples():
        root[find((r.pair_a, r.number_a))] = find((r.pair_b, r.number_b))
    groups = len({find(x) for x in root})
    N = len(alld)
    others = alld[alld.pair != "USDJPY"]
    m_all = alld.time.str[:7].value_counts()
    A = w.all_pairs
    nohole = w[~w.has_data_hole].all_pairs
    out = [f"**{PR.LABEL}**", "", "# 24回目の数(通貨を増やしたら何場面になるか。勝ち負けは計算していない)", "",
           "観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません", "",
           "2022-01 から 2025-06(42か月)。ドル円以外は「もし見てよいなら」の数。どの計算も判断の足まで。",
           "決まりは23回目の「全部・F4は山谷の差だけ」(1時間足の波→5分足と15分足、C3とC2、同じ向き1時間以内は1つ)。",
           f"ドル円は23回目の表と全部同じになることを確かめた({cells}ますで違い0)。", "",
           "## 通貨ごと(損切・利確は pips の真ん中の値)", "",
           table(["通貨", "場面", "月", "年", "2022", "2023", "2024", "25前半", "買", "売", "損切", "利確", "利/損", "底から分", "データの抜け", "0の月"],
                 [[r["name"], r["scenes"], r["per_month"], r["per_year"], r["y2022"], r["y2023"], r["y2024"], r["y2025_half"], r["buys"], r["sells"],
                   r["stop_pips_median"], r["target_pips_median"], r["target_over_stop_median"], r["minutes_low_to_entry_median"], r["data_holes"], r["zero_months"]] for r in rows]), "",
           "0の月:", ""]
    out += [f"- {r['name']}: {r['zero_month_list']}" for r in rows]
    out += ["", "## 5通貨ぜんぶ", "",
            f"- 場面 {N}、月 {N / 42:.2f}、年 {N / 3.5:.1f}(ドル円だけなら {len(got['USDJPY'])}、月 {len(got['USDJPY']) / 42:.2f}。ほかの4通貨で +{len(others)})",
            f"- 0の月 {sum(1 for k in MONTHS if not m_all.get(k, 0))}" + "".join(f" {k}" for k in MONTHS if not m_all.get(k, 0)),
            f"- 買 {int((alld.side == 'long').sum())}、売 {int((alld.side == 'short').sum())}",
            "", "### 週ごと(月曜始まり、丸1週間の182週。週の外の場面 " + str(outside) + ")", "",
            table(["", "週の数", "0回", "1回", "2回", "3回以上"],
                  [["全部の週", len(A)] + dist(A), ["大きいデータ抜けの週を除く", len(nohole)] + dist(nohole),
                   ["参考: ドル円だけ(全部の週)", len(w)] + dist(w.USDJPY)]), "",
            f"1週間の一番多い数: {int(A.max())}", "",
            "## 重なり(4時間以内に、別の通貨の組で、同じ通貨を同じ向き)", "",
            f"- 組み合わせの数 {len(ov)}。重なりに入っている場面 {len(involved)}(全部 {N} のうち)",
            f"- 重なってつながった物を1つに数えると {groups} 場面(月 {groups / 42:.2f})。参考で、外してはいない"]
    if len(ov):
        c = ov.groupby(["currency", "direction"]).size().sort_values(ascending=False)
        out += ["", table(["同じだった所", "数"], [[CUR[a] + "の" + b, int(v)] for (a, b), v in c.items()]), "",
                table(["通貨の組", "数"], [[f"{PR.JA[a]} と {PR.JA[b]}", int(v)] for (a, b), v in
                      ov.apply(lambda r: tuple(sorted([r.pair_a, r.pair_b])), axis=1).value_counts().items()])]
    out += ["", "## データの抜け(平日に6時間超。F1で、抜けをまたぐ脚は使わない)", "",
            table(["通貨", "抜ける前", "抜けた後", "時間"], [[PR.JA[r.pair], r.last_minute_before, r.first_minute_after, r.hours] for r in holes.itertuples()]), ""]
    tail = Path(__file__).with_name("counts24_tail.md")
    (PR.OUT / "counts.md").write_text("\n".join(out) + "\n" + (tail.read_text(encoding="utf-8") if tail.exists() else ""), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
