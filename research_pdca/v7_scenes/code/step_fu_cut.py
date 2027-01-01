"""実験。観測専用 / 売買未使用。手順FU: つなぐ前の「後の足が混じっていないか」。勝ち負けは読まない。表は書き換えない。
主の id を sha256 の小さい順に、FINAL32 と伏せ(step_fh_index の 伏せ=○)を除いた線 24・三角 6、と R2410。
入る時刻より前に始まった 1 分足だけで足を作り直し(閉じていない足も消える)、表を作った関数を呼び直して、表の答え・理由・時刻の列と比べる。
違えば全部の足でも出し直す(表と合わないだけか、後の足かを分ける)。
python3 -B code/step_fu_cut.py 名前 [秒]   名前: fa fa2 k25 fb7 fc2 fd fg fo fr fs fp3 k03 k10 leak / out / ids"""
import gc
import hashlib
import importlib.util
import pickle
import sys
import textwrap
import time
import traceback
from functools import lru_cache
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
CODE = Path(__file__).resolve().parent; H = CODE.parent; TAB = H / "tables"; sys.path.insert(0, str(CODE))
W = Path("/tmp/claude-0/s/297670254253/scratchpad/fu"); W.mkdir(exist_ok=True)


def L(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


J3 = L("fu_j3", "step_ck_join3.py")
import numpy as np
import pandas as pd

TABLES = dict(fa="step_fa_cols", fa2="step_fa2_cols", k25="step_fa2_cols", fb7="step_fb7_gyaku", fc2="step_fc2_cols", fd="step_fd_cols", fg="step_fg_k40",
              fo="step_fo_cols", fr="step_fr_cols", fs="step_fs4_cols", fp3="step_fp3_tri", k03="step_dw6_k03", k10="step_dw6_k10", leak="step_dw6_k10")


def tab(name):
    return J3.load(TAB, name).copy()


def jrd(f, **kw):
    """各プログラムの rd の代わり。増えた行の足し分をつないだ形で読む。"""
    t = J3.load(TAB, f.split(".csv")[0])
    return t.copy() if t is not None else pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def plan_cols(name):
    P = pd.read_csv(TAB / "step_ck_plan3.csv", comment="#", dtype=str, keep_default_na=False); out = []
    for r in P.to_dict("records"):
        for t, c in (("元の表", "列"), ("上書きの表", "上書きの列"), ("理由の表", "理由の列"), ("内訳の表", "内訳の列")):
            if name in r[t].split("+"): out += [x for x in r[c].split("+") if x]
    return list(dict.fromkeys(out))


def ids():
    M = jrd("step_dw7_main.csv.gz"); F = jrd("step_fh_index.csv")
    ban = set(F.id[F["伏せ"] == "○"]) | set(__import__("re").findall(r"\b(?:BL|R|X)\d{4}\b", (H / "FINAL32.md").read_text()))
    m = M[(M["組_合わせ"] == "主") & ~M.id.str.replace("_cf", "").isin({b.replace("_cf", "") for b in ban})]      # 確かめ後(_cf)も元の場面と同じ扱い
    h = lambda x: hashlib.sha256(x.encode()).hexdigest()
    pick = lambda q, n: sorted(q, key=h)[:n]
    return pick(m.id[m["形"] == "e2"], 24) + pick(m.id[m["形"] != "e2"], 6) + ["R2410"]


def rows():
    M = jrd("step_dw7_main.csv.gz").set_index("id", drop=False)
    return [M.loc[i].to_dict() for i in ids()]


# ---------- 足 ----------
_BASE = {}


def base_data():
    if not _BASE:
        A = L("fu_fa", "step_fa_cols.py"); m1, c = A.S.load(A.CACHE); assert str(m1.t.max()) < "2024-02-01"
        _BASE.update(A=A, m1=m1, c=c)
    return _BASE


def Tof(r):
    return pd.Timestamp(r["入る時刻_utc"][:16])


@lru_cache(maxsize=2)
def prep(T):
    """T=None は全部の足。"""
    B = base_data(); read = B["A"].read
    if T is None: return read.prep(B["c"])
    m2 = B["m1"][B["m1"].t < T].reset_index(drop=True)
    d = read.prep(read.v5.C(m2, T)); assert max(d.end["M5"]) <= np.datetime64(T), T
    return d


@lru_cache(maxsize=1)
def minutes():
    return base_data()["A"].BR.minutes()


def cut_min(T):
    m = minutes(); return m if T is None else m[m.t < T]


# ---------- 表ごと: setup() -> calc(r, T) -> {列: 値}(T=None は全部の足) ----------
def s_fa():
    B = base_data(); A = B["A"]; A.rd = jrd
    R = {x["id"]: x for x in A.base()}; BR = A.BR

    def calc(r, T):
        mm = cut_min(T); h1, h4 = BR.bars(mm, "H1"), BR.bars(mm, "H4"); h4["w"] = BR.wilder(h4)
        return A.one(prep(T), h1, h4, R[r["id"]])
    return calc


def s_fa2():
    F = L("fu_fa2", "step_fa2_cols.py"); F.A.rd = jrd; R = {x["id"]: x for x in F.base()}; t = tab("step_fa2_cols").set_index("id")
    K = L("fu_k14w", "step_fa2_k14w.py")

    class Ctx:                                   # 場面の足が値段から決まらない行は、表の足をそのまま使う(足の決め方は見ていない)
        def tf(self, d, r): return t.at[r["id"], "K14_足"]

    def calc(r, T):
        d = prep(T); o = F.one(d, R[r["id"]], Ctx())
        if o["K14_main_値段"] != "":
            v, _ = K.width(d, o["K14_足"], float(o["K14_main_値段"]), o["K14_main_山谷の足"], np.datetime64(r["入る時刻_utc"], "ns"), 1 if r["向き"] == "買い" else -1)
        else: v = ""
        o["K14_抜けた幅pips"] = v
        return o
    return calc


def s_k25():
    """K25_main = step_fa2_k25 の分け方。材料(K25_line=step_dn_cols.one、K25_new=step_fa_cols.one)を足を切って作り直す。K25_fix(step_cx2b.k25)は表のまま。"""
    from types import SimpleNamespace
    K = L("fu_k25", "step_fa2_k25.py"); DN = L("fu_dn", "step_dn_cols.py"); B = base_data(); A = B["A"]; A.rd = jrd
    R = {x["id"]: x for x in A.base()}
    CX = jrd("step_cx2b_cols.csv.gz").set_index("id").to_dict("index")
    it = pd.concat([jrd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf
    src = (CODE / "step_fa2_k25.py").read_text()
    body = textwrap.dedent(src[src.index("    for i in T.id:"):src.index('    T["K25_main"], T["K25_main_理由"]')])
    full = DN.load()

    def calc(r, T):
        i = r["id"]; d = prep(T); x = R[i]; o = {}
        if r["形"] == "c_cf": dn = {}; new = x["K25"]
        else:
            if T is None: dd, d2 = full
            else:
                atr = dict(d.X["atr"])
                for tf in ("H4", "H1"): atr[tf] = np.r_[np.full(d.off.get(tf, 0), np.nan), atr[tf]]
                dd = d; d2 = DN.read.D(d.arr, d.end, atr); d2.off = {"H4": 0, "H1": 0}
            Bb = {tf: dict(end=dd.end[tf], **dict(zip("ohlc", dd.arr[tf]))) for tf in ("M5", "H1")}; DN.HP = DN.Y.C.pivots(Bb["H1"], DN.Y.C.WING["H1"])
            if r["形"] == "e2":
                dn = {k: "" if v is None else str(v) for k, v in DN.one(dd, d2, Bb, dict(r, tf=it[i])).items()}
                y = dict(x); line, st = dn.get("K25_line", ""), dn.get("K25_line_state", "")
                fix = CX.get(i, {}).get("K25_fix", "")
                if not (fix and fix != "対象外"): y.update(K25=line, K25_from="K25_line" if line else "")
                y["K25_state"] = st; y["K25_brk"] = [dn.get(f"K25_{k}_brk_t", "") for k in ("main", "upper") if dn.get(f"K25_{k}_state") == "同じ向きへ抜けた"]
                nobrk = y["K25_from"] == "K25_line" and st == "同じ向きへ抜けた" and not any(y["K25_brk"])
                new = K.MADA if nobrk else y["K25"]
                o["K25_line_state"] = st
            else: dn = {}; new = x["K25"]
        g = dict(K.__dict__); g.update(T=SimpleNamespace(id=[i]), fa=pd.DataFrame([dict(id=i, K25_new=new, 形=r["形"])]).set_index("id"), CX=CX, DN={i: dn} if dn else {}, val=[], why=[])
        exec(body, g)
        o.update(K25_main=g["val"][0], K25_main_理由=g["why"][0])
        return o
    return calc


def s_fb7():
    F = L("fu_fb7", "step_fb7.py"); _d, M, TF, T3 = F.context(); G = M.set_index("id", drop=False)

    def calc(r, T):
        i = r["id"]; s = 1 if r["向き"] == "買い" else -1
        return F.row(i, F.read_side(prep(T), G.loc[i].to_dict(), -s, TF[i], T3.get(i, TF[i])))
    return calc


def s_fc2():
    F = L("fu_fc2", "step_fc2.py"); C = F.Ctx()

    def calc(r, T):
        if T is None: return F.row(C, r["id"], C.X.d)
        B = {tf: {k: v[:F.BR.n_at(b, np.datetime64(T, "ns"))] for k, v in b.items()} for tf, b in C.B.items()}
        return F.row(C, r["id"], prep(T), B)
    return calc


def s_fd():
    F = L("fu_fd", "step_fd_cols.py"); V = F.T.S.K.V; allm = V.minutes(); inp = F.T.S.K.inputs(); F.T.S.K.inputs = lambda: inp
    E = F.Env.__new__(F.Env); E.M = jrd("step_dw7_main.csv.gz"); E.items = jrd("step_ck_items.csv.gz").set_index("id"); E.tri5 = jrd("step_cx2_trirows5.csv.gz").set_index("id")
    E.prev24 = jrd("step_cz_k24t.csv.gz").set_index("id"); E.I = L("fu_items", "../../v7_items/code/items.py")
    G = jrd(F.K40_TABLE).set_index("id"); cache = {}

    def judge(T):
        if cache.get("T", 0) != T:
            V.minutes = (lambda: allm) if T is None else (lambda: allm[allm.t < T])
            try: cache.update(T=T, J=F.judge_new())
            finally: V.minutes = lambda: allm
        return cache["J"]

    def calc(r, T):
        i, shape, T_s = r["id"], r["形"], r["入る時刻_utc"][:16]; d = prep(T); J = judge(T); E.d = d; sg = 1 if r["向き"] == "買い" else -1; g = G.loc[i]
        o = {}; full24 = None
        if shape == "e2":
            full24 = F.k24(J, i, T_s, E.prev24.loc[i]); k24m, k24b, k24n, start = (full24[k] for k in ("K24_main", "K24_bar_t", "K24_bar_name", "K24_start_t"))
            o.update({k: full24[k] for k in ("K24_main", "K24_理由", "K24_cross")})
        else:                                     # 三角の K24 は前の表の写し(ここでは作り直さない)
            s = jrd("step_fd_cols.csv.gz").set_index("id").loc[i]; k24m, k24b, k24n, start = s.K24_main, s.K24_bar_t, s.K24_bar_name, s.K24_start_t
        k40 = g[F.K40_COL]; t40, n40, bar40 = "", "", None
        if k40 == F.OK: t40, n40 = g["足の時刻"], g["足の種類"]; bar40 = E.ohlc(d, F.JT[g["足の分足"]], t40)
        o.update(F.Bars(d).k41(sg, T_s, k40, t40, g["足の分足"], k24m, start))
        o.update(F.K28(E, J).one(i, shape, T_s, sg))
        return o
    return calc


def s_fg():
    F = L("fu_fg", "step_fg_k40.py"); env = F.env_of({"e2", "c", "c_cf"}); cache = {}

    def calc(r, T):
        if r["形"] == "c_cf":
            if T is None: return F.one(env["C"].d, r, env)
            C2 = env["C"].cut(r["入る時刻_utc"][:16]); return F.one(C2.d, r, dict(env, C=C2))
        return F.one(env["d"] if T is None else prep(T), r, env)
    return calc


def s_fo():
    F = L("fu_fo", "step_fo_cols.py"); F.rd = jrd
    d0, C = F.setup(); backs = pickle.loads((F.W / "back.pkl").read_bytes())

    def calc(r, T):
        if T is None: return F.one(d0, C, r, backs)
        d = prep(T)
        B = {tf: dict(zip(("o", "h", "l", "c"), d.arr[tf]), end=d.end[tf], atr=np.zeros(len(d.end[tf]))) for tf in ("M5", "M15", "H1", "H4", "D")}
        C2 = dict(C, BP=(B, {tf: F.D5.BY.C.pivots(B[tf], F.D5.BY.C.WING[tf]) for tf in ("H4", "D")}))
        return F.one(d, C2, r, backs)
    return calc


def s_fr():
    F = L("fu_fr", "step_fr_cols.py"); M, prev = F.inputs()

    def calc(r, T):
        return F.one(prep(T), r, prev.get(r["id"], ""))
    return calc


def s_fs():
    """step_fs(首の線の行)→ step_fs2.one → step_fs4.one を切った足で続けて呼ぶ。ほかの行の fs3 より前の元の答え(fb2・dl2d・fb5。K34 は同じ型の今の答えを残す)は写し。"""
    F4 = L("fu_fs4", "step_fs4.py"); F2 = F4.S2; FS = L("fu_fs", "step_fs.py"); B7 = F4.F7; c = F2.ctx(); B7.TRI["v"] = c["TRI"]; cur = FS.current(); N = FS.neck_rows()
    TF = c["TF"]; T3 = B7.context()[3]; ST = jrd("step_fs_cols.csv.gz").set_index("id", drop=False)

    def calc(r, T):
        i = r["id"]; d = prep(T); rr = c["G"].loc[i].to_dict(); s = 1 if r["向き"] == "買い" else -1
        row = ST.loc[i].to_dict(); Q = dict(c["Q"])
        if i in c["N"]: o1, q = FS.one(d, N[i], cur[i]); row.update(o1); Q[i] = q
        fs = c["FS"].copy()
        for k, v in row.items():
            if k in fs.columns: fs.at[i, k] = v
        fwd = B7.read_side(d, rr, s, TF[i], T3.get(i, TF[i]))
        c2 = dict(c, FS=fs, fwd={i: fwd}, Q=Q)
        o = F2.one(d, rr, c2)
        three = {}
        for k in F2.ITEMS:
            three[k], three[k + "理由"] = row[f"{k}_main"], row[f"{k}_理由"]
            if o["new"][k] != o["cur"][k]: three[k], three[k + "理由"] = o["new"][k], "FS2: " + o["why"][k]
        x = F4.one(d, rr, c2, o, dict({k: three[k] for k in F2.ITEMS}, K34理由=three["K34理由"]))
        out = {}
        for k in F2.ITEMS: out[f"{k}_main"], out[f"{k}_理由"] = x["new"][k], x["why"][k]
        return out
    return calc


def s_fp3():
    """三角の K24・K41(step_fp3)。切り方は step_fp3 と同じ C.cut(入る時刻)。抜けた足(step_fo)と K40(step_fg)は表のまま。"""
    F = L("fu_fp3", "step_fp3.py"); F.rd = jrd; E = F.Tri()

    def calc(r, T):
        if T is None: return E.one(r["id"])
        return E.one(r["id"], C=E.C.cut(r["入る時刻_utc"][:16]))
    calc.only = lambda r: r["形"] != "e2"
    return calc


def s_k03():
    """発表の予定表だけを読み、値段を読まない(切る物は無い)。呼び直して表と合うかだけ。"""
    F = L("fu_k03", "step_dw6_k03_by_designer.py"); Wd = F.windows(); src = (CODE / "step_dw6_k03_by_designer.py").read_text()
    body = textwrap.dedent(src[src.index("    for i, x in m.iterrows():"):src.index("    O = pd.DataFrame(out)")])
    empty = pd.Series(dtype=str); t = tab("step_dw6_k03").set_index("id")

    def calc(r, T):
        g = dict(F.__dict__); g.update(W=Wd, m=pd.DataFrame([r]).set_index("id"), c=empty, t3=empty, out=[]); exec(body, g)
        o = g["out"][0]; o["K03_前"] = t.at[r["id"], "K03_前"]
        return o
    return calc


def s_k10(shift=None):
    F = L("fu_k10", "step_dw6_k10.py"); CY = L("fu_cy", "step_cy_build.py")
    tf = pd.concat([jrd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf; bl = jrd("step_bl_tri.csv.gz").set_index("id").tf

    def calc(r, T):
        x = dict(r)
        if shift: x["入る時刻_utc"] = str(Tof(r) + shift)       # わざと: 入る時刻より後の足まで見る版
        t = bl[r["id"].replace("_cf", "")] if r["形"] in ("c", "c_cf") else tf[r["id"]]
        return F.one(CY, prep(T), x, t)
    return calc


def s_leak():
    return s_k10(pd.Timedelta(days=3))


# ---------- 比べる ----------
def norm(v):
    if v is None: return ""
    s = str(v)
    return "" if s in ("nan", "None", "NaT") else s


def same(a, b):
    a, b = norm(a), norm(b)
    if a == b: return True
    try: return abs(float(a) - float(b)) < 1e-6
    except ValueError: return False


def run(name, budget):
    p = W / f"{name}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    R = rows(); todo = [r for r in R if r["id"] not in done]
    if not todo: print(name, "済", len(done)); return
    table = tab(TABLES[name]).drop_duplicates("id").set_index("id"); cols = [c for c in plan_cols(TABLES[name]) if c in table.columns]
    if name in ("k25",): cols = ["K25_main", "K25_main_理由", "K25_line_state"]
    if name == "fa2": cols = [c for c in cols if not c.startswith("K25")]
    calc = globals()["s_" + name]()
    print(name, "用意", f"{time.time() - T0:.0f}秒 列{len(cols)}", flush=True)
    if hasattr(calc, "only"): todo = [r for r in todo if calc.only(r)]
    for r in todo:
        if time.time() - T0 > budget: break
        i = r["id"]; out = []
        try:
            b = calc(r, Tof(r))
            if name == "leak": a = calc(r, None)                          # わざとの版: 表の代わりに、同じ版を全部の足で
            else:
                a = table.loc[i].to_dict()
                if name == "k25": a["K25_line_state"] = jrd("step_dn_cols.csv.gz").set_index("id").K25_line_state.get(i, "")
            use = [c for c in (cols if name != "leak" else ["K10", "K10_理由"]) if c in b]
            full = None
            if any(not same(a.get(c), b[c]) for c in use) and name != "leak": full = calc(r, None)
            for c in use:
                ok = same(a.get(c), b[c])
                out.append((c, "同じ" if ok else "違う", "" if ok else norm(a.get(c)), "" if ok else norm(b[c]), "" if ok else norm((full or {}).get(c))))
            for c in [c for c in cols if c not in b and name not in ("leak",)]: out.append((c, "見ていない", "", "", ""))
        except Exception as e:
            tb = traceback.extract_tb(e.__traceback__)[-1]
            out.append(("(全部)", "呼べない", "", f"{type(e).__name__}: {str(e)[:150]} @{Path(tb.filename).name}:{tb.lineno}", ""))
        done[i] = out; p.write_bytes(pickle.dumps(done)); gc.collect()
        bad = [x for x in out if x[1] not in ("同じ", "見ていない")]
        print(name, i, f"{time.time() - T0:.0f}秒", bad[:3] if bad else "同じ", flush=True)
    print(name, len(done), "/", len(R))


def out():
    got = []; M = {r["id"]: r for r in rows()}
    for name, t in TABLES.items():
        p = W / f"{name}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
        label = t if name != "leak" else "(わざと後の足を見る版)step_dw6_k10"
        for i in ids():
            if name == "fp3" and M[i]["形"] == "e2": continue
            if i not in done: got.append(dict(表=label, 列="(" + name + ")", 場面=i, 形=M[i]["形"], 結果="見ていない", 前="", 後="", 全部の足="")); continue
            for c, res, a, b, f in done[i]:
                if name == "fg" and res == "見ていない": res = "同じ" if norm(tab(t).set_index("id").at[i, c]) == "" else "違う"   # 反転の足が無い行は列を返さない=空
                got.append(dict(表=label, 列=c, 場面=i, 形=M[i]["形"], 結果=res, 前=a, 後=b, 全部の足=f))
    for g in got:
        g["判定"] = "" if g["結果"] != "違う" else "後の足で変わる" if not same(g["後"], g["全部の足"]) else "全部の足でも表と違う(後の足ではない)"
    X = pd.DataFrame(got).rename(columns={"結果": "同じ/違う", "前": "前(表)", "後": "後(切った足)"})
    with open(TAB / "step_fu_cut.csv", "w") as h:
        h.write("# 実験。観測専用。手順FU(code/step_fu_cut.py)。後の足を消して作り直した物と表の比べ。勝ち負けは読まない。\n"); X.to_csv(h, index=False)
    print(X.groupby(["表", "同じ/違う"]).size().to_string())
    y = X[X["同じ/違う"].isin(["違う", "呼べない"])]
    print(y.groupby(["表", "列", "同じ/違う", "判定"]).size().to_string())


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "out": out()
    elif a == "ids": print(ids())
    else: run(a, float(sys.argv[2]) if len(sys.argv) > 2 else 90)
