"""Round 2: SWEEP close-back distance in ATR units (TRAIN only) - dose-response and stacking with the prev-day rules."""
from common2 import *
mkt = train_market(); ctx = Context(mkt)
sw = current(mkt, ctx, "SWEEP"); sw["year"] = sw.entry_time.dt.year
late = sw.signal_bar.dt.hour >= 12; al = sw.prev_day_dir_align > 0; soft = al | late
def line(m, lab):
    x = sw[m]; q = x.groupby(x.entry_time.dt.to_period("Q")).R.mean()
    s = summ(x.R.values, x.pips.values, x.year.values, lab); s["q_pos"] = f"{(q > 0).sum()}/{len(q)}"; return s
rows = [line(sw.R.notna(), "current")]
for k in (0.5, 0.6, 0.8, 1.0, 1.2, 1.5): rows.append(line(sw.closeback_atr <= k, f"keep close-back <= {k} ATR")); rows.append(line(sw.closeback_atr > k, f"   removed (> {k} ATR)"))
rows += [line(soft, "soft prev-day rule"), line(soft & (sw.closeback_atr <= 0.8), "soft + close-back <= 0.8 ATR"), line(soft & (sw.closeback_atr <= 1.0), "soft + close-back <= 1.0 ATR"),
         line(al, "strict prev-day rule"), line(al & (sw.closeback_atr <= 0.8), "strict + close-back <= 0.8 ATR"), line(al & (sw.closeback_atr > 0.8), "   strict, removed"),
         line(~al & (sw.closeback_atr > 0.8), "against prev day & close-back > 0.8 ATR"), line(~al & (sw.closeback_atr <= 0.8), "against prev day & close-back <= 0.8 ATR")]
show(rows)
