"""実験。観測専用 / READY通知不可 / 売買未使用。手順GB6 の K36(決め 47・50・63・65・66・92)と、決め97 で変わる K09・K40 を、K36 の部品(step_ap〜step_dv・step_gb2・step_gb4)を
呼ばず、notes/step_k36_rule.md の決まりから書き直して(土台は code/step_gb2_k36_check.py)step_gb6 の控えと照らす。勝ち負けは読まない。
足の区切りと ATR(5分・4時間・1時間の分)は step_ba_table の読み込みを使う。決め92 の山谷もここで書き直す。
K09・K40 は「決め97 で増える届き」だけを数え直す(戻りの先の時刻・反転の足の形は部品を借りる)。gb5 からある届きは数え直していない。
使い方: k36 秒 / table / k09k40 / cut 始め 終わり"""
import hashlib, importlib.util, pickle, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H_ = Path(__file__).resolve().parents[1]
def _load(n, f):
    s = importlib.util.spec_from_file_location(n, H_ / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A_ = _load("gb6ck_ba", "step_ba_table.py")
np, pd = A_.np, A_.pd
E, Z = 1e-6, .03
ROOT = Path("/tmp/claude-0/s/297670254253/scratchpad/bd_gb6"); OUT = ROOT / "check"


def rows(): return pd.read_csv(H_ / "tables/step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False).to_dict("records")


def ns(r): return np.datetime64(r["入る時刻_utc"][:16], "ns"), (1 if r["向き"] == "買い" else -1)


def swing(v, k=5):
    """左は より高い・右は 以上 の山。そこへ 決め92(同じ値段が並んで どの足も山にならない時は後の足)を足す。"""
    base = {j for j in range(k, len(v) - k) if v[j] > v[j - k:j].max() and v[j] >= v[j + 1:j + k + 1].max()}
    add = set()
    for j in range(k, len(v) - k):
        if j in base or v[j] != v[j - k:j].max() or v[j] < v[j + 1:j + k + 1].max(): continue
        if not any(q in base and v[q] == v[j] for q in range(j - k, min(j + k + 1, len(v)))): add.add(j)
    return sorted(base | add)


class Bars:
    def __init__(s, d):
        s.d = d; s.O, s.H, s.L, s.C = ({tf: d.arr[tf][k] for tf in ("M5", "H1", "H4")} for k in range(4)); s.END = d.end
        s.off1, s.off4 = d.off["H1"], d.off["H4"]
        h, l, c = s.H["H1"], s.L["H1"], s.C["H1"]; pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
        A1 = np.full(len(tr), np.nan)
        for j in range(13, len(tr)): A1[j] = tr[j - 13:j + 1].mean()
        A1[s.off1:s.off1 + len(d.X["atr"]["H1"])] = d.X["atr"]["H1"][:len(A1) - s.off1]; s.ATR1 = A1
        s.PIV = {tf: (swing(s.H[tf]), swing(-s.L[tf])) for tf in ("H4", "H1")}

    def n_at(s, tf, T): return int(np.searchsorted(s.END[tf], T, "right"))

    def zones(s, tf, n, look, atr):
        a = max(0, n - look); P = []; O, H, L, C = s.O[tf], s.H[tf], s.L[tf], s.C[tf]
        for q in s.PIV[tf][0]:
            if a <= q <= n - 6: P.append((H[q], max(O[q], C[q]), H[q], q))
        for q in s.PIV[tf][1]:
            if a <= q <= n - 6: P.append((L[q], L[q], min(O[q], C[q]), q))
        G = []
        for tip, lo, hi, q in sorted(P):
            if G and tip - G[-1][0] <= .5 * atr + E: g = G[-1]; g[1] = min(g[1], lo); g[2] = max(g[2], hi)
            else: G.append([tip, lo, hi])
        out = []
        for _t, lo, hi in G:
            if hi - lo < Z: m = (lo + hi) / 2; lo, hi = m - Z / 2, m + Z / 2
            out.append((float(lo), float(hi)))
        return out, a

    def breaks(s, T, tf, lo, hi, a, sg):
        """決め66・63: 見る本数の最初の足が閉じた後から全部。-> [(抜けの前の一番新しい手前側の足, 抜けの1時間足, 時刻)]"""
        edge = hi if sg > 0 else lo; conf = s.END[tf][a]; n1, n5 = s.n_at("H1", T), s.n_at("M5", T); got = []
        c5, o5, a5 = s.C["M5"], s.O["M5"], s.d.X["atr"]["M5"]; a0 = max(s.n_at("M5", conf), 1)
        if a0 < n5 - 1:
            z = np.arange(a0, n5 - 1); thr = sg * edge + .3 * a5[z]
            ok = ((sg * c5[z] >= thr - E) & (sg * (c5[z] - o5[z]) > E) & (sg * (c5[z + 1] - c5[z]) > E) & (sg * c5[z - 1] < thr - E)
                  & ((sg * (c5[z] - o5[z]) >= a5[z] - E) | (sg * (c5[z + 1] - o5[z + 1]) >= a5[z + 1] - E)))
            got += [(int(np.searchsorted(s.END["H1"], s.END["M5"][k], "left")), s.END["M5"][k]) for k in z[ok]]
        h0 = max(s.n_at("H1", conf), 1); beyond = sg * (s.C["H1"][:n1] - edge) > Z + E
        for i in range(h0, n1 - 3):
            if not beyond[i - 1] and beyond[i:i + 4].all(): got.append((i, s.END["H1"][i]))
        c1 = s.C["H1"][:n1]; near = np.flatnonzero((c1 < lo - Z - E) if sg > 0 else (c1 > hi + Z + E)); out = []
        for bi, t in got:
            k = int(np.searchsorted(near, bi, "left")) - 1
            if k >= 0: out.append((int(near[k]), bi, t))
        return out

    def stops(s, T, sg, lo, hi, i0, end, cut):
        """決め65: まとめは i0 から 1 回。回の最初の足が cut 以後の回だけ数える。"""
        n1 = s.n_at("H1", T); lim = n1 if end is None else min(end, n1); h, l, c = s.H["H1"], s.L["H1"], s.C["H1"]
        G = []
        for j in (i0 + np.flatnonzero((h[i0:n1] >= lo - Z - E) & (l[i0:n1] <= hi + Z + E))):
            if G and j - G[-1][1] < 3: G[-1][1] = int(j)
            else: G.append([int(j), int(j)])
        side = lambda j: 1 if c[j] > hi + E else -1 if c[j] < lo - E else 0; got = []
        for a, b in G:
            if a >= lim: break
            if a < cut: continue
            k = a - 1
            while k >= 0 and not side(k): k -= 1
            before = side(k) if k >= 0 else 0
            k = b + 1
            while k < n1 and not side(k): k += 1
            after = side(k) if k < lim else 0
            if before == -sg and after == -sg and not any(side(j) == sg for j in range(a, b + 1)): got.append(a)
        return got

    def cut_at(s, T, sg, lo, hi, K, bi):
        """決め50。"""
        c = s.C["H1"]; far = lo if sg > 0 else hi; out = 0
        for _l, b, _t in K:
            if bi is None or b >= bi: continue
            for j in range(b, min(bi, s.n_at("H1", T))):
                if sg * (c[j] - far) < -Z - E: out = max(out, j + 1); break
        return out

    def support(s, T, sg, lo, hi, bi, nstop):
        n1 = s.n_at("H1", T); now = s.C["M5"][s.n_at("M5", T) - 1]; c, h, l = s.C["H1"], s.H["H1"], s.L["H1"]; far = lo if sg > 0 else hi; near = hi if sg > 0 else lo
        kr, gone, broke = None, None, False
        if bi is not None:
            for j in range(bi + 1, n1):
                if (l[j] > hi + Z + E and c[j] >= hi + s.ATR1[j] - E) if sg > 0 else (h[j] < lo - Z - E and c[j] <= lo - s.ATR1[j] + E): gone = j; break
            if gone is not None:
                for j in range(gone + 1, n1):
                    tip = h[j] if sg < 0 else l[j]
                    if lo - Z - E <= tip <= hi + Z + E and sg * (c[j] - near) > E and sg * (c[j - 1] - far) >= -Z - E: kr = j
            broke = any(sg * (c[j] - far) < -Z - E for j in range(bi + 1 if kr is None else kr + 1, n1))
        return "×" if bi is None or nstop < 2 else "割れた" if broke or sg * (now - far) < -Z - E else "○" if kr is not None else "まだ"

    def judge(s, T, sg, tf, lo, hi, a, atr4):
        """-> (答え ○/まだ/×, 遠いだけで落ちたか)"""
        n1 = s.n_at("H1", T); now = s.C["M5"][s.n_at("M5", T) - 1]; e1 = s.END["H1"]
        K = s.breaks(T, tf, lo, hi, a, sg)
        if not K: return "×", False
        last = max(x[0] for x in K); _l, _b, t = min((x for x in K if x[0] == last), key=lambda x: (x[1], x[2])); bi = int(np.searchsorted(e1, t, "left"))
        i0 = max(1, int(np.searchsorted(e1, s.END[tf][a], "left")))
        base = s.support(T, sg, lo, hi, bi, len(s.stops(T, sg, lo, hi, i0, bi, s.cut_at(T, sg, lo, hi, K, bi))))
        if base not in ("○", "まだ"): return "×", False
        atr1 = s.ATR1[n1 - 1]; x = s.C["H1"][max(0, n1 - 120):n1]; sd = [1 if v > hi + atr1 + E else -1 if v < lo - atr1 - E else 0 for v in x]; sd = [v for v in sd if v]
        if sum(1 for j in range(1, len(sd)) if sd[j] != sd[j - 1]) >= 4 or (hi - lo) * 100 / atr4 > 1.0 + E: return "×", False
        far = base == "○" and 100 * max(lo - now, now - hi, 0.0) > 100 * atr1 + E
        back = [x for x in s.breaks(T, tf, lo, hi, a, -sg) if x[2] > t]
        if back:
            rbi, rt = max(back, key=lambda x: x[2])[1:]
            again = sorted((x for x in K if x[2] > rt), key=lambda x: (x[1], x[2]))
            if not again: return "×", False
            bi2 = again[0][1]
            st2 = s.stops(T, sg, lo, hi, i0, min(bi2, n1), max(rbi, s.cut_at(T, sg, lo, hi, K, bi2)))
            if not (len(st2) >= 2 and s.support(T, sg, lo, hi, bi2, len(st2)) == "○"): return "×", False
        return ("×", True) if far else (base, False)

    def row(s, r):
        T, sg = ns(r); n4, n1 = s.n_at("H4", T), s.n_at("H1", T); now = s.C["M5"][s.n_at("M5", T) - 1]
        atr4 = 100 * s.d.X["atr"]["H4"][n4 - 1 - s.off4]; got = []
        for tf, n, look, atr in (("H4", n4, 600, s.d.X["atr"]["H4"][n4 - 1 - s.off4]), ("H1", n1, 240, s.d.X["atr"]["H1"][n1 - 1 - s.off1])):
            zs, a = s.zones(tf, n, look, float(atr))
            for lo, hi in zs:
                if 100 * max(lo - now, now - hi, 0.0) > atr4 + E or not (now >= lo - E if sg > 0 else now <= hi + E): continue
                got.append((*s.judge(T, sg, tf, lo, hi, a, atr4), tf, round(lo, 3), round(hi, 3)))
        ans = "○" if any(g[0] == "○" for g in got) else "まだ" if any(g[0] == "まだ" for g in got) else "×"
        return dict(K36_turn=ans, ok=sorted(g[2:] for g in got if g[0] == "○"), far=sorted(g[2:] for g in got if g[1]), n_band=len(got))


def data():
    return Bars(A_.load()[2])


def k36(sec):
    OUT.mkdir(exist_ok=True); p = OUT / "k36.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    B = data()
    for r in rows():
        if r["id"] in got: continue
        if time.time() - T0 > float(sec): break
        got[r["id"]] = B.row(r)
    p.write_bytes(pickle.dumps(got)); print("照らし", len(got), "/ 2892", f"{time.time() - T0:.0f}秒", flush=True)


def table():
    got = pickle.loads((OUT / "k36.pkl").read_bytes()); K = pickle.loads((ROOT / "both/W/k36_4_both.pkl").read_bytes()); assert len(got) == 2892
    for name, f in (("答え", lambda i: got[i]["K36_turn"] != K[i]["K36_turn"]), ("○の帯", lambda i: got[i]["ok"] != sorted(map(tuple, K[i]["ok"]))),
                    ("遠いだけの帯", lambda i: got[i]["far"] != sorted(map(tuple, K[i].get("far", [])))), ("候補の本数", lambda i: got[i]["n_band"] != K[i]["n_band"])):
        bad = [i for i in got if f(i)]
        print("K36", name, "違い", len(bad), [(i, got[i]["K36_turn"], K[i]["K36_turn"]) for i in bad[:6]])


def far_reach(B, D5, read, m, d, r, far):
    """決め97 で増える届き。K09 = 戻りの先から入るまでの 5 分足が帯に重なる(か先が ±0.25ATR 以内)で、入る直前の終値が手前側。
    K40 = 戻りの 5分・15分の反転の足が帯(±3pips)に触れ、入る直前の終値もその足の終値も支える側。"""
    T, sg = ns(r); n5 = B.n_at("M5", T); n4 = B.n_at("H4", T); close = float(B.C["M5"][n5 - 1]); tol = .25 * float(d.X["atr"]["H4"][n4 - 1 - B.off4])
    ex, xt = D5.CK.base_point(d, T, sg, read.pull(d, T, sg))[:2]; k9 = []
    if ex is not None:
        a = min(int(np.searchsorted(B.END["M5"], np.datetime64(xt, "ns"), "left")), n5 - 1); wl = float(B.L["M5"][a:n5].min()); wh = float(B.H["M5"][a:n5].max()); tip = wl if sg > 0 else wh
        k9 = [(lo, hi) for tf, lo, hi in far if tf == "H4" and sg * (close - (lo if sg > 0 else hi)) >= -E and ((wl <= hi + E and wh >= lo - E) or lo - tol - E <= tip <= hi + tol + E)]
    return k9


def k09k40():
    got = pickle.loads((OUT / "k36.pkl").read_bytes())
    s = importlib.util.spec_from_file_location("gb6ck_main", H_ / "code/step_gb6.py"); g = importlib.util.module_from_spec(s); s.loader.exec_module(g)
    mm = g.gb4(g.use("both")); D5 = mm._load("gb6ckd5", "step_dn5_k40.py"); D5.more(); d = mm.G.data(); read = g.read; B = Bars(d); I = D5.CK.I if hasattr(D5.CK, "I") else None
    A = g.G5.rd0("step_gb6_cols.csv.gz").set_index("id"); P = g.G5.rd0("step_gb5_cols.csv.gz").set_index("id")
    starts = mm.k24_starts()[0]; FG = mm._load("gb6ckfg", "step_fg_k40.py"); G4 = g.G5.G4
    BR = pickle.loads((ROOT / "both/W/bars.pkl").read_bytes())
    p9, p40, n9, n40 = [], [], 0, 0
    for r in mm.main_rows():
        i = r["id"]; far = got[i]["far"]; T, sg = ns(r)
        if not any(t == "H4" for t, _l, _h in far): continue
        if P.at[i, "K09_新"] != "○" and far_reach(B, D5, read, mm, d, r, far): p9.append(i)
        close = float(B.C["M5"][B.n_at("M5", T) - 1]); hit = False
        for e, tf, k in (BR[i]["pull"] or []):
            n = "M5" if tf == "5分足" else "M15"; y = G4.exact_bar(k, d, tf); c = float(d.arr[n][3][int(np.searchsorted(d.end[n], e, "left"))])
            if not mm.is_rev36(y, sg): continue
            for t, lo, hi in far:
                if t != "H4": continue
                edge = (lo - Z) if sg > 0 else (hi + Z)
                if y["l"] <= hi + Z + E and y["h"] >= lo - Z - E and sg * (close - edge) >= -E and sg * (c - edge) >= -E: hit = True
        if hit:
            n40 += 1
            if P.at[i, "K40_新"] != "○": p40.append(i)
    for name, pred in (("K09", p9), ("K40", p40)):
        real = sorted(i for i in A.index if A.at[i, name + "_新"] != P.at[i, name + "_新"])
        print(name, "数え直しで変わるはず", len(pred), "表で変わった", len(real), "違い", sorted(set(pred) ^ set(real)))
        if name == "K40": print("  K40 で遠い帯に反転の足が触れた行", n40, "その前の答え", P.K40_新.reindex([]).value_counts().to_dict() if not n40 else "")
    ch = sorted(i for i in A.index if A.at[i, "K09_新"] != P.at[i, "K09_新"])
    return ch


def cut(n0, n1):
    m1, c, d = A_.load(); assert str(m1.t.max()) < "2024-02-01"
    got = pickle.loads((OUT / "k36.pkl").read_bytes()); M = {r["id"]: r for r in rows()}
    order = sorted(got, key=lambda i: hashlib.sha256(i.encode()).hexdigest()); ch = [i for i in order if got[i]["far"]]
    sel = ch[:20] + [i for i in order if i not in ch][:20]; bad = []; n = 0
    for i in sel[int(n0):int(n1)]:
        if time.time() - T0 > 45: break
        Ts = pd.Timestamp(M[i]["入る時刻_utc"][:16]); d2 = A_.cut_data(m1, Ts) if hasattr(A_, "cut_data") else A_.read.prep(A_.read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts))
        n += 1
        if Bars(d2).row(M[i]) != got[i]: bad.append(i)
    print("後の足を消す試し(K36 の数え直し)", n, "行(始め", n0, ") 違い", len(bad), bad[:5])


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
