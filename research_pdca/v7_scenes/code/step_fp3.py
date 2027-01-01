"""実験・観測専用。手順FP3: 三角 195 行の K24・K41 を線と同じ関数(step_fd_cols.k24)で付け直す / D03 の山谷を端の足より前から取る /
61.8% を通り過ぎた列を入る時刻の足だけで作る。勝ち負けは読まない。
python3 -B step_fp3.py tri | d03 | k31 | cut tri|d03|k31"""
import sys, time, gzip, pickle, importlib.util
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; W = Path("/tmp/claude-0/s/297670254253/scratchpad/fp3")
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
import numpy as np, pandas as pd
OK, NG, NA, WAIT, eps = "○", "×", "対象外", "まだ", 1e-9
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
main = lambda: rd("step_dw7_main.csv.gz").set_index("id", drop=False)
stamp = lambda t: str(t)[:16]
C_WHY = "三角の今の形は抜けた足で入るので、抜けを確かめた後の戻りがまだ無い → まだ"

def decide(b, line, sg, brk, n):
    """確かめた足 = 抜けた足から後で、線の外へ 5 分足 ATR の 0.3 倍以上で閉じ、次の足も同じ向きの最初の足(c_cf の 89 行の時刻と全部同じ)。次の足は入る時刻まで。"""
    c = b["c"]; A = b["w"]
    return next((j for j in range(brk, n - 1) if sg * (c[j] - line(j)) >= 0.3 * float(A[j]) - eps and sg * (c[j + 1] - c[j]) > eps), None)

class Tri:
    def __init__(self):
        self.FD = L("p3fd", "step_fd_cols.py"); self.R5 = L("p3r5", "step_cx2_trirows5.py"); self.CK = L("p3ck", "step_fd_check.py")
        self.C = self.R5.R3.Ctx(); self.dec = self.R5.decisions(); M = main(); self.M = M[M.形.isin(["c", "c_cf"])]
        self.fo = rd("step_fo_cols.csv.gz").set_index("id"); self.tri5 = rd("step_cx2_trirows5.csv.gz").set_index("id")
        self.g = rd("step_fg_k40.csv.gz").set_index("id"); self.old = rd("step_fd_cols.csv.gz").set_index("id")

    def x(self, i):
        r = self.M.loc[i]
        return {"id": i, "元のid": self.tri5.at[i, "元のid"] if r.形 == "c_cf" else i, "向き": r.向き, "入る時刻_utc": r.入る時刻_utc}

    def one(self, i, C=None, want_draw=False):
        C = C or self.C; FD = self.FD; x = self.x(i); shape = self.M.at[i, "形"]; T_s = x["入る時刻_utc"][:16]; brk_t = self.fo.at[i, "K27_抜けた足"]
        if shape == "c_cf": assert brk_t == self.tri5.at[i, "今の抜けの始まり"][:16], (i, brk_t)
        q = C.k24(x, start=brk_t); J = C.J; b = J.b5; sg, brk, n, w, line = q["sg"], q["brk"], q["n"], q["w"], q["line"]; end = b["end"]
        assert stamp(end[brk]) == brk_t, (i, stamp(end[brk]), brk_t)
        if shape == "c_cf":
            dec = int(np.searchsorted(end, np.datetime64(self.dec[i], "ns"), "left")); assert brk <= dec < n and stamp(end[dec]) == self.dec[i], (i, dec)
        else:
            got = decide(b, line, sg, brk, n); dec = n - 1 if got is None else got
        o0 = dict(_brk=brk, _n=n, _w=w, _line=line, _dec=dec, _st="", K24=WAIT); J.one = lambda _i, _T: dict(o0, _o=o0)
        prev = FD.T.one(J, i, T_s)
        if any(sg * (b["c"][j] - line(j)) > w + eps for j in range(brk, n)): r = FD.k24(J, i, T_s, prev)
        else:   # 帯の外の終値が一度も無い行。FD.k24 はこの場合に理由の文で落ちる(103 行)ので、同じ答えと言葉をここで作る
            r = dict(K24_main=WAIT, K24_理由="帯の外(入る側)で終値が一度も付いていない(離れていない) → まだ", K24_bar_t="", K24_bar_name="", K24_start_t="", K24_dec_t=stamp(end[dec]), K24_away_pips="")
        if shape == "c" and got is None:
            assert r["K24_main"] == WAIT; r.update(K24_理由=C_WHY if brk == n - 1 else "抜けた後、入る時刻までに確かめた足(0.3ATR 外で閉じて次の足も同じ向き)が無い → まだ", K24_dec_t="")
        g = self.g.loc[i]; assert g["入る時刻_utc"][:16] == T_s
        k41 = FD.Bars(C.d).k41(sg, T_s, g["K40_side"], g["足の時刻"], g["足の分足"], r["K24_main"], r["K24_start_t"])
        y = dict(id=i, 形=shape, 組=self.M.at[i, "組_合わせ"], 向き=x["向き"], 入る時刻_utc=T_s, 抜けた足=brk_t, K24_main=r["K24_main"], K24_理由=r["K24_理由"], K24_bar_t=r["K24_bar_t"], K24_bar_name=r["K24_bar_name"],
                 K24_start_t=r["K24_start_t"], K24_dec_t=r["K24_dec_t"], K24_away_pips=r["K24_away_pips"], 帯の幅_pips=f"{100 * w:.1f}", **{k: str(v) for k, v in k41.items()}, K40_side=g["K40_side"])
        if want_draw: y["_draw"] = dict(b=b, line=line, w=w, brk=brk, dec=dec, n=n, sg=sg)
        return y

    def alt(self, y):
        """別の書き方: 配列で帯・外の終値・戻りのかたまりを出し直す。K41 は step_fd_check.alt_k41。"""
        C = self.C; i = y["id"]; x = self.x(i); J = C.J; b = J.b5; sg = 1 if x["向き"] == "買い" else -1; Tn = np.datetime64(y["入る時刻_utc"], "ns"); n = int((b["end"] <= Tn).sum())
        tf = C.B.loc[x["元のid"]].tf; z = J.B[tf]; w = max(0.25 * float(z["w"][int((z["end"] <= Tn).sum()) - 1]), 0.01)
        ln = C.lines(x, "upper" if sg > 0 else "lower"); brk = int((b["end"] < np.datetime64(y["抜けた足"], "ns")).sum())
        if y["形"] == "c":
            A = J.B["M5"]["w"]; cc = b["c"]
            dec = next((j for j in range(brk, n - 1) if sg * (cc[j] - ln(j)) >= 0.3 * float(A[j]) - eps and sg * (cc[j + 1] - cc[j]) > eps), n - 1)
        else: dec = int((b["end"] < np.datetime64(self.dec[i], "ns")).sum())
        o, h, l, c = (b[k][:n] for k in "ohlc"); line = np.full(n, np.nan); line[brk:] = [ln(j) for j in range(brk, n)]
        inband = (l <= line + w + eps) & (h >= line - w - eps); out = sg * (c - line) > w + eps
        left = brk + int(np.argmax(out[brk:])) if out[brk:].any() else n
        q = [j for j in range(max(dec, left, brk) + 1, n) if inband[j]]
        ans, bar, start = WAIT, "", ""
        if q:
            s = q[-1]
            while s - 1 in q: s -= 1
            near = l if sg > 0 else h; body = np.abs(c - o); low = np.minimum(o, c) - l; up = h - np.maximum(o, c); wick, other = (low, up) if sg > 0 else (up, low)
            a = (sg * (near - line) <= w + eps) & out & (wick > eps) & (wick >= 0.5 * body - eps); p = np.isin(np.arange(n), q) & (wick > body + eps) & (wick > other + eps)
            ans, start = NG, stamp(b["end"][s])
            for j in range(s, n):
                k = J.candle(j)
                if a[j] or p[j] or k["engulf"] == sg or (k["colour"] == sg and k["body"] >= 2 - eps): ans, bar = OK, stamp(b["end"][j]); break
        bars = self.FD.Bars(C.d); atrs = {t: bars.tf(t)[1] for t in ("M5", "M15")}; g = self.g.loc[i]
        k41 = self.CK.alt_k41(C.d, atrs, sg, y["入る時刻_utc"], g["K40_side"], g["足の時刻"], g["足の分足"], ans, start)
        return (ans, bar, start), k41

def run_tri():
    E = Tri(); rows = []; bad = []; bad41 = []
    for i in E.M.index:
        y = E.one(i); a, k = E.alt(y)
        if a != (y["K24_main"], y["K24_bar_t"], y["K24_start_t"]): bad.append((i, a, y["K24_main"], y["K24_bar_t"]))
        if k != (y["K41_main"], y["K41_bar_t"], int(y["K41_本数"])): bad41.append((i, k, y["K41_main"], y["K41_bar_t"]))
        o = E.old.loc[i]; y.update(K24_前=o.K24_main, K41_前=o.K41_main, K24_変わる=OK if y["K24_main"] != o.K24_main else "", K41_変わる=OK if y["K41_main"] != o.K41_main else ""); rows.append(y)
    X = pd.DataFrame(rows); assert len(X) == 195
    (T / "step_fp3_tri.csv.gz").write_bytes(gzip.compress(("# 実験・観測専用。勝ち負けは読んでいない。作り方 code/step_fp3.py tri。三角 c 106・c_cf 89 の K24・K41 を線と同じ関数で。_前 は step_fd_cols の答え。線=抜けた辺、帯の幅=場面の足の ATR の 4 分の 1(最低 1pips)。\n" + X.to_csv(index=False)).encode(), mtime=0))
    print("別の書き方 K24 違い", len(bad), bad[:5], "K41 違い", len(bad41), bad41[:5])
    for k in ("K24", "K41"):
        q = X[X[k + "_変わる"] == OK]; print(k, "変わる", len(q), q.groupby(["形", k + "_前", k + "_main"]).size().to_dict())
    m = X[(X.形 == "c_cf") & (X.組 == "主")]; print("主", len(m), "K24", m.groupby(["K24_前", "K24_main"]).size().to_dict(), "K41", m.groupby(["K41_前", "K41_main"]).size().to_dict())
    for r in m[(m.K24_変わる == OK) | (m.K41_変わる == OK)].itertuples(): print(" ", r.id, "K24", r.K24_前, "→", r.K24_main, "K41", r.K41_前, "→", r.K41_main)

class D03:
    def __init__(self):
        self.FA = L("p3fa2", "step_fa2_cols.py"); self.old = rd("step_fa2_cols.csv.gz").set_index("id"); self.M = main()
        p = rd("step_fp2_cols.csv.gz").set_index("id"); self.ids = list(p.index[p.D03_端と同じ足 == OK])

    def one(self, d, i):
        FA = self.FA; read = FA.read; r = self.M.loc[i]; t_ = np.datetime64(r.入る時刻_utc[:16], "ns"); sg = 1 if r.向き == "買い" else -1; tf = self.old.at[i, "K14_足"]
        q = FA.level(d, t_, tf, sg, True); n = d.n_at(tf, t_); _, h, l, c = d.arr[tf]; hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
        P = sorted(k for k in read.pivots(d, tf)[0 if sg > 0 else 1] if k + read.WING[tf] <= n - 1 and k >= n - 500); got = None
        if P and n - 1 - P[-1] >= 2 and cl[n - 1] > hi[P[-1]] + eps: got = (P[-1], n - 1)
        else:
            for x in range(len(P) - 1, 0, -1):
                if hi[P[x]] > hi[P[x - 1]] + eps and P[x] - P[x - 1] >= 2: got = (P[x - 1], P[x]); break
        p, e = got; assert q[1] == e, i
        J = [p] if p == q[1] else []
        a = d.n_at("M1", d.end[tf][p] - np.timedelta64(FA.MIN[tf], "m")); z = d.n_at("M1", d.end[tf][p]); m1 = d.arr["M1"]
        if z - a >= 2:
            ih, il = int(np.argmax(m1[1][a:z])), int(np.argmin(m1[2][a:z]))
            if (ih < il if sg > 0 else il < ih): J = [p]           # 端(前の山谷)の足の中で、山の後に谷を付けた時だけ p も入れる(level の inside と同じ)
        J += list(range(p + 1, e)); j = min(J, key=lambda k: lo[k]); v = float(lo[j]); br = np.flatnonzero(cl[j + 1:n] < v - eps)
        new = (sg * v, int(j), (j + 1 + int(br[0])) if len(br) else None); a_, b_ = FA.k14_pack(d, tf, q), FA.k14_pack(d, tf, new)
        return dict(id=i, 組=r.組_合わせ, 形=r.形, K14_足=tf, 端の足=stamp(d.end[tf][e]), K14_今=a_["ans"], 値段_今=a_["px"], 割った足_今=a_["brk"], K14_前の足だけ=b_["ans"], 値段_前の足だけ=b_["px"],
                    戻りの足_前の足だけ=b_["t"], 割った足_前の足だけ=b_["brk"], 答えが変わる=OK if a_["ans"] != b_["ans"] else "")

def load_d():
    A = L("p3a", "step_cx2_trirows3.py").D.A; m1, c, d = A.load(); return A, d

def run_d03():
    E = D03(); _A, d = load_d(); X = pd.DataFrame([E.one(d, i) for i in E.ids]); bad = int(sum(a != E.old.at[i, "K14_main"] for i, a in zip(X.id, X.K14_今)))
    X.to_csv(T / "step_fp3_d03.csv", index=False)
    q = X[X.答えが変わる == OK]; print("D03 行", len(X), "今の作り直しと表の違い", bad, "答えが変わる", len(q), q.groupby(["K14_今", "K14_前の足だけ"]).size().to_dict(), "主", int((q.組 == "主").sum()), q.id.tolist())
    print("値段が変わる", int((X.値段_今 != X.値段_前の足だけ).sum()))

def k31_one(BD, d, r):
    t = np.datetime64(r.入る時刻_utc[:16], "ns"); sg = 1 if r.向き == "買い" else -1; w = BD.read.wave_big(d, "H4", t)
    ok = w.get("ok") and w.get("dir") == sg
    return dict(id=r.id, K31_深さ_入る時刻=f"{w['depth']:.3f}" if ok else "", K31_61_8超_入る時刻=NA if not ok else OK if w["depth"] > .618 + eps else NG,
                K31_78_6超_入る時刻=NA if not ok else OK if w["depth"] > .786 + eps else NG)

def run_k31():
    BD = L("p3bd", "step_bd_table.py"); _A, d = load_d(); M = main(); X = pd.DataFrame([k31_one(BD, d, r) for r in M.itertuples()])
    X.to_csv(T / "step_fp3_k31.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    old = rd("step_bi3_table.csv.gz").drop_duplicates("id").set_index("id"); bi = rd("step_bi_table.csv.gz").drop_duplicates("id").set_index("id")
    P = M[(M.組_合わせ == "主") & M.形.isin(["e2", "c_cf"])].id; x = X.set_index("id").loc[P]; have = [i for i in P if i in old.index]
    print("bi の時刻が入る時刻と違う(主)", int(sum(bi.at[i, "time_utc"][:16] != M.at[i, "入る時刻_utc"][:16] for i in have)), "/", len(have))
    print("入る時刻の版(主)", x.K31_61_8超_入る時刻.value_counts().to_dict())
    print("前の列と違う(主・前の表に有る行)", int(sum(old.at[i, "k31B_past618_fix"] != x.at[i, "K31_61_8超_入る時刻"] for i in have)), "(B)", int(sum(old.at[i, "k31C_past618_fix"] != x.at[i, "K31_61_8超_入る時刻"] for i in have)), "(C)")

def cut(which):
    p = W / f"cut_{which}.pkl"; W.mkdir(parents=True, exist_ok=True); done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M = main()
    if which == "tri":
        E = Tri(); old = rd("step_fp3_tri.csv.gz").set_index("id"); pool = list(old.index)
    else:
        A, _d = load_d(); S2 = L("p3b2", "step_bi2_table.py"); m1, _c = S2.S.load(S2.CACHE)
        def cut_d(T_s, BD): Ts = pd.Timestamp(T_s); return BD.read.prep(BD.read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts))
        BD = L("p3bd", "step_bd_table.py")
        if which == "d03": E = D03(); old = rd("step_fp3_d03.csv").set_index("id"); pool = list(old.index)
        else: old = rd("step_fp3_k31.csv.gz").set_index("id"); pool = list(old.index)
    for i in [pool[k] for k in sorted(np.random.RandomState(20270302).choice(len(pool), 30, replace=False))]:
        if i in done: continue
        if time.time() - T0 > 55: break
        T_s = M.at[i, "入る時刻_utc"][:16]
        if which == "tri": y = E.one(i, C=E.C.cut(T_s))
        elif which == "d03": y = E.one(cut_d(T_s, BD), i)
        else: y = k31_one(BD, cut_d(T_s, BD), M.loc[i])
        diff = {k: (old.at[i, k], str(v)) for k, v in y.items() if k != "id" and k in old.columns and str(old.at[i, k]) != str(v)}
        done[i] = diff; p.write_bytes(pickle.dumps(done))
        if diff: print("違う", i, diff)
    print(which, "後を消す試し", len(done), "/ 30 違い", sum(bool(v) for v in done.values()))

if __name__ == "__main__":
    a = sys.argv
    if a[1] == "cut": cut(a[2])
    else: {"tri": run_tri, "d03": run_d03, "k31": run_k31}[a[1]](); print(round(time.time() - T0), "秒")
