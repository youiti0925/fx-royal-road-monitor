"""実験。観測専用 / 売買未使用。FZ14: step_gb4_cols(決め 63・65・66)を文だけから。FZ12(gb3 で違い 0)に次を足す。
 決め66/63 = step_k36_rule.md 7・20、step_k09_k40_rule.md 4: 抜け(使う・前の・抜け返し)は見る本数の最初の足が閉じた後から。
 決め65 = step_k36_rule.md 9・16: 触れた足のまとめは数え始めから 1 回。回の最初の足が戻りの足より後の回だけ数える。
 K40 の戻りの始まりは step_fr7_cols(step_k09_k40_rule.md 12)。VAR nocut16 = 規則16 の数え直しに前の抜けの切りを当てない読み。
勝ち負けは読まない。gb3/gb4 のコードは読まない。使い方: run i n / cmp n"""
import os, pickle, sys
sys.dont_write_bytecode = True
import step_fz12_run as F
from step_fz10_common import *
from step_fz10_k36 import B, AT, MB, EPS, Z, known, with_back, support, make_bands

VAR = set(os.environ.get("FZ14_VAR", "").split())
W4 = S / ("fz14" + "".join(sorted(VAR))); W4.mkdir(exist_ok=True)


def stops_(g, n, lo, hi, first, upto_bb, cut=None, from_=None):
    h, l, c = g["h"][:n], g["l"][:n], g["c"][:n]
    t = np.flatnonzero((h >= lo - Z - EPS) & (l <= hi + Z + EPS)); t = t[t >= first]
    if not len(t): return []
    side = np.where(c > hi + EPS, 1, np.where(c < lo - EPS, -1, 0)); nz = np.flatnonzero(side); out = []
    for v in np.split(t, np.flatnonzero(np.diff(t) >= 3) + 1):
        a, b = v[0], v[-1]
        if cut is not None and not a > cut: continue
        if from_ is not None and not a >= from_: continue
        i = int(np.searchsorted(nz, a, "left"))
        if not i or side[nz[i - 1]] != -1 or np.any(side[a:b + 1] == 1): continue
        j = int(np.searchsorted(nz, b, "right"))
        if j >= len(nz) or side[nz[j]] != -1: continue
        if a < upto_bb and nz[j] < upto_bb: out.append(int(b))
    return out


def restart(cand, back, tb, bb):
    rets = []
    for t_, pbb, _ in cand:
        if t_ < tb:
            i = int(np.searchsorted(back, pbb, "left"))
            if i < len(back) and back[i] < bb: rets.append(back[i])
    return int(max(rets)) if rets else None


def judge(stf, ftf, s, lo, hi, tfb, T, look, now, far):
    g = MB[stf, s]; n = n_at(g, T); a_s = AT[stf]; c = g["c"][:n]
    nb = n_at(B[tfb], T); conf = B[tfb]["end"][max(0, nb - look)]
    first = int(np.searchsorted(g["end"], conf, "left"))
    back = np.flatnonzero(c < lo - Z - EPS); cand = with_back(known(ftf, stf, s, hi, conf, T), back)
    R = dict(ans="×", stage=0, tb=None, st=[], bb=None)
    if not cand:
        st = stops_(g, n, lo, hi, first, n); R["st"] = st
        if len(st) >= 2: R.update(stage=2, bb=n)
        return R
    newest = max(x[2] for x in cand)
    tb, bb = min(((t, b) for t, b, k in cand if k == newest), key=lambda x: (x[1], x[0]))
    st = stops_(g, n, lo, hi, first, bb, restart(cand, back, tb, bb))
    R.update(tb=tb, st=st, bb=bb)
    if len(st) < 2: R["stage"] = 1; return R
    sup = support(g, a_s, n, lo, hi, bb)
    ans = "まだ" if sup is None else "○"
    if np.any(c[(sup if sup is not None else bb) + 1:] < lo - Z - EPS) or now < lo - Z - EPS: ans = "×"
    atr_now = a_s[n - 1]
    seg = c[-120:]; v = np.where(seg > hi + atr_now + EPS, 1, np.where(seg < lo - atr_now - EPS, -1, 0)); v = v[v != 0]
    if len(v) and int((v[1:] != v[:-1]).sum()) >= 4: ans = "×"
    wtf = "D" if stf == "D" else "H4"
    if hi - lo > AT[wtf][n_at(B[wtf], T) - 1] + EPS: ans = "×"
    if far and ans == "○" and now - hi > atr_now + EPS: ans = "×"
    if ans != "×":
        opp = [x for x in with_back(known(ftf, stf, -s, -lo, conf, T), np.flatnonzero(c > hi + Z + EPS)) if x[0] > tb]
        if opp:
            before, ans = ans, "×"
            ot, obb, _ = max(opp, key=lambda x: x[0])
            again = [x for x in cand if x[0] > ot]
            if again and before == "○":
                t2, b2, _ = min(again, key=lambda x: (x[1], x[0]))
                cut = None if "nocut16" in VAR else restart(cand, back, t2, b2)
                st2 = stops_(g, n, lo, hi, first, b2, cut, from_=obb)
                if len(st2) >= 2:
                    s2 = support(g, a_s, n, lo, hi, b2)
                    if s2 is not None and not np.any(c[s2 + 1:] < lo - Z - EPS) and not now < lo - Z - EPS:
                        ans = before; R.update(tb=t2, st=st2, bb=b2)
    R["ans"] = ans; R["stage"] = 5 if ans == "○" else 4 if ans == "まだ" else 3
    return R


def judge2(s, lo, hi, q0, tfb, T, look, now): return judge("H1", "M5", s, lo, hi, tfb, T, look, now, True)


def d_roles(T, s):
    now = s * F.m5["c"][n_at(F.m5, T) - 1]; out = []
    for lo, hi, q in make_bands("D", T, 800):
        L, U = (lo, hi) if s > 0 else (-hi, -lo)
        if judge("D", "D", s, L, U, "D", T, 800, now, False)["ans"] == "○": out.append((lo, hi))
    return out


def inout(s, lo, hi, st, bb, T):
    if len(st) < 2 or bb is None: return None
    g = MB["H1", s]; n = n_at(g, T); cnt = 0; out = False
    for v in g["c"][st[1] + 1:min(bb, n)]:
        if v > hi + EPS: out = True
        elif v < lo - EPS and out: cnt += 1; out = False
    return cnt


F.judge2 = judge2; F.d_roles = d_roles; F.inout = inout
_k36 = F.k36_


def k36_rec(T, s, E):
    a, rep, res = _k36(T, s, E)
    if res and a != "○": rep = min(res, key=lambda r: (-r["stage"], r["dist"], round(r["hi"] - r["lo"], 6)))   # step_k36_rule.md 18(同じなら幅が狭い方)
    k36_rec.last = (rep, res); return a, rep, res


F.k36_ = k36_rec


def main(i0, n):
    M = rd("step_dw7_main"); start = rd("step_fr7_cols").set_index("id")["戻りの始まり"]; out = []
    for r in M.iloc[i0::n].itertuples():
        o = F.one(r, start)
        # K30/K29 の軸(決まりは許された文に無い。理由の文「K31/K36 が ○ で帯まで1時間足ATR以内」の読み。型の線の軸は表から借りる)
        T = np.datetime64(r.入る時刻_utc[:16], "ns"); E = float(r.入る値段); h1 = AT["H1"][n_at(B["H1"], T) - 1]
        dist = lambda a, b: max(a - E, E - b, 0)
        rep, res = k36_rec.last
        o["fib"] = "○" if o["K31"] == "○" and dist(o["plo"], o["phi"]) <= h1 + EPS else "×"
        o["flip"] = "○" if o["K36"] == "○" and dist(rep["lo"], rep["hi"]) <= h1 + EPS else "×"
        o["flip_any"] = "○" if any(x["ans"] == "○" and dist(x["lo"], x["hi"]) <= h1 + EPS for x in res) else "×"
        out.append(o)
    (W4 / f"r_{i0}.pkl").write_bytes(pickle.dumps(out))


def cmp(n):
    X = pd.DataFrame(sum((pickle.loads((W4 / f"r_{i}.pkl").read_bytes()) for i in range(n)), [])).set_index("id")
    t = rd("step_gb4_cols").set_index("id").loc[X.index]; last = np.array([not used(i) for i in X.index]); m = X.組 == "主"
    num = lambda s: pd.to_numeric(s, errors="coerce")

    def rep(name, d, base=None):
        a = d & ~last
        print(f"{name}: 違い {int(a.sum())} 主 {int((a & m).sum())} / 最後の20: {int((d & last).sum())}", list(X.index[a][:6]))
    print("行", len(X), "VAR", VAR or "-")
    for k in ("K36", "K31", "K09", "K40"): rep(k, X[k] != t[f"{k}_新"])
    for k in ("fib", "flip", "flip_any"): rep("軸 " + k, X[k] != t["ax_fib_新" if k == "fib" else "ax_flip_新"])
    line = t.K29K30_根拠.str.contains("型の線")
    cnt = (X.fib == "○").astype(int) + (X.flip == "○").astype(int) + line.astype(int)
    rep("K30(型の線の軸は借り)", pd.Series(np.where(cnt >= 2, "○", "×"), X.index) != t.K30_新)
    rep("K29(同)", pd.Series(np.where(cnt >= 3, "○", "×"), X.index) != t.K29_新)
    ok = (X.K36 == "○") & (t.K36_新 == "○")
    rep("K36○の帯の上下・足", ok & ~(((X.lo - num(t.K36_帯の下端)).abs() < .0015) & ((X.hi - num(t.K36_帯の上端)).abs() < .0015) & (X.tf == t.K36_帯の足)))
    rep("K36○の抜けた時刻", ok & (X.tb != t.K36_抜けた時刻.str[:16])); rep("K36○の出入り", ok & (num(X.io) != num(t.K36_抜け前の出入り回数)))
    rep("K31○の帯", (X.K31 == "○") & (t.K31_新 == "○") & ~(((X.plo - num(t.K31_帯の下端)).abs() < .0015) & ((X.phi - num(t.K31_帯の上端)).abs() < .0015)))
    o4 = (X.K40 == "○") & (t.K40_新 == "○")
    rep("K40○の足の時刻", o4 & (X.t != t.K40_足の時刻.str[:16]))
    zlo = X.get("zlo")
    rep("K36 全行の代表の帯(表の列)", (num(t.K36_帯の下端).notna() | X.lo.notna()) & ~(((X.lo - num(t.K36_帯の下端)).abs() < .0015) & ((X.hi - num(t.K36_帯の上端)).abs() < .0015) & (X.tf == t.K36_帯の足)))
    rep("K36 数え直し後の止まり", num(X.nst).fillna(-1) != num(t.K36_数え直し後の止まり回数).fillna(-1))
    rep("K36 帯の本数", (X.n_ok != num(t["K36_○の帯の本数"])) | (X.n != num(t.K36_候補の帯の本数)))
    X.to_csv(W4 / "x.csv")


if __name__ == "__main__":
    if sys.argv[1] == "run": main(int(sys.argv[2]), int(sys.argv[3]))
    else: cmp(int(sys.argv[2]))
