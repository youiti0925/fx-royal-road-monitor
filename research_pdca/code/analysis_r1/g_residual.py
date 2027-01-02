"""Residual check: after the proposed fixes, what still separates winners from losers? TRAIN only."""
import numpy as np, pandas as pd
from common import *
from f_rules import sweep, orb, ctx, h1, mkt
import io, contextlib
def tab(tr, key, name):
    g = tr.groupby(key).R.agg(["size", "mean"]); y = tr.groupby([key, tr.entry_time.dt.year]).R.mean().unstack()
    print(name, pd.concat([g, y], axis=1).round(3).to_string().replace("\n", "\n   "))
o = orb(depth=1.0); o = o[o.entry_time < TRAIN_END].copy()
d = o.day; o["width"] = ((ctx.asia.hi - ctx.asia.lo).reindex(d).values) / PIP
o["ext"] = o.side * (o.entry - o.level) / PIP; o["sig_h"] = o.signal_bar.dt.hour; o["wd"] = o.entry_time.dt.weekday
print("== ORB with far-side stop: residual"); tab(o, pd.qcut(o.width, 3), "width tercile"); tab(o, pd.qcut(o.ext, 3), "extension beyond edge at fill (pips)"); tab(o, pd.qcut(o.ext / o.width, 3), "extension/width")
tab(o, "sig_h", "signal hour"); tab(o, "wd", "weekday"); tab(o, "exit_reason", "exit")
print("time exits R quantiles", o.R[o.exit_reason == "time"].quantile([.1, .25, .5, .75, .9]).round(2).tolist())
s = sweep(pierce=7, min_stop=12); s = s[s.entry_time < TRAIN_END].copy()
s["pdir"] = ctx.prev.pdir.reindex(s.day).values * s.side; s["eh"] = s.entry_time.dt.hour; s["rr"] = s.side * (s.target - s.entry) / PIP / s.risk_pips
print("\n== SWEEP with pierce>=7 & stop>=12: residual"); tab(s, "pdir", "trade side vs previous day direction"); tab(s, s.eh >= 13, "entry hour >= 13"); tab(s, "eh", "entry hour"); tab(s, "side", "side")
tab(s, pd.qcut(s.rr, 3), "rr tercile"); tab(s, pd.qcut(s.risk_pips, 3), "stop tercile"); tab(s, "exit_reason", "exit")
