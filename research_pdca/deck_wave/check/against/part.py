"""点検の土台: 一覧の読み込み、向き、戻しの深さ、数え方。study のコードは import しない。成績は計算しない。
足と向きは ../ground/mine.py(点検役の物)。1分足から自分で作った足。"""
import sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent / "long")]
from mk_long import *
DW = HERE.parents[1]; DAYS, WEEKS = 873, 177; LADS = ("H4-M15", "H1-M15", "H1-M5", "M15-M5", "M15-M1"); FR = {"大4h>15m": LADS[:1], "大2組": LADS[:2], "小5分2組": LADS[2:4], "小1分も3組": LADS[2:]}
ok = lambda d: d[(d.pull_over == 0) & (d.news == 0) & (d.fall == 0) & (d.band == 0) & (d.rr_top >= 2)]


def lists(G):
    """study の一覧(中身は前の点検と rebuild2.py で確かめた)。"""
    o = {}
    for l in LADS:
        b = pd.read_pickle(G / f"c3/USDJPY_{l}_base.pkl"); s = pd.read_pickle(G / f"slant/USDJPY_{l}_ltf.pkl"); t = pd.read_pickle(G / f"tri/USDJPY_{l}_base.pkl"); z = pd.read_pickle(G / f"long2/USDJPY_{l}_both_m039_07.pkl")
        o["元", l] = ok(b[b.method.isin(["reversal", "line_htf", "cont_pull"])]).assign(opp_ret=lambda x: x.opp); o["斜め", l] = ok(s[(s.period == 60) & (s.reading == "first") & (s.group == "A")])
        o["near", l] = ok(t[(t.group == "A") & (t.first_plain == 1)]).assign(opp_ret=lambda x: x.opp); o["long2", l] = ok(z[z.group == "A"]).assign(opp_ret=lambda x: x.opp)
    return {k: v.assign(lad=k[1], src=k[0])[["src", "lad", "side", "time", "i", "opp", "opp_ret", "target", "top_i"] + [c for c in ("fib_last", "fib_big") if c in v]] for k, v in o.items()}


def legs(b, st):
    """足ごとの (波の始まりの山谷, 波の端)。向き st の足で、端 = その向きが始まる波の一番先、始まり = 端より前で確定した最後の谷(売りは山)。素直に1本ずつ。"""
    n = len(b.c); P = {1: M.peaks(-b.l, 5), -1: M.peaks(b.h, 5)}; far = np.full(n, -1); at = np.full(n, -1); e = 0; prev = 0
    for i in range(n):
        s = int(st[i])
        if s == 0: continue
        v = b.h if s > 0 else -b.l
        if s != prev: e = i if prev == 0 else e + int(np.argmax(v[e:i + 1]))      # 変わった時: 前の端から今までの一番先
        elif v[i] > v[e]: e = i
        prev = s; p = P[s]; q = p[(p < e) & (p + 5 <= i)]; far[i] = e; at[i] = q[-1] if len(q) else -1
    return at, far


class Rec:
    def __init__(self, W): self.W = W; self.g = {tf: legs(W.F[tf], W.ST[tf]) for tf in ("H4", "H1", "M15")}
    def __call__(self, x):
        W = self.W; ht, lt = x.lad.split("-"); s = 1 if x.side == "long" else -1; L = W.F[lt]; e = int(x.i); T = L.end[e]; r = {}
        for tf in ("H1", "H4", "D", "W"): n = int((W.F[tf].end <= T).sum()) if tf in "DW" else int(np.searchsorted(W.F[tf].end, T, side="right")); r[tf] = s * int(W.ST[tf][n - 1]) if n else 0
        H = W.F[ht]; j = int(np.searchsorted(H.end, T, side="right")) - 1; r["depth"] = np.nan
        if W.ST[ht][j] == s:
            at, far = (int(q[j]) for q in self.g[ht])
            if at >= 0:
                end = H.h[far] if s > 0 else -H.l[far]; st = H.l[at] if s > 0 else -H.h[at]; hi, lo = (L.h, L.l) if s > 0 else (-L.l, -L.h); a, b = np.searchsorted(L.t, [H.t[far], H.end[far]]); top = a + int(np.argmax(hi[a:b])); w = lo[top + 1:e + 1]; deep = w.min() if len(w) else s * L.c[e]
                if end > st: r.update(depth=(end - deep) / (end - st), now=(end - s * L.c[e]) / (end - st), beyond=hi[top + 1:e + 1].max() > end if e > top else False, bars=j - far, legbars=far - at, atr=(end - st) / H.a[j], leg_end=s * end, leg_start=s * st)
        return r


def tab(R0, d): return pd.concat([d.reset_index(drop=True), pd.DataFrame([R0(x) for x in d.itertuples()])], axis=1)


def linked(d):
    """同じ押しの底か戻りの底でつながる物は1つの機会。"""
    par = {}
    def f(x):
        while par.setdefault(x, x) != x: x = par[x]
        return x
    for s, a, b in zip(d.side, d.opp, d.opp_ret): par[f((s, a))] = f((s, b))
    return len({f((s, a)) for s, a in zip(d.side, d.opp)})


def n(d, big): u = d.sort_values("time", kind="stable").drop_duplicates(["side", "time"]); k = linked(u); return f"入り {len(u)} 機会 {k} = {k / (WEEKS if big else DAYS):.2f}/{'週' if big else '日'}"
