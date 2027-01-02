"""版ごとの重なりと、前の判定の内訳。入った後は調べない。"""
import sys
sys.dont_write_bytecode = True
import pandas as pd
import core as C
import count as N
import run as R
import run4 as F

raw = C.load_raw()
d, s, s22 = F.build(raw)
s31 = C.select(C.find(d))[0]
new, pick = F.picks(s, s22)
seen = F.judged()
j = lambda r: seen.get((R.jst(r["time"]).tz_convert("UTC").tz_localize(None), r["side"]), "")
P31, P22, PS = N.pairs(s31), N.pairs(s22), N.pairs(s)
k = lambda r: (r["time"], r["side"])
print("31 vs chosen: in chosen", len(P31 & PS), " 22 vs chosen", len(P22 & PS), " 22 vs 31", len(P22 & P31))
for n, r in enumerate(pick, 1):
    print(n, "from288" if k(r) in P31 else "fromK0", j(r))
und = [r for r in s31 if k(r) not in P22]
print("31 new vs 22:", len(und), "judged", [j(r) for r in und if j(r)], "unjudged not drawn", [str(R.jst(r["time"])) for r in und if not j(r) and k(r) not in N.pairs(pick)])
print("22 lost:", [j(r) for r in s22 if k(r) not in PS])
print("22 kept:", pd.Series([j(r) for r in s22 if k(r) in PS]).value_counts().to_dict())
allc = {}
for w, ch in N.LOOSE:
    if w in ("損切り10pips → 5", "3日でATR1本分 → 0本分(同じ向きなら可)", "小さい山の左右2本 → 1本", "直近の1時間の谷 左右3本 → 5本"):
        allc.update(ch)
print("combo", allc, N.stat("combo", N.run(raw, allc)[0]))
