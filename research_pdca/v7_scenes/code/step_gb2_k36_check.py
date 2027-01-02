"""実験。観測専用 / READY通知不可 / 売買未使用。決め47 の K36 を、K36 の部品(step_ap〜step_dv)を呼ばず notes/step_k36_rule.md の決まりから書き直して、step_gb2 の控えと全行で照らす。勝ち負けは読まない。
python -B code/step_gb2_k36_check.py [秒]"""
import sys, time, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location("gb2kc", Path(__file__).resolve().parent / "step_gb2.py"); B = importlib.util.module_from_spec(s); s.loader.exec_module(B)
np = B.np; E = 1e-6; Z = .03
d = B.G.data()
O, H, L, C = ({tf: d.arr[tf][k] for tf in ("M5", "H1", "H4")} for k in range(4)); END = d.end
off1, off4 = d.off["H1"], d.off["H4"]
pc = np.r_[C["H1"][0], C["H1"][:-1]]; tr = np.maximum(H["H1"] - L["H1"], np.maximum(abs(H["H1"] - pc), abs(L["H1"] - pc)))
ATR1 = np.full(len(tr), np.nan)
for j in range(13, len(tr)): ATR1[j] = tr[j - 13:j + 1].mean()
ATR1[off1:off1 + len(d.X["atr"]["H1"])] = d.X["atr"]["H1"][:len(ATR1) - off1]
PIV = {}
for tf in ("H4", "H1"):
    h, l = H[tf], L[tf]
    PIV[tf] = ([j for j in range(5, len(h) - 5) if h[j] > h[j - 5:j].max() and h[j] >= h[j + 1:j + 6].max()], [j for j in range(5, len(l) - 5) if l[j] < l[j - 5:j].min() and l[j] <= l[j + 1:j + 6].min()])


def n_at(tf, T): return int(np.searchsorted(END[tf], T, "right"))


def zones(tf, n, look, atr):
    a = max(0, n - look); P = []
    for q in PIV[tf][0]:
        if a <= q <= n - 6: P.append((H[tf][q], max(O[tf][q], C[tf][q]), H[tf][q], q))
    for q in PIV[tf][1]:
        if a <= q <= n - 6: P.append((L[tf][q], L[tf][q], min(O[tf][q], C[tf][q]), q))
    G_ = []
    for tip, lo, hi, q in sorted(P):
        if G_ and tip - G_[-1][0] <= .5 * atr + E: g = G_[-1]; g[1] = min(g[1], lo); g[2] = max(g[2], hi); g[3] = min(g[3], q)
        else: G_.append([tip, lo, hi, q])
    out = []
    for _t, lo, hi, q in G_:
        if hi - lo < Z: m = (lo + hi) / 2; lo, hi = m - Z / 2, m + Z / 2
        out.append((float(lo), float(hi), q))
    return out, a


def breaks(T, tf, lo, hi, first, sg):
    """-> [(抜けの前に手前側で閉じた一番新しい1時間足, 抜けの1時間足, 抜けの時刻)]"""
    edge = hi if sg > 0 else lo; conf = END[tf][first + 5]; n1, n5 = n_at("H1", T), n_at("M5", T); got = []
    c5, o5, a5 = C["M5"], O["M5"], d.X["atr"]["M5"]; a0 = max(n_at("M5", conf), 1)
    if a0 < n5 - 1:
        z_ = np.arange(a0, n5 - 1); thr = sg * edge + .3 * a5[z_]
        ok = (sg * c5[z_] >= thr) & (sg * (c5[z_] - o5[z_]) > 0) & (sg * (c5[z_ + 1] - c5[z_]) > 0) & (sg * c5[z_ - 1] < thr) & ((sg * (c5[z_] - o5[z_]) >= a5[z_] - E) | (sg * (c5[z_ + 1] - o5[z_ + 1]) >= a5[z_ + 1] - E))
        got += [(int(np.searchsorted(END["H1"], END["M5"][z], "left")), END["M5"][z]) for z in z_[ok]]
    h0 = max(n_at("H1", conf), 1)
    beyond = sg * (C["H1"][:n1] - edge) > Z + E
    for i in range(h0, n1 - 3):
        if not beyond[i - 1] and beyond[i:i + 4].all(): got.append((i, END["H1"][i]))
    near = np.flatnonzero((C["H1"][:n1] < lo - Z - E) if sg > 0 else (C["H1"][:n1] > hi + Z + E)); out = []
    for bi, t in got:
        k = int(np.searchsorted(near, bi, "left")) - 1
        if k >= 0: out.append((int(near[k]), bi, t))
    return out


def latest(K): 
    last = max(x[0] for x in K); return min((x for x in K if x[0] == last), key=lambda x: (x[1], x[2]))


def stops(T, sg, lo, hi, i0, end):
    n1 = n_at("H1", T); lim = n1 if end is None else min(end, n1)
    ix = [j for j in range(i0, n1) if H["H1"][j] >= lo - Z - E and L["H1"][j] <= hi + Z + E]; G_ = []
    for j in ix:
        if G_ and j - G_[-1][1] < 3: G_[-1][1] = j
        else: G_.append([j, j])
    c = C["H1"]; side = lambda j: 1 if c[j] > hi + E else -1 if c[j] < lo - E else 0; got = []
    for a, b in G_:
        if a >= lim: break
        k = a - 1
        while k >= 0 and not side(k): k -= 1
        before = side(k) if k >= 0 else 0
        k = b + 1
        while k < n1 and not side(k): k += 1
        after = side(k) if k < lim else 0
        if before == -sg and after == -sg and not any(side(j) == sg for j in range(a, b + 1)): got.append(a)
    return got


def again_from(T, sg, lo, hi, K, bi):
    """決め50: 使う抜けより前の抜けの後、手前側で閉じた足の次(無ければ 0)。"""
    c = C["H1"]; far = lo if sg > 0 else hi; out = 0
    for _l, b, _t in K:
        if bi is None or b >= bi: continue
        for j in range(b, min(bi, n_at("H1", T))):
            if sg * (c[j] - far) < -Z - E: out = max(out, j + 1); break
    return out


def support(T, sg, lo, hi, bi, nstop):
    """-> (base, 支えた足)。抜けた後、帯から1時間足の値幅1本分離れた足が出てから、帯に触れて抜けた側で閉じた足。"""
    n1 = n_at("H1", T); now = C["M5"][n_at("M5", T) - 1]; c, h, l = C["H1"], H["H1"], L["H1"]; far = lo if sg > 0 else hi; near = hi if sg > 0 else lo
    kr, gone, broke = None, None, False
    if bi is not None:
        for j in range(bi + 1, n1):
            if (l[j] > hi + Z + E and c[j] >= hi + ATR1[j] - E) if sg > 0 else (h[j] < lo - Z - E and c[j] <= lo - ATR1[j] + E): gone = j; break
        if gone is not None:
            for j in range(gone + 1, n1):
                touch = (h[j] if sg < 0 else l[j]); inb = lo - Z - E <= touch <= hi + Z + E
                if inb and sg * (c[j] - near) > E and sg * (c[j - 1] - far) >= -Z - E: kr = j
        broke = any(sg * (c[j] - far) < -Z - E for j in range(bi + 1 if kr is None else kr + 1, n1))
    wrong = sg * (now - far) < -Z - E
    return ("×" if bi is None or nstop < 2 else "割れた" if broke or wrong else "○" if kr is not None else "まだ"), kr


def judge(T, sg, tf, lo, hi, first, a, atr4):
    n1 = n_at("H1", T); now = C["M5"][n_at("M5", T) - 1]; e1 = END["H1"]
    K = breaks(T, tf, lo, hi, first, sg); t = latest(K)[2] if K else None; bi = None if t is None else int(np.searchsorted(e1, t, "left"))
    i0 = max(1, int(np.searchsorted(e1, END[tf][a], "left"))); st = stops(T, sg, lo, hi, max(i0, again_from(T, sg, lo, hi, K, bi)), bi)
    base, _kr = support(T, sg, lo, hi, bi, len(st))
    atr1 = ATR1[n1 - 1]; x = C["H1"][max(0, n1 - 120):n1]; sd = [1 if v > hi + atr1 + E else -1 if v < lo - atr1 - E else 0 for v in x]; sd = [v for v in sd if v]
    momi = sum(1 for j in range(1, len(sd)) if sd[j] != sd[j - 1]) >= 4
    if base == "×": return "×"
    word = "×" if momi or (hi - lo) * 100 / atr4 > 1.0 + E else {"○": "○", "まだ": "まだ"}.get(base, "×")
    if word == "○" and 100 * max(lo - now, now - hi, 0.0) > 100 * atr1 + E: return "×"
    if word == "×": return "×"
    back = [x for x in breaks(T, tf, lo, hi, first, -sg) if x[2] > t]
    if not back: return word
    rbi, rt = max(back, key=lambda x: x[2])[1:]
    again = sorted((x for x in K if x[2] > rt), key=lambda x: (x[1], x[2]))
    if not again: return "×"
    bi2 = again[0][1]; st2 = stops(T, sg, lo, hi, max(rbi, again_from(T, sg, lo, hi, K, bi2)), min(bi2, n1))
    base2, _k = support(T, sg, lo, hi, bi2, max(len(st2), 2))
    return word if base2 == "○" and len(st2) >= 2 else "×"


def row(r):
    T, sg, px = B.TS(r), B.SG(r), float(r["入る値段"]); n4, n1 = n_at("H4", T), n_at("H1", T); now = C["M5"][n_at("M5", T) - 1]
    atr4 = 100 * d.X["atr"]["H4"][n4 - 1 - off4]; got = []
    for tf, n, look, atr in (("H4", n4, 600, d.X["atr"]["H4"][n4 - 1 - off4]), ("H1", n1, 240, d.X["atr"]["H1"][n1 - 1 - off1])):
        zs, a = zones(tf, n, look, float(atr))
        for lo, hi, first in zs:
            if 100 * max(lo - now, now - hi, 0.0) > atr4 + E or not (now >= lo - E if sg > 0 else now <= hi + E): continue
            got.append((judge(T, sg, tf, lo, hi, first, a, atr4), tf, round(lo, 3), round(hi, 3)))
    ans = "○" if any(g[0] == "○" for g in got) else "まだ" if any(g[0] == "まだ" for g in got) else "×"
    return ans, sorted(g[1:] for g in got if g[0] == "○"), len(got)


if __name__ == "__main__":
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 500
    p, got = B.load_pkl("k36c.pkl")
    for r in B.main_rows():
        if r["id"] in got: continue
        if time.time() - B.T0 > budget: break
        got[r["id"]] = row(r)
        if len(got) % 100 == 0: B.save(p, got)
    B.save(p, got); print("照らし", len(got), "/ 2892", f"{time.time() - B.T0:.0f}秒")
    if len(got) == 2892:
        _p, K = B.load_pkl("k36b.pkl")
        bad = [i for i, (ans, ok, n) in got.items() if ans != K[i]["K36_turn"] or ok != sorted((t, l, h) for t, l, h in K[i]["ok"]) or n != K[i]["n_band"]]
        print("K36 別の書き方との違い(答え・○の帯・候補の本数)", len(bad), "/ 2892", [(i, got[i][0], K[i]["K36_turn"], got[i][1][:2], K[i]["ok"][:2], got[i][2], K[i]["n_band"]) for i in bad[:5]])
