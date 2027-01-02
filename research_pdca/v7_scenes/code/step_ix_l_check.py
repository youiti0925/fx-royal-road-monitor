"""実験。観測専用 / 売買未使用。step_ix_l の確かめ: 番号ごとに 3 場面(直した行が有ればそこから。買いと売りの両方)、生の 1 分足から別の書き方(素の繰り返し)で
数え直して表と比べる。「分からない」の行も手で出す。勝ち負けは読まない。
python3 -B step_ix_l_check.py"""
import csv, gzip, io, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
H = timedelta(hours=1); NY, UTC = ZoneInfo("America/New_York"), ZoneInfo("UTC")
T_ = lambda s: datetime.fromisoformat(s)
HA, HB = datetime(2023, 6, 30, 20, 58), datetime(2023, 7, 9, 21, 16)      # 穴(直し 1 の 1)
touch = lambda t0, t1: t0 < HB and t1 > HA + timedelta(minutes=1)
MINS = dict(M5=5, M15=15, H1=60, H4=240)
sat = lambda monday: datetime(monday.year, monday.month, monday.day) - timedelta(2)
UNK = "分からない"


def raw():
    out = []
    for y in (2022, 2023, 2024):
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            r = csv.reader(f); h = next(r); ix = [h.index(k) for k in ("DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose")]
            for x in r:
                d = x[ix[0]]
                if (int(d[6:10]), int(d[:2])) >= (2024, 2): break
                t = datetime(int(d[6:10]), int(d[:2]), int(d[3:5]), int(d[11:13]), int(d[14:16]))
                out.append((t, *(float(x[i]) for i in ix[1:])))
    out.sort(); return out


def group(rows, keyf, endf):
    B = []; last = None
    for t, o, h, l, c in rows:
        k = keyf(t)
        if k != last: B.append([k, o, h, l, c]); last = k
        else:
            b = B[-1]; b[2] = max(b[2], h); b[3] = min(b[3], l); b[4] = c
    return [dict(k=b[0], end=endf(b[0]), o=b[1], h=b[2], l=b[3], c=b[4]) for b in B]


def atr(B):
    v = None; prev = None
    for b in B:
        tr = b["h"] - b["l"] if prev is None else max(b["h"], prev) - min(b["l"], prev)
        v = tr if v is None else v + (tr - v) / 14
        b["atr"] = v; prev = b["c"]
    return B


def tradeday(t):
    d = (t + 2 * H).date()
    if d.weekday() == 5: d -= timedelta(1)
    if d.weekday() == 6: d += timedelta(1)
    return d


def build(m):
    mid = lambda d: datetime(d.year, d.month, d.day)
    B = {}
    for tf, n in (("M5", 5), ("M15", 15), ("H1", 60)):
        B[tf] = atr(group(m, lambda t: t.replace(minute=t.minute - t.minute % n) if n < 60 else t.replace(minute=0), lambda k, n=n: k + timedelta(minutes=n)))
    off = {}
    def nyshift(t):
        k = t.replace(minute=0)
        if k not in off: off[k] = k.replace(tzinfo=UTC).astimezone(NY).utcoffset()
        return t + off[k] + 7 * H
    def h4key(t):
        s = nyshift(t); return s.replace(hour=s.hour - s.hour % 4, minute=0)
    def h4end(k):
        return (k - 7 * H + 4 * H).replace(tzinfo=NY).astimezone(UTC).replace(tzinfo=None)
    B["H4"] = group(m, h4key, h4end)
    keep = []
    for b in B["H4"]:
        s = (b["k"] - 7 * H)                                    # NY の始まり
        if not (s.weekday() == 4 and s.hour >= 17): keep.append(b)
    B["H4"] = atr(keep)
    h1 = [(b["k"], b["o"], b["h"], b["l"], b["c"]) for b in B["H1"]]
    B["D"] = atr(group(h1, tradeday, lambda d: mid(d) + 22 * H))
    wk = lambda t: tradeday(t) - timedelta(tradeday(t).weekday())
    B["W"] = atr(group(h1, wk, lambda d: mid(d) + timedelta(days=4, hours=22)))
    return B


def closed(B, T):
    return [b for b in B if b["end"] <= T]


def swings(B, k, last=10**9, first=0):
    n = len(B); hi, lo = [], []
    for j in range(max(k, first), n - k):
        w = B[j - k:j + k + 1]
        if B[j]["h"] >= max(x["h"] for x in w): hi.append(j)
        if B[j]["l"] <= min(x["l"] for x in w): lo.append(j)
    return hi, lo


LAST20 = set(next(l for l in (Path(__file__).resolve().parents[1] / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if l.startswith("- 20 場面:")).split(":", 1)[1].split())
assert len(LAST20) == 20, "最後に見る 20 場面が読めない"


# 直し 3 の 33(L8): 生の 1 分足・5 分足から AI が手で数えた答え(足の終わりの UTC)。同じ 5 分足に山と谷がある時は 1 分足の先後で並べる。
#  R0321(買い) 12:25 の足は山が 1 分目・谷が 5 分目 = 山が先。谷 11:50→山 12:10、谷 12:25→山 12:50 の 2 段(12:25/12:25 は組でない)
#  R0516(買い) 20:00 の足は山が 2 分目・谷が 5 分目 = 山が先。谷 19:40→山 20:00、谷 20:00→山 20:20 の 2 段
#  X1705(売り) 17:05 の足は谷が 1 分目・山が 4 分目 = 谷が先。この山の後に谷が無いので 0 段
#  X3428(買い) 22:05 の足は山も谷も同じ 1 分 = 先後が分からない。その組は数えず、21:35・21:50・22:45 で終わる 3 段
HAND_L8 = {"R0321": (2, "11:50/12:10 12:25/12:50"), "R0516": (2, "19:40/20:00 20:00/20:20"),
           "X1705": (0, ""), "X3428": (3, "21:20/21:35 21:40/21:50 22:30/22:45")}


def hand():
    import step_ix_l as S
    Q = {q["id"]: q for q in S.materials()}; B = S.build_bars(S.load_m1()); bad = 0
    for i, want in HAND_L8.items():
        o = S.one(B, Q[i]); got = (o["L8"], o["L8_点"]); ok = got == want
        bad += not ok
        print("手の答え L8", i, Q[i]["向き"], "手", want, "道具", got, "○" if ok else "違う")
    print("手の答え L8 違い", bad)
    return bad


def main():
    X = pd.read_csv(TAB / "step_ix_l.csv.gz", comment="#", dtype=str, keep_default_na=False)
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False); M = M[M["組_合わせ"] == "主"].set_index("id")
    sys.path.insert(0, str(HERE / "code")); import step_ix_l as S
    Q = {q["id"]: q for q in S.materials()}                     # 線の点と抜けの時刻(前の表の値)だけ借りる
    m = raw(); B = build(m); mt = [r[0] for r in m]
    import bisect
    rng = np.random.default_rng(777); diff = []; done = 0

    def choose(num):
        k = f"L{num}"
        val = X[~X[k].isin(["", "対象外"])]
        if k + "_前" in X.columns:
            old = X[k + "_前"].replace({"○": "有", "×": "無"}) if k in ("L10", "L11", "L12") else X[k + "_前"]
            ch = X[[str(a) != str(b) for a, b in zip(old, X[k])]]
        else: ch = X.iloc[0:0]
        unk = X[(X[k] == UNK) | X[k + "_理由"].str.startswith(UNK)]
        ids = []
        def add(pool):
            pool = pool[~pool.id.isin(ids) & ~pool.id.isin(LAST20)]
            if not len(pool): return
            have = {M.at[i, "向き"] for i in ids}
            other = pool[~pool["向き"].isin(have)]
            ids.append(str(rng.choice((other if len(other) else pool).id)))
        if num in (5, 10, 11, 12): add(val[val[k] == ("○" if num == 5 else "有")])      # 有・○ の側も必ず 1 つ
        # 直した行を 2 つまで(値になった物)、分からないを 1 つ、残りは値のある行
        add(ch[~ch.id.isin(unk.id)]); add(ch[~ch.id.isin(unk.id)]); add(unk)
        while len(ids) < 4 if num in (5, 10, 11, 12) else len(ids) < 3: add(val)
        if num == 13: ids.append("X2798")
        if len({M.at[i, "向き"] for i in ids}) < 2: add(val)
        return ids

    for num in range(1, 15):
        k = f"L{num}"
        ids_ = choose(num)
        if k + "_前2" in X.columns: ids_ += [i for i in X.id[X[k] != X[k + "_前2"]] if i not in ids_]      # 直し 2 で直した行は全部
        if num in (9, 10, 11, 12, 13): ids_ += [i for i in X.id[X["入る時刻_utc"].str[11:16] == "22:00"] if i not in ids_]
        for i in ids_:
            i = str(i); row = X[X.id == i].iloc[0]; q = Q[i]; r = M.loc[i]
            sg = 1 if r["向き"] == "買い" else -1; T = T_(r["入る時刻_utc"]); E, SL, TP = float(r["入る値段"]), float(r["損切り"]), float(r["利確"])
            m5 = closed(B["M5"], T); e5 = [b["end"] for b in m5]
            brk = e5.index(T_(q["brk"])); conf = e5.index(T_(q["conf"])); bs = e5[brk] - timedelta(minutes=5)
            lt = closed(B[q["ltf"]], T); st = closed(B[q["stf"]], T); le = [b["end"] for b in lt]
            ia = bisect.bisect_left(le, T_(q["a_t"]))
            if q["kind"] in ("斜め", "三角"):
                ib = bisect.bisect_left(le, T_(q["b_t"])); v0, sl = q["a_px"], (q["b_px"] - q["a_px"]) / (ib - ia)
            else: ib, v0, sl = None, q["line_px"], 0.0
            atk = lambda j: v0 + sl * (j - ia)
            atj = lambda j: atk(bisect.bisect_left(le, e5[j]))
            nb = len([b for b in lt if b["end"] <= bs])
            note = ""
            lts = lambda j: le[j] - timedelta(minutes=MINS[q["ltf"]])        # 線の足の始まり
            day = tradeday(T); mon = day - timedelta(day.weekday())       # 直し 2 の 19: 入る時刻がちょうど 22:00 なら新しい日

            def prevwin(d_, mo_):
                p = d_ - timedelta(3 if d_.weekday() == 0 else 1)
                da = sat(p) if p.weekday() == 0 else datetime(p.year, p.month, p.day) - 2 * H
                w = mo_ - timedelta(7)
                return touch(da, datetime(p.year, p.month, p.day) + 22 * H), touch(sat(w), datetime(w.year, w.month, w.day) + timedelta(days=4, hours=22))
            if k == "L4" and touch(lts(ia), T): v = UNK
            elif k == "L3" and q["kind"] in ("斜め", "三角") and touch(lts(ia), T): v = UNK
            elif k == "L1":
                L = float(row["線の値段_入る時"]); got = 0
                for tf in ("H1", "H4", "D"):
                    y = closed(B[tf], T); hi, lo = swings(y, 5, first=max(0, len(y) - 250))
                    px = [y[j]["h"] for j in hi] + [y[j]["l"] for j in lo]
                    near = [p for p in px if abs(p - L) <= .25 * y[-1]["atr"] + 1e-9]; got += bool(near); note += f"{tf}:{near[:2]} 幅{25*y[-1]['atr']:.1f}p "
                v = str(got)
            elif k == "L2":
                ja, jb = ia, bisect.bisect_left(le, T_(q["b_t"]))
                top = q["name"].startswith("三尊"); seg = range(ja + 1, jb)
                head = max(seg, key=lambda j: lt[j]["h"]) if top else min(seg, key=lambda j: lt[j]["l"])
                f = (lambda j: lt[j]["l"]) if top else (lambda j: -lt[j]["h"])
                i1 = min(range(ja + 1, head), key=f); i2 = min(range(head + 1, jb), key=f)
                key = "l" if top else "h"
                a = [b for b in lt if b["end"] <= bs][-1]["atr"]
                v = str(round(sg * (lt[i2][key] - lt[i1][key]) / (i2 - i1) / a, 4)); note = f"首 {lt[i1][key]}({le[i1]}) {lt[i2][key]}({le[i2]}) ATR{a*100:.2f}p"
            elif k == "L3":
                a = lt[nb - 1]["atr"]; up = q["upper"]; got = []
                ib_ = bisect.bisect_left(le, T_(q["b_t"]))
                cand = {ia, ib_}
                for j in range(ia, nb):
                    if j < 2 or j + 2 >= len(lt): continue
                    w = lt[j - 2:j + 3]
                    piv = lt[j]["h"] >= max(x["h"] for x in w) if up else lt[j]["l"] <= min(x["l"] for x in w)
                    if piv and abs((lt[j]["h"] if up else lt[j]["l"]) - atk(j)) <= .1 * a + 1e-9: cand.add(j)
                for j in sorted(cand):
                    if got and j - got[-1] < 4:
                        if j == ib_: got[-1] = j
                        continue
                    got.append(j)
                v = str(len(cand)); note = " ".join(f"{le[j]:%d %H:%M}" for j in sorted(cand)) + f" まとめると{len(got)}"
            elif k == "L4":
                cut = sum(1 for j in range(ia, nb) if min(lt[j]["o"], lt[j]["c"]) < atk(j) - 1e-9 and max(lt[j]["o"], lt[j]["c"]) > atk(j) + 1e-9)
                v = str(round(cut / (nb - ia), 4)); note = f"{cut}/{nb-ia}"
            elif k in ("L5", "L9", "L10", "L11"):
                if k == "L5": day = tradeday(e5[brk] - timedelta(minutes=1)); mon = day - timedelta(day.weekday())
                D = [b for b in B["D"] if b["k"] < day][-1]; W = [b for b in B["W"] if b["k"] < mon][-1]
                lv = dict(PDH=D["h"], PDL=D["l"], PWH=W["h"], PWL=W["l"])
                dh, wh = prevwin(day, mon)
                if k == "L5":
                    h1 = [b for b in B["H1"] if b["end"] <= bs]; hi, lo = swings(h1, 5)
                    lv.update(SH=h1[hi[-1]]["h"], SL=h1[lo[-1]]["l"])
                    hits = [n for n, x in lv.items() if any((m5[j]["c"] - x) * sg > 1e-9 and (m5[j - 1]["c"] - x) * sg <= 1e-9 for j in range(brk, conf + 1))]
                    v = UNK if dh or wh or touch(bs, e5[conf]) else "○" if hits else "×"; note = f"{ {n: round(x,3) for n,x in lv.items()} } 越え{hits}"
                elif k == "L9":
                    h, l = D["h"], D["l"]; md = (h + l) / 2
                    if (sg > 0 and E > h + 1e-9) or (sg < 0 and E < l - 1e-9): v = "2"
                    elif (sg > 0 and md + 1e-9 < E <= h + 1e-9) or (sg < 0 and l - 1e-9 <= E < md - 1e-9): v = "1"
                    else: v = "0"
                    def pl(h, l):
                        md = (h + l) / 2
                        if (E > h + 1e-9) if sg > 0 else (E < l - 1e-9): return "2"
                        return "1" if ((md + 1e-9 < E <= h + 1e-9) if sg > 0 else (l - 1e-9 <= E < md - 1e-9)) else "0"
                    wk_ = "" if wh else pl(W["h"], W["l"])
                    assert row["L9_前の週"] == wk_, (i, row["L9_前の週"], wk_)
                    if dh: v = UNK
                    note = f"E{E} 前日{h}/{l} 前週{W['h']}/{W['l']}→{wk_}"
                elif k == "L10":
                    xs = [lv["PDH"], lv["PWH"]] if sg > 0 else [lv["PDL"], lv["PWL"]]
                    v = UNK if dh or wh else "有" if any(min(E, TP) + 1e-9 < x < max(E, TP) - 1e-9 for x in xs) else "無"; note = f"E{E} TP{TP} {xs}"
                else:
                    cents = [x / 2 for x in range(200, 320)]
                    beyond = lambda x: -1e-9 <= (SL - x) * sg <= .05 + 1e-9
                    hits = [x for x in list(lv.values()) + cents if beyond(x)]
                    v = UNK if dh or wh else "有" if hits else "無"; note = f"SL{SL} {hits}"
            elif k == "L6":
                y = [b for b in st if b["end"] <= bs]; w = 2 * y[-1]["atr"]; cnt = 0
                while cnt < len(y):
                    cl = [b["c"] for b in y[len(y) - cnt - 1:]]
                    if max(cl) - min(cl) > w + 1e-9: break
                    cnt += 1
                first = y[len(y) - cnt - 1 if len(y) > cnt else 0]["end"] - timedelta(minutes=MINS[q["stf"]])
                v = UNK if touch(first, T) else str(cnt); note = f"幅{w*100:.1f}p"
            elif k in ("L7", "L8"):
                tch = e5.index(T_(q["ret"]))
                best = None
                for j in range(brk, tch):
                    x = m5[j]["h"] if sg > 0 else m5[j]["l"]
                    if best is None or (x - best) * sg >= 0: best, p = x, j
                if touch(bs, T):
                    v = UNK
                elif k == "L7":
                    va = (best - atj(brk)) * sg / (p - brk + 1); vb = (best - atj(tch)) * sg / (tch - p); v = str(round(vb / va, 4))
                    note = f"先 {best}({e5[p]:%H:%M}) 戻り {e5[tch]:%H:%M}"
                else:
                    ev = []
                    for j in range(p + 1, tch):
                        w = m5[j - 2:j + 3]
                        if len(w) < 5: continue
                        hi_ = m5[j]["h"] >= max(x["h"] for x in w); lo_ = m5[j]["l"] <= min(x["l"] for x in w)
                        a_, b_ = (lo_, hi_) if sg > 0 else (hi_, lo_)
                        if a_: ev.append((j, 0))
                        if b_: ev.append((j, 1))
                    # 直し 3 の 33: 同じ足に山と谷があれば 1 分足の先後。同じ 1 分なら両方の順で数えて少ない方。
                    # 同じ値段のとなり合う山(谷)は 1 つ(間に反対の種類が無ければ落とす。直し 2 の 18)。typ 0 = 買いは谷・売りは山
                    val_ = lambda j, typ: m5[j]["l"] if (typ == 0) == (sg > 0) else m5[j]["h"]
                    def first_in(j, typ):
                        x = m[bisect.bisect_left(mt, e5[j] - timedelta(minutes=5)):bisect.bisect_left(mt, e5[j])]
                        col = 3 if (typ == 0) == (sg > 0) else 2
                        for n_, r_ in enumerate(x):
                            if r_[col] == val_(j, typ): return n_
                        raise AssertionError((i, e5[j]))
                    both = sorted({j for j, t_ in ev if t_ == 0} & {j for j, t_ in ev if t_ == 1})
                    unk_ = [j for j in both if first_in(j, 0) == first_in(j, 1)]
                    counts = []
                    for mask in range(2 ** len(unk_)):
                        key = {}
                        for j, t_ in ev:
                            if j in unk_: key[j, t_] = (j, t_ ^ (mask >> unk_.index(j) & 1))
                            elif j in both: key[j, t_] = (j, first_in(j, t_))
                            else: key[j, t_] = (j, 0)
                        seq = sorted(ev, key=key.get)
                        kept, last, since = [], {}, {}
                        for j, t_ in seq:
                            other = 1 - t_
                            if t_ in last and abs(val_(j, t_) - last[t_]) < 1e-9 and not since.get(t_): since[other] = True; continue
                            last[t_] = val_(j, t_); since[t_] = False; since[other] = True; kept.append(t_)
                        cnt, have = 0, False
                        for t_ in kept:
                            if t_ == 0: have = True
                            elif have: cnt += 1; have = False
                        counts.append(cnt)
                    cnt = min(counts)
                    v = str(cnt); note = f"{p}..{tch}"
            elif k == "L12":
                v = "有" if any(min(E, TP) + 1e-9 < x < max(E, TP) - 1e-9 for x in range(100, 200, 5)) else "無"; note = f"E{E} TP{TP}"
            elif k == "L13":
                ws = sat(mon); ds = ws if day.weekday() == 0 else datetime(day.year, day.month, day.day) - 2 * H
                xd = m[bisect.bisect_left(mt, ds)]; xw = m[bisect.bisect_left(mt, ws)]
                if xd[0] >= T or xw[0] >= T or touch(ds, xd[0]) or touch(ws, xw[0]): v = UNK      # その日の足がまだ無い / 穴
                else: v = str(int((E - xd[1]) * sg > 1e-9) + int((E - xw[1]) * sg > 1e-9))
                note = f"E{E} 日{xd[1]}({xd[0]:%m-%d %H:%M}) 週{xw[1]}({xw[0]:%m-%d %H:%M})"
            elif k == "L14":
                a = closed(B["H1"], T)[-1]["atr"]; v = UNK if touch(T - 14 * H, T) else str(round(abs(E - SL) / a, 4)); note = f"幅{abs(E-SL)*100:.1f}p ATR{a*100:.2f}p"
            done += 1
            t = UNK if row[k + "_理由"].startswith(UNK) else row[k]
            same = t == v or v != UNK and t != UNK and (k in ("L1", "L2", "L3", "L4", "L6", "L7", "L8", "L9", "L13", "L14") and abs(float(t) - float(v)) < 2e-4)
            print(k, i, r["向き"], "表", t, "別", v, "○" if same else "違う", note[:200])
            if not same: diff.append((k, i, t, v))
    print("調べた", done, "違い", len(diff), diff)
    return len(diff) + hand()


if __name__ == "__main__":
    main()
