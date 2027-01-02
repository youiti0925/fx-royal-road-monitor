"""実験。観測専用 / 売買未使用。FZ12: K36・K09・K40・K31 を、書き直した文(step_k36_rule / step_k09_k40_rule の W1〜W4)だけから作り直して step_gb3_cols と照らす。
勝ち負けは読まない。借りる物: step_fr6_cols の「戻りの始まり」だけ(W5 は作っていない)。使い方: run i n / join n"""
import pickle, sys
sys.dont_write_bytecode = True
from step_fz10_k40 import *

W2 = S / "fz12"
M1 = pickle.loads((S / "fz/m1.pkl").read_bytes()); M1t = np.asarray(M1["t"], "datetime64[ns]"); M1h = M1["BidHigh"]; M1l = M1["BidLow"]
assert M1t[-1] < LIM
m5 = B["M5"]; m15 = B["M15"]; MIN = np.timedelta64(1, "m")


# ---------- W2/W3 波 ----------
def flow(tf):
    x = B[tf]; o, h, l, c = (x[k] for k in "ohlc"); ph, pl = (set(v.tolist()) for v in SW[tf])
    L = []; d = 0; org = end = None; D = np.zeros(len(c), int); G = np.zeros(len(c), int)

    def add(k, q):                                   # k=+1 山, -1 谷
        v = h[q] if k > 0 else l[q]
        if L and L[-1][0] == k:
            if (v - L[-1][2]) * k > 0: L[-1] = (k, q, v)
        else: L.append((k, q, v))
    for i in range(len(c)):
        q = i - 5
        if q >= 0:
            a, b = q in ph, q in pl
            if a and b:
                if c[q] > o[q]: add(-1, q); add(1, q)
                elif c[q] < o[q]: add(1, q); add(-1, q)
            elif a: add(1, q)
            elif b: add(-1, q)
        if d == 0:
            P = next((p for p in reversed(L) if p[0] > 0), None); T_ = next((p for p in reversed(L) if p[0] < 0), None)
            if P and c[i] > P[2]: d = 1; org = int(np.argmin(l[:i + 1])); end = i
            elif T_ and c[i] < T_[2]: d = -1; org = int(np.argmax(h[:i + 1])); end = i
        elif d > 0:
            if h[i] > h[end]: end = i
            t = next((p for p in reversed(L) if p[0] < 0 and p[1] < end), None)
            if t and c[i] < t[2]: d = -1; org = end; end = org + int(np.argmin(l[org:i + 1]))
        else:
            if l[i] < l[end]: end = i
            t = next((p for p in reversed(L) if p[0] > 0 and p[1] < end), None)
            if t and c[i] > t[2]: d = 1; org = end; end = org + int(np.argmax(h[org:i + 1]))
        D[i] = d; G[i] = org if d else 0
    return D, G


FLOW = {tf: flow(tf) for tf in ("H4", "D")}


def in5(tf, k, T):
    """上の足 k の中の 5 分足の範囲(入る時刻まで)。"""
    x = B[tf]; a = int(np.searchsorted(m5["end"], x["end"][k - 1], "right")) if k > 0 else 0
    b = int(np.searchsorted(m5["end"], x["end"][k], "right")) if k < len(x["end"]) else len(m5["end"])
    return a, min(b, n_at(m5, T))


def wave(tf, T):
    """-> None か dict(s, a=始まり, ta, b=端, tb, kb=端の足, e5=端の 5 分足)"""
    x = B[tf]; n = n_at(x, T); s = int(FLOW[tf][0][n - 1])
    if s == 0: return None
    org = int(FLOW[tf][1][n - 1])
    ext = x["h"] if s > 0 else x["l"]; v5 = m5["h"] if s > 0 else m5["l"]
    kb = org + int(np.argmax(s * ext[org:n]))
    a5 = int(np.searchsorted(m5["end"], x["end"][n - 1], "right")); b5 = n_at(m5, T)
    if b5 > a5 and (s * v5[a5:b5]).max() > s * ext[kb]: kb = n
    i0, i1 = in5(tf, kb, T) if tf == "D" or kb == n or x["end"][kb] > m5["end"][0] else (0, 0)
    if i1 > i0:
        e5 = i0 + int(np.argmax(s * v5[i0:i1])); b = v5[e5]; tb = m5["end"][e5]
    else: e5 = None; b = ext[kb]; tb = x["end"][kb]
    # 始まり
    opp = x["l"] if s > 0 else x["h"]; o5 = m5["l"] if s > 0 else m5["h"]
    k0 = max(0, kb - 249); best = None; where = None
    for k in range(k0, kb):
        if best is None or s * (best - opp[k]) > 0: best = opp[k]; where = ("T", k)
    if e5 is not None:
        for j in range(i0, e5 + 1):
            if best is None or s * (best - o5[j]) > 0: best = o5[j]; where = ("5", j)
    else:
        if best is None or s * (best - opp[kb]) > 0: best = opp[kb]; where = ("T", kb)

    def time_of(val, wh):
        if wh[0] == "5": return m5["end"][wh[1]], wh[1]
        a_, b_ = in5(tf, wh[1], T)
        hit = np.flatnonzero(np.abs(o5[a_:b_] - val) < 1e-9)
        if len(hit): return m5["end"][a_ + hit[0]], a_ + int(hit[0])
        return x["end"][wh[1]], None
    ta, s5 = time_of(best, where)
    if s * (b - best) <= 0: return None
    if s5 is not None and s5 == e5:
        t0 = m5["end"][e5] - 5 * MIN; i = int(np.searchsorted(M1t, t0)); j = int(np.searchsorted(M1t, t0 + 5 * MIN))
        if j - i < 2: return None
        pe = i + int(np.argmax(M1h[i:j] if s > 0 else -M1l[i:j])); ps = i + int(np.argmin(M1l[i:j] if s > 0 else -M1h[i:j]))
        if not ps < pe: return None
    # 取り直し
    def seq():
        # 始まり〜端の値(時刻順): (高値, 安値, 時刻)
        t_first5 = m5["end"][0]
        if ta < t_first5:
            h4 = B["H4"]; p = int(np.searchsorted(h4["end"], ta, "left")); q = int(np.searchsorted(h4["end"], min(tb, t_first5), "right"))
            H_, L_, E_ = h4["h"][p:q], h4["l"][p:q], h4["end"][p:q]
        else: H_ = L_ = np.array([]); E_ = np.array([], "datetime64[ns]")
        p = int(np.searchsorted(m5["end"], ta, "right")); q = int(np.searchsorted(m5["end"], tb, "right"))
        if s5 is not None: p = s5 + 1
        return np.r_[H_, m5["h"][p:q]], np.r_[L_, m5["l"][p:q]], np.r_[E_, m5["end"][p:q]]
    H_, L_, E_ = seq()
    over = np.flatnonzero(s * ((H_ if s > 0 else L_) - b) > 0.03 + 1e-9)
    if len(over):
        k = over[-1] + 1
        if k >= len(E_): return None
        arr = L_ if s > 0 else H_
        j = k + int(np.argmin(s * arr[k:])); best = arr[j]; ta = E_[j]
        if s * (b - best) <= 0: return None
    return dict(s=s, a=float(best), ta=ta, b=float(b), tb=tb, kb=kb, e5=e5)


def pullback(tf, T, s, E):
    """-> (帯の下, 帯の上 か None, K40 で使えるか, K31 の答え, 理由, wave)"""
    w = wave(tf, T)
    if w is None or w["s"] != s: return None, None, False, "対象外", "向きが逆/波無し", w
    a, b = w["a"], w["b"]; size = s * (b - a); lo, hi = sorted((b - s * .5 * size, b - s * .618 * size))
    x = B[tf]; n = n_at(x, T); kb = w["kb"]
    void = bool(np.any(s * (b - x["c"][kb:n]) / size > .786 + 1e-9))
    short = (w["tb"] - w["ta"]) < np.timedelta64(4 if tf == "H4" else 24, "h")
    use = not void and not short
    if void: return lo, hi, use, "×", "失効", w
    if short: return lo, hi, use, "×", "短い", w
    L5 = m5["l"] if s > 0 else m5["h"]
    deep = None
    if w["e5"] is not None:
        e5 = w["e5"]; vals = np.r_[m5["c"][e5], L5[e5 + 1:n_at(m5, T)]]
        deep = vals.min() if s > 0 else vals.max()
    if deep is None or s * (b - deep) / size < .5 - 1e-9: return lo, hi, use, "×", "50%に届いていない", w
    atr_ = AT[tf][n - 1]; n15 = n_at(m15, T); N = 24 if tf == "H4" else 144
    touch = bool(np.any((m15["l"][n15 - N:n15] <= hi + EPS) & (m15["h"][n15 - N:n15] >= lo - EPS)))
    inb = lo - EPS <= E <= hi + EPS
    near = (E - hi) if s > 0 else (lo - E)
    if inb: return lo, hi, use, "○", "帯の中", w
    if near < 0: return lo, hi, use, "×", "抜けたまま", w
    if near > .5 * atr_ + EPS: return lo, hi, use, "×", "遠い", w
    if not touch: return lo, hi, use, "×", "触れが古い", w
    return lo, hi, use, "○", "返して近い", w


# ---------- K36(決め 47・50、段・代表・出入り) ----------
def stops_(g, n, lo, hi, first, upto_bb, cut=None):
    """-> 数えた回の最後の足の番号の列"""
    h, l, c = g["h"][:n], g["l"][:n], g["c"][:n]
    t = np.flatnonzero((h >= lo - Z - EPS) & (l <= hi + Z + EPS)); t = t[t >= first]
    if cut is not None: t = t[t > cut]
    if not len(t): return []
    side = np.where(c > hi + EPS, 1, np.where(c < lo - EPS, -1, 0)); nz = np.flatnonzero(side); out = []
    for v in np.split(t, np.flatnonzero(np.diff(t) >= 3) + 1):
        a, b = v[0], v[-1]
        i = int(np.searchsorted(nz, a, "left"))
        if not i or side[nz[i - 1]] != -1 or np.any(side[a:b + 1] == 1): continue
        j = int(np.searchsorted(nz, b, "right"))
        if j >= len(nz) or side[nz[j]] != -1: continue
        if a < upto_bb and nz[j] < upto_bb: out.append(int(b))
    return out


def judge2(s, lo, hi, q0, tfb, T, look, now):
    g = MB["H1", s]; n = n_at(g, T); a_s = AT["H1"]; c = g["c"][:n]
    conf = B[tfb]["end"][q0 + 5]; nb = n_at(B[tfb], T)
    first = int(np.searchsorted(g["end"], B[tfb]["end"][max(0, nb - look)], "left"))
    back = np.flatnonzero(c < lo - Z - EPS); cand = with_back(known("M5", "H1", s, lo, hi, conf, T) if False else known("M5", "H1", s, hi, conf, T), back)
    R = dict(ans="×", stage=0, tb=None, st=[], bb=None)
    if not cand:
        st = stops_(g, n, lo, hi, first, n)
        if len(st) >= 2: R.update(stage=2, st=st, bb=n)
        return R
    newest = max(x[2] for x in cand)
    tb, bb = min(((t, b) for t, b, k in cand if k == newest), key=lambda x: (x[1], x[0]))
    rets = []
    for t_, pbb, _ in cand:
        if t_ < tb:
            i = int(np.searchsorted(back, pbb, "left"))
            if i < len(back) and back[i] < bb: rets.append(back[i])
    st = stops_(g, n, lo, hi, first, bb, int(max(rets)) if rets else None)
    R.update(tb=tb, st=st, bb=bb)
    if len(st) < 2: R["stage"] = 1; return R
    sup = support(g, a_s, n, lo, hi, bb)
    ans = "まだ" if sup is None else "○"
    if np.any(c[(sup if sup is not None else bb) + 1:] < lo - Z - EPS) or now < lo - Z - EPS: ans = "×"
    atr_now = a_s[n - 1]
    seg = c[-120:]; v = np.where(seg > hi + atr_now + EPS, 1, np.where(seg < lo - atr_now - EPS, -1, 0)); v = v[v != 0]
    if len(v) and int((v[1:] != v[:-1]).sum()) >= 4: ans = "×"
    if hi - lo > AT["H4"][n_at(B["H4"], T) - 1] + EPS: ans = "×"
    if ans == "○" and now - hi > atr_now + EPS: ans = "×"
    if ans != "×":
        opp = [x for x in with_back(known("M5", "H1", -s, -lo, conf, T), np.flatnonzero(c > hi + Z + EPS)) if x[0] > tb]
        if opp:
            before, ans = ans, "×"
            ot, obb, _ = max(opp, key=lambda x: x[0])
            again = [x for x in cand if x[0] > ot]
            if again and before == "○":
                t2, b2, _ = min(again, key=lambda x: (x[1], x[0]))
                st2 = stops_(g, n, lo, hi, max(first, obb), b2)
                if len(st2) >= 2:
                    s2 = support(g, a_s, n, lo, hi, b2)
                    if s2 is not None and not np.any(c[s2 + 1:] < lo - Z - EPS) and not now < lo - Z - EPS:
                        ans = before; R.update(tb=t2, st=st2, bb=b2)
    R["ans"] = ans; R["stage"] = 5 if ans == "○" else 4 if ans == "まだ" else 3
    return R


def inout(s, lo, hi, st, bb, T):
    if len(st) < 2 or bb is None: return None
    g = MB["H1", s]; n = n_at(g, T); c = g["c"][st[1] + 1:min(bb, n)]
    cnt = 0; out = False
    for v in c:
        if v > hi + EPS: out = True
        elif v < lo - EPS and out: cnt += 1; out = False
    return cnt


def k36_(T, s, E):
    now = m5["c"][n_at(m5, T) - 1]; h4a = AT["H4"][n_at(B["H4"], T) - 1]; res = []
    for tf, look in (("H4", 600), ("H1", 240)):
        for lo, hi, q in make_bands(tf, T, look):
            if not (max(lo - now, now - hi, 0) <= h4a + EPS and (now >= lo - EPS if s > 0 else now <= hi + EPS)): continue
            L, U = (lo, hi) if s > 0 else (-hi, -lo)
            R = judge2(s, L, U, q, tf, T, look, s * now)
            R.update(tf=tf, lo=lo, hi=hi, dist=round(max(lo - E, E - hi, 0), 6), io=inout(s, L, U, R["st"], R["bb"], T)); res.append(R)
    if not res: return "×", None, res
    ok = [r for r in res if r["ans"] == "○"]
    if ok: return "○", min(ok, key=lambda r: (r["dist"], r["hi"] - r["lo"])), res
    ans = "まだ" if any(r["ans"] == "まだ" for r in res) else "×"
    return ans, min(res, key=lambda r: (-r["stage"], r["dist"])), res


# ---------- W4 戻りの先 ----------
def sw5():
    out = []
    for v in (m5["h"], -m5["l"]):
        mx = pd.Series(v).rolling(5, center=True).max().values
        out.append(np.flatnonzero(v >= mx))
    return out


SW5 = sw5()


def own_low_ok(j, s, after):
    t0 = m5["end"][j] - 5 * MIN; i = int(np.searchsorted(M1t, t0)); k = int(np.searchsorted(M1t, t0 + 5 * MIN))
    if k - i < 2: return False
    hi_ = int(np.argmax(M1h[i:k] if s > 0 else -M1l[i:k])); lo_ = int(np.argmin(M1l[i:k] if s > 0 else -M1h[i:k]))
    return lo_ > hi_ if after else lo_ < hi_


def base(T, s):
    n = n_at(m5, T); P = SW5[0] if s > 0 else SW5[1]
    H_ = m5["h"] if s > 0 else -m5["l"]; L_ = m5["l"] if s > 0 else -m5["h"]; C = s * m5["c"]
    P = P[(P >= n - 500) & (P <= n - 3)]
    if not len(P): return None
    j = None; last = None
    q = int(P[-1])
    if n - 1 - q >= 2 and C[n - 1] > H_[q]:
        ks = [k for k in range(q, n) if k != q or own_low_ok(q, s, True)]
        j = min(ks, key=lambda k: L_[k]); last = n - 1
    else:
        for i in range(len(P) - 1, 0, -1):
            p, t = int(P[i - 1]), int(P[i])
            if H_[t] > H_[p] and t - p >= 2:
                ks = [k for k in range(p, t + 1) if (k != p or own_low_ok(p, s, True)) and (k != t or own_low_ok(t, s, False))]
                j = min(ks, key=lambda k: L_[k]); last = t
                break
    if j is None: return None
    if np.any(C[last + 1:n] < L_[j]): j = j + int(np.argmin(L_[j:n]))
    return int(j)


# ---------- 行 ----------
def one(r, start):
    i = r.id; T = np.datetime64(r.入る時刻_utc[:16], "ns"); s = 1 if r.向き == "買い" else -1; E = float(r.入る値段)
    ans36, rep, res = k36_(T, s, E)
    o = dict(id=i, 形=r.形, 組=r.組_合わせ, K36=ans36, n_ok=sum(x["ans"] == "○" for x in res), n=len(res))
    if rep: o.update(lo=rep["lo"], hi=rep["hi"], tf=rep["tf"], tb=str(rep["tb"])[:16] if ans36 == "○" else "", io=rep["io"], nst=len(rep["st"]), stage=rep["stage"])
    P4 = pullback("H4", T, s, E); PD = pullback("D", T, s, E)
    o.update(K31=P4[3], K31r=P4[4], dpull=PD[3], dpullr=PD[4], plo=P4[0], phi=P4[1])
    w = P4[5]
    if w and w["s"] == s: o.update(wa=w["a"], wta=str(w["ta"])[:16], wb=w["b"], wtb=str(w["tb"])[:16])
    now = m5["c"][n_at(m5, T) - 1]; atr4 = AT["H4"][n_at(B["H4"], T) - 1]
    roles4 = [(x["lo"], x["hi"]) for x in res if x["ans"] == "○" and x["tf"] == "H4"]
    droles = d_roles(T, s); l4 = h4_lines(T); ld = d_lines(T)
    n = n_at(m5, T); j = base(T, s)
    o["base"] = "" if j is None else str(m5["end"][j])[:16]
    hit4 = []; hitd = []; hr4 = []; hrd = []
    if j is not None:
        lo_, hi_ = m5["l"][j:n], m5["h"][j:n]; tip = lo_.min() if s > 0 else hi_.max()

        def line(v): return s * (now - v) >= -EPS and (bool(np.any((lo_ <= v + EPS) & (hi_ >= v - EPS))) or abs(tip - v) <= .25 * atr4 + EPS)

        def band(a, b): return s * (now - (a if s > 0 else b)) >= -EPS and (bool(np.any((lo_ <= b + EPS) & (hi_ >= a - EPS))) or a - .25 * atr4 - EPS <= tip <= b + .25 * atr4 + EPS)
        hit4 = sorted(v for v in l4 if line(v)); hitd = sorted(v for v in ld if line(v))
        hr4 = [z for z in roles4 if band(*z)]; hrd = [z for z in droles if band(*z)]
    o.update(l4=" ".join(f"{v:.3f}" for v in hit4), ld=" ".join(f"{v:.3f}" for v in hitd), hr4=len(hr4), hrd=len(hrd), n_dr=len(droles))
    o["K09"] = "○" if hit4 or hitd or hr4 or hrd or P4[3] == "○" or PD[3] == "○" else "×"
    # K40
    if not start.get(i, ""):
        o.update(K40="まだ" if r.形 in ("c", "c_cf") else "×", name="", t=""); return o
    zones = []

    def add(lo, hi, name, line=None): zones.append((lo, hi, name, line if line is not None else (lo if s > 0 else hi)))
    if P4[2]: add(P4[0], P4[1], "4時間足の戻りの帯")
    if PD[2]: add(PD[0], PD[1], "日足の戻りの帯")
    for v in l4: add(v - Z, v + Z, "4時間足の線", v)
    for lo, hi in roles4: add(lo - Z, hi + Z, "役割が変わった4時間足の帯")
    for v in ld: add(v - Z, v + Z, "日足の山谷", v)
    for lo, hi in droles: add(lo, hi, "日足の役割が変わった帯")
    t0 = np.datetime64(start[i][:16], "ns"); a = int(np.searchsorted(m5["end"], t0, "left"))
    bars_ = [("M5", k) for k in range(a, n)]
    if a < len(m5["end"]):
        a2 = int(np.searchsorted(m15["end"], m5["end"][a], "left")); bars_ += [("M15", k) for k in range(a2, n_at(m15, T))]
    hit = []
    if zones:
        zl = np.array([z[0] for z in zones]); zh = np.array([z[1] for z in zones]); ze = np.array([z[3] for z in zones])
        for tf, k in bars_:
            x = B[tf]
            m = (x["l"][k] <= zh + EPS) & (x["h"][k] >= zl - EPS) & (s * (now - ze) >= -EPS) & (s * (x["c"][k] - ze) >= -EPS)
            if not m.any() or not kind_ok(0, x, A5 if tf == "M5" else A15, k, s): continue
            tip = x["l"][k] if s > 0 else x["h"][k]
            for z in np.flatnonzero(m): hit.append((x["end"][k], -abs(tip - (zl[z] + zh[z]) / 2), zones[z][2], zones[z][0], zones[z][1]))
    best = max(hit, key=lambda h: (h[0], h[1])) if hit else None
    o.update(K40="○" if best else "×" if zones else "分からない", name=best[2] if best else "", t=str(best[0])[:16] if best else "")
    return o


def main(i0, n):
    M = rd("step_dw7_main"); start = rd("step_fr6_cols").set_index("id")["戻りの始まり"]
    out = [one(r, start) for r in M.iloc[i0::n].itertuples()]
    (W2 / f"r_{i0}.pkl").write_bytes(pickle.dumps(out))


if __name__ == "__main__":
    if sys.argv[1] == "run": main(int(sys.argv[2]), int(sys.argv[3]))
