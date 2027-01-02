"""実験。観測専用 / READY通知不可 / 売買未使用。手順GB5 = step_gb4 に 決め48(線の場面にも)・72・73 を足した物。勝ち負けは読まない。
72: 4時間足の戻りの帯は、K08 が見る 4時間足の向き(step_bh_table.bar_cols の k08_h4_flow)が入る向きと逆なら「波が入る向きに無い」。
73: 新しい列 線を終値で抜けた_新 = 戻りの先から 4時間足の値幅×0.25 以内の、4時間足600本・日足の山谷に、その足の終値で 1pip 以上抜けた物がある。
75 は取り消し(K40 の線の幅は前後 3pips のまま。K09 の 0.25 とは問いが違う。304 の絵で決めた)。0.25 の答えは比べる列 K40_線の幅0.25(型 all)。
48: 戻りが無い行(step_fr7_cols の 戻りの始まり が空)の K40 は、どの形でも まだ。
読み漏れの直し: 1時間足の値幅は step_dw6_add4__step_ea_axes の 4 行も読む。
使い方(全部 code/ の外、v7_scenes で): build 型 13|16 / line73 秒 / assemble 出すフォルダ / ind 秒 / indsum 出すフォルダ / cut n0 n1 出すフォルダ
型 = all / no72 / no75 / none(決めを全部外す=gb4 と同じはず)"""
import gzip, hashlib, importlib.util, pickle, shutil, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
SP = Path("/tmp/claude-0/s/297670254253/scratchpad"); S4 = SP / "gb4"; S = SP / "bd_gb5/v2"; W = S / "W"; W.mkdir(parents=True, exist_ok=True)


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


G4 = L("gb5_g4", "step_gb4.py"); M = L("gb5_marks", "step_marks.py")
import numpy as np
import pandas as pd
OK, NG, NA, WAIT, EPS = "○", "×", "対象外", "まだ", 1e-6
ITEMS = ("K09", "K31", "K40", "K36", "K29", "K30")
CMP = ("K09", "K31", "K40", "K30", "K29")
WHY48 = "入る時刻までに戻りが無い(K24 は まだ)"
WHY72 = "戻りを測る4時間足の波が入る向きに無い(K08 の 4時間足の向きが逆)"
WORD = {"上": 1, "下": -1, "様子見": 0}
ON = dict(all=("72", "75"), no72=("75",), no75=("72",), none=())
rd0 = lambda n: pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)


def base(var):
    """step_gb4 の作り(決め65・66)を読み込み、型の決めを足す。"""
    on = ON[var]; role = "roled4_both.pkl"
    for f in ("row.pkl", "bars.pkl", "win.pkl", "k36_4_both.pkl", "roled4_both.pkl", "roled4_13_both.pkl"):
        if not (W / f).exists(): shutil.copy(S4 / f, W / f)
    return on


def module(var, n):
    on = base(var); role = "roled4_both.pkl" if n == "16" else "roled4_13_both.pkl"
    m = G4.load_gb2(role, str(S / f"cols{n}_{var}.csv.gz")); m.W = W / f"{var}{n}"; m.W.mkdir(exist_ok=True)
    for f in W.glob("*.pkl"): shutil.copy(f, m.W / f.name)
    view = pickle.loads((S / "view.pkl").read_bytes()); rows = {r["id"]: r for r in m.main_rows()}; TOL = {}
    rd = m.rd

    def rd2(f):
        x = rd(f)
        if f == "step_ea_axes.csv.gz":
            a = rd("step_dw6_add4__step_ea_axes.csv"); a = a[~a.id.isin(x.id)]; assert len(a) == 4, len(a)
            x = pd.concat([x, a[[c for c in x.columns if c in a.columns]]], ignore_index=True).fillna(""); assert len(x) == 2892 and set(x.id) == set(rows)
        return x
    m.rd = rd2
    load = m.load_pkl

    def load_pkl(nm):
        p, got = load(nm)
        if nm == "row.pkl":
            for i, o in got.items():
                TOL[i] = o["tol"]
                if "72" in on and o["h4"]["ans"] != NA and WORD[view[i]] == -m.SG(rows[i]):
                    o["h4"] = dict(use=False, ans=NA, why=WHY72, lo=None, hi=None, took=o["h4"]["took"])
        return p, got
    m.load_pkl = load_pkl
    if "75" in on:
        cache = {}

        def k40_eval(d, r, bars_, zones, I, kind36=True):
            fixed = []
            for e, tf, k in bars_:
                key = (tf, str(k["time"]))
                if key not in cache: cache[key] = G4.exact_bar(k, d, tf)
                fixed.append((e, tf, cache[key]))
            sg, T = m.SG(r), m.TS(r); close = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); tol = TOL[r["id"]]; Z = []
            for lo, hi, name, v in zones:                       # (触れる下, 触れる上, 名前, 支える側の値段, 書き出す下, 書き出す上)
                if v is not None: Z.append((v - tol, v + tol, name, v, v, v))
                elif "役割" in name:
                    core = (lo, hi) if name == "日足の役割が変わった帯" else (lo + m.Z_, hi - m.Z_)
                    Z.append((core[0] - tol, core[1] + tol, name, lo if sg > 0 else hi, *core))
                else: Z.append((lo, hi, name, lo if sg > 0 else hi, lo, hi))
            rev = [(e, tf, k) for e, tf, k in fixed if (m.is_rev36(k, sg) if kind36 else m.is_rev_(k, sg, I))]
            touch = [(e, tf, k, z) for e, tf, k in rev for z in Z if k["l"] <= z[1] + EPS and k["h"] >= z[0] - EPS]
            JT = {"5分足": "M5", "15分足": "M15"}
            hit = [h for h in touch if sg * (close - h[3][3]) >= -EPS and sg * (float(d.arr[JT[h[1]]][3][int(np.searchsorted(d.end[JT[h[1]]], h[0], "left"))]) - h[3][3]) >= -EPS]
            none = dict(t="", tf="", kind="", name="", lo="", hi="")
            if not Z: return dict(ans="分からない", why="根拠の帯・線が1つも無い", **none)
            if not hit:
                why = "見る足が無い" if not fixed else "反転の足が無い" if not rev else "反転の足はあるが根拠の帯・線に触れない" if not touch else "触れたが終値が反対側"
                return dict(ans=NG, why=why, **none)
            last = max(h[0] for h in hit); tip = lambda k: k["l"] if sg > 0 else k["h"]
            e, tf, k, z = min((h for h in hit if h[0] == last), key=lambda h: (abs(tip(h[2]) - (h[3][0] + h[3][1]) / 2), h[3][2]))
            t = str(e)[:16]; kind = "・".join(k["names"]) or "入る向きの片側のひげ"
            return dict(ans=OK, why=f"{t}(UTC)の{tf}の{kind}が{z[2]}({z[4]:.3f}〜{z[5]:.3f}、前後 {100 * tol:.1f} pips まで)に触れた", t=t, tf=tf, kind=kind, name=z[2], lo=f"{z[4]:.3f}", hi=f"{z[5]:.3f}")
        m.k40_eval = k40_eval
    return m


def build(var, n):
    m = module(var, n)
    if n == "16":
        x = pd.read_csv(S / f"cols13_{var}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
        m.EXTRA = lambda Y: Y.assign(K09_日足帯123=x.loc[Y.id, "K09_新"].values, K40_日足帯123=x.loc[Y.id, "K40_新"].values)
    m.out(); print(var, n, f"{time.time() - T0:.0f}秒")


def env():
    """1 行ずつ読む道具(gb4 の作りをそのまま)。"""
    base("none"); m = G4.load_gb2("roled4_both.pkl", str(S / "x.gz")); m.W = W
    D5 = m._load("gb5d5", "step_dn5_k40.py"); D5.more(); I = m._load("gb5it", "../../v7_items/code/items.py")
    return m, D5, I, m.G.data()


def cached(name, sec, fn, rows):
    p = S / name; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in rows:
        if r["id"] in done: continue
        if time.time() - T0 > float(sec): break
        done[r["id"]] = fn(r)
    p.write_bytes(pickle.dumps(done)); print(name, len(done), "/", len(rows), flush=True)


def new73(m, d, r, ex, tol, S, through=False):
    """決め73(直し): 戻りの始まり S で生きていた線のうち、その時の値段が支える側で、戻りの先が幅 tol で届き、(a) S の後の線の足の終値が 1pip 以上向こう か
    (b) 入る時の 5 分足の終値が反対側。through=True は「戻りの先が通り抜けた線」も届いたと数える比べる版。-> [(値段, 足, 'a'か'b'の組, 足の時刻)]"""
    if not S or ex is None: return []
    T, sg = m.TS(r), m.SG(r); S = np.datetime64(S, "ns")
    at = float(d.arr["M5"][3][d.n_at("M5", S) - 1]); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); got = []
    for tf, name, lines in (("H4", "4時間足の線", m.lines4(d, S)), ("D", "日足の線", m.linesD(d, S))):
        for v0, s_, q in lines:
            v = round(v0, 3); dist = sg * (ex - v)
            if m.broken(d, S, tf, v0, s_, q) or sg * (at - v) < -EPS: continue
            if not (dist <= tol + EPS and (through or dist >= -tol - EPS)): continue
            n0, n1 = d.n_at(tf, S), d.n_at(tf, T); out = np.flatnonzero(sg * (v - d.arr[tf][3][n0:n1]) >= .01 - 1e-6)
            a_ = len(out) > 0; b_ = sg * (now - v) < -EPS
            if a_ or b_: got.append((v, name, "a" * a_ + "b" * b_, str(d.end[tf][n0 + out[0]])[:16] if a_ else ""))
    return sorted(set(got))


def peak73(m, d, r, exT):
    """決め73 の起点: 戻りの先の足より前(同じ足を含む)の、一番新しい 5 分足の山(売りは谷)。入る時刻までに確定した物だけ(q+2 が閉じている)。-> その足の閉じた時刻 / ''"""
    if not exT: return ""
    T, sg = m.TS(r), m.SG(r); n = d.n_at("M5", T); j = int(np.searchsorted(d.end["M5"], np.datetime64(exT, "ns"), "left"))
    P = m.read.pull.__globals__["pivots"](d, "M5")[0 if sg > 0 else 1]; wing = m.read.pull.__globals__["WING"]["M5"]
    got = [q for q in P if q <= j and q + wing <= n - 1]
    return str(d.end["M5"][max(got)])[:19] if got else ""


def line73(sec):
    m, D5, _I, d = env(); _p, R = m.load_pkl("row.pkl"); start = m.k24_starts()[0]

    def fn(r):
        T, sg = m.TS(r), m.SG(r); ex, exT = D5.CK.base_point(d, T, sg, m.read.pull(d, T, sg))[:2]
        o = dict(new=NG, line="", origin="", through=NG, k24=NG, wide=NG, wide_why="戻りの先が無い", now_tf=NG, now5=NG)
        if ex is None: return o
        tol = R[r["id"]]["tol"]; S = peak73(m, d, r, exT); got = new73(m, d, r, ex, tol, S)
        o.update(origin=S[:16], k24=OK if new73(m, d, r, ex, tol, start.get(r["id"])) else NG)
        txt = lambda x: f"{x[1]} {x[0]:.3f}(" + "・".join((["(a) " + x[3] + " の終値で向こうへ"] if "a" in x[2] else []) + (["(b) 入る時の値段が反対側"] if "b" in x[2] else [])) + ")"
        o.update(new=OK if got else NG, line="、".join(map(txt, got)), through=OK if new73(m, d, r, ex, tol, S, through=True) else NG)
        wide = []; now_tf = now5 = False; c5 = float(d.arr["M5"][3][d.n_at("M5", T) - 1])          # 比べる 3 案(前の版のまま)
        for tf, name, lines in (("H4", "4時間足の線", m.lines4(d, T)), ("D", "日足の線", m.linesD(d, T))):
            wide += [f"{name} {v:.3f}" for v, s_, q in lines if round(100 * abs(ex - round(v, 3)), 1) <= 100 * tol + EPS and m.broken(d, T, tf, v, s_, q)]
            last = float(d.arr[tf][3][d.n_at(tf, T) - 1])
            for v, _s, _q in lines:
                if round(100 * abs(ex - round(v, 3)), 1) > 100 * tol + EPS: continue
                now_tf |= sg * (v - last) >= .01 - 1e-6
                now5 |= sg * (c5 - round(v, 3)) < -1e-6
        o.update(wide=OK if wide else NG, wide_why="、".join(sorted(set(wide))), now_tf=OK if now_tf else NG, now5=OK if now5 else NG)
        return o
    cached("line73c.pkl", sec, fn, m.main_rows())


def assemble(outdir):
    g4 = rd0("step_gb4_cols.csv.gz").set_index("id", drop=False); F = rd0("step_fr7_cols.csv.gz").set_index("id")
    V = {v: pd.read_csv(S / f"cols16_{v}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False).loc[g4.id] for v in ON}
    diff = [c for c in g4.columns if not V["none"][c].equals(g4[c])]; print("決めを全部外した作りと gb4 の違いがある列", len(diff), diff[:8]); assert not diff
    none = (g4.id.map(F["戻りの始まり"]) == "")
    for v in V:
        V[v]["K40_新48"] = V[v]["K40_新"].where(~none, WAIT)
    X = V["no75"][list(g4.columns)].copy()          # 本の答え = 決め72 だけの型(75 は取り消し)
    for it in ITEMS: X[it + "_前"] = g4[it + "_新"]
    X.loc[none, "K40_新"] = WAIT; X.loc[none, "K40_理由"] = WHY48  # K40
    for it in ITEMS:
        dec = g4[it + "_決め"]
        ch = (V["no75"][it + "_新"] != V["none"][it + "_新"]) if it != "K40" else (V["no75"].K40_新48 != V["none"].K40_新48)
        dec = dec.where(~ch, (dec + "・72").str.strip("・"))
        if it == "K40":
            ch = none & (V["no75"].K40_新 != WAIT); dec = dec.where(~ch, (dec + "・48").str.strip("・"))
        X[it + "_決め"] = dec
    p73 = pickle.loads((S / "line73c.pkl").read_bytes()); assert len(p73) == 2892
    for col, k in (("線を終値で抜けた_新", "new"), ("線を終値で抜けた_新_その線", "line"), ("線を終値で抜けた_起点", "origin"), ("線を終値で抜けた_K24の起点", "k24"), ("線を終値で抜けた_通り抜けも届いた", "through"), ("線を終値で抜けた_広い案", "wide"),
                   ("線を終値で抜けた_広い案_理由", "wide_why"), ("線を終値で抜けた_今の線の足の終値", "now_tf"), ("線を終値で抜けた_線の一覧だけ替え", "now5")):
        X[col] = [p73[i][k] for i in X.id]
    for it in CMP: X[f"{it}_決め72なし"] = V["none"]["K40_新48" if it == "K40" else it + "_新"].values
    X["K40_線の幅0.25"] = V["all"].K40_新48.values
    X["K40_決め48なし"] = V["no75"].K40_新.values
    wl, wh, lo_, hi_, why = [], [], [], [], []       # K40_帯_下・上 = 帯そのもの・線の値段。届く幅 = 前後 3pips を足した後(戻りの帯・日足の役割の帯は足さない)
    for x in X.itertuples():
        lo, hi, t = x.K40_帯_下, x.K40_帯_上, x.K40_理由; wl.append(lo); wh.append(hi)
        if lo and x.K40_帯の名前 in ("4時間足の線", "日足の山谷", "役割が変わった4時間足の線"):
            c0, c1 = f"{float(lo) + .03:.3f}", f"{float(hi) - .03:.3f}"; old = f"({lo}〜{hi})に触れた"; assert old in t, (x.id, t)
            t = t.replace(old, f"({c0}〜{c1}、前後 3.0 pips まで)に触れた"); lo, hi = c0, c1
        lo_.append(lo); hi_.append(hi); why.append(t)
    X["K40_帯_下"], X["K40_帯_上"], X["K40_理由"] = lo_, hi_, why
    X.insert(X.columns.get_loc("K40_帯_上") + 1, "K40_届く幅_下", wl); X.insert(X.columns.get_loc("K40_届く幅_下") + 1, "K40_届く幅_上", wh)
    ea = m_ea()
    need = (X.K31_新 == OK) | (X.K36_新 == OK); assert not [i for i in X.id[need] if not ea.get(i)], "○ の項目があるのに 1時間足の値幅が空"
    print("1時間足の値幅が空の行", sum(not ea.get(i) for i in X.id))
    used = [(n, c) for n, c, _m in M.read_head(TAB / "step_gb4_cols.csv.gz")] + [("step_gb4_cols", [c for c in g4.columns if c != "id"])]
    head = M.write_head(TAB, used) + " " + M.write_head(TAB, [("step_dw6_add4__step_ea_axes", ["atr_h1_pips", "flip_dist_pips"])]).split(": ", 1)[1]
    head += (" / 実験・観測専用。勝ち負けは読んでいない。手順GB5(code/step_gb5.py)= step_gb4 の作りに 決め48(線の場面にも)・72・73(75 は取り消し。K40 の線の幅は前後 3 pips)。決め73 の起点 = 戻りの先(K09 が見る先)の前の 5 分足の山(売りは谷)。_起点 の時刻は UTC。_前 = step_gb4_cols の *_新。"
             "_決め72なし・_決め48なし はその決めだけ外した答え、K40_線の幅0.25 は線の幅を 0.25 にした答え(比べる列)。")
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True); p = out / "step_gb5_cols.csv.gz"; X = X.reset_index(drop=True).fillna("")
    p.write_bytes(gzip.compress((head + "\n" + X.to_csv(index=False)).encode(), mtime=0))
    Y = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); assert Y.equals(X) and len(Y) == 2892 and M.check(p, TAB) == []
    print(p, len(Y), "行", len(Y.columns), "列", hashlib.sha256(p.read_bytes()).hexdigest()[:16]); counts(Y, g4.reset_index(drop=True))


def m_ea():
    a = rd0("step_dw6_add4__step_ea_axes.csv"); b = rd0("step_ea_axes.csv.gz")
    return {**dict(zip(a.id, a.atr_h1_pips)), **dict(zip(b.id, b.atr_h1_pips))}


def counts(X, g4):
    for it in ITEMS + ("ax_fib", "ax_flip"):
        col = it + "_新"; q = X[X[col] != g4[col]]
        if len(q): print(it, "gb4 から替わる 全部", len(q), "主", int((q.組 == "主").sum()), "重ね", int((q.組 == "重ね").sum()), pd.Series([f"{a}→{b}" for a, b in zip(g4[col][q.index], q[col])]).value_counts().to_dict(), "| 主", pd.Series([f"{a}→{b}" for a, b in zip(g4[col][q.index][q.組 == "主"], q[col][q.組 == "主"])], dtype=str).value_counts().to_dict())
        else: print(it, "替わり 0")
        print("   新", X[col].value_counts().to_dict(), "主○", int(((X.組 == "主") & (X[col] == OK)).sum()))
    for num in ("72", "48"):
        for it in CMP:
            c = f"{it}_決め{num}なし"
            if c not in X.columns: continue
            q = X[X[c] != X[it + "_新"]]
            if len(q): print(" 決め", num, it, "全部", len(q), "主", int((q.組 == "主").sum()), "重ね", int((q.組 == "重ね").sum()), pd.Series([f"{a}→{b}" for a, b in zip(q[c], q[it + "_新"])]).value_counts().to_dict())
    for name, q in (("全部", X), ("主", X[X.組 == "主"])):
        z = q[q.K09_新 != OK]; print("K09 が ○ でない行", name, len(z), "新○", int((z["線を終値で抜けた_新"] == OK).sum()), "通り抜けも", int((z["線を終値で抜けた_通り抜けも届いた"] == OK).sum()),
                                     "a だけ・b だけ・両方", [int(z["線を終値で抜けた_新_その線"].str.contains(p).sum()) for p in (r"\(a\)", r"\(b\)")])
    old = rd0("step_ck_facts_all.csv.gz").set_index("id")["線を終値で抜けた"]; o = X.id.map(old).fillna("(行が無い)")
    for name, q in (("全部", X.index), ("主", X.index[X.組 == "主"]), ("主で K09 が ×", X.index[(X.組 == "主") & (X.K09_新 == NG)])):
        print("線を終値で抜けた 古い→新", name, pd.Series([f"{a}→{b}" for a, b in zip(o[q], X["線を終値で抜けた_新"][q])]).value_counts().to_dict())


# ---------------- 別の書き方(と、後の足を消す試し) ----------------
def indep_env():
    m, D5, I, d = env(); BH = L("gb5bh", "step_bh_table.py")
    pk = lambda n: pickle.loads((W / n).read_bytes())
    return dict(m=m, D5=D5, I=I, d=d, BH=BH, ROLE=pk("roled4_both.pkl"), K=pk("k36_4_both.pkl"), start=m.k24_starts()[0], g4=rd0("step_gb4_cols.csv.gz").set_index("id"))


def one(E, d, r):
    """step_gb2.out() を通さず、1 行の K31・K40・K09・K29・K30・線を終値で抜けた を書き直す。型の元(candle・山谷・帯)は部品を借りる。"""
    m, I = E["m"], E["I"]; i = r["id"]; T, sg, px = m.TS(r), m.SG(r), float(r["入る値段"])
    flow = WORD[E["BH"].bar_cols(d, T, sg)["k08_h4_flow"]]; opp = flow == -sg
    h4 = m.band(d, "H4", T, sg, px); day = m.band(d, "D", T, sg, px)
    o = dict(K31_新=NA if opp else h4["ans"])
    n4 = d.n_at("H4", T); tol = .25 * float(d.X["atr"]["H4"][n4 - 1 - d.off.get("H4", 0)])
    L4_ = [(v, s, q) for v, s, q in m.lines4(d, T)]; LD_ = m.linesD(d, T)
    gone = lambda tf, v, s, q: bool((s * (d.arr[tf][3][q + 1:d.n_at(tf, T)] - v) >= .01 - 1e-6).any())
    ex = E["D5"].CK.base_point(d, T, sg, m.read.pull(d, T, sg))[0]
    o["線を終値で抜けた_新"] = NG; S1 = None
    if ex is not None:
        exT = E["D5"].CK.base_point(d, T, sg, m.read.pull(d, T, sg))[1]; end5 = d.end["M5"]; A = d.arr["M5"][1] if sg > 0 else -d.arr["M5"][2]
        n5 = int(np.searchsorted(end5, T, "right")); q = min(int(np.searchsorted(end5, np.datetime64(exT, "ns"), "left")), n5 - 3)
        while q >= 2 and not A[q] >= A[q - 2:q + 3].max(): q -= 1
        if q >= 2: S1 = end5[q]
    o["線を終値で抜けた_起点"] = "" if S1 is None else str(S1)[:16]
    if S1 is not None:
        p5 = lambda t: float(d.arr["M5"][3][int(np.searchsorted(d.end["M5"], t, "right")) - 1])
        for tf, ls in (("H4", m.lines4(d, S1)), ("D", m.linesD(d, S1))):
            e, cl = d.end[tf], d.arr[tf][3]
            for v, s_, q in ls:
                w = round(v, 3)
                alive = all(s_ * (cl[k] - v) < .01 - 1e-6 for k in range(q + 1, len(cl)) if e[k] <= S1)
                if not (alive and sg * (p5(S1) - w) >= -EPS and abs(ex - w) <= tol + EPS): continue
                if any(sg * (w - cl[k]) >= .01 - 1e-6 for k in range(q + 1, len(cl)) if S1 < e[k] <= T) or sg * (p5(T) - w) < -EPS: o["線を終値で抜けた_新"] = OK
    zones = []                                           # (下, 上, 支える側の値段, 名前)
    for tf, ls, name in (("H4", L4_, "4時間足の線"), ("D", LD_, "日足の山谷")):
        zones += [(v - .03, v + .03, v, name) for v in {round(v, 3) for v, s, q in ls if not gone(tf, v, s, q)}]
    for tf_, lo, hi in E["K"][i]["ok"]:
        if tf_ == "H4": zones.append((lo - .03, hi + .03, (lo - .03) if sg > 0 else (hi + .03), "役割が変わった4時間足の線"))
    zones += [(x["lo"], x["hi"], x["lo"] if sg > 0 else x["hi"], "日足の役割が変わった帯") for x in E["ROLE"][i]]
    if h4["use"] and not opp: zones.append((h4["lo"], h4["hi"], h4["lo"] if sg > 0 else h4["hi"], "4時間足の戻りの帯"))
    if day["use"]: zones.append((day["lo"], day["hi"], day["lo"] if sg > 0 else day["hi"], "日足の戻りの帯"))
    pull = m.pull_bars(d, r, E["start"].get(i), I)
    close = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); last = None
    if pull is None: o["K40_新"] = WAIT
    else:
        for e, tf, k in pull:
            n = "M5" if tf == "5分足" else "M15"; y = G4.exact_bar(k, d, n and tf); c = float(d.arr[n][3][int(np.searchsorted(d.end[n], e, "left"))])
            if not m.is_rev36(y, sg): continue
            for lo, hi, edge, _n in zones:
                if y["l"] <= hi + EPS and y["h"] >= lo - EPS and sg * (close - edge) >= -EPS and sg * (c - edge) >= -EPS: last = e if last is None else max(last, e)
        o["K40_新"] = OK if last is not None else NG
    o["K40_足の時刻"] = "" if last is None else str(last)[:16]
    x = E["g4"].loc[i]
    left = [t for t in x.K09_届いた物_種類.split("、") if t and not (opp and t == "4時間足の戻りの帯")]
    other = x.K09_新 == OK and not x.K09_届いた物_種類        # 届いた物の列に書かない分(元の一覧の他の物)
    o["K09_新"] = OK if left or other else NG
    axes = [a for a in x.K29K30_根拠.split("、") if a and not (opp and a == "戻りの波の半値の帯")]
    o["K30_新"], o["K29_新"] = OK if len(axes) >= 2 else NG, OK if len(axes) == 3 else NG
    return o


def ind(sec):
    E = indep_env()
    cached("ind.pkl", sec, lambda r: one(E, E["d"], r), E["m"].main_rows())


def indsum(outdir):
    done = pickle.loads((S / "ind.pkl").read_bytes()); X = pd.read_csv(Path(outdir) / "step_gb5_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id"); assert len(done) == len(X) == 2892
    for k in next(iter(done.values())):
        bad = [i for i, v in done.items() if v[k] != X.at[i, k]]; print("別の書き方", k, "違い", len(bad), [(i, done[i][k], X.at[i, k]) for i in bad[:5]])


def cut(n0, n1, outdir):
    """40 行(線を終値で抜けた_新 ○ の行と K40 が幅 0.25 と違う行で 20・ほか 20): 入る時刻より後の分足を全部消した足で one() を作り直し、表と比べる。"""
    E = indep_env(); m = E["m"]; X = pd.read_csv(Path(outdir) / "step_gb5_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    m1, _c = m.G.S.load(m.G.FA.CACHE); assert str(m1.t.max()) < "2024-02-01"
    rows = {r["id"]: r for r in m.main_rows()}; order = sorted(X.index, key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    a = ([i for i in order if X.at[i, "線を終値で抜けた_新"] == OK] + [i for i in order if X.at[i, "K40_新"] != X.at[i, "K40_線の幅0.25"] and X.at[i, "線を終値で抜けた_新"] != OK])[:20]; sel = a + [i for i in order if i not in a][:20]
    p = S / f"cut_{n0}.pkl"; bad = []; n = 0
    for i in sel[int(n0):int(n1)]:
        if time.time() - T0 > 50: break
        r = rows[i]; Ts = pd.Timestamp(r["入る時刻_utc"][:16]); d2 = m.read.prep(m.read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts))
        v = one(E, d2, r); n += 1
        bad += [(i, k, X.at[i, k], w) for k, w in v.items() if w != X.at[i, k]]
    print("後の足を消す試し", n0, "から", n, "行 違い", len(bad), bad[:6])


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
