"""実験。観測専用 / 売買未使用。手順CY の点検: 別の書き方で全行。壁の拾い方(山谷・越えたか・キリ番)を自分で書き直し、利確・2倍・持っているかを表と比べる。
同じ物を使うのは足の配列(d.arr)だけ。勝ち負けは出さない。python -B step_cy_check.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("cychk", HERE / "code/step_cv_build.py"); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)
np, pd, rd, NS = V.np, V.pd, V.rd, V.NS


def main():
    m1, c, d = V.A.load(); E_ = d.end; H = {tf: d.arr[tf] for tf in E_}
    def roll(x, before, after):                      # x[i] の前 before 本・後 after 本の最大
        s = pd.Series(x); return (s.rolling(before, min_periods=before).max().shift(1).values, s[::-1].rolling(after, min_periods=after).max().shift(1).values[::-1])
    piv = {}
    for sg in (1, -1):
        for tf in ("H1", "H4", "D"):
            x = H[tf][1] if sg > 0 else -H[tf][2]; L, R = roll(x, 5, 5); piv[tf, sg] = np.flatnonzero((x > L) & (x >= R))
        x = H["H1"][1] if sg > 0 else -H["H1"][2]; L, R = roll(x, 2, 2); w = pd.Series(x).rolling(5, center=True).max().values; piv["H1s", sg] = np.flatnonzero(x >= w)
    dw = {}
    for tf, k in (("D", 5), ("W", 2)):
        h, l = H[tf][1], H[tf][2]; w = 2 * k + 1
        dw[tf] = (np.flatnonzero(h >= pd.Series(h).rolling(w, center=True).max().values), np.flatnonzero(l <= pd.Series(l).rolling(w, center=True).min().values))
    n_ = lambda tf, T: int(np.searchsorted(E_[tf], T, "right"))
    c5 = H["M5"][3]

    def walls(T, sg, px):
        got = []; n5 = n_("M5", T); first5 = E_["M5"][0]
        for key, tf, wing, last in (("H1", "H1", 5, None), ("H4", "H4", 5, 600), ("D", "D", 5, None), ("H1s", "H1", 2, 500)):
            n = n_(tf, T); P = piv[key, sg]; P = P[(P <= n - 1 - wing) & (P >= (0 if last is None else n - last))]
            val = H[tf][1 if sg > 0 else 2][P]; P, val = P[sg * (val - px) > 5e-4], val[sg * (val - px) > 5e-4]
            cl = sg * H[tf][3][:n]; sm = np.r_[np.maximum.accumulate(cl[::-1])[::-1], -np.inf]
            a = n_("M5", E_[tf][n - 1]); tail = (sg * c5[a:n5]).max() if n5 > a else -np.inf
            s5 = np.r_[np.maximum.accumulate((sg * c5[:n5])[::-1])[::-1], -np.inf]
            k = int(np.searchsorted(E_["H1"], first5, "right")); s1 = np.r_[np.maximum.accumulate((sg * H["H1"][3][:k])[::-1])[::-1], -np.inf]
            for q, v in zip(P, val):
                lim = sg * v + .01
                te = E_[tf][q]
                if max(sm[q + 1], tail) > lim + 1e-9: continue
                if max(s5[np.searchsorted(E_["M5"][:n5], te, "right")], s1[np.searchsorted(E_["H1"][:k], te, "right")]) >= lim - 1e-9: continue
                got.append(float(v))
        for tf, k, last in (("D", 5, 800), ("W", 2, 200)):
            n = n_(tf, T); a = max(0, n - last)
            for idx, side in zip(dw[tf], (1, 2)):
                got += [float(v) for v in H[tf][side][idx[(idx >= a + k) & (idx <= n - 1 - k)]]]
        y = float(np.floor(px + 5e-4) + 1 if sg > 0 else np.ceil(px - 5e-4) - 1)
        x = c5[int(np.searchsorted(E_["M5"], T - np.timedelta64(24, "h"), "right")):n5]
        while True:
            s = np.sign(np.round(x - y, 6)); s = s[s != 0]
            if int((np.diff(s) != 0).sum()) < 2: break
            y += sg
        got.append(y)
        return [round(v, 3) for v in got if sg * (v - px) > 5e-4]

    t = rd("step_cy_trades.csv.gz").set_index("id"); W = rd("step_cy_walls.csv.gz").set_index("id")
    bad, sel = [], {}
    for i, r in W.iterrows():
        sg = 1 if r.side == "買い" else -1; px, st = float(r.entry_px), float(r.stop); T = NS(r.entry_t)
        w = walls(T, sg, px); tp = min(w, key=lambda v: sg * v)
        if abs(tp - float(r.target)) > 1e-6: bad.append((i, tp, r.target))
        risk = int(round(1000 * sg * (px - st))); gain = int(round(1000 * sg * (tp - px)))
        if risk > 0 and gain >= 2 * risk: sel[i] = tp
    have = t[t.CY != "落ちた"]
    print("利確 別の書き方で", len(W), "行、違う", len(bad), bad[:6])
    print("2倍以上: 私", len(sel), "表", len(have), "私だけ", len(set(sel) - set(have.index)), "表だけ", len(set(have.index) - set(sel)))
    print("表の利確と違う", sum(abs(float(have["利確"][i]) - sel[i]) > 1e-6 for i in set(sel) & set(have.index)))
    same = [k for k in ("入る時刻_utc", "入る値段", "損切り") if any(t[k].get(i) != v for i, v in rd("step_cv_trades.csv.gz").set_index("id")[k].items())]
    print("入る所・損切りが手順CVと違う列", same)
    ev = rd("step_bn_events.csv.gz").set_index("id"); rank = dict(W=0, D=1, H4=2, H1=3, M15=4, M5=5)
    mt = m1.t.values.astype("datetime64[ns]"); bl, bh, al, ah = (m1[k].values for k in ("BidLow", "BidHigh", "AskLow", "AskHigh"))
    order = sorted(have.index, key=lambda i: (have["入る時刻_utc"][i], rank[ev.line_tf[i]], ev.brk_t[i], i))
    open_, held = [], {}
    for i in order:
        r = have.loc[i]; sg = 1 if r["向き"] == "買い" else -1; T = NS(r["入る時刻_utc"])
        open_ = [o for o in open_ if o[1] > T]
        held[i] = "○" if any(o[0] == sg for o in open_) else "×"
        if held[i] == "×":
            stp, tp = float(r["損切り"]), float(r["利確"]); a = int(np.searchsorted(mt, T)); out = np.datetime64("2100-01-01", "ns")
            lo, hi = (bl, bh) if sg > 0 else (ah, al)
            while a < len(mt):
                b = a + 3000
                hit = np.flatnonzero((sg * (lo[a:b] - stp) <= 1e-9) | (sg * (hi[a:b] - tp) >= -1e-9))
                if len(hit): out = mt[a + hit[0]] + np.timedelta64(1, "m"); break
                a = b
            open_.append((sg, out))
    print("held_main 違う", sum(held[i] != have.held_main[i] for i in have.index), "/", len(have))


if __name__ == "__main__":
    main()
