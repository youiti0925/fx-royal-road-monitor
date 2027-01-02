"""実験。観測専用。FZ10: K36 を notes/step_k36_rule.md の文だけから作り直して step_gb3_cols の K36 と照らす。勝ち負けは読まない。
同じ部品を日足の役割の帯(step_k09_k40_rule.md の 4)にも使う(step_fz10_k40.py)。使い方: run i n / join n"""
import os, pickle, sys
sys.dont_write_bytecode = True
from step_fz10_common import *

EPS = 1e-6; Z = 0.03
VAR = set(os.environ.get("FZ10_VAR", "").split())
B = bars()
AT = {tf: atr(B[tf], "2022-02-11") for tf in ("M5", "H1", "H4")}; AT["D"] = atr(B["D"])


def mirror(x, s):
    if s > 0: return x
    return dict(o=-x["o"], h=-x["l"], l=-x["h"], c=-x["c"], end=x["end"])


MB = {(tf, s): mirror(B[tf], s) for tf in ("M5", "H1", "H4", "D") for s in (1, -1)}
BRK = {}


def breaks(ftf, stf, s, hi, conf):
    """帯の端 hi(向きをそろえた値)の抜け。conf より後に閉じる足。-> [(時刻, 抜けの足の番号(stf))] 全期間(時刻順)"""
    f = MB[ftf, s]; a = AT[ftf]; g = MB[stf, s]
    k0 = max(1, int(np.searchsorted(f["end"], conf, "right"))); n = len(f["c"])
    j = np.arange(k0, n - 1); c, o = f["c"], f["o"]
    ok = ((c[j] >= hi + 0.3 * a[j] - EPS) & (c[j - 1] < hi + 0.3 * a[j] - EPS) & (c[j] > o[j]) & (c[j + 1] > c[j])
          & ((np.abs(c[j] - o[j]) >= a[j] - EPS) | (np.abs(c[j + 1] - o[j + 1]) >= a[j + 1] - EPS)))
    jj = j[ok]
    out = [(f["end"][i], int(np.searchsorted(g["end"], f["end"][i], "left")), f["end"][i + 1]) for i in jj]
    up = g["c"] > hi + Z + EPS; m = len(up)
    four = up[:-3] & up[1:-2] & up[2:-1] & up[3:]
    for k in np.flatnonzero(four):
        if k >= 1 and not up[k - 1] and g["end"][k] > conf: out.append((g["end"][k], int(k), g["end"][k + 3]))
    out.sort(key=lambda x: x[0])
    return out                                       # 3 つ目 = その抜けが分かる足の終わり


def known(ftf, stf, s, hi, conf, T):
    key = (ftf, s, round(float(hi), 6), conf)
    if key not in BRK: BRK[key] = breaks(ftf, stf, s, hi, conf)
    return [(t, bb) for t, bb, seen in BRK[key] if seen <= T]


def with_back(br, back):
    out = []
    for t, bb in br:
        i = int(np.searchsorted(back, bb, "left"))
        if i: out.append((t, bb, int(back[i - 1])))
    return out


def count_stops(g, n, lo, hi, first, upto_bb, cut=None):
    """止まりの回数。g=止まりの足、first=数え始めの番号、upto_bb=抜けの足の番号。"""
    h, l, c = g["h"][:n], g["l"][:n], g["c"][:n]
    t = np.flatnonzero((h >= lo - Z - EPS) & (l <= hi + Z + EPS))
    t = t[t >= first]
    if cut is not None: t = t[t > cut]
    if not len(t): return 0
    side = np.where(c > hi + EPS, 1, np.where(c < lo - EPS, -1, 0)); nz = np.flatnonzero(side)
    brk = np.flatnonzero(np.diff(t) >= 3) + 1
    cnt = 0
    for v in np.split(t, brk):
        a, b = v[0], v[-1]
        i = int(np.searchsorted(nz, a, "left"))
        if not i or side[nz[i - 1]] != -1: continue
        if np.any(side[a:b + 1] == 1): continue
        j = int(np.searchsorted(nz, b, "right"))
        if j >= len(nz) or side[nz[j]] != -1: continue
        if a < upto_bb and nz[j] < upto_bb: cnt += 1
    return cnt


def support(g, atr_s, n, lo, hi, bb):
    h, l, c = g["h"][:n], g["l"][:n], g["c"][:n]
    away = np.flatnonzero((l > hi + Z + EPS) & (c >= hi + 1.0 * atr_s[:n] - EPS))
    away = away[away >= bb + 1]
    if not len(away): return None
    j = np.arange(away[0] + 1, n)
    ok = (l[j] >= lo - Z - EPS) & (l[j] <= hi + Z + EPS) & (c[j] > hi + EPS) & (c[j - 1] >= lo - Z - EPS)
    return int(j[ok][-1]) if ok.any() else None


def judge(stf, ftf, s, lo, hi, q0, tfb, T, look, now, far, n_extra=False):
    """帯 1 本(lo, hi は向きをそろえた値)。-> (答え, 段, 抜けの時刻)"""
    g = MB[stf, s]; n = n_at(g, T); a_s = AT[stf]
    conf = B[tfb]["end"][q0 + 5]
    nb = n_at(B[tfb], T); t0 = B[tfb]["end"][max(0, nb - look)]; first = int(np.searchsorted(g["end"], t0, "left"))
    c = g["c"][:n]
    up = known(ftf, stf, s, hi, conf, T)
    back = np.flatnonzero(c < lo - Z - EPS)
    cand = with_back(up, back)
    if not cand: return "×", 0, None
    newest = max(x[2] for x in cand)
    tb, bb = min(((t, b) for t, b, k in cand if k == newest), key=lambda x: (x[1], x[0]))
    cut = None
    prior = [x for x in cand if x[0] < tb]
    if prior:
        if "lastback" in VAR: rets = list(back[(back >= min(x[1] for x in prior)) & (back < bb)])
        else:                                                    # 前の抜けごとの、その後の最初の戻り。一番後の物
            rets = []
            for _, pbb, _k in prior:
                i = int(np.searchsorted(back, pbb, "left"))
                if i < len(back) and back[i] < bb: rets.append(back[i])
        if len(rets): cut = int(max(rets))
    stops = count_stops(g, n, lo, hi, first, bb, cut)
    if stops < 2: return "×", 1, tb
    sup = support(g, a_s, n, lo, hi, bb)
    ans = "まだ" if sup is None else "○"
    after = c[(sup if sup is not None else bb) + 1:]
    if np.any(after < lo - Z - EPS) or now < lo - Z - EPS: ans = "×"
    atr_now = a_s[n - 1]
    seg = c[-120:]; v = np.where(seg > hi + atr_now + EPS, 1, np.where(seg < lo - atr_now - EPS, -1, 0)); v = v[v != 0]
    if len(v) and int((v[1:] != v[:-1]).sum()) >= 4: ans = "×"
    wide_atr = AT[tfb if stf == "D" else "H4"][n_at(B[tfb if stf == "D" else "H4"], T) - 1]
    if hi - lo > wide_atr + EPS: ans = "×"
    if far and ans == "○" and now - hi > atr_now + EPS: ans = "×"
    if ans != "×":
        down = known(ftf, stf, -s, -lo, conf, T)          # 逆向き = 値段を返して同じ抜け
        dback = np.flatnonzero(c > hi + Z + EPS)
        opp = [x for x in with_back(down, dback) if x[0] > tb]
        if opp:
            before, ans = ans, "×"
            ot, obb, _ = max(opp, key=lambda x: x[0])
            again = [x for x in cand if x[0] > ot]
            if again and before == "○":
                t2, b2, _ = min(again, key=lambda x: (x[1], x[0]))
                if count_stops(g, n, lo, hi, max(first, obb), b2) >= 2:
                    s2 = support(g, a_s, n, lo, hi, b2)
                    if s2 is not None and not np.any(c[s2 + 1:] < lo - Z - EPS) and not now < lo - Z - EPS: ans = before
    return ans, (3 if ans == "まだ" else 2), tb


def make_bands(tf, T, look):
    x = B[tf]; n = n_at(x, T); o, h, l, c = (x[k] for k in "ohlc"); step = 0.5 * AT[tf][n - 1]
    ph, pl = SW[tf]; items = []
    for q in ph[(ph >= n - look) & (ph <= n - 6)]: items.append((h[q], max(o[q], c[q]), h[q], int(q)))
    for q in pl[(pl >= n - look) & (pl <= n - 6)]: items.append((l[q], l[q], min(o[q], c[q]), int(q)))
    items.sort()
    grp = []
    for it in items:
        if grp and it[0] - grp[-1][0][0] <= step + EPS: grp[-1].append(it)
        else: grp.append([it])
    out = []
    for g in grp:
        lo = min(i[1] for i in g); hi = max(i[2] for i in g); q = min(i[3] for i in g)
        if hi - lo < 0.03 - EPS: m = (lo + hi) / 2; lo, hi = m - 0.015, m + 0.015
        out.append((lo, hi, q))
    return out


SW = {tf: swings(B[tf], 5, 5) for tf in ("H1", "H4", "D")}


def k36(T, s):
    now = B["M5"]["c"][n_at(B["M5"], T) - 1]; h4a = AT["H4"][n_at(B["H4"], T) - 1]
    res = []
    for tf, look in (("H4", 600), ("H1", 240)):
        for lo, hi, q in make_bands(tf, T, look):
            if not (max(lo - now, now - hi, 0) <= h4a + EPS and (now >= lo - EPS if s > 0 else now <= hi + EPS)): continue
            L, U = (lo, hi) if s > 0 else (-hi, -lo)
            ans, stage, tb = judge("H1", "M5", s, L, U, q, tf, T, look, s * now, True)
            res.append((ans, tf, lo, hi, tb, stage, max(lo - now, now - hi, 0)))
    ans = "○" if any(r[0] == "○" for r in res) else "まだ" if any(r[0] == "まだ" for r in res) else "×"
    return ans, res


def main(i0, n):
    M = rd("step_dw7_main"); out = []
    for r in M.iloc[i0::n].itertuples():
        if not used(r.id): continue
        T = np.datetime64(r.入る時刻_utc[:16], "ns"); s = 1 if r.向き == "買い" else -1
        ans, res = k36(T, s)
        ok = [(max(x[2] - float(r.入る値段), float(r.入る値段) - x[3], 0), x[3] - x[2], x[1], x[2], x[3], str(x[4])[:16]) for x in res if x[0] == "○"]
        out.append(dict(id=r.id, 形=r.形, 組=r.組_合わせ, K36=ans, n_ok=len(ok), n=len(res), rep=min(ok) if ok else None, roles=[(x[2], x[3]) for x in res if x[0] == "○" and x[1] == "H4"]))
    (W / f"k36_{i0}.pkl").write_bytes(pickle.dumps(out))


def join(n):
    X = pd.DataFrame(sum((pickle.loads((W / f"k36_{i}.pkl").read_bytes()) for i in range(n)), [])).set_index("id")
    t = rd("step_gb3_cols").set_index("id").loc[X.index]
    d = X.K36 != t.K36_新; m = X.組 == "主"
    print("行", len(X), "一致", int((~d).sum()), "違い", int(d.sum()), "主", int((d & m).sum()))
    print(pd.crosstab(X.K36, t.K36_新).to_string())
    for lab, col in (("○の帯の本数", "n_ok"), ("候補の本数", "n")):
        e = X[col].astype(int) != pd.to_numeric(t["K36_○の帯の本数" if col == "n_ok" else "K36_候補の帯の本数"], errors="coerce").fillna(-1).astype(int)
        print(lab, "違い", int(e.sum()))
    for i in X.index[d][:16]: print(i, X.at[i, "形"], "文", X.at[i, "K36"], X.at[i, "rep"], "表", t.at[i, "K36_新"], t.at[i, "K36_帯の下端"], t.at[i, "K36_帯の上端"], t.at[i, "K36_理由"][:90])
    X.to_pickle(W / "k36.pkl")


if __name__ == "__main__":
    if sys.argv[1] == "run": main(int(sys.argv[2]), int(sys.argv[3]))
    else: join(int(sys.argv[2]))
