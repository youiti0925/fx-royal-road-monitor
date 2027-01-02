"""実験。観測専用 / 売買未使用。step_ix_bsbe の本物の場面の確かめ。勝ち負けは計算しない(走らせる を本物で呼ばない)。
python3 -B step_ix_bsbe.py mirror 秒   値段を 260−p に逆さにし、Ask=Bid にして、S・E の全部(_別・_01・印)と E の損切り・利確の部品が鏡になるか。E7 は本当の差のまま別に。S5 は作り物
python3 -B step_ix_bsbe.py cut 秒      60 場面: 入る時より後の足を消して(注文の約定の分は残す)作り直し、同じになるか
python3 -B step_ix_bsbe.py hand 秒     直した番号(S6・S7・E1〜E8)を、生の 1 分足から別の書き方で出して、買い 3・売り 3 と合うか
どれも時間が来たら止まる。済むまで繰り返す。"""
import pickle
import sys
import time

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

M = sys.modules["ix_bsbe_main"]; B, L, WORK, ROOT, NS, MIN = M.B, M.L, M.WORK, M.ROOT, M.NS, M.MIN
R = M._load("ix_bsbe_real", "step_ix_bsbe_real.py")
PT = R.PT
AX = 130.0                                   # 鏡の軸(整数。切りのよい値段の壁も鏡になる)
COLS = [s + f for s in ("Bid", "Ask") for f in ("Open", "High", "Low", "Close")]
PRICE_KEYS = ("E", "stop", "tp", "e0px", "線値", "波0", "波1", "頭px", "底", "山", "印の損切り", "b_px")


def cached(name, make):
    p = WORK / name
    if p.exists(): return pickle.loads(p.read_bytes())
    v = make(); p.write_bytes(pickle.dumps(v)); return v


def frame(P):
    d = dict(t=P.t)
    for s, k in (("Bid", "b"), ("Ask", "a")):
        for f, x in (("Open", "o"), ("High", "h"), ("Low", "l"), ("Close", "c")): d[s + f] = getattr(P, k + x)
    return pd.DataFrame(d)


def bid_only(df):
    d = df.copy()
    for f in ("Open", "High", "Low", "Close"): d["Ask" + f] = d["Bid" + f]
    return d


def mq(q):
    """場面の材料を逆さにする。"""
    m = lambda v: None if v is None else round(2 * AX - v, 6)
    o = {k: v for k, v in q.items() if k != "線"}
    o["s"] = -q["s"]
    for k in PRICE_KEYS + ("b_px_線", "a_px", "line_px"):
        if k in o: o[k] = m(o[k])
    if "節目" in o: o["節目"] = [m(v) for v in o["節目"]]
    o["線"] = R.線(o | dict(b_px=o["b_px_線"]))
    return o


def key_e(r, back=False):
    px = r["値段"]
    if back and px is not None: px = 2 * AX - px
    return r["状態"], None if r["t"] is None else str(r["t"])[:16], None if px is None else float(px), bool(r["途中"])


def key_s(r, back=False):
    px = r["損切り"]
    if back and px is not None: px = 2 * AX - px
    return r["状態"], None if px is None else float(px)


def same(x, y):
    """値段は 0.0015 円まで(3 けたの丸めの差)。ほかは同じ。"""
    return len(x) == len(y) and all(abs(a - b) < 1.5e-3 if isinstance(a, float) and isinstance(b, float) else a == b for a, b in zip(x, y))


def all_forms(P, q):
    out = {("E", n): r for n, r in M.E全部(P, q).items()}
    if q["主"]:
        for n, f in M.S_FORMS.items(): out[("S", n)] = f(P, q)
        out[("S", "S3_頭")] = M.S3(P, q, 頭=True)
    return out


def progress(name, ids, sec, one):
    p = WORK / name; done = pickle.loads(p.read_bytes()) if p.exists() else {}; t0 = time.time()
    for i in ids:
        if i in done: continue
        if time.time() - t0 > sec: break
        done[i] = one(i)
        if len(done) % 20 == 0 or name == "cut.pkl": p.write_bytes(pickle.dumps(done))                  # 途中で時間切れになっても続きから
    p.write_bytes(pickle.dumps(done)); print("済", len(done), "/", len(ids))
    return done if len(done) >= len(ids) else None


# ---------------- 鏡 ----------------
def mirror(sec):
    t0 = time.time()
    P = R.load_real(); Q = R.get_Q(P)
    if not (WORK / "Pm1.pkl").exists():
        cached("Pm1.pkl", lambda: M.値段(bid_only(frame(P)))); print("元の足を作った。もう一度"); return
    if not (WORK / "Pm2.pkl").exists():
        cached("Pm2.pkl", lambda: M.値段(B.mirror_df(bid_only(frame(P)), AX))); print("逆の足を作った。もう一度"); return
    A = cached("Pm1.pkl", None); Bm = cached("Pm2.pkl", None); A._v, Bm._v = {}, {}
    # E7 は売り買いの差を残したまま、1 分の配列だけを逆さにする
    sp = M.値段.__new__(M.値段); sp.__dict__.update({k: v for k, v in P.__dict__.items()}); sp._v = {}
    sp.bo, sp.ao, sp.bc, sp.ac = 2 * AX - P.ao, 2 * AX - P.bo, 2 * AX - P.ac, 2 * AX - P.bc
    sp.bh, sp.al, sp.bl, sp.ah = 2 * AX - P.al, 2 * AX - P.bh, 2 * AX - P.ah, 2 * AX - P.bl

    def one(i):
        q = Q[i]; qm = mq(q); a, b = all_forms(A, q), all_forms(Bm, qm); bad = []; n = 0
        for k in a:
            f = key_e if k[0] == "E" else key_s
            if k == ("E", "E7"): continue
            n += 1
            if not same(f(a[k]), f(b[k], True)): bad.append((k[1], f(a[k]), f(b[k], True)))
        n += 2
        x, y = key_e(M.E7(P, q)), key_e(M.E7(sp, qm), True)
        if not same(x, y): bad.append(("E7", x, y))
        if M.印(A, q, q["e0"]) != M.印(Bm, qm, qm["e0"]): bad.append(("印",))
        if q["主"]:
            u, v = M.横ばい(A, q), M.横ばい(Bm, qm); n += 1
            if (u and u[0]) != (v and v[0]): bad.append(("横ばい", u, v))
        return n, bad
    done = progress("mirror.pkl", list(Q), sec - (time.time() - t0), one)
    if done is None: return
    n = sum(v[0] for v in done.values()); bad = [(i, b) for i, v in done.items() for b in v[1]]
    names = pd.Series([b[0] for _i, b in bad]).value_counts().to_dict() if bad else {}
    print("鏡(本物の場面の S・E): 比べた", n, "違い", len(bad), names, bad[:6])
    sd = B.鏡試し(lambda Bk, sc: M.S5(dict(s=sc.s)), n=200); sd2 = B.鏡試し(lambda Bk, sc: M.S5(dict(s=sc.s), 分=5), n=100)
    print("鏡(S5・作り物 200 と 100): 違い", sd[0], sd2[0], "/ R1・R2 は test の手の例を買い・売りの両方で")


def parts_of(df):
    m1 = df
    c = PT.read.v5.C(m1, m1.t.iloc[-1] + pd.Timedelta("1min")); d = PT.read.prep(c)
    return PT.EI.arrays(m1), d.arr, d.end, d.X, d.off


def load_parts(raw):
    m, arr, end, X, off = raw; d = PT.read.D(arr, end, X["atr"]); d.off = off
    return m, d


def mirror_parts(sec):
    """E の損切りと利確の部品(主の道具)の鏡。線の場面の E の入る時・値段で。"""
    t0 = time.time()
    if not (WORK / "parts_m1.pkl").exists():
        cached("parts_m1.pkl", lambda: parts_of(bid_only(PT.m1_all()))); print("parts_m1.pkl を作った。もう一度"); return
    m1_, d1 = load_parts(cached("parts_m1.pkl", None))
    # 逆の部品は、足の入れ物の値段そのものを 260−値 にする(日足・週足は 1 分足からではなく別の読み口で作られるので、1 分足だけ逆にしても逆にならない)
    flip = lambda v: 2 * AX - v
    m2_ = dict(t=m1_["t"], bl=flip(m1_["ah"]), bh=flip(m1_["al"]), al=flip(m1_["bh"]), ah=flip(m1_["bl"]))
    d2 = PT.read.D({tf: (flip(o), flip(l), flip(h), flip(c)) for tf, (o, h, l, c) in d1.arr.items()}, d1.end, d1.X["atr"]); d2.off = dict(d1.off)
    rows = pickle.loads((WORK / "rows.pkl").read_bytes()); Q = R.get_Q(R.load_real()); PT.parts()
    keys = sorted({(i, o["e"][c], o["e"][c.replace("_時刻", "_値段")], Q[i]["s"]) for i, o in rows.items() if not Q[i]["三角"]
                   for c in o["e"] if c.startswith("E") and c.endswith("_時刻") and o["e"][c] != ""}, key=str)
    pick = [keys[j] for j in np.random.RandomState(20270102).choice(len(keys), 600, replace=False)]

    def one(j):
        i, t, px, sg = pick[j]; s = PT.scene(i, d1); sm = dict(s, sg=-s["sg"], fn=lambda *a, f=s["fn"]: 2 * AX - f(*a))
        a = PT.line_stop(i, t, m1_, d1, s); b = PT.line_stop(i, t, m2_, d2, sm)
        u = PT.targets(t, sg, round(px, 3), d1); v = PT.targets(t, -sg, round(2 * AX - px, 3), d2)
        same = lambda x, y: (x is None) == (y is None) and (x is None or abs(2 * AX - y - x) < 2e-3)
        return not same(a, b), not same(u, v), (i, t, a, b, u, v)
    done = progress("mirror_parts.pkl", list(range(len(pick))), sec - (time.time() - t0), one)
    if done is None: return
    print("鏡(E の損切りと利確の部品 600 点): 損切りの違い", sum(v[0] for v in done.values()), "利確の違い", sum(v[1] for v in done.values()),
          [v[2] for v in done.values() if v[0] or v[1]][:5])


# ---------------- 後の足を消す ----------------
def window(P, a, z, keep_last):
    """a〜z の足だけの 値段。keep_last=False は z の分を始値だけにする。"""
    i = P.k(a); j = P.k(z) + 1
    d = {"t": P.t[i:j]}
    for s, k in (("Bid", "b"), ("Ask", "a")):
        for f, x in (("Open", "o"), ("High", "h"), ("Low", "l"), ("Close", "c")): d[s + f] = getattr(P, k + x)[i:j].copy()
    if not keep_last:
        for s in ("Bid", "Ask"):
            for f in ("High", "Low", "Close"): d[s + f][-1] = d[s + "Open"][-1]
    return M.値段(pd.DataFrame(d))


def cut(sec):
    t0 = time.time(); P = R.load_real(); Q = R.get_Q(P); m0, d0, _S = PT.parts()
    cut_d = PT._load("ixbc_cv", "step_cv_build.py").cut_d
    main = sorted(i for i, q in Q.items() if q["主"]); add = sorted(i for i, q in Q.items() if not q["主"])
    rng = np.random.RandomState(20270102); ids = list(rng.choice(main, 45, replace=False)) + list(rng.choice(add, 15, replace=False))

    def one(i):
        q = Q[i]; full = all_forms(P, q); bad = []; n = 0
        start = min(NS(q["a_t"]), NS(q["e0"])) - np.timedelta64(200, "D")
        groups = {}
        for k, r in full.items():
            if k[0] == "E" and r["状態"] == "入る": groups.setdefault((str(r["t"])[:16], k[1].split("_")[0] in ("E4", "E5") and not k[1].endswith("_e0")), []).append(k)
            elif k[0] == "E" and r["状態"] == "対象外(もう越えている)": groups.setdefault((q["e0"], False), []).append(k)      # e0 の始値だけで決まるはず
            elif k[0] == "S": groups.setdefault((q["T"], False), []).append(k)
        for (t, keep), ks in groups.items():
            Pc = window(P, start, t, keep); qc = dict(q)
            qc["線"] = R.線(q | dict(b_px=q["b_px_線"]))
            for k in ks:
                n += 1
                if k[0] == "E":
                    base = k[1].split("_")[0]; kw = {}
                    if k[1].endswith("_別"): kw["前も"] = True
                    if k[1].endswith("_01"): kw["幅"] = .1
                    if k[1].endswith("_e0"): kw["e0版"] = True
                    got = M.E_FORMS[base](Pc, qc, **kw)
                    if not same(key_e(got), key_e(full[k])): bad.append((k[1], key_e(full[k]), key_e(got)))
                else:
                    got = M.S3(Pc, qc, 頭=True) if k[1] == "S3_頭" else M.S_FORMS[k[1]](Pc, qc)
                    if not same(key_s(got), key_s(full[k])): bad.append((k[1], key_s(full[k]), key_s(got)))
            if not q["三角"]:                                                        # 損切りと利確: 足の入れ物を t で切って作り直す
                e = [full[k] for k in ks if k[0] == "E" and full[k]["値段"] is not None]
                if e:
                    px = round(float(e[0]["値段"]), 3); T = NS(t); dc = cut_d(d0, T); j = int(np.searchsorted(m0["t"], T, "left"))
                    mc = {k_: v[:j] for k_, v in m0.items()}
                    a = (PT.line_stop(i, t), PT.targets(t, q["s"], px)); b = (PT.line_stop(i, t, mc, dc, PT.scene(i, dc)), PT.targets(t, q["s"], px, dc)); n += 1
                    if a != b: bad.append(("損切り利確", t, a, b))
        return n, bad
    done = progress("cut.pkl", ids, sec - (time.time() - t0), one)
    if done is None: return
    bad = [(i, b) for i, v in done.items() for b in v[1]]
    print("後の足を消す: 場面", len(done), "比べた", sum(v[0] for v in done.values()), "違い", len(bad), bad[:8])


# ---------------- 生の足から手で ----------------
def raw():
    def make():
        parts = []
        for y in (2022, 2023, 2024):
            x = PT._read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", encoding="utf-8-sig")
            x.index = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); parts.append(x[x.index < M.END][COLS])
        m = pd.concat(parts).sort_index(); m = m[~m.index.duplicated()]
        f = m.resample("5min", label="right", closed="left").agg(dict(BidOpen="first", BidHigh="max", BidLow="min", BidClose="last")).dropna()
        pc = f.BidClose.shift().fillna(f.BidClose.iloc[0])
        f["atr"] = (np.maximum(f.BidHigh, pc) - np.minimum(f.BidLow, pc)).ewm(alpha=1 / 14, adjust=False).mean()
        return m, f
    return cached("raw.pkl", make)


def pat(x, sg, first, want_ok):
    """山越えを素直に書き直した物。x = 順の向きにそろえた 1 分の (hi, lo, cl)。分 k ごとに最初から数え直す。-> (今の山の値段, 底の値段, 越えたか)"""
    hi, lo, cl = x

    def at(k):
        seg = lo[first:k + 1]; b = first
        for n in range(1, len(seg)):
            if seg[n] < lo[b] - 1e-9: b = first + n
        best = None
        for p in range(b + 1, k - 1):
            if not (lo[p] < lo[p - 1] and lo[p] < lo[p - 2] and lo[p] <= lo[p + 1] and lo[p] <= lo[p + 2] and lo[p] > lo[b] + 1e-9): continue
            for h in range(p - 1, b, -1):
                if hi[h] > hi[h - 1] and hi[h] > hi[h - 2] and hi[h] >= hi[h + 1] and hi[h] >= hi[h + 2] and cl[h + 1:p + 1].max() <= hi[h] + 1e-9:
                    if best is None or h >= best[0]: best = (h, p)
                    break
        return None if best is None else float(hi[best[0]]), float(lo[b]), best is not None and cl[k] > hi[best[0]] + 1e-9
    return at


def hand_one(m, f, q, name):
    """生の足だけから -> (状態, 時刻, 値段) または S は (状態, 損切り)。長すぎて手で追えない時は None。"""
    sg = q["s"]; t = m.index; T = None if q["T"] is None else pd.Timestamp(q["T"]); e0 = pd.Timestamp(q["e0"])
    px_open = lambda k: round(float(m.AskOpen.iat[k] if sg > 0 else m.BidOpen.iat[k]), 3)
    ent = lambda k: ("入る", str(t[k])[:16].replace(' ', 'T'), px_open(k))
    idx = lambda when: int(t.searchsorted(when, "left"))
    if name == "S6":
        day = lambda x: (x + pd.Timedelta("2h")).date()
        z = idx(T); days = []
        k = z - 1
        back = m.iloc[max(z - 8000, 0):z]
        営業日 = lambda v: v + pd.Timedelta(days={5: -1, 6: 1}.get(v.weekday(), 0))        # 日曜の夜の足は月曜の分(営業日に数えない)
        d = pd.Series([営業日(v) for v in (back.index + pd.Timedelta("2h")).date], index=back.index)
        use = sorted({v for v in d.values if v < 営業日(day(T))})[-2:] + [営業日(day(T))]
        v = back[d.isin(use).values]
        return "使う", round(float(v.BidLow.min() - .01 if sg > 0 else v.BidHigh.max() + .01), 3)
    if name == "E6": return ("入る", str(e0)[:16].replace(' ', 'T'), q["e0px"])
    if name == "E5":
        if q["山"] is None: return None
        v = m[(m.index >= T) & (m.index < T + pd.Timedelta("60min"))]
        hit = v[v.AskLow <= q["山"] + 1e-6] if sg > 0 else v[v.BidHigh >= q["山"] - 1e-6]
        if not len(hit): return ("入らない", None, None)
        o = float(hit.AskOpen.iat[0] if sg > 0 else hit.BidOpen.iat[0])
        return "入る", str(hit.index[0])[:16].replace(' ', 'T'), round(min(o, q["山"]) if sg > 0 else max(o, q["山"]), 3)
    if name == "E7":
        u = max(q["ふだん差"], .1)
        v = m[(m.index >= T) & (m.index <= T + pd.Timedelta("30min"))]
        sp = (100 * (v.AskOpen - v.BidOpen)).round(1)
        ok = np.flatnonzero(sp.values <= 3 * u + 1e-9)
        if not len(ok): return ("入らない", None, None)
        return ("入る", str(T)[:16].replace(' ', 'T'), q["E"]) if ok[0] == 0 else ent(idx(v.index[ok[0]]))
    touch = pd.Timestamp(q["触"]); jt = int(f.index.searchsorted(touch, "left")); a = idx(f.index[jt] - pd.Timedelta("5min"))
    after = idx(touch); end = idx(f.index[min(jt + 47, len(f) - 1)])
    go = lambda k: ent(max(k, idx(e0)))
    if name in ("E1", "E1_e0"):
        v = f.iloc[jt:jt + 48]; ok = v[sg * (v.BidClose - v.BidOpen) >= v.atr - 1e-9]
        if name == "E1_e0": return go(idx(ok.index[0])) if len(ok) and ok.index[0] <= e0 else ("対象外", None, None)
        ok = ok[ok.index > e0]
        return ("入らない", None, None) if not len(ok) else go(idx(ok.index[0]))
    if name == "E8":
        v = m.iloc[max(a - 20, 0):end]; c = sg * v.BidClose; low = c.rolling(20).mean() - c.rolling(20).std(ddof=0); out = False
        for n in range(a - max(a - 20, 0), len(v)):
            if c.iat[n] < low.iat[n] - 1e-9: out = True
            elif out and c.iat[n] > low.iat[n] + 1e-9 and sg * (v.BidClose.iat[n] - v.BidOpen.iat[n]) > 1e-9:
                if max(a - 20, 0) + n >= idx(e0): return go(max(a - 20, 0) + n + 1)
                out = False
        return ("入らない", None, None)
    base = max(a - 300, 0)
    w = m.iloc[base:base + 3000]
    x = (w.BidHigh.values, w.BidLow.values, w.BidClose.values) if sg > 0 else (-w.BidLow.values, -w.BidHigh.values, -w.BidClose.values)
    hi, lo, cl = x; pv = lambda i: hi[i] > hi[i - 1] and hi[i] > hi[i - 2] and hi[i] >= hi[i + 1] and hi[i] >= hi[i + 2]
    atr_at = lambda k: float(f.atr.iat[int(f.index.searchsorted(t[k] + pd.Timedelta("1min"), "left")) - 1])      # k が入る 5 分足の 1 つ前
    near = lambda k: x[1][k - base] <= sg * q["line_px"] + .25 * atr_at(k) + 1e-9
    if name == "E3":
        k0 = idx(pd.Timestamp(q["brk"]) - pd.Timedelta("5min")); z = idx(f.index[jt] - pd.Timedelta("5min"))
        if k0 >= z or k0 < base or end - base > len(w) - 3: return None
        p = max(range(k0, z), key=lambda k: (x[0][k - base], k))
        t1 = next((k for k in range(p + 1, z) if near(k)), z - 1)
        piv = [i for i in range(p - base, t1 - base + 1) if pv(i)]
        above = False
        for k in range(t1, end):
            n = k - base; use = [i for i in piv if i + 2 < n]
            lines = [(round(float(hi[j] - hi[i]) / (j - i), 9), i) for i in use for j in use if j > i and hi[j] < hi[i] - 1e-9]
            if lines:
                sl, i = max(lines)
                was, above = above, bool(cl[n] > hi[i] + sl * (n - i) + 1e-9)
                if above and not was and k >= idx(e0): return go(k + 1)
        return ("入らない", None, None)
    if name in ("E2", "E2_e0"):
        away = sg * q["line_px"] + .5 * float(f.atr.iat[jt]); left = next((k for k in range(after_start(t, f, jt), end) if x[0][k - base] >= away - 1e-9), None)
        second = None if left is None else next((k for k in range(left + 1, end) if near(k)), None)
        none = ("対象外" if name == "E2_e0" else "入らない", None, None)
        if second is None: return none
        if end - second > 400: return None
        at = pat(x, sg, second - base, True); ke = idx(e0); before = False; bot = None; prev = False
        for k in range(second, end):
            if name == "E2_e0" and k >= ke: break
            _h, b, ok = at(k - base)
            if bot is None or b != bot: bot, before = b, False
            if k >= ke and ok and not prev: return ent(k + 1)
            if k < ke and ok: before = True
            prev = ok
        return ent(ke) if name == "E2_e0" and before else none
    if name in ("E4", "E4_e0"):
        ke = idx(e0); start = min(a, ke); limit = t[ke] + pd.Timedelta("30min"); prev = None
        if ke - start > 400 or start < base + 3: return None
        at = pat(x, sg, start - base, False)
        for k in range(start, len(t)):
            if t[k] + pd.Timedelta("1min") > limit: break
            if prev is not None and k >= ke and prev[0] is not None:
                level = sg * prev[0] + sg * .001
                o, h = (m.AskOpen.iat[k], m.AskHigh.iat[k]) if sg > 0 else (m.BidOpen.iat[k], m.BidLow.iat[k])
                if k == ke and sg * (o - level) >= -1e-6:
                    return ("入る", str(t[k])[:16].replace(' ', 'T'), round(float(o), 3)) if name == "E4_e0" else ("対象外(もう越えている)", None, None)
                if name == "E4_e0": break
                if sg * (h - level) >= -1e-6: return "入る", str(t[k])[:16].replace(' ', 'T'), round(float(level if sg * (o - level) < -1e-6 else o), 3)
            if k >= ke and prev is not None and prev[0] is not None and x[1][k - base] < prev[1] - 1e-9: return ("入らない", None, None)
            if name == "E4_e0" and k >= ke: break
            prev = at(k - base)
        return ("対象外" if name == "E4_e0" else "入らない", None, None)
    return None


def after_start(t, f, jt):
    return int(t.searchsorted(f.index[jt], "left"))


def hand(sec):
    t0 = time.time(); P = R.load_real(); Q = R.get_Q(P); m, f = raw()
    names = ["S6", "S7", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E1_e0", "E2_e0", "E4_e0"]
    rows = pickle.loads((WORK / "rows.pkl").read_bytes())
    last = set(next(l for l in (M.FOLDER / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if l.startswith("- 20 場面:")).split(":", 1)[1].split())
    assert len(last) == 20, "最後に見る 20 場面が読めない"
    last = {i.replace("_cf", "") for i in last}                          # 最後に見る 20 場面は手の答えに使わない(直し 3 の 31)
    p = WORK / "hand_l20b.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    widths = [(q["T"], abs(q["E"] - q["stop"])) for q in Q.values() if q["主"]]
    for name in names:
        for sg in (1, -1):
            got = done.setdefault((name, sg), [])
            cand = sorted(i for i, q in Q.items() if i.replace("_cf", "") not in last and q["主"] and not q["三角"] and q["s"] == sg and (name.split("_")[0] not in ("E2", "E3", "E4", "E5") or q["kind"] == "水平"))
            cand = [cand[j] for j in np.random.RandomState(20270102).permutation(len(cand))]
            for i in cand:
                if len(got) >= 3 or time.time() - t0 > sec: break
                if i in [g[0] for g in got]: continue
                q = Q[i]; e = rows[i]["e"]
                if name.startswith("E") and e[name + "_時刻"] == "": continue                  # 入る回で比べる
                if name == "E7" and len(got) == 0 and e["E7_主より"] != "後": continue
                if P.holed(NS(q["e0"]) - np.timedelta64(7, "D"), NS(q["e0"]) + np.timedelta64(1, "D")): continue
                if name == "S7":
                    v = [w for tt, w in widths if tt < q["T"]]
                    if len(v) < 30: continue
                    mine = ("使う", round(float(q["E"] - sg * round(float(np.median(v)), 3)), 3))
                else:
                    mine = hand_one(m, f, q, name)
                if mine is None: continue
                r = (M.S_FORMS if name[0] == "S" else M.E_FORMS)[name.split("_")[0]](P, q, **({"e0版": True} if name.endswith("_e0") else {}))
                tool = (r["状態"], r["損切り"]) if name[0] == "S" else (r["状態"], None if r["t"] is None else str(r["t"])[:16], r["値段"])
                same = mine[0] == tool[0] and all((a == b) if isinstance(a, str) or a is None else b is not None and abs(a - b) < 2e-3 for a, b in zip(mine[1:], tool[1:]))
                got.append((i, same, mine, tool))
    p.write_bytes(pickle.dumps(done))
    n = sum(len(v) for v in done.values())
    print("生の足から手で:", n, "/", 6 * len(names), "違い", sum(not g[1] for v in done.values() for g in v))
    for k, v in done.items():
        print(k[0], "買い" if k[1] > 0 else "売り", " | ".join(f"{g[0]} {g[2][1:]}" + ("" if g[1] else f" 道具={g[3]}") for g in v))


def run(mode, argv):
    sec = float(argv[-1]) if argv else 20
    if mode == "mirror" and argv and argv[0] == "parts": mirror_parts(sec)
    else: dict(mirror=mirror, cut=cut, hand=hand)[mode](sec)
