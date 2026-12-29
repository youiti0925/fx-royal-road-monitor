"""v5 (実験; observation only). v4 の 45 項目を資料の言葉どおりに直し、入る時は timing v2。
結果(勝ち負け・出方)は計算しない。入る分より後の値は、値にも絵にも使わない。
python -B v5.py scan A B DIR     月 A..B-1 (0 = 2022-02) -> DIR/mom_MM.csv (候補の瞬間 1 行)
python -B v5.py cut A B OUT.csv  固定の 20 件のうち A..B-1 を、入る分より後を消して作り直して比べる
AI の仮定: ../assumptions.csv。"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "code"), str(ROOT / "research_pdca/v4/code")]
import v4                                                  # noqa: E402  (判定の部品だけ。成績は計算しないコード)
import funda                                               # noqa: E402
from v4 import np, pd, JST, SEED, Z, BUF, MAX_SPREAD, LIFE, DTF, TRIG, KTF, items, upper, mir, entry_at, week_edge, zones_at  # noqa: E402

# ---- 入る時(timing v2 + 今回の直し) ----
TURN, BODY, RECENT = 2, .5, 12
AWAY = 1.0          # 本当の戻り: 線から 1時間足ATR×1.0 離れた後だけ
FAR = 1.0           # 線から遠い: 入る値段が線から 1時間足ATR×1.0 より先は入らない
WRONG = DEAD = .10  # 線の 10pips 先
WALK = 3 * 288
EPS = 1e-9
# ---- 今回の直し ----
TOUCH_N, TOUCH_OUT = 6, 1.0    # 触れて N 本以内に、同じ側へ 足ATR×1.0 以上離れて終値 = 1回
CROSS_BARS, CROSS_MAX = 288, 3  # 直近24時間の5分足の終値が線(±3pips)を 3回以上 行き来 = レンジの線

MONTHS = v4.MONTHS
PRE = ["A_time", "A_geo", "A_far"]
ORDER = ["K03", "K05", "K06", "K08", "K09", "K10", "K14", "K15", "RANGE", "RLINE", "K23", "K24", "K25", "K27", "K28", "K30", "K33", "K34",
         "PQA", "PQB", "PQC", "PQD", "K40", "K42", "K43", "K45", "K48", "K49", "K50", "K56"]
FLAGS = PRE + ORDER
NAME = dict(v4.NAME, A_far="線から遠すぎない(AI)", K10="壁/キリ番がATR×3以内にない", RANGE="上の足がレンジでない(K14/K15)", RLINE="線を24時間で3回以上行き来していない",
            K23="横線: 2回以上止まる・抜け3回未満", K14="押し安値を実体で割っていない", K27="抜けの3つの印(抜けの入りだけ)", K43="線まで戻って反発(戻りの入りだけ)",
            K48="向きのサインの逆が1つ以下", K50="6つの質問(①②③⑤⑥)",
            PQA="型の高さが1時間足ATR×1以上", PQB="型の頭/2つの端の形", PQC="首の線を型の中で3回以上またがない", PQD="型の前に高さ2倍以上の逆の動き")
# 参考の別案(数えるだけ。決まりは変えない)
ALT = dict(K10_yen="K10 のキリ番を1円単位だけに", K10_h1="K10 の ATR を大小とも1時間足に", K23_keep2="K23 の回数の条件を外す(抜け3回未満だけ)",
           K50_q2_line="K50 の2問目を点数を問わず○に")


# ---------------- 持ち主の斜め線(AI の追加条件を外す: K20) ----------------
def tlines(self, tf, T):
    """v4.tlines から「両端の間を実体が割らない」(AI の追加条件)を外した物。使う線は右端の後に終値が割れていない物の一番急な線。"""
    n = self.n_at(tf, T)

    def f():
        o, h, l, c = self.arr[tf]; res = {}
        A = float(self.X["atr"][tf][n - 1]) if n else 0
        for sg in (1, -1):
            live = None; counts = dict(owner=0, kept=0, crossed_between=0)
            for N in ((150, 60) if tf == "D" else (210, 120, 60)):
                a = max(0, n - N)
                if n - a < 30: continue
                q = v4.owner_lines(sg * (l if sg > 0 else h)[a:n], sg * c[a:n], A)
                counts["owner"] += len(q); counts["kept"] += len(q); counts["crossed_between"] += sum(not v["clean"] for v in q)
                alive = []
                for v in q:
                    v.update(s0=v["s0"] + a, e=v["e"] + a, touches=[i + a for i in v["touches"]])
                    line = (sg * (l if sg > 0 else h)[v["s0"]]) + v["sl"] * (np.arange(v["e"] + 1, n) - v["s0"])
                    if not (sg * c[v["e"] + 1:n] < line - 1e-9).any(): alive.append(v)
                if alive and live is None:
                    v = max(alive, key=lambda v: v["sl"])                                 # K18
                    p0 = float((l if sg > 0 else h)[v["s0"]])
                    live = dict(sg=sg, s0=v["s0"], e=v["e"], touches=v["touches"], p0=p0, slope=float(sg * v["sl"]), clean=v["clean"],
                                now=float(p0 + sg * v["sl"] * (n - v["s0"])), N=N,
                                others=[(w["s0"], w["e"], float(sg * w["sl"])) for w in alive if w is not v][:8])
                    break
            res[sg] = dict(line=live, **counts)
        res["A"] = A
        return res
    return self.m(("tl5", tf, n), f)


class C(v4.C):
    def __init__(self, m1, asof):
        super().__init__(m1, asof)
        self.funda = funda.load()


C.tlines = tlines                   # v4.zones_at も同じ線を使う(c.tlines を呼ぶ)


def load():
    return v4.load()


def load_all():
    m1 = load()
    return m1, C(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))


# ---------------- 型らしさ(2026-12-29 追加。AI の仮定) ----------------
def pattern_quality(c, r):
    """型の入りだけ。-> dict(PQA..PQD bool, 値)。抜けた足より前の値だけ。"""
    def f():
        d, sg, i = c.d, r["sg"], r["brk"]
        lo, hi, cl, _ = mir(d, sg)
        h = r["height"]; neck = sg * r["line"]
        A1 = float(c.X["atr"]["H1"][c.n_at("H1", d.end["M5"][i]) - 1])
        val = {nm: sg * v for nm, _, v in r["pts"]}
        deep = sg * r["deep"]
        first = min(b for _, b, _ in r["pts"])
        if r["kind"] == "hs": form = (min(val["LS"], val["RS"]) - val["head"]) / h
        else:
            ends = [val[k] for k in ("L1", "L2", "L3") if k in val]
            form = (max(ends) - min(ends)) / h
        side = np.sign(cl[first:i] - neck); side = side[side != 0]
        crosses = int((np.diff(side) != 0).sum())
        a = max(0, first - 576); j = first - 1
        while j >= a and lo[j] >= deep - 1e-9: j -= 1
        seg = hi[j + 1:first + 1]
        prior = float(seg.max() - deep) if len(seg) else 0.0
        return dict(PQA=bool(h >= A1 - 1e-9), PQB=bool(form >= .25 - 1e-9 if r["kind"] == "hs" else form <= .25 + 1e-9),
                    PQC=bool(crosses <= 2), PQD=bool(prior >= 2 * h - 1e-9), height=round(100 * h, 1), atr_h1=round(100 * A1, 1),
                    form=round(float(form), 3), crosses=crosses, prior=round(100 * prior, 1), start=int(j + 1), first=int(first))
    return c.m(("pq", r["cid"], r["brk"]), f)


PQ = ("PQA", "PQB", "PQC", "PQD")


def ttf_of(r):
    return r["line_tf"] if r["line_tf"] != "M5" else "M15"


# ---------------- K23: 止まった回数(通り抜け・もみ合いは数えない) ----------------
def touch_events(o, h, l, c, atr, L, a, z):
    """足 a..z-1(符号なしの値段)。-> (touches [(bar of first contact, side)], passes [bar])
    前の終値が帯の外(側 s)の時に帯に触れたら 1 件。N 本以内に側 s へ ATR×1.0 以上離れて終われば「止まった」、
    反対側へ帯の外で終われば「通り抜け」、どちらでもなければ数えない。同じ件の足は重ねて数えない。"""
    got, passes = [], []
    k = max(a, 1)
    lo_z, hi_z = L - Z, L + Z
    while k < z:
        s = 1 if c[k - 1] > hi_z else -1 if c[k - 1] < lo_z else 0
        if s == 0 or not (l[k] <= hi_z + EPS and h[k] >= lo_z - EPS):
            k += 1; continue
        end = None
        for j in range(k, min(z, k + TOUCH_N)):
            if s * (c[j] - L) >= TOUCH_OUT * atr[j] - EPS and s * (c[j] - L) > Z:
                got.append((k, s)); end = j; break
            if -s * (c[j] - L) > Z:
                passes.append(k); end = j; break
        k = (end + 1) if end is not None else min(z, k + TOUCH_N)
    return got, passes


def touches5(c, r):
    """抜けの前 10 日(1時間足240本 / 15分足960本)。-> dict(all, role, passes, breaks)"""
    sg = r["sg"]; tf = ttf_of(r)

    def f():
        o, h, l, cl = c.arr[tf]; z = c.n_at(tf, c.d.end["M5"][r["brk"] - 1])
        a = max(0, z - (240 if tf == "H1" else 960))
        got, passes = touch_events(o, h, l, cl, c.X["atr"][tf], r["line"], a, z)
        side = np.where(cl[a:z] > r["line"] + Z, 1, np.where(cl[a:z] < r["line"] - Z, -1, 0)); side = side[side != 0]
        return dict(all=[k for k, _ in got], role=[k for k, s in got if s == -sg], passes=passes, breaks=int((np.diff(side) != 0).sum()))
    return c.m(("tc5", tf, sg, r["line"], r["brk"]), f)


def crossings(c, line, k):
    cl = c.d.c[max(0, k - CROSS_BARS + 1):k + 1]
    side = np.where(cl > line + Z, 1, np.where(cl < line - Z, -1, 0))
    idx = np.flatnonzero(side != 0)
    ch = idx[1:][np.diff(side[idx]) != 0]
    return [int(i) + max(0, k - CROSS_BARS + 1) for i in ch]


# ---------------- 入る瞬間 ----------------
def walk(c, r):
    """timing v2。-> [dict(k, iL, visit)] 合図の足。線を抜けた次の足から 3 営業日。足 k までの値だけを使う。"""
    d, sg = c.d, r["sg"]
    lo, hi, cl, op = mir(d, sg); L = sg * r["line"]; i0 = r["brk"]
    h1end = c.ends["H1"]; h1c = sg * c.arr["H1"][3]; a1s = c.X["atr"]["H1"]
    h = int(np.searchsorted(h1end, d.end["M5"][i0], "right"))
    out = []; iL = None; blocked = away = dead = False; revived = 0; need_leave = False; visits = 0
    for k in range(i0 + 1, min(i0 + 1 + WALK, d.n)):
        while h < len(h1end) and h1end[h] <= d.end["M5"][k]:
            if not dead and h1c[h] - L < -DEAD - EPS: dead, away, iL = True, False, None
            elif dead and h1c[h] > L + EPS and revived < 1: dead = False; revived += 1
            h += 1
        if r["type"] == "pattern" and hi[k] >= L + r["height"] - EPS: break     # 型の値幅はもう取った(v4)
        if dead: continue
        if cl[k] - L < -DEAD - EPS:
            blocked, away, iL = True, False, None
            continue
        if blocked:
            if cl[k] > L: blocked = False
            continue
        n1 = int(np.searchsorted(h1end, d.end["M5"][k], "right")) - 1
        a1, a5 = float(a1s[n1]), float(d.a[k])
        if not away:
            if hi[k] - L >= AWAY * a1 - EPS: away = True
            continue
        if need_leave:                                      # 入り直しは、帯から一度出てからの新しい接触
            if lo[k] > L + Z + EPS: need_leave = False
            continue
        if iL is None:
            if lo[k] <= L + Z + EPS: iL = k; visits += 1
            continue
        if lo[k] <= lo[iL] + EPS:
            iL = k
            continue
        if k - iL > RECENT:
            t = next((q for q in range(k, iL, -1) if lo[q] <= L + Z + EPS), None)
            if t is None or k - t > RECENT: iL = None
            else:
                st = t
                while st - 1 > iL and st - 1 >= k - RECENT and lo[st - 1] <= L + Z + EPS: st -= 1
                iL = st + int(np.flatnonzero(lo[st:k + 1] <= lo[st:k + 1].min() + EPS)[-1])
            if iL is None: continue
        if k - iL >= TURN + 1:
            H = float(hi[iL:k].max())
            body = cl[k] - op[k]
            if cl[k] > H + EPS and body > 0 and body >= BODY * a5 - EPS and cl[k] >= (hi[k] + lo[k]) / 2 - EPS:
                q, iL = iL, None
                if lo[q] < L - WRONG - EPS: continue        # 止まった所が線の 10pips より先
                out.append(dict(k=k, iL=q, visit=visits, H=H))
                need_leave = True
                continue
        if cl[k] - L > a1: iL = None
    return out


def moments(c, r):
    """-> [(k, strategy, iL or None, visit)]"""
    d = c.d; i = r["brk"]
    out = []
    if i + 1 < d.n: out.append((i + 1, "breakout", None, 0))
    out += [(t["k"], "retest", t["iL"], t["visit"]) for t in walk(c, r)]
    return out


# ---------------- 1 つの瞬間を 45 項目で判定 ----------------
def rev_candle(q, s):
    wick, other = (q["lw"], q["uw"]) if s > 0 else (q["uw"], q["lw"])
    one_side = wick > q["body"] and wick >= .5 and not (other > q["body"] and other >= .5)
    return bool(items.reversal_candle(q, s) or one_side)


def turn_candles(c, sg, iL, k):
    """戻りの先の足の1本前から合図の足まで: 5分足と、その間に閉じた15分足の反転の足。-> [(足の名前, 型, i)]"""
    d = c.d; out = []
    a = max(1, iL - 1)
    for j in range(a, k + 1):
        q = c.m(("cn5", j), lambda j=j: items.candle(c.X["M5"].iloc[max(0, j - 299):j + 1].reset_index(drop=True), min(j, 299),
                                                     items.atr(c.X["M5"].iloc[max(0, j - 299):j + 1].reset_index(drop=True))))
        if rev_candle(q, sg): out.append(("5分足", q, j))
    z0, z1 = c.n_at("M15", d.end["M5"][a - 1]), c.n_at("M15", d.end["M5"][k])
    for j in range(max(1, z0), z1):
        def f(j=j):
            x = c.X["M15"].iloc[max(0, j - 299):j + 1].reset_index(drop=True)
            return items.candle(x, len(x) - 1, items.atr(x))
        q = c.m(("cn15", j), f)
        if rev_candle(q, sg): out.append(("15分足", q, j))
    return out


def evaluate(c, size, r, k, strategy, iL, pats):
    d, sg = c.d, r["sg"]; dtf = DTF[size]; retest = strategy == "retest"
    T = d.end["M5"][k]; Tt = pd.Timestamp(T)
    got = entry_at(c, r, k)
    if got is None: return None
    km, e, spread = got
    lo, hi, cl, op = mir(d, sg); L = sg * r["line"]; i = r["brk"]; a5 = float(d.a[i])
    f, v = {}, {"strategy": strategy}
    atr = {q: float(c.X["atr"][q][c.n_at(q, T) - 1]) for q in ("M15", "H1", "H4", "D")}
    A1 = atr["H1"]

    f["A_time"] = bool(not d.hole[i + 1:k + 1].any() and d.t[km] - T <= np.timedelta64(60, "m") and not week_edge(d.t[km]) and 100 * spread <= MAX_SPREAD + 1e-9)

    # ---- 向き ----
    sides = {q: c.tfdir(q, k) for q in ("D", "H4", "H1")}
    wst = c.struct("W", T)
    stated = sides[dtf]
    v["dirs"] = dict(W=dict(leg=None, st=wst["word"]), **{q: dict(leg=sides[q][0], st=sides[q][1]["word"]) for q in sides})
    f["K08"] = all(sides[q][0] != -sg and sides[q][1]["state"] != -sg for q in ("D", "H4"))
    f["K14"] = stated[1]["broke"] != sg
    f["K15"] = stated[0] == sg and stated[1]["state"] != -sg
    f["RANGE"] = not stated[1]["word"].startswith("レンジ")

    # ---- 波・戻り ----
    g = c.flow(size, sg, k)
    seg_lo = max(0, (i - LIFE) if r["type"] == "flip" else r["q"])
    peak = i + int(np.argmax(hi[i:k])) if i < k else k
    ret = float(lo[peak + 1:k + 1].min()) if peak < k else float(lo[k])
    if isinstance(g, str):
        F = S = None; pb = float(sg * lo[seg_lo:k + 1].min()); depth = None
        f["A_geo"] = g in ("legdir", "noleg")
    else:
        F, S, pb = g["F"], g["S"], g["pb"]
        depth = float(sg * (F - pb) / (sg * (F - S))) if sg * (F - S) > 0 else None
        if r["type"] == "flip":
            he = c.ends[r["line_tf"]]
            f["A_geo"] = bool(he[r["q"]] > d.end["M5"][g["fbar"]] and sg * (F - r["line"]) > 0 and sg * (r["line"] - S) > 0)
        else:
            first = min(b for _, b, _ in r["pts"])
            f["A_geo"] = bool(first > g["fbar"] and abs(r["deep"] - pb) <= max(.5 * a5, .03) + 1e-9)
    pb_zone = r["deep"] if r["type"] == "pattern" else pb
    v.update(F=F, S=S, pb=pb_zone, depth=None if depth is None else round(100 * depth, 1))

    # ---- K03 / K05 / K06 ----
    k3 = items.k03(Tt, c.events)
    fd = c.funda; h1_ = pd.Timedelta("60min")
    names = list(k3["n"]["窓の中"]) + [n_ for t_, n_ in fd["events"] if abs(t_ - Tt) <= h1_]
    f["K03"] = not names
    v["k03"] = dict(names=names)
    f["K05"] = not (sg > 0 and e >= 158.0)
    cr = c.crisis(T)
    f["K06"] = cr["crisis"] != "急落"
    v["k06"] = dict(state=cr["crisis"], fall=round(float(cr["fall_atr"]), 2))

    # ---- 損切り・利確 ----
    edge = L - Z
    if retest:
        turn = float(lo[iL])
        stop_s = min(turn, edge)
        if r["type"] == "pattern" and r["kind"] == "hs": stop_s = min(stop_s, sg * r["end"])        # K53 右肩の外
        recent, tname = float(sg * hi[i:k + 1].max()), "抜けてから合図の足までの" + ("高値" if sg > 0 else "安値")
        v["turn"] = round(sg * turn, 3); v["iL"] = int(iL)
    else:
        stop_s = min(ret, edge)
        if r["type"] == "pattern": stop_s = min(stop_s, sg * (r["end"] if r["kind"] == "hs" else r["deep"]))
        recent, tname = float(sg * hi[peak]), "抜けた後の" + ("高値" if sg > 0 else "安値")
        v["turn"] = round(sg * ret, 3); v["iL"] = None
    stop_s -= spread + BUF
    target = recent
    if r["type"] == "pattern":
        target, tname = sg * (L + r["height"]), "型の高さぶん"
        nh = c.n_at("H1", T)
        px = c.arr["H1"][1 if sg > 0 else 2]
        for j in sorted(c.hpiv[0 if sg > 0 else 1], reverse=True):
            if j + 5 < nh and j > nh - 240 and sg * (px[j] - e) > 0:
                if sg * px[j] < sg * target: target, tname = float(px[j]), "直近の1時間足の" + ("山" if sg > 0 else "谷")
                break
    stop = sg * stop_s; risk = sg * e - stop_s
    rr = float(sg * (target - e) / risk) if risk > 0 else 0.0
    f["K56"] = rr >= 2.0 - 1e-9
    f["A_far"] = bool(sg * (e - r["line"]) <= FAR * A1 + EPS)
    v.update(entry=round(e, 3), stop=round(stop, 3), target=round(float(target), 3), tname=tname, rr=round(rr, 2),
             stop_pips=round(100 * risk, 1), t_pips=round(100 * sg * (target - e), 1), spread=round(100 * spread, 1),
             dist=round(100 * sg * (e - r["line"]), 1), atr_h1=round(100 * A1, 1))

    # ---- K10 壁 ----
    ahead = [q for q in c.swinglevels(T) if sg * (q[0] - e) > 0]
    lvl = min(ahead, key=lambda q: sg * q[0]) if ahead else None
    yen = float(np.floor(e) + 1 if sg > 0 else np.ceil(e) - 1)
    half = float(np.floor(e * 2) / 2 + .5 if sg > 0 else np.ceil(e * 2) / 2 - .5)
    wtf = "H1" if size == "BIG" else "M15"
    dl = None if lvl is None else sg * (lvl[0] - e)
    near = lambda A, rnd: min(sg * (rnd - e), 9e9 if dl is None else dl)
    f["K10"] = bool(near(atr[wtf], half) > 3 * atr[wtf])
    f["K10_yen"] = bool(near(atr[wtf], yen) > 3 * atr[wtf])
    f["K10_h1"] = bool(near(A1, half) > 3 * A1)
    v["k10"] = dict(level=None if lvl is None else (round(lvl[0], 3), lvl[1]), round=half, tf=wtf, atr=round(100 * atr[wtf], 1),
                    lvl_pips=None if dl is None else round(100 * dl, 1), rn_pips=round(100 * sg * (half - e), 1))

    # ---- 上の足の帯 ----
    A4 = atr["H4"]; tol = .25 * A4
    zones, tl = zones_at(c, T, k, sg, dtf)
    pz = v["pb"]
    reached = [z for z in zones if z[0] - tol <= pz <= z[1] + tol]
    f["K09"] = bool(reached)
    v["k09"] = dict(reached=[(round(z[0], 3), round(z[1], 3), z[2]) for z in reached][:4])

    cv = c.converge(dtf, T)
    f["K25"] = cv["value"] != "yes"
    trig = TRIG[size]
    ind = c.ind(trig, T, sg); against_ind = c.ind(trig, T, -sg)
    f["K45"] = ind["state"] != "スクイーズ"
    k45 = ind["k45"]
    v["k45"] = dict(tf=trig, state=ind["state"], value=k45["value"], rsi=k45["n"]["RSI"], macd=k45["n"]["MACD"], sig=k45["n"]["シグナル"],
                    bb=k45["n"]["ボリンジャー"], votes=k45["n"]["MACDの3点"], osc=k45["n"]["オシレーターの軸"], ma=ind["ma"], ma_against=against_ind["ma"])

    # ---- ローソク足 ----
    c5, c15 = c.cand("M5", T), c.cand("M15", T)
    if retest: turns = turn_candles(c, sg, iL, k)
    else: turns = [(n, q, None) for n, q in (("5分足", c5), ("15分足", c15)) if rev_candle(q, sg)]
    hits = []
    for tfn, q, j in turns:
        for z in zones:
            if q["l"] <= z[1] + tol and q["h"] >= z[0] - tol:
                hits.append((tfn, "/".join(q["names"]) or "長いヒゲ", z[2], j, round(z[0], 3), round(z[1], 3))); break
    f["K40"] = bool(hits)
    v["k40"] = dict(c5=c5["names"], c15=c15["names"], hits=hits[-2:], any=bool(turns))
    A5 = d.a[i:k + 1]; body = sg * (d.c[i:k + 1] - d.o[i:k + 1])
    wick_against = (hi[i:k + 1] - np.maximum(cl[i:k + 1], op[i:k + 1]))
    conf = (body >= A5 - 1e-9) & ~(wick_against > body)
    f["K42"] = bool(conf.any())
    v["k42"] = dict(bar=None if not conf.any() else int(i + np.argmax(conf)), best=round(float((body / A5).max()), 2))

    # ---- K23 / 行き来 / K24 / K27 / K28 ----
    tc = touches5(c, r)
    n4 = c.n_at("H4", T)
    hp = c.m(("hp", n4), lambda: [p for p, _ in upper.pivots_k(c.bars_("H4", n4, 600), 2)])
    f1 = any(abs(p - r["line"]) <= .25 * A4 for p in hp)
    n_touch = len(tc["all"])
    f2 = n_touch >= 3
    f3 = abs(r["line"] - round(r["line"])) <= .20 + 1e-9
    f4 = tc["breaks"] < 3
    grade = int(f1) + int(f2) + int(f3) + int(f4)
    f["K23"] = bool(f4 and n_touch >= 2)
    f["K23_keep2"] = bool(f4)
    v["k23"] = dict(f1=bool(f1), f2=f2, f3=bool(f3), f4=f4, grade=grade, touches=n_touch, role=len(tc["role"]), passes=len(tc["passes"]), breaks=tc["breaks"])
    cross = crossings(c, r["line"], k)
    f["RLINE"] = len(cross) < CROSS_MAX
    v["cross"] = len(cross)
    f["K24"] = True                                  # 戻りの入り: 帯に来てから反転の合図(入り方そのもの)。抜けの入り: 対象外(AI の読み)
    htf = sides[KTF[size]][2]

    def k27():
        x = c.X["M5"].iloc[max(0, i - 299):i + 2].reset_index(drop=True)
        return items.k27(x, sg, r["line"], 0)["n"]
    n27 = c.m(("k27", sg, r["line"], i), k27)
    one = bool(n27.get("印1_ためこみ", False)); three = bool(n27.get("印3_先に損切り_推定", False))
    v["k27"] = dict(build=one, htf=htf == sg, stops=three)
    f["K27"] = True if retest else bool(one and htf == sg and three)
    f["K28"] = bool(r["k28"])
    v["k28"] = dict(atr=round(float(sg * (d.c[i] - r["line"]) / d.a[i]), 2), next=bool(sg * (d.c[i + 1] - d.c[i]) > 0))

    # ---- 型らしさ ----
    pq = pattern_quality(c, r) if r["type"] == "pattern" else None
    for q_ in PQ: f[q_] = True if pq is None else pq[q_]
    v["pq"] = pq

    # ---- 型 / K43 ----
    f["K33"] = True if r["type"] == "flip" else bool(r["k28"])
    f["K34"] = True if r["type"] == "flip" or r["kind"] == "hs" else bool(r["diff"] <= .5 + 1e-9)
    same, opp = None, None
    for p in pats:
        if not (p["k28"] and k - 96 <= p["brk"] <= k - 1 and abs(p["line"] - r["line"]) <= .5 * A1): continue
        if p["kind"] == "double" and p["diff"] > .5: continue
        if not all(pattern_quality(c, p)[x] for x in PQ): continue   # 型らしくない物は軸Bにも数えない
        if p["sg"] == sg: same = p
        else: opp = p
    if r["type"] == "pattern": same = r if (r["k28"] and f["K34"] and all(f[x] for x in PQ)) else None
    if retest:
        # 合図の足が出た = 線の帯まで戻り(iL の前後で帯に触れた)、そこから反発した。深さと回数は記録(資料の「理想」)
        in_zone = lo[i + 1:k + 1] <= L + Z + 1e-9
        returns = int((~np.r_[False, in_zone][:-1] & in_zone).sum())
        f["K43"] = bool(in_zone.any())
        v["k43"] = dict(depth=round(float((hi[peak] - lo[iL]) / a5), 2), below=round(float((L - lo[iL]) / a5), 2), returns=returns)
    else:
        f["K43"] = True
        v["k43"] = dict(depth=None, below=None, returns=0)

    # ---- 3 根拠 ----
    axA = False; band = None
    if F is not None and depth is not None:
        rng = F - S; u, w = sorted((F - .5 * rng, F - .618 * rng)); band = (round(u, 3), round(w, 3))
        gap = max(u - r["line"], r["line"] - w, 0)
        axA = bool(.5 - 1e-9 <= depth <= .618 + 1e-9 and gap <= .5 * A1)
    axB = same is not None
    strong = bool((body[:2] >= A5[:2] - 1e-9).any())
    axC = bool(len(tc["role"]) >= 2 and strong and retest)
    n_ax = int(axA) + int(axB) + int(axC)
    f["K30"] = n_ax >= 2
    v["k30"] = dict(A=axA, B=axB, C=axC, n=n_ax, band=band, strong=strong,
                    pat=None if same is None else dict(kind=same["kind"], line=same["line"]))

    # ---- K47 / K48 / K49 / K50 ----
    opp_tl = None
    for tf in dict.fromkeys((dtf, "H4")):
        q = c.tlines(tf, T)[-sg]["line"]
        if q and sg * (q["now"] - e) > 0 and sg * (target - q["now"]) > 0: opp_tl = (round(q["now"], 3), tf)
    sup_tl = any(c.tlines(tf, T)[sg]["line"] for tf in dict.fromkeys((dtf, "H4")))
    opp_c = any(items.confirm(q_, -sg) or q_["pin"] == -sg or q_["engulf"] == -sg for q_ in (c5, c15))
    fund = items.k01(Tt, sg, c.macro)
    O, X_, U = "○", "×", "？"
    confirm_now = items.confirm(c5, sg)
    pa = bool(turns or confirm_now or axC)
    eight = dict(上位足=O if htf == sg else X_ if (sides["D"][0] == -sg or sides["H4"][0] == -sg) else U,
                 ダウ=O if stated[2] == sg else X_ if stated[0] == -sg or stated[1]["state"] == -sg else U,
                 支え抵抗=X_ if opp_tl else O if f["K09"] else U,
                 型=X_ if opp is not None else O if same is not None else U,
                 ローソク=X_ if opp_c else O if pa else U,
                 指標={"yes": O, "no": X_, "unknown": U}[k45["value"]],
                 金利={"yes": O, "no": X_, "unknown": U}[fund["value"]],
                 壁=O if f["K10"] else X_)
    five_signs = {
        "4時間足の形": X_ if sides["H4"][1]["state"] == -sg else O if sides["H4"][1]["state"] == sg else U,
        "1時間足の形": X_ if sides["H1"][1]["state"] == -sg else O if sides["H1"][1]["state"] == sg else U,
        "平均線": X_ if against_ind["ma"] else O if ind["ma"] else U,
        "オシレーター": U if v["k45"]["osc"] is None else O if v["k45"]["osc"] else X_,
        "値動き": X_ if opp_c else O if pa else U}
    n_against = sum(m == X_ for m in five_signs.values())
    f["K48"] = n_against < 2
    v["k47"] = eight; v["k48"] = dict(signs=five_signs, against=n_against); v["opp_tl"] = opp_tl; v["opp_c"] = opp_c
    stance = {}
    for bank, rows in c.funda["stance"].items():
        known = [r_ for r_ in rows if r_[0] <= Tt]
        if known: stance[bank] = (known[-1][2], known[-1][1])
    strength = None
    if c.funda["strength"] is not None:
        s_ = c.funda["strength"]; s_ = s_[s_.known <= Tt]
        if len(s_): strength = (str(s_.day.iat[-1]), round(float(s_.usd.iat[-1]), 2), round(float(s_.jpy.iat[-1]), 2))
    sp = None
    if c.funda["speeches"] is not None:
        s_ = c.funda["speeches"]; sp = int(((s_.known <= Tt) & (s_.known > Tt - pd.Timedelta("1D"))).sum())
    v["k01"] = dict(value=fund["value"], ch=fund["n"].get("金利差20日変化"), gap=fund["n"].get("金利差"), spx=fund["n"].get("SP500の20日変化%"),
                    stance=stance, strength=strength, speeches=sp)
    five = dict(ダウ=O if stated[2] == sg else U, ライン=O if (f["K09"] or sup_tl) else U,
                平均線=U if ind["ma"] is None else O if ind["ma"] else X_,
                オシレーター=U if v["k45"]["osc"] is None else O if v["k45"]["osc"] else X_, 値動き=O if pa else X_)
    n5 = sum(m == O for m in five.values())
    f["K49"] = n5 >= 3
    v["k49"] = dict(axes=five, n=n5)
    squeeze = ind["state"] == "スクイーズ"
    walk_against = v["k45"]["bb"] == ("下へバンドウォーク" if sg > 0 else "上へバンドウォーク")
    six = dict(q1=O if stated[2] == sg else X_, q2=O if grade >= 2 else X_,
               q3=O if (htf == sg and sides["H4" if size == "BIG" else "H1"][2] == sg) else X_,
               q4=U if ind["ma"] is None or squeeze else O if ind["ma"] and not walk_against else X_,
               q5=O if pa else X_, q6=O if sg * (e - stop) > 0 else X_)
    f["K50"] = all(six[q] == O for q in ("q1", "q2", "q3", "q5", "q6"))
    f["K50_q2_line"] = all(six[q] == O for q in ("q1", "q3", "q5", "q6"))
    v["k50"] = six
    v["tl"] = {s: bool(tl[dtf][s]["line"]) for s in (1, -1)}
    v["k20"] = dict(owner=tl[dtf][1]["owner"] + tl[dtf][-1]["owner"], crossed=tl[dtf][1]["crossed_between"] + tl[dtf][-1]["crossed_between"])
    return km, f, v


# ---------------- 45 項目の答え(1 回の入りごと) ----------------
def answers(f, v, r, size, sg):
    """-> {id: ○/×/？/-}。- = その入り方・型には対象外。"""
    m = lambda b: "○" if b else "×"
    retest = v["strategy"] == "retest"; k30 = v["k30"]; dtf = DTF[size]
    out = dict(K01={"yes": "○", "no": "×", "unknown": "？"}[v["k01"]["value"]], K02="？", K03=m(f["K03"]), K05=m(f["K05"]), K06=m(f["K06"]), K07="○",
               K08=m(f["K08"]), K09=m(f["K09"]), K10=m(f["K10"]), K13="○", K14=m(f["K14"]), K15=m(f["K15"] and f["RANGE"]),
               K17=m(v["tl"][1] or v["tl"][-1]), K18="○" if (v["tl"][1] or v["tl"][-1]) else "-", K20="○", K22=m(not v["opp_tl"]),
               K23=m(f["K23"]), K24="○" if retest else "-", K25=m(f["K25"]), K27="-" if retest else m(f["K27"]), K28=m(f["K28"]),
               K29=m(k30["n"] == 3), K30=m(f["K30"]), K31=m(k30["A"]), K33=m(f["K33"]) if r["type"] == "pattern" else "-",
               K34=m(f["K34"]) if r.get("kind") == "double" else "-", K36=m(k30["C"]), K38="？", K39="？", K40=m(f["K40"]),
               K41="○" if v["k40"]["c5"] else "×", K42=m(f["K42"]), K43=m(f["K43"]) if retest else "-", K44="○", K45=m(f["K45"]), K47="○",
               K48=m(f["K48"]), K49=m(f["K49"]), K50=m(f["K50"]), K52="○", K53="○", K54="○", K56=m(f["K56"]), K57="○", K59="？")
    assert len(out) == 45
    return out


# ---------------- 走査 ----------------
def candidates(c, lo_i, hi_i, flips=None):
    flips = flips if flips is not None else v4.flip_cands(c, "H1") + v4.flip_cands(c, "M15")
    pats = v4.pattern_cands(c, max(0, lo_i - 400), min(hi_i + WALK, c.d.n))
    mine = [r for r in flips if lo_i <= r["brk"] < hi_i] + [p for p in pats if lo_i <= p["brk"] < hi_i]
    return mine, pats


def row_of(c, size, r, k, strategy, iL, visit, out):
    km, f, v = out; t = pd.Timestamp(c.d.t[km])
    o = dict(size=size, cid=r["cid"], type=r["type"], kind=r["kind"], line_tf=r["line_tf"], sg=r["sg"], line=r["line"], brk=int(r["brk"]), k=int(k),
             strategy=strategy, visit=visit, time_utc=str(t)[:19], time_jst=str(t + JST)[:16])
    o.update({q: int(bool(x)) for q, x in f.items()})
    o.update(entry=v["entry"], stop=v["stop"], target=v["target"], tname=v["tname"], rr=v["rr"], stop_pips=v["stop_pips"], t_pips=v["t_pips"],
             line_pips=v["dist"], naxes=v["k30"]["n"], n5=v["k49"]["n"], grade=v["k23"]["grade"], touches=v["k23"]["touches"],
             cross=v["cross"], atr10_tf=v["k10"]["tf"], atr10_pips=v["k10"]["atr"], depth=v["depth"], k43_depth=v["k43"]["depth"],
             k43_returns=v["k43"]["returns"], against=v["k48"]["against"])
    o.update({"ans_" + q: x for q, x in answers(f, v, r, size, r["sg"]).items()})
    return o


def scan_month(c, m, flips):
    d = c.d
    lo_i = int(np.searchsorted(d.end["M5"], MONTHS[m].to_datetime64(), "left"))
    hi_i = int(np.searchsorted(d.end["M5"], MONTHS[m + 1].to_datetime64(), "left"))
    mine, pats = candidates(c, lo_i, hi_i, flips)
    rows, lines = [], []
    for r in mine:
        sizes = list(v4.sizes_of(r))
        if not sizes: continue
        M = moments(c, r)
        for size in sizes:
            lines.append(dict(size=size, cid=r["cid"], brk=int(r["brk"]), brk_utc=str(pd.Timestamp(d.end["M5"][r["brk"]]))[:19],
                              type=r["type"], sg=r["sg"], retest_moments=sum(x[1] == "retest" for x in M)))
            for k, strategy, iL, visit in M:
                out = evaluate(c, size, r, k, strategy, iL, pats)
                if out: rows.append(row_of(c, size, r, k, strategy, iL, visit, out))
    return rows, lines


def read_moments(folder):
    A = pd.concat([pd.read_csv(f, dtype={"cid": str}) for f in sorted(Path(folder).glob("mom_*.csv"))], ignore_index=True)
    return A[(A.time_utc >= "2022-02-11") & (A.time_utc < "2024-02-01")].reset_index(drop=True)


def read_lines(folder):
    return pd.concat([pd.read_csv(f, dtype={"cid": str}) for f in sorted(Path(folder).glob("lines_*.csv"))], ignore_index=True)


def entries_of(A, subst=None, drop=None):
    """全部の関門を通った最初の瞬間(線ごと1回)。同じ大きさ・向き・分は1回。"""
    use = [g for g in FLAGS if g != drop]
    cols = [(subst or {}).get(g, g) for g in use]
    E = A[A[cols].all(axis=1)].sort_values(["time_utc", "line_tf", "brk"])
    E = E.drop_duplicates(["size", "cid", "brk"]).drop_duplicates(["size", "sg", "time_utc"])
    return E


def find_cand(c, q, cache={}):
    if q["type"] == "flip":
        if "flips" not in cache:
            cache["flips"] = {r["cid"]: r for r in v4.flip_cands(c, "H1") + v4.flip_cands(c, "M15")}
        return cache["flips"][q["cid"]]
    b = int(q["brk"])
    for r in v4.pattern_cands(c, max(0, b - 400), min(b + WALK, c.d.n)):
        if r["cid"] == q["cid"] and r["brk"] == b: return r
    raise KeyError(q["cid"])


def pats_for(c, r):
    """evaluate に渡す型の一覧(軸B・逆の型)。走査と同じく、抜けた月の窓。"""
    t = pd.Timestamp(c.d.end["M5"][r["brk"]])
    m0 = pd.Timestamp(t.year, t.month, 1)
    lo_i = int(np.searchsorted(c.d.end["M5"], m0.to_datetime64(), "left"))
    hi_i = int(np.searchsorted(c.d.end["M5"], (m0 + pd.DateOffset(months=1)).to_datetime64(), "left"))
    return c.m(("pats", lo_i), lambda: v4.pattern_cands(c, max(0, lo_i - 400), min(hi_i + WALK, c.d.n)))


def redo(c, q):
    """1 行をもう一度判定する(絵・打ち切りの点検用)。-> (r, km, f, v)"""
    r = find_cand(c, q)
    iL = None
    strategy = q["strategy"] if "strategy" in q else q["entry_strategy"]
    if strategy == "retest":
        iL = next(x[2] for x in moments(c, r) if x[0] == int(q["k"]) and x[1] == "retest")
    out = evaluate(c, q["size"], r, int(q["k"]), strategy, iL, pats_for(c, r))
    return (r,) + out


def cut_check(a, b, out):
    """打ち切りの点検: 入る分より後のデータを捨てて同じ行が出るか(near.csv の a〜b 行)。"""
    m1, c = load_all()
    N = pd.read_csv(HERE / "tables/near.csv", comment="#", dtype={"cid": str}).iloc[a:b]
    cols = ("entry", "stop", "target", "rr", "stop_pips", "triple_count", "five_count", "k23_grade", "failed")
    res = []
    for q in N.to_dict("records"):
        r, km, f, v = redo(c, q)
        part = m1[m1.t <= pd.Timestamp(q["time_utc"])].reset_index(drop=True)
        c2 = C(part, part.t.iloc[-1] + pd.Timedelta("1min"))
        try:
            r2, km2, f2, v2 = redo(c2, q)
        except (KeyError, StopIteration, TypeError) as e:
            res.append(dict(name=q["name"], time_utc=q["time_utc"], same=0, diff=f"出ない {type(e).__name__}")); continue
        diff = [x for x in FLAGS if bool(f[x]) != bool(f2[x])]
        diff += [x for x in ("entry", "stop", "target", "rr", "stop_pips") if abs(float(v[x]) - float(v2[x])) > 1e-9]
        diff += ["line"] if abs(r["line"] - r2["line"]) > 1e-9 else []
        res.append(dict(name=q["name"], time_utc=q["time_utc"], same=int(not diff), diff=" ".join(diff)))
        print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)


def main(argv):
    if argv[0] == "cut":
        cut_check(int(argv[1]), int(argv[2]), argv[3])
    elif argv[0] == "scan":
        m1, c = load_all()
        flips = v4.flip_cands(c, "H1") + v4.flip_cands(c, "M15")
        out = Path(argv[3])
        for m in range(int(argv[1]), int(argv[2])):
            rows, lines = scan_month(c, m, flips)
            pd.DataFrame(rows).to_csv(out / f"mom_{m:02d}.csv", index=False)
            pd.DataFrame(lines).to_csv(out / f"lines_{m:02d}.csv", index=False)
            print(MONTHS[m].strftime("%Y-%m"), len(rows), len(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
