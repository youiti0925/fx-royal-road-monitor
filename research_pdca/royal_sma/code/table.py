"""python -B table.py : tables/rows.csv, tables/all_rows.md, and an independent re-walk of sampled trades from the raw minutes."""
from base import *

T = ME / "tables"
D = pd.concat([pd.read_csv(T / f"rows_{s}.csv") for s in ("big", "small")]); D.to_csv(T / "rows.csv", index=False)
out = ["# All rows (1万通貨 = 100 yen per pip). Experiment, not verified. 1回=one trade, one open position per row.",
       "place P1 class only / P2 + line / P3 + line in 50% zone. timing T0 scene4 / T0L scene4 stop / T1 H1 / T2 M15 / T3 M5. target X1 1:1 / X2 next line / X3 previous extreme.", ""]
for r in D.itertuples():
    head = f"- {r.size} {r.place} {r.timing} {r.target} Y{r.year}: "
    if r.entries == 0:
        out.append(head + f"0回(信号{r.signals}、利確なし{r.no_target}、入る時点で通過{r.passed_at_fill})"); continue
    rnd = f"でたらめ平均{r.rand_mean:+.0f} / 95%点{r.rand_p95:+.0f} / p={r.rand_p}" if not pd.isna(r.rand_mean) else "でたらめ無し"
    out.append(head + f"{r.entries}回 {r.wins}勝{r.losses}敗 勝率{r.win_pct}%(分かれ目{r.breakeven_pct}%) {r.pips:+}pips {r.yen:+,}円 最悪{r.worst_pips} 最大の下げ{r.maxdd_pips} "
               f"週{r.per_week} 日{r.per_day} 損切り幅{r.stop_pips} 利確幅{r.target_pips} | {rnd}")
(T / "all_rows.md").write_text("\n".join(out) + "\n")

# independent re-walk
m = own.load(); t = m.t.values
bo, bh, bl = m.BidOpen.values, m.BidHigh.values, m.BidLow.values
ao = np.maximum(m.AskOpen.values, bo + .004); ah = np.maximum(m.AskHigh.values, bh + .004); al = np.maximum(m.AskLow.values, bl + .004)
tr = pd.concat([pd.read_csv(T / f"trades_{s}.csv") for s in ("big", "small")])
smp = tr.sample(min(300, len(tr)), random_state=105); bad = 0
for r in smp.itertuples():
    s = r.side; i = int(np.searchsorted(t, np.datetime64(r.signal_close)))
    px = ao[i] if s > 0 else bo[i]
    stop = px - s * r.stop_pips * .01; tg = px + s * r.target_pips * .01
    k = i
    while k < len(t) - 1:
        hs = bl[k] <= stop + .0006 if s > 0 else ah[k] >= stop - .0006
        ht = bh[k] >= tg - .0006 if s > 0 else al[k] <= tg + .0006
        if hs or ht: break
        k += 1
    if r.exit == "stop": ex = min(bo[k], stop) if s > 0 else max(ao[k], stop)
    elif r.exit == "target": ex = tg
    else: continue
    pips = s * (ex - px) * 100 - .5
    bad += abs(pips - r.pips) > .25 or abs(px - r.fill) > .0015
print("rows", len(D), "trades", len(tr), "rechecked", len(smp), "mismatch", bad)
a = D[D.entries > 0]
print("cells with trades", len(a), "p<.05", int((a.rand_p < .05).sum()), "p<.01", int((a.rand_p < .01).sum()), "p>.95", int((a.rand_p > .95).sum()),
      "pips>0", int((a.pips > 0).sum()), "win>BE", int((a.win_pct > a.breakeven_pct).sum()))
g = D.groupby(["size", "place", "timing", "target"], sort=False)[["pips", "entries", "wins"]].sum()
both = D.groupby(["size", "place", "timing", "target"], sort=False).apply(lambda x: bool((x.pips > 0).all() and (x.entries >= 5).all()))
print("positive both years (>=5 trades each):"); print(g[both].to_string())
print(a[a.rand_p < .05][["size", "place", "timing", "target", "year", "entries", "wins", "pips", "rand_mean", "rand_p"]].to_string(index=False))
