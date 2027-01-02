"""実験。観測専用。FZ10: K57 を items_text_line.csv の文だけから作り直して tables/step_tr3_cols の K57 と照らす。勝ち負けは読まない。"""
import sys
sys.dont_write_bytecode = True
from step_fz10_common import *


def main(window_inside):
    B = bars(); M = rd("step_dw7_main"); T3 = rd("step_tr3_cols").set_index("id")
    H4, D, Wk, H1, M5 = (B[k] for k in ("H4", "D", "W", "H1", "M5"))
    P = {"H4": swings(H4, 5, 5), "D": swings(D, 5, 5), "W": swings(Wk, 5, 5), "H1": swings(H1, 5, 5)}
    EPS = 1e-9; FIRST5 = M5["end"][0]

    def broken(x, q, px, s, T, n):                       # (a) か (b)
        cl = x["c"][q + 1:n]
        after = M5["c"][n_at(M5, x["end"][n - 1]):n_at(M5, T)]
        a = s * (np.r_[cl, after] - px)
        if len(a) and a.max() > 0.01 + EPS: return True
        t0 = x["end"][q]; b = M5["c"][n_at(M5, t0):n_at(M5, T)]
        if t0 < FIRST5:
            b = np.r_[H1["c"][n_at(H1, t0):n_at(H1, min(FIRST5 - np.timedelta64(5, "m"), T))], b]
        return bool(len(b) and (s * (b - px)).max() >= 0.01 - EPS)

    def edge(x, n, look, k):                             # (3): 窓の中の 左右 k 本の一番(同じ値は可)
        a = max(0, n - look); h, l = x["h"][:n], x["l"][:n]; out = []
        for q in range(a + (k if window_inside else 0), n - k):
            if q < k: continue
            if h[q] >= h[q - k:q + k + 1].max(): out.append(h[q])
            if l[q] <= l[q - k:q + k + 1].min(): out.append(l[q])
        return np.array(out)

    cache = {}; res = {}
    for r in M.itertuples():
        i = r.id
        if not used(i): continue
        if r.利確の種類 != "1時間足の小さい山谷": res[i] = ("○", "種類"); continue
        T = np.datetime64(r.入る時刻_utc, "ns"); s = 1 if r.向き == "買い" else -1; E = float(r.入る値段); tp = float(r.利確)
        near = lambda px: abs(round(float(px), 3) - tp) <= 0.03 + EPS
        hit = []
        if near(round(tp)): hit.append("節目")
        side = 0 if s > 0 else 1
        def same(tf, x): return [(q, (x["h"] if s > 0 else x["l"])[q]) for q in P[tf][side]]
        n4, nd, nw, n1 = (n_at(x, T) for x in (H4, D, Wk, H1))
        for q, px in same("H4", H4):
            if n4 - 600 <= q <= n4 - 6 and near(px) and not broken(H4, q, px, s, T, n4): hit.append("1"); break
        for q, px in same("D", D):
            if q <= nd - 6 and near(px) and (q >= nd - 800 or (s * (px - E) > EPS and not broken(D, q, px, s, T, nd))): hit.append("2"); break
        if (nd, nw) not in cache: cache[(nd, nw)] = np.r_[edge(D, nd, 800, 5), edge(Wk, nw, 200, 2)]
        if any(near(px) for px in cache[(nd, nw)]): hit.append("3")
        for q, px in same("W", Wk):
            if q <= nw - 6 and q < nw - 200 and near(px) and s * (px - E) > EPS and not broken(Wk, q, px, s, T, nw): hit.append("4"); break
        for q, px in same("H1", H1):
            if q <= n1 - 6 and near(px) and not broken(H1, q, px, s, T, n1): hit.append("5"); break
        res[i] = ("○" if hit else "×", "・".join(hit))
    bad = [(i, v, T3.at[i, "K57"]) for i, v in res.items() if v[0] != T3.at[i, "K57"]]
    print("窓の中だけ" if window_inside else "左は窓の外も", "行", len(res), "違い", len(bad), "主", sum(T3.at[i, "組_合わせ"] == "主" for i, *_ in bad))
    for x in bad[:25]: print(" ", x[0], "文", x[1], "表", x[2], T3.at[x[0], "K57_近い線の全部"][:120])
    pd.DataFrame([dict(id=i, K57=v[0], 線=v[1]) for i, v in res.items()]).to_csv(W / f"k57_{int(window_inside)}.csv", index=False)


for wi in (False, True): main(wi)
