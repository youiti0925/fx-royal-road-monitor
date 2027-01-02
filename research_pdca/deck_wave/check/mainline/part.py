"""本筋の点検の土台。一覧の読み込み、向き、3つの深さ、型の大きさ、K27、数え方を自分で作る。
study の code は import しない(../against/part.py と、その下の部品は点検役の物)。判断の足より後は見ない。成績は計算しない。"""
import sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "against"))
import importlib.util
_s = importlib.util.spec_from_file_location("apart", Path(__file__).resolve().parents[1] / "against/part.py"); AP = importlib.util.module_from_spec(_s); _s.loader.exec_module(AP)
from mk_long import *
HERE = Path(__file__).resolve().parent; DW = HERE.parents[1]; DAYS, WEEKS = 873, 177; SRC = ("元", "斜め", "near", "long2"); linked, ok = AP.linked, AP.ok
LADS = ("H4-M15", "H1-M15", "H1-M5", "M15-M5", "M15-M1", "M5-M1")
FR = {"大4h>15m": LADS[:1], "大1h>15m": LADS[1:2], "大2組": LADS[:2], "小5分2組": LADS[2:4], "小15m>1m": LADS[4:5], "小5m>1m": LADS[5:], "小1分2組": LADS[4:]}
KEEP = ["src", "lad", "side", "time", "etype", "method", "pattern", "entry", "stop", "target", "rr_top", "i", "top_i", "low_i", "opp", "opp_ret", "fib_big", "p_A", "p_Hd", "p_N", "p_N2", "p_R", "break_i", "brk_i", "q_h1", "q_h2", "q_l1", "q_l2", "height_pips", "shape_over_pull"]


def lists(G):
    o = {}
    for l in LADS:
        z = l == "M5-M1"; m = G / "m51"; b = pd.read_pickle(G / f"c3/USDJPY_{l}_base.pkl"); s = pd.read_pickle((m if z else G / "slant") / f"USDJPY_{l}_ltf.pkl"); t = pd.read_pickle(m / f"USDJPY_{l}_tri.pkl" if z else G / f"tri/USDJPY_{l}_base.pkl"); g = pd.read_pickle(m / f"USDJPY_{l}_long2.pkl" if z else G / f"long2/USDJPY_{l}_both_m039_07.pkl")
        for k, d in (("元", b[b.method.isin(["reversal", "line_htf"])]), ("斜め", s[(s.period == 60) & (s.reading == "first") & (s.group == "A")]), ("near", t[(t.group == "A") & (t.first_plain == 1)]), ("long2", g[g.group == "A"])):
            d = ok(d).reset_index(drop=True); d["opp_ret"] = d.opp_ret.fillna(d.opp) if "opp_ret" in d else d.opp; o[k, l] = d.assign(src=k, lad=l).reindex(columns=KEEP)
    return o


class Rec2:
    """向き(日・4時間)と3つの深さ、型の大きさ、K27。"""
    def __init__(self, W): self.W = W; self.g = {tf: AP.legs(W.F[tf], W.ST[tf]) for tf in ("H4", "H1", "M15", "M5")}; self.pk = {}
    def dirs(self, T, s): return {tf: s * int(self.W.ST[tf][n - 1]) if (n := int(np.searchsorted(self.W.F[tf].end, T, side="right"))) else 0 for tf in ("D", "H4")}
    def __call__(self, x):
        W = self.W; ht, lt = x.lad.split("-"); s = 1 if x.side == "long" else -1; H, L = W.V[s, ht] if (s, ht) in W.V else R.flip(W.F[ht], s), W.V[s, lt]; e = int(x.i); T = W.F[lt].end[e]; r = self.dirs(T, s); j = int(np.searchsorted(W.F[ht].end, T, side="right")) - 1; r.update(wick=np.nan, hc=np.nan, lc=np.nan, own=s * int(W.ST[ht][j]))
        at, far = (int(q[j]) for q in self.g[ht])
        if r["own"] == 1 and at >= 0:
            hi, lo = H.h[far], H.l[at]; a, b = np.searchsorted(W.F[lt].t, [W.F[ht].t[far], W.F[ht].end[far]]); top = a + int(np.argmax(L.h[a:b])); f = lambda v: max(0., (hi - min(v)) / (hi - lo)) if len(v) else 0.
            r.update(wick=(hi - min(L.l[top + 1:e + 1])) / (hi - lo) if e > top else (hi - L.c[e]) / (hi - lo), hc=f(H.c[far + 1:j + 1]), lc=f(L.c[top + 1:e + 1]))
        P = L.h[int(x.top_i)] - L.l[int(x.low_i)]; r["size"] = r["size_text"] = np.nan
        if x.src == "元" and x.method == "reversal":
            A, N = int(x.p_A), int(x.p_N)
            if x.pattern == "IHS": h, n2 = int(x.p_Hd), int(x.p_N2); g = (L.h[n2] - L.h[N]) / (n2 - N); H_ = L.h[N] + g * (h - N) - L.l[h]
            else: H_ = L.h[N] - min(L.l[A], L.l[int(x.p_R)])
            r["size"] = r["size_text"] = H_ / P
        elif x.src in ("near", "long2"):
            q = [int(x[k]) if not hasattr(x, "_fields") else int(getattr(x, k)) for k in ("q_h1", "q_h2", "q_l1", "q_l2")]; s0, b = min(q), int(x.brk_i); r["size"] = (L.h[s0:b].max() - L.l[s0:b].min()) / P; w = lambda v, p, q_, i: v[p] + (v[q_] - v[p]) / (q_ - p) * (i - p); z = max(q[0], q[2]); r["size_text"] = (w(L.h, q[0], q[1], z) - w(L.l, q[2], q[3], z)) / P
        if x.etype == "break": r.update(self.k27(x, L, W.F[lt], s, r, lt))
        return r
    def k27(self, x, L, F, s, r, lt):
        if (lt, s) not in self.pk: self.pk[lt, s] = (M.peaks(L.h, 3), M.peaks(-L.l, 3))
        ph, pl = self.pk[lt, s]
        if x.src == "元": st, b, p, q = int(x.p_A), int(x.break_i), int(x.p_N), int(x.p_N2) if x.pattern == "IHS" else -1
        else: st, b, p, q = int(min(x.q_h1, x.q_l1)), int(x.brk_i), int(x.q_h1), int(x.q_h2)
        y = L.h[p] + ((L.h[q] - L.h[p]) / (q - p) * (b - p) if q >= 0 else 0); n = b - 1; low = pl[(pl >= st) & (pl + 3 <= n)]; rise = len(low) > 1 and L.l[low[-1]] > L.l[low[-2]]; m = n - st + 1; h = (m + 1) // 2; shr = m >= 4 and np.ptp(np.r_[L.h[st:st + h], L.l[st:st + h]]) > np.ptp(np.r_[L.h[st + h:n + 1], L.l[st + h:n + 1]])
        a = L.a[b]; old = ph[(ph >= st - 100) & (ph < st) & (ph + 3 <= n)]; pool = any(y < v <= y + a for v in L.h[old]) or np.floor(y) + 1 - y <= a
        return dict(ground=bool(rise and shr), same=r["D"] == 1 and r["own"] == 1, pool=bool(pool))


def cnt(d, big=None, days=DAYS, weeks=WEEKS):
    u = d.sort_values("time", kind="stable").drop_duplicates(["side", "time"]); k = linked(u); big = d.lad.str.endswith("M15").all() if big is None else big; return len(u), k, round(k / (weeks if big else days), 2)
main = lambda d: d[(d.D != -1) & (d.H4 != -1)]
