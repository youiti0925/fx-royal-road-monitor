"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS12: 決め 53(見る型は形も抜けも通った型を先に)・54 と 60(K33 の 2 本の線で形の決まりも ○ の物の中は K25 でも収束の中)・
55(逆の型の まだ と × を味方の K33 と同じに)と、決め 14(場面の首の型の崩れは 1pip より外)。step_fs11 の上に乗せる。fs11 の表は変えない。勝ち負けは読まない。
python -B step_fs12.py run 秒 k n | table"""
import collections
import gzip
import inspect
import pickle
import re
import sys
import time
import step_fs11 as F
S4, S2, F7, C, np, pd, read = F.S4, F.S2, F.F7, F.C, F.np, F.pd, F.read
OK, NG, NA, WAIT, CLEAR, CAND = F.OK, F.NG, F.NA, F.WAIT, F.CLEAR, F.CAND
WD = C.WORK.parent / "fs12"
ENDED = re.compile("交わった|三角が終わった")


def broke14(d, q):
    """場面の首の型の崩れ: 一番外を終値で 1pip より大きく越えた最初の足(決め 14)。無ければ ""。"""
    if not q["broke"]: return ""
    tf = q["tf"]; c = d.arr[tf][3]; top = "山" in q["name"] or q["name"] == "三尊"; sg = 1 if top else -1
    t = [x for x, _p in q["tops"]]; px = [p for _t, p in q["tops"]]
    ext = px[1] if len(px) == 3 else max(px, key=lambda p: sg * p)
    b = int(np.searchsorted(d.end[tf], np.datetime64(q["broke"], "ns")))
    n = d.n_at(tf, C_T[0])
    over = [k for k in range(b, n) if sg * (float(c[k]) - ext) > read.TOUCH + read.EPS]
    return str(d.end[tf][over[0]])[:16] if over else ""


C_T = [None]


def fix_scene(d, r, c):
    i = r["id"]
    if i not in c["N"]: return c
    T, _s = C.when(r); C_T[0] = T; q = c["Q"][i]; b = broke14(d, q)
    return dict(c, Q={i: dict(q, broke=b)}) if b != q["broke"] else c


def cands(d, r, c):
    """決め 53 の候補を今の順で。"""
    i = r["id"]; T, s = C.when(r); tf = c["TF"][i]; tf = tf if tf in ("M5", "M15") else "M15"; tf3 = c["D33"].足.get(i, tf)
    got = [S2.line_type(d, r, c), S2.neck_type(d, r, tf, s), S2.tri_type(d, r, tf3, s)]
    if i in c["N"]:
        q = c["Q"][i]; low = "底" in q["name"] or q["name"] == "逆三尊"
        scene = dict(kind="首", name=q["name"], tf=q["tf"], pts=q["pts"], side=1 if low else -1, broke=False, scene=q, tops=[t for t, _p in q["tops"]])
        got = [scene, got[0]] + [t for t in got[1:] if t and not (t["name"] == scene["name"] and t["tf"] == scene["tf"])]
    else:
        seen, _sc = S2.seen_types(d, r, c, dict(zip(("線", "首", "三つ", "首逆", "三つ逆"), got + [S2.neck_type(d, r, tf, -s), S2.tri_type(d, r, tf3, -s)])))
        got += [t for t in (seen["K38"], seen["K33"]) if t and t["side"] in (0, s)]
    return [t for t in got if t and t["pts"]]


def passes(d, r, t):
    return S4.state3(d, r, t)[0] == OK and S4.k38(d, r, t)[0] == OK


def choose(d, r, c, old):
    """-> (型, 決まりの名, 番号)。番号: "53"=形も抜けも通った型へ替えた / "12"=終わった三角を除いた / ""=今のまま。"""
    t, rule = S4.pick(d, r, c, old)
    if t is not None and passes(d, r, t): return t, rule, ""
    for x in cands(d, r, c):
        if passes(d, r, x): return x, "a○", "53"
    if t is not None and ENDED.search(S4.state3(d, r, t)[1]): return F.without_line(d, r, c), "終わった三角を除く", "12"
    return t, rule, ""


def answers(d, r, c, old, cur):
    F.patch(True)
    try:
        c = fix_scene(d, r, c); t, rule, why = choose(d, r, c, old); real = S4.pick; S4.pick = lambda *_a: (t, rule)
        try: o = F.new_types(d, r, c, old, cur)
        finally: S4.pick = real
        obj = o["obj"]; st = S4.state3(d, r, obj)[1] if obj else ""
        if why and why not in o["hit"]: o["hit"].append(why)
        if "K34" in o["why"]: o["why"]["K34"] = o["why"]["K34"].replace("間の足の実体が首の内側へ", "2つの足の実体の端から間の終値の端まで")
        pas = obj is not None and passes(d, r, obj); other = any(passes(d, r, x) for x in cands(d, r, c))
        new = dict(new=o["new"], why=o["why"], name=o["name"], kind=o["kind"], px=o["px"], hit=o["hit"], st=st, side=obj["side"] if obj else None, broke=bool(obj and obj["broke"]))
        return new, obj, dict(passes=pas, other=other), c
    finally:
        F.patch(False); F.LOG.clear()


def two_lines(d, r, c, tf):
    T, _s = C.when(r)
    if r["形"] == "e2":
        _n, u, l = C.pattern_lines(d, T, tf); return (u["ln"], l["ln"]) if u is not None else None
    D, bl, _cf = F7.TRI["v"]; y = bl.loc[r["id"][:-3] if r["形"] == "c_cf" else r["id"]]
    return D.line(d, y, "upper"), D.line(d, y, "lower")


def inside54(d, r, c, X, obj, st, name_new):  # K25
    """決め 54: K33 が見る型が収束する 2 本の線で、まだ抜けず間に居る。"""
    if obj is None or obj["kind"] != "線" or name_new not in X["CONV"] or "まだ抜けていない" not in st: return False
    if S4.k38(d, r, obj)[0] != OK: return False          # 決め 60: 形の決まりが × の線の型は三角と呼ばない
    T, _s = C.when(r); L = two_lines(d, r, c, obj["tf"])
    if L is None: return False
    n = d.n_at(obj["tf"], T); u, l = (float(read.v6h.at(x, n)) for x in L)
    return u - l > 0 and l <= float(r["入る値段"]) <= u


def reverse55(d, r, c, tf, tf3):
    """逆の型を味方の K33 と同じ言葉で。-> (F7 の行, 形の決まりで落とした線)"""
    T, s = C.when(r); F.patch(True)
    try:
        q = F7.read_side(d, r, -s, tf, tf3); r2 = dict(r, 向き="買い" if s < 0 else "売り"); cut = False
        if "首" in q:
            x = q["首"]
            if x["note"] == "抜け失敗": x = dict(x, ans=NG)
            elif x["ans"] != NG:
                full = read.necks(d, T, tf)["bottoms" if -s > 0 else "tops"]["name"]; n = F7.CC.neck_cols(d, T, tf, full)
                if not (n["neck_is_extreme"] == OK and n["neck_head_out"] != NG): x = dict(x, ans=NG, note="首がはっきりしない(一番外でない・頭が出ていない)")
            q["首"] = x
        x = q["三つ"]
        if x["note"] == "抜け失敗": q["三つ"] = dict(x, ans=NG)
        x = q["線"]
        if x["note"] == "抜けていない":
            if r["形"] == "e2":
                p = F7.A.one(d, r2, tf if tf in ("M15", "M5") else "M15"); ltf = p["tf"]; up, dn = (p["ln"], p["other_ln"]) if -s > 0 else (p["other_ln"], p["ln"])
            else:
                ltf = F7.TRI["v"][1].tf[r["id"][:-3] if r["形"] == "c_cf" else r["id"]]; up, dn = two_lines(d, r, c, ltf)
            if "フラッグ" not in x["name"] and S4.FB2.crossed(d, ltf, up, dn, d.n_at("M5", T) - 1): q["線"] = dict(x, ans=NG, note="抜けないまま 2 本の線が交わった")
            else: q["線"] = dict(x, ans=WAIT)
        if q["線"]["ans"] != NG:
            t = S2.line_type(d, r, c)
            if t:
                a, w = S2.shape(d, r2, t)
                if a == NG: q["線"] = dict(q["線"], ans=NG, note="形の決まりに合わない: " + w); cut = True
        v = [x["ans"] for k, x in q.items() if k in ("首", "三つ", "線")]; q["ans"] = OK if OK in v else WAIT if WAIT in v else NG
        return F7.row(r["id"], q), cut
    finally:
        F.patch(False); F.LOG.clear()


def one(d, X, r, c, old, Y, T3, base):
    """base = fs11 の控え(run の 1 行)。K25 の部品は fs11 と同じで、決め 54 だけ足す。"""
    import step_fs9_read as NR
    i = r["id"]; cur = dict({k: Y.at[i, f"{k}_main"] for k in S2.ITEMS}, K34理由=Y.at[i, "K34_理由"]); tf = c["TF"][i]; tf3 = T3.get(i, tf)
    new, obj, chk, c2 = answers(d, r, c, old[i], cur)
    q = dict(base["k25"])
    F.patch(True)
    name = obj["name"].split("(")[0] if obj else ""
    if q["new"] != NG and inside54(d, r, c2, X, obj, new["st"], NR.seen(i, name) if name else ""):
        q = dict(q, new=NG, why=q["why"] + " / 収束の中(K33 が見る 2 本の線)=×(まだ抜けず間に居る)", hit=q["hit"] + ["54"])  # K25
    F.patch(False); F.LOG.clear()
    why = base["rev"][2]["K33_逆向きの型の理由"]
    if re.search("首の型=(○|まだ)|首の型=×\\(抜け失敗|三つの山・底=(○|まだ)|旗の線=(○|まだ)|旗の線=×\\(抜けていない", why):
        rv, cut = reverse55(d, r, c, tf, tf3)
    else: rv, cut = base["rev"][2], base["rev"][3]
    return dict(base, new=new, k25=q, rev=(None, None, rv, cut), chk=chk)


def context():
    c, old, Y, d, d2, X = F.context()
    T3 = C.tab("step_dn3_k33").set_index("id").足.to_dict()
    base = {}
    for p in sorted((C.WORK.parent / "fs11b").glob("run_*.pkl")): base.update(pickle.loads(p.read_bytes()))
    assert len(base) == len(c["M"]), len(base)
    return c, old, Y, d, d2, X, T3, base


def load_run():
    done = {}
    for q in sorted(WD.glob("run*.pkl")):
        try: done.update(pickle.loads(q.read_bytes()))
        except Exception: pass
    return done


def run(budget, k, n):
    c, old, Y, d, _d2, X, T3, base = context(); t0 = time.time(); p = WD / f"run_{k}of{n}.pkl"
    mine = pickle.loads(p.read_bytes()) if p.exists() else {}; print("setup", flush=True); last = time.time()
    for j, r in enumerate(c["M"].to_dict("records")):
        if j % n != k or r["id"] in mine: continue
        mine[r["id"]] = one(d, X, r, c, old, Y, T3, base[r["id"]])
        if time.time() - last > 30: WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(mine)); print(len(mine), flush=True); last = time.time()
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(mine)); print("済", len(mine), f"{time.time() - t0:.0f}秒", flush=True)


def table():
    """fs11 の table() と同じ作り方(値の欄も同じ部品)。出す先だけ fs12。最後に 53・54・55 の番号を付ける。"""
    src = inspect.getsource(F.table)
    for a, b in (('C.TAB / "step_fs11_cols.csv.gz"', 'C.TAB / "step_fs12_cols.csv.gz"'), ("手順FS11(code/step_fs11.py)。TWO_RULES_DECISIONS の担当 BB の 7 件。", "手順FS12(code/step_fs12.py)。FS11 に決め 53・54・55・60・14 を当てた。")):
        assert src.count(a) == 1, a; src = src.replace(a, b)
    ns = dict(F.__dict__); ns["load_run"] = load_run; ns["WD"] = F.WD; exec(src, ns); ns["table"]()
    p = C.TAB / "step_fs12_cols.csv.gz"; text = gzip.decompress(p.read_bytes()).decode(); head = text[:text.index("\nid,") + 1]
    Z = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); A = C.tab("step_fs11_cols").set_index("id")
    assert list(Z.columns) == ["id", *A.columns]
    for k, no in (("K33", "53"), ("K34", "53"), ("K38", "53"), ("K39", "53"), ("K25", "54"), ("逆の型", "55")):
        diff = Z[f"{k}_main"].to_numpy() != A[f"{k}_main"].reindex(Z.id).to_numpy()
        for x in Z.index[diff]:
            if Z.at[x, f"{k}_main"] == Z.at[x, f"{k}_前"]: Z.at[x, f"{k}_決め"] = ""; continue
            i = Z.at[x, "id"]; tag = no
            if k[0] == "K" and no == "53":
                h = load_run()[i]["new"]["hit"]; tag = "53" if "53" in h else "12" if "12" in h else "14"
            have = [h for h in Z.at[x, f"{k}_決め"].split() if h != "?"]
            Z.at[x, f"{k}_決め"] = " ".join(have + ([tag] if tag not in have else []))
    p.write_bytes(gzip.compress((head + Z.to_csv(index=False)).encode(), mtime=0))


if __name__ == "__main__":
    if sys.argv[1] == "run": run(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    else: table()
