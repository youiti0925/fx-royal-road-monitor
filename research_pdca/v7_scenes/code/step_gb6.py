"""実験。観測専用 / READY通知不可 / 売買未使用。手順GB6 = 手順GB5(決め83 まで)に 決め92(同じ値段で並んで消えた 1h・4h・日・週の山谷を足す)と
決め93(4時間足の向きは保つ向きだけ。K08 の読みが上か下で、途中の流れがそれと違う行は、保つ向きの波で帯を測る。K08 が様子見の行は今のまま)を足す。決め97(K09 と K40 が使う 4 時間足の役割の帯には K36 の決まり14=今の値段から 1 時間足の値幅 1 本より遠い、を当てない。決まり6 は残す。
K36 の答えと K29・K30 は変えない)も足す。勝ち負けは読まない。
型: both=92+93+97(本の表) / none92・none93・none97=1 つだけ外す / only92・only93・only97=1 つだけ入れる / off=3 つとも外す(gb5 と全列同じになる事を見る)。
控え: 行(row)は 92・93 の組で 4 つ(off only92 only93 both)、K36・日足の役割・K08 の向き・重なり・線を終値で抜けた は 92 の有り無しで 2 つ(off only92)。
使い方(v7_scenes で): row|k36|role|view|k36all|line73 控え 秒 / cols 型 13|16 / line73 型 秒 / assemble 型 / write 出す表 / cut 始め 終わり"""
import builtins, gzip, hashlib, importlib.util, pickle, shutil, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
sys.path.insert(0, str(H.parent / "v7_reading/code"))
import numpy as np
import pandas as pd
import read

SP = Path("/tmp/claude-0/s/297670254253/scratchpad"); ROOT = SP / "bd_gb6"; S4 = SP / "gb4"
VARS = dict(both=(1, 1, 1), none92=(0, 1, 1), none93=(1, 0, 1), none97=(1, 1, 0), only92=(1, 0, 0), only93=(0, 1, 0), only97=(0, 0, 1), off=(0, 0, 0))
ROWDIR = {(0, 0): "off", (1, 0): "only92", (0, 1): "only93", (1, 1): "both"}
OK, NG, WAIT = "○", "×", "まだ"
ORIG_PIV, ORIG_FLOW, ORIG_WAVE = read.pivots, read.flow_series, read.wave_big
NOW = dict(on92=False, on93=False, on97=False)
_BH = []


def load(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


PT = None


def pivots92(d, tf):
    """決め92。共通の部品 code/pivots_tie_by_designer.py を呼ぶ(5分・15分は今のまま)。"""
    if not NOW["on92"] or tf not in ("H1", "H4", "D", "W"): return ORIG_PIV(d, tf)
    return d.m(("p92", tf), lambda: PT.pivots(d, tf, _RD))


class _RD: pivots, WING = staticmethod(ORIG_PIV), read.WING


def added():
    """共通の部品が足す山谷が、code/step_fv_tie.py の dropped と同じかを見る。"""
    m = load("gb6any", "step_gb5.py").G4.load_gb2("roled4_both.pkl", str(ROOT / "x.gz")); d = m.G.data()
    import ast
    src = (H / "code/step_fv_tie.py").read_text(); fn = next(n for n in ast.parse(src).body if getattr(n, "name", "") == "dropped")
    ns = dict(np=np, pd=pd, read=read, ORIG=ORIG_PIV); exec(ast.get_source_segment(src, fn), ns)
    tot = 0
    for tf in ("H1", "H4", "D", "W"):
        P, Q = ORIG_PIV(d, tf), PT.pivots(d, tf, _RD)
        new = {(sg, j) for sg, k in ((1, 0), (-1, 1)) for j in Q[k] - P[k]}
        old = {(x[0], x[1]) for x in ns["dropped"](d, tf)}
        tot += len(new); print(tf, "山", sum(s > 0 for s, _ in new), "谷", sum(s < 0 for s, _ in new), "fv_tie と同じ", new == old, "消えた物", sum(len(P[k] - Q[k]) for k in (0, 1)))
    print("計", tot)


def view_h4(d, T):
    """K08 が読む 4時間足の向き(上/下/様子見)。"""
    def f():
        if not _BH: _BH.append(load("gb6bh", "step_bh_table.py"))
        return {"上": 1, "下": -1, "様子見": 0}[_BH[0].bar_cols(d, T, 1)["k08_h4_flow"]]
    return d.m(("gb6view", str(T)), f)


# K31 K09 K40(この下の関数がこの項目を決める所か部品)
def wave93(d, tf, T, look=read.BIG_LOOK):
    if tf != "H4" or not NOW["on93"]: return ORIG_WAVE(d, tf, T, look)
    v = view_h4(d, T); i = d.n_at("H4", T) - 1
    if v == 0 or int(ORIG_FLOW(d, "H4")[0][i]) == v: return ORIG_WAVE(d, tf, T, look)
    held = read.h4_held(d); assert int(held[0][i]) == v
    read.flow_series = lambda dd, t: held if dd is d and t == "H4" else ORIG_FLOW(dd, t)
    try: return ORIG_WAVE(d, tf, T, look)
    finally: read.flow_series = ORIG_FLOW


read.pivots, read.wave_big = pivots92, wave93
PT = load("gb6pt", "pivots_tie_by_designer.py")
G5 = load("gb6g5", "step_gb5.py"); G83 = load("gb6g83", "step_gb5_83.py")
G5.G4.compile = lambda src, f, mode: builtins.compile(far_code(src) if str(f).endswith("step_gb2.py") else src, f, mode)


def use(var):
    NOW["on92"], NOW["on93"], NOW["on97"] = map(bool, VARS[var])
    S = ROOT / var; (S / "W").mkdir(parents=True, exist_ok=True); G5.S, G5.W = S, S / "W"
    for f in ("bars.pkl", "win.pkl"):
        if not (S / "W" / f).exists(): shutil.copy(S4 / f, S / "W" / f)
    return S


def pull(var):
    """組み立て(cols・assemble)の前に、その型の控えを集める。"""
    S = use(var); a, b, _c = VARS[var]; R = ROOT / ROWDIR[a, b]; C = ROOT / ROWDIR[a, 0]
    for src, f in [(R, "W/row.pkl")] + [(C, f) for f in ("W/k36_4_both.pkl", "W/roled4_both.pkl", "W/roled4_13_both.pkl", "roled.pkl", "view.pkl", "k36all.pkl", "line73.pkl")]:
        if src != S: shutil.copy(src / f, S / f)
    return S


# K09 K40(この下の関数がこの項目を決める所か部品)
def far_code(src):
    """決め97: 遠いだけで落ちた帯を k36 の結果に別の欄 far として残し(K36 の答えは変えない)、K09 の届き(roles4)と K40 の帯だけが読む。"""
    def rep(a, b):
        nonlocal src; assert src.count(a) == 1, (a, src.count(a)); src = src.replace(a, b)
    rep('far = o["kept"] == "○(離れた)"\n', 'far = o["kept"] == "○(離れた)"; r["far"] = far\n')
    rep('n_band=len(got), ', 'n_band=len(got), far=[(r["tf"], round(r["lo"], 3), round(r["hi"], 3)) for r in got if r.get("far")], ')
    rep('for t_, l_, h_ in k["ok"]) if x]', 'for t_, l_, h_ in K97(k)) if x]')
    rep("for t_, l_, h_ in k[\"ok\"] if t_ == \"H4\"]", "for t_, l_, h_ in K97(k) if t_ == \"H4\"]")
    return src


builtins.K97 = lambda k: k["ok"] + k.get("far", []) if NOW["on97"] else k["ok"]


def wrap(m):
    """決め92 は 1 時間足・4 時間足の山谷を別に数えている step_bx_check.pivots(H4・日足で呼ばれる。線の材料)にも足す。"""
    inner = m._load

    def _load(n, f):
        D5 = inner(n, f)
        if f == "step_dn5_k40.py":
            more = D5.more

            def more2():
                more(); C = D5.BY.C
                if not hasattr(C, "_orig92"):
                    C._orig92 = C.pivots
                    C.pivots = lambda b, k: [np.array(sorted(PT.side(x, k)), int) for x in (b["h"], -b["l"])] if NOW["on92"] else C._orig92(b, k)
            D5.more = more2
        return D5
    m._load = _load
    return m


def gb4(S):
    m = G5.G4.load_gb2("roled4_both.pkl", str(S / "x.gz")); m.W = S / "W"
    assert {id(x) for x in sys.modules.values() if str(getattr(x, "__file__", "")).endswith("v7_reading/code/read.py")} == {id(read)}
    return wrap(m)


def rows_cached(S, name, sec, fn, rows):
    p = S / name; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in rows:
        if r["id"] in done: continue
        if time.time() - T0 > float(sec): break
        done[r["id"]] = fn(r)
    p.write_bytes(pickle.dumps(done)); print(name, len(done), "/", len(rows), flush=True); return done


def row(var, sec):
    m = gb4(use(var)); m.T0 = T0; m.row(float(sec))


def k36(var, sec):
    m = gb4(use(var)); m.T0 = T0; m.k36(float(sec))


def role(var, sec):
    S = use(var); m = gb4(S); RD = load("gb6rd", "step_gb4_roleD.py"); d = m.G.data()
    got = rows_cached(S, "roled.pkl", sec, lambda r: RD.roles(d, m.TS(r), m.SG(r)), m.main_rows())
    if len(got) == 2892:
        for v, f in (("v13", "roled4_13_both.pkl"), ("v16", "roled4_both.pkl")): (S / "W" / f).write_bytes(pickle.dumps({i: x[v] for i, x in got.items()}))


def view(var, sec):
    S = use(var); m = gb4(S); d = m.G.data(); word = {1: "上", -1: "下", 0: "様子見"}
    got = rows_cached(S, "view_part.pkl", sec, lambda r: word[view_h4(d, m.TS(r))], m.main_rows())
    if len(got) == 2892: (S / "view.pkl").write_bytes(pickle.dumps(got))


def cols(var, n):
    """gb5 の作り(型 no75 = 決め72)+ 決め83 の K40。軸の戻り距離は K31 が○の行はその場の帯の距離を使う(古い表には無い行がある)。"""
    S = pull(var); m = wrap(G5.module("no75", n)); inner = m.k40_eval

    def k40_eval(d, r, bars_, zones, I, kind36=True):
        add = [(v - m.Z_, v + m.Z_, "4時間足の線" if tf == "H4" else "日足の山谷", v) for v, tf, _n in sorted(set(G83.once_lines(m, d, m.TS(r), m.SG(r))))]
        return inner(d, r, bars_, zones + add, I, kind36=kind36)
    m.k40_eval = k40_eval
    rd = m.rd

    def rd2(f):
        x = rd(f)
        if f == "step_gb_k31.csv.gz":
            R = m.load_pkl("row.pkl")[1]; x = x.copy(); at = dict(zip(x.id, x.index)); ch = 0
            for i, o in R.items():
                h = o["h4"]
                if h["ans"] == OK and (x.at[at[i], "軸_戻り距離pips"] == "" or float(x.at[at[i], "軸_戻り距離pips"]) != float(h["dist"])): x.at[at[i], "軸_戻り距離pips"] = str(h["dist"]); ch += 1
            print("軸の戻り距離を帯の値に替えた行", ch)
        return x
    m.rd = rd2
    if n == "16":
        x = pd.read_csv(S / "cols13_no75.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
        m.EXTRA = lambda Y: Y.assign(K09_日足帯123=x.loc[Y.id, "K09_新"].values, K40_日足帯123=x.loc[Y.id, "K40_新"].values)
    m.out(); print("cols", var, n, f"{time.time() - T0:.0f}秒")


def parts73(m, d, D5, r, tol):
    T, sg = m.TS(r), m.SG(r); exT = D5.CK.base_point(d, T, sg, m.read.pull(d, T, sg))[1]
    txt = lambda x: f"{x[1]} {x[0]:.3f}(" + "・".join((["(a) " + x[3] + " の終値で向こうへ"] if "a" in x[2] else []) + (["(b) 入る時の値段が反対側"] if "b" in x[2] else [])) + ")"
    got = G83.new73(m, d, D5, r, tol)
    return dict(new=OK if got else NG, line="、".join(map(txt, got)), origin=G5.peak73(m, d, r, exT)[:16], through=OK if G83.new73(m, d, D5, r, tol, through=True) else NG)


def line73(var, sec):
    S = use(var); m = gb4(S); D5 = m._load("gb6d5", "step_dn5_k40.py"); D5.more(); d = m.G.data(); R = m.load_pkl("row.pkl")[1]
    rows_cached(S, "line73.pkl", sec, lambda r: parts73(m, d, D5, r, R[r["id"]]["tol"]), m.main_rows())


def k36tool(S):
    KN = load("gb6kn", "step_gb5_k36near.py"); KN.G.S = ROOT / "tool"; KN.G.W = KN.G.S / "W"; KN.G.W.mkdir(parents=True, exist_ok=True)
    shutil.copy(SP / "bd_gb5/v2/view.pkl", KN.G.S / "view.pkl"); m, N, KA, one = KN.tool(); return KN, m, N, KA, one


def k36all(var, sec):
    """列 K36_もみ合いの帯との重なり。保存の k36 と同じ答え・代表の帯かも見る。"""
    S = use(var); KN, m, N, KA, one = k36tool(S); m1, _c, d = N.M.A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    K = pickle.loads((S / "W/k36_4_both.pkl").read_bytes())

    def fn(r):
        o, v = KN.cand(one, KA, d, r); k = K[r["id"]]
        assert (o["K36_turn"], o["band_lo"], o["band_hi"], o["ok"]) == (k["K36_turn"], k["band_lo"], k["band_hi"], k["ok"]), r["id"]
        return KN.frac(v, d, m.TS(r))
    rows_cached(S, "k36all.pkl", sec, fn, m.main_rows())


ANS = ["K09_新", "K31_新", "K40_新", "K36_新", "K29_新", "K30_新", "ax_fib_新", "ax_flip_新", "線を終値で抜けた_新", "K36_もみ合いの帯との重なり"]


def assemble(var):
    """gb5 の表に、この型の cols16・線を終値で抜けた・もみ合いの重なりを乗せる(48・帯の分け方・83 の K09 は gb5 と同じ作り)。"""
    S = pull(var); m = gb4(S); d = m.G.data(); rows = {r["id"]: r for r in m.main_rows()}
    gb5 = G5.rd0("step_gb5_cols.csv.gz").set_index("id", drop=False); X = gb5.copy()
    V = pd.read_csv(S / "cols16_no75.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False).loc[X.id]
    g4c = [c for c in G5.rd0("step_gb4_cols.csv.gz").columns if c in X.columns and c != "id" and not c.endswith(("_決め", "_前"))]
    for c in g4c: X[c] = V[c]
    none = X.id.map(G5.rd0("step_fr7_cols.csv.gz").set_index("id")["戻りの始まり"]) == ""
    X["K40_決め48なし"] = V.K40_新; X["K40_新"] = V.K40_新.where(~none, WAIT); why = V.K40_理由.where(~none, G5.WHY48)
    lo_, hi_, why_, wl, wh = [], [], [], [], []
    for i in X.index:
        lo, hi, t = V.at[i, "K40_帯_下"], V.at[i, "K40_帯_上"], why[i]; wl.append(lo); wh.append(hi)
        if lo and V.at[i, "K40_帯の名前"] in ("4時間足の線", "日足の山谷", "役割が変わった4時間足の線"):
            c0, c1 = f"{float(lo) + .03:.3f}", f"{float(hi) - .03:.3f}"; o = f"({lo}〜{hi})に触れた"; assert o in t, (i, t)
            t = t.replace(o, f"({c0}〜{c1}、前後 3.0 pips まで)に触れた"); lo, hi = c0, c1
        lo_.append(lo); hi_.append(hi); why_.append(t)
    X["K40_理由"], X["K40_帯_下"], X["K40_帯_上"], X["K40_届く幅_下"], X["K40_届く幅_上"] = why_, lo_, hi_, wl, wh
    hit = (V["K09_一度だけ越えて戻った線"] == OK) | (V["K09_一度だけ越えて戻った線_日足"] == OK); flip = hit & (V.K09_新 == NG); WF = m.win_maker(d)
    for i in X.index[flip]:
        vs = [("4時間足の線", "H4", float(v)) for v in V.at[i, "K09_一度だけの線"].split()] + [("日足の線", "D", float(v)) for v in V.at[i, "K09_一度だけの線_日足"].split()]
        names = "、".join(f"{k} {v:.3f}" for k, _t, v in vs)
        X.at[i, "K09_新"] = OK; X.at[i, "K09_届いた物_新"] = names; X.at[i, "K09_理由"] = f"届いた物: {names}(一度だけ越えて戻った線。決め83)"
        for c, v in m.k09_details(d, rows[i], WF(rows[i]), [(k, t, v, v) for k, t, v in vs]).items(): X.at[i, c] = v
    p = pickle.loads((S / "line73.pkl").read_bytes()); ov = pickle.loads((S / "k36all.pkl").read_bytes()); assert len(p) == len(ov) == 2892
    for c, k in (("線を終値で抜けた_新", "new"), ("線を終値で抜けた_新_その線", "line"), ("線を終値で抜けた_起点", "origin"), ("線を終値で抜けた_通り抜けも届いた", "through")): X[c] = [p[i][k] for i in X.index]
    X["K36_もみ合いの帯との重なり"] = [ov[i] for i in X.index]
    X = X.fillna(""); (S / "asm.pkl").write_bytes(pickle.dumps(X))
    base = gb5
    print(var, "gb5 と違う列", {c: int((X[c] != base[c]).sum()) for c in X.columns if not X[c].equals(base[c])})


def write(out):
    """both を本の表にする。_決め に 92・93・97 を足し、gb5 との違いを 1 行ずつ出す。"""
    gb5 = G5.rd0("step_gb5_cols.csv.gz").set_index("id", drop=False)
    V = {v: pickle.loads((ROOT / v / "asm.pkl").read_bytes()) for v in VARS}; X = V["both"].copy()
    assert all((V["off"][c] == gb5[c]).all() for c in gb5.columns) and list(V["off"].columns) == list(gb5.columns), "3 つ外しても gb5 と同じでない"
    who = lambda i, c: "・".join([t for t, v in (("92", "none92"), ("93", "none93"), ("97", "none97")) if V[v].at[i, c] != X.at[i, c]]) or "どれか1つを外しても同じ(2つ以上で)"
    diff = [(i, c[:-2] if c.endswith("_新") else c, gb5.at[i, c], X.at[i, c], who(i, c)) for c in ANS for i in X.index[X[c] != gb5[c]]]
    for c in ANS:
        d = c[:-2] + "_決め" if c.endswith("_新") else None
        if d in X.columns:
            for i in X.index[X[c] != gb5[c]]: X.at[i, d] = (X.at[i, d] + "・" + who(i, c)).strip("・")
    M = G5.M; g4 = G5.rd0("step_gb4_cols.csv.gz")
    used = [(n, c) for n, c, _m in M.read_head(TAB / "step_gb4_cols.csv.gz")] + [("step_gb4_cols", [c for c in g4.columns if c != "id"])]
    head = M.write_head(TAB, used) + " " + M.write_head(TAB, [("step_dw6_add4__step_ea_axes", ["atr_h1_pips", "flip_dist_pips"]), ("step_gb5_cols", [c for c in gb5.columns if c != "id"])]).split(": ", 1)[1]
    sha = lambda f: hashlib.sha256((H / "code" / f).read_bytes()).hexdigest()[:12]
    head += (" / 道具の指紋: " + " ".join(f"{f}={sha(f)}" for f in ("step_gb6.py", "step_gb5.py", "step_gb5_83.py", "step_gb5_k36near.py", "step_gb4.py", "step_gb2.py"))
             + " / 実験・観測専用。勝ち負けは読んでいない。手順GB6 = gb5 に決め92(同じ値段で並んで消えた山谷を足す)・決め93(4時間足の向きは保つ向き)・決め97(K09・K40 の4時間足の役割の帯に K36 の遠さの絞りを当てない)。_前 = step_gb4_cols の *_新。_決め72なし・K40_線の幅0.25・線を終値で抜けた の比べる案は gb5 のまま。")
    X = X.reset_index(drop=True).fillna(""); q = TAB / out
    q.write_bytes(gzip.compress((head + "\n" + X.to_csv(index=False)).encode(), mtime=0))
    Y = pd.read_csv(q, comment="#", dtype=str, keep_default_na=False); assert Y.equals(X) and len(Y) == 2892 and M.check(q, TAB) == []
    D = pd.DataFrame(diff, columns=["id", "項目", "前", "後", "どの決めで変わったか"]); dp = TAB / out.replace("_cols.csv.gz", "_diff.csv"); D.to_csv(dp, index=False)
    print(q.name, len(Y), "行", len(Y.columns), "列", hashlib.sha256(q.read_bytes()).hexdigest()[:16], "| 違い", len(D), "行", dp.name)
    grp = dict(zip(gb5.id, gb5.組)); X = X.set_index("id", drop=False)
    for v in ("only92", "only93", "only97"):
        for c in ANS:
            z = [i for i in X.index if V[v].at[i, c] != gb5.at[i, c]]
            if z: print(f"{v} {c} 全部 {len(z)} 主 {sum(grp[i] == '主' for i in z)}", pd.Series([gb5.at[i, c] + "→" + V[v].at[i, c] for i in z if grp[i] == "主"]).value_counts().head(4).to_dict() if c != "K36_もみ合いの帯との重なり" else "")
    for it, z in D.groupby("項目"): print(" ", it, "全部", len(z), "主", sum(grp[i] == "主" for i in z.id), z[z.id.map(grp) == "主"].どの決めで変わったか.value_counts().to_dict())


def cut(n0, n1):
    """型 both の中身(行の控え・K36・日足の役割・K08 の向き・線を終値で抜けた・重なり)を、入る時刻より後の分足を消した足で作り直して同じかを見る。"""
    S = pull("both"); KN, mk, _N, KA, one = k36tool(S); m = gb4(S); N2 = m._load("gb6ea", "step_ea_k36.py"); m.k36_wrap(N2); A2 = m.K36All(N2); D5 = m._load("gb6d5", "step_dn5_k40.py"); D5.more(); RD = load("gb6rd", "step_gb4_roleD.py")
    d = m.G.data(); m1, _c = m.G.S.load(m.G.FA.CACHE); assert str(m1.t.max()) < "2024-02-01"
    pk = lambda f: pickle.loads((S / f).read_bytes())
    R, K, RL, VW, P, O = pk("W/row.pkl"), pk("W/k36_4_both.pkl"), pk("roled.pkl"), pk("view.pkl"), pk("line73.pkl"), pk("k36all.pkl")
    X = pk("asm.pkl"); gb5 = G5.rd0("step_gb5_cols.csv.gz").set_index("id", drop=False)
    rows = {r["id"]: r for r in m.main_rows()}; order = sorted(X.index, key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    ch = [i for i in order if any(X.at[i, c] != gb5.at[i, c] for c in ANS)]; sel = ch[:20] + [i for i in order if i not in ch][:20]
    word = {1: "上", -1: "下", 0: "様子見"}; bad, n = [], 0; real_rows, real_data, W = m.main_rows, m.G.data, m.W
    same = lambda a, b: pickle.dumps(a) == pickle.dumps(b) or repr(a) == repr(b)
    for i in sel[int(n0):int(n1)]:
        if time.time() - T0 > 55: break
        r = rows[i]; Ts = pd.Timestamp(r["入る時刻_utc"][:16]); d2 = m.read.prep(m.read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts))
        tmp = S / "cut_w"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
        m.W, m.main_rows, m.G.data, m.T0 = tmp, (lambda: [r]), (lambda: d2), time.time(); m.row(999)
        o2 = pickle.loads((tmp / "row.pkl").read_bytes())[i]; m.W, m.main_rows, m.G.data = W, real_rows, real_data; T, sg = m.TS(r), m.SG(r)
        new = dict(row=o2, k36=A2.one(d2, r["入る時刻_utc"][:16], r["向き"], float(r["入る値段"])),
                   role=RD.roles(d2, T, sg), view=word[view_h4(d2, T)], line=parts73(m, d2, D5, r, o2["tol"]), over=KN.frac(KN.cand(one, KA, d2, r)[1], d2, T))
        old = dict(row=R[i], k36=K[i], role=RL[i], view=VW[i], line=P[i], over=O[i]); n += 1
        diff = [k for k in new if not same(new[k], old[k])]
        if diff: bad.append((i, diff))
    print("後の足を消す試し", n0, "から", n, "行 違い", len(bad), bad[:5])


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
