"""実験。観測専用。FZ7: PREREG_clean.md の「三角の見つけ方」19 項目と本文の三角の所だけで、三角・入る時刻・値段・損切り・利確・倍率を作る。
入る足より後は読まない(入る足は始値だけ)。勝ち負けは計算しない。順: bars → find <i> <K> → out → (書き出した後に) compare。
文で決まらず仮に選んだ所(表を開く前に決めた):
 a 呼び名・平ら・旗の「n の位置」は x=n(閉じた本数=作りかけの足の番号)。過去の時点 m では n を m に置き換える。
 b 過去の時点 m の「今の足(n−1 番)まで割っていない」は m−1 番まで(本当の今の足まででは見ない)。ATR も m−1 番。
 c ウェッジ=すぼまりで 2 本が同じ向き(どちらも平らでない)。
 d 線の触れは 2 点の間の山(谷)だけを数える(2 点は数えない)。点の 20 本は「以上」。
 e 旗の「直前の同じ長さ」は左端を含まない n−左端 本(足りなければある分)。「幅」は左端の幅。「まん中から」は高値/安値まで。
 f 線は「左端以後の点が 1 つ以上」を選んだ 1 本に当てる(外れたら別の線は探さず、次の幅・次の時点)。
 g 損切りの山谷の 5 分足は左右 2 本(同じ値よい)、線より損切り側は厳しく外(同じは不可)。越えたは谷の足の後の 1 分足で厳しく下。
 h 日足・週足・4 時間足・1 時間足の区切りと昔の足は、線の場面の控え bars.pkl を使う(区切りは文に無い)。
 i 利確の「もう越えた」の 3 の組は越えても使う。4 の「今の週」は最後に閉じた週足より後の 5 分足。
"""
import pickle, sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]; H_ = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/fz7"); W.mkdir(exist_ok=True)
LIM = pd.Timestamp("2024-02-01"); T00 = pd.Timestamp("2022-02-11")
MIN = np.timedelta64(1, "m").astype("timedelta64[ns]"); NEVER = np.datetime64("2100-01-01", "ns")
PIP = 0.01; EPS = 1e-7
WIDTHS = (210, 120, 60)

def load_bars():
    fs = [ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz" for y in (2022, 2023, 2024)]
    out = []
    for f in fs:
        d = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen"])
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); d = d[(d.t < LIM) & (d.t >= T00)]
        out.append(d)
    m = pd.concat(out).sort_values("t").drop_duplicates("t")
    res = {"m1": {k: m[k].values for k in m.columns}}
    for name, n in (("M5", 5), ("M15", 15)):
        g = m.groupby(m.t.dt.floor(f"{n}min"))
        h = g.BidHigh.max(); l = g.BidLow.min(); c = g.BidClose.last(); o = g.BidOpen.first()
        pc = c.shift(1)
        tr = np.maximum(h, pc.fillna(h)) - np.minimum(l, pc.fillna(l))
        res[name] = dict(end=(h.index + pd.Timedelta(minutes=n)).values.astype("datetime64[ns]"), o=o.values, h=h.values, l=l.values,
                         c=c.values, atr=tr.ewm(alpha=1 / 14, adjust=False).mean().values)
    pickle.dump(res, open(W / "bars.pkl", "wb"), protocol=4)
    print({k: len(v["end"]) for k, v in res.items() if k != "m1"}, len(res["m1"]["t"]))

def swings(x):
    """x の山(左右 2 本以上、同じ値よい)"""
    n = len(x); ok = np.zeros(n, bool); ok[2:n - 2] = True
    for k in (1, 2):
        ok &= (x >= np.roll(x, k)) & (x >= np.roll(x, -k))
    return np.nonzero(ok)[0]

def line(x, c, piv, m, N, atr):
    """上の線(下の線は符号を返して渡す)。戻り: (p1,p2,傾き,触れの番号) か None"""
    i0, i1 = np.searchsorted(piv, (m - N, m - 2))
    P = piv[i0:i1]
    if len(P) < 4: return None
    V = x[P]; a = P[int(np.argmax(V))]
    O = P[np.abs(P - a) >= 20]
    if not len(O): return None
    p1 = np.minimum(O, a); p2 = np.maximum(O, a); s = (x[p2] - x[p1]) / (p2 - p1); v1 = x[p1]
    lo = p1.min(); J = np.arange(lo, m)
    D = c[lo:m][None, :] - (v1[:, None] + s[:, None] * (J[None, :] - p1[:, None]))
    D[J[None, :] < p1[:, None]] = -np.inf
    good = np.nonzero(D.max(1) <= 0.001 + 1e-9)[0]
    if not len(good): return None
    tol = 0.25 * atr + 1e-9
    order = good[np.argsort(-np.abs(s[good]), kind="stable")]
    best = None
    for q in order:
        sl = abs(s[q])
        if best is not None and sl < best[0][0] - 1e-12: break
        mid = P[(P >= p1[q] + 4) & (P <= p2[q] - 4)]
        if len(mid) < 2: continue
        near = mid[np.abs(x[mid] - (v1[q] + s[q] * (mid - p1[q]))) <= tol]
        tc = []
        for k in near:
            if not tc or k - tc[-1] >= 4: tc.append(int(k))
        if len(tc) < 2: continue
        key = (sl, len(tc), int(p2[q]))
        if best is None or (key[1], key[2]) > (best[0][1], best[0][2]): best = (key, (int(p1[q]), int(p2[q]), float(s[q]), tc))
    return best[1] if best else None

def named(B, U, L, m):
    h, l = B["h"], B["l"]
    p1u, p2u, su, tu = U; p1d, p2d, sd, td = L
    left = max(p1u, p1d)
    if m - left < 10: return None
    up = lambda x: h[p1u] + su * (x - p1u)
    dn = lambda x: l[p1d] + sd * (x - p1d)
    w0 = up(left) - dn(left); wn = up(m) - dn(m)
    if not (w0 > 0 and wn > 0): return None
    def dirn(s): return 0 if abs(s * (m - left)) <= 0.25 * w0 + 1e-9 else (1 if s > 0 else -1)
    du, dd = dirn(su), dirn(sd); r = wn / w0; name = None
    if r <= 0.75 + 1e-9:
        if du == -1 and dd == 1: name = "対称三角"
        elif du == 0 and dd == 1: name = "上昇三角"
        elif du == -1 and dd == 0: name = "下降三角"
        elif du == dd and du != 0: name = "上昇ウェッジ" if du == 1 else "下降ウェッジ"
    elif r <= 1.25 + 1e-9:
        if du == dd and du != 0 and m - left <= 100:
            a = max(0, left - (m - left))
            if left > a:
                mid = (up(left) + dn(left)) / 2
                rise = h[a:left].max() - mid >= 2 * w0; fall = mid - l[a:left].min() >= 2 * w0
                if rise != fall and du == (-1 if rise else 1): name = "旗"
    if name is None: return None
    if not any(k >= left for k in [p1u, p2u] + tu) or not any(k >= left for k in [p1d, p2d] + td): return None
    return name

def find(i, K, tfs=("M5", "M15")):
    A = pickle.load(open(W / "bars.pkl", "rb")); T0 = time.time()
    for tf in tfs:
        B = A[tf]; h, l, c, atr = B["h"], B["l"], B["c"], B["atr"]; n = len(h)
        ph = swings(h); pl = swings(-l); nl = -l; nc = -c
        out = {}
        ms = range(61, n + 1); size = len(ms) // K + 1
        for m in ms[i * size:(i + 1) * size]:
            for N in WIDTHS:
                if m < N: continue
                U = line(h, c, ph, m, N, atr[m - 1])
                if U is None: continue
                D = line(nl, nc, pl, m, N, atr[m - 1])
                if D is None: continue
                Dn = (D[0], D[1], -D[2], D[3])
                nm = named(B, U, Dn, m)
                if nm:
                    out[m] = (N, nm, U[0], U[1], Dn[0], Dn[1], U[2], Dn[2]); break
        pickle.dump(out, open(W / f"find_{tf}_{i}_{K}.pkl", "wb"))
        print(tf, i, len(out), round(time.time() - T0), "秒", flush=True)

# ---- 入る所・損切り・利確
def pivots(x, left, right, strict_left):
    n = len(x); ok = np.zeros(n, bool); ok[left:n - right] = True
    for k in range(1, left + 1):
        prev = np.roll(x, k); ok &= (x > prev) if strict_left else (x >= prev)
    for k in range(1, right + 1):
        ok &= x >= np.roll(x, -k)
    return np.nonzero(ok)[0]

def levels(bars, END):
    c5 = bars["M5"][3]; e5 = END["M5"]
    def first(close, ends, thr, t):
        i = np.searchsorted(ends, t, "right"); hit = close[i:] > thr
        return ends[i + int(np.argmax(hit))] if hit.any() else NEVER
    def dead(tf, k, lv):
        t = END[tf][k]; strict = lv + PIP + EPS; ge = lv + PIP - EPS
        d = min(first(bars[tf][3], END[tf], strict, t), first(c5, e5, ge, t))
        if t < e5[0]:
            pre = first(bars["H1"][3], END["H1"], ge, t)
            if pre < e5[0]: d = min(d, pre)
        return d
    out = []
    def add(name, tf, x, sign, left, right, strict, mode):
        ks = pivots(x, left, right, strict); lv = sign * x[ks]; conf = END[tf][ks + right]
        if mode == "dead": dd = [dead(tf, k, v) for k, v in zip(ks, lv)]
        elif mode == "week": dd = [first(bars["W"][3], END["W"], v + PIP + EPS, END["W"][k]) for k, v in zip(ks, lv)]
        else: dd = [NEVER] * len(ks)
        out.append((name, tf, ks, lv, conf, np.array(dd, dtype="datetime64[ns]")))
    for tf in ("H1", "H4", "D"): add("大" + tf, tf, bars[tf][1], 1, 5, 5, True, "dead")
    add("小H1", "H1", bars["H1"][1], 1, 2, 2, False, "dead")
    for tf, n, name in (("D", 5, "壁D"), ("W", 2, "壁W")):
        add(name, tf, bars[tf][1], 1, n, n, False, "")
        add(name, tf, -bars[tf][2], -1, n, n, False, "")
    add("昔W", "W", bars["W"][1], 1, 5, 5, False, "week")
    return out

WIN = {"大H4": 600, "小H1": 500, "壁D": 800, "壁W": 200}

def target(lev, c5, END, entry, Te):
    lo = entry + 0.0005; best = (np.inf, ""); e5 = END["M5"]
    j = np.searchsorted(e5, Te, "right")
    lastw = END["W"][np.searchsorted(END["W"], Te, "right") - 1]
    wk = c5[np.searchsorted(e5, lastw, "right"):j]; wkmax = wk.max() if len(wk) else -np.inf
    for name, tf, ks, lv, conf, dd in lev:
        n = np.searchsorted(END[tf], Te, "right")
        ok = (conf <= Te) & (dd > Te) & (lv > lo)
        if name in WIN: ok &= ks >= n - WIN[name]
        if name == "昔W": ok &= (ks < n - 200) & ~(wkmax > lv + PIP + EPS)
        if ok.any() and lv[ok].min() < best[0]: best = (lv[ok].min(), name)
    r = np.floor(lo) + 1
    i = np.searchsorted(e5, Te - 1440 * MIN, "right")
    while True:
        d = np.sign(np.round(c5[i:j] - r, 6)); d = d[d != 0]
        if (d[1:] != d[:-1]).sum() < 3: break
        r += 1
    if r < best[0]: best = (r, "1円")
    return best

def out():
    A = pickle.load(open(W / "bars.pkl", "rb")); M = A["m1"]; mt = M["t"].astype("datetime64[ns]")
    K = pickle.load(open("/tmp/claude-0/s/297670254253/scratchpad/fz/bars.pkl", "rb"))
    END0 = {k: K["end"][k].astype("datetime64[ns]") for k in K["end"]}
    tris = []
    for tf in ("M5", "M15"):
        R = {}
        for f in sorted(W.glob(f"find_{tf}_*.pkl")): R.update(pickle.load(open(f, "rb")))
        B = A[tf]; seen = set()
        for n in range(1, len(B["h"]) + 1):
            for m in range(n, n - 24, -1):
                if m <= 60: break
                if m in R:
                    N, nm, a, b, c, d, su, sd = R[m]
                    if nm.endswith("三角") and (a, b, c, d) not in seen:
                        seen.add((a, b, c, d))
                        tris.append(dict(tf=tf, found=B["end"][n - 1], name=nm, u1=a, u2=b, d1=c, d2=d, su=su, sd=sd, width=N, m=m))
                    break
    tris.sort(key=lambda r: (r["found"], r["tf"] != "M5"))
    F = A["M5"]; e5 = F["end"]; c5 = F["c"]; atr5 = F["atr"]
    bars = {1: {}, -1: {}}
    for k, v in K["arr"].items():
        bars[1][k] = v; bars[-1][k] = (-v[0], -v[2], -v[1], -v[3])
    lev = {s: levels(bars[s], END0) for s in (1, -1)}
    sw = {1: swings(-F["l"]), -1: swings(F["h"])}
    rows = []
    for no, t in enumerate(tris, 1):
        B = A[t["tf"]]; e = B["end"]; h, l = B["h"], B["l"]
        a, b, c, d, su, sd = t["u1"], t["u2"], t["d1"], t["d2"], t["su"], t["sd"]
        U = lambda x: h[a] + su * (x - a); D = lambda x: l[c] + sd * (x - c)
        left = max(a, c); cross = left + (U(left) - D(left)) / (sd - su) if sd - su > 0 else np.inf
        row = dict(id=f"BL{no:04d}", 足=t["tf"], 見つけた時刻=str(t["found"])[:16], 呼び名=t["name"], 窓=t["width"],
                   上1時刻=str(e[a] - (5 if t["tf"] == "M5" else 15) * MIN)[:16], 上1値=h[a], 上2時刻=str(e[b] - (5 if t["tf"] == "M5" else 15) * MIN)[:16], 上2値=h[b],
                   下1時刻=str(e[c] - (5 if t["tf"] == "M5" else 15) * MIN)[:16], 下1値=l[c], 下2時刻=str(e[d] - (5 if t["tf"] == "M5" else 15) * MIN)[:16], 下2値=l[d],
                   上1番=a, 上2番=b, 下1番=c, 下2番=d, 交わる番号=cross)
        i = int(np.searchsorted(e5, t["found"], "right")); side = 0
        while i + 1 < len(e5):
            x1 = np.searchsorted(e, e5[i - 1], "right"); x2 = np.searchsorted(e, e5[i], "right")
            if x2 > cross: break
            if c5[i] - U(x1) >= 0.3 * atr5[i] - 1e-9 and c5[i + 1] > c5[i] + EPS and c5[i + 1] > U(x2) + EPS: side = 1
            elif D(x1) - c5[i] >= 0.3 * atr5[i] - 1e-9 and c5[i + 1] < c5[i] - EPS and c5[i + 1] < D(x2) - EPS: side = -1
            if side: break
            i += 1
        if side:
            j = int(np.searchsorted(mt, e5[i + 1], "left"))
            if j < len(mt):
                s = side; Te = mt[j]; entry = M["AskOpen"][j] if s == 1 else -M["BidOpen"][j]
                low = F["l"] if s == 1 else -F["h"]; m1low = M["BidLow"] if s == 1 else -M["BidHigh"]
                q = np.searchsorted(sw[s], np.searchsorted(e5, Te, "right") - 3, "right") - 1; sl = np.nan
                while q >= 0:
                    k = sw[s][q]; x = np.searchsorted(e, e5[k], "left")
                    ln = U(x) if s == 1 else -D(x)
                    if low[k] < ln - EPS:
                        i0 = np.searchsorted(mt, e5[k], "left"); i1 = np.searchsorted(mt, Te, "left")
                        sl = min(low[k], m1low[i0:i1].min() if i1 > i0 else np.inf) - PIP; break
                    q -= 1
                tp, kind = target(lev[s], bars[s]["M5"][3], END0, entry, Te)
                risk = abs(entry - sl); ratio = (tp - entry) / risk if risk > 0 else np.nan
                row.update(向き="買い" if s == 1 else "売り", 確かめ1本目=str(e5[i])[:16], 入る時刻_utc=str(Te)[:16], 入る値段=round(s * entry, 3),
                           損切り=round(s * sl, 3), 利確=round(s * tp, 3), 利確の種類=kind, 倍率=round(ratio, 2), 二倍以上="○" if tp - entry >= 2 * risk - EPS else "×")
        rows.append(row)
    p = H_ / "tables/step_fz7_blind_tri.csv.gz"; assert not p.exists()
    X = pd.DataFrame(rows); X.to_csv(p, index=False, compression="gzip")
    print(len(X), X["足"].value_counts().to_dict(), X["呼び名"].value_counts().to_dict(), int(X["向き"].notna().sum()))

if __name__ == "__main__":
    a = sys.argv[1]
    if a == "bars": load_bars()
    elif a == "find": find(int(sys.argv[2]), int(sys.argv[3]), tuple(sys.argv[4:]) or ("M5", "M15"))
    elif a == "out": out()
