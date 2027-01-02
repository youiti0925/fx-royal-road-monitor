"""手順FB の確かめ。python -B step_fb_check.py cut(30行: 入る時刻より後の足を消して作り直す) / other(200行: 抜けと軸を別の書き方で)。"""
import pickle
import sys
import time
import step_fb_common as C
import step_fb_a as A
import step_fb_b as B
np, pd, read = C.np, C.pd, C.read
OK, NG, WAIT, CLEAR, CAND = C.OK, C.NG, C.WAIT, C.CLEAR, C.CAND


def got(n):
    return pickle.loads((C.WORK / f"{n}.pkl").read_bytes())


def spread(ids, n):
    return [ids[int((k + .5) * len(ids) / n)] for k in range(n)]


def picks():
    a, k39 = got("a"), got("k39"); M = C.main_rows()
    pat = sorted(i for i, o in a.items() if o["state"]); tri = sorted(M.id[M["形"] != "e2"])
    return spread(pat, 12), spread(sorted(k39), 10), spread(tri, 8)


def cut_d(d, T):
    """T までに閉じた足だけの写し(step_bc_table.cut と同じ)。"""
    arr = {t: tuple(x[:d.n_at(t, T)] for x in d.arr[t]) for t in d.arr}; end = {t: d.end[t][:d.n_at(t, T)] for t in d.arr}
    atr = {t: a[:max(0, d.n_at(t, T) - d.off.get(t, 0))] for t, a in d.X["atr"].items()}
    x = read.D(arr, end, atr); x.off = d.off; return x


def same(x, y):
    for k in ("pat", "state", "line_px", "brk_t", "dec_t"):
        if str(x.get(k)) != str(y.get(k)): return False
    return True


def cut():
    t0 = time.time(); a, k39, k38, k34, k23 = (got(n) for n in ("a", "k39", "k38", "k34", "k23"))
    P1, P2, P3 = picks(); d, d2 = C.DN.load(); DR = C.load("fbdr", "step_dr_cols.py"); CZ = C.load("fbcz", "step_cz_k23.py"); B5, AU = CZ.mods(); db = B5.B.load(); D3 = C.load("fbd3", "step_dn3_build.py")
    M = C.main_rows().set_index("id", drop=False); TF = C.tfs(); K = C.tab("step_dl2d_k38").set_index("id"); bad = []; n = 0
    for i in P1 + P2 + P3:
        r = M.loc[i].to_dict(); T, s = C.when(r); x, x2 = cut_d(d, T), cut_d(d2, T); tf = TF[i]
        assert x.end["M5"][-1] <= T
        f = dict(場面の足=tf, 流れ_場面の足={1: "上", -1: "下", 0: "レンジ"}[read.shape(x, T, tf)], 流れ_4時間足={1: "上", -1: "下", 0: "レンジ"}[read.shape(x, T, "H4")])
        if f != k38[i]: bad.append((i, "流れ"))
        if i in a and not same(A.one(x, r, tf if tf in ("M15", "M5") else "M15"), a[i]): bad.append((i, "K33"))
        if i in k39 and B.k39(x, x2, r, K.loc[i], tf, DR) != k39[i]: bad.append((i, "K39"))
        if i in k23:
            z = CZ.one(B5, AU, cut_d(db, T), dict(k23_tf="", k23_px="", k23_line_t=""), r["入る時刻_utc"][:16], float(r["入る値段"]), s)
            if str(z) != str(k23[i]): bad.append((i, "K23", z, k23[i]))
        if i in k34 and k34[i]["depth"] != "":
            y = D3.double(x, T, k34[i]["tf"], "二つの底" if s > 0 else "二つの山")
            if y is None or round(y["depth_atr"], 3) != k34[i]["depth"]: bad.append((i, "K34"))
        n += 1
    print("後の足を消して作り直し", n, "行 違い", len(bad), bad[:6], f"{time.time() - t0:.0f}秒")


def state_other(d, T, tf, ln, sg):
    """state_of を読まずに書き直した物。-> 'clear' / 'cand' / 'none'。実体の終値が 0.3×5分ATR 以上外 → 次の足がさらに外 = 確か。その後 0.3ATR 以上中へ戻れば失敗。"""
    born = int(ln[2]) + read.WING[tf] + 1; start = d.n_at("M5", d.end[tf][born - 1]); n = d.n_at("M5", T); c = d.arr["M5"][3]; atr = d.X["atr"]["M5"]
    status = "none"
    for j in range(start, n):
        line = float(read.v6h.at(ln, d.n_at(tf, read.prev5(d, j)))); out = sg * (c[j] - line)
        if status == "clear":
            if out <= -.3 * atr[j] + 1e-9: status = "none"
            continue
        if out <= 0: status = "none"; armed = None; continue
        if status != "none" and armed is not None and sg * (c[j] - c[armed]) > 1e-9: status = "clear"; armed = None; continue
        armed = j if out >= .3 * atr[j] - 1e-9 else None; status = "cand"
    return status


def other():
    t0 = time.time(); a = got("a"); d, _ = C.DN.load(); M = C.main_rows().set_index("id", drop=False)
    X = pd.read_csv(C.TAB / "step_fb_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    D = C.tab("step_dn3_k33").set_index("id"); E = C.tab("step_ea_axes").set_index("id")
    pat = sorted(i for i, o in a.items() if o["state"]); none = sorted(i for i, o in a.items() if not o["state"])
    ids = spread(pat, 160) + spread(none, 40); bad = []
    for i in ids:
        r = M.loc[i].to_dict(); T, s = C.when(r); o = a[i]; x = X.loc[i]; st = "none"
        if o["state"]: st = state_other(d, T, o["tf"], o["ln"], s)
        old = D.K33_all.get(i, ""); want = OK if old == OK or st == "clear" else WAIT if st == "cand" and old else old
        if want != x.K33_m162: bad.append((i, "K33", want, x.K33_m162, o["state"]))
        if i in E.index:
            near = False
            if st == "clear":
                tf = o["tf"]; line = float(read.v6h.at(o["ln"], d.n_at(tf, T))); near = abs(float(r["入る値段"]) - line) * 100 <= float(E.at[i, "atr_h1_pips"]) + 1e-9
            n = int(E.at[i, "ax_fib"] == OK) + int(x.ax_pat == OK or near) + int(E.at[i, "ax_flip"] == OK)
            if str(n) != x.axis_n_m162 or (OK if n >= 2 else NG) != x.K30_m162 or (OK if n == 3 else NG) != x.K29_m162: bad.append((i, "軸", n, x.axis_n_m162))
    print("別の書き方", len(ids), "行 違い", len(bad), bad[:8], f"{time.time() - t0:.0f}秒")


if __name__ == "__main__":
    {"cut": cut, "other": other}[sys.argv[1]]()
