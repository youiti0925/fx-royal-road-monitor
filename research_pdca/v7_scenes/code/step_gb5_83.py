"""実験。観測専用 / 売買未使用。決め83(案)の下書き = step_gb5 の作りに「一度だけ越えて初めて戻った 4時間足・日足の線も生きている線に数える」(K09・K40・線を終値で抜けた_新)。
K36・K30・K29 は変えない。tables/ の gb5 は替えない。勝ち負けは読まない。比べる列(_決め72なし・線の幅0.25・13 番の日足帯 以外)は gb5 のまま。
使い方(v7_scenes で): build 13|16 on|off / line73 秒 / assemble on|off / ind 秒 / indsum / cut 始め 終わり"""
import gzip, hashlib, importlib.util, pickle, shutil, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
s_ = importlib.util.spec_from_file_location("gb583g", H / "code/step_gb5.py"); G = importlib.util.module_from_spec(s_); s_.loader.exec_module(G)
np, pd, OK, NG, WAIT, EPS = G.np, G.pd, G.OK, G.NG, G.WAIT, G.EPS
S0 = G.S; S = G.SP / "bd_gb5/d83"; S.mkdir(parents=True, exist_ok=True)
G.S = S; G.W = S / "W"; G.W.mkdir(exist_ok=True)
for f in ("view.pkl",): shutil.copy(S0 / f, S / f)


def once_lines(m, d, T, sg):
    """一度だけ越えて戻った線(gb2 の once と同じ物)。-> [(値段, 足の名前, 山谷)]"""
    return [(round(v, 3), tf, name) for tf, name, ls in (("H4", "4時間足の線", m.lines4(d, T)), ("D", "日足の線", m.linesD(d, T))) for v, s, q in ls if m.once(d, T, sg, v, s, q, tf)]


def build(n, on):
    m = G.module("no75", n); inner = m.k40_eval
    if on == "on":
        def k40_eval(d, r, bars_, zones, I, kind36=True):
            add = [(v - m.Z_, v + m.Z_, "4時間足の線" if tf == "H4" else "日足の山谷", v) for v, tf, _n in sorted(set(once_lines(m, d, m.TS(r), m.SG(r))))]
            return inner(d, r, bars_, zones + add, I, kind36=kind36)
        m.k40_eval = k40_eval
    if n == "16":
        x = pd.read_csv(S / f"cols13_no75_{on}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
        m.EXTRA = lambda Y: Y.assign(K09_日足帯123=x.loc[Y.id, "K09_新"].values, K40_日足帯123=x.loc[Y.id, "K40_新"].values)
    m.out(); shutil.copy(S / f"cols{n}_no75.csv.gz", S / f"cols{n}_no75_{on}.csv.gz"); print("build", n, on, f"{time.time() - T0:.0f}秒")


def new73(m, d, D5, r, tol, through=False):
    """決め73 の作りのまま、生きている線に「一度だけ越えて戻った線(起点の時点)」を足す。"""
    T, sg = m.TS(r), m.SG(r); ex, exT = D5.CK.base_point(d, T, sg, m.read.pull(d, T, sg))[:2]
    if ex is None: return []
    old = m.broken; m.broken = lambda d_, T_, tf, v, s, q: old(d_, T_, tf, v, s, q) and not m.once(d_, T_, sg, v, s, q, tf)
    try: return G.new73(m, d, r, ex, tol, G.peak73(m, d, r, exT), through=through)
    finally: m.broken = old


def line73(sec):
    m, D5, _I, d = G.env(); _p, R = m.load_pkl("row.pkl")
    txt = lambda x: f"{x[1]} {x[0]:.3f}(" + "・".join((["(a) " + x[3] + " の終値で向こうへ"] if "a" in x[2] else []) + (["(b) 入る時の値段が反対側"] if "b" in x[2] else [])) + ")"

    def fn(r):
        got = new73(m, d, D5, r, R[r["id"]]["tol"])
        return dict(new=OK if got else NG, line="、".join(map(txt, got)), through=OK if new73(m, d, D5, r, R[r["id"]]["tol"], through=True) else NG)
    G.cached("line73.pkl", sec, fn, m.main_rows())


def assemble(on):
    """tables の gb5 に、型 no75(決め83 あり/なし)の K40 と、K09・線を終値で抜けた を書き直して乗せる。off は gb5 と全部同じになるはず。"""
    X = G.rd0("step_gb5_cols_no83.csv.gz").set_index("id", drop=False); base = X.copy()
    V = pd.read_csv(S / f"cols16_no75_{on}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False).loc[X.id]
    none = X.id.map(G.rd0("step_fr7_cols.csv.gz").set_index("id")["戻りの始まり"]) == ""
    cols = [c for c in X.columns if c.startswith("K40_") and c in V.columns and c not in ("K40_前", "K40_決め", "K40_決め47")]
    new40 = V.K40_新.where(~none, WAIT); why = V.K40_理由.where(~none, G.WHY48); lo_, hi_, why_, wl, wh = [], [], [], [], []
    for i in X.index:                       # 帯そのもの・届く幅の分け方は gb5 の assemble と同じ
        lo, hi, t = V.at[i, "K40_帯_下"], V.at[i, "K40_帯_上"], why[i]; wl.append(lo); wh.append(hi)
        if lo and V.at[i, "K40_帯の名前"] in ("4時間足の線", "日足の山谷", "役割が変わった4時間足の線"):
            c0, c1 = f"{float(lo) + .03:.3f}", f"{float(hi) - .03:.3f}"; old = f"({lo}〜{hi})に触れた"; assert old in t, (i, t)
            t = t.replace(old, f"({c0}〜{c1}、前後 3.0 pips まで)に触れた"); lo, hi = c0, c1
        lo_.append(lo); hi_.append(hi); why_.append(t)
    for c in cols: X[c] = V[c]
    X["K40_新"], X["K40_理由"], X["K40_帯_下"], X["K40_帯_上"], X["K40_届く幅_下"], X["K40_届く幅_上"], X["K40_決め48なし"] = new40, why_, lo_, hi_, wl, wh, V.K40_新
    add83 = lambda c, ch: X[c].where(~ch, (X[c] + "・83").str.strip("・"))
    X["K40_決め"] = add83("K40_決め", X.K40_新 != base.K40_新)
    if on == "on":
        m, D5, _I, d = G.env(); rows = {r["id"]: r for r in m.main_rows()}; _p, R = m.load_pkl("row.pkl")
        hit = (base["K09_一度だけ越えて戻った線"] == OK) | (base["K09_一度だけ越えて戻った線_日足"] == OK); flip = hit & (base.K09_新 == NG); WF = m.win_maker(d)
        for i in X.index[flip]:
            vs = [("4時間足の線", "H4", float(v)) for v in base.at[i, "K09_一度だけの線"].split()] + [("日足の線", "D", float(v)) for v in base.at[i, "K09_一度だけの線_日足"].split()]
            names = "、".join(f"{k} {v:.3f}" for k, _t, v in vs)
            X.at[i, "K09_新"] = OK; X.at[i, "K09_届いた物_新"] = names; X.at[i, "K09_理由"] = f"届いた物: {names}(一度だけ越えて戻った線。決め83)"  # K09
            for c, v in m.k09_details(d, rows[i], WF(rows[i]), [(k, t, v, v) for k, t, v in vs]).items(): X.at[i, c] = v
        X["K09_決め"] = add83("K09_決め", flip)
        p = pickle.loads((S / "line73.pkl").read_bytes()); assert len(p) == 2892
        for c, k in (("線を終値で抜けた_新", "new"), ("線を終値で抜けた_新_その線", "line"), ("線を終値で抜けた_通り抜けも届いた", "through")): X[c] = [p[i][k] for i in X.index]
    X = X.fillna("").reset_index(drop=True); base = base.reset_index(drop=True)
    head = (G.TAB / "step_gb5_cols_no83.csv.gz"); head = gzip.decompress(head.read_bytes()).decode().split("\n", 1)[0]
    head += " / 決め83(案)の下書き(code/step_gb5_83.py)。一度だけ越えて戻った 4時間足・日足の線も生きている線に数える(K09・K40・線を終値で抜けた_新)。比べる列の一部は gb5 のまま。"
    out = S / f"step_gb5_83_{on}.csv.gz"; out.write_bytes(gzip.compress((head + "\n" + X.to_csv(index=False)).encode(), mtime=0))
    print(out, len(X), "行", len(X.columns), "列", hashlib.sha256(out.read_bytes()).hexdigest()[:16])
    print("gb5 と違う列", {c: int((X[c] != base[c]).sum()) for c in X.columns if not X[c].equals(base[c])})
    for it in ("K09_新", "K40_新", "K30_新", "K29_新", "線を終値で抜けた_新", "K36_新"):
        for nm, mk in (("全部", base.組 == base.組), ("主", base.組 == "主")):
            print(it, nm, int((X[it][mk] != base[it][mk]).sum()), pd.Series([f"{a}→{b}" for a, b in zip(base[it][mk], X[it][mk]) if a != b], dtype=str).value_counts().to_dict())


def place():
    """下書き(決め83)に K36_もみ合いの帯との重なり を足して、tables/step_gb5_cols.csv.gz に置く。前の物は step_gb5_cols_no83。"""
    old = G.TAB / "step_gb5_cols_no83.csv.gz"; assert old.exists()
    X = pd.read_csv(S / "step_gb5_83_on.csv.gz", comment="#", dtype=str, keep_default_na=False)
    p = pickle.loads((S / "k36all.pkl").read_bytes()); assert len(p) == len(X) == 2892 and all(v["same"] for v in p.values())
    X["K36_もみ合いの帯との重なり"] = [p[i]["val"] for i in X.id]
    assert ((X["K36_もみ合いの帯との重なり"] == "") == (X["K36_帯の下端"] == "")).all()
    M = G.M; g4 = G.rd0("step_gb4_cols.csv.gz")
    used = [(n, c) for n, c, _m in M.read_head(G.TAB / "step_gb4_cols.csv.gz")] + [("step_gb4_cols", [c for c in g4.columns if c != "id"])]
    head = M.write_head(G.TAB, used) + " " + M.write_head(G.TAB, [("step_dw6_add4__step_ea_axes", ["atr_h1_pips", "flip_dist_pips"])]).split(": ", 1)[1]
    sha = lambda f: hashlib.sha256((H / "code" / f).read_bytes()).hexdigest()[:12]
    tools = " ".join(f"{f}={sha(f)}" for f in ("step_gb5.py", "step_gb5_83.py", "step_gb5_k36near.py", "step_gb4.py", "step_gb2.py"))
    head += (f" / 道具の指紋: {tools} / 実験・観測専用。勝ち負けは読んでいない。手順GB5 = step_gb4 の作りに 決め48(線の場面にも)・72・73・83(75 は取り消し。K40 の線の幅は前後 3 pips)。"
             "決め83: 一度だけ越えて、初めて戻って触れた上の足の線も数える(K09・K40・線を終値で抜けた_新。K36 は二度のまま)。決め73 の起点 = 戻りの先の前の 5 分足の山(売りは谷)。_起点 の時刻は UTC。"
             "_前 = step_gb4_cols の *_新。_決め72なし・K40_線の幅0.25 は決め83 も無しの版(step_gb5_cols_no83 の列)。K36_もみ合いの帯との重なり は比べる列(答えは替えない)。")
    assert "\n" not in head
    q = G.TAB / "step_gb5_cols.csv.gz"; q.write_bytes(gzip.compress((head + "\n" + X.to_csv(index=False)).encode(), mtime=0))
    Y = pd.read_csv(q, comment="#", dtype=str, keep_default_na=False); assert Y.equals(X) and M.check(q, G.TAB) == []
    O = pd.read_csv(old, comment="#", dtype=str, keep_default_na=False); assert list(O.id) == list(Y.id)
    print(q, len(Y), "行", len(Y.columns), "列", hashlib.sha256(q.read_bytes()).hexdigest()[:16], "| no83", hashlib.sha256(old.read_bytes()).hexdigest()[:16], "印の食い違い", M.check(q, G.TAB))
    for it in ("K09_新", "K40_新", "K36_新", "K31_新", "K30_新", "K29_新", "線を終値で抜けた_新"):
        print(" 違い", it, "全部", int((O[it] != Y[it]).sum()), "主", int(((O[it] != Y[it]) & (Y.組 == "主")).sum()))
    z = Y["K36_もみ合いの帯との重なり"]; print(" 重なり 空", int((z == "").sum()), "0より上", int((z.replace("", "0").astype(float) > 0).sum()), "K36○で0.5以上", int(((Y.K36_新 == "○") & (z.replace("", "0").astype(float) >= .5)).sum()))


def one(E, r):
    """別の書き方: gb5 の one() に、一度だけ越えた線を自分で作り直して足す。"""
    m, d = E["m"], E["d"]; i = r["id"]; T, sg = m.TS(r), m.SG(r)
    def mine(at):
        out = []
        for tf, ls in (("H4", m.lines4(d, at)), ("D", m.linesD(d, at))):
            e, cl = d.end[tf], d.arr[tf][3]; n = int(np.searchsorted(e, at, "right"))
            for v, s, q in ls:
                if s != sg: continue
                gone, back = False, False
                for k in range(q + 1, n):
                    x = sg * (cl[k] - v)
                    if gone and x <= -.01 + 1e-6: back = True; break
                    if x >= .01 - 1e-6: gone = True
                if gone and not back: out.append((tf, float(v), s, q))
        return out
    keep4, keepD = m.lines4, m.linesD
    got = mine(T); o = G.one(E, d, r)                                          # まず gb5 の答え
    # K09: 一度だけの線が届くか(窓・支える側・幅は自分で見る)
    win = E["WF"](r); tol = .25 * float(d.X["atr"]["H4"][d.n_at("H4", T) - 1 - d.off.get("H4", 0)]); c = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    a, n = win
    if n > a:
        wl, wh = float(d.arr["M5"][2][a:n].min()), float(d.arr["M5"][1][a:n].max())
        for tf, v, s, q in got:
            w = round(v, 3)
            if sg * (c - w) >= -EPS and ((wl <= w + EPS and wh >= w - EPS) or abs((wl if sg > 0 else wh) - w) <= tol + EPS): o["K09_新"] = OK
    # K40: 線を足す(前後 3 pips)
    extra = {round(v, 3) for _tf, v, _s, _q in got}
    if o["K40_新"] != WAIT and extra:
        close = c; last = o["K40_足の時刻"]
        for e, tf, k in m.pull_bars(d, r, E["start"].get(i), E["I"]):
            nn = "M5" if tf == "5分足" else "M15"; y = G.G4.exact_bar(k, d, tf); cc = float(d.arr[nn][3][int(np.searchsorted(d.end[nn], e, "left"))])
            if not m.is_rev36(y, sg): continue
            if any(y["l"] <= v + .03 + EPS and y["h"] >= v - .03 - EPS and sg * (close - v) >= -EPS and sg * (cc - v) >= -EPS for v in extra):
                o["K40_新"] = OK; last = max(last, str(e)[:16])
        o["K40_足の時刻"] = last
    # 73: 起点の時点で生きていた線 + 起点の時点の一度だけの線
    S1 = o["線を終値で抜けた_起点"]
    if o["線を終値で抜けた_新"] == NG and S1:
        exT_ = None; ex = E["D5"].CK.base_point(d, T, sg, m.read.pull(d, T, sg))[0]; end5 = d.end["M5"]
        S1 = end5[int(np.searchsorted(end5, np.datetime64(S1, "ns"), "left"))]; p5 = lambda t: float(d.arr["M5"][3][int(np.searchsorted(end5, t, "right")) - 1])
        for tf, v, s, q in mine(S1):
            w = round(v, 3); e, cl = d.end[tf], d.arr[tf][3]
            if not (sg * (p5(S1) - w) >= -EPS and abs(ex - w) <= tol + EPS): continue
            if any(sg * (w - cl[k]) >= .01 - 1e-6 for k in range(q + 1, len(cl)) if S1 < e[k] <= T) or sg * (p5(T) - w) < -EPS: o["線を終値で抜けた_新"] = OK
    return o


def env83():
    E = G.indep_env(); E["WF"] = E["m"].win_maker(E["d"]); return E


def ind(sec):
    E = env83(); G.cached("ind.pkl", sec, lambda r: one(E, r), E["m"].main_rows())


def indsum():
    done = pickle.loads((S / "ind.pkl").read_bytes()); X = pd.read_csv(S / "step_gb5_83_on.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id"); assert len(done) == len(X)
    for k in next(iter(done.values())):
        bad = [i for i, v in done.items() if v[k] != X.at[i, k]]; print("別の書き方", k, "違い", len(bad), [(i, done[i][k], X.at[i, k]) for i in bad[:5]])


def cut(n0, n1):
    """40 行(K09 か K40 か 73 が gb5 と替わる行 20・ほか 20): 入る時刻より後の分足を消した足で作り直して比べる。"""
    E = env83(); m = E["m"]; X = pd.read_csv(G.TAB / "step_gb5_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")       # 置いた物
    B = G.rd0("step_gb5_cols_no83.csv.gz").set_index("id"); m1, _c = m.G.S.load(m.G.FA.CACHE); assert str(m1.t.max()) < "2024-02-01"
    rows = {r["id"]: r for r in m.main_rows()}; order = sorted(X.index, key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    ch = [i for i in order if any(X.at[i, c] != B.at[i, c] for c in ("K09_新", "K40_新", "線を終値で抜けた_新"))]; ov = [i for i in order if X.at[i, "K36_もみ合いの帯との重なり"] not in ("", "0.000") and i not in ch[:20]][:10]
    sel = ch[:20] + ov; sel += [i for i in order if i not in sel][:40 - len(sel)]
    ks = importlib.util.spec_from_file_location("gb583ks", H / "code/step_gb5_k36near.py"); KN = importlib.util.module_from_spec(ks); ks.loader.exec_module(KN); km, _N, KA, kone = KN.tool()
    bad, n = [], 0; d_full = E["d"]
    for i in sel[int(n0):int(n1)]:
        if time.time() - T0 > 50: break
        r = rows[i]; Ts = pd.Timestamp(r["入る時刻_utc"][:16]); d2 = m.read.prep(m.read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts))
        E["d"] = d2; E["WF"] = m.win_maker(d2); v = one(E, r); E["d"] = d_full; n += 1
        bad += [(i, k, X.at[i, k], w) for k, w in v.items() if w != X.at[i, k]]
        w = KN.frac(KN.cand(kone, KA, d2, r)[1], d2, km.TS(r))
        if w != X.at[i, "K36_もみ合いの帯との重なり"]: bad.append((i, "重なり", X.at[i, "K36_もみ合いの帯との重なり"], w))
    print("後の足を消す試し", n0, "から", n, "行 違い", len(bad), bad[:6])


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
