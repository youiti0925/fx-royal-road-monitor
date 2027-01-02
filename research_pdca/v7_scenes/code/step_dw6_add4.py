"""実験。観測専用 / READY通知不可 / 売買未使用。手順DW6(add4): dw6 で増えた 4 行(R0625 R2444 X5027 R2410)に、つなぐ設定の e2 の表と列を作る。勝ち負けは読まない。
新しい判定は書かない: 各表を作ったプログラムの関数(または式の部分をそのまま exec)を当てる。書くのは scratchpad と tables/step_dw6_add4*.csv だけ。
確かめ: 同じ呼び方を、答えのある行 30 行に当てて元の表と比べる。4 行は後の足を消して作り直す(CUT=id)。
python -B code/step_dw6_add4.py prep | stage 名前 | write        (CUT=id を付けると、その 1 行だけ、その時刻より後の足を消す)"""
import ast
import gzip
import hashlib
import importlib.util
import io
import os
import pickle
import re
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; CODE = HERE / "code"; TAB = HERE / "tables"
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/add4")
NEW = ["R0625", "R2444", "X5027", "R2410"]
CUT = os.environ.get("CUT", "")
OK, NG, NA, UNK = "○", "×", "対象外", "分からない"
NS = lambda s: np.datetime64(str(s)[:16], "ns")
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
WD = SCR / (f"cut_{CUT}" if CUT else "full")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


def strs(rows):
    return pd.read_csv(io.StringIO(pd.DataFrame(rows).to_csv(index=False)), dtype=str, keep_default_na=False)


def save(name, obj):
    WD.mkdir(parents=True, exist_ok=True); (WD / f"{name}.pkl").write_bytes(pickle.dumps(obj))


def got(name):
    return pickle.loads((WD / f"{name}.pkl").read_bytes())          # 後を消す側は、自分の置き場の物しか読まない


def rows():
    X = pd.read_csv(SCR / "rows.csv", dtype=str, keep_default_na=False)
    return X[X.id == CUT].reset_index(drop=True) if CUT else X


def cut_time():
    X = rows(); assert len(X) == 1; return pd.Timestamp(X["入る時刻_utc"][0][:16])


def cut_d(AU):
    """step_ea_k36 / step_dw6_k10 の後の足を消す試しと同じ作り直し。-> (d, c)"""
    read = AU.read; m1 = AU.S.load(AU.CACHE)[0]; T = cut_time(); c = read.v5.C(m1[m1.t < T].reset_index(drop=True), T)
    return read.prep(c), c


def redirect(names=()):
    """TAB の代わり: names は scratch から、ほかは本物から読む。names への書き込みは scratch に行く。"""
    class P:
        def __truediv__(self, n): return WD / n if n in names else TAB / n
    return P()


def wrap(orig, table):
    def f(name, *a, **k):
        return table[name].copy() if name in table else orig(name, *a, **k)
    return f


# ---------------- 行を決める ----------------
def prep():
    SCR.mkdir(parents=True, exist_ok=True)
    cy = rd("step_cy_trades.csv.gz"); m5 = rd("step_dw5_main.csv.gz").set_index("id"); m6 = rd("step_dw6_main.csv.gz").set_index("id")
    sig = lambda r: (r["入る時刻_utc"][:16], float(r["入る値段"]), r["損切り"] and float(r["損切り"]), r["利確"] and float(r["利確"]))
    der = rd("step_bm2_derived.csv.gz").set_index("id").tri_ids
    have = None
    for t in ("step_ck_items", "step_ck_reasons", "step_cx2b_cols", "step_cz_k23", "step_dq2_k20", "step_dn_cols", "step_ea_k36", "step_dl2d_k38", "step_dl2_detail", "step_dl_detail",
              "step_ck_facts", "step_ee_marks", "step_dt_k33", "step_ea_axes", "step_dn3_k33", "step_dn3_axes", "step_dw6_k10", "step_cz_k24t"):
        s = set(rd(f"{t}.csv.gz").id); have = s if have is None else have & s
    pool = [r.id for r in cy.itertuples() if r.形 == "e2" and r.id in have and r.id in m5.index and m5.at[r.id, "形"] == "e2" and r.id in m6.index
            and sig(cy.set_index("id").loc[r.id]) == sig(m5.loc[r.id]) == sig(m6.loc[r.id]) and not der.get(r.id, "").split()]
    k34 = set(rd("step_dn3_k34.csv.gz").id)
    key = lambda i: hashlib.sha256(i.encode()).hexdigest()
    check = sorted([i for i in pool if i in k34], key=key)[:8]; check += sorted([i for i in pool if i not in check], key=key)[:30 - len(check)]
    assert len(check) == 30 and not set(NEW) & set(cy.id)
    c = cy.set_index("id", drop=False)
    new = []
    for i in NEW:
        x = m6.loc[i]; o = {k: "" for k in cy.columns}
        o.update(id=i, 形="e2", 数える組=x["組_合わせ"], **{k: x[k] for k in ("向き", "入る時刻_utc", "入る値段", "損切り", "利確", "倍率")}); new.append(o)
    X = pd.concat([pd.DataFrame(new), c.loc[check]], ignore_index=True)[list(cy.columns)]
    X.to_csv(SCR / "rows.csv", index=False)
    print("行", len(X), "確かめ 30(うち二つの山・底 8)候補", len(pool))


# ---------------- 元の表を作った関数 ----------------
def st_k36():
    K = _load("a4k36", "step_cx2_k36.py"); E = _load("a4ea", "step_ea_k36.py")
    if CUT: d = cut_d(K.AU)[0]; d2 = d
    else:
        d = K.context(); _m1, _c, d2 = E.M.A3.A.load()
    out = {}
    for r in rows().to_dict("records"):
        T = NS(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1; o = K.kept(d, T, sg); rp = o["rp"]
        a = dict(K36_v8=o["v8"], K36_kept=K.table_word(o["kept"]), reason=o["reason"], band_tf="" if rp is None else rp["tf"],
                 band_lo="" if rp is None else round(float(rp["lo"]), 3), band_hi="" if rp is None else round(float(rp["hi"]), 3))
        b = E.one(d2, r["入る時刻_utc"], r["向き"])
        out[r["id"]] = dict(cx=a, ea=b)
    save("k36", out)


def st_ck():
    os.environ["CK_ROWS"] = str(SCR / "rows.csv")
    B = _load("a4ckb", "step_ck_build.py"); cz = _load("a4cz", "step_cz_cols.py"); k36 = got("k36")
    C = light_ck(B); B.prepare(C); mem("準備")
    if CUT:
        T = cut_time(); C["d"], c = cut_d(B.AU); B.F.context.c = c; C["c"] = c
        C["BR"] = B.IN3.load(T)
        for mod, call in ((B.BX, "bx"), (B.BY, "by")):
            f0 = mod.R.minutes; mod.R.minutes = lambda f0=f0: f0()[lambda m: m.t < T]
            if call == "bx":
                m = mod.R.minutes(); C["B"] = {tf: mod.R.bars(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}; C["dow"] = {tf: mod.dow_series(C["B"][tf], mod.WING[tf]) for tf in mod.WING}
            else: C["yB"], C["yP"] = mod.load()[:2]
    out = pickle.loads((WD / "ck_part.pkl").read_bytes()) if (WD / "ck_part.pkl").exists() else {}
    news = C["news"]; WD.mkdir(parents=True, exist_ok=True)
    for i in C["rows"].index:
        if i in out: continue
        t1 = time.time()
        r = C["rows"].loc[i].to_dict()
        A, errs, mat, WY = B.all_row(C, i); A, WY = dict(A), dict(WY); before = str(A["K36"])
        if before != k36[i]["cx"]["K36_kept"]:                       # step_ck_ov と同じ: K36_kept で作り直す
            C["override"] = {"K36": pd.Series({i: k36[i]["cx"]["K36_kept"]})}
            a2, w2 = B.price_row(C, i, {i: (A,)}); C["override"] = {}
            A.update(a2); WY.update(w2)
        A["K05"] = B.N1.k02_k05(NS(r["入る時刻_utc"]), r["向き"], float(r["入る値段"]), news)["K05_announced"]
        nm = cz.entry_names(C["rows"][C["rows"].id == i].reset_index(drop=True), {(i, "K41"): ("", str(WY.get("K41", "")))})[i]
        k41_any = A["K41"]; A["K41"] = cz.judge(A["K41"], cz.side_of(nm, 1 if r["向き"] == "買い" else -1, B.I.NAME_SIDE))
        out[i] = dict(A=A, WY=WY, mat=B.apply_mat(C, i, mat), err=";".join(errs), K41_name=nm, K41_any=k41_any, K36_before=before)
        (WD / "ck_part.pkl").write_bytes(pickle.dumps(out))
        print("ck", i, "失敗:" + out[i]["err"] if errs else "", f"{time.time() - t1:.0f}秒", flush=True); mem(i)
    save("ck", out)


def mem(tag):
    print(tag, [l.split()[1] for l in open("/proc/self/status") if l.startswith(("VmRSS", "VmHWM"))], "kB(最大・今)", flush=True)


def light_ck(B):
    """step_ck_build.context() と同じ中身を、要る行だけ残して作る(2GB の上限のため。1分足の表は残さない)。run_line が読まない ba・t10 は読まない。"""
    import gc
    F, BI = B.F, B.BI; R = rows(); ids = set(R.id); C = {}
    C["d"] = F.load(BI.CACHE); F.targets_all(); C["c"] = F.context.c; mem("足と場面の線")
    C["src"] = {i: s for i, s in zip(F.both().id, F.both().src) if i in ids}
    C["old"] = B.rd(B.IN_LINE).set_index("id").loc[list(R.id)]
    C["it"] = pd.concat([B.rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").loc[list(R.id)]
    need = {(t, s) for t, s in zip(C["it"].time_utc, C["it"].side)} | {(t[:16], s) for t, s in zip(R["入る時刻_utc"], R["向き"])}
    F.context.targets = {s: {k: v.copy() for k, v in q.items() if k in need} for s, q in F.context.targets.items()}; gc.collect(); mem("線を絞る")
    C["rows"] = R.set_index("id", drop=False); C["news"] = B.N1.news(); C["ev"] = B.BB3.N.load(); mem("指標と出来事")
    H1, H4, _m = B.IN3.load(); C["BR"] = (H1, H4, None); del _m; gc.collect(); mem("BR")
    m = B.BX.R.minutes(); bars = {tf: B.BX.R.bars(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}; del m; gc.collect()
    C["B"] = bars; C["dow"] = {tf: B.BX.dow_series(bars[tf], B.BX.WING[tf]) for tf in B.BX.WING}; mem("B")
    C["yB"], C["yP"] = B.BY.load()[:2]; gc.collect(); mem("yB")
    C["der"] = B.rd("step_bm2_derived.csv.gz").set_index("id").loc[list(R.id)]
    C["own"] = {r.id: r for r in B.rd("step_bn3_own.csv.gz").itertuples(index=False)}
    C["ba3"] = pd.concat([B.rd(f"step_ba3_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").loc[list(R.id)]
    C["override"], C["override_mat"] = {}, {}
    C["swing"] = {r.id: r.swing_px for r in B.rd("step_cv_stops.csv.gz").itertuples()}
    gc.collect()
    return C


def items_reasons():
    """step_ck_merge の決まりのうち、線の行の、使う分(K05 の文・K41 の文・差し替え項目の文)。-> (items の表, reasons の表)"""
    ck = got("ck"); k36 = got("k36"); R = rows()
    src = dict(K02=("step_cx2b_cols.csv.gz", "K02_fix"), K03=("step_cx2b_cols.csv.gz", "K03_fix"), K25=("step_cx2b_cols.csv.gz", "K25_fix"),
               K23=("step_cz_k23.csv.gz + step_cz_k23_add.csv.gz", "K23_entry"), K24=("step_cz_k24t.csv.gz", "K24_sign2"), K36=("step_cx2_k36.csv.gz", "K36_kept"))
    I, W = [], []
    for r in R.to_dict("records"):
        i = r["id"]; c = ck[i]; new = {k: str(v) for k, v in c["A"].items() if re.fullmatch(r"K\d\d", k)}; new["K36"] = k36[i]["cx"]["K36_kept"]
        I.append(dict(id=i, 形=r["形"], 数える組=r["数える組"], CY=r.get("CY", ""), 入る時刻_utc=r["入る時刻_utc"], 入る値段=r["入る値段"], 損切り=r["損切り"], 利確=r["利確"], K41_name=c["K41_name"], **new))
        for k, a in new.items():
            t = c["WY"].get(k, "")
            if k == "K05": t = "K05_announced(発表後版)を入る時刻・入る値段で。K05_2y の答えは列 K05_2y"
            if k == "K41": t = "逆向きの名前だけなら×(step_cz_cols の judge)。名前は列 K41_name。 " + str(t)
            if k in src:
                f, col = src[k]; t = f"{f} の {col}" + ("(入る時刻)" if f.startswith("step_cx2b") else "")
            W.append(dict(id=i, item=k, answer=a, numbers=str(t)))
    return strs(I).fillna(""), strs(W)


def st_cz():
    """K13(step_cz_bn.shape2)・K23(step_cz_k23.one)・K24(step_cz_k24t.one)"""
    BN = _load("a4bn", "step_cz_bn.py"); K = _load("a4k23", "step_cz_k23.py"); T24 = _load("a4k24", "step_cz_k24t.py")
    B5, AU = K.mods(); recs = K.scene_rows(B5)
    if CUT: d = cut_d(AU)[0]
    else: d = B5.B.load()
    dk, I_ = BN._data(); dk = d if CUT else dk; atrs = BN._atrs(dk)
    J = T24.S.Judge()
    if CUT:
        n = int(np.searchsorted(J.b5["end"], np.datetime64(cut_time(), "ns"), "right"))
        for k in list(J.b5): J.b5[k] = J.b5[k][:n] if hasattr(J.b5[k], "__len__") and len(J.b5[k]) > n else J.b5[k]
    out = {}
    for r in rows().to_dict("records"):
        i = r["id"]; T_s = r["入る時刻_utc"][:16]; sg = 1 if r["向き"] == "買い" else -1
        res = {t: BN.shape2(dk, I_, atrs, NS(T_s), t) for t in BN.TFS}
        o13 = {}
        for t in BN.TFS: o13.update({f"{t}_shape": res[t]["old"], f"{t}_shape2": res[t]["new"], f"{t}_nearly_same": res[t]["same"]})
        o13["K13_new"] = UNK if any(res[t]["new"] == "足りない" for t in BN.TFS) else OK
        o23 = K.one(B5, AU, d, recs[i], T_s, float(r["入る値段"]), sg)
        o24 = {k: v for k, v in T24.one(J, i, T_s).items() if not k.startswith("_")}
        out[i] = dict(k13=o13, k23=o23, k24=o24)
        print("cz", i, flush=True)
    save("cz", out)


def st_k25():
    """K25: step_cx2b.k25(前の答え = step_bm3_items の場面の線の答え)と news の式、step_dn_cols.one。"""
    X2 = _load("a4cx2b", "step_cx2b.py"); DN = _load("a4dn", "step_dn_cols.py"); ck = got("ck")
    R = rows(); bm3 = rd("step_bm3_items.csv.gz").set_index("id")
    R2 = R.copy(); R2["K25"] = [bm3.at[i, "K25"] for i in R2.id]
    X2.rd = wrap(X2.rd, {"step_cy_trades.csv.gz": R2}); X2.WORK = WD / "cx2b"
    if CUT:
        mm = _load("a4cxm", "step_bm3_inputs.py"); d = cut_d(_load("a4au", "step_au_table.py"))[0]
        A_ = _load("a4kp", "step_bk4_keypoints.py").A
        X2._load = lambda n, f, o=X2._load: (SimpleNamespace(A=SimpleNamespace(load=lambda: (None, None, d))) if f == "step_bk4_keypoints.py" else o(n, f))
    (WD / "cx2b").mkdir(parents=True, exist_ok=True); (WD / "cx2b/k25.pkl").unlink(missing_ok=True)
    while not X2.k25(): pass
    k25 = pickle.loads((WD / "cx2b/k25.pkl").read_bytes())
    N1 = _load("a4n1", "step_bn_items.py"); r2 = N1.news()[0].copy(); rest = N1.news()[1:]
    for t in rd("step_cx2a_fomc_times.csv").itertuples():
        m = r2.title.astype(str).str.contains("FOMC press conference") & (r2.date_local == t.date_local) & r2.start.isna()
        utc = lambda hm: pd.Timestamp(f"{t.date_local} {hm}").tz_localize(t.tz).tz_convert("UTC").tz_localize(None)
        r2.loc[m, "start"], r2.loc[m, "stop"], r2.loc[m, "time_local"] = utc(t.time_local), utc(t.time_end_local), t.time_local
    d, d2 = DN.load() if not CUT else (d, None)
    if CUT:
        atr = dict(d.X["atr"])
        for tf in ("H4", "H1"): atr[tf] = np.r_[np.full(d.off.get(tf, 0), np.nan), atr[tf]]
        d2 = DN.read.D(d.arr, d.end, atr); d2.off = {"H4": 0, "H1": 0}
    Bb = {tf: dict(end=d.end[tf], **dict(zip("ohlc", d.arr[tf]))) for tf in ("M5", "H1")}; DN.HP = DN.Y.C.pivots(Bb["H1"], DN.Y.C.WING["H1"])
    it = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf
    out = {}
    for r in R.to_dict("records"):
        i = r["id"]; old = ck[i]["A"]["K02"]
        q = N1.k02_k05(r["入る時刻_utc"][:16], r["向き"], float(r["入る値段"]), (r2, *rest))["K02_2y"]
        a = dict(k25.get(i, dict(id=i))); a.pop("K25_pair", None)
        a.update(K25_pair=bm3.at[i, "K25"], K02_old=old, K02_fix=q if old == UNK else old)
        a["K25_fix"] = a.get("K25_fix", a["K25_pair"])
        dn = DN.one(d, d2, Bb, dict(r, tf=it[i]))
        out[i] = dict(cx=a, dn=dict(dn, 形="e2", 数える組=r["数える組"], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], K09_cy=r["K09"]))
    save("k25", out)


def st_k20():
    Q2 = _load("a4dq2", "step_dq2_k20.py")
    I, _W = items_reasons(); R = rows().copy(); R["K20"] = [I.set_index("id").at[i, "K20"] for i in R.id]
    Q2.rd = wrap(Q2.rd, {"step_cy_trades.csv.gz": R}); Q2.Q.rd = wrap(Q2.Q.rd, {"step_cy_trades.csv.gz": R}); Q2.TAB = redirect(("step_dq2_k20.csv.gz",))
    if CUT:
        AU = _load("a4au", "step_au_table.py"); d = cut_d(AU)[0]
        Q2.Q.F_.load = lambda *a, **k: d
    WD.mkdir(parents=True, exist_ok=True); (WD / "dq2_k20.pkl").unlink(missing_ok=True)
    argv, sys.argv = sys.argv, ["x", "table", str(WD)]
    while not (WD / "step_dq2_k20.csv.gz").exists(): Q2.table()
    sys.argv = argv


def st_dl2():
    """step_dl2_build.py をそのまま、行の表と途中の置き場だけ替えて走らせる。"""
    src = (CODE / "step_dl2_build.py").read_text(); k36 = got("k36"); R = rows()
    work = WD / "dl2"; work.mkdir(parents=True, exist_ok=True)
    for p in work.glob("c_*.pkl"): p.unlink()

    def sub(a, b):
        nonlocal src
        assert src.count(a) == 1, a; src = src.replace(a, b)
    sub('WORK = SCR / "dl2"', f'WORK = Path({str(work)!r})')
    sub('ROWS = rd("step_cy_trades.csv.gz").set_index("id", drop=False)', 'ROWS = ROWS_.set_index("id", drop=False)')
    sub('CF = rd("step_cx2_trirows.csv.gz").set_index("id", drop=False)', 'CF = rd("step_cx2_trirows.csv.gz").set_index("id", drop=False).iloc[:0]')
    sub('B.IN_ROWS.startswith(("step_cv", "step_cy"))', 'True')
    sub('C["override"] = {"K36": rd("step_cx2_k36.csv.gz").set_index("id").K36_kept}', 'C["override"] = {"K36": K36_}\n    C["rows"] = ROWS\n    CUTTER(C, B); d = C["d"]')

    sub('full, price, sp, ov = (B.load_done(CK, m) for m in ("all", "price", "sigprice", "ov"))', 'full, price, sp, ov = FULL_, {}, {}, {}')
    ck = got("ck")

    def sig_(r): return (r["入る時刻_utc"][:16], r["入る値段"], r["損切り"], r["利確"])
    full = {r["id"]: (dict(ck[r["id"]]["A"], K41=ck[r["id"]]["K41_any"], K36=ck[r["id"]]["K36_before"], _sig=sig_(r)), [], {}, ck[r["id"]]["WY"]) for r in R.to_dict("records")}

    def cutter(C, B):
        if not CUT: return
        T = cut_time(); C["d"], c = cut_d(B.AU); B.F.context.c = c; C["c"] = c
        f0 = B.BY.R.minutes; B.BY.R.minutes = lambda: f0()[lambda m: m.t < T]; C["yB"], C["yP"] = B.BY.load()[:2]
    g = dict(__file__=str(CODE / "step_dl2_build.py"), __name__="a4_dl2", ROWS_=R, FULL_=full, K36_=pd.Series({i: k36[i]["cx"]["K36_kept"] for i in R.id}), CUTTER=cutter)
    exec(compile(src, "dl2", "exec"), g)


def st_k38():
    """step_ds_cols(k38・loose・DR.one)→ step_dl2c の向き → step_dl2d の決まり。"""
    DS = _load("a4ds", "step_ds_cols.py"); I, W = items_reasons(); R = rows()
    why = W[W["item"] == "K38"].set_index("id").numbers; I = I.set_index("id")
    it = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    kinds = rd("step_bi2_table.csv.gz").set_index("id").k38_lines; names = rd("step_bm3_items.csv.gz").set_index("id").pattern_name
    sl = pd.concat([rd(f"scene_lines_{p}.csv") for p in ("halfyear", "2y_extra")])
    sl = sl[sl.type.isin(["2", "3"]) & (sl.after_outcome == "戻って返した")].drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"])
    cy = rd("step_cy_trades.csv.gz").set_index("id")
    DN = DS.DN; d, d2 = DN.load() if not CUT else (None, None)
    if CUT:
        d = cut_d(_load("a4au", "step_au_table.py"))[0]
        atr = dict(d.X["atr"])
        for tf in ("H4", "H1"): atr[tf] = np.r_[np.full(d.off.get(tf, 0), np.nan), atr[tf]]
        d2 = DN.read.D(d.arr, d.end, atr); d2.off = {"H4": 0, "H1": 0}
    DIR = {"二つの山": "売り", "三尊": "売り", "三つの山": "売り", "二つの底": "買い", "逆三尊": "買い", "三つの底": "買い"}
    out = {}
    for r0 in R.to_dict("records"):
        i = r0["id"]; x = it.loc[i]
        # 線の種類・pattern_name は step_cy_trades の列。4 行は step_bm3_items の型の名前と、場面の線の種類(首の型 = 2・3)
        key = (x.time_utc, x.side, x.rep_line_id)
        lk = cy.at[i, "線の種類"] if i in cy.index else ("首の型" if key in sl.index else "")
        pn = cy.at[i, "pattern_name"] if i in cy.index else names.get(i, "")
        r = dict(id=i, 形="e2", 数える組=r0["数える組"], 向き=r0["向き"], 入る時刻_utc=r0["入る時刻_utc"], 入る値段=r0["入る値段"], 損切り=r0["損切り"], 利確=r0["利確"],
                 線の種類=lk, pattern_name=pn, tf=x.tf, scene_t=x.time_utc, lines_kind=kinds.get(i, ""), K38_old=I.at[i, "K38"])
        r["src"] = "首の型" if "首" in lk else "線の型" if pn else "型なし"
        if r["src"] == "首の型": r["neck"] = sl.loc[key].to_dict()
        neck_name, line_name = why[i].split("、")
        r.update(bin=neck_name.split("=", 1)[1], name=line_name.split("=", 1)[1].replace("なし", "") if line_name.endswith("=なし") else line_name.split("=", 1)[1])
        o = dict(DS.k38(d, r), K39_src=r["src"], K39_zz_match=DS.DR.one(d, d2, r)["K39_zz_match"])
        new, old = DS.answers(o); q = DS.loose(d, r)
        main = (OK if q["ok"] else NG) if q else (NG if o["K38_kind"] in ("線の型", "三角の行") else "") or o["K38_entry"]
        pt34 = old
        if o["K38_kind"] == "首の型":
            base = o["K38_name"].split("(")[0]; side = "崩れた" if "(" in o["K38_name"] else "同じ" if DIR[base] == r["向き"] else "逆"
        else: side = "型なし" if o["K38_kind"] == "型なし" else "どちらへも抜ける型"
        good = main == OK and side not in ("逆", "崩れた")
        s = side
        k39 = NG if pt34 != NA and not good else pt34
        v = dict(K38=OK if good else NG, K38_side=side, K38_main=main, K38_name=o["K38_name"], K38_kind=o["K38_kind"], K39_pt34=pt34, K39_前=NG if pt34 != NA and main != OK else pt34, K39=k39)
        v["K38_なぜ"] = why_line(v); out[i] = v
    save("k38", out)


def why_line(v):
    """step_dl2d_k38_by_designer.py の K38_なぜ の式をそのまま。"""
    line = next(x for x in (CODE / "step_dl2d_k38_by_designer.py").read_text().splitlines() if x.startswith('X["K38_なぜ"] = '))
    g = dict(X=pd.DataFrame([v]), OK=OK); exec(line, g); return g["X"]["K38_なぜ"][0]


def st_k40():
    """K40_s2: step_cx3_k40s2.one。"""
    Q = _load("a4k40", "step_cx3_k40s2.py"); I, _W = items_reasons(); cz = got("cz"); C = Q.Ctx()
    if CUT:
        T = str(rows()["入る時刻_utc"][0][:16]); t5 = np.datetime64(T, "m"); t5 = t5 - np.timedelta64(int(T[14:16]) % 5, "m")   # 元の cut と同じ(5分の区切りまで)
        J0 = C.J; C = Q.R3.Ctx().cut(str(t5)); i = CUT
        C.J.R = {i: J0.R[i]}; C.J.one = type(J0).one.__get__(C.J)
    I = I.set_index("id"); out = {}
    for r in rows().to_dict("records"):
        i = r["id"]
        x = dict(r, 組_合わせ=r["数える組"], 組_合わせ_K23数え="", K40_今=I.at[i, "K40"], K24=cz[i]["k24"]["K24_sign2"], 時刻=r["入る時刻_utc"])
        out[i] = Q.one(C, x); print("k40", i, flush=True)
    save("k40", out)


def st_facts():
    """step_ck_pb → step_ck_pbt → step_ck_facts を、行の表・まとめの表だけ替えて走らせる。"""
    I, W = items_reasons(); R = rows().copy(); R["組_合わせ"] = R["数える組"]
    work = WD / "facts"; work.mkdir(parents=True, exist_ok=True)
    for p in work.glob("*.pkl"): p.unlink()
    base = next(x for x in (TAB / "step_ck_plan3.csv").read_text().splitlines() if x.startswith("土台,")).split(",")[3] + ".csv.gz"
    table = {f"step_dw{n}_main.csv.gz": R for n in range(5, 20)}          # 走らせている間に土台の名前が替わっても同じ行を読ませる
    table.update({base: R, "step_ck_items.csv.gz": I, "step_ck_reasons.csv.gz": W})
    d = None
    if CUT: d = cut_d(_load("a4au", "step_au_table.py"))[0]

    def run(name, patches, call):
        src = (CODE / name).read_text()
        for a, b in patches:
            assert a in src, (name, a); src = src.replace(a, b)
        g = dict(__file__=str(CODE / name), __name__="a4x", TABLE_=table, WRAP_=wrap, DCUT=d)
        exec(compile(src, name, "exec"), g); g["WORKDIR"] = work; call(g)
    rd_line = 'rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)'
    rd_new = 'rd = WRAP_(lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False), TABLE_)'
    cutload = [("d = BI.F.load(BI.CACHE)", "d = DCUT if DCUT is not None else BI.F.load(BI.CACHE)")]
    for k in (0, 1): run("step_ck_pb.py", [(rd_line, rd_new)] + cutload, lambda g: g["main"](k, 2))
    run("step_ck_pbt.py", [(rd_line, rd_new), ('S = Path("/tmp/claude-0/s/297670254253/scratchpad")', f"S = Path({str(work)!r})")] + cutload, lambda g: g["main"]())
    run("step_ck_facts.py", [(rd_line, rd_new), ('WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ck_facts.pkl")', f"WORK = Path({str(work / 'ck_facts.pkl')!r})"),
                             ("d = N1.F.load(N1.BI.CACHE) if", "d = (DCUT if DCUT is not None else N1.F.load(N1.BI.CACHE)) if"),
                             ('(TAB / "step_ck_facts.csv.gz").write_bytes', f'(Path({str(WD)!r}) / "step_ck_facts.csv.gz").write_bytes')], lambda g: g["main"]())
    assert (WD / "step_ck_facts.csv.gz").exists()


def st_misc():
    """K10(step_dw6_k10.one)・足の穴(step_ee_marks.at_entry)"""
    K10 = _load("a4k10", "step_dw6_k10.py"); EE = _load("a4ee", "step_ee_marks.py")
    CY, _M, tf, _bl, _n, _t = K10.setup("step_dw6_main.csv.gz")
    P, m1, d = EE.world()
    if CUT:
        T = cut_time(); d = cut_d(CY.A)[0]
        m1 = m1[m1.t <= T].reset_index(drop=True)          # 入る足の始値(入る時刻の 1 分足)は読む
        d10 = d
    else: d10 = CY.A.load()[2]
    D = EE.view(P, m1, d); out = {}
    for r in rows().to_dict("records"):
        i = r["id"]
        _o, _s, days = EE.at_entry(P, D, r)
        out[i] = dict(k10=dict(形="e2", 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], 入る値段=r["入る値段"], **{k: v for k, v in K10.one(CY, d10, r, tf[i]).items() if k != "_w"}),
                      穴="○" if days else "", days=days)
    save("misc", out)


# ---------------- 表にまとめる(軸・型・内訳)----------------
def tables():
    """-> {表の名前: DataFrame}。ここは足を読まない式と、距離・首の型の関数だけ。"""
    I, W = items_reasons(); R = rows(); ids = list(R.id); ck = got("ck"); k36 = got("k36"); cz = got("cz"); k25 = got("k25"); k38 = got("k38"); misc = got("misc")
    X = {}
    X["step_ck_items"] = I; X["step_ck_reasons"] = W
    X["step_cx2b_cols"] = strs([dict(k25[i]["cx"], id=i) for i in ids])
    X["step_dn_cols"] = strs([k25[i]["dn"] for i in ids])
    meta = {r["id"]: r for r in R.to_dict("records")}
    X["step_cz_k13"] = strs([dict(id=i, 数える組=meta[i]["数える組"], **cz[i]["k13"]) for i in ids])
    X["step_cz_k23"] = strs([dict(id=i, 数える組=meta[i]["数える組"], 形="e2", K23=ck[i]["A"]["K23"], **cz[i]["k23"]) for i in ids])
    X["step_cz_k24t"] = strs([dict(id=i, time_used=meta[i]["入る時刻_utc"][:16], **cz[i]["k24"]) for i in ids])
    X["step_ea_k36"] = strs([dict(id=i, 形="e2", 向き=meta[i]["向き"], 入る時刻_utc=meta[i]["入る時刻_utc"], K36_kept=k36[i]["cx"]["K36_kept"], K36_kept_前の表の言葉=ck[i]["K36_before"], **k36[i]["ea"]) for i in ids])
    X["step_dl2d_k38"] = strs([dict(id=i, **{k: v for k, v in k38[i].items() if k != "_why_src"}) for i in ids])
    X["step_ee_marks"] = strs([dict(id=i, 足の穴=misc[i]["穴"]) for i in ids])
    X["step_dw6_k10"] = strs([dict(id=i, **misc[i]["k10"]) for i in ids])
    X["step_dq2_k20"] = pd.read_csv(WD / "step_dq2_k20.csv.gz", dtype=str, keep_default_na=False)
    X["step_ck_facts"] = pd.read_csv(WD / "step_ck_facts.csv.gz", comment="#", dtype=str, keep_default_na=False)
    X["step_dl2_detail"] = dl2_detail(I, R)
    X["step_dl_detail"] = dl_detail(I, W, R, X["step_cz_k13"])
    X["step_cx3_k40s2"] = strs([got("k40")[i] for i in ids])
    axes_tables(X, I, W, R, ck)
    X["step_ck_k34"] = ck_k34(X, I, R)
    clean(X, I, k25, cz)
    X["step_ee_marks"] = ee_marks(X, R)
    # つなぐ設定が読む足し分のうち、理由の表の縦持ちは item の列が要る(step_ck_join3.added の鍵)
    return X


def ee_marks(X, R):
    """step_ee_marks.main の、1 行を作る部分をそのまま実行(全部の列)。K48_all8 = step_dw5 の 参考_K48 は増えた行で空になるので、
    8 項目(step_dl2_detail の K47_*)の合わせ(step_dw5 の verdict の式)。30 行で元の表と比べる。"""
    import textwrap
    EE = _load("a4ee2", "step_ee_marks.py"); P, m1, d = EE.world()
    if CUT:
        T = cut_time(); d = cut_d(_load("a4au", "step_au_table.py"))[0]; m1 = m1[m1.t <= T].reset_index(drop=True)
    D = EE.view(P, m1, d)
    src = (CODE / "step_ee_marks.py").read_text()
    body = textwrap.dedent(src[src.index('    for r in M.to_dict("records"):'):src.index("        old = tri if i in tri.index else cy")]) + "\n"
    m5 = rd("step_dw5_main.csv.gz").set_index("id"); m7 = rd("step_dw7_main.csv.gz").set_index("id")
    M = pd.DataFrame([dict((m7 if r["id"] in NEW else m5).loc[r["id"]], id=r["id"]) for r in R.to_dict("records")])
    E8 = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")
    dl2 = X["step_dl2_detail"].set_index("id")
    v8 = {i: NG if NG in l else UNK if UNK in l else OK for i, l in ((i, [dl2.at[i, f"K47_{e}"] for e in E8]) for i in R.id)}
    ix = lambda f: rd(f).set_index("id")
    cf_order = rd("step_cf_order.csv")
    g = dict(M=M, P=P, D=D, at_entry=EE.at_entry, np=np, pd=pd, yn=EE.yn, DIR=EE.DIR, rows=[], chk={"入る値段が始値と違う": 0},
             ax=X["step_ea_axes"].set_index("id"), ds=X["step_dl2d_k38"].set_index("id"), dw=pd.DataFrame(dict(参考_K48=pd.Series(v8))),
             e2=ix("step_bj_e2.csv.gz"), pre=ix("step_bj_pre.csv.gz"), size=ix("step_bj3_e2_size.csv"), ca=ix("step_ca_entry.csv.gz"), tri=ix("step_cx2_trirows.csv.gz"),
             cy=ix("step_cy_trades.csv.gz"), used=set(rd("step_bj_used_for_check.csv").id), leak=set(cf_order[cf_order.leak == "○"].id))
    exec(body, g)
    return strs(g["rows"]).fillna("")


def ck_k34(X, I, R):
    """step_ck_k34.py をそのまま実行(主の表・型の表・まとめの表だけ 34 行の物に替える)。"""
    src = (CODE / "step_ck_k34.py").read_text()
    a = 'rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)'; b = '(TAB / "step_ck_k34.csv.gz").write_bytes'
    assert src.count(a) == 1 and src.count(b) == 1
    m = R.assign(組_合わせ=R["数える組"]); table = {f"step_dw{n}_main.csv.gz": m for n in range(5, 20)}
    table.update({"step_dn3_k34.csv.gz": X["step_dn3_k34"], "step_ck_items.csv.gz": I})
    src = src.replace(a, "rd = WRAP_(lambda f: pd.read_csv(TAB / f, comment='#', dtype=str, keep_default_na=False), TABLE_)").replace(b, '(OUT_ / "step_ck_k34.csv.gz").write_bytes')
    exec(compile(src, "k34", "exec"), dict(__file__=str(CODE / "step_ck_k34.py"), __name__="a4k34", WRAP_=wrap, TABLE_=table, OUT_=WD))
    return pd.read_csv(WD / "step_ck_k34.csv.gz", comment="#", dtype=str, keep_default_na=False)


def clean(X, I, k25, cz):
    """まとめの表: step_ck_merge の差し替え(K02・K23・K24・K25)を当て、別の表が答える項目と「前の答え」の列を外す。"""
    x = X["step_ck_items"]; drop = "K03 K10 K29 K30 K47 K48 K49 K50 K52 K53 K54 K56 K57".split()
    x["K02"] = [k25[i]["cx"]["K02_fix"] for i in x.id]; x["K25"] = [k25[i]["cx"]["K25_fix"] for i in x.id]
    x["K23"] = [cz[i]["k23"]["K23_entry"] for i in x.id]; x["K24"] = [cz[i]["k24"]["K24_sign2"] for i in x.id]
    X["step_ck_items"] = x.drop(columns=drop)
    w = X["step_ck_reasons"]; w = w[~w["item"].isin(drop)].copy()
    w["answer"] = [X["step_ck_items"].set_index("id").at[i, k] for i, k in zip(w.id, w["item"])]
    X["step_ck_reasons"] = w
    X["step_cz_k23"] = X["step_cz_k23"].drop(columns="K23")
    X["step_ea_k36"] = X["step_ea_k36"].drop(columns="K36_kept_前の表の言葉")


def dl2_detail(I, R):
    """step_dl2_write.py の、行を組む部分をそのまま実行。"""
    src = (CODE / "step_dl2_write.py").read_text()
    body = src[src.index('words = {"上"'):src.index('X = pd.DataFrame(out).fillna("")')]
    got_ = {}
    for p in sorted((WD / "dl2").glob("c_*.pkl"), key=lambda p: p.stat().st_mtime): got_.update(pickle.loads(p.read_bytes()))
    K13 = rd("step_cz_k13.csv.gz").set_index("id")
    K13 = pd.concat([K13, strs([dict(id=i, **v["k13"]) for i, v in got("cz").items() if i not in K13.index and (not CUT or i == CUT)] or [dict(id="-")]).set_index("id")])
    g = dict(jobs=[("line", r) for r in R.to_dict("records")], got=got_, re=re, OK=OK, NG=NG, UNK=UNK, NA=NA, BM2={}, K13=K13, ITEMS=I.set_index("id"), EIGHT=("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置"))
    exec(body, g)
    return strs(g["out"]).fillna("")


def dl_detail(I, W, R, k13t):
    """step_dl_detail.py の K01・K05・K06・K07・K13・K45 の部分をそのまま実行。"""
    src = (CODE / "step_dl_detail.py").read_text()
    seg = lambda a, b: src[src.index(a):src.index(b)]
    import textwrap
    parts = [textwrap.dedent(seg("    # K01\n", "    # K09\n")), textwrap.dedent(seg("    # K13(step_cz_k13)", "    # K14(")) if "    # K14" in src[src.index("    # K13(step_cz_k13)"):] else None,
             textwrap.dedent(seg("    # K45\n", "    # K49")) if "    # K47" in src[src.index("    # K45\n"):] else None]
    assert all(parts), [p is None for p in parts]
    TXT = {(i, k): (a, n) for i, k, a, n in zip(W.id, W["item"], W.answer, W.numbers)}
    pick = lambda m, s, d="": (lambda g: g[1] if g else d)(re.search(m, s))
    out = []
    for x in I.to_dict("records"):
        i = x["id"]
        g = dict(x=x, i=i, o={"id": i}, why=lambda k, i=i: TXT[(i, k)][1], num=lambda k, i=i: TXT[(i, k)][1], sg=None, tri=False, side=x and R.set_index("id").at[i, "向き"], re=re, pick=pick, OK=OK, NG=NG, UNK=UNK, NA=NA, WAIT="まだ",
                 check=lambda *a, **k: None, K13=k13t.set_index("id"), TF6=("W", "D", "H4", "H1", "M15", "M5"))
        for p in parts: exec(p, g)
        out.append(g["o"])
    return strs(out).fillna("")


def axes_tables(X, I, W, R, ck):
    """step_dp_axes → step_dt_k33 → step_ea_axes → step_dn3_build(K34・K33・軸)。"""
    ids = list(R.id)
    mats = strs([dict(id=i, **ck[i]["mat"]) for i in ids])
    band = strs([dict(id=i, **got("k36")[i]["cx"]) for i in ids])
    DP = _load("a4dp", "step_dp_axes.py"); DT = _load("a4dt", "step_dt_k33.py")
    d = None
    if CUT: d = cut_d(_load("a4au", "step_au_table.py"))[0]
    Rcy = R.copy()
    DP.cyside = R.set_index("id")["向き"].to_dict()
    DP.rd = wrap(DP.rd, {"step_ck_items.csv.gz": I, "step_ck_reasons.csv.gz": W, "step_cx2_k36.csv.gz": band, "step_ck_k2930_materials.csv.gz": mats, "step_cy_trades.csv.gz": Rcy.assign(K30=[I.set_index("id").at[i, "K30"] for i in ids])})
    if d is not None:
        o = DP._load; DP._load = lambda n, f: (lambda m: (setattr(m, "context", lambda: d), m)[1])(o(n, f)) if f == "step_cx2_k36.py" else o(n, f)
    WD.mkdir(parents=True, exist_ok=True); DP.TAB = redirect(("step_dp_axes.csv.gz",)); DP.main()
    dp = pd.read_csv(WD / "step_dp_axes.csv.gz", comment="#", dtype=str, keep_default_na=False)
    if d is None: d = DT.K.context()
    why = W[W["item"] == "K33"].set_index("id").numbers.to_dict(); bn = rd("step_bn_items.csv.gz").set_index("id")
    nk = {i: re.search(r"首がはっきり=(×)", w) is not None for i, w in why.items()}; rows_ = []
    for r in I.to_dict("records"):
        o = dict(id=r["id"], 形=r["形"], 数える組=r["数える組"], 入る時刻_utc=r["入る時刻_utc"], K33_old=r["K33"], **DT.row(d, r, why, bn, []))
        o["K33_k28_首がはっきり"] = NG if o["K33_k28"] == OK and nk.get(r["id"]) else o["K33_k28"]
        o["K33_main"] = NG if nk.get(r["id"]) else o["K33_k28"]
        rows_.append(o)
    K = strs(rows_).fillna(""); X["step_dt_k33"] = K
    DT.rd = wrap(DT.rd, {"step_dp_axes.csv.gz": dp, "step_cy_trades.csv.gz": R}); DT.cf_axes = lambda d: pd.DataFrame(); DT.TAB = redirect(("step_dt_axes.csv.gz",)); DT.axes(K, d)
    dt = pd.read_csv(WD / "step_dt_axes.csv.gz", comment="#", dtype=str, keep_default_na=False)
    EA = _load("a4eaa", "step_ea_axes.py")
    src = (CODE / "step_ea_axes.py").read_text()
    body = src[src.index('    A = rd("step_dt_axes.csv.gz")'):src.index("    changed = K.K36_kept.values")]
    import textwrap
    body = textwrap.dedent(body); assert body.count(" and len(A) == 2888") == 1
    body = body.replace(" and len(A) == 2888", "")
    g = dict(rd=wrap(EA.rd, {"step_dt_axes.csv.gz": dt, "step_ea_k36.csv.gz": X["step_ea_k36"], "step_dw4_target3.csv.gz": R.assign(組_合わせ_3回=R["数える組"])}), OK=OK, NG=NG, np=np, pd=pd)
    exec(body, g)
    X["step_ea_axes"] = strs(g["A"].to_dict("records")).fillna("")
    D3 = _load("a4dn3", "step_dn3_build.py")
    src = (CODE / "step_dn3_build.py").read_text(); a = " and len(D) == 2888"; assert src.count(a) == 1
    m5 = R.assign(組_合わせ=R["数える組"])
    D3.rd = wrap(D3.rd, {"step_dl2_detail.csv.gz": X["step_dl2_detail"], "step_dt_k33.csv.gz": K, "step_dw5_main.csv.gz": m5, "step_ck_items.csv.gz": I, "step_ea_axes.csv.gz": X["step_ea_axes"]})
    D3.context = lambda: d
    kept = {}
    D3.save = lambda name, t, note: kept.__setitem__(name.split(".")[0], strs(t.to_dict("records")).fillna("") if len(t) else t)
    fn = ast.get_source_segment(src, next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "build")).replace(a, "")
    a2 = "X, Y = pd.DataFrame(r34), pd.DataFrame(r33)"; assert fn.count(a2) == 1          # 二つの山・底の行が 1 つも無い時も列名を持たせる
    D3.K34COLS = list(rd("step_dn3_k34.csv.gz").columns)
    fn = fn.replace(a2, "X, Y = pd.DataFrame(r34) if r34 else pd.DataFrame(columns=K34COLS), pd.DataFrame(r33)")
    exec(fn, D3.__dict__); D3.build()
    X.update(kept)


# ---------------- 書く・比べる ----------------
def plan_need():
    P = pd.read_csv(TAB / "step_ck_plan3.csv", comment="#", dtype=str, keep_default_na=False)
    alias = {r.項目: r.元の表 for r in P[P.種類 == "別名"].itertuples()}
    need = {}
    for r in P[(P.形 == "e2") & (P.種類 != "行")].itertuples():
        for t, c in ((r.元の表, r.列), (r.上書きの表, r.上書きの列), (r.理由の表, r.理由の列), (r.内訳の表, r.内訳の列)):
            for tt in alias.get(t, t).split("+"):
                if tt and not tt.startswith("@") and tt != "step_ck_stage2": need.setdefault(tt, set()).update(["numbers"] if tt == "step_ck_reasons" else [x for x in c.split("+") if x])
    for t, c in (("step_dn3_k34", "K34_mid15"), ("step_dn3_k33", "K33_all"), ("step_dn3_axes", "axis_n+K29+K30+item_n")): need.setdefault(t, set()).update(c.split("+"))
    return need


def compare(X, ids):
    """元の表と、両方にある列を全部比べる。-> [(表, 列, id, 元, 今)], {表: 比べた列数}"""
    diff, n = [], {}
    for t, x in X.items():
        f = TAB / f"{t}.csv.gz"
        o = pd.read_csv(f, comment="#", dtype=str, keep_default_na=False)
        if t == "step_ck_reasons":
            o = o.set_index(["id", "item"]).numbers; now = x.set_index(["id", "item"]).numbers
            used = [k for k in now.index if k[0] in ids and k in o.index]
            n[t] = len(used); diff += [(t, k[1], k[0], o[k], now[k]) for k in used if o[k] != now[k]]
            continue
        if t in ("step_cz_k23",):
            a = rd("step_cz_k23_add.csv.gz"); o = pd.concat([o, a[~a.id.isin(o.id)]])
        o = o.set_index("id"); now = x.set_index("id"); cols = [c for c in now.columns if c in o.columns]
        n[t] = len(cols)
        for i in ids:
            if i in now.index and i in o.index:
                diff += [(t, c, i, o.at[i, c], now.at[i, c]) for c in cols if o.at[i, c] != now.at[i, c]]
            elif (i in now.index) != (i in o.index) and t not in ("step_dn3_k34", "step_dq2_k20", "step_cz_k13"): diff.append((t, "(行)", i, str(i in o.index), str(i in now.index)))
    return diff, n


def write():
    X = tables(); save("tables", X)
    R = rows(); check = [i for i in R.id if i not in NEW]; need = plan_need(); used = lambda t, c: t in need and (c in need[t] or t == "step_ck_reasons")
    diff, n = compare(X, check)
    D = pd.DataFrame(diff, columns=["表", "列", "id", "元", "今"]); D.to_csv(WD / "diff30.csv", index=False)
    u = D[[used(r.表, r.列) for r in D.itertuples()]] if len(D) else D
    if len(D): u = D[[(r.表 == "step_ck_reasons" and r.列 in {i for i in X["step_ck_items"].columns}) or used(r.表, r.列) for r in D.itertuples()]]
    print("30 行の違い 全部の列", len(D), D.groupby(["表", "列"]).size().to_dict() if len(D) else "")
    print("30 行の違い 使う列", len(u), u.groupby(["表", "列"]).size().to_dict() if len(u) else "")
    missing = [(t, c) for t, cs in need.items() for c in sorted(cs) if t != "step_ck_reasons" and (t not in X or c not in X[t].columns)]
    print("作れていない(使う列)", missing)
    return X, D, u, missing


def cutcmp():
    """後を消して作った 4 行と、そのまま作った 4 行を、全部の表・全部の列で比べる。"""
    full = pickle.loads((SCR / "full" / "tables.pkl").read_bytes()); bad = []; n = 0
    for i in NEW:
        cut = pickle.loads((SCR / f"cut_{i}" / "tables.pkl").read_bytes())
        for t, x in full.items():
            keys = ["id", "item"] if t == "step_ck_reasons" else ["id"]
            a = x[x.id == i]; b = cut[t][cut[t].id == i] if "id" in cut[t] else cut[t]
            if len(a) != len(b): bad.append((i, t, "行の数", len(a), len(b))); continue
            if not len(a): continue
            a, b = a.set_index(keys).sort_index(), b.set_index(keys).sort_index()
            for c in sorted(set(a.columns) | set(b.columns)):
                n += len(a)
                if c not in a or c not in b or list(a[c]) != list(b[c]): bad.append((i, t, c, list(a.get(c, []))[:2], list(b.get(c, []))[:2]))
    print("後の足を消した 4 行: 比べた値", n, "違い", len(bad)); [print(x) for x in bad[:40]]


def output():
    X, D, u, missing = write(); long = []; alias = {"step_cz_k13": False}
    for t, x in X.items():
        z = x[x.id.isin(NEW)]
        if not len(z): continue
        head = "# 実験。観測専用 / 売買未使用。手順DW6(add4)。dw6 で増えた 4 行だけ。列名は元の表と同じ。作り方 code/step_dw6_add4.py。勝ち負けは読んでいない。\n"
        (TAB / f"step_dw6_add4__{t}.csv").write_text(head + z.to_csv(index=False))
        for r in z.to_dict("records"):
            for c, v in r.items():
                if c == "id" or c == "item": continue
                long.append(dict(元の表の名前=t, 列=c, id=r["id"], item=r.get("item", ""), 値=v))
    for i in NEW:
        q = rd("step_dw6_k03.csv.gz").set_index("id")
        long += [dict(元の表の名前="step_dw6_k03", 列=c, id=i, 値=v) for c, v in q.loc[i].items()] if i in q.index else []
    pd.DataFrame(long).to_csv(TAB / "step_dw6_add4.csv", index=False)
    print("書いた", len(long), "表", sorted(X))


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1] == "prep": prep()
    elif sys.argv[1] == "stage": globals()["st_" + sys.argv[2]]()
    elif sys.argv[1] == "write": write()
    elif sys.argv[1] == "cutcmp": cutcmp()
    else: output()
    print(sys.argv[1:], CUT, f"{time.time() - t0:.0f}秒", flush=True)
