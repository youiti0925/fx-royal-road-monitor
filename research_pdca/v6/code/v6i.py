"""実験。観測専用 / READY通知不可 / 売買未使用。
v6i: v6h の型探しを5分足でも行う(小さい波の tri / retouch)。大きい波(15分足の型)と今までの入りは v6h のまま。記録の列を足す。勝ち負け・出方は計算しない。
python -B v6i.py new DIR  /  cut CSV OUT  /  scan A B DIR"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v6h                                                  # noqa: E402
from v6h import v6, v6b, v6e, v6g, v6c, v5, np, pd, mir, at, pattern_at, local, EPS, Z, BUF, TURN_BROKE, WALK, FROM, TO  # noqa: E402

PTF = dict(BIG="M15", SMALL="M5")
DJ = dict(H4="4時間足", H1="1時間足")


def swing_target(c, size, sg, k, e, s):
    """v6h と同じ。波が無い時の上の足の名前を大きさに合わせる。"""
    if not s.get("nowave"): return v6h._target(c, size, sg, k, e, s)
    tf = v6b.DTF[size]; n = c.n_at(tf, c.d.end["M5"][k])
    cand = [(sg * p, f"{DJ[tf]}の{'山' if sg > 0 else '谷'}", int(j)) for kind, j, p in v6b.zig(c, tf, n) if kind == sg and j >= n - v6b.SWING_LOOK and sg * p > sg * e + EPS]
    if not cand: return None, "先に山谷がない", -1
    x, nm, j = min(cand)
    return sg * x, nm, j


v6.swing_target = swing_target
_k23 = v6c.line_k23
v6c.line_k23 = lambda c, fl, k: _k23(c, dict(fl, tf="M15") if fl["tf"] == "M5" else fl, k)   # 5分足の線。中身は judge で斜め線の数に置き換える


def breaks(c, a, b, ptf):
    out = []; cl = c.d.c
    for k in range(max(a, 1), b):
        n = c.n_at(ptf, c.d.end["M5"][k - 1])
        name, det = pattern_at(c, ptf, n)
        if det is None: continue
        for sg, ln in ((1, det["U"]), (-1, det["D"])):
            L = at(ln, n)
            if sg * (cl[k] - L) > 0 and sg * (cl[k - 1] - L) <= 0:
                out.append(dict(k=int(k), sg=sg, ln=ln, name=name, det=det, n=int(n), ptf=ptf))
    return out


def cand_tri(c, a, b, size):
    ptf = PTF[size]; sw = {sg: v6g.swings(c, sg) for sg in (1, -1)}
    out = []; skipped = []
    for x in breaks(c, a, b, ptf):
        k, sg, det = x["k"], x["sg"], x["det"]
        lo = mir(c.d, sg)[0]; L = sg * at(x["ln"], x["n"])
        left5 = det["first"] if ptf == "M5" else v6h.m5_of_m15(c, det["first"])
        B = sw[sg][1]
        B = B[(B >= left5) & (B + v6g.WING <= k)]
        B = [int(j) for j in B if lo[j] < L]
        if not B: skipped.append(dict(k=k, sg=sg, size=size, why="線の内側に確定した5分足の山谷がない")); continue
        out.append(dict(x, src="tri", size=size, j=B[-1], L=float(sg * L)))
    return out, skipped


def cand_retouch(c, a, b, size):
    ptf = PTF[size]; out = []; seen = set()
    pairs = {sg: v6c.turn_pairs(c, sg) for sg in (1, -1)}
    for x in breaks(c, max(1, a - WALK), b, ptf):
        sg, ln = x["sg"], x["ln"]
        if (sg, ln[0]) in seen: continue
        seen.add((sg, ln[0]))
        lo, hi, cl, _ = mir(c.d, sg); b0 = x["k"]
        for k, j in pairs[sg]:
            if not (b0 < j <= b0 + WALK) or k >= b or k < a: continue
            L = sg * at(ln, c.n_at(ptf, c.d.end["M5"][j - 1]))
            if abs(lo[j] - L) > Z + EPS: continue
            path = sg * at(ln, np.array([c.n_at(ptf, c.d.end["M5"][i - 1]) for i in range(b0, k + 1)]))
            if (cl[b0:k + 1] < path - TURN_BROKE - EPS).any(): continue
            nk = c.n_at(ptf, c.d.end["M5"][k - 1])
            out.append(dict(x, src="retouch", size=size, k=int(k), j=int(j), b0=int(b0), L=float(at(ln, nk)), nk=int(nk)))
    return out, []


def one_leg(c, x):
    """抜けた線の最初の触れ~最後の触れが1本の足(あし)の中か: 線の向きと逆の確定した山谷(左右2本)から、足の大きさの3分の1以上戻っていれば×。"""
    ptf, ln = x["ptf"], x["ln"]; d = 1 if ln[3] > 0 else -1
    marks = [ln[0]] + list(ln[4]) + [ln[2]]; a, b = min(marks), max(marks)
    h, l = c.arr[ptf][1], c.arr[ptf][2]
    fwd, back = (h, l) if d > 0 else (-l, -h)              # 下向きの線は上下を返して「上への足」として読む
    size = float(fwd[a:b + 1].max() - back[a])
    if size <= 0: return "×"
    P = local(c, ptf, d > 0)
    for p in P[(P > a) & (P < b)]:
        if fwd[p] - back[p + 1:b + 1].min() >= size / 3 - EPS: return "×"
    return "○"


def judge(c, x):
    size = x["size"]; ptf = x["ptf"]; dtf = v6b.DTF[size]
    sg, k, j, ln, det = x["sg"], x["k"], x["j"], x["ln"], x["det"]
    T = c.d.end["M5"][k]; L = round(float(x["L"]), 3)
    tri = x["src"] == "tri"
    brk = k - 1 if tri else x["b0"]
    bar = k if tri else brk
    marks = [int(ln[0])] + list(ln[4]) + [int(ln[2])]
    end_ = bar + (1 if tri else 2)
    strong = bool((sg * (c.d.c[bar:end_] - c.d.o[bar:end_]) >= c.d.a[bar:end_] - EPS).any())
    role = 0 if tri else len(marks)
    fl = dict(q=int(ln[0]), tf=ptf, line=L, sg=sg, brk=int(brk), known=int(brk))
    r = v6.flip_r(size, fl); r["cid"] = f"{x['src']}{'' if size == 'BIG' else 's'}{ln[0]}{'U' if sg > 0 else 'D'}"
    cross = len(v5.crossings(c, L, k))
    k36 = bool(role >= 2 and strong)
    flip = dict(fl, role=role, role_marks=marks if role else [], touches=len(marks), marks=marks, passes=0, breaks=0, break_bars=[], strong=strong,
                k36=k36, k23=True, grade=2 + int(abs(L - round(L)) <= .20 + EPS) + 1, cross=cross, ok=k36 and not tri)
    g = c.flow(size, sg, k)
    lo = mir(c.d, sg)[0]
    if isinstance(g, str):
        n4 = c.n_at(dtf, T)
        s = dict(ok=True, why=g, S=float(sg * lo[j]), F=float(c.d.c[k]), pb=float(c.d.c[k]), depth=float("nan"), fbar=int(k), legS=int(n4 - 1), legE=int(n4 - 1),
                 atr_leg=float(c.X["atr"][dtf][n4 - 1]), band=(float("nan"), float("nan")), origin=False, inpull=False, reachA=False, reachC=flip["ok"], A=False, C=flip["ok"],
                 B=False, flip=flip, nowave=True)
    else:
        F, S, fbar, leg = g["F"], g["S"], g["fbar"], g["leg"]; A = float(c.X["atr"][dtf][c.n_at(dtf, T) - 1]); m = v6.MARGIN * A
        R = sg * (F - S); zlo, zhi = sg * F - .618 * R - m, sg * F - .5 * R + m
        pbm = float(lo[fbar + 1:k + 1].min()) if fbar < k else float(lo[k])
        s = dict(ok=True, why="", S=float(S), F=float(F), pb=float(sg * pbm), depth=round(float((sg * F - pbm) / R), 3) if R > 0 else None, fbar=int(fbar),
                 legS=int(leg["s"]), legE=int(leg["e"]), atr_leg=A, band=(round(min(sg * zlo, sg * zhi), 3), round(max(sg * zlo, sg * zhi), 3)),
                 origin=not v6.origin_broken(c, dtf, leg, sg, k), inpull=True, reachA=bool(pbm <= zhi + EPS), reachC=flip["ok"],
                 A=bool(zlo - EPS <= lo[j] <= zhi + EPS), C=flip["ok"], B=False, flip=flip, nowave=False)
    st = {p: True for p in v6.PSTAGE}
    st["REACH"] = st["ZONE"] = bool(s["A"] or s["C"])
    near = [p for p in v6.all_patterns(c, size) if k - 700 <= p["brk"] <= k]
    out = v6b.evaluate(c, size, r, k, "turn", j, s, None, st, near)
    if out is None: return None
    km, f, v = out
    f["K23"] = True
    if s["nowave"]: f["K14"] = False
    v["k23_on"].update(line=L, tf=ptf, touches=len(marks), breaks=0, marks=marks, f=(1, int(len(marks) >= 3), int(abs(L - round(L)) <= .20 + EPS), 1))
    v["x"].update(k38_name=x["name"], k38_det=dict(det, brk="抜け"))
    row = v6b.row(c, size, r, s, None, st, k, "turn", j, 0, out)
    row.update(v6e.extras(c, size, r, v, k, j))
    for a in ("trig_dow", "m5_far_closes", "m5_crosses", "m5_far_after_break"): row[a] = None
    widest = max(at(det["U"], det["first"]) - at(det["D"], det["first"]), 0)
    mm = sg * (sg * L + widest)
    row.update(strategy=x["src"], at="slant", size=size, source=x["src"], pattern=x["name"], line_a=int(ln[0]), other_a=int((det["D"] if sg > 0 else det["U"])[0]),
               break_k=int(bar), line=L, pattern_width_pips=round(100 * widest, 1), mm=round(float(mm), 3), mm_pips=round(100 * sg * (float(mm) - v["entry"]), 1),
               no_wave=int(s["nowave"]), line_touches=len(marks))
    if tri: row["ans_K28"], row["K28"] = "？", None
    # 記録だけの列
    n = x["n"] if tri else x["nk"]
    lit = dict(U=det["U"][3] <= 0, D=det["D"][3] >= 0)        # 左端が一番外の山/谷 = 上の線は下がる(平ら)、下の線は上がる(平ら)
    h4 = c.tfdir("H4", k)
    row.update(pat_tf=ptf, line_steep=round(float(ln[3]) / float(c.X["atr"][ptf][n - 1]), 4), one_leg_line=one_leg(c, x),
               k17_literal="○" if lit["U"] and lit["D"] else "×", k17_literal_broken="○" if lit["U" if sg > 0 else "D"] else "×",
               k08_h4="○" if h4[0] != -sg and h4[1]["state"] != -sg else "×")
    return dict(r=r, s=s, f=f, v=v, row=row)


def candidates(c, a, b, size):
    t, sk = cand_tri(c, a, b, size); q, _ = cand_retouch(c, a, b, size)
    return sorted(t + q, key=lambda x: (x["k"], x["src"], -x["sg"])), sk


def new(folder):
    m1, c = v6.load_all()
    a, b = v6h.period(c)
    rows, skipped = [], []
    for size in ("BIG", "SMALL"):
        X, sk = candidates(c, a, b, size); skipped += sk
        for x in X:
            g = judge(c, x)
            if g: rows.append(g["row"])
        print(size, "candidates", len(X), "no stop swing", len(sk), flush=True)
    pd.DataFrame(rows).to_csv(Path(folder) / "new.csv", index=False)
    pd.DataFrame(skipped).to_csv(Path(folder) / "skipped.csv", index=False)
    print(pd.DataFrame(rows).groupby(["source", "size"]).size().to_dict())


def cut(src, out):
    m1, c = v6.load_all()
    res = []
    for q in pd.read_csv(src, comment="#", dtype={"cid": str}).to_dict("records"):
        part = m1[m1.t <= pd.Timestamp(q["time_utc"])].reset_index(drop=True)
        c2 = v5.C(part, part.t.iloc[-1] + pd.Timedelta("1min"))
        k = len(c2.d.end["M5"]) - 1
        while c2.d.minute(c2.d.end["M5"][k]) >= len(c2.d.t): k -= 1
        fn = cand_tri if q["source"] == "tri" else cand_retouch
        hit = [judge(c2, x) for x in fn(c2, k, k + 1, q["size"])[0] if x["sg"] == q["sg"]]
        hit = [g["row"] for g in hit if g and g["row"]["cid"] == q["cid"]]
        diff = "出ない" if not hit else " ".join(a_ for a_ in ("entry", "stop", "target", "rr", "line", "pattern", "K03", "K05", "K06", "K08", "k08_h4", "one_leg_line", "k17_literal", "line_steep")
                                              if str(hit[0].get(a_)) != str(q.get(a_)) and not (pd.isna(q.get(a_)) and hit[0].get(a_) is None))
        res.append(dict(name=q["name"], time_utc=q["time_utc"], same=int(not diff), diff=diff))
        if diff: print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)
    print("cut", sum(r["same"] for r in res), "/", len(res))


if __name__ == "__main__":
    if sys.argv[1] == "new": new(sys.argv[2])
    elif sys.argv[1] == "cut": cut(sys.argv[2], sys.argv[3])
    else: v6b.main(sys.argv[1:])
