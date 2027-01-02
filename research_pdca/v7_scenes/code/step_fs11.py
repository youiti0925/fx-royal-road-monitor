"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS11: TWO_RULES_DECISIONS_BY_DESIGNER.csv の担当 BB の 7 件(番号 10〜16)。
10 首の型の抜けも 5分足の終値と 5分ATR。11 逆の型にも味方と同じ形の決まり。12 交わって終わった三角は K38・K39 でも使わない。
13 型があって K38 が × なら K39 も ×。14 首の崩れは終値が 1pip より外(読みは元から 1pip。変えない)。15 K25 の抜けは K28 と同じ。16 K25 の三角は上の足の収束の中も見る。
前の表は変えない。入る時刻までの足だけ。勝ち負けは読まない。  python -B step_fs11.py run(途中から続き) | table | pics"""
import collections
import hashlib
import gzip
import importlib.util
import pickle
import re
import sys
import time
import step_fs4 as S4
import step_fs5 as S5
import step_fs2 as S2
C, F7, np, pd, read = S4.C, S4.F7, S4.np, S4.pd, S4.read
OK, NG, NA, WAIT, CLEAR, CAND, hm = S4.OK, S4.NG, S4.NA, S4.WAIT, S4.CLEAR, S4.CAND, S4.hm
WD = C.WORK.parent / "fs11b"
MODS = list({id(m): m for m in (F7.DT, F7.D3.DT, S2.D3.DT, S4.DT)}.values())
ORIG = [m.judge for m in MODS]
LOG = []                                                                    # 首の抜けの読み(別の書き方で照らすため)


# ---------------- 決め 38: 抜けは「今の抜けの始まり」から数える(K25・K33・逆の型。決め 7 と同じ帯) ----------------
BARS, ATF = {}, [None]                                                       # 帯の ATR の足。首の型は型の足(5分足の終値で読んでも)


def band(atf, T):
    z = BARS[atf]; return max(0.25 * float(z["w"][int((z["end"] <= T).sum()) - 1]), 0.01)


def z0(d, T, tf, ln, born):
    """帯より深く反対側で閉じた最後の足の次。下限は線の後ろの点の足から(首の型は前からの始まりがそれより前ならそちら)。"""
    old = d.n_at("M5", d.end[tf][born - 1]) if born - 1 < len(d.end[tf]) else len(d.end["M5"])    # 足を切ると、まだ無い足の番号になる
    return min(old, int(np.searchsorted(d.end["M5"], d.end[tf][max(int(ln[2]) - 1, 0)], "right")))


def start38(d, T, tf, ln, sg, born):
    lo = z0(d, T, tf, ln, born); k = d.n_at("M5", T); c = d.arr["M5"][3]; w = band(ATF[0] or tf, T)
    while k - 1 >= lo and not sg * (float(c[k - 1]) - float(read.v6h.at(ln, d.n_at(tf, read.prev5(d, k - 1))))) < -w - read.EPS: k -= 1
    return k


def install():
    import gc
    import inspect
    import types
    if BARS: return
    q = WD / "bars.pkl"
    if not q.exists():
        CK = C.load("fs11ck", "step_cc_k24.py"); b = CK.bars(CK.V.minutes()); WD.mkdir(parents=True, exist_ok=True)
        q.write_bytes(pickle.dumps({tf: dict(end=b[tf]["end"], w=b[tf]["w"]) for tf in ("M5", "M15", "H1")}))
    BARS.update(pickle.loads(q.read_bytes()))
    old = 'z0 = d.n_at("M5", d.end[tf][born - 1])'
    for m in [m for m in gc.get_objects() if isinstance(m, types.ModuleType) and str(getattr(m, "__file__", "")).endswith("v7_reading/code/read.py")]:
        src = inspect.getsource(m.state_of); assert src.count(old) == 1
        m.__dict__["start38"] = start38; exec(src.replace(old, "z0 = start38(d, T, tf, ln, sg, born)"), m.__dict__)


def patch(on):
    for m, f in zip(MODS, ORIG):
        def m5(d, T, tf, q, top, ptf, f=f):
            ATF[0] = tf
            try: o = f(d, T, tf, q, top, "M5")
            finally: ATF[0] = None
            LOG.append((str(T)[:16], tf, float(q["neck_px"]), str(q["b_t"])[:16], bool(top), o["ans"])); return o
        m.judge = m5 if on else f


def brute(d, T, level, sg, start, atf):
    """state_of を使わない別の書き方。5分足の終値と 5分ATR。-> ok(確かめ済み)/cand/fail/none"""
    c = d.arr["M5"][3]; atr = d.X["atr"]["M5"]; br = read.BREAK_ATR; eps = read.EPS; st = "none"
    deep = band(atf, T)
    for i in range(start, d.n_at("M5", T)):
        w = sg * (c[i] - level(i))
        if w < -deep - eps: st = "none"; continue                           # 帯より深く戻った: そこから数え直し
        if st == "ok":
            if w <= -br * atr[i] + eps: st = "fail"
        elif st in ("out", "reach"):
            if w <= 0: st = "fail"
            elif st == "reach" and sg * (c[i] - c[i - 1]) > eps: st = "ok"
            else: st = "reach" if w >= br * atr[i] - eps else "out"
        elif w > 0: st = "reach" if w >= br * atr[i] - eps else "out"
    return dict(out="cand", reach="cand").get(st, st)


# ---------------- 型(K33・K34・K38・K39) ----------------
def answers(d, r, c, old, cur):
    """FS4 → FS5(K34 の実体)→ FS6(形が × なら K33 も ×)をこの順に当てる。"""
    o = S4.one(d, r, c, old, cur); e = S5.extra(d, r, c, old, o) if o["new"]["K33"] == OK or o["name"] in S2.DOUBLE else dict(k34=None, px=None)
    if e["k34"] is not None:
        diff, depth, inner = e["k34"]; a = diff <= .5 + 1e-9; b = depth >= 1.5 - 1e-9; k = inner is not None and inner >= .5
        o["new"]["K34"] = OK if a and b and k else NG  # K34
        head = o["why"]["K34"].split("。", 1)[0]
        o["why"]["K34"] = f"{head}。高さの差 {diff:.2f}ATR(0.5以内={'○' if a else '×'})・間の深さ {depth:.2f}ATR(1.5以上={'○' if b else '×'})・間の足の実体が首の内側へ {'—' if inner is None else f'{inner:.2f}'}ATR(0.5以上={'○' if k else '×'})"
    if o["new"]["K38"] == NG and "形の決まり" in o["why"]["K38"]:
        o["new"]["K33"] = NG; o["why"]["K33"] = o["why"]["K38"].replace("形の決まり", "形がはっきりしない")
    o["px"] = e["px"] if o["new"]["K33"] == OK else None
    return o


def without_line(d, r, c):
    """交わって終わった三角を除いた時の型。入る向き(K33○が先、次に新しい順)→ 逆向き。無ければ None。"""
    i = r["id"]; T, s = C.when(r); tf = c["TF"][i]; tf = tf if tf in ("M5", "M15") else "M15"; tf3 = c["D33"].足.get(i, tf)
    for side in (s, -s):
        cand = [t for t in (S2.neck_type(d, r, tf, side), S2.tri_type(d, r, tf3, side)) if t and t["pts"]]
        if cand:
            cand.sort(key=lambda t: (S4.state3(d, r, t)[0] == OK, t["last"]), reverse=True); return cand[0]
    return None


def new_types(d, r, c, old, cur):
    o = answers(d, r, c, old, cur); hit = []; obj = None; found = False
    if re.search("交わった|三角が終わった", o["why"]["K33"]):
        t = without_line(d, r, c); real = S4.pick
        S4.pick = lambda *_a: (t, "終わった三角を除く")
        try: o = answers(d, r, c, old, cur)
        finally: S4.pick = real
        obj, found = t, True; hit.append("12")
    if o["t"] and o["new"]["K38"] == NG and o["new"]["K39"] != NG:
        o["new"]["K39"] = NG; o["why"]["K39"] = o["why"]["K39"].split("。", 1)[0] + "。K38=× なので ×(型はあるが形の決まりに合わない)"; hit.append("13")  # K39
    o["hit"] = hit; o["obj"] = obj if found else S4.pick(d, r, c, old)[0]
    return o


# ---------------- 逆の型 ----------------
def reverse(d, r, c, tf, tf3, shape):
    T, s = C.when(r); q = F7.read_side(d, r, -s, tf, tf3); cut = False
    if shape and q["線"]["ans"] != NG:
        t = S2.line_type(d, r, c)
        if t:
            a, w = S2.shape(d, dict(r, 向き="買い" if s < 0 else "売り"), t)
            if a == NG:
                q["線"] = dict(q["線"], ans=NG, note="形の決まりに合わない: " + w); cut = True
                v = [x["ans"] for k, x in q.items() if k in ("首", "三つ", "線")]; q["ans"] = OK if OK in v else WAIT if WAIT in v else NG
    return F7.row(r["id"], q), cut


# ---------------- K25 ----------------
def conf(xd, T, tf, ln, s):
    e = read.state_of(xd, T, tf, ln, s, int(ln[2]) + read.WING[tf] + 1)
    got = "ok" if e["state"] in CLEAR else "cand" if e["state"] in CAND else "none"
    lo = min(int(np.searchsorted(xd.end["M5"], xd.end[tf][max(int(ln[2]) - 1, 0)], "right")), xd.n_at("M5", xd.end[tf][int(ln[2]) + read.WING[tf]]) if int(ln[2]) + read.WING[tf] < len(xd.end[tf]) else len(xd.end["M5"]))
    b = brute(xd, T, lambda i: float(read.v6h.at(ln, xd.n_at(tf, read.prev5(xd, i)))), s, lo, tf)
    LOG.append(("K25", got != "ok", b != "ok"))
    return got, e


def conv(d, d2, X, T, tf, sg, price, new):  # K25
    """1 つの足の収束。-> (状態, 名前)。new=True は抜けを確かめ済みだけにする。"""
    xd = d2 if tf == "H1" else d; q = read.pattern(xd, T, tf)
    if q["name"] not in X["CONV"]: return "収束なし", q["name"]
    n = xd.n_at(tf, T); U, D = q["U"], q["Dn"]; u, l = float(read.v6h.at(U, n)), float(read.v6h.at(D, n))
    if not u - l > 0: return "収束なし", q["name"]
    side = 1 if price > u else -1 if price < l else 0
    if not side: return "間", q["name"]
    if new and conf(xd, T, tf, U if side > 0 else D, side)[0] != "ok": return "確かめ前", q["name"]
    return ("同じ向きへ抜けた" if side == sg else "逆へ抜けた"), q["name"]


ORDER = ("間", "逆へ抜けた", "確かめ前", "同じ向きへ抜けた", "収束なし")
ANS = {"間": NG, "逆へ抜けた": NG, "確かめ前": WAIT, "同じ向きへ抜けた": OK, "収束なし": OK}


def line_path(d, d2, X, T, feet, sg, price, new):
    got = [(conv(d, d2, X, T, tf, sg, price, new), tf) for tf in feet]
    if not got: return None
    (st, name), tf = min(got, key=lambda g: ORDER.index(g[0][0]))
    return st, tf, name


def fix_lines(d, X, i):
    """K25_fix が使った 2 本(step_cx2b と同じ取り方)。-> (足, 上, 下, 出どころ)"""
    x = X["cy"].loc[i]; hit = [] if x["形"] == "c" else X["tri"].get(i, "").split()
    if x["形"] == "c" or hit:
        q = X["bl"].loc[hit[0] if hit else i]; tf = q.tf; end = d.end[tf]
        def line(tag):
            ia, ib = (int(np.searchsorted(end, np.datetime64(q[f"{tag}_{e}_t"], "ns"))) for e in "ab")
            a, b = float(q[f"{tag}_a_px"]), float(q[f"{tag}_b_px"]); return (ia, a, ib, (b - a) / (ib - ia))
        return tf, line("upper"), line("lower"), "三角"
    T = np.datetime64(X["it"].at[i, "time_utc"], "ns"); tf = X["it"].at[i, "tf"]; kind = X["kinds"][i]
    pq = read.pattern(d, T, tf); L = dict(upper=[], lower=[]) if kind.startswith("型の2本") else read.slants(d, T, tf)
    read.add_pattern_lines(d, T, tf, L, pq)
    return tf, L["upper"][0]["ln"], L["lower"][0]["ln"], "線"


def fix_path(d, X, r, tf, U, D, old):
    """-> (答え, 文)。old=前の K25_fix(○か×)。"""
    T, s = C.when(r); end = d.end[tf]; ne = d.n_at(tf, T); width = lambda n: float(read.v6h.at(U, n) - read.v6h.at(D, n))
    ok, cand = {}, []
    for tag, ln, sg in (("上", U, 1), ("下", D, -1)):
        got, e = conf(d, T, tf, ln, sg)
        if got == "none": continue
        n = d.n_at(tf, np.datetime64(e["brk_t"], "ns") - np.timedelta64(5, "m"))
        if got == "ok": ok[tag] = (e["brk_t"], n)
        elif width(n) > 0: cand.append(tag)
    valid = {k: v for k, v in ok.items() if width(v[1]) > 0}
    mine, other = ("上", "下") if s > 0 else ("下", "上")
    E = float(r["入る値段"]); out = E > read.v6h.at(U, ne) or E < read.v6h.at(D, ne)
    if mine in valid: return OK, f"入る向きの線を確かめ済みで抜けた({hm(valid[mine][0])})"
    if other in valid: return NG, f"逆の線を確かめ済みで抜けた({hm(valid[other][0])})"
    if cand or (out and width(ne) > 0): return WAIT, "抜けの確かめ前(確かめの足が無い・値段が外にあるだけ)" if cand else "値段が線の外にあるだけで、確かめ済みの抜けが無い"
    if ok: return NA, "抜ける前に 2 本が交わった"
    return (NG, "2 本の線の間にいる(抜けていない)") if width(ne) > 0 else (NA, "抜けないまま 2 本が交わった")


def k25(d, d2, X, r):
    """-> dict(new, why, hit, 前の部品の再現)"""
    i = r["id"]; T, s = C.when(r); price = float(r["入る値段"]); a = X["fa2"].at[i, "K25_main"]; parts, why, hit, bad = [], [], [], []
    cx = X["CX"].get(i, {}); old_fix = cx.get("K25_fix", "")
    tf_tri = None
    if r["形"] != "c_cf" and old_fix in (OK, NG) and i in X["cy"].index:
        tf, U, D, src = fix_lines(d, X, i); v, w = fix_path(d, X, r, tf, U, D, old_fix)
        if src == "三角": tf_tri = tf
        parts.append(v); why.append(f"抜け(2本の線 {tf}足)={v}: {w}")
        if v != old_fix: hit.append("15")
    elif old_fix in (OK, NG) and r["形"] != "c_cf":
        parts.append(old_fix); why.append(f"抜け(2本の線)={old_fix}(前のまま。線が引き直せない行)")
    if i in X["DN"]:                                                        # 線の場面: 場の足と上の足
        tf = X["tf"][i]; feet = (tf, X["UPPER"][tf])
        st0 = line_path(d, d2, X, T, feet, s, price, False); st1 = line_path(d, d2, X, T, feet, s, price, True)
        if ANS[st0[0]] != X["DN"][i]["K25_line"] and not (st0[0] == "確かめ前"): bad.append((X["DN"][i]["K25_line"], st0[0]))
        parts.append(ANS[st1[0]]); why.append(f"収束の線={ANS[st1[0]]}(足={st1[1]}、形={st1[2]}、状態={st1[0]})")
        if st1[0] != st0[0]: hit.append("15")
    else:                                                                   # 三角の場面: 上の足の収束
        if tf_tri is None:
            j = i[:-3] if r["形"] == "c_cf" else i
            j = (X["tri"].get(j, "").split() or [j])[0]
            tf_tri = X["bl"].tf.get(j, "")
        if tf_tri in X["UPPER"]:
            st1 = line_path(d, d2, X, T, (X["UPPER"][tf_tri],), s, price, True)
            parts.append(ANS[st1[0]]); why.append(f"上の足の収束={ANS[st1[0]]}(足={st1[1]}、形={st1[2]}、状態={st1[0]})")
            if ANS[st1[0]] != OK: hit.append("16")
    if r["形"] == "c_cf": parts.insert(0, a); why.insert(0, f"三角の抜け={a}(前のまま)")
    new = NG if NG in parts else WAIT if WAIT in parts else OK if OK in parts else NA
    if not parts: new = a
    if new == a: hit = []
    elif not hit: hit = ["15"]
    return dict(new=new, why=" / ".join(why) or "三角の表のまま", hit=hit, bad=bad, n=len(parts))


def context():
    c, old, Y = S4.inputs(); d = c["d"]
    atr = dict(d.X["atr"])
    for tf in ("H4", "H1"): atr[tf] = np.r_[np.full(d.off.get(tf, 0), np.nan), atr[tf]]
    d2 = read.D(d.arr, d.end, atr); d2.off = {"H4": 0, "H1": 0}
    K = C.load("fs11fa2", "step_fa2_k25.py"); CX, DN, _stale = K.sources()
    rd = lambda n: C.tab(n).set_index("id")
    it = pd.concat([pd.read_csv(C.TAB / f"items45_{p}.csv.gz", comment="#", dtype=str, keep_default_na=False) for p in ("halfyear", "2y_extra")]).set_index("id")
    DNm = C.load("fs11dn", "step_dn_cols.py")
    X = dict(CX=CX, DN=DN, fa2=rd("step_fa2_cols"), cy=rd("step_cy_trades"), tri=rd("step_bm2_derived").tri_ids.to_dict(), bl=rd("step_bl_tri"), it=it, kinds=rd("step_bi2_table").k38_lines,
             tf=it.tf.to_dict(), UPPER=DNm.UPPER_TF, CONV=DNm.CONV)
    install()
    return c, old, Y, d, d2, X


def load_run():
    done = {}
    for q in sorted(WD.glob("run*.pkl")):
        try: done.update(pickle.loads(q.read_bytes()))
        except Exception: pass                                              # 書いている途中
    return done


def run(budget=int(sys.argv[2]) if len(sys.argv) > 2 else 40):
    c, old, Y, d, d2, X = context(); t0 = time.time(); k, n = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 1)
    p = WD / f"run_{k}of{n}.pkl"; done = load_run()
    mine = pickle.loads(p.read_bytes()) if p.exists() else {}; T3 = C.tab("step_dn3_k33").set_index("id").足.to_dict()
    print("setup", f"{time.time() - t0:.0f}秒", flush=True); last = time.time()
    for j, r in enumerate(c["M"].to_dict("records")):
        i = r["id"]
        if i in done or j % n != k: continue
        if time.time() - last > 30: WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(mine)); print(len(mine), flush=True); last = time.time()
        cur = dict({k: Y.at[i, f"{k}_main"] for k in S2.ITEMS}, K34理由=Y.at[i, "K34_理由"]); tf = c["TF"][i]; tf3 = T3.get(i, tf)
        rev0 = rev1 = base = None
        LOG.clear(); patch(True); new = new_types(d, r, c, old[i], cur); rev2, cut = reverse(d, r, c, tf, tf3, True); patch(False)
        necks = []
        for e in [x for x in LOG if x[0] != "K25"]:
            Ts, ptf, neck, b_t, top, ans = e; T = np.datetime64(Ts, "ns"); b = int(np.searchsorted(d.end[ptf], np.datetime64(b_t, "ns")))
            v = brute(d, T, lambda _i: neck, -1 if top else 1, d.n_at("M5", d.end[ptf][b]) - 1, ptf)
            necks.append((v == "ok") != (ans == OK))
        LOG.clear(); q = k25(d, d2, X, r); lines = [x for x in LOG if x[0] == "K25"]; LOG.clear()
        obj = new["obj"]; patch(True); st = S4.state3(d, r, obj)[1] if obj else ""; patch(False); LOG.clear()
        keep = lambda o: dict(new=o["new"], why=o["why"], name=o["name"], kind=o["kind"], px=o["px"], hit=o.get("hit", []), st=st, side=obj["side"] if obj else None, broke=bool(obj and obj["broke"]))
        done[i] = mine[i] = dict(base=base, new=keep(new), rev=(rev0, rev1, rev2, cut), k25=q, neckn=len(necks), neckbad=sum(necks), ln=len(lines), lnbad=sum(a != b for _k, a, b in lines))
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(mine)); print(len(load_run()), "/", len(c["M"]), f"{time.time() - t0:.0f}秒", flush=True)


# ---------------- 表 ----------------
USED = [("step_dw7_main", ["形", "組_合わせ", "向き", "入る時刻_utc", "入る値段", "損切り", "利確"]), ("step_fa2_cols", ["K25_main"]),
        ("step_fs9_cols", ["K33_main", "K34_main", "K38_main", "K39_main"]), ("step_fs3_cols", ["K33_main", "K34_main", "K38_main", "K39_main", "K34_理由"]),
        ("step_cx2b_cols", ["K25_fix"]), ("step_dn_cols", ["K25_line", "K25_line_state"]), ("step_cy_trades", ["形", "K25"]), ("step_bm2_derived", ["tri_ids"]),
        ("step_bl_tri", ["tf", "upper_a_t", "upper_a_px", "upper_b_t", "upper_b_px", "lower_a_t", "lower_a_px", "lower_b_t", "lower_b_px"]),
        ("step_bi2_table", ["k38_lines"]), ("step_dn3_k33", ["足"]), ("step_fs8_names", ["型を見る項目", "前の名前", "新しい名前"]), ("step_fs9_scene_names", ["新しい名前"]),
        ("step_fb7_gyaku", ["K33_逆向きの型の抜け"])]
AXN = ("軸_型の値段", "軸_型_距離pips", "軸_型の近さ")


def table():
    import step_fb_b as B
    import step_fs9_read as NR
    done = load_run(); M = C.tab("step_dw7_main"); F9 = C.tab("step_fs9_cols").set_index("id"); before = pickle.loads((WD / "before.pkl").read_bytes())
    fb7 = C.tab("step_fb7_gyaku").set_index("id"); way = M.set_index("id").向き
    atr = pd.read_csv(C.WORK.parent / "fl_before_fs5.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id").軸_ATRpips
    price = M.set_index("id").入る値段.astype(float)
    assert len(done) == len(M), ("まだ全部できていない", len(done), len(M))
    V1 = C.tab("step_fs11_cols_v1").set_index("id").to_dict()
    out, odd, renamed_missing = [], [], []
    for r in M.to_dict("records"):
        i = r["id"]; x = done[i]; o = x["new"]; q = x["k25"]
        row = dict(id=i, 形=r["形"], 組_合わせ=r["組_合わせ"])
        name = o["name"].split("(")[0] if o["name"] else ""; new_name = NR.seen(i, name) if name else ""
        linetype = bool(re.search("三角|ウェッジ|フラッグ", name))
        texts = {k: (o["why"][k].replace(name, new_name) if name and new_name != name else o["why"][k]) for k in o["why"]}
        hit = {k: [] for k in ("K25", "K33", "K34", "K38", "K39", "逆の型")}
        ans = dict(o["new"]); ans["K25"] = q["new"]
        prev = {k: before[k][i] for k in hit}
        if ans["K25"] != prev["K25"]: hit["K25"] = q["hit"] or ["?"]
        for k in ("K33", "K34", "K38", "K39"):
            if ans[k] == prev[k]: continue
            if "12" in o["hit"]: hit[k] = ["12"]
            elif k == "K39" and "13" in o["hit"]: hit[k] = ["13"]
            elif k == "K33" and name and not linetype: hit[k] = ["14" if "崩れ" in o["why"]["K33"] else "10"]
            else: hit[k] = ["?"]; odd.append((i, k, prev[k], ans[k], o["why"][k]))
        for k in ("K25", "K33", "K34", "K38", "K39"):
            if ans[k] != V1[f"{k}_main"][i] and ans[k] != prev[k]: hit[k] = [h for h in hit[k] if h != "?"] + ["38"]; odd[:] = [o_ for o_ in odd if o_[:2] != (i, k)]
        # 逆の型
        rv = x["rev"][2]; ans["逆の型"] = rv["K33_逆向きの型の抜け"]
        if ans["逆の型"] != prev["逆の型"]:
            hit["逆の型"] = (["11"] if x["rev"][3] else []) + (["10"] if ans["逆の型"] != fb7.K33_逆向きの型の抜け[i] and not x["rev"][3] else [])
            if not hit["逆の型"]: hit["逆の型"] = ["FB7の表へ"]
        if ans["逆の型"] != V1["逆の型_main"][i] and ans["逆の型"] != prev["逆の型"]: hit["逆の型"] = [h for h in hit["逆の型"] if h != "FB7の表へ"] + ["38"]
        rname = str(rv.get("K33_逆向きの型の名前", rv.get("型の名前", ""))); 
        rwhy = str(rv["K33_逆向きの型の理由"])
        texts_k = dict(texts, K25=q["why"])
        for k in ("K25", "K33", "K34", "K38", "K39"):
            row.update({f"{k}_main": ans[k], f"{k}_前": prev[k], f"{k}_理由": texts_k[k], f"{k}_決め": " ".join(hit[k])})
        row.update({"逆の型_main": ans["逆の型"], "逆の型_前": prev["逆の型"], "逆の型_理由": rwhy, "逆の型_決め": " ".join(hit["逆の型"])})
        m_ = re.search(r"状態=([^、)]+)", q["why"]); row["K25_内訳"] = row["K25_state"] = m_[1] if m_ else ""   # 理由の文の状態と同じ物
        d_ = "買い" if new_name in B.UP else "売り" if new_name in B.DOWN else ""
        w = way[i]
        row["K38_name"] = new_name
        row["K38_side"] = "型なし" if not name else "どちらへも抜ける型" if linetype else "崩れた" if "崩れた" in texts["K38"] else "同じ" if d_ == w else "逆"
        row["K38_kind"] = "型なし" if not name else "首の型" if not linetype else "線の型" if r["形"] == "e2" else "三角の行"
        row["K38_型の向き"] = "型が無い" if not new_name else "なし" if new_name == "対称三角" else d_ or f"向きを決めていない型({new_name})"
        row["K38_入る向きと型の向きが同じ"] = ("○" if d_ == w else "×") if d_ else "向き無し" if new_name == "対称三角" else "型が無い" if not new_name else ""
        row["K38_dir"] = ("○" if d_ == w else "×") if d_ else "対象外"
        st = o["st"]
        row["K33_main_状態"] = "型なし" if not name else state_word(st) or ("入る向きの型が無い" if "逆の型" in st else "崩れた型" if "崩れた" in st else "三角が終わった後" if "終わった" in st else "抜けていない" if "抜けないまま" in st else "")
        if o["px"] is not None:
            px = o["px"][0]; dist = abs(px - price[i]) * 100; a = float(atr[i])
            row.update(型の線までATR=f"{dist / a:.2f}", 軸_型の値段=f"{px:.3f}", **{"軸_型_距離pips": f"{dist:.1f}"}, 軸_型の近さ=OK if dist <= a + 1e-9 else NG)
        else: row.update(型の線までATR="", **{k: NA for k in AXN})
        rb = rname.split("(")[0]; rn = NR.seen(i, rb) if rb else ""
        row["逆の型_名前"] = rn; row["逆の型_向き"] = "買い" if rn in B.UP else "売り" if rn in B.DOWN else ""
        if linetype and new_name == name and "12" in o["hit"]: renamed_missing.append(i)
        out.append(row)
    Z = pd.DataFrame(out)
    head = "# 実験。観測専用 / 売買未使用。手順FS11(code/step_fs11.py)。TWO_RULES_DECISIONS の担当 BB の 7 件。_前=つなぎの今の答え、_決め=変わった決めの番号。勝ち負けは読んでいない。\n"
    import step_marks
    (C.TAB / "step_fs11_cols.csv.gz").write_bytes(gzip.compress((step_marks.write_head(C.TAB, USED) + "\n" + head + Z.to_csv(index=False)).encode(), mtime=0))
    main = Z.組_合わせ == "主"
    for k in ("K25", "K33", "K34", "K38", "K39", "逆の型"):
        ch = Z[f"{k}_main"] != Z[f"{k}_前"]
        print(k, "変わった", int(ch.sum()), "主", int((ch & main).sum()), collections.Counter(zip(Z[ch][f"{k}_前"], Z[ch][f"{k}_main"])).most_common(), collections.Counter(Z[ch][f"{k}_決め"]))
    for c in ("K38_name", "K38_型の向き", "K38_入る向きと型の向きが同じ", "K38_dir", *AXN):
        v = Z.set_index("id")[c]; print(c, "fs9 と違う", int((v != F9[c].reindex(v.index)).sum()))
    for c in ("K33", "K34", "K38", "K39"): print(c, "今のつなぎとfs9の違い", sum(before[c][i] != F9[f"{c}_main"][i] for i in F9.index))
    print("説明のつかない違い", len(odd), odd[:6]); print("首の抜けの別の書き方の違い", sum(v["neckbad"] for v in done.values()), "/", sum(v["neckn"] for v in done.values()),
          "K25の確かめの違い", sum(v["lnbad"] for v in done.values()), "/", sum(v["ln"] for v in done.values()), "K25前の部品の再現の違い", sum(bool(v["k25"]["bad"]) for v in done.values()), "12の名前未確認", renamed_missing)



# ---------------- 絵 ----------------
def pics():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    root = C.HERE.parents[1]
    sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    c, old, Y, d, d2, X = context(); G = c["G"]
    Z = C.tab("step_fs11_cols"); Z = Z[Z.組_合わせ == "主"]; rng = np.random.RandomState(1101)
    one = [i for i in rng.permutation(Z[(Z.K33_決め == "10") & (Z.K33_main != Z.K33_前)].id)][:2]
    six = [i for i in rng.permutation(Z[(Z.K25_main == WAIT) & (Z.K25_前 == OK) & (Z.K25_決め == "15") & Z.K25_理由.str.contains("収束の線=まだ")].id)][:2]
    word = {OK: "抜けを確かめた", NG: "使えない", WAIT: "まだ"}
    fig = plt.figure(figsize=(14, 16), dpi=80)
    for k, i in enumerate(list(one) + list(six)):
        r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[x]) for x in ("入る値段", "損切り", "利確")); z = Z.set_index("id").loc[i]
        n = d.n_at("M5", T); lo = max(0, n - 110); bottom = .745 - .243 * k
        ax = fig.add_axes([.05, bottom, .82, .16]); op, h, l, cl = (v[lo:n] for v in d.arr["M5"]); ends = d.end["M5"][lo:n]; N = n - lo; assert ends[-1] <= T
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, cl)):
            col = "#e0524a" if cc >= oo else "#3b6fd1"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        ys = list(l) + list(h) + [E]
        if k < 2:
            patch(True); t = new_types(d, r, c, old[i], dict({kk: Y.at[i, f"{kk}_main"] for kk in S2.ITEMS}, K34理由=Y.at[i, "K34_理由"]))["obj"]; patch(False); LOG.clear()
            if t["kind"] == "三つ": v = t["te"]["neck_px"]
            elif t.get("scene"): v = float(t["scene"]["neck"]) if "neck" in t["scene"] else S4.state3(d, r, t)[2][2]
            else: v = S4.state3(d, r, t)[2][2]
            ax.axhline(v, color="#7b2fbf", lw=1.4); ax.text(0, v, f"首の線 {v:.3f}", color="#7b2fbf", fontsize=10, va="bottom"); ys.append(v)
            title = f"{k + 1}) 首の線の抜けを 5 分足で見ると: 前は「{word[z.K33_前]}」→ 今は「{word[z.K33_main]}」"
        else:
            tf = X["tf"][i]; feet = (tf, X["UPPER"][tf]); st = line_path(d, d2, X, T, feet, s, E, True); xd = d2 if st[1] == "H1" else d
            q = read.pattern(xd, T, st[1])
            for ln in (q["U"], q["Dn"]):
                y = np.array([float(read.v6h.at(ln, xd.n_at(st[1], read.prev5(xd, a)))) if xd.n_at(st[1], read.prev5(xd, a)) >= int(ln[0]) else np.nan for a in range(lo, n)])
                ax.plot(range(N), y, color="#b26b00", lw=1.3)
                if np.isfinite(y[-1]): ys.append(y[-1]); ax.text(N - 1, y[-1], f"{y[-1]:.3f}", color="#b26b00", fontsize=9, va="bottom", ha="right")
            out_ln = q["U"] if E > float(read.v6h.at(q["U"], xd.n_at(st[1], T))) else q["Dn"]
            born = xd.end[st[1]][int(out_ln[2]) + read.WING[st[1]]]
            at = int(np.searchsorted(ends, born, "right")) - .5
            if at > 0: ax.axvline(at, color="#555", lw=1, ls=":"); ax.text(at - 1, 0.97, "点線の所で外の線が引けた(抜けはここから後で数える)", transform=ax.get_xaxis_transform(), ha="right", va="top", fontsize=9)
            title = f"{k + 1}) 大きい方の足の 2 本の線の外に値段があるが、終わりの値段の確かめがまだ: 前は「抜けている」→ 今は「まだ」"
        pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
        for val, label_, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= val <= y1: ax.axhline(val, color=col, lw=.8, ls="--"); ax.text(N + 2, val, f"{label_} {val:.3f}", color=col, va="bottom", fontsize=9)
            else: ax.text(N + 2, y1 if val > y1 else y0, f"{label_} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=9)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.2 + 3)
        ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
        top = bottom + .16
        fig.text(.01, top + .038, title, fontsize=13)
        fig.text(.01, top + .022, f"{r['向き']}  5 分足  入る時刻 {str(T)[5:16].replace('T', ' ')}UTC(先は描かない)", fontsize=10)
        fig.text(.01, top + .007, gate.headline(s, E, sl, tp), fontsize=10)
    fig.text(.01, .992, "抜けの数え方を直して答えが変わった場面(上 2 つ=首の線、下 2 つ=2 本の線)  実験・観測専用・入ってよいではない", fontsize=12)
    path = root / "docs/research/v7_scenes/step_fs/FS_11.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB", list(one), list(six))


def pics12():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image
    plt.rcParams["font.family"] = ["IPAGothic"]
    root = C.HERE.parents[1]
    sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    c, old, Y, d, d2, X = context(); G = c["G"]; Z = C.tab("step_fs11_cols").set_index("id"); V = C.tab("step_fs11_cols_v1").set_index("id")
    h = lambda q: sorted(q, key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    m = Z.index[Z.組_合わせ == "主"]
    back = h([i for i in m if V.K25_main[i] == WAIT and Z.K25_main[i] == OK])[:2]
    stayc = h([i for i in Z.index if Z.形[i] == "c" and Z.K25_main[i] == WAIT and Z.K25_前[i] == OK])[:1]
    staye = h([i for i in m if Z.形[i] == "e2" and Z.K25_main[i] == WAIT and Z.K25_前[i] == OK and "収束の線=まだ" in Z.K25_理由[i] and "抜け(2本" not in Z.K25_理由[i]])[:1]
    k33 = h([i for i in m if V.K33_main[i] == NG and Z.K33_main[i] == WAIT])[:3 - len(back) - len(stayc)]
    ids = back + stayc + staye + k33; assert len(ids) == 4, ids
    fig = plt.figure(figsize=(14, 16), dpi=80)
    for k, i in enumerate(ids):
        r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[x]) for x in ("入る値段", "損切り", "利確"))
        n = d.n_at("M5", T); lo = max(0, n - 120); bottom = .745 - .243 * k
        lines, neck = [], None                                               # lines = (データ, 足, 線, 向き)
        if i in k33:
            patch(True); o = new_types(d, r, c, old[i], dict({kk: Y.at[i, f"{kk}_main"] for kk in S2.ITEMS}, K34理由=Y.at[i, "K34_理由"])); key = S4.state3(d, r, o["obj"])[2]; patch(False); LOG.clear()
            if key[0] == "線": lines = [(d, key[1], key[2], s)]
            else: neck = float(key[2])
            title = f"{k + 1}) 型の抜け: 前は「抜け失敗で使えない」→ 今は「まだ抜けていない」(深く戻ったので数え直し)"
        elif i in stayc:
            tf, U, D, _src = fix_lines(d, X, i); lines = [(d, tf, U, 1), (d, tf, D, -1)]
            title = f"{k + 1}) 抜けた足の終わりで入る形: 次の足の確かめがまだ → 「まだ」"
        else:
            tf = X["tf"][i]; st = line_path(d, d2, X, T, (tf, X["UPPER"][tf]), s, E, True); xd = d2 if st[1] == "H1" else d
            if i in back: st = line_path(d, d2, X, T, (X["UPPER"][tf],), s, E, True); xd = d2 if st[1] == "H1" else d
            q = read.pattern(xd, T, st[1]); lines = [(xd, st[1], q["U"], 1), (xd, st[1], q["Dn"], -1)]
            title = f"{k + 1}) 2 本の線が引ける前の抜けも数える: 前の版は「まだ」→ 今は「抜けを確かめた」" if i in back else f"{k + 1}) 大きい方の足の 2 本の線の外だが、確かめの足がまだ → 「まだ」"
        ax = fig.add_axes([.05, bottom, .82, .16]); op, hi, low, cl = (v[lo:n] for v in d.arr["M5"]); ends = d.end["M5"][lo:n]; N = n - lo; assert ends[-1] <= T
        for j, (oo, hh, ll, cc) in enumerate(zip(op, hi, low, cl)):
            col = "#e0524a" if cc >= oo else "#3b6fd1"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        ys = list(low) + list(hi) + [E]; mark = None
        if neck is not None:
            ax.axhline(neck, color="#7b2fbf", lw=1.4); ax.text(0, neck, f"首の線 {neck:.3f}", color="#7b2fbf", fontsize=10, va="bottom"); ys.append(neck)
        for xd, ltf, ln, sg in lines:
            val = lambda a: float(read.v6h.at(ln, xd.n_at(ltf, read.prev5(xd, a))))
            y = np.array([val(a) if xd.n_at(ltf, read.prev5(xd, a)) >= int(ln[0]) else np.nan for a in range(lo, n)])
            ax.plot(range(N), y, color="#b26b00", lw=1.3)
            if np.isfinite(y[-1]): ys.append(y[-1]); ax.text(N - 1, y[-1], f"{y[-1]:.3f}", color="#b26b00", fontsize=9, va="bottom", ha="right")
            if sg * (E - val(n - 1)) > 0 or (i in k33 and sg == s):
                born = int(ln[2]) + read.WING[ltf] + 1; a = start38(xd, T, ltf, ln, sg, born)
                while a < n and not sg * (float(d.arr["M5"][3][a]) - val(a)) > 0: a += 1
                if lo <= a < n: mark = (a - lo, "今の抜けが始まった足")
        if mark: ax.axvline(mark[0], color="#555", lw=1, ls=":"); ax.text(mark[0] - 1, .97, mark[1], transform=ax.get_xaxis_transform(), ha="right", va="top", fontsize=9)
        pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
        for val_, label_, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= val_ <= y1: ax.axhline(val_, color=col, lw=.8, ls="--"); ax.text(N + 2, val_, f"{label_} {val_:.3f}", color=col, va="bottom", fontsize=9)
            else: ax.text(N + 2, y1 if val_ > y1 else y0, f"{label_} {val_:.3f}(枠の外)", color=col, va="top" if val_ > y1 else "bottom", fontsize=9)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.2 + 3)
        ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
        top = bottom + .16
        fig.text(.01, top + .038, title, fontsize=13)
        fig.text(.01, top + .022, f"{r['向き']}  5 分足  入る時刻 {str(T)[5:16].replace('T', ' ')}UTC(先は描かない)", fontsize=10)
        fig.text(.01, top + .007, gate.headline(s, E, sl, tp), fontsize=10)
    fig.text(.01, .992, "抜けを「今の抜けの始まり」から数え直した場面  実験・観測専用・入ってよいではない", fontsize=12)
    path = root / "docs/research/v7_scenes/step_fs/FS_12.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB", back, stayc, staye, k33)


def state_word(t):
    if "抜け失敗" in t: return "抜け失敗"
    if "まだ抜けていない" in t: return "抜けていない"
    m = re.search(r"確かめ(?:済み|前)\(([^)]+)\)", t)
    return m[1] if m else ""


if __name__ == "__main__" and sys.argv[1] == "run": run()
if __name__ == "__main__" and sys.argv[1] == "table": table()
if __name__ == "__main__" and sys.argv[1] == "pics": pics()
if __name__ == "__main__" and sys.argv[1] == "pics12": pics12()
