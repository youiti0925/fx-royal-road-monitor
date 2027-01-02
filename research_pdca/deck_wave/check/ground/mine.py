"""根拠の列を自分の作りで作り直す。study の code と big_wave の lines.py は import しない(../m1/base.py と ../repair/recheck.py は点検役の物)。
判断の足より後は見ない。勝ち負けは計算しない。"""
import os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1"); sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "m1"))
import base as B
import numpy as np, pandas as pd
R = B.R
SG = lambda v: int(v > 0) - int(v < 0)


def big_frame(m, tf):
    """日足・週足。ニューヨーク17時で区切る。週足は月曜から5日。"""
    loc = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h"); key = loc.dt.normalize()
    if tf == "W": key = key - pd.to_timedelta(loc.dt.dayofweek, unit="D")
    g = m.groupby(key).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")); b = R.Bars()
    utc = lambda x: (pd.DatetimeIndex(x) - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
    b.t, b.end = utc(g.index), utc(g.index + pd.Timedelta(days=1 if tf == "D" else 5)); b.o, b.h, b.l, b.c = (g[k].values.astype(float) for k in "ohlc")
    a = np.full(len(g), np.nan); x = b.h[0] - b.l[0]
    for i in range(1, len(g)):
        x = x * 13 / 14 + (max(b.h[i], b.c[i - 1]) - min(b.l[i], b.c[i - 1])) / 14
        if i >= 13: a[i] = x
    b.a = a; return b


def peaks(v, k):
    """左より高く、右以上の山(左右k本)。"""
    n = len(v); w = np.lib.stride_tricks.sliding_window_view(v, 2 * k + 1); return np.nonzero((w[:, :k].max(1) < v[k:n - k]) & (w[:, k + 1:].max(1) <= v[k:n - k]))[0] + k


def ema(c, n):
    x = np.empty(len(c)); x[0] = c[0]; g = 2 / (n + 1)
    for i in range(1, len(c)): x[i] = x[i - 1] + g * (c[i] - x[i - 1])
    return x


class World:
    def __init__(self, tmp):
        self.m, F, ST = B.get(tmp); self.F, self.ST = F, ST
        for tf in ("D", "W"): F[tf] = big_frame(self.m, tf); ST[tf] = R.trend(F[tf])
        f = Path(tmp) / "m1_check_state.npy"      # 1分足の向きは長いので置いて使い回す
        if f.exists(): ST["M1"] = np.load(f)
        else: ST["M1"] = fast_trend(F["M1"]); np.save(f, ST["M1"])
        self.V = {(s, tf): R.flip(b, s) for tf, b in F.items() for s in (1, -1)}
        # 山谷は元の向きで決めた「先の足」の規則が売りでも同じになる(左は厳しく、右は同じ値も可)
        self.P = {(s, tf, k): (peaks(b.h, k), peaks(-b.l, k)) for (s, tf), b in self.V.items() for k in (3, 5)}
        self.I = {}
        self.mem = {}

    def ind(self, tf):
        if tf not in self.I:
            c = self.F[tf].c; mac = ema(c, 12) - ema(c, 26); self.I[tf] = (ema(c, 25), mac, mac - ema(mac, 9))
        return self.I[tf]

    def lines(self, s, tf, n, role, period=250, tol=.3):
        """支える線(role=1)か抑える線(role=-1)の候補全部。[(傾き, 端a, 端b, 端aの値, 間のタッチ, 端bより後のタッチ, 今の値)]"""
        key = (s, tf, n, role, period, tol)
        if key in self.mem: return self.mem[key]
        b = self.V[s, tf]; v = b.l if role > 0 else -b.h; f = max(0, n - period); x0 = f + int(np.argmin(v[f:n])); p = self.P[s, tf, 3][1 if role > 0 else 0]
        lo = f if n - 253 > 0 else max(f, 3); p = p[(p >= lo) & (p + 3 <= n - 1) & (p > x0)]; w = tol * b.a[n - 1]; out = []
        if n < 26 or not np.isfinite(w): self.mem[key] = None; return None
        for q in p:
            if q - x0 < 20: continue
            g = (v[q] - v[x0]) / (q - x0); gap = v[p] - (v[x0] + g * (p - x0)); near = (np.abs(gap) <= w) & (p != q)
            out.append(dict(g=g, a=x0, b=int(q), ya=v[x0], mid=[int(z) for z in p[near & (p < q)]], late=[int(z) for z in p[near & (p > q)]], good=int((near & (gap >= 0)).sum()), now=v[x0] + g * (n - 1 - x0)))
        self.mem[key] = out; return out


def fast_trend(b, k=5):
    """recheck.trend と同じ決まり。1分足用に山谷の探しだけ速くした。"""
    n = len(b.c); PH, PL = peaks(b.h, k), peaks(-b.l, k); st = np.zeros(n, np.int8); s = e = 0; ih = il = 0; h, l, c = b.h.tolist(), b.l.tolist(), b.c.tolist(); PHl, PLl = PH.tolist(), PL.tolist()
    from bisect import bisect_left
    for i in range(n):
        while ih < len(PHl) and PHl[ih] + k <= i: ih += 1
        while il < len(PLl) and PLl[il] + k <= i: il += 1
        if s == 0:
            if ih and c[i] > h[PHl[ih - 1]]: s, e = 1, i
            elif il and c[i] < l[PLl[il - 1]]: s, e = -1, i
        elif s == 1:
            if h[i] > h[e]: e = i
            q = min(bisect_left(PLl, e), il) - 1
            if q >= 0 and c[i] < l[PLl[q]]: s, e = -1, e + int(np.argmin(b.l[e:i + 1]))
        else:
            if l[i] < l[e]: e = i
            q = min(bisect_left(PHl, e), ih) - 1
            if q >= 0 and c[i] > h[PHl[q]]: s, e = 1, e + int(np.argmax(b.h[e:i + 1]))
        st[i] = s
    return st


def cname(L, i):
    o, h, l, c = L.o[i], L.h[i], L.l[i], L.c[i]; b = c - o
    if b <= 0: return ""
    if o - l >= 2 * b and h - c <= b: return "ピンバー"
    if L.c[i - 1] < L.o[i - 1] and c >= L.o[i - 1] and o <= L.c[i - 1]: return "包み足"
    return "大陽線" if b >= L.a[i - 1] and h - c <= b else ""


def flipzones(H, n, pk):
    out = []; pk = [int(q) for q in pk if q >= max(n - 250, 3) and q + 3 <= n - 1]; c, h, l, a = H.c, H.h, H.l, H.a
    for x, q in enumerate(pk):
        for r in pk[x + 1:]:
            if abs(h[q] - h[r]) > .5 * a[min(r + 3, n - 1)]: continue
            lo, hi = sorted((h[q], h[r]))
            if c[q:r + 1].max() > hi: continue
            u = next((u for u in range(r + 1, n) if c[u] >= hi + a[u]), None)
            if u is None or c[u + 1:n].size and c[u + 1:n].min() < lo: continue
            if any(l[z] <= hi + .5 * a[z] and l[z] >= lo - .5 * a[z] and c[z] > hi for z in range(u + 1, n)): out.append((lo, hi))
    return out


def row(W, x, shape):
    s = 1 if x.side == "long" else -1; ht, lt = x.ladder.split(">"); H, L = W.V[s, ht], W.V[s, lt]; e, top, low, br = int(x.i), int(x.top_i), int(x.low_i), int(x.break_i)
    T = L.end[e]; en, sp, lv = s * x.entry, s * x.stop, s * x.line; a = L.a[e]; N = {tf: int(np.searchsorted(W.F[tf].end, T, side="right")) for tf in ("W", "D", "H4", "H1", lt, ht)}
    n = N[ht]; j = n - 1; pull, peak = L.l[low], L.h[top]; r = {}; dr = {}; form = {}
    for name, tf in (("W", "W"), ("D", "D"), ("H4", "H4"), ("H1", "H1"), ("ltf", lt), ("own", ht)):
        k = N[tf]; b = W.F[tf]; d = int(W.ST[tf][k - 1]) * s if k else 0; dr[name] = d
        P, Q = W.P[1, tf, 5]; P, Q = P[P + 5 <= k - 1], Q[Q + 5 <= k - 1]
        if min(len(P), len(Q)) < 2: sw, f = "", None
        else:
            u, v = b.h[P[-1]] > b.h[P[-2]], b.l[Q[-1]] > b.l[Q[-2]]; sw = ("HH" if u else "LH") + "/" + ("HL" if v else "LL"); f = 1 if u and v else -1 if not u and not v else 0
        form[name] = 0 if f is None else f * s
        if name != "own": r.update({f"dir_{name}_now": "不下上"[(0, 2, 1)[d * s]] + ("明" if d == 0 else ""), f"swing_{name}": sw, f"struct_{name}": "不明" if f is None else "レンジ" if f == 0 else "上" if f > 0 else "下", f"struct_{name}_side": form[name]})
    r.update(htf_dow_side=dr["own"], htf_struct_side=form["own"], atr_ltf=a, atr_htf=H.a[j])
    for tag, tf in (("htf", ht), ("ltf", lt)):
        k = N[tf]; up, dn = W.lines(s, tf, k, 1), W.lines(s, tf, k, -1); keep = lambda z: [q for q in z or [] if len(q["mid"]) + len(q["late"]) >= 2]
        U, D = keep(up), keep(dn); steep = lambda z: min((q for q in z if abs(q["g"]) == max(abs(y["g"]) for y in z)), key=lambda q: q["b"]) if z else None
        u, d = steep(U), steep(D); b = W.V[s, tf]
        r[f"slant_{tag}"] = int(u is not None and u["now"] <= en); r[f"slant_{tag}_value"] = s * u["now"] if u else np.nan
        cut = False
        if u:
            z = np.arange(u["a"] + 1, k); y = u["ya"] + u["g"] * (z - u["a"]); cut = bool(np.any((np.minimum(b.o[z], b.c[z]) < y) & (np.maximum(b.o[z], b.c[z]) > y)))
        r[f"slant_{tag}_body"] = int(cut); r[f"slant_{tag}_rule_n"] = len(U) + len(D); r[f"slant_{tag}_kept_n"] = (u is not None) + (d is not None)
        # 抑える線は符号を戻す: 傾き -g、値 -now
        r[f"converging_{tag}"] = int(u is not None and d is not None and u["g"] > -d["g"] and u["now"] < en < -d["now"])
    z = W.mem.setdefault(("z", s, ht, n), None)
    if z is None: z = W.mem["z", s, ht, n] = flipzones(H, n, W.P[s, ht, 3][0])
    hit = lambda w: [q for q in z if q[0] - w <= pull <= q[1] + w]; wd = hit(.5 * H.a[j]); r["axis_c"] = int(bool(wd)); r["axis_c_narrow"] = int(bool(hit(.5 * a)))
    if wd: q = min(wd, key=lambda q: abs(sum(q) / 2 - pull)); r["flip_lo"], r["flip_hi"] = sorted((s * q[0], s * q[1]))
    else: r["flip_lo"] = r["flip_hi"] = np.nan
    # フィボ
    own = int(np.sum(H.t <= L.t[top])) - 1; end = min(own, j); lows = [H.l[q] for q in range(max(0, own - 249), end + 1)]; q0 = [q for q in W.P[s, ht, 5][1] if q < own and q + 5 <= j]; lows2 = [H.l[q] for q in range(q0[-1], end + 1)] if q0 else []
    if own > j: t = [L.l[q] for q in range(int(np.searchsorted(L.t, H.end[j])), top + 1)]; lows += t; lows2 = lows2 + t if q0 else []
    rt = lambda z: (peak - pull) / (peak - min(z)) if z and peak > min(z) else np.nan
    r["fib_big_now"], r["fib_last_now"], r["fib_start"], r["fib_end"] = rt(lows), rt(lows2), s * min(lows), s * peak
    r["axis_a"], r["axis_a_reached"], r["axis_a_last"], r["axis_b"] = int(.5 <= r["fib_big_now"] <= .618), int(r["fib_big_now"] >= .5), int(.5 <= r["fib_last_now"] <= .618), int(shape); r["axes"] = r["axis_a"] + r["axis_b"] + r["axis_c"]
    # 壁
    w = []
    for tf in ("D", "W"):
        b, k = W.V[s, tf], N[tf]
        w += [(b.h[q], tf) for q in W.P[s, tf, 5][0] if q + 5 <= k - 1 and b.h[q] > en and not np.any(b.c[q + 1:k] > b.h[q])]
    wp, wt = min(w) if w else (np.inf, ""); aD = W.F["D"].a[N["D"] - 1] if N["D"] else np.nan; r["wall_line"] = s * wp if w else np.nan; r["wall_line_tf"] = wt; r["atr_d"] = aD
    for tag, st in (("line", 0), ("r1", 1.), ("r10", 10.)):
        p = min(wp, np.floor(en / st) * st + st) if st else wp
        for t2, A in (("atrD", aD), ("atrE", a)): d = (p - en) / A; r[f"wall_{tag}_dist_{t2}"] = d if np.isfinite(d) else np.nan; r[f"wall_{tag}_{t2}"] = int(d <= 3)
    cd = cname(L, e); pin = any(cname(L, u) == "ピンバー" and L.l[u] <= pull + .5 * a for u in range(max(low - 1, 1), e + 1)); ag = L.h[e] - max(L.o[e], L.c[e]) > abs(L.c[e] - L.o[e]); E, M, G = W.ind(lt)
    ma = SG(E[e] - E[e - 5]) * s; z0, z1 = SG(M[e]) * s, SG(G[e] - G[e - 1]) * s; osc = z0 if z0 == z1 else 0; act = bool(cd) or pin; r.update(candle_now=cd, pin_near_low=int(pin), against_wick=int(ag), ind_ma=ma, ind_osc=osc)
    line = bool(wd) or r["slant_htf"] or r["slant_ltf"]; hi = [dr[k] for k in ("W", "D", "H4", "H1")]
    it = {"上位足方向": -1 if min(hi) < 0 else max(hi), "ダウ構造": form["own"], "サポレジ": 0, "チャートパターン": int(shape), "ローソク足反応": 1 if act else -int(ag), "インジケーター": SG(ma + osc), "ファンダメンタルズ": 0, "リスク位置": 1 if x.rr_top >= 2 else -1}
    for t, c in (("", "wall_r1_atrE"), ("_D", "wall_r1_atrD")):
        it["サポレジ"] = -1 if r[c] else int(bool(line)); v = list(it.values()); nv = [q for k, q in it.items() if k != "インジケーター"]
        r.update({f"e{t}_agree": v.count(1), f"e{t}_disagree": v.count(-1), f"e{t}_unknown": v.count(0), f"e{t}_agree_noind": nv.count(1), f"e{t}_disagree_noind": nv.count(-1)})
        if t: r["item_D_サポレジ"] = it["サポレジ"]
        else: r.update({f"item_{k}": q for k, q in it.items()})
    q = dict(q1_trend=dr["own"] != 0, q2_line=line, q3_agree=dr["own"] == 1 and dr["ltf"] == 1, q5_action=act or bool(wd), q6_stop=en > sp); r.update({k: int(bool(v)) for k, v in q.items()}); r.update(q4_indicator=int(ma == 1), six_block=int(not all(q.values())), q1_trend_struct=int(form["own"] != 0))
    f = dict(five_dow=dr["own"] == 1, five_line=line, five_ma=ma == 1, five_osc=osc == 1, five_action=act); r.update({k: int(bool(v)) for k, v in f.items()}); r["five"] = sum(int(bool(v)) for v in f.values()); r["five_noind"] = r["five_dow"] + r["five_line"] + r["five_action"]
    r["entry_strategy_now"] = "breakout" if x.etype == "break" else "retest"; r["ret_from_high_atr"] = r["ret_past_neck_atr"] = np.nan
    if x.etype != "break" and e > br: u = br + int(np.argmax(L.h[br:e + 1])); r["ret_from_high_atr"] = (L.h[u] - L.l[u:e + 1].min()) / a; r["ret_past_neck_atr"] = abs(L.l[br + 1:e + 1].min() - lv) / a
    return r


def entries(W, C, lad, methods):
    ds, _ = B.gated(C, lad, W.F, W.ST, R.news_times()); d = pd.DataFrame(B.union([ds], methods)).drop(columns="Index"); sh = ds[ds.keep & ds.method.isin(["reversal", "cont_pull"])]
    d["shape"] = [k in set(zip(sh.side, sh.time)) for k in zip(d.side, d.time)] if len(d) < 1000 else pd.MultiIndex.from_arrays([d.side, d.time]).isin(pd.MultiIndex.from_arrays([sh.side, sh.time])); return d


def table(W, d): return pd.concat([d.reset_index(drop=True), pd.DataFrame([row(W, x, x.shape_) for x in d.rename(columns={"shape": "shape_"}).itertuples()]).add_prefix("my_")], axis=1)
