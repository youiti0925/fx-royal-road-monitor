"""絵10枚のくじを引き直し(くじの関数だけ study の物)、2本の線の比と予約の間を測る。使い方: python pics.py studyの出力/long 作業フォルダ"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True; H = Path(__file__).resolve(); [sys.path.insert(0, str(p)) for p in (H.parents[2] / "page", H.parents[2] / "code", H.parents[1] / "slant")]
import pics63 as P, long as LG, mk as K
SL, B = P.SL, P.B; W = K.M.World(sys.argv[2])
def rat(tf, s, r, b):
    L = K.R.flip(W.F[tf], s); a, c, e, f = (int(r[q]) for q in ("q_h1", "q_h2", "q_l1", "q_l2")); w = lambda i: L.h[a] + (L.h[c] - L.h[a]) / (c - a) * (i - a) - L.l[e] - (L.l[f] - L.l[e]) / (f - e) * (i - e); return f"決まりの比 {w(max(c, f)) / w(min(a, e)):.2f} 2本とも始まった所から {w(max(c, f)) / w(max(a, e)):.2f} いま {w(b) / w(max(a, e)):.2f}"
d = LG.passed(LG.load(sys.argv[1], "06_both")); d = d[(d.group == "A") & (d.ladder.map(SL.SIZE) == "big")].drop_duplicates(["side", "time"])
for n, r in enumerate(P.draw([(lambda r: True, 6)], d, 78, lambda r: (r.side, r.opp)), 1): print(f"long{n:02d}", r.ladder, r.kind, r.side, r.time, rat(r.ladder.split(">")[1], 1 if r.side == "long" else -1, r, int(r.brk_i)))
s = B.uniq(LG.load(sys.argv[1], "06_both", "_scenes"))
for n, r in enumerate(P.draw([((lambda r: SL.SIZE[r.ladder] == "big"), 2), ((lambda r: SL.SIZE[r.ladder] == "small"), 2)], s, 78, lambda r: (r.ladder, r.time)), 1): print(f"long_both{n:02d}", r.ladder, r.kind, r.time, rat(r.ladder.split(">")[1], 1, r, int(r.b)), "予約の間", round((r.atr03_buy_trigger - r.atr03_sell_trigger) * 100, 1), "pips 差", round(r.spread_pips, 1), "損", round(r.atr03_buy_risk_opp_pips, 1))
