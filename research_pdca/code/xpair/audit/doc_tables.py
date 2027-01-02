"""Auditor's tables for docs/research/xpair_untuned.md (from the auditor's own trade lists)."""
import json
import numpy as np
import pandas as pd
from indep_x import OUT
from pooled_x import load, boot, SPANS, NEW, run_len

J = json.load(open(OUT / "pooled_audit.json"))
RN = {"original": "元", "frozen": "対策後", "scaled": "対策後・値幅換算"}
SN = {"2022-end": "全期間", "2022-23": "2022〜23年", "2024-01..2025-06": "2024年1月〜25年6月", "2025-07..end": "2025年7月〜26年12月"}
out = []


def wilson(k, n, z=1.96):
    p = k / n; c = (p + z*z/(2*n)) / (1 + z*z/n); h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return (c-h)*100, (c+h)*100


def row(tr, span):
    a, b = SPANS[span]
    t = tr[(tr.signal_close >= a) & (tr.signal_close < b)]
    months = pd.period_range(a, b - pd.Timedelta(days=1), freq="M")
    ci, _ = boot(t, months)
    win = t.pips > 0
    aw, al = t.R[win].mean(), -t.R[~win].mean()
    lo, hi = wilson(int(win.sum()), len(t))
    eq = np.r_[0, t.sort_values("entry_time").R.cumsum().values]
    r8 = ((t.gross_pips - 0.8) / t.risk_pips).mean()
    return (f"{len(t)} | {win.mean()*100:.1f}% / {al/(aw+al)*100:.1f}% | {lo:.0f}〜{hi:.0f} | {t.R.mean():+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}] | {r8:+.3f} | {t.R.sum():+.1f} | "
            f"{run_len(~(t.sort_values('entry_time').pips > 0).values)} | {(np.maximum.accumulate(eq)-eq).max():.1f} | {t.R.min():.2f}")


for pair in NEW + ["EURUSD"]:
    out.append(f"\n### {pair}\n\n| ルール・期間 | 回数 | 勝率 / 損益分岐 | 勝率の95%幅 | 平均R [95%幅] | コスト0.8の平均R | 合計R | 最大連敗 | 最大下落(R) | 最悪の1回(R) |\n|---|---|---|---|---|---|---|---|---|---|")
    for method in ("ORB", "SWEEP"):
        for rule in ("original", "frozen", "scaled"):
            if (rule == "scaled" and (method == "ORB" or pair == "EURUSD")):
                continue
            tr = load(pair, method, rule)
            for span in SPANS:
                if pair == "EURUSD" and method == "SWEEP" and span in ("2022-end", "2025-07..end"):
                    continue
                out.append(f"| {method} {RN[rule]} {SN[span]} | " + row(tr, span) + " |")
    out.append("\n年ごとの平均R(回数):\n\n| ルール | 2022 | 2023 | 2024 | 2025 | 2026 |\n|---|---|---|---|---|---|")
    for method in ("ORB", "SWEEP"):
        for rule in ("original", "frozen", "scaled"):
            if (rule == "scaled" and (method == "ORB" or pair == "EURUSD")):
                continue
            tr = load(pair, method, rule); g = tr.groupby(tr.entry_time.dt.year).R
            out.append(f"| {method} {RN[rule]} | " + " | ".join(f"{g.mean()[y]:+.3f} ({g.size()[y]})" if y in g.size().index else "-" for y in range(2022, 2027)) + " |")
    out.append("\n買い / 売り(全期間、回数と平均R):\n")
    for method in ("ORB", "SWEEP"):
        for rule in ("original", "frozen"):
            tr = load(pair, method, rule)
            out.append(f"- {method} {RN[rule]}: 買い {int((tr.side>0).sum())}回 {tr.R[tr.side>0].mean():+.3f}R / 売り {int((tr.side<0).sum())}回 {tr.R[tr.side<0].mean():+.3f}R")

out.append("\n## POOLED\n\n| ルール・期間 | 回数 | 月あたり | 勝率 / 損益分岐 | 平均R [95%幅] | コスト0.8 | でたらめの平均R | でたらめ比の順位(%) | プラスだった通貨ペア×年 | 合計R | 最大下落(R) | 最悪の月(R) | 負け月の最長連続 | プラスの月 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for k, r in J.items():
    name, method, rule, span = k.split("|")
    out.append(f"| {name} {method} {RN[rule]} {SN[span]} | {r['n']} | {r['per_month_cal']:.1f} | {r['win']:.1f}% / {r['be']:.1f}% | {r['meanR']:+.3f} [{r['ci'][0]:+.3f}, {r['ci'][1]:+.3f}] | {r['meanR08']:+.3f} | {r['rand_mean']:+.3f} | {r['rand_pct']:.0f} | {r['py_pos']}/{r['py_n']} | {r['totalR']:+.1f} | {r['maxDD']:.1f} | {r['worst_month']:+.1f} ({r['worst_month_at']}) | {r['lose_months_run']} | {r['months_pos']}/{r['months']} |")

out.append("\n## YEN (1R = 2,500 / 5,000 / 10,000 yen)\n")
for k in ["new4|ORB|frozen|2022-end", "new4|ORB|original|2022-end", "all5|ORB|frozen|2022-end", "all5|ORB|original|2022-end", "new4|SWEEP|frozen|2022-end", "new4|ORB|frozen|2025-07..end", "all5|ORB|frozen|2025-07..end"]:
    r = J[k]
    for pct, y in ((0.25, 2500), (0.5, 5000), (1.0, 10000)):
        out.append(f"{k} risk {pct}%: total {r['totalR']*y:+,.0f} | worst month {r['worst_month']*y:+,.0f} | maxDD {r['maxDD']*y:,.0f} ({r['maxDD']*pct:.1f}%) | worst day {r['worst_day']*y:+,.0f} | worst week {r['worst_week']*y:+,.0f} | max open {r['max_open']}")

# pair-year grid ORB
for rule in ("original", "frozen"):
    out.append(f"\nPair-year total R, ORB {rule}")
    tr = pd.concat([load(p, "ORB", rule) for p in ["EURUSD"] + NEW])
    g = tr.groupby(["pair", tr.entry_time.dt.year]).R.sum().unstack()
    out.append(g.round(1).to_string())
    h1 = tr[tr.signal_close >= pd.Timestamp("2025-07-01")].groupby("pair").R.agg(["size", "mean", "sum"]).round(3)
    out.append("2025-07..end by pair\n" + h1.to_string())
# removed trades (in original, not in frozen), new pairs
for name, pairs in (("new4", NEW), ("EURUSD", ["EURUSD"])):
    o = pd.concat([load(p, "ORB", "original") for p in pairs]); f = pd.concat([load(p, "ORB", "frozen") for p in pairs])
    m = o.merge(f[["pair", "entry_time"]], on=["pair", "entry_time"], how="left", indicator=True)
    rem = m[m._merge == "left_only"]
    out.append(f"\nORB trades removed by the two frozen filters, {name}: n {len(rem)}, mean R {rem.R.mean():+.3f}; Monday {int((rem.signal_bar.astype('datetime64[ns]').dt.weekday==0).sum())}")
    for sp, (a, b) in SPANS.items():
        q = rem[(rem.signal_close >= a) & (rem.signal_close < b)]
        out.append(f"  {sp}: n {len(q)} mean R {q.R.mean():+.3f}")
# effective months of data
from indep_x import World
w = World("GBPUSD")
wk = pd.Series(1, index=w.m.index).groupby(w.wk).size()
for sp, (a, b) in SPANS.items():
    s = wk[(wk.index >= a) & (wk.index < b) & (wk >= 3000)]
    out.append(f"weeks with data {sp}: {len(s)} = {len(s)/4.348:.1f} months")
open(OUT / "doc_tables.txt", "w").write("\n".join(out))
print("\n".join(out))
