"""実験。観測専用 / READY通知不可 / 売買未使用。
v6h: 今までの入り(turn/breakout/retest)は v6g のまま。斜め線の型(三角・ウェッジ・旗)の認識を直し、入り元を2つ足す。勝ち負け・出方は計算しない。
  tri     = 15分足の型の線を5分足の終値が抜けた(両方向。向きは記録だけ)
  retouch = 抜けた後の型の線へ戻って触れ、前の足を終値で超え返した(turn と同じ合図・損切り。向きは止める)
python -B v6h.py new DIR   /   python -B v6h.py cut CSV OUT"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v6g                                                  # noqa: E402
from v6g import v6, v6b, v6e, v6f, np, pd, mir, EPS         # noqa: E402

v6c = v6f.c6
v5, v4, dow = v6c.v5, v6c.v4, v6c.dow
Z, BUF, TURN_BROKE, TURN_NEAR, WALK = v6c.Z, v6c.BUF, v6c.TURN_BROKE, v6.TURN_NEAR, v5.WALK
FROM, TO = "2022-09-01", "2023-03-01"
WINDOWS = (210, 120, 60)                                    # 持ち主の線の窓(v4.tlines と同じ)
TREND_LOOK_MIN, SHORT_FLAG = 2.0, 100


# ---------------- 斜め線と型 ----------------
def local(c, tf, up):
    """左右2本の山(up)/谷の足。足 i は i+2 が閉じて確定。"""
    def f():
        a = c.arr[tf][1] if up else -c.arr[tf][2]
        s = pd.Series(a)
        m = s.rolling(5, center=True).max().values
        return np.flatnonzero(a >= m)
    return c.m(("loc5", tf, up), f)


def line_of_side(c, tf, up, n, N, alive):  # K19 K21
    """持ち主の線(M039): 端2つは20本以上離れ、間に2回以上触れる(±0.25ATR、4本以上あける)。片方の端は窓の一番外の山/谷(左右どちらの端でもよい=AIの読み方。始まりに限ると下がる下の線が引けず、ウェッジ・旗が作れない)。何本もあれば傾きが一番急な1本(K18, M039)。
    端の間を終値で割らない。alive なら今(n-1)まで割っていない。-> (a, 値a, b, 傾き, [触れた足]) / None。値段は上の線=高値、下の線=安値。"""
    def f():
        o, h, l, cl = c.arr[tf]; sign = 1 if up else -1
        px = h if up else l; y = sign * px; yc = sign * cl
        L = local(c, tf, up)
        L = L[(L >= n - N) & (L <= n - 3)]
        if len(L) < 4: return None
        tol = .25 * float(c.X["atr"][tf][n - 1])
        s = int(L[np.argmax(y[L])]); best = None
        for e in L:
            e = int(e)
            if abs(e - s) < 20: continue                     # 線の片端は窓の一番外の山/谷(K17)。どちら側の端でもよい(AI の読み方)
            a, b = min(s, e), max(s, e)
            sl = (y[b] - y[a]) / (b - a)
            touches = []
            for i in L[(L >= a + 4) & (L <= b - 4)]:
                if abs(y[i] - (y[a] + sl * (i - a))) <= tol and (not touches or i - touches[-1] >= 4): touches.append(int(i))
            if len(touches) < 2: continue
            z = n if alive else b + 1
            if (yc[a:z] > y[a] + sl * (np.arange(a, z) - a) + .001).any(): continue
            key = (abs(sl), len(touches), b)                  # K18: 傾きが一番急な1本
            if best is None or key > best[0]: best = (key, (a, float(px[a]), b, float(sign * sl), touches))
        return None if best is None else best[1]
    return c.m(("sl", tf, up, n, N, alive), f)


at = lambda ln, i: ln[1] + ln[3] * (i - ln[0])


def classify(c, tf, U, D, n):
    """-> (呼び名, 詳しい値)。左端=2本の線が両方ある所、右端=n。幅が左端の75%以下=収束。傾きが幅の25%以内=平ら。"""
    left = max(U[0], D[0]); span = n - left
    if span < 10: return "なし", None
    w0, wn = at(U, left) - at(D, left), at(U, n) - at(D, n)
    if w0 <= 0 or wn <= 0: return "なし", None
    slope = lambda s: 0 if abs(s * span) <= .25 * w0 else int(np.sign(s))
    a, b = slope(U[3]), slope(D[3])
    conv, par = wn <= .75 * w0 + EPS, .75 * w0 < wn <= 1.25 * w0
    h, l = c.arr[tf][1], c.arr[tf][2]
    z = max(0, left - span); mid = (at(U, left) + at(D, left)) / 2
    up_before = left > z and mid - float(l[z:left].min()) >= TREND_LOOK_MIN * w0
    dn_before = left > z and float(h[z:left].max()) - mid >= TREND_LOOK_MIN * w0
    pole = 1 if up_before and not dn_before else -1 if dn_before and not up_before else 0
    name = "なし"
    if conv and a == b and a != 0: name = "上昇ウェッジ" if a > 0 else "下降ウェッジ"
    elif conv and a * b == -1: name = "対称三角" if a < 0 else "広がり"
    elif conv and a == 0 and b == 1: name = "上昇三角"
    elif conv and a == -1 and b == 0: name = "下降三角"
    elif par and a == b and a != 0 and pole == -a and span <= SHORT_FLAG: name = "上昇フラッグ" if pole > 0 else "下降フラッグ"
    if name == "広がり": name = "なし"
    return name, dict(tf=tf, P=[int(U[0]), int(U[2])], V=[int(D[0]), int(D[2])], first=int(left), n=int(n), su=float(U[3]), sl=float(D[3]),
                      pole=pole, w0=float(w0), wn=float(wn), U=U, D=D)


def pattern_at(c, tf, n, alive=True):
    def f():
        for N in WINDOWS:
            if n < N: continue
            U, D = line_of_side(c, tf, True, n, N, alive), line_of_side(c, tf, False, n, N, alive)
            if U is None or D is None: continue
            name, det = classify(c, tf, U, D, n)
            if name != "なし": return name, det
        return "なし", None
    return c.m(("pat6h", tf, n, alive), f)


def k38(c, ptf, T):
    """K38 の記録(全部の入り)。型の足の持ち主の線2本から。抜けた後でも、線の端の間が割れていなければ型と呼ぶ。"""
    n = c.n_at(ptf, T)
    name, det = pattern_at(c, ptf, n, alive=False)
    if det is None: return "なし", None
    cl = c.arr[ptf][3][n - 1]
    brk = "上へ抜け" if cl > at(det["U"], n - 1) else "下へ抜け" if cl < at(det["D"], n - 1) else "中"
    return name, dict(det, brk=brk)


v6c.k38 = k38


_target = v6.swing_target


def swing_target(c, size, sg, k, e, s):
    """波が無い時は「波の端」を足さない。ほかは今までと同じ(上の足の確定した山谷で、入る値段より先の一番近い物)。"""
    if not s.get("nowave"): return _target(c, size, sg, k, e, s)
    tf = v6b.DTF[size]; n = c.n_at(tf, c.d.end["M5"][k])
    name = f"4時間足の{'山' if sg > 0 else '谷'}"
    cand = [(sg * p, name, int(j)) for kind, j, p in v6b.zig(c, tf, n) if kind == sg and j >= n - v6b.SWING_LOOK and sg * p > sg * e + EPS]
    if not cand: return None, "先に山谷がない", -1
    x, nm, j = min(cand)
    return sg * x, nm, j


v6.swing_target = swing_target


# ---------------- 入りの候補(k の足までで決まる) ----------------
def m5_index(c, i):
    """15分足 i が閉じた時点の5分足の番号。"""
    return int(np.searchsorted(c.d.end["M5"], c.ends["M15"][i], "right")) - 1


def breaks(c, a, b):
    """5分足 a..b-1 で、型の線を終値が最初に抜けた所。型は1本前の足までに閉じた15分足で決める。"""
    out = []; cl = c.d.c
    for k in range(max(a, 1), b):
        n = c.n_at("M15", c.d.end["M5"][k - 1])
        name, det = pattern_at(c, "M15", n)
        if det is None: continue
        for sg, ln in ((1, det["U"]), (-1, det["D"])):
            L = at(ln, n)
            if sg * (cl[k] - L) > 0 and sg * (cl[k - 1] - L) <= 0:
                out.append(dict(k=int(k), sg=sg, ln=ln, name=name, det=det, n=int(n)))
    return out


def m5_of_m15(c, i):
    return int(np.searchsorted(c.d.end["M5"], c.ends["M15"][i - 1], "right")) if i > 0 else 0


def cand_tri(c, a, b):
    sw = {sg: v6g.swings(c, sg) for sg in (1, -1)}
    out = []; skipped = []
    for x in breaks(c, a, b):
        k, sg, det = x["k"], x["sg"], x["det"]
        lo = mir(c.d, sg)[0]; L = sg * at(x["ln"], x["n"])
        left5 = m5_of_m15(c, det["first"])
        B = sw[sg][1]
        B = B[(B >= left5) & (B + v6g.WING <= k)]
        B = [int(j) for j in B if lo[j] < L]
        if not B: skipped.append(dict(k=k, sg=sg, why="線の内側に確定した5分足の山谷がない")); continue
        out.append(dict(x, src="tri", j=B[-1], L=float(sg * L)))
    return out, skipped


def cand_retouch(c, a, b):
    """a..b-1 に合図がある戻り。抜けは a-WALK から見る。抜けた線ごとに最初の訪れの合図を順に出す(二重は後で除く)。"""
    out = []
    pairs = {sg: v6c.turn_pairs(c, sg) for sg in (1, -1)}
    seen = set()
    for x in breaks(c, max(1, a - WALK), b):
        sg, ln, n = x["sg"], x["ln"], x["n"]
        key = (sg, ln[0])
        if key in seen: continue                              # 一つの線は最初の抜けから数える
        seen.add(key)
        lo, hi, cl, _ = mir(c.d, sg); b0 = x["k"]
        for k, j in pairs[sg]:
            if not (b0 < j <= b0 + WALK) or k >= b or k < a: continue
            nj = c.n_at("M15", c.d.end["M5"][j - 1]); L = sg * at(ln, nj)
            if abs(lo[j] - L) > Z + EPS: continue
            seg = np.arange(b0, k + 1)
            path = sg * at(ln, np.array([c.n_at("M15", c.d.end["M5"][i - 1]) for i in seg]))
            if (cl[seg] < path - TURN_BROKE - EPS).any(): continue
            nk = c.n_at("M15", c.d.end["M5"][k - 1])
            out.append(dict(x, src="retouch", k=int(k), j=int(j), b0=int(b0), L=float(at(ln, nk)), nk=int(nk)))
    return out, []


def judge(c, x):
    """候補を今までと同じ 45 項目の判定に通す。-> dict(r, s, f, v, row)"""
    size = "BIG"; sg, k, j, ln, det = x["sg"], x["k"], x["j"], x["ln"], x["det"]
    T = c.d.end["M5"][k]; L = round(float(x["L"]), 3)
    tri = x["src"] == "tri"
    brk = k - 1 if tri else x["b0"]      # 今までの判定は brk の次の足まで読む。tri は合図の足の1本前を渡し、先の足を読ませない
    bar = k if tri else brk              # 抜けた足
    marks = [int(ln[0])] + list(ln[4]) + [int(ln[2])]
    end_ = bar + (1 if tri else 2)
    strong = bool((sg * (c.d.c[bar:end_] - c.d.o[bar:end_]) >= c.d.a[bar:end_] - EPS).any())
    role = len(marks) if x["src"] == "retouch" else 0
    fl = dict(q=int(ln[0]), tf="M15", line=L, sg=sg, brk=int(brk), known=int(brk))
    r = v6.flip_r(size, fl); r["cid"] = f"{x['src']}{ln[0]}{'U' if sg > 0 else 'D'}"
    cross = len(v5.crossings(c, L, k))
    k36 = bool(role >= 2 and strong)
    flip = dict(fl, role=role, role_marks=marks if role else [], touches=len(marks), marks=marks, passes=0, breaks=0, break_bars=[], strong=strong,
                k36=k36, k23=True, grade=2 + int(abs(L - round(L)) <= .20 + EPS) + 1, cross=cross, ok=k36 and x["src"] == "retouch")
    g = c.flow(size, sg, k)
    lo = mir(c.d, sg)[0]
    if isinstance(g, str):                                    # この向きの波が無い(tri の逆向き等): 波の項目は入らない
        n4 = c.n_at("H4", T)
        s = dict(ok=True, why=g, S=float(sg * lo[j]), F=float(c.d.c[k]), pb=float(c.d.c[k]), depth=float("nan"), fbar=int(k), legS=int(n4 - 1), legE=int(n4 - 1),
                 atr_leg=float(c.X["atr"]["H4"][n4 - 1]), band=(float("nan"), float("nan")), origin=False, inpull=False, reachA=False, reachC=flip["ok"], A=False, C=flip["ok"],
                 B=False, flip=flip, nowave=True)
    else:
        F, S, fbar, leg = g["F"], g["S"], g["fbar"], g["leg"]; A = float(c.X["atr"]["H4"][c.n_at("H4", T) - 1]); m = v6.MARGIN * A
        R = sg * (F - S); zlo, zhi = sg * F - .618 * R - m, sg * F - .5 * R + m
        pbm = float(lo[fbar + 1:k + 1].min()) if fbar < k else float(lo[k])
        s = dict(ok=True, why="", S=float(S), F=float(F), pb=float(sg * pbm), depth=round(float((sg * F - pbm) / R), 3) if R > 0 else None, fbar=int(fbar),
                 legS=int(leg["s"]), legE=int(leg["e"]), atr_leg=A, band=(round(min(sg * zlo, sg * zhi), 3), round(max(sg * zlo, sg * zhi), 3)),
                 origin=not v6.origin_broken(c, "H4", leg, sg, k), inpull=True, reachA=bool(pbm <= zhi + EPS), reachC=flip["ok"],
                 A=bool(zlo - EPS <= lo[j] <= zhi + EPS), C=flip["ok"], B=False, flip=flip, nowave=False)
    st = {p: True for p in v6.PSTAGE}
    st["REACH"] = st["ZONE"] = bool(s["A"] or s["C"])
    pats = v6.all_patterns(c, size)
    near = [p for p in pats if k - 700 <= p["brk"] <= k]
    out = v6b.evaluate(c, size, r, k, "turn", j, s, None, st, near)
    if out is None: return None
    km, f, v = out
    f["K23"] = True
    if s["nowave"]: f["K14"] = False                           # この向きの波が無い: 「割れていない」とは言えない
    v["k23_on"].update(line=L, tf="M15", touches=len(marks), breaks=0, marks=marks, f=(1, int(len(marks) >= 3), int(abs(L - round(L)) <= .20 + EPS), 1))
    v["x"].update(k38_name=x["name"], k38_det=dict(det, brk="抜け"))
    row = v6b.row(c, size, r, s, None, st, k, "turn", j, 0, out)
    row.update(v6e.extras(c, size, r, v, k, j))
    for a in ("trig_dow", "m5_far_closes", "m5_crosses", "m5_far_after_break"): row[a] = None      # 水平線用の列
    w = det["wn"] if det else None
    widest = max(at(det["U"], det["first"]) - at(det["D"], det["first"]), 0)
    mm = sg * (sg * L + widest)
    row.update(strategy=x["src"], at="slant", size=size, source=x["src"], pattern=x["name"], line_a=int(ln[0]), other_a=int((det["D"] if sg > 0 else det["U"])[0]),
               break_k=int(bar), line=L, pattern_width_pips=round(100 * widest, 1), mm=round(float(mm), 3), mm_pips=round(100 * sg * (float(mm) - v["entry"]), 1),
               no_wave=int(s["nowave"]), line_touches=len(marks))
    if x["src"] == "tri": row["ans_K28"], row["K28"] = "？", None      # 次の足はまだ無い。今までの線の行の固定○は使わない
    return dict(r=r, s=s, f=f, v=v, row=row)


def candidates(c, a, b):
    t, st_ = cand_tri(c, a, b); q, _ = cand_retouch(c, a, b)
    return sorted(t + q, key=lambda x: (x["k"], x["src"], -x["sg"])), st_


def period(c):
    lo_ = int(np.searchsorted(c.d.end["M5"], np.datetime64(FROM), "left"))
    hi_ = int(np.searchsorted(c.d.end["M5"], np.datetime64(TO), "left"))
    return lo_, hi_


def new(folder):
    m1, c = v6.load_all()
    a, b = period(c)
    X, skipped = candidates(c, a, b)
    rows = []
    for x in X:
        g = judge(c, x)
        if g: rows.append(g["row"])
    pd.DataFrame(rows).to_csv(Path(folder) / "new.csv", index=False)
    pd.DataFrame(skipped).to_csv(Path(folder) / "skipped.csv", index=False)
    print("candidates", len(X), "rows", len(rows), "no stop swing", len(skipped), pd.Series([r["source"] for r in rows]).value_counts().to_dict())


def cut(src, out):
    m1, c = v6.load_all()
    res = []
    for q in pd.read_csv(src, comment="#", dtype={"cid": str}).to_dict("records"):
        part = m1[m1.t <= pd.Timestamp(q["time_utc"])].reset_index(drop=True)
        c2 = v5.C(part, part.t.iloc[-1] + pd.Timedelta("1min"))
        k = len(c2.d.end["M5"]) - 1
        while c2.d.minute(c2.d.end["M5"][k]) >= len(c2.d.t): k -= 1
        t2, _ = cand_tri(c2, k, k + 1) if q["source"] == "tri" else cand_retouch(c2, k, k + 1)
        hit = [judge(c2, x) for x in t2 if 1 * x["sg"] == q["sg"]]
        hit = [g["row"] for g in hit if g and g["row"]["cid"] == q["cid"]]
        diff = "出ない" if not hit else " ".join(a_ for a_ in ("entry", "stop", "target", "rr", "line", "pattern", "K03", "K05", "K06", "K08")
                                              if str(hit[0].get(a_, hit[0].get("ans_" + a_))) != str(q.get(a_)) and not (pd.isna(q.get(a_)) and hit[0].get(a_) is None))
        res.append(dict(name=q["name"], time_utc=q["time_utc"], same=int(not diff), diff=diff))
        if diff: print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)


if __name__ == "__main__":
    if sys.argv[1] == "new": new(sys.argv[2])
    elif sys.argv[1] == "cut": cut(sys.argv[2], sys.argv[3])
    else: v6b.main(sys.argv[1:])
