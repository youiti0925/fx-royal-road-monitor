"""回数・同じ考えの重なり・1分足の質。使い方: python count.py c2のフォルダ 作業フォルダ"""
import sys
from base import *
from collections import Counter
C, TMP = sys.argv[1:3]; m, F, ST = get(TMP); cal = R.news_times(); LADS = ("M15>M1", "M5>M1", "H1>M5", "M15>M5", "H4>M15")
D = {}
for l in LADS: D[l], bad = gated(C, l, F, ST, cal); print(l, "行", len(D[l]), "違い", bad)
dd = {x for x in day(F["M15"].t[F["M15"].t >= START]) if x.weekday() < 5}; ND = len(dd); print("平日", ND)
low = lambda x: len({(x.side, x.opp) for x in x})
def cnt(v): o = len({(x.side, x.opp) for x in v}); f = len({(x.side, x.toptime) for x in v}); return f"入り{len(v)} 機会{o} 1日{o/ND:.2f} 最初だけ{f} 1日{f/ND:.2f}"
sp = (m.ac - m.c).values / .01; pos = np.searchsorted(m.t.values, [np.datetime64(x) for x in ()])
def spr(x): return sp[int(np.searchsorted(m.t.values, np.datetime64(pd.Timestamp(x.time)))) - 1]
print("\n[1] 回数と、損の幅が売値買値の差の何倍か")
for name, ls in (("15分→1分", ("M15>M1",)), ("5分→1分", ("M5>M1",)), ("2組", ("M15>M1", "M5>M1")), ("小5分足2組", ("H1>M5", "M15>M5"))):
    v = union([D[l] for l in ls]); S = np.array([spr(x) for x in v]); st = np.array([x.stop_pips for x in v]); print(name, cnt(v), "| 旗なし", cnt(union([D[l] for l in ls], ("reversal", "line_htf"))))
    print("   差: 真ん中", round(np.median(S), 2), "上1割", round(np.percentile(S, 90), 2), "最大", round(S.max(), 1), "0以下", int((S <= 0).sum()), "列との違い", int((abs(S - [x.spread_pips for x in v]) > .006).sum()), "| 損の幅 真ん中", np.median(st), "3pips未満", int((st < 3).sum()), "5pips未満", int((st < 5).sum()))
    for q in (5, 10, 20, 30):
        a = [x for x, w in zip(v, st) if w >= q * .5]; b = [x for x, w, z in zip(v, st, S) if z > 0 and w >= q * z]; print("  ", q, "倍: 0.5で", cnt(a), "| 本当の差で", cnt(b))
    fix = lambda z: [x for x, w, u in zip(v, st, z) if (x.rr_top * w - u) / (w + u) >= 2]
    print("   差を引いて2倍以上: 0.5で", cnt(fix(S * 0 + .5)), "| 本当の差で", cnt(fix(S)), "| 損の幅はそのまま、利益だけ引く0.5", cnt([x for x, w in zip(v, st) if x.rr_top * w - .5 >= 2 * w]))
v = union([D["M15>M1"]]); hr = Counter(); hs = {}
for x in v: h = ny([x.time])[0].hour; hr[h] += 1; hs.setdefault(h, []).append((spr(x), x.stop_pips))
oh = Counter(ny([x.time])[0].hour for x in {(x.side, x.opp): x for x in v[::-1]}.values())  # 機会は最初の入りの時刻
print("   時間ごと(ニューヨーク時刻: 入り/機会/差の真ん中/差の上1割/損の幅が本当の差の10倍以上の割合)"); print("   ", {h: (hr[h], oh[h], round(float(np.median([a for a, _ in hs[h]])), 2), round(float(np.percentile([a for a, _ in hs[h]], 90)), 2), round(float(np.mean([b >= 10 * a for a, b in hs[h]])), 2)) for h in sorted(hr)})

print("\n[2] 同じ考えのくり返し(15分→1分、旗も入れる)")
opps = {}
for x in v: opps.setdefault((x.side, x.opp), x)
O = sorted(opps.values(), key=lambda x: x.time)
def clusters(v, mins):
    last, n = {}, 0
    for x in v:
        t = pd.Timestamp(x.time); n += x.side not in last or (t - last[x.side]).total_seconds() > mins * 60; last[x.side] = t
    return n
for q in (15, 30, 60, 120, 240): print("  同じ向きで前の入りから", q, "分以内は1つ:", clusters(v, q), "1日", round(clusters(v, q) / ND, 2))
run = np.cumsum(np.r_[1, (np.diff(ST["M15"]) != 0)]); J = np.searchsorted(F["M15"].end, F["M1"].end, side="right") - 1
rid = [run[J[int(x.i)]] for x in v]; print("  15分足の向き1回につき1つ:", len(set(rid)), "1日", round(len(set(rid)) / ND, 2), "| 向き1回の入りの最大", Counter(rid).most_common(1)[0][1]); print("  同じ日・同じ向きは1つ:", len({(x.side, day([x.time])[0]) for x in v}))
per = Counter((x.side, x.opp) for x in v); print("  1機会の入りの数", dict(sorted(Counter(per.values()).items()))); pp = Counter((x.side, x.toptime) for x in {(x.side, x.opp): x for x in v}.values()); print("  1つの押しの機会の数", dict(sorted(Counter(pp.values()).items())))
for nm, z in (("入り", v), ("機会", O)):
    c = Counter(day([x.time])[0] for x in z); a = np.array([c.get(q, 0) for q in dd]); print("  1日の", nm, "真ん中", np.median(a), "0の日", int((a == 0).sum()), "1の日", int((a == 1).sum()), "3以上の日", int((a >= 3).sum()), "上1割", np.percentile(a, 90), "最大", a.max(), str(max(c, key=c.get))[:10], "| 多い1割の日が占める割合", round(np.sort(a)[::-1][:ND // 10].sum() / a.sum(), 2))
def over(A, B, nm):
    ko = {(x.side, x.opp) for x in B}; oa = {(x.side, x.opp) for x in A}; T = {s: np.sort(np.array([np.datetime64(pd.Timestamp(x.time)) for x in B if x.side == s])) for s in ("long", "short")}
    near = set()
    for x in A:
        t = np.datetime64(pd.Timestamp(x.time)); k = np.searchsorted(T[x.side], t - np.timedelta64(30, "m")); 
        if k < len(T[x.side]) and T[x.side][k] <= t + np.timedelta64(30, "m"): near.add((x.side, x.opp))
    print("  ", nm, "同じ底", len(oa & ko), "/", len(oa), "| 同じ底か30分以内の同じ向き", len((oa & ko) | near), "| 相手から見た同じ底", len(oa & ko), "/", len(ko))
sm = union([D["H1>M5"], D["M15>M5"]]); bg = union([D["H4>M15"]]); five = union([D["M5>M1"]])
over(v, union([D["H1>M5"]]), "1時間→5分"); over(v, union([D["M15>M5"]]), "15分→5分"); over(v, sm, "小の5分足2組"); over(v, bg, "大4h→15分"); over(v, five, "5分→1分"); over(v, sm + bg, "5分足2組+大")
print("   5分足2組+15分→1分 の機会の合計(重なりを除く)", len({(x.side, x.opp) for x in v + sm}), "1日", round(len({(x.side, x.opp) for x in v + sm}) / ND, 2))

print("\n[3] 1分足の質"); r = raw(); print("行", len(r), "時刻の重なり", int(r.t.duplicated().sum()), "並び順の乱れ", int((r.t.diff().dt.total_seconds() < 0).sum()), "高安の矛盾", int(((r.h < r[["o", "c"]].max(axis=1) - 1e-9) | (r.l > r[["o", "c"]].min(axis=1) + 1e-9)).sum()), "売値<買値", int((r.ac < r.c).sum()), "欠け", int(r.isna().sum().sum()))
t = m.t.values; gap = np.r_[1, np.diff(t) / np.timedelta64(1, "m")]; N = ny(t); prev = ny(np.r_[t[:1], t[:-1]]); wkend = (gap > 60 * 24) & (prev.weekday >= 4)
print("間(分) 2〜5", int(((gap > 1) & (gap <= 5)).sum()), "6〜60", int(((gap > 5) & (gap <= 60)).sum()), "61分〜1日", int(((gap > 60) & (gap <= 1440)).sum()), "1日より長い", int((gap > 1440).sum())); big = np.nonzero(gap > 60 * 72)[0]; print("  3日より長い", [(str(pd.Timestamp(t[i - 1]))[:16], str(pd.Timestamp(t[i]))[:16]) for i in big])
b = F["M1"]; flat = b.h == b.l; same = np.r_[False, (b.o[1:] == b.o[:-1]) & (b.h[1:] == b.h[:-1]) & (b.l[1:] == b.l[:-1]) & (b.c[1:] == b.c[:-1])]
fr = np.zeros(len(t), int)
for i in range(1, len(t)): fr[i] = fr[i - 1] + 1 if b.c[i] == b.c[i - 1] and flat[i] else 0
roll = N.hour == 17; sun = (N.weekday == 6) & (N.hour < 20); sat = (N.weekday == 5) | ((N.weekday == 6) & (N.hour < 17)) | ((N.weekday == 4) & (N.hour >= 17)); hol = pd.Series(N.strftime("%m-%d")).isin(["12-25", "01-01"]).values
print("動かない足(高=安)", int(flat.sum()), round(flat.mean() * 100, 2), "%", "前と全く同じ足", int(same.sum()), "うち高=安でない", int((same & ~flat).sum()), "止まった足が5本以上続く", int((fr == 5).sum()), "| 17時台の足", int(roll.sum()), "日曜の始まり3時間", int(sun.sum()), "週末の時刻の足", int(sat.sum()))
print("差の真ん中 17時台", round(np.median(sp[roll]), 2), "日曜3時間", round(np.median(sp[sun]), 2), "ほか", round(np.median(sp[~roll & ~sun]), 2))
cg = np.cumsum(gap > 5); cg60 = np.cumsum(gap > 60); marks = {}
def add(k, x): marks.setdefault(k, set()).add((x.time, x.side))
for x in v:
    e = int(x.i); pts = [int(getattr(x, k)) for k in ("p_A", "p_N", "p_Hd", "p_N2", "p_R", "p_B1") if getattr(x, k, None) == getattr(x, k, None)]; a = min(pts) if pts else int(x.top_i)
    if roll[e]: add("17時台(ニューヨーク)", x)
    if sun[e]: add("日曜の始まり3時間", x)
    if sat[e]: add("週末の時刻", x)
    if hol[e]: add("12/25・1/1", x)
    if gap[e] > 1 or gap[e - 1] > 1: add("判断か抜けの足の直前が抜けている", x)
    if cg[e] > cg[a]: add("型の中に6分以上の間", x)
    if cg60[e] > cg60[a]: add("型の中に1時間以上の間(週末など)", x)
    if cg60[e] > cg60[int(x.top_i)]: add("押しの中に1時間以上の間", x)
    if flat[e] or same[e]: add("判断の足が動かない足", x)
    if fr[a:e + 1].max() >= 5: add("型の中に止まった足が5本以上", x)
    if flat[a:e + 1].mean() > .2: add("型の足の2割より多くが動かない足", x)
    if pts and any(flat[k] for k in pts): add("型の点が動かない足の上", x)
    if spr(x) >= 2: add("差が2pips以上", x)
for k, q in marks.items(): w = [x for x in v if (x.time, x.side) not in q]; print("  ", k, len(q), "→ 外すと", cnt(w))
z = set().union(*(marks.get(k, set()) for k in ("17時台(ニューヨーク)", "日曜の始まり3時間", "型の中に6分以上の間", "型の中に止まった足が5本以上", "差が2pips以上"))); print("   上の主な物(17時台・日曜・6分の間・止まった足・差2pips)を全部", len(z), "→", cnt([x for x in v if (x.time, x.side) not in z]))
