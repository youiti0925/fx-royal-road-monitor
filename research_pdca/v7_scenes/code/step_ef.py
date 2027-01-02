"""実験。観測専用 / READY通知不可 / 売買未使用。手順EF: 主から1つだけ変えた形(入り方 e0・e1/損切り s5・s6b/利確 t7・t9)の組の表。線の場面だけ。
勝ち負けは作らない・書かない。入った後の足は「持っているか」(step_bn_events.holding の出た時刻だけ)にしか使わない。
python -B step_ef.py walls k n 秒 / table / cut"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ef")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


V = _load("efcv", "step_cv_build.py")
J, A3, A, np, pd, rd, NS, N = V.J, V.A3, V.A, V.np, V.pd, V.rd, V.NS, V.gate
Y = _load("efcy", "step_cy_build.py"); T3 = _load("eft3", "step_bc3_table.py")
REAL = Y.A.crossings
EPS, OK, NG = 5e-4, "○", "×"
DROP, CMP, NA = "落ちた(数えない)", "比べる", "対象外"
YEN = "1円のキリ番"
FORMS = ("主", "e0", "e1", "s5", "s6b", "t7", "t9")
ENTRY = {"e0": "e0", "e1": "e1"}                          # ほかの形の入り方は e2
COLS = ["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "利確の種類", "倍率", "2倍以上", "組_合わせ", "組_三角だけ", "利確_K23数え", "倍率_K23数え", "組_合わせ_K23数え", "組_三角だけ_K23数え"]


def scenes():
    """線の場面すべて -> {id: (x, G, B3, B2)}"""
    out = {}
    for name in A.NAMES:
        X, G, _b, B2, B3 = J.rows_of(name)
        for x in X.itertuples(index=False): out[x.id] = (x, G, B3, B2)
    return out


def entries():
    """-> {入り方: {id: (時刻, 値段の文字)}}"""
    pre = rd("step_bj_pre.csv.gz"); e2 = rd("step_bj_e2.csv.gz")
    out = {e: {r.id: (getattr(r, f"{e}_t"), getattr(r, f"{e}_px")) for r in pre.itertuples() if getattr(r, f"{e}_status") == "入る"} for e in ("e0", "e1")}
    out["e2"] = {r.id: (r.e2_t, r.e2_px) for r in e2.itertuples() if r.e2_status in V.ENTER}
    return out


def targets(d, T, sg, E):
    """今の決まり(節目は3回以上越えで外す)・K23数え・t7・t9。-> {名: (値段, 種類) か None}"""
    Y.A.crossings = lambda *_a: 0
    try: w = Y.walls(d, T, sg, E)
    finally: Y.A.crossings = REAL
    piv = [x for x in w if x[1] != YEN]; k1 = float(np.floor(E + EPS) + 1 if sg > 0 else np.ceil(E - EPS) - 1)
    nh = d.n_at("H1", T); o = {}
    for name, f in (("今", lambda k: REAL(d, T, k)), ("k23", lambda k: T3.breaks_all(d, "H1", k, dict(n=nh, to=nh))[0])):
        k = k1
        while f(k) >= 3: k += sg
        o[name] = Y.nearest(piv + [(round(k, 3), YEN)], sg)
    alive = [(p, s) for p, s, gone in A3.pivots_alive(d, T, sg) if not gone]
    ahead = lambda L: sorted([(p, s) for p, s in L if sg * (p - E) > EPS], key=lambda q: (sg * q[0], q[1]))
    for name, yens in (("t7", [k1]), ("t9", [v for v in (k1 + sg * k for k in range(4)) if REAL(d, T, v) < 2])):
        L = ahead(alive + [(v, YEN) for v in yens])
        o[name] = (round(L[0][0], 3), L[0][1]) if L else None
    return o


def stops(d, s, T, E, B2, i):
    """-> {s6, s6b, s5: 値段 か None}。s6・s6b は入る時刻まで。s5 は場面の時刻で決めた値(step_ba2。入る時には決まっている)。"""
    sg, fn, r = s["sg"], s["fn"], s["r"]
    ib = int(np.searchsorted(d.end["M5"], np.datetime64(r.time_utc, "ns"), "left"))
    o = {}
    for name, before in (("s6", None), ("s6b", ib)):
        q = A3.swing_stop(d, T, sg, fn, 2, before); o[name] = None if q is None else round(q[1] - sg * .01, 3)
    o["s5"] = float(B2[i]["s5_px"]) if B2[i]["s5_ok"] == "置ける" else None
    return {k: v if v is not None and sg * (E - v) > 1e-9 else None for k, v in o.items()}


def run_walls(k, n, sec):
    m1, c, d = A.load(); S = scenes(); E_ = entries(); t0 = time.time(); p = WORK / f"w{k}.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else {}; todo = [(e, i) for e in ("e2", "e0", "e1") for i in sorted(E_[e])][k::n]; m = 0
    for e, i in todo:
        if (e, i) in done: continue
        if time.time() - t0 > sec: break
        x, G, B3, B2 = S[i]; T = NS(E_[e][i][0]); E = float(E_[e][i][1]); s = J.scene(d, x, G, B3[i])
        done[(e, i)] = dict(sg=s["sg"], T=E_[e][i][0], E=E, **stops(d, s, T, E, B2, i), **{"tp_" + a: b for a, b in targets(d, T, s["sg"], E).items()}); m += 1
    p.write_bytes(pickle.dumps(done)); print("組", k, "今回", m, "済み", len(done), "/", len(todo), f"{time.time() - t0:.0f}秒")


def computed():
    W = {}
    for p in sorted(WORK.glob("w*.pkl")): W.update(pickle.loads(p.read_bytes()))
    E_ = entries(); need = sum(len(v) for v in E_.values()); assert len(W) == need, (len(W), need)
    return W


def build(form, W, m, ev, main_ids):
    e = ENTRY.get(form, "e2"); stopname = form if form in ("s5", "s6b") else "s6"; tpname = form if form in ("t7", "t9") else "今"
    rows, none = [], dict(損切りが置けない=0, 利確が無い=0)
    for (ee, i), w in sorted(W.items(), key=lambda kv: kv[0][1]):
        if ee != e: continue
        st, tp = w[stopname], w["tp_" + tpname]
        if st is None: none["損切りが置けない"] += 1; continue
        if tp is None: none["利確が無い"] += 1; continue
        sg, E = w["sg"], w["E"]
        o = dict(id=i, 形="e2", 向き="買い" if sg > 0 else "売り", 入る時刻_utc=w["T"][:16], 入る値段=E, 損切り=st)
        for suf, t in (("", tp), ("_K23数え", w["tp_k23"] if tpname == "今" else None)):
            if t is None: o.update({"利確" + suf: NA, "倍率" + suf: NA}); continue
            rk, gn, rr = V.ratio(sg, E, st, t[0]); o.update({"利確" + suf: t[0], "倍率" + suf: round(float(rr), 2), "_ok" + suf: gn > 0 and gn - 2 * rk >= -1e-9})
            if not suf: o.update(利確の種類=t[1], **{"2倍以上": OK if o["_ok"] else NG})
        rows.append(o)
    R = pd.DataFrame(rows)
    for suf in ("", "_K23数え"):
        if "_ok" + suf not in R.columns: R["組_合わせ" + suf] = R["組_三角だけ" + suf] = NA; continue
        q = R[R["_ok" + suf]]
        U = pd.DataFrame(dict(id=q.id.values, side=q["向き"].values, t=q["入る時刻_utc"].values, e2_t="", tf_rank=[N.TFRANK[ev.line_tf[i]] for i in q.id], brk_t=[ev.brk_t[i] for i in q.id],
                              line_key=[ev.line_key[i] for i in q.id], src="行", e2_status="入る", e2_px=q["入る値段"].astype(str).values, stop=q["損切り"].astype(str).values, tp=q["利確" + suf].astype(str).values))
        H = N.holding(m, U); assert ((H.held_same_side == "○") | (H.opens == "○")).all()
        g = {i: "主" if h == "×" else "重ね" for i, h in zip(U.id, H.held_same_side)}
        R["組_合わせ" + suf] = [g.get(i, DROP) for i in R.id]; R["組_三角だけ" + suf] = [CMP if i in g else DROP for i in R.id]
    R = R[COLS].copy(); R["主にもある場面か"] = [OK if i in main_ids else NG for i in R.id]
    return R, none


def table():
    W = computed(); m1 = A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    m = dict(t=m1.t.values.astype("datetime64[ns]"), bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
    ev = rd("step_bn_events.csv.gz").set_index("id")
    D = rd("step_dw5_main.csv.gz"); D = D[D["形"] == "e2"].set_index("id"); main_ids = set(D.index[D.組_合わせ == "主"]); main_k = set(D.index[D.組_合わせ_K23数え == "主"])
    # 損切り s6 が手順CVの表と同じか
    cv = rd("step_cv_stops.csv.gz"); bad_s6 = sum(("" if W[("e2", r.id)]["s6"] is None else f"{W[('e2', r.id)]['s6']:.3f}") != ("" if r.stop_s6 == "" else f"{float(r.stop_s6):.3f}") for r in cv.itertuples())
    X, none = build("主", W, m, ev, main_ids); X = X.set_index("id")
    got = set(X.index[X.組_合わせ == "主"]); diffs = []
    both = X.index.intersection(D.index)
    val = {c: int((np.abs(X.loc[both, c].astype(float) - D.loc[both, c].astype(float)) > 1e-6).sum()) for c in ("入る値段", "損切り", "利確", "倍率")}
    for i in sorted(got ^ main_ids):
        a = X.組_合わせ.get(i, "行が無い"); b = D.組_合わせ.get(i, "表に無い")
        diffs.append(dict(比べ="主", id=i, 今回=a, dw5=b, 今回の利確=X.利確.get(i, ""), dw5の利確=D.利確.get(i, "")))
    gotk = set(X.index[X.組_合わせ_K23数え == "主"])
    for i in sorted(gotk ^ main_k): diffs.append(dict(比べ="K23数え", id=i, 今回=X.組_合わせ_K23数え.get(i, "行が無い"), dw5=D.組_合わせ_K23数え.get(i, "表に無い"), 今回の利確=X.利確_K23数え.get(i, ""), dw5の利確=D.利確_K23数え.get(i, "")))
    # 訳: dw5 の線の行にも三角を入れず、同じ道具で持っているかを付け直すと同じになるか
    pool = D[(D["2倍以上"] == OK) & (D.組_合わせ != DROP)]
    U = pd.DataFrame(dict(id=pool.index, side=pool["向き"].values, t=pool["入る時刻_utc"].str[:16].values, e2_t="", tf_rank=[N.TFRANK[ev.line_tf[i]] for i in pool.index], brk_t=[ev.brk_t[i] for i in pool.index],
                          line_key=[ev.line_key[i] for i in pool.index], src="行", e2_status="入る", e2_px=pool["入る値段"].values, stop=pool["損切り"].values, tp=pool["利確"].values))
    H = N.holding(m, U); lineonly = {i for i, h, o_ in zip(U.id, H.held_same_side, H.opens) if o_ == "○"}
    new_pass = set(X.index[X["2倍以上"] == OK]) - set(pool.index)
    pk = D[(D["組_合わせ_K23数え"] != DROP)]
    Uk = pd.DataFrame(dict(id=pk.index, side=pk["向き"].values, t=pk["入る時刻_utc"].str[:16].values, e2_t="", tf_rank=[N.TFRANK[ev.line_tf[i]] for i in pk.index], brk_t=[ev.brk_t[i] for i in pk.index],
                           line_key=[ev.line_key[i] for i in pk.index], src="行", e2_status="入る", e2_px=pk["入る値段"].values, stop=pk["損切り"].values, tp=pk["利確_K23数え"].values))
    Hk = N.holding(m, Uk); lk = {i for i, h, o_ in zip(Uk.id, Hk.held_same_side, Hk.opens) if o_ == "○"}
    new_k = set(X.index[X["倍率_K23数え"].astype(float) >= 2 - 1e-9]) - set(pk.index)
    print("K23数え: 線だけで付け直したdw5の主", len(lk), "三角を抜くと主になる", len(lk - main_k), "なくなる", len(main_k - lk), "dw5の表の外で2倍になる行", len(new_k), "今回の主と付け直しの差", len(gotk ^ lk),
          "値の違う利確", int((np.abs(X.loc[both, "利確_K23数え"].astype(float) - D.loc[both, "利確_K23数え"].astype(float)) > 1e-6).sum()))
    why = dict(dw5の線だけで付け直した主=len(lineonly), 三角を抜くと主になる=len(lineonly - main_ids), 三角を抜くと主でなくなる=len(main_ids - lineonly), dw5の表の外で2倍になる行=len(new_pass),
               今回の主と付け直しの差=len(got ^ lineonly))
    for z in diffs:
        i = z["id"]
        if z["比べ"] == "K23数え": z["訳"] = "dw5の表の外の行" if i in new_k else "三角を抜いた分" if (i in lk) != (i in main_k) else "表の外の行が先に持つ・持たない"; continue
        z["訳"] = "dw5の表の外の行" if i in new_pass else "三角を抜いた分" if (i in lineonly) != (i in main_ids) else "表の外の行が先に持つ・持たない"
    pd.DataFrame(diffs).to_csv(TAB / "step_ef_main_diff.csv", index=False)
    print("主の形: 行", len(X), "主", len(got), "dw5の主", len(main_ids), "同じ", len(got & main_ids), "値が違う", val, "損切りs6が手順CVと違う", bad_s6, "K23数え", len(gotk), "/", len(main_k), why)
    counts = []
    for form in FORMS:
        R, none = build(form, W, m, ev, main_ids)
        g = R[R.組_合わせ == "主"]; sg = np.where(g["向き"] == "買い", 1, -1)
        c = dict(形=form, 行=len(R), 二倍以上=int((R["2倍以上"] == OK).sum()), 主=len(g), 重ね=int((R.組_合わせ == "重ね").sum()), 落ちた=int((R.組_合わせ == DROP).sum()),
                 損切り幅の中央値=round(float(np.median(100 * sg * (g["入る値段"].astype(float) - g["損切り"].astype(float)))), 2),
                 利確幅の中央値=round(float(np.median(100 * sg * (g["利確"].astype(float) - g["入る値段"].astype(float)))), 2),
                 主で主にもある=int((g["主にもある場面か"] == OK).sum()), **none)
        counts.append(c); print(c)
        if form == "主": continue
        head = f"# 実験。観測専用 / 売買未使用。手順EF: 主から {form} だけ変えた形(線の場面だけ)。主にもある場面か = step_dw5_main の線の主 {len(main_ids)} にある。勝ち負けは無い。作り方 code/step_ef.py。\n"
        (TAB / f"step_ef_{form}.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    pd.DataFrame(counts).to_csv(TAB / "step_ef_counts.csv", index=False)


def cut():
    m1, c, d = A.load(); W = computed(); S = scenes(); t0 = time.time()
    keys = sorted(W); pick = [keys[j] for j in np.random.RandomState(20270110).choice(len(keys), 30, replace=False)]; bad = []
    for e, i in pick:
        w = W[(e, i)]; x, G, B3, B2 = S[i]; T = NS(w["T"]); dc = V.cut_d(d, T); assert all(dc.end[tf][-1] <= T for tf in ("M5", "H1", "H4", "D", "W"))
        s = J.scene(dc, x, G, B3[i])
        got = dict(**stops(dc, s, T, w["E"], B2, i), **{"tp_" + a: b for a, b in targets(dc, T, s["sg"], w["E"]).items()})
        diff = [k for k, v in got.items() if v != w[k]]
        if diff: bad.append((e, i, diff))
    print("後の足を消して作り直し", len(pick), "違い", len(bad), bad[:5], f"{time.time() - t0:.0f}秒")


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "walls": run_walls(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
    else: dict(table=table, cut=cut)[sys.argv[1]]()
