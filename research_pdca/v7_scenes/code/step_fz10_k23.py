"""実験。観測専用。FZ10: K23 を items_text_line.csv の文だけから作り直して step_tr3_cols の K23 と照らす。勝ち負けは読まない。
入力の表: step_dw7_main、step_bi_table(場面の時刻)、scene_lines_*(場面の行)、step_bl_tri(三角の 2 点)、step_cx2_tri_confirmed(確かめの次の足)。
使い方: python -B step_fz10_k23.py run i n 控え名 / join 控え名。VAR は読みの分かれ(環境変数 FZ10_VAR)。"""
import os, pickle, sys
sys.dont_write_bytecode = True
from step_fz10_common import *
from step_fz10_rows import scene_rows

VAR = set(os.environ.get("FZ10_VAR", "").split())
EPS = 1e-9; Z = 0.03; M5m = np.timedelta64(5, "m")
LOOK = dict(H4=60, H1=240, M15=960); CL = dict(M15=24, H1=6, H4=2); GAP4 = dict(M15=8, H1=2, H4=0)
B = bars()
A = {tf: atr(B[tf], "2022-02-11") for tf in ("M5", "M15", "H1", "H4")}


def atr_all_h1():
    x = B["H1"]; pc = np.r_[np.nan, x["c"][:-1]]; tr = np.fmax(x["h"], pc) - np.fmin(x["l"], pc)
    i0 = int(np.searchsorted(x["end"], np.datetime64("2022-02-11", "ns"), "right")); out = A["H1"].copy()
    out[:i0] = pd.Series(tr).rolling(14, min_periods=1).mean().values[:i0]
    return out


AH = atr_all_h1()
D_SW = {}


def wide_pivots(tf, k=5):
    """左右 k 本の一番(同じ値は左右とも可)。-> (高値の番号, 安値の番号)"""
    if (tf, k) not in D_SW:
        x = B[tf]; h = pd.Series(x["h"]); l = pd.Series(x["l"]); w = 2 * k + 1
        D_SW[tf, k] = (np.flatnonzero(x["h"] >= h.rolling(w, center=True).max().values), np.flatnonzero(x["l"] <= l.rolling(w, center=True).min().values))
    return D_SW[tf, k]


def cond1(px, tf, T):
    up, look = ("H4", 600) if tf != "H4" else ("D", 800)
    n = n_at(B[up], T); x = B[up]; tol = 0.25 * A["H4"][n_at(B["H4"], T) - 1]
    for P, v in zip(wide_pivots(up), (x["h"], x["l"])):
        q = P[(P >= n - look + 5) & (P <= n - 6)]
        if len(q) and np.min(np.abs(v[q] - px)) <= tol + EPS: return True
    return False


def cond2(px, tf, T, brk, atf):
    x = B[tf]; a = A[tf]; n = n_at(x, T); o, h, l, c, end = (x[k] for k in ("o", "h", "l", "c", "end"))
    w0 = max(1, n - LOOK[tf])
    while w0 < n and np.isnan(a[w0]): w0 += 1
    lim = n if brk is None else min(n, n_at(x, brk - M5m))
    hiz, loz = px + Z, px - Z
    first_side = lambda j: 1 if c[j] > hiz else -1 if c[j] < loz else 0          # 触れの始まり(裁きの文)
    side = lambda j: 1 if c[j] - px > Z else -1 if c[j] - px < -Z else 0            # ほかは (終値-px) を 0.03 と比べる
    touch = (l[:n] <= hiz) & (h[:n] >= loz)
    ev = []; k = w0
    while k < n:
        s = first_side(k - 1)
        if not (s and touch[k]): k += 1; continue
        end_j = None; res = None
        for j in range(k, min(k + 6, n)):
            d = s * (c[j] - px)
            if side(j) == s and (d - (Z if "edge" in VAR else 0)) >= a[j] - EPS: end_j, res = j, True; break
            if side(j) == -s: end_j, res = j, False; break
        if res and k < lim: ev.append((k, end_j, s))
        k = (end_j + 1) if end_j is not None else k + 6
    groups = []
    for e in ev:
        if groups and e[0] <= groups[-1][0][0] + CL[tf]: groups[-1].append(e)
        else: groups.append([e])
    first = lambda g: g[0][0]
    last = (lambda g: g[-1][1]) if "lastend" in VAR else (lambda g: g[-1][0])
    keep = []
    for gi, g in enumerate(groups):
        f, la = first(g), last(g)
        lo_i = last(groups[gi - 1]) + 1 if gi else max(0, w0 - LOOK[tf])
        hi_i = first(groups[gi + 1]) if gi + 1 < len(groups) else n

        def look(seq):
            sd, d = 0, 0.0
            for j in seq:
                v = side(j)
                if v and not sd: sd = v
                if sd and v == -sd: break
                if sd: d = max(d, abs(c[j] - px))
            return sd, d
        s1, d1 = look(range(f - 1, lo_i - 1, -1)); s2, d2 = look(range(la + 1, hi_i))
        need = 0.5 * a[f] - 1e-9
        if s1 and s2 == -s1: continue
        if not s1 or d1 < need: continue
        if s2 == s1 and d2 >= need: keep.append(g)
    out = []
    for g in keep:
        if len(g) == 1:
            f = g[0][0]; s = g[0][2]
            reach = lambda j: (l[j] <= hiz) if s > 0 else (h[j] >= loz)
            wick = (px - l[f]) if s > 0 else (h[f] - px)
            if first_side(f) == s and not reach(f - 1) and not (f + 1 < n and reach(f + 1)) and wick > 1.0 * a[f - 1] + EPS: continue
        out.append(g)
    merged = []
    ab = B[atf]; aa = A[atf]
    for g in out:
        if merged:
            p = merged[-1][-1]
            j = n_at(ab, end[first(p)]) - 1
            seg = c[last(p) + 1:first(g)]
            if not (len(seg) and np.max(np.abs(seg - px)) >= 2.0 * aa[j] - EPS): merged[-1].append(g); continue
        merged.append([g])
    return len(merged) >= 3


def cond4(px, tf, T, brk):
    x = B[tf]; c = x["c"]; n = n_at(x, T); stop = n if brk is None else min(n, n_at(x, brk - M5m))
    seg = c[max(0, n - LOOK[tf]):stop] - px; s = np.where(seg > Z, 1, np.where(seg < -Z, -1, 0))
    idx = np.flatnonzero(s); cnt = 0; prev = None
    for i in idx[1:][s[idx][1:] != s[idx][:-1]]:
        if prev is None or i - prev > GAP4[tf]: cnt += 1; prev = i
    return cnt < 3


def four(px, tf, T, brk=None, atf=None):
    return (cond1(px, tf, T), cond2(px, tf, T, brk, atf or tf), abs(px - round(px)) <= 0.20 + EPS, cond4(px, tf, T, brk))


def zones(T):
    out = []
    now = B["M5"]["c"][n_at(B["M5"], T) - 1]; h4a = A["H4"][n_at(B["H4"], T) - 1]
    for tf, look in (("H4", 60), ("H1", 240)):
        x = B[tf]; n = n_at(x, T); o, h, l, c = (x[k] for k in "ohlc"); step = 0.5 * A[tf][n - 1]
        ph, pl = swings(x, 5, 5); items = []
        for q in ph[(ph >= n - look) & (ph <= n - 6)]: items.append((h[q], max(o[q], c[q]), h[q], q))
        for q in pl[(pl >= n - look) & (pl <= n - 6)]: items.append((l[q], l[q], min(o[q], c[q]), q))
        items.sort()
        grp = []
        for it in items:
            if grp and it[0] - grp[-1][0][0] <= step + EPS: grp[-1].append(it)
            else: grp.append([it])
        for g in grp:
            lo = min(i[1] for i in g); hi = max(i[2] for i in g); q = min(i[3] for i in g)
            if hi - lo < 0.03 - EPS: m = (lo + hi) / 2; lo, hi = m - 0.015, m + 0.015
            dist = max(lo - now, now - hi, 0)
            if dist <= h4a + EPS: out.append(dict(tf=tf, lo=lo, hi=hi, q=int(q), dist=dist, now=now, start=x["end"][max(0, n - look)]))
    return out


def break_time(z, T, s):
    edge = z["hi"] if s > 0 else z["lo"]
    x = B[z["tf"]]; conf = x["end"][z["q"] + 5]
    m = B["M5"]; am = A["M5"]; nm = n_at(m, T)
    j = np.arange(max(1, int(np.searchsorted(m["end"], conf, "left"))), nm - 1)
    o, c = m["o"], m["c"]
    body = s * (c - o)
    ok = ((s * c[j] >= s * edge + 0.3 * am[j] - EPS) & (s * (c[j] - o[j]) > 0) & (s * (c[j + 1] - c[j]) > 0) & (s * c[j - 1] < s * edge + 0.3 * am[j])
          & ((body[j] >= am[j] - EPS) | (body[j + 1] >= am[j + 1] - EPS)))
    cand = list(m["end"][j[ok]])
    h = B["H1"]; nh = n_at(h, T); beyond = s * (h["c"][:nh] - edge) > Z
    k0 = max(1, int(np.searchsorted(h["end"], conf, "right")))
    if nh >= 4:
        four_ = beyond[:-3] & beyond[1:-2] & beyond[2:-1] & beyond[3:]
        for k in range(k0, nh - 3):
            if four_[k] and not beyond[k - 1]: cand.append(h["end"][k])
    back = np.flatnonzero((h["c"][:nh] < z["lo"] - Z) if s > 0 else (h["c"][:nh] > z["hi"] + Z))
    got = []
    for t in cand:
        bi = int(np.searchsorted(h["end"], t, "left")); i = int(np.searchsorted(back, bi, "left"))
        if i: got.append((back[i - 1], t))
    if not got: return None
    new = max(g[0] for g in got)
    return min(t for b, t in got if b == new)


def broken(z, bt, T, s):
    h = B["H1"]; nh = n_at(h, T); o, hi_, lo_, c = (h[k] for k in "ohlc")
    bi = int(np.searchsorted(h["end"], bt, "left")); L, U = z["lo"], z["hi"]
    if s > 0: away = (lo_[:nh] > U + Z) & (c[:nh] >= U + 1.0 * AH[:nh] - EPS)
    else: away = (hi_[:nh] < L - Z) & (c[:nh] <= L - 1.0 * AH[:nh] + EPS)
    w = np.flatnonzero(away[bi + 1:]); ret = None
    if len(w):
        for j in range(bi + 1 + w[0] + 1, nh):
            tip = lo_[j] if s > 0 else hi_[j]
            inside = L - Z - EPS <= tip <= U + Z + EPS
            if s > 0: okk = inside and c[j] > U and not c[j - 1] < L - Z
            else: okk = inside and c[j] < L and not c[j - 1] > U + Z
            if okk: ret = j
    after = c[(ret if ret is not None else bi) + 1:nh]
    far = (lambda v: v < L - Z) if s > 0 else (lambda v: v > U + Z)
    return bool(np.any(far(after))) or bool(far(z["now"]))


def role(T, s, E, atf=None):
    zs = zones(T)
    zs.sort(key=lambda z: (round(z["dist"], 9), round(abs((z["lo"] + z["hi"]) / 2 - z["now"]), 9), 0 if z["tf"] == "H4" else 1, z["lo"]))
    for z in zs:
        if not ((z["now"] >= z["lo"] - EPS) if s > 0 else (z["now"] <= z["hi"] + EPS)): continue
        bt = break_time(z, T, s)
        if bt is None or broken(z, bt, T, s): return None
        lo, hi = round(z["lo"], 3), round(z["hi"], 3)
        near = max(lo - E, E - hi, 0) <= A["H1"][n_at(B["H1"], T) - 1] + EPS
        f = four(round((lo + hi) / 2, 4), z["tf"], T, atf=atf)
        return dict(lo=lo, hi=hi, tf=z["tf"], near=bool(near), dn=sum(f), f=f)
    return None


def main(i0, n, name):
    M = rd("step_dw7_main"); bi = rd("step_bi_table").set_index("id"); G = scene_rows(); keys = set(G.groups)
    tri = rd("step_bl_tri").set_index("id"); cf = rd("step_cx2_tri_confirmed").set_index("id")
    ns = lambda t: np.datetime64(t[:16], "ns")
    res = []
    for r in M.iloc[i0::n].itertuples():
        i = r.id
        if not used(i): continue
        T = ns(r.入る時刻_utc); s = 1 if r.向き == "買い" else -1; E = float(r.入る値段)
        an = flat = atf = None; info = ""
        if r.形 == "e2":
            b = bi.loc[i]; ST = ns(b.time_utc); g = G.get_group((b.time_utc, b.side))
            rows = g[g.type == "4"]
            if not len(rows): rows = g[g.type.isin(["2", "3"])]
            if len(rows):
                def key(q):
                    d = 1e9
                    if q.after_touch_t:
                        j = n_at(B["M5"], ns(q.after_touch_t)) - 1
                        d = round(abs((B["M5"]["l" if s > 0 else "h"][j]) - float(q.line_px)), 6)
                    return (d, dict(H4=0, H1=1, M15=2, M5=3)[q.tf], float(q.line_px), q.a_t, q.b_t)
                q = min(rows.itertuples(), key=key)
                px = float(q.line_px); tf = q.tf if q.tf in ("H4", "H1", "M15") else "M15"
                brk = min(ns(v.time_utc) for v in rows.itertuples() if abs(float(v.line_px) - px) < 0.0006)
                f = four(px, tf, ST, brk); an = sum(f); atf = None if "noatf" in VAR else tf; info = f"{px} {tf} {''.join('1' if v else '0' for v in f)}"
        else:
            base = i.replace("_cf", ""); t = tri.loc[base]; up = t.c_side == "上"; pre = "upper" if up else "lower"
            x = B[t.tf]; ia, ib = (n_at(x, ns(t[f"{pre}_{k}_t"])) for k in "ab")
            # 点の時刻は足の始まり
            ia, ib = (int(np.searchsorted(x["end"], ns(t[f"{pre}_{k}_t"]), "right")) for k in "ab")
            pa, pb = float(t[f"{pre}_a_px"]), float(t[f"{pre}_b_px"]); found = ns(t.found_t)
            if abs(pa - pb) <= 0.25 * A[t.tf][n_at(x, found) - 1] + EPS:
                when = ns(t.c_break_t) if r.形 == "c" else ns(cf.at[base, "次の足_終わり"])
                k = n_at(x, when) - 1
                px = round(pa + (pb - pa) / (ib - ia) * (k - ia), 3)
                tf = "M15" if t.tf == "M5" else t.tf
                f = four(px, tf, when, found); flat = all(f); info = f"flat {px} {tf} {''.join('1' if v else '0' for v in f)}"
        z = role(T, s, E, atf); near = bool(z and z["near"]); dn = z["dn"] if z else None
        if r.形 == "e2": ans = "対象外" if an is None and not near else "○" if an == 4 or (near and dn == 4) else "×"
        else: ans = "○" if flat or (near and dn == 4) else "×" if flat is not None or near else "対象外"
        res.append(dict(id=i, 形=r.形, 組=r.組_合わせ, K23=ans, an=an, dn=dn, near=near, lo=z["lo"] if z else None, hi=z["hi"] if z else None, info=info))
    (W / f"k23_{name}_{i0}.pkl").write_bytes(pickle.dumps(res))


def join(name, n):
    X = pd.DataFrame(sum((pickle.loads((W / f"k23_{name}_{i}.pkl").read_bytes()) for i in range(n)), [])).set_index("id")
    t = rd("step_tr3_cols").set_index("id").loc[X.index]
    num = lambda c: pd.to_numeric(t[c], errors="coerce")
    d = X.K23 != t.K23_新
    an = (X.an.astype(float).fillna(-1) != num("K23_場面の条件数_新").fillna(-1)) & (X.形 == "e2")
    lo = (X.lo.astype(float).fillna(-1) - num("K23_帯下").fillna(-1)).abs() > 0.0015
    dn = (X.dn.astype(float).fillna(-1) != num("K23_役割の条件数_新").fillna(-1)) & ~lo
    m = X.組 == "主"
    for k, v in (("答え", d), ("場面の線の条件数", an), ("帯", lo), ("帯が同じで条件数", dn)): print(k, "違い", int(v.sum()), "主", int((v & m).sum()))
    print("行", len(X), "near違い", int((X.near != (t.K23_近い_新 == "True")).sum()))
    for lab, v in (("答え", d), ("an", an), ("帯", lo), ("dn", dn)):
        for i in X.index[v][:6]: print(lab, i, X.at[i, "形"], X.at[i, "K23"], X.at[i, "an"], X.at[i, "dn"], X.at[i, "near"], X.at[i, "lo"], X.at[i, "hi"], X.at[i, "info"], "| 表", t.at[i, "K23_新"], t.at[i, "K23_場面の線"], t.at[i, "K23_場面の条件数_新"], t.at[i, "K23_帯下"], t.at[i, "K23_帯上"], t.at[i, "K23_役割の条件数_新"], t.at[i, "K23_近い_新"])
    X.to_csv(W / f"k23_{name}.csv")


if __name__ == "__main__":
    if sys.argv[1] == "run": main(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else: join(sys.argv[2], int(sys.argv[3]))
