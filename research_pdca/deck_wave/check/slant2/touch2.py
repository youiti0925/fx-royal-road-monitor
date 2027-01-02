"""離れた触れの列、丸めない利益2倍、合計の数え直し、三角の辺の「0」の理由。使い方: python touch2.py studyの出力 作業フォルダ"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "slant"))
from mk import *
G, TMP = Path(sys.argv[1]), sys.argv[2]; W = M.World(TMP); LAD = ("H4-M15", "H1-M15", "H1-M5", "M15-M5", "M15-M1"); V = {(t, s): R.flip(W.F[t], s) for t in ("M1", "M5", "M15", "H1", "H4") for s in (1, -1)}
def groups(k):
    n, last = 0, -99
    for i in k: n += i - last > 3; last = i
    return n
def sep(h, a, p, q, vp, vq, w, lo=None, hi=None, cut=3):
    """p・q を通る線に、p・q から3本より離れて、高値が ATR×w 以内に来たまとまり。"""
    lo, hi = p if lo is None else lo, q if hi is None else hi; g = (vq - vp) / (q - p)
    return groups([i for i in range(lo, hi + 1) if abs(i - p) > 3 and abs(i - q) > 3 and h[i] >= vp + g * (i - p) - w * a[i]])
gate = lambda d: (d.pull_over == 0) & (d.news == 0) & (d.fall == 0) & (d.band == 0)
print("## 触れの列"); sl = []; tr = []
for l in LAD:
    lt = l.split("-")[1]; d = pd.read_pickle(G / f"slant/USDJPY_{l}_ltf.pkl").assign(l=l); d = d[(d.period == 60) & (d.group == "A") & d.reading.isin(["first", "first_k28"])]; bad = 0
    for r in d.itertuples():
        s = 1 if r.side == "long" else -1; L = V[lt, s]; p, q = int(r.a_i), int(r.b_i); y0, y1 = s * r.y0, s * (r.y0 + r.slope * (q - p)); bad += (sep(L.h, L.a, p, q, y0, y1, .6), sep(L.h, L.a, p, q, y0, y1, .3), sep(L.h, L.a, p, q, y0, y1, .1)) != (r.sep_touches, r.sep_touches_03, r.sep_touches_01)
    t = pd.read_pickle(G / f"tri/USDJPY_{l}_base.pkl").assign(l=l); bt = 0; late = []
    t = t[t.group == "A"]
    for r in t.itertuples():
        s = 1 if r.side == "long" else -1; L = V[lt, s]; a = (int(r.q_h1), int(r.q_h2)); c = (int(r.q_l1), int(r.q_l2)); b = int(r.brk_i); H = (L.h, L.a, *a, L.h[a[0]], L.h[a[1]]); N = (-L.l, L.a, *c, -L.l[c[0]], -L.l[c[1]])
        m = [sep(*x, w) for w in (.6, .3, .1) for x in (H, N)] + [sep(*H, .6, a[0], b - 1), sep(*N, .6, c[0], b - 1)]; bt += m != [r.sep_touches_broken, r.sep_touches_other, r.sep_touches_03_broken, r.sep_touches_03_other, r.sep_touches_01_broken, r.sep_touches_01_other, r.sep_to_break_broken, r.sep_to_break_other]
        late.append((sep(*H, .6, a[0], b - 4), a[1] - a[0], c[1] - c[0]))
    t[["quiet", "span_b", "span_o"]] = late; print(l, "slant 行", len(d), "違い", bad, "| 三角 行", len(t), "違い", bt); sl.append(d); tr.append(t)
    x = pd.read_pickle(G / f"both/USDJPY_{l}_base.pkl"); x = x[x.kind.isin(["SYM", "WEDGE", "FLAT_TOP", "FLAT_BOTTOM"])]
    if l not in ("H1-M15", "M15-M5"):
        L = V[lt, 1]; x = x if len(x) < 4000 else x.sample(3000, random_state=5); n = 0
        for r in x.itertuples():
            a = (int(r.q_h1), int(r.q_h2)); c = (int(r.q_l1), int(r.q_l2)); b = int(r.b); H = (L.h, L.a, *a, L.h[a[0]], L.h[a[1]]); N = (-L.l, L.a, *c, -L.l[c[0]], -L.l[c[1]]); n += [sep(*H, .6), sep(*N, .6), sep(*H, .6, a[0], b), sep(*N, .6, c[0], b)] != [r.sep_up, r.sep_down, r.sep_up_to_now, r.sep_down_to_now]
        print("   両側 行", len(x), "違い", n)
sl, tr = pd.concat(sl), pd.concat(tr)
print("## 2倍の境")
for nm, folder in (("slant", "slant"), ("tri", "tri")):
    d = pd.concat([pd.read_pickle(p) for p in sorted((G / folder).glob("USDJPY_*_?tf.pkl" if nm == "slant" else "USDJPY_*_base.pkl"))]); b = d.group.eq("B") & (nm == "tri"); new = d.rr_top >= 2; old = d.rr_round >= 2; ok = gate(d); s = np.where(d.side == "long", 1, -1); mine = (s * (d.target - d.entry)) / (s * (d.entry - d.stop)); print(nm, "変わる行(決まりも通る)", int((ok & (new != old) & ~b).sum()), "境から0.001以内", int((abs(d.rr_top - 2) < 1e-3).sum()), "自分の計算と 1e-3 より違う", int((abs(mine - d.rr_top) > 2e-3 * d.rr_top.abs().clip(1)).sum()), "通る行 前→後(Aだけ・全部の期間と読み)", int((ok & old & ~b).sum()), int((ok & new & ~b).sum()))
    y = d[ok & (new != old) & ~b]; print(y[["ladder", "group", "side", "time", "rr_round", "rr_top"]].to_string(index=False))
bs = pd.concat([pd.read_pickle(G / f"c3/USDJPY_{l}_base.pkl").assign(l=l) for l in LAD]); bs = bs[bs.method.isin(["reversal", "line_htf", "cont_pull"])]; s = np.where(bs.side == "long", 1, -1); e = (s * (bs.target - bs.entry)) / (s * (bs.entry - bs.stop)); y = bs[gate(bs) & (bs.rr_top >= 2) & (e < 2 - 1e-9)]; print("元の一覧で丸めのために通る行", len(y), y[["ladder", "time", "rr_top"]].values.tolist())
def once(d): return d[gate(d) & (d.rr_top >= 2)].sort_values("time", kind="stable").drop_duplicates(["side", "time"])
def show(n, d, big): o = len(d.drop_duplicates(["side", "opp"])); print("  ", n, "入り", len(d), "場面", o, round(o / (177 if big else 873), 2))
print("## 触れ2回以上の数")
for nm, L, big in (("大", LAD[:2], 1), ("小5分", LAD[2:4], 0), ("小3組", LAD[2:], 0)):
    f = sl[(sl.reading == "first") & sl.l.isin(L)]; print(nm)
    for c in (None, "sep_touches", "sep_touches_03", "sep_touches_01"): show(f"slant {c}", once(f if c is None else f[f[c] >= 2]), big)
    t = tr[(tr.first_plain == 1) & tr.l.isin(L)]; show("三角 今のまま", once(t), big); show("三角 端の間 抜けた側", once(t[t.sep_touches_broken >= 2]), big); show("三角 端の間 両側", once(t[(t.sep_touches_broken >= 2) & (t.sep_touches_other >= 2)]), big); show("三角 抜けまで 抜けた側", once(t[t.sep_to_break_broken >= 2]), big); show("三角 抜けまで 両側", once(t[(t.sep_to_break_broken >= 2) & (t.sep_to_break_other >= 2)]), big); show("三角 抜けまで 抜けた側(抜け直前の3本を除く)", once(t[t.quiet >= 2]), big)
    u = once(t); print("   辺の2点の間の本数(抜けた側)真ん中", u.span_b.median(), "最大", u.span_b.max(), "| 12本以上(2回が入る広さ)", int((u.span_b >= 12).sum()), "| 20本以上(M039)抜けた側", int((u.span_b >= 20).sum()), "両側", int(((u.span_b >= 20) & (u.span_o >= 20)).sum()), "/", len(u), "| 端の間の離れた触れ1回以上", int((u.sep_touches_broken >= 1).sum()))
