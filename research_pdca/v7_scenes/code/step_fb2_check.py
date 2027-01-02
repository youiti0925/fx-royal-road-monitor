"""手順FB2 の確かめ。python -B step_fb2_check.py cut(30行: 入る時刻より後の足を消して作り直す) / other(200行: 別の書き方) / add4(30行: 作り方が元の表を再現するか)。勝ち負けは読まない。"""
import sys
import time
import step_fb_common as C
import step_fb_a as A
import step_fb2 as F
from step_fb_check import cut_d, spread
np, pd, read = C.np, C.pd, C.read
OK, NG, NA, CLEAR, CAND = C.OK, C.NG, C.NA, C.CLEAR, C.CAND


def load():
    X = pd.read_csv(C.TAB / "step_fb2_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    return X, C.main_rows().set_index("id", drop=False), F.got("a"), F.got("k39", F.WD), F.base().set_index("id")


def picks(X, M, a, k39, na, nt, nk):
    brk = sorted(i for i, p in a.items() if p["state"] in CLEAR + CAND and p["brk_t"])
    must = sorted(i for i in brk if "三角が終わった後" in X.反対側の理由[i])[:8] + sorted(i for i in brk if X.K33_反対側を先に抜けていた[i] == OK)[:5]
    rest = [i for i in brk if i not in must]
    return must + spread(rest, na - len(must)), spread(sorted(M.id[M["形"] != "e2"]), nt), spread(sorted(k39), nk)


def col(X, i):
    return (X.K33_反対側を先に抜けていた[i], X.反対側を抜けた足[i], "三角が終わった後" in X.反対側の理由[i])


def cut():
    t0 = time.time(); X, M, a, k39, Bx = load(); P1, P2, P3 = picks(X, M, a, k39, 16, 7, 7)
    d, _ = C.DN.load(); D, bl, cf = F.tri_lines(); DR = C.load("fbdr", "step_dr_cols.py"); D3 = C.load("fbd3", "step_dn3_build.py"); TF = C.tfs(); bad = []
    for i in P1:
        r = M.loc[i].to_dict(); T, s = C.when(r); x = cut_d(d, T); p = A.one(x, r, a[i]["tf"])
        own5 = F.ix(x, "M5", p["brk_t"]); up, dn = (p["ln"], p["other_ln"]) if s > 0 else (p["other_ln"], p["ln"])
        after = "フラッグ" not in p["pat"] and F.crossed(x, p["tf"], up, dn, own5)
        w = "" if after else F.opposite_first(x, p["tf"], up, dn, s, own5)
        got = (NA if after else OK if w else NG, w, bool(after))
        if got != col(X, i): bad.append((i, got, col(X, i)))
    for i in P2:
        r = M.loc[i].to_dict(); T, _s = C.when(r); z = F.tri_one(cut_d(d, T), D, bl, cf, r)
        got = (NA if z["after"] or not z["brk_t"] else OK if z["opp"] else NG, z["opp"] or "", z["after"])
        if got != col(X, i): bad.append((i, got, col(X, i)))
    for i in P3:
        r = M.loc[i].to_dict(); T, _s = C.when(r); v = k39[i]; x = cut_d(d, T)
        h = F.hits(*F.skel(DR, x, v["tf"], x.n_at(v["tf"], T), min(q[0] for q in v["pts"]), 2), v["pts"])
        if h != v["h2"]: bad.append((i, "K39", h, v["h2"]))
    for i in F.BROKEN5:
        r = M.loc[i].to_dict(); T, _s = C.when(r); name = X.K38_型の名前_fb2[i]
        q = F.k34_points(cut_d(d, T), D3, r, name, TF[i])
        if q is None or str(round(q["depth"], 3)) != X.K34_深さATR_fb2[i]: bad.append((i, "K34"))
    print("後の足を消して作り直し", len(P1) + len(P2) + len(P3), "行+K34の5行 違い", len(bad), bad[:6], f"{time.time() - t0:.0f}秒")


def cross_x(up, dn):
    """2本が交わる足の添字(直線の式で解く)。交わらないなら inf"""
    f0 = float(read.v6h.at(up, 0) - read.v6h.at(dn, 0)); k = float(read.v6h.at(up, 1000) - read.v6h.at(dn, 1000)) - f0
    return -f0 * 1000 / k if k < 0 else np.inf


def opp_other(d, tf, up, dn, s, own5, flag):
    ln = dn if s > 0 else up; born = int(ln[2]) + read.WING[tf] + 1; z0 = d.n_at("M5", d.end[tf][born - 1])
    if own5 - z0 < 2: return ""
    idx = np.arange(z0, own5); m = np.searchsorted(d.end[tf], d.end["M5"][idx - 1], "right")          # 5分足の始まりまでに閉じた型の足の数
    c = d.arr["M5"][3][idx]; out = -s * (c - read.v6h.at(ln, m)); atr = d.X["atr"]["M5"][idx]
    ok = (out[:-1] > 0) & (out[:-1] >= .3 * atr[:-1] - 1e-9) & (-s * np.diff(c) > 1e-9) & (flag | (m[1:] < cross_x(up, dn) - 1e-9))
    w = np.flatnonzero(ok)
    return str(d.end["M5"][idx[w[0] + 1]])[:16] if len(w) else ""


def swings2(h, l, c, k):
    n = len(h); H, L = pd.Series(h), pd.Series(l); w = 2 * k + 1
    mx, mn = H.rolling(w, center=True).max(), L.rolling(w, center=True).min()
    pc = pd.Series(c).shift(1); pc.iloc[0] = c[0]
    tr = np.maximum(H - L, np.maximum((H - pc).abs(), (L - pc).abs())); tr.iloc[0] = h[0] - l[0]
    thr = (tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean() * .3).fillna(0).clip(lower=1e-9)
    got = [(j, float(h[j]), "H") for j in range(k, n - k) if h[j] == mx[j] and h[j] - mn[j] >= thr[j]]
    got += [(j, float(l[j]), "L") for j in range(k, n - k) if l[j] == mn[j] and mx[j] - l[j] >= thr[j]]
    return sorted(got, key=lambda q: q[0])


def k39_other(d, tf, n, pts):
    s = max(0, min(q[0] for q in pts) - 20); _o, h, l, c = (np.asarray(v[s:n], float) for v in d.arr[tf])
    pc = np.r_[c[0], c[:-1]]; atr = float(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))[-14:].mean())
    kept = []
    for j, p, kind in swings2(h, l, c, 2):
        if not kept: kept.append((j, p, kind)); continue
        pj, pp, pk = kept[-1]; more = p > pp if kind == "H" else p < pp
        if j - pj >= 2 and kind != pk:
            if abs(p - pp) >= .8 * atr: kept.append((j, p, kind))
        elif kind == pk and more: kept[-1] = (j, p, kind)
    return sum(any(kind == kk and abs(i - s - j) <= 2 and abs(p - pp) <= .25 * atr + 1e-9 for j, pp, kk in kept) for i, p, kind in pts)


def other():
    t0 = time.time(); X, M, a, k39, Bx = load(); P1, P2, P3 = picks(X, M, a, k39, 70, 30, 100)
    d, _ = C.DN.load(); D, bl, cf = F.tri_lines(); bad = []
    for i in P1:
        r = M.loc[i].to_dict(); T, s = C.when(r); p = a[i]; own5 = F.ix(d, "M5", p["brk_t"]); flag = "フラッグ" in p["pat"]
        up, dn = (p["ln"], p["other_ln"]) if s > 0 else (p["other_ln"], p["ln"])
        after = not flag and d.n_at(p["tf"], read.prev5(d, own5)) >= cross_x(up, dn) - 1e-9
        w = "" if after else opp_other(d, p["tf"], up, dn, s, own5, flag)
        got = (NA if after else OK if w else NG, w, bool(after))
        if got != col(X, i): bad.append((i, got, col(X, i)))
        old = Bx.K33[i]; st = p["state"]
        want = (old or NG) if after and old != OK else Bx.K33_m162[i]
        if i not in F.NEW and X.K33_fb2[i] != want: bad.append((i, "K33", want, X.K33_fb2[i]))
    for i in P2:
        r = M.loc[i].to_dict(); T, s = C.when(r); z = F.tri_one(d, D, bl, cf, r)
        if not z["brk_t"]: got = (NA, "", False)
        else:
            j = F.ix(d, z["tf"] if r["形"] == "c" else "M5", z["brk_t"])
            own5 = int(np.searchsorted(d.end["M5"], d.end[z["tf"]][j - 1], "right")) if r["形"] == "c" else j
            m = j if r["形"] == "c" else d.n_at(z["tf"], read.prev5(d, j)); flag = "フラッグ" in z["name"]
            after = not flag and m >= cross_x(z["up"], z["dn"]) - 1e-9
            w = "" if after else opp_other(d, z["tf"], z["up"], z["dn"], s, own5, flag)
            got = (NA if after else OK if w else NG, w, bool(after))
        if got != col(X, i): bad.append((i, got, col(X, i)))
    for i in P3:
        r = M.loc[i].to_dict(); T, _s = C.when(r); v = k39[i]; h = k39_other(d, v["tf"], d.n_at(v["tf"], T), v["pts"])
        if h != v["h2"]: bad.append((i, "K39", h, v["h2"]))
    print("別の書き方", len(P1) + len(P2) + len(P3), "行 違い", len(bad), bad[:8], f"{time.time() - t0:.0f}秒")


def add4():
    """増えた4行と同じ作り方を当てた、答えのある30行で元の表と比べる。"""
    AX = F.got("axes", F.WD / "add4"); N38 = F.got("k38", F.WD / "add4"); N23 = F.got("k23my", F.WD / "add4")
    ids = [i for i in N38 if i not in F.NEW]; diff = []
    for name, cols in (("step_dn3_k33", ["K33_all"]), ("step_dn3_axes", ["ax_pat", "axis_n", "K29", "K30"])):
        now = AX[name].set_index("id"); old = C.tab(name).set_index("id")
        diff += [(i, c, old.at[i, c], now.at[i, c]) for i in ids if i in old.index for c in cols if str(old.at[i, c]) != str(now.at[i, c])]
    old = C.tab("step_dl2d_k38").set_index("id")
    diff += [(i, c, old.at[i, c], N38[i][c]) for i in ids for c in ("K38", "K39", "K38_name") if old.at[i, c] != N38[i][c]]
    old = pd.concat([C.tab("step_cz_k23"), C.tab("step_cz_k23_add")]).drop_duplicates("id", keep="last").set_index("id")
    diff += [(i, "K23", old.at[i, "K23_entry"], N23[i]["K23_entry"]) for i in ids if old.at[i, "K23_entry"] != N23[i]["K23_entry"]]
    print("同じ作り方で元の表を再現", len(ids), "行 違い", len(diff), diff[:8])


if __name__ == "__main__":
    {"cut": cut, "other": other, "add4": add4}[sys.argv[1]]()
