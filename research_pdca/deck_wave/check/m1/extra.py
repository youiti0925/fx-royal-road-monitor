"""追加の数: つなげた考えの数、重ねがけ、小さすぎる型、費用の表の照合。使い方: python extra.py c2のフォルダ 作業フォルダ"""
import sys
from base import *
C, TMP = sys.argv[1:3]; m, F, ST = get(TMP); cal = R.news_times(); D = {l: gated(C, l, F, ST, cal)[0] for l in ("M15>M1", "M5>M1", "H1>M5", "M15>M5", "H4>M15")}; ND = 873
sp = (m.ac - m.c).values / .01; mt = m.t.values; S = lambda x: sp[int(np.searchsorted(mt, np.datetime64(pd.Timestamp(x.time)))) - 1]
o_ = lambda v: len({(x.side, x.opp) for x in v}); f_ = lambda v: len({(x.side, x.toptime) for x in v})
def ideas(v, mins):
    """同じ底・同じ押し・mins 分以内の同じ向き のどれかでつながる入りは1つ。"""
    par = {}
    def find(z):
        par.setdefault(z, z)
        while par[z] != z: z = par[z]
        return z
    last = {}
    for n, x in enumerate(v):
        t = pd.Timestamp(x.time); par[find(("o", x.side, x.opp))] = find(n); par[find(("p", x.side, x.toptime))] = find(n)
        if x.side in last and (t - last[x.side][0]).total_seconds() <= mins * 60: par[find(last[x.side][1])] = find(n)
        last[x.side] = (t, n)
    return len({find(n) for n in range(len(v))})
q = lambda v: f"入り{len(v)} 機会{o_(v)} {o_(v)/ND:.2f} 最初{f_(v)} {f_(v)/ND:.2f} つなげる(30分){ideas(v,30)/ND:.2f} (60分){ideas(v,60)/ND:.2f}"
v = union([D["M15>M1"]]); wide = lambda x: (x.p_R - x.p_A) if x.method != "line_htf" else 99
print("15分→1分 今", q(v))
for nm, g in (("損の幅が本当の差の10倍", lambda x: S(x) > 0 and x.stop_pips >= 10 * S(x)), ("本当の差の20倍", lambda x: S(x) > 0 and x.stop_pips >= 20 * S(x)), ("型が15本以上", lambda x: wide(x) >= 15), ("型の高さが押しの1割以上(線は残す)", lambda x: not x.shape_over_pull < .1), ("型の高さが押しの2割以上(線は残す)", lambda x: not x.shape_over_pull < .2), ("三尊の左右比3倍まで", lambda x: not (x.shoulder_ratio > 3 or x.shoulder_ratio < 1 / 3)), ("型に押しの一番先を含む(旗・三角も。線は残す)", lambda x: not x.bottom_above_low == 1), ("線は3回以上", lambda x: not (x.method == "line_htf" and x.touches < 3)), ("差10倍と15本以上", lambda x: S(x) > 0 and x.stop_pips >= 10 * S(x) and wide(x) >= 15)): print("  ", nm, q([x for x in v if g(x)]))
t = pd.read_csv(R.STUDY / "tables/m1_cost_room.csv", encoding="utf-8-sig"); bad = 0
for l, (_, r) in zip(("H1>M5", "M15>M5", "M15>M1", "M5>M1", "H4>M15"), t.iterrows()):
    a = union([D[l]]); net = lambda x: (x.rr_top * x.stop_pips - .5) / (x.stop_pips + .5) >= 2; mine = [len(a), o_(a), np.median([x.stop_pips for x in a]), np.median([S(x) for x in a])] + [round(o_([x for x in a if x.stop_pips >= k * .5]) / ND, 2) for k in (5, 10, 20, 30)] + [round(o_([x for x in a if net(x)]) / ND, 2), round(o_([x for x in a if net(x) and x.stop_pips >= 5]) / ND, 2)]
    alt = round(o_([x for x in a if S(x) > 0 and x.stop_pips >= 5 * S(x)]) / ND, 2); d = [(c, p, float(w)) for c, p, w in zip(t.columns[1:], r.values[1:], mine) if abs(p - w) > .0051]; bad += len(d); print("費用の表", l, "違い", d or 0)
