"""線を探す足ごとの場面数(主の段、次の足を待つ、波の端)。  python lines34.py"""
import sys
sys.dont_write_bytecode = True
import pandas as pd
import s34 as Q

D = {n: pd.read_pickle(Q.SCR / f"rows_{n}.pkl") for n in ("S1", "S6")}
out = []
for k, lab in (("h1", "1時間足だけ"), ("h14", "1時間足+4時間足"), ("h115", "1時間足+15分足"), ("all", "1時間足+4時間足+15分足")):
    for same, up in ((True, "4時間足も同じ"), (False, "逆でない")):
        d = Q.select(D, Q.MAIN, "wave", dict(h4same=same, lines=k), True, True)
        b = Q.select(D, Q.MAIN, "wave", dict(h4same=same, lines=k), True, False)
        out.append(dict(lines=lab, upper=up, breaks_only=len(b), with_returns=len(d),
                        pullbacks=len(set(zip(d.side, d.start_p, d.pull_end))), returns=int((d.etype == "戻り").sum())))
# 理想の点と、抜けと戻りの重なり
d = Q.table_out(Q.select(D, Q.MAIN, "wave", dict(h4same=True, lines="all"), True, True))
b, r = d[d.etype == "抜け"], d[d.etype == "戻り"]
near = sum(any(x.side == y.side and abs(pd.Timestamp(x.time) - pd.Timestamp(y.time)) <= pd.Timedelta("1h") for y in b.itertuples()) for x in r.itertuples())
o = pd.DataFrame(out)
o.to_csv(Q.OUT / "lines.csv", index=False, encoding="utf-8-sig")
print(o.to_string(index=False))
print("all-required", len(d), "returns within 1h of a break", near, "same bar", len(set(zip(b.time, b.side)) & set(zip(r.time, r.side))),
      "distinct places(1h merged)", len(d) - near)
print(d[["score_triple", "score_fib50", "score_confirm", "score_depth", "score_first_two"]].sum().to_dict(), r.ret_no.value_counts().to_dict(),
      "depth med", r.depth_atr.median())
sp = []
for n in ("scenes_main_4hsame_wave", "scenes_m1_4hsame_wave", "scenes_m30m5_4hsame_wave"):
    x = pd.read_csv(Q.OUT / f"{n}.csv", encoding="utf-8-sig")
    sp.append((n, len(x), x.stop_pips.min(), x.stop_pips.median()))
print(sp)
