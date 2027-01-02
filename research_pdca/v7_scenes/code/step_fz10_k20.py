"""実験。観測専用。FZ10: K20 を items_text_break / items_text_line の文だけから作り直して step_tr3_cols の K20 と照らす。勝ち負けは読まない。
入力として借りる列: step_fr6_cols の「抜けの始まり」、step_dn5_k27b / step_dn4_k27 の「足」(場面の足: step_tr_k23k22 の K22_場面の足。空の行は e2=step_bi_table の tf、三角=dn4 の足)。"""
import re, sys
sys.dont_write_bytecode = True
from step_fz10_common import *


def main(chain):
    B = bars(); M = rd("step_dw7_main").set_index("id"); T3 = rd("step_tr3_cols").set_index("id")
    born_t = rd("step_fr6_cols").set_index("id")["抜けの始まり"]
    foot = dict(rd("step_dn4_k27").set_index("id")["足"]); foot.update(rd("step_dn5_k27b").set_index("id")["足"])
    cy = dict(rd("step_cy_trades").set_index("id")["数える組"])
    k22 = rd("step_tr_k23k22").set_index("id")["K22_場面の足"]; bi = dict(rd("step_bi_table").set_index("id")["tf"])
    at = {tf: atr(B[tf], "2022-02-11") for tf in ("M5", "M15")}; PV = {tf: swings_small(B[tf]) for tf in ("M5", "M15")}
    EPS = 1e-9; res = {}; nd = []
    for i, r in M.iterrows():
        if not used(i): continue
        if r.組_合わせ == "落ちた(数えない)" and cy.get(i) == "落ちた(数えない)": res[i] = ("数えない", "", "", ""); continue
        tf = k22.get(i) or (bi.get(i) if r.形 == 'e2' else None) or foot.get(i); bt = born_t.get(i, "")
        if not tf or not bt: nd.append(i); continue
        x, A = B[tf], at[tf]; s = 1 if r.向き == "買い" else -1; E = float(r.入る値段)
        T = np.datetime64(r.入る時刻_utc, "ns"); n = n_at(x, T); born = n_at(x, np.datetime64(bt[:16], "ns") - np.timedelta64(5, "m"))
        y = s * (x["h"] if s > 0 else x["l"]); piv = PV[tf][0 if s > 0 else 1]          # 向きを返した高値
        c = s * x["c"]; last5 = s * B["M5"]["c"][n_at(B["M5"], T) - 1]; a5 = at["M5"][n_at(B["M5"], T) - 1]
        tol = 0.25 * A[born - 1]; seen = set(); keep = []
        for W_ in (210, 120, 60):
            q = piv[(piv >= born - W_) & (piv <= born - 3)]
            if not len(q): continue
            py = y[q]; top = q[int(np.argmax(py))]
            for e in q[np.abs(q - top) >= 20]:
                a, b = (int(e), int(top)) if e < top else (int(top), int(e))
                if (a, b) in seen: continue
                seen.add((a, b)); k = (y[b] - y[a]) / (b - a); line = lambda j: y[a] + k * (j - a)
                inside = q[(q > a) & (q < b)]; near = inside[np.abs(y[inside] - line(inside)) <= tol + EPS]
                touch, prev = 0, None
                for p in near[(near >= a + 4) & (near <= b - 4)]:
                    if prev is None or p - prev >= 4: touch += 1; prev = p
                inner = int(1 + (np.diff(near) > 1).sum()) if len(near) and chain else len(near)
                if touch >= 2 or inner >= 2: keep.append((a, b, k, touch, line))
        gone = nearby = 0
        for a, b, k, touch, line in keep:
            j1 = np.arange(a, b + 1); j2 = np.arange(b + 1, n)
            d1 = c[j1] - line(j1); d2 = c[j2] - line(j2); now = line(n); dl = last5 - now
            deep = max(np.max(d1 / A[j1]), np.max(d2 / A[j2]) if len(j2) else -9, dl / A[n - 1])
            if deep >= 0.3 - EPS: continue
            if touch < 2 or d1.max() > 0.001 + EPS or (len(j2) and d2.max() > 0.001 + EPS) or dl > 0.001 + EPS:
                gone += 1; nearby += abs(now - s * E) <= 2 * a5
        res[i] = ("対象外" if not keep else "×" if nearby else "○", len(keep), gone, int(nearby))
    bad = []; cnt = []; 
    for i, v in res.items():
        if v[0] != T3.at[i, "K20"]: bad.append((i, v, T3.at[i, "K20"]))
        m = re.search(r"引ける線 (\d+) 本、消えた線 (\d+) 本のうち入る値段のそば (\d+) 本", T3.at[i, "K20_理由"])
        if m and v[0] != "数えない" and tuple(map(int, m.groups())) != v[1:]: cnt.append((i, v[1:], m.groups()))
    main_ = lambda L: sum(M.at[x[0], "組_合わせ"] == "主" for x in L)
    print("隣は1回" if chain else "隣も別", "行", len(res), "足か始まりが無い", len(nd), nd[:5], "答えの違い", len(bad), "主", main_(bad), "本数の違い", len(cnt), "主", main_(cnt))
    print(" 答え", bad[:12]); print(" 本数", cnt[:8])
    pd.DataFrame([dict(id=i, K20=v[0], 引ける=v[1], 消えた=v[2], そば=v[3]) for i, v in res.items()]).to_csv(W / f"k20_{int(chain)}.csv", index=False)


def swings_small(x):
    out = []
    for v in (x["h"], -x["l"]):
        m = pd.Series(v).rolling(5, center=True).max().values
        out.append(np.flatnonzero(v >= m))
    return out


if __name__ == "__main__":
    for c_ in (True, False): main(c_)
