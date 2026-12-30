"""実験。観測専用 / READY通知不可 / 売買未使用。
v6: 場面を上の足から作る(K09 / K29): 波 -> 半分〜6割の帯か役割が変わった線まで戻る -> その中で下の足の型 -> 首抜け / 首まで戻り。
ほかの関門は v5 の判定をそのまま呼んで使う(v5.evaluate)。結果(勝ち負け・出方)は計算しない。入る分より後の値は使わない。
python -B v6.py scan A B DIR      月 A..B-1 (0 = 2022-02) -> DIR/mom_MM.csv, pat_MM.csv, scn_MM.csv
python -B v6.py cut CSV A B OUT   CSV の A..B-1 行を、入る分より後を消して作り直して比べる
AI の仮定: ../assumptions.csv"""
import sys
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.append(str(ROOT / "research_pdca/v5/code"))
import v5                                                   # noqa: E402  (部品。成績は計算しない)
from v5 import v4, np, pd, JST, Z, BUF, DTF, KTF, items, mir, MONTHS  # noqa: E402

EPS = 1e-9
MARGIN = .25                                  # 50-61.8% の帯の余白 = 波の足の ATR × これ
FLIP_TFS = dict(BIG=("H4", "H1"), SMALL=("H1", "M15"))
BOTTOMS = ("L1", "L2", "L3", "LS", "head", "RS")
KINDJ = dict(double="二つ底/天井", triple="三つ底/天井", hs="逆三尊/三尊")
WPQ = dict(H1=576, M15=192, M5=576)           # 型の前の動きを見る本数(約2日)

# 型の段階(順)。moments の行にもそのまま持つ
PSTAGE = ["MINH", "WAVE", "ORIGIN", "INPULL", "REACH", "ZONE", "K34", "PQA", "PQB", "PQC", "PQD"]
# 入る瞬間の関門(順)
MGATES = ["K08", "K15", "RANGE", "K14", "A_time", "A_far", "K43", "K24", "K27", "K28", "K33", "K30", "K56", "K10",
          "K03", "K05", "K06", "K25", "K40", "K42", "K45", "K48", "K49", "K50"]
FLAGS = PSTAGE + MGATES
NAME = dict(v5.NAME)
NAME.update(MINH="型の高さが最低幅以上(大15pips/小10pips)", WAVE="同じ向きの波がある(大=4時間足 / 小=1時間足)", ORIGIN="波の始まりを実体で割っていない",
            INPULL="型が波の端より後(戻りの中)", REACH="戻りが帯(50-61.8%)か役割が変わった線に届いた", ZONE="型の底が全部その帯の中",
            K34="二つの山/底の差0.5ATR以内", K10="壁/キリ番(1円)がATR×3以内にない", K14="押し安値/波の始まりを実体で割っていない",
            K30="3つの根拠が2つ以上", K33="首を実体で抜けた型", K40="帯の中の反転の足", K56="利確(波の足の山谷)が損切りの2倍以上",
            K28="実体で0.3ATR抜け+次の足", RANGE="波の足がレンジでない")


# ---------------- 下の足(型を探す足) ----------------
class TF:
    """v4.pattern_cands / v4.shapes に渡す、好きな足の箱。"""
    def __init__(self, c, tf):
        x = c.X[tf]; o, h, l, cl = (x[k].values for k in "ohlc"); a = c.X["atr"][tf]
        end = c.ends[tf]; start = end - np.timedelta64(dict(M5=5, M15=15)[tf], "m")
        self.d = SimpleNamespace(o=o, h=h, l=l, c=cl, a=a, n=len(x), mirror=(-h, -l, -cl, -o), end=end,
                                 hole=np.r_[False, np.diff(start) > np.timedelta64(60, "m")])
        self.P6 = [tuple((p[0], int(p[1]), float(p[2])) for p in P[-6:]) for P in v4.gen.reversal({"h": h, "l": l, "a": a}, 2.0)]


def m5_of(c, tf, j):
    """下の足 j が閉じた時点の、最後の5分足。"""
    return int(np.searchsorted(c.d.end["M5"], c.ends[tf][j], "right")) - 1


def all_patterns(c, size):
    """首を K28 で抜けた型の全部(期間全部。どの足でも i+1 本までしか使わない)。型の点は5分足の番号に直す。"""
    def f():
        tf = "M15" if size == "BIG" else "M5"
        t = c.m(("tfbox", tf), lambda: TF(c, tf)); d = t.d
        out = []
        for p in v4.pattern_cands(t, 0, d.n - 1):
            if not p["k28"]: continue
            i = int(p["brk"]); sg = p["sg"]
            kc = m5_of(c, tf, i + 1); b5 = m5_of(c, tf, i)
            if kc <= b5 or kc > c.d.n - 1: continue
            pts5 = []
            for nm, b, val in p["pts"]:
                if tf == "M5": pts5.append((nm, b, val)); continue
                z = m5_of(c, tf, b); a = int(np.searchsorted(c.d.end["M5"], c.ends[tf][b] - np.timedelta64(15, "m"), "right"))
                low = (nm in BOTTOMS) == (sg > 0)
                arr = (c.d.l if low else c.d.h)[a:z + 1]
                j = a + int(np.argmin(arr) if low else np.argmax(arr)) if len(arr) else z
                pts5.append((nm, int(j), val))
            r = dict(p, ptf=tf, pts=pts5, tpts=p["pts"], tbrk=i, brk=b5, kc=kc, q=int(min(b for _, b, _ in pts5)),
                     line_tf="M5" if tf == "M5" else "M15", cid=f"6{size[0]}{p['cid']}_{i}")
            out.append(r)
        return out
    return c.m(("allpat", size), f)


def quality(c, r):
    """型らしさ(v5 の a〜d)を型の足で。"""
    def f():
        tf = r["ptf"]; t = c.m(("tfbox", tf), lambda: TF(c, tf)); d = t.d
        sg, i = r["sg"], r["tbrk"]
        lo, hi, cl, _ = mir(d, sg)
        h = r["height"]; neck = sg * r["line"]
        A1 = float(c.X["atr"]["H1"][c.n_at("H1", d.end[i]) - 1])
        val = {nm: sg * v for nm, _, v in r["tpts"]}; deep = sg * r["deep"]
        first = min(b for _, b, _ in r["tpts"])
        if r["kind"] == "hs": form = (min(val["LS"], val["RS"]) - val["head"]) / h
        else:
            ends = [val[k] for k in ("L1", "L2", "L3") if k in val]; form = (max(ends) - min(ends)) / h
        side = np.sign(cl[first:i] - neck); side = side[side != 0]
        crosses = int((np.diff(side) != 0).sum())
        a = max(0, first - WPQ[tf]); j = first - 1
        while j >= a and lo[j] >= deep - EPS: j -= 1
        seg = hi[j + 1:first + 1]; prior = float(seg.max() - deep) if len(seg) else 0.0
        return dict(PQA=bool(h >= A1 - EPS), PQB=bool(form >= .25 - EPS if r["kind"] == "hs" else form <= .25 + EPS),
                    PQC=bool(crosses <= 2), PQD=bool(prior >= 2 * h - EPS), height=round(100 * h, 1), atr_h1=round(100 * A1, 1),
                    form=round(float(form), 3), crosses=crosses, prior=round(100 * prior, 1), start=int(j + 1), first=int(first))
    return c.m(("q6", r["cid"], r["brk"]), f)


# ---------------- 役割が変わった線(K36) ----------------
def flips(c, tf, sg):
    """波の向き sg に対して: 古い山(買い)/谷(売り)。実体 0.3ATR(5分足)抜け+次の足が最初に出た5分足 = brk(無ければ -1)。"""
    def f():
        d = c.d; x = c.X[tf]; he = c.ends[tf]
        T, B = v4.dow.pivots(x)
        lo, hi, cl, op = mir(d, sg)
        price = (x.h if sg > 0 else x.l).values
        n = d.n - 1
        cond = (cl[1:n] > op[1:n])
        out = []
        for q in sorted(T if sg > 0 else B):
            if q + 5 >= len(x): continue
            known = int(np.searchsorted(d.end["M5"], he[q + 5], "right")) - 1
            line = float(price[q]); L = sg * line
            a0 = max(known + 1, 1); brk = -1; z0 = a0
            while z0 < n:
                z = min(z0 + 3000, n)
                thr = L + .3 * d.a[z0:z]
                hit = np.flatnonzero((cl[z0:z] >= thr) & cond[z0 - 1:z - 1] & (cl[z0 + 1:z + 1] > cl[z0:z]) & (cl[z0 - 1:z - 1] < thr))
                if len(hit): brk = z0 + int(hit[0]); break
                z0 = z
            out.append(dict(q=int(q), tf=tf, line=round(line, 3), sg=sg, known=known, brk=brk))
        return out
    return c.m(("flips", tf, sg), f)


def flip_detail(c, fl):
    """抜ける前の役割で2回以上(K36)・強い抜け(K36)・抜け3回未満と止まり2回以上(K23)。-> dict"""
    def f():
        sg, tf, i = fl["sg"], fl["tf"], fl["brk"]
        o, h, l, cl = c.arr[tf]; z = c.n_at(tf, c.d.end["M5"][i - 1])
        a = max(0, z - dict(H4=60, H1=240, M15=960)[tf])                       # 抜けの前 約10日
        got, passes = v5.touch_events(o, h, l, cl, c.X["atr"][tf], fl["line"], a, z)
        side = np.where(cl[a:z] > fl["line"] + Z, 1, np.where(cl[a:z] < fl["line"] - Z, -1, 0)); side = side[side != 0]
        breaks = int((np.diff(side) != 0).sum())
        role = [k for k, s in got if s == -sg]
        body = sg * (c.d.c[i:i + 2] - c.d.o[i:i + 2])
        strong = bool((body >= c.d.a[i:i + 2] - EPS).any())
        n4 = c.n_at("H4", c.d.end["M5"][i])
        hp = c.m(("hp", n4), lambda: [p for p, _ in v4.upper.pivots_k(c.bars_("H4", n4, 600), 2)])
        A4 = float(c.X["atr"]["H4"][n4 - 1])
        f1 = any(abs(p - fl["line"]) <= .25 * A4 for p in hp); f2 = len(got) >= 3
        f3 = abs(fl["line"] - round(fl["line"])) <= .20 + EPS; f4 = breaks < 3
        return dict(role=len(role), touches=len(got), passes=len(passes), breaks=breaks, strong=strong, marks=[int(k) for k, _ in got],
                    role_marks=[int(k) for k in role], grade=int(f1) + int(f2) + int(f3) + int(f4),
                    k36=bool(len(role) >= 2 and strong), k23=bool(f4 and len(got) >= 2))
    return c.m(("fd", fl["tf"], fl["sg"], fl["q"]), f)


# ---------------- 場面 ----------------
def origin_broken(c, tf, leg, sg, k):
    """波の始まりを、波の足の終値が割ったか(K14)。"""
    n = c.n_at(tf, c.d.end["M5"][k])
    cl = c.arr[tf][3][leg["s"] + 1:n]
    return bool((sg * (cl - leg["S"]) < -EPS).any())


def scene(c, size, r):
    """型が確定した足 kc の時点の場面(それより後は見ない)。-> dict"""
    sg, kc = r["sg"], r["kc"]; tf = DTF[size]; T = c.d.end["M5"][kc]
    s = dict(ok=False, why="", A=False, C=False, C_design=False, A_deep=False, C_deep=False, reachA=False, reachC=False, flip=None, band=None,
             S=None, F=None, pb=None, depth=None, fbar=None, legS=None, lines_in_leg=0, lines_qualified=0)
    g = c.flow(size, sg, kc)
    if isinstance(g, str): s["why"] = g; return s
    F, S, fbar = g["F"], g["S"], g["fbar"]; leg = g["leg"]
    R = sg * (F - S)
    if R <= 0: s["why"] = "noleg"; return s
    A = float(c.X["atr"][tf][c.n_at(tf, T) - 1]); m = MARGIN * A
    zlo, zhi = sg * F - .618 * R - m, sg * F - .5 * R + m
    lo = mir(c.d, sg)[0]
    bots = [j for nm, j, _ in r["pts"] if nm in BOTTOMS]
    vals = [sg * v for nm, _, v in r["pts"] if nm in BOTTOMS]
    first = min(b for _, b, _ in r["pts"])
    pbm = float(lo[fbar + 1:kc + 1].min()) if fbar < kc else float(sg * F)
    s.update(ok=True, S=float(S), F=float(F), pb=float(sg * pbm), depth=round(float((sg * F - pbm) / R), 3), fbar=int(fbar), legS=int(leg["s"]),
             legE=int(leg["e"]), atr_leg=A, band=(round(min(sg * zlo, sg * zhi), 3), round(max(sg * zlo, sg * zhi), 3)),
             origin=not origin_broken(c, tf, leg, sg, kc), inpull=bool(first > fbar))
    s["reachA"] = bool(pbm <= zhi + EPS)
    s["A"] = bool(s["reachA"] and min(vals) >= zlo - EPS and max(vals) <= zhi + EPS)
    s["A_deep"] = bool(s["reachA"] and zlo - EPS <= min(vals) <= zhi + EPS)
    # 役割が変わった線: 波の間に抜いた、波の足(か1つ下)の山(谷)
    start5 = int(np.searchsorted(c.d.end["M5"], (c.X[tf].t.iat[leg["s"]] - JST).to_datetime64(), "right"))
    cands = []
    for ftf in FLIP_TFS[size]:
        for fl in flips(c, ftf, sg):
            if not (0 <= fl["brk"] and start5 <= fl["brk"] <= fbar and fl["brk"] + 1 <= kc): continue
            L = sg * fl["line"]
            if not (sg * S < L < sg * F): continue
            if not L - Z - EPS <= min(vals) <= L + Z + EPS: continue          # 今その線に上から触れていない(型の一番深い点が線の帯の中にない)
            cands.append(fl)
    s["lines_in_leg"] = len(cands)
    best = None
    for fl in cands:
        L = sg * fl["line"]
        inz = bool(min(vals) >= L - Z - EPS and max(vals) <= L + Z + EPS)
        deep_in = True
        d = flip_detail(c, fl)
        cross = len(v5.crossings(c, fl["line"], kc))
        q = bool(d["k36"] and d["k23"] and cross < v5.CROSS_MAX)
        if inz: s["C_design"] = True
        if not q: 
            if best is None or (inz, deep_in) > (best[0][1], best[0][2]): best = ((False, inz, deep_in, d["grade"]), dict(fl, cross=cross, ok=False, **d))
            continue
        s["lines_qualified"] += 1
        s["reachC"] = True
        if inz: s["C"] = True
        if deep_in: s["C_deep"] = True
        key = (True, inz, deep_in, d["grade"])
        if best is None or key > best[0]: best = (key, dict(fl, cross=cross, ok=True, **d))
    if best: s["flip"] = best[1]
    return s


def pattern_row(c, size, r):
    """型の段階の答え(型が確定した足の時点)。"""
    sg = r["sg"]; kc = r["kc"]
    s = scene(c, size, r); q = quality(c, r)
    st = dict(MINH=bool(100 * r["height"] >= v4.MIN_H[size] - EPS), WAVE=s["ok"])
    st["ORIGIN"] = bool(s["ok"] and s["origin"]); st["INPULL"] = bool(s["ok"] and s["inpull"])
    st["REACH"] = bool(s["reachA"] or s["reachC"]); st["ZONE"] = bool(s["A"] or s["C"])
    st["K34"] = bool(r["kind"] == "hs" or r["diff"] <= .5 + EPS)
    st.update({x: q[x] for x in ("PQA", "PQB", "PQC", "PQD")})
    return s, q, st


# ---------------- turn: 線/首の帯で折り返した後、次の5分足の始値(5pips以内の時だけ) ----------------
TURN_HOLD = 2        # 安値 L の後、L を下回らない5分足の本数
TURN_NEAR = .05      # 入る値段が線/首から 5pips 以内の時だけ(追いかけない)
TURN_BROKE = .10     # 終値が線の 10pips 逆へ出たら、その線は終わり(v5 と同じ幅)


def turn_scan(c, sg, line, a, b):
    """線/首 line の帯(±3pips)の中の折り返しの安値 j(a <= j)。-> ([(k, j)], 遠くて入らなかった数)。k = j+2 の足で決める。"""
    d = c.d; lo, hi, cl, op = mir(d, sg); L = sg * line
    out = []; skipped = 0; last = None
    for j in range(max(a, 1), min(b, d.n - TURN_HOLD)):
        if (cl[j:j + TURN_HOLD + 1] < L - TURN_BROKE - EPS).any(): break
        if not (L - Z - EPS <= lo[j] <= L + Z + EPS and lo[j] <= lo[j - 1] and lo[j + 1:j + TURN_HOLD + 1].min() >= lo[j]): continue
        if last is not None and not (lo[last + 1:j + 1] > L + Z + EPS).any(): continue
        k = j + TURN_HOLD
        got = v4.entry_at(c, dict(sg=sg), k)
        if got is None: continue
        if abs(sg * got[1] - L) > TURN_NEAR + EPS:
            skipped += 1; continue
        out.append((k, j)); last = j
    return out, skipped


def flip_turns(c, size):
    """型を使わない線の折り返し: 開いた場面(波が生きている)の中の、資格のある役割が変わった線で。-> (rows, 遠くて入らなかった)
    rows = dict(k, j, sg, fl(線), s(場面))。どの行も足 k までの値だけ。"""
    def f():
        d = c.d; tf = DTF[size]; out = []; skipped = []
        for sg in (1, -1):
            lines = [fl for ftf in FLIP_TFS[size] for fl in flips(c, ftf, sg) if fl["brk"] >= 0]
            if not lines: continue
            LL = np.array([sg * fl["line"] for fl in lines]); BK = np.array([fl["brk"] for fl in lines])
            lo, hi, cl, op = mir(d, sg)
            isl = np.flatnonzero((lo[1:-2] <= lo[:-3]) & (lo[2:-1] >= lo[1:-2]) & (lo[3:] >= lo[1:-2])) + 1
            last = {}
            for j in isl:
                j = int(j); k = j + TURN_HOLD
                hit = np.flatnonzero((np.abs(lo[j] - LL) <= Z + EPS) & (BK < j))
                if not len(hit): continue
                g = c.flow(size, sg, k)
                if isinstance(g, str): continue
                F, S, fbar = g["F"], g["S"], g["fbar"]; leg = g["leg"]
                if not (fbar < j and sg * (F - S) > 0): continue
                if origin_broken(c, tf, leg, sg, k): continue
                start5 = int(np.searchsorted(d.end["M5"], (c.X[tf].t.iat[leg["s"]] - JST).to_datetime64(), "right"))
                for i in sorted(hit, key=lambda i: (abs(lo[j] - LL[i]), i)):
                    fl = lines[i]; L = float(LL[i])
                    if not (sg * S < L < sg * F and start5 <= fl["brk"] <= fbar): continue
                    if (cl[fbar:k + 1] < L - TURN_BROKE - EPS).any(): continue
                    key = (fl["tf"], fl["q"])
                    if key in last and not (lo[last[key] + 1:j + 1] > L + Z + EPS).any(): continue
                    det = flip_detail(c, fl); cross = len(v5.crossings(c, fl["line"], k))
                    if not (det["k36"] and det["k23"] and cross < v5.CROSS_MAX): continue
                    got = v4.entry_at(c, dict(sg=sg), k)
                    if got is None: break
                    if abs(sg * got[1] - L) > TURN_NEAR + EPS:
                        skipped.append(k); break
                    last[key] = j
                    A = float(c.X["atr"][tf][c.n_at(tf, d.end["M5"][k]) - 1]); m = MARGIN * A
                    R = sg * (F - S); zlo, zhi = sg * F - .618 * R - m, sg * F - .5 * R + m
                    pbm = float(lo[fbar + 1:k + 1].min())
                    s = dict(ok=True, why="", S=float(S), F=float(F), pb=float(sg * pbm), depth=round(float((sg * F - pbm) / R), 3), fbar=int(fbar),
                             legS=int(leg["s"]), legE=int(leg["e"]), atr_leg=A, band=(round(min(sg * zlo, sg * zhi), 3), round(max(sg * zlo, sg * zhi), 3)),
                             origin=True, inpull=True, reachA=bool(pbm <= zhi + EPS), reachC=True, A=bool(zlo - EPS <= lo[j] <= zhi + EPS), C=True,
                             flip=dict(fl, cross=cross, ok=True, **det))
                    out.append(dict(k=k, j=j, sg=sg, fl=fl, s=s))
                    break
        return out, skipped
    return c.m(("flipturns", size), f)


def flip_r(size, fl):
    """型のない線の行を、判定に渡す形にする。"""
    sg = fl["sg"]
    return dict(type="flip", kind="flip", sg=sg, line=fl["line"], line_tf=fl["tf"], q=fl["q"], brk=fl["brk"], tbrk=-1, kc=fl["brk"] + 1, k28=True, diff=0.0,
                height=None, deep=None, end=None, pts=[], tpts=[], ptf="M5", cid=f"6{size[0]}F{fl['tf']}{fl['q']}{'U' if sg > 0 else 'D'}")


def flip_axis_b(c, size, x):
    """線の折り返しの所に、帯の中の型(首抜け済み・型らしさ・K34)があるか(軸B)。-> (B, 型 or None)"""
    sg, k = x["sg"], x["k"]; L = sg * x["fl"]["line"]; zl, zh = sorted(sg * v for v in x["s"]["band"])
    for p in all_patterns(c, size):
        if p["sg"] != sg or not (k - 288 <= p["kc"] <= k): continue
        vals = [sg * v for nm, _, v in p["pts"] if nm in BOTTOMS]
        inz = (min(vals) >= L - Z - EPS and max(vals) <= L + Z + EPS) or (min(vals) >= zl - EPS and max(vals) <= zh + EPS)
        if inz and (p["kind"] == "hs" or p["diff"] <= .5 + EPS) and all(quality(c, p)[q] for q in ("PQA", "PQB", "PQC", "PQD")): return True, p
    return False, None


# ---------------- 1 つの瞬間 ----------------
def swing_target(c, size, sg, k, e, s):
    """入る値段より先で一番近い、波の足の確定した山(谷)。波の端も数える。-> (値段, 名前)"""
    tf = DTF[size]; n = c.n_at(tf, c.d.end["M5"][k])
    T, B = c.m(("piv", tf), lambda: v4.dow.pivots(c.X[tf]))
    px = c.arr[tf][1 if sg > 0 else 2]
    cand = [(sg * float(px[j]), f"{dict(H4='4時間足', H1='1時間足')[tf]}の{'山' if sg > 0 else '谷'}", int(j))
            for j in (T if sg > 0 else B) if j + 5 < n and j >= n - 500]
    hi = mir(c.d, sg)[1]
    F = max(sg * s["F"], float(hi[s["fbar"]:k + 1].max()))
    cand.append((F, "波の端", -1))
    cand = [x for x in cand if x[0] > sg * e + EPS]
    if not cand: return None, "先に山谷がない", -1
    v, nm, j = min(cand)
    return sg * v, nm, j


def evaluate(c, size, r, k, strategy, iL, s, q, st, pats):
    sg = r["sg"]; retest = strategy == "retest"; turn_ = strategy == "turn"; tf = DTF[size]; flip = r["type"] == "flip"
    if flip:                                            # v5.touches5 に、この波の線の数え方を渡す
        d_ = s["flip"]
        c.memo[("tc5", v5.ttf_of(r), sg, r["line"], r["brk"])] = dict(all=d_["marks"], role=d_["role_marks"], passes=[0] * d_["passes"], breaks=d_["breaks"])
    for p_ in ([] if flip else [r]) + pats:                               # v5 に型らしさ(型の足で計った物)を渡す
        c.memo[("pq", p_["cid"], p_["brk"])] = quality(c, p_)
    out = v5.evaluate(c, size, r, k, "retest" if turn_ else strategy, iL, pats)
    if out is None: return None
    km, f, v = out; v["strategy"] = strategy
    d = c.d; T = d.end["M5"][k]; Tt = pd.Timestamp(T)
    lo, hi, cl, op = mir(d, sg); L = sg * r["line"]
    _, e, spread = v4.entry_at(c, r, k)
    f.update(st)
    f["A_geo"] = True
    f["K14"] = bool(f["K14"] and s["ok"] and not origin_broken(c, tf, dict(s=s["legS"], S=s["S"]), sg, k)) if s["ok"] else f["K14"]
    f["K28"] = True; f["K33"] = True; f["K09"] = st["REACH"]
    # 根拠の数
    axA, axC = bool(s["A"]), bool(s["C"])
    axB = s["B"] if "B" in s else bool(st["ZONE"] and st["K34"] and all(st[x] for x in ("PQA", "PQB", "PQC", "PQD")))
    n_ax = int(axA) + int(axB) + int(axC)
    f["K30"] = n_ax >= 2
    fl = s["flip"] if s["flip"] and s["flip"].get("ok") else None
    f["K23"] = True
    # K27: 型の足で
    if strategy == "breakout":
        ptf = r["ptf"]; i = r["tbrk"]

        def k27():
            x = c.X[ptf].iloc[max(0, i - 299):i + 2].reset_index(drop=True)
            return items.k27(x, sg, r["line"], 0)["n"]
        n27 = c.m(("k27_6", r["cid"]), k27)
        one = bool(n27.get("印1_ためこみ", False)); three = bool(n27.get("印3_先に損切り_推定", False))
        htf = v["k27"]["htf"]
        v["k27"] = dict(build=one, htf=htf, stops=three); f["K27"] = bool(one and htf and three)
    # 損切り(K53: 型の理由が壊れる所 = 三尊は右肩の外 / 二つ・三つ底は型の底の外)+差+1pip
    if turn_:                                           # M431: 入る直前の5分足の押し安値の外
        base = float(lo[iL]); bname = "直前の5分足の安値の外" if sg > 0 else "直前の5分足の高値の外"
    else:
        base = sg * (r["end"] if r["kind"] == "hs" else r["deep"])
        bname = ("右肩の外" if r["kind"] == "hs" else "型の底の外") if sg > 0 else ("右肩の外" if r["kind"] == "hs" else "型の天井の外")
    stop_s = base - spread - BUF; risk = sg * e - stop_s
    target, tname, tj = swing_target(c, size, sg, k, e, s) if s["ok"] else (None, "波がない", -1)
    rr = float((sg * target - sg * e) / risk) if target is not None and risk > 0 else 0.0
    f["K56"] = rr >= 2.0 - EPS
    mm = None if flip else sg * (L + r["height"])
    rr_mm = float((sg * mm - sg * e) / risk) if risk > 0 and mm is not None else 0.0
    f["K56_mm"] = rr_mm >= 2.0 - EPS
    turn = float(lo[iL]) if retest else base
    s2 = (min(turn, L - Z) - spread - BUF) if retest else stop_s
    rr2 = float((sg * target - sg * e) / (sg * e - s2)) if target is not None and sg * e > s2 else 0.0
    f["K56_m431"] = rr2 >= 2.0 - EPS
    v.update(entry=round(e, 3), stop=round(sg * stop_s, 3), stop_name=bname, stop_pips=round(100 * risk, 1), height=None if flip else q["height"],
             stop_x_h=None if flip else round(100 * risk / q["height"], 2), target=None if target is None else round(float(target), 3), tname=tname, tj=tj,
             rr=round(rr, 2), t_pips=None if target is None else round(100 * sg * (target - e), 1), mm=None if mm is None else round(float(mm), 3), rr_mm=round(rr_mm, 2),
             m431_stop_pips=round(100 * (sg * e - s2), 1), rr_m431=round(rr2, 2), dist=round(100 * sg * (e - r["line"]), 1))
    # K10: キリ番は1円だけ
    f["K10_half"] = f["K10"]; f["K10"] = f["K10_yen"]
    yen = float(np.floor(e) + 1 if sg > 0 else np.ceil(e) - 1)
    v["k10"].update(round=yen, rn_pips=round(100 * sg * (yen - e), 1))
    # K40: 型の最初の底の1本前から判断の足までの反転の足が、戻りの帯(波の帯か線)に重なる
    c5, c15 = c.cand("M5", T), c.cand("M15", T)
    f["K40_v5"] = f["K40"]
    zs = []
    if s["ok"]:
        if st["ZONE"] or s["reachA"]: zs.append((s["band"][0], s["band"][1], "波の50-61.8%"))
        if fl: zs.append((fl["line"] - Z, fl["line"] + Z, "役割が変わった線"))
    bots = [iL] if flip else [j for nm, j, _ in r["pts"] if nm in BOTTOMS]
    tol = .25 * float(c.X["atr"]["H4"][c.n_at("H4", T) - 1])
    hits = []
    for tfn, qc, j in v5.turn_candles(c, sg, min(bots), k):
        for z in zs:
            if qc["l"] <= z[1] + tol and qc["h"] >= z[0] - tol:
                hits.append((tfn, "/".join(qc["names"]) or "長いヒゲ", z[2], int(j), round(z[0], 3), round(z[1], 3))); break
    f["K40"] = bool(hits)
    v["k40"] = dict(hits=hits[:1] + hits[-1:] if len(hits) > 1 else hits, c5=c5["names"], c15=c15["names"])
    # 値動き・5軸・6問・サイン(根拠 C と線の点数が変わるので計算し直す)
    O, X_, U = "○", "×", "？"
    turns = v5.turn_candles(c, sg, iL, k) if retest or turn_ else [x for x in (c5, c15) if v5.rev_candle(x, sg)]
    pa = bool(turns or items.confirm(c5, sg) or (axC and (retest or turn_)))
    if flip:                                            # 抜けは昔の事: 確認足と時間の穴は折り返しの安値から見る
        A5 = d.a[iL:k + 1]; body = sg * (d.c[iL:k + 1] - d.o[iL:k + 1]); wick = hi[iL:k + 1] - np.maximum(cl[iL:k + 1], op[iL:k + 1])
        conf = (body >= A5 - EPS) & ~(wick > body)
        f["K42"] = bool(conf.any()); v["k42"] = dict(bar=None if not conf.any() else int(iL + np.argmax(conf)), best=round(float((body / A5).max()), 2))
        f["A_time"] = bool(not d.hole[iL + 1:k + 1].any() and d.t[km] - T <= np.timedelta64(60, "m") and not v4.week_edge(d.t[km])
                           and 100 * spread <= v4.MAX_SPREAD + 1e-9)
    signs = v["k48"]["signs"]; signs["値動き"] = X_ if v["opp_c"] else O if pa else U
    v["k48"]["against"] = sum(m == X_ for m in signs.values()); f["K48"] = v["k48"]["against"] < 2
    five = v["k49"]["axes"]; five["ライン"] = O if st["REACH"] else U; five["値動き"] = O if pa else X_
    v["k49"]["n"] = sum(m == O for m in five.values()); f["K49"] = v["k49"]["n"] >= 3
    grade = fl["grade"] if fl else v["k23"]["grade"]
    six = v["k50"]; six["q2"] = O if grade >= 2 else X_; six["q5"] = O if pa else X_; six["q6"] = O if risk > 0 else X_
    f["K50"] = all(six[x] == O for x in ("q1", "q2", "q3", "q5", "q6"))
    opp = None
    if target is not None:
        for t_ in dict.fromkeys((tf, "H4")):
            ln = c.tlines(t_, T)[-sg]["line"]
            if ln and sg * (ln["now"] - e) > 0 and sg * (target - ln["now"]) > 0: opp = (round(ln["now"], 3), t_)
    v["opp_tl"] = opp
    v["k47"]["支え抵抗"] = X_ if opp else O if st["REACH"] else U
    v["k47"]["ローソク"] = X_ if v["opp_c"] else O if pa else U
    v["k47"]["壁"] = O if f["K10"] else X_
    v["k30"] = dict(A=axA, B=axB, C=axC, n=n_ax, band=s["band"], strong=bool(fl and fl["strong"]))
    f["RLINE_neck"] = bool(v["cross"] < v5.CROSS_MAX)
    return km, f, v



def answers(f, v, r, size, s):
    out = v5.answers(f, dict(v, strategy="breakout" if v["strategy"] == "breakout" else "retest"), r, size, r["sg"])
    m = lambda b: "○" if b else "×"
    fl = s["flip"] if s["flip"] and s["flip"].get("ok") else None
    out.update(K09=m(f["K09"]), K23="○" if fl else "-", K36=m(v["k30"]["C"]), K57=m(v["target"] is not None), K14=m(f["K14"]))
    assert len(out) == 45
    return out


def moments(c, r):
    """-> [(k, strategy, iL, visit, walk_ok)]  walk_ok=False は「型の高さをもう取ったら終わり」を外した時だけ出る合図(数えるだけ)。"""
    out = [(r["kc"], "breakout", None, 0, True)]
    a = [t for t in v5.walk(c, r) if t["k"] > r["kc"]]
    out += [(t["k"], "retest", t["iL"], t["visit"], True) for t in a]
    have = {t["k"] for t in a}
    out += [(t["k"], "retest", t["iL"], t["visit"], False) for t in v5.walk(c, dict(r, height=99.0)) if t["k"] > r["kc"] and t["k"] not in have]
    out += [(k, "turn", j, 0, True) for k, j in turn_scan(c, r["sg"], r["line"], r["kc"] + 1, r["kc"] + 1 + v5.WALK)[0]]
    return out


def row_of(c, size, r, s, q, st, k, strategy, iL, visit, walk_ok, out):
    km, f, v = out; t = pd.Timestamp(c.d.t[km])
    fl = s["flip"]
    o = dict(size=size, cid=r["cid"], kind=r["kind"], ptf=r["ptf"], sg=r["sg"], line=r["line"], brk=int(r["brk"]), tbrk=int(r["tbrk"]), kc=int(r["kc"]),
             at="flip" if r["type"] == "flip" else "neck", k=int(k), strategy=strategy, visit=visit, iL=-1 if iL is None else int(iL), WALK=int(walk_ok), time_utc=str(t)[:19], time_jst=str(t + JST)[:16])
    o.update({g: int(bool(x)) for g, x in f.items()})
    o.update({g: v[g] for g in ("entry", "stop", "stop_name", "stop_pips", "height", "stop_x_h", "target", "tname", "rr", "t_pips", "mm", "rr_mm",
                                "m431_stop_pips", "rr_m431", "dist", "cross")})
    o.update(leg_S=s["S"], leg_F=s["F"], depth=s["depth"], band_lo=None if not s["band"] else s["band"][0], band_hi=None if not s["band"] else s["band"][1],
             flip_line=None if not fl else fl["line"], flip_tf=None if not fl else fl["tf"], flip_ok=None if not fl else int(fl["ok"]),
             flip_role=None if not fl else fl["role"], flip_strong=None if not fl else int(fl["strong"]), flip_cross=None if not fl else fl["cross"],
             A=int(v["k30"]["A"]), B=int(v["k30"]["B"]), C=int(v["k30"]["C"]), naxes=v["k30"]["n"], n5=v["k49"]["n"],
             k10_atr_pips=v["k10"]["atr"], k10_rn_pips=v["k10"]["rn_pips"], k10_lvl_pips=v["k10"]["lvl_pips"],
             A_alt=int(s.get("A_deep", s["A"])), C_alt=int(s.get("C_deep", s["C"])))
    o["ZONE_deep"] = int(s.get("A_deep", s["A"]) or s.get("C_deep", s["C"]))
    o.update({"ans_" + g: x for g, x in answers(f, v, r, size, s).items()})
    return o


def month_bounds(c, m):
    return (int(np.searchsorted(c.d.end["M5"], MONTHS[m].to_datetime64(), "left")),
            int(np.searchsorted(c.d.end["M5"], MONTHS[m + 1].to_datetime64(), "left")))


def opposite_pats(c, size, r, pats):
    return [p for p in pats if p["kc"] - 100 <= r["kc"] + 600 and abs(p["brk"] - r["brk"]) <= 700]


def scan_month(c, m):
    lo_i, hi_i = month_bounds(c, m)
    rows, prow = [], []
    for size in ("BIG", "SMALL"):
        pats = all_patterns(c, size)
        mine = [r for r in pats if lo_i <= r["kc"] < hi_i]
        for r in mine:
            s, q, st = pattern_row(c, size, r)
            T = c.d.end["M5"][r["kc"]]; sg = r["sg"]
            wave = {}
            if s["ok"]:
                tf = DTF[size]
                sides = {x: c.tfdir(x, r["kc"]) for x in ("D", "H4", "H1")}
                wave = dict(K08=all(sides[x][0] != -sg and sides[x][1]["state"] != -sg for x in ("D", "H4")),
                            K15=sides[tf][0] == sg and sides[tf][1]["state"] != -sg, RANGE=not sides[tf][1]["word"].startswith("レンジ"))
            fl = s["flip"]
            p = dict(size=size, cid=r["cid"], sg=sg, kind=r["kind"], brk=r["brk"], kc=r["kc"], time_utc=str(pd.Timestamp(T))[:19], why=s["why"])
            p.update({g: int(bool(st[g])) for g in PSTAGE})
            p.update({g: int(bool(wave.get(g, False))) for g in ("K08", "K15", "RANGE")})
            p.update(turn_skipped=turn_scan(c, sg, r["line"], r["kc"] + 1, r["kc"] + 1 + v5.WALK)[1] if s["ok"] and st["REACH"] and st["INPULL"] else 0)
            p.update(reachA=int(s["reachA"]), reachC=int(s["reachC"]), A=int(s["A"]), C=int(s["C"]), C_design=int(s["C_design"]), A_deep=int(s["A_deep"]),
                     C_deep=int(s["C_deep"]), depth=s["depth"], lines_in_leg=s["lines_in_leg"], lines_qualified=s["lines_qualified"],
                     flip_role_ok=None if not fl else int(fl["k36"]), flip_k23=None if not fl else int(fl["k23"]), flip_cross=None if not fl else fl["cross"])
            prow.append(p)
            # 入る瞬間を判定するのは、同じ向きの波があり、戻りが帯か線に届いた型だけ(それ以外は場面ではない)
            if not (s["ok"] and st["REACH"] and st["INPULL"]): continue
            opp = opposite_pats(c, size, r, pats)
            for k, strategy, iL, visit, walk_ok in moments(c, r):
                out = evaluate(c, size, r, k, strategy, iL, s, q, st, opp)
                if out: rows.append(row_of(c, size, r, s, q, st, k, strategy, iL, visit, walk_ok, out))
        for x in flip_turns(c, size)[0]:
            if not lo_i <= x["k"] < hi_i: continue
            r, s, st, opp = flip_args(c, size, x, pats)
            out = evaluate(c, size, r, x["k"], "turn", x["j"], s, None, st, opp)
            if out: rows.append(row_of(c, size, r, s, None, st, x["k"], "turn", x["j"], 0, True, out))
    return rows, prow


def flip_args(c, size, x, pats):
    r = flip_r(size, x["fl"]); s = dict(x["s"]); s["B"], _ = flip_axis_b(c, size, x)
    st = {g: True for g in PSTAGE}
    near = [p for p in pats if x["k"] - 700 <= p["brk"] <= x["k"]]
    return r, s, st, near


def scenes_month(c, m):
    """型と関係なく: 戻りが帯(50-61.8%+余白)に入った波の本数(大きさ・向き・波の始まりごと)。"""
    lo_i, hi_i = month_bounds(c, m); out = {}
    for size in ("BIG", "SMALL"):
        tf = DTF[size]
        for sg in (1, -1):
            lo = mir(c.d, sg)[0]
            for k in range(lo_i, hi_i):
                g = c.flow(size, sg, k)
                if isinstance(g, str): continue
                R = sg * (g["F"] - g["S"])
                if R <= 0: continue
                key = (size, sg, g["leg"]["s"], round(g["S"], 3))
                if key in out: continue
                A = float(c.X["atr"][tf][c.n_at(tf, c.d.end["M5"][k]) - 1])
                if sg * g["pb"] <= sg * g["F"] - .5 * R + MARGIN * A:
                    out[key] = str(pd.Timestamp(c.d.end["M5"][k]))[:19]
    return [dict(size=a, sg=b, s=s_, S=S, first_utc=t) for (a, b, s_, S), t in out.items()]


def load_all():
    return v5.load_all()


def redo(c, q):
    """表の1行をもう一度判定(絵・打ち切りの点検)。-> (r, s, q, st, km, f, v)"""
    size = q["size"]
    pats = all_patterns(c, size)
    if str(q["cid"])[2] == "F":
        x = next(y for y in flip_turns(c, size)[0] if y["k"] == int(q["k"]) and flip_r(size, y["fl"])["cid"] == q["cid"])
        r, s, st, opp = flip_args(c, size, x, pats)
        out = evaluate(c, size, r, x["k"], "turn", x["j"], s, None, st, opp)
        return (r, s, None, st) + out
    r = next(p for p in pats if p["cid"] == q["cid"] and p["brk"] == int(q["brk"]))
    s, ql, st = pattern_row(c, size, r)
    strategy = q["strategy"] if "strategy" in q else q["entry_strategy"]
    k = int(q["k"]); iL = None
    if strategy != "breakout":
        iL = next(x[2] for x in moments(c, r) if x[0] == k and x[1] == strategy)
    out = evaluate(c, size, r, k, strategy, iL, s, ql, st, opposite_pats(c, size, r, pats))
    return (r, s, ql, st) + out


CUT_COLS = ("entry", "stop", "target", "rr", "stop_pips")


def cut_check(src, a, b, out):
    m1, c = load_all()
    N = pd.read_csv(src, comment="#", dtype={"cid": str}).iloc[a:b]
    res = []
    for q in N.to_dict("records"):
        r, s, ql, st, km, f, v = redo(c, q)
        part = m1[m1.t <= pd.Timestamp(q["time_utc"])].reset_index(drop=True)
        c2 = v5.C(part, part.t.iloc[-1] + pd.Timedelta("1min"))
        try:
            r2, s2, ql2, st2, km2, f2, v2 = redo(c2, q)
        except (KeyError, StopIteration, TypeError) as e:
            res.append(dict(name=q["name"], time_utc=q["time_utc"], rows_left=len(part), same=0, diff=f"出ない {type(e).__name__}")); print(res[-1]); continue
        diff = [x for x in FLAGS if bool(f[x]) != bool(f2[x])]
        diff += [x for x in CUT_COLS if v[x] != v2[x]]
        diff += ["line"] if abs(r["line"] - r2["line"]) > EPS else []
        diff += ["scene"] if (s["band"], s["A"], s["C"]) != (s2["band"], s2["A"], s2["C"]) else []
        res.append(dict(name=q["name"], time_utc=q["time_utc"], rows_left=len(part), same=int(not diff), diff=" ".join(diff)))
        print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)


def main(argv):
    if argv[0] == "cut":
        cut_check(argv[1], int(argv[2]), int(argv[3]), argv[4])
    elif argv[0] == "scan":
        m1, c = load_all()
        out = Path(argv[3])
        for m in range(int(argv[1]), int(argv[2])):
            rows, prow = scan_month(c, m)
            pd.DataFrame(rows).to_csv(out / f"mom_{m:02d}.csv", index=False)
            pd.DataFrame(prow).to_csv(out / f"pat_{m:02d}.csv", index=False)
            pd.DataFrame(scenes_month(c, m)).to_csv(out / f"scn_{m:02d}.csv", index=False)
            lo_i, hi_i = month_bounds(c, m)
            pd.DataFrame([dict(size=z, k=k, time_utc=str(pd.Timestamp(c.d.end["M5"][k]))[:19]) for z in ("BIG", "SMALL")
                          for k in flip_turns(c, z)[1] if lo_i <= k < hi_i], columns=["size", "k", "time_utc"]).to_csv(out / f"skip_{m:02d}.csv", index=False)
            print(MONTHS[m].strftime("%Y-%m"), len(rows), len(prow), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
