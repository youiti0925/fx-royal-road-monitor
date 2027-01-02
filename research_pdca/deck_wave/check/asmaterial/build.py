"""資料の決まりの列を自分の作りで作り直す(study の code は import しない)。判断の足より後は見ない。勝ち負けは計算しない。
使い方: python build.py studyの出力 作業フォルダ"""
import sys, pickle, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True; ME = Path(__file__).resolve().parent
sys.path[:0] = [str(ME.parent / "ground2"), str(ME.parent / "mainline")]
import part as P
import own as O
np, pd, M, R = P.np, P.pd, O.M, O.R
START = "2022-02-11"; MORE = ["line", "y0", "slope", "a_i", "b_i"]


def seps(h, a, p, q, vp, g, w):
    """端 p・q から3本より離れて線の ATR×w 以内に来た、まとまりの数。"""
    n, last = 0, -99
    for i in range(p + 4, q - 3):
        if h[i] >= vp + g * (i - p) - w * a[i]: n += i - last > 3; last = i
    return n


def one(W, x, shape, rec):
    s = 1 if x.side == "long" else -1; ht, lt = x.ladder.split(">"); L = W.V[s, lt]; e, b = int(x.i), int(x.break_i); T = L.end[e]
    r = M.row(W, x, shape); y = rec(x); N = {k: int(np.searchsorted(W.F[k].end, T, side="right")) for k in (ht, lt, "H4")}
    r.update(D=y["D"], H4=y["H4"], sup60=0)
    for tf in (ht, lt):
        z, _ = O.line_info(W.F[tf], N[tf], 60, s, x.entry); r["sup60"] |= int(any(not q["beyond"] for q in z))
    ln = bool(r["axis_c"] or r["sup60"]); r["line_ok"] = int(ln)
    r["five60"] = r["five_dow"] + ln + r["five_ma"] + r["five_osc"] + r["five_action"]; r["six60"] = int(not (r["q1_trend"] and ln and r["q3_agree"] and r["q5_action"] and r["q6_stop"]))
    H = W.V[s, ht]; own = int(np.searchsorted(H.t, L.t[int(x.top_i)], side="right")) - 1; lo, hi = s * r["fib_start"], s * r["fib_end"]   # 大きい波の底と高値
    r["lapsed"] = int(bool((H.c[own + 1:N[ht]] < hi - .786 * (hi - lo)).any()))
    r["wall_h4"] = W.F["H4"].a[N["H4"] - 1]
    def cw(i): return (L.c[i] - L.o[i]) / L.a[i - 1], L.h[i] - max(L.o[i], L.c[i]), abs(L.c[i] - L.o[i])
    r["be"], r["we"], r["bb_e"] = cw(e); j = e - 1 if x.etype == "break" else e; r["bb"], r["wb"], r["bb_b"] = cw(j)
    r["sep"] = -1
    if x.pattern == "SLANT": p, q = int(x.a_i), int(x.b_i); r["sep"] = seps(L.h, L.a, p, q, s * x.y0, s * x.slope, .6)
    if x.etype == "break":
        if x.src == "元":
            q = int(x.p_N); yb = L.h[q] + ((L.h[int(x.p_N2)] - L.h[q]) / (x.p_N2 - q) * (b - q) if x.pattern == "IHS" else 0); st, bk = int(x.p_A), b
            if x.pattern == "LINE": yb = s * x.line
        else: q, q2 = int(x.q_h1), int(x.q_h2); yb = L.h[q] + (L.h[q2] - L.h[q]) / (q2 - q) * (b - q); st, bk = int(min(x.q_h1, x.q_l1)), int(x.brk_i)
        r["k28"] = int(L.c[b] - yb >= .3 * L.a[b] - 1e-9 and L.c[e] > L.c[b] and L.c[e] > L.o[e]); r["pool"], r["same"] = int(y["pool"]), int(y["same"])
        pl = rec.pk[lt, s][1]; low = pl[(pl >= st) & (pl + 3 <= bk - 1)]; r["rise"] = int(len(low) > 1 and L.l[low[-1]] > L.l[low[-2]])
    return r


def rows(G):
    """4つの一覧 × 6組。mainline/part.py の lists に要る列を足した物。"""
    P.KEEP += [k for k in MORE if k not in P.KEEP]; d = pd.concat(P.lists(G).values(), ignore_index=True); d["ladder"] = d.lad.str.replace("-", ">"); return d[d.time.astype(str) >= START].reset_index(drop=True)


if __name__ == "__main__":
    G, TMP = Path(sys.argv[1]), Path(sys.argv[2]); W = M.World(str(TMP)); d = rows(G); rec = P.Rec2(W)
    # 本筋 = 日足も4時間足も同じ向き
    dd = [rec.dirs(W.F[x.ladder.split(">")[1]].end[int(x.i)], 1 if x.side == "long" else -1) for x in d.itertuples()]; k = [z["D"] == 1 and z["H4"] == 1 for z in dd]
    sh = {(x.side, str(x.time)) for x in pd.read_pickle(G / "m51/mainline2_lists.pkl")[list(pd.read_pickle(G / "m51/mainline2_lists.pkl"))[0]].itertuples() if x.pattern in ("DB", "IHS")}
    d = d[k].reset_index(drop=True); print("本筋の行", len(d), flush=True)
    t = pd.DataFrame([one(W, x, (x.side, str(x.time)) in sh, rec) for x in d.itertuples()]); pd.concat([d, t[[c for c in t if c not in d]]], axis=1).to_pickle(TMP / "x11.pkl"); print("済み", t.shape)
