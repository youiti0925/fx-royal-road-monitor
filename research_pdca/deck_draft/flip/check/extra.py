"""追加の数。判断の時まで。"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
import data, find as F
from check import LAD, piv
bars = data.build("USDJPY", ["M5", "M15", "H1", "H4"]); W, D = bars["weeks"], bars["days"]; out = []
f = lambda k: f"{len(k)}/{F.opportunities(k)} 週{len(k)/W:.2f} 日{len(k)/D:.2f}"
for n, lad in LAD.items():
    L = F.Ladder(bars, *lad); He = L.H.end.values
    for t in "abc":
        for buf, tn in ((.1, 2), (.5, 2)) + (((.5, 1),) if t == "a" else ()):
            rows = L.run(t, dict(F.P, buf=buf, touch_no=tn))[0]
            keep, passed, old, lines, sq, lt3 = [], 0, 0, [0, 0], 0, 0
            for r in rows:
                sg = r["_s"]; w = np.datetime64(r["decision_time"]); m = np.searchsorted(He, w, side="right") - 1
                Hh, a = L.arr["H", sg], L.arr["E", sg]; pr, sp, tg = sg*r["price"], sg*r["stop"], sg*r["target"]
                # ゆるい版: 上位足の閉じた足の、左5本より高い直近の端(確定待ち)で、値段から上位足1ATR以上離れた物だけ
                c = [Hh.h[j] for j in range(m - 4, m + 1) if Hh.h[j] > Hh.h[j-5:j].max() and Hh.h[j] == Hh.h[j:m+1].max() and pr + Hh.a[m] <= Hh.h[j] < tg - 1e-9]
                passed += bool(c)
                if not (c and (min(c) - pr) / (pr - sp) < 2): keep.append(r)
                old += (pd.Timestamp(w) - pd.Timestamp(r["target_bar"])).days > 60
                lt3 += (pr - sp) < .05
                if t == "a":
                    z = .5 * a.a[r["_i"]]; line = sg * r["line"]; lo = max(5, m - 100)
                    P = [x for x in range(lo, m - 4) if (Hh.hi[x] and abs(Hh.h[x]-line) <= z) or (Hh.lo[x] and abs(Hh.l[x]-line) <= z)]
                    lines[0] += len(P) >= 1; lines[1] += len(P) >= 2
                if t == "c":
                    i0 = r["_first"]; sd = pd.Series(a.c[max(0, i0-130):i0]).rolling(20).std(ddof=0).values
                    sq += sd[-1] <= np.nanpercentile(sd[-100:], 25)
            dj = [r for r in keep if r["entry_tf_dow_agrees"]]
            out.append(dict(type=t, ladder=n, buf=buf, touch_no=tn, entries=f(rows), latest_extreme_skipped=passed, fixed=f(keep), fixed_and_entry_dow=f(dj),
                 entry_dow_only=f([r for r in rows if r["entry_tf_dow_agrees"]]), higher_opp_fixed=len({(r["side"], r["higher_pullback_low_time"]) for r in keep}), target_older_than_60days=old, stop_under_5pips=lt3,
                 line_on_higher_tf_1=lines[0], line_on_higher_tf_2=lines[1], walk_starts_in_squeeze=sq))
            print(out[-1], flush=True)
pd.DataFrame(out).to_csv(Path(__file__).resolve().parent / "extra.csv", index=False, encoding="utf-8-sig")
