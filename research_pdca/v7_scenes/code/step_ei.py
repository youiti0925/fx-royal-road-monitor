"""実験。観測専用 / READY通知不可 / 売買未使用。手順EI(D69): 損切り s6 の目印の5分足の山谷を、入る前にもう越えていたら、越えた先の一番端の1pip外に置く(s6r)。
s6b も同じ直し。s5 は触らない。勝ち負けは作らない。入る足そのものは読まない。
python -B step_ei.py stops k n 秒 / table(主の表だけ)/ table2(比べる形も)/ cut k n / pics"""
import gzip
import hashlib
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ei")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, f if isinstance(f, Path) else HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F = _load("eief", "step_ef.py")
V, J, A3, A, np, pd, rd, NS, N = F.V, F.J, F.A3, F.A, F.np, F.pd, F.rd, F.NS, F.N
OK, NG, DROP, CMP = F.OK, F.NG, F.DROP, F.CMP
M5 = np.timedelta64(5, "m")
OUT = ["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "利確の種類", "倍率", "2倍以上", "組_合わせ", "組_三角だけ"]


def arrays(m1):
    return dict(t=m1.t.values.astype("datetime64[ns]"), bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))


def repair(m, d, sg, p, Te):  # K55
    """目印の5分足 p の始まりから、Te より前に閉じた1分足まで。-> dict(前, 新, 山谷, 端, 越えた, 足)"""
    start = d.end["M5"][p] - M5; i0 = int(np.searchsorted(m["t"], start, "left")); i1 = int(np.searchsorted(m["t"], Te, "left"))
    swing = float(d.arr["M5"][2 if sg > 0 else 1][p]); x = m["bl" if sg > 0 else "bh"][i0:i1]
    own = x[:int(np.searchsorted(m["t"][i0:i1], d.end["M5"][p], "left"))]
    assert len(own) and abs((own.min() if sg > 0 else own.max()) - swing) < 1e-6, ("1分足と5分足の山谷が合わない", str(start))
    ext = float(x.min() if sg > 0 else x.max()); over = round(100 * sg * (swing - ext), 1)
    base = ext if sg * (swing - ext) > 1e-9 else swing
    return dict(前=round(swing - sg * .01, 3), 新=round(base - sg * .01, 3), 山谷=round(swing, 3), 端=round(ext, 3), 越えた=over, 足=str(start)[:16])


def placed(sg, E, stop):
    return stop if stop is not None and sg * (E - stop) > 1e-9 else None


def line_stops(m, d, s, Te):  # K54
    """-> {s6, s6b: repair の結果 か None}"""
    ib = int(np.searchsorted(d.end["M5"], np.datetime64(s["r"].time_utc, "ns"), "left")); o = {}
    for name, before in (("s6", None), ("s6b", ib)):
        q = A3.swing_stop(d, Te, s["sg"], s["fn"], 2, before); o[name] = None if q is None else repair(m, d, s["sg"], q[0], Te)
    return o


def run_stops(k, n, sec):
    m1, c, d = A.load(); S = F.scenes(); E_ = F.entries(); m = arrays(m1); t0 = time.time(); p = WORK / f"s{k}.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else {}; todo = [(e, i) for e in ("e2", "e0", "e1") for i in sorted(E_[e])][k::n]
    for e, i in todo:
        if (e, i) in done: continue
        if time.time() - t0 > sec: break
        x, G, B3, _B2 = S[i]; s = J.scene(d, x, G, B3[i]); done[(e, i)] = line_stops(m, d, s, NS(E_[e][i][0]))
    p.write_bytes(pickle.dumps(done)); print("組", k, "済み", len(done), "/", len(todo))


def tri_stops(d, m1):
    """三角の目印の山谷 -> {id: repair の結果}。c(比べる)は表の目印の足、c_cf は確かめ直して同じ関数に目印を出させる。"""
    C = _load("eicf", "step_cx2_tri_confirmed.py"); m = arrays(m1); ml = C.L.arrays(m1); Y = C.rd("step_bl_tri.csv.gz"); D = rd("step_dw5_main.csv.gz"); out = {}
    ys = {y.id: y for _j, y in Y.iterrows()}; got = {}; real = C.L.trade

    def keep(*a):
        got["q"] = real(*a); return got["q"]
    C.L.trade = keep
    for r in D[D["形"] != "e2"].itertuples():
        i = r.id; base = i.replace("_cf", ""); y = ys[base]; sg = 1 if r.向き == "買い" else -1; Te = NS(r.入る時刻_utc)
        if i.endswith("_cf"):
            got.clear(); o, _ = C.confirmed(d, ml, y); q = got["q"]
            assert o["確かめ_入る時刻"][:16] == r.入る時刻_utc[:16], (i, o["確かめ_入る時刻"], r.入る時刻_utc)
            end = q["stop_swing_t"]
        else: end = y.c_stop_swing_t
        p = int(np.searchsorted(d.end["M5"], np.datetime64(end, "ns"), "left")); assert str(d.end["M5"][p])[:16] == end[:16], (i, end)
        o = repair(m, d, sg, p, Te); assert abs(o["前"] - float(r.損切り)) < 1e-6, (i, o["前"], r.損切り); out[i] = o
    C.L.trade = real
    return out


def computed():
    W = F.computed(); S2 = {}
    for p in sorted(WORK.glob("s*.pkl")): S2.update(pickle.loads(p.read_bytes()))
    assert set(S2) == set(W), (len(S2), len(W))
    return W, S2


def hold(m, ev, conf, bl, rows):
    """rows: id, side, t, px, stop, tp。-> {id: 主/重ね}(step_dy_group と同じ順)"""
    U = []
    for i, side, t, px, stop, tp in rows:
        if i.endswith("_cf"):
            b = i[:-3]; brk, rank, key = conf.at[b, "次の足_終わり"], N.TFRANK[bl.at[b, "tf"]], ev.line_key[b] if b in ev.index and ev.side[b] == side else "TC" + b
        else: brk, rank, key = ev.brk_t[i], N.TFRANK[ev.line_tf[i]], ev.line_key[i]
        U.append(dict(id=i, side=side, t=t[:16], brk_t=brk, tf_rank=rank, line_key=key, e2_px=str(px), stop=str(stop), tp=str(tp), e2_t="", src="行", e2_status="入る"))
    U = pd.DataFrame(U); H = N.holding(m, U); assert ((H.held_same_side == "○") | (H.opens == "○")).all()
    return {i: "主" if h == "×" else "重ね" for i, h in zip(U.id, H.held_same_side)}


def ratio(sg, E, stop, tp):  # K56
    rk, gn, rr = V.ratio(sg, E, stop, tp)
    return round(float(rr), 2), gn > 0 and gn - 2 * rk >= -1e-9


def regroup(T, m, ev, conf, bl):
    """T: id, 形, 向き, 入る時刻_utc, 入る値段, 損切り, 利確, ok(2倍以上か) -> (組_合わせ, 組_三角だけ)"""
    pool = T[(T["形"] != "c") & T.ok]
    row = lambda r: (r.id, r.向き, r.入る時刻_utc, r.入る値段, r.損切り, r.利確)
    both = hold(m, ev, conf, bl, [row(r) for r in pool.itertuples()]); tri = hold(m, ev, conf, bl, [row(r) for r in pool[pool["形"] == "c_cf"].itertuples()])
    a = [CMP if f == "c" else both.get(i, DROP) for i, f in zip(T.id, T["形"])]
    b = [CMP if f == "c" else tri.get(i, DROP) if f == "c_cf" else old for i, f, old in zip(T.id, T["形"], T["前の三角だけ"])]      # 線の行のこの列は dw5 の値のまま(新しい行は比べる)
    return a, b


def table(forms=False):
    W, S2 = computed(); m1, c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"; m = arrays(m1)
    ev = rd("step_bn_events.csv.gz").set_index("id"); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); bl = rd("step_bl_tri.csv.gz").set_index("id")
    D = rd("step_dw5_main.csv.gz"); tri = tri_stops(d, m1)
    # ---- 直す前の損切りで dw5 の組が作り直せるか ----
    T = D[["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確"]].copy(); T["前の三角だけ"] = D.組_三角だけ; T["ok"] = (D["2倍以上"] == OK) & ((D["形"] != "e2") | (D.組_合わせ != DROP))
    a, b = regroup(T, m, ev, conf, bl)
    print("前の損切りで作り直した組と dw5 の違い:合わせ", int((np.array(a) != D.組_合わせ.values).sum()), "三角だけ", int((np.array(b) != D.組_三角だけ.values).sum()))
    z = D.assign(a=a, b=b); z = z[z.組_三角だけ != z.b]; print("三角だけの違いの内訳", z.groupby(["形", "組_合わせ", "組_三角だけ", "b"]).size().to_dict())
    # ---- 直す ----
    rows = []; D_old = dict(zip(D.id, D.組_三角だけ))
    for r in D.to_dict("records"):
        i = r["id"]; sg = 1 if r["向き"] == "買い" else -1; E = float(r["入る値段"])
        x = S2[("e2", i)]["s6"] if r["形"] == "e2" else tri[i]
        assert abs(x["前"] - float(r["損切り"])) < 1e-6, (i, x, r["損切り"])
        new = placed(sg, E, x["新"]); assert new is not None, i
        rows.append(dict(r, 損切り=new, 損切り_前=float(r["損切り"]), 直した理由=f"目印の山谷を入る前に{x['越えた']}pips越えていた" if x["越えた"] > 0 else ""))
    extra = []                                                   # 前は損切りが置けなかった・表に無かった線の行
    for (e, i), w in sorted(W.items()):
        if e != "e2" or i in set(D.id): continue
        x = S2[(e, i)]["s6"]
        if x is None or placed(w["sg"], w["E"], x["新"]) is None: continue
        rr, ok = ratio(w["sg"], w["E"], x["新"], w["tp_今"][0])
        if ok: extra.append(dict(id=i, 形="e2", 向き="買い" if w["sg"] > 0 else "売り", 入る時刻_utc=w["T"][:16], 入る値段=w["E"], 損切り=x["新"], 利確=w["tp_今"][0], 利確の種類=w["tp_今"][1], 損切り_前="", 直した理由="前の損切りは置けなかった"))
    X = pd.DataFrame(rows + extra)
    X["前の三角だけ"] = [D_old.get(i, CMP) for i in X.id]
    got = [ratio(1 if s == "買い" else -1, float(E), float(st), float(tp)) for s, E, st, tp in zip(X.向き, X.入る値段, X.損切り, X.利確)]
    X["倍率"] = [g[0] for g in got]; X["2倍以上"] = [OK if g[1] else NG for g in got]; X["ok"] = [g[1] for g in got]
    X["組_合わせ"], X["組_三角だけ"] = regroup(X, m, ev, conf, bl)
    head = "# 実験。観測専用 / 売買未使用。手順EI(D69): dw5 の損切りを s6r に直して2倍以上と持つ・持たないを当て直した主の表。K23数えの組は step_ef2_k23。勝ち負けは無い。作り方 code/step_ei.py。\n"
    (TAB / "step_dw6_main.csv.gz").write_bytes(gzip.compress((head + X[OUT + ["損切り_前", "直した理由"]].to_csv(index=False)).encode(), mtime=0))
    old = D.set_index("id"); diff = []
    for r in X.to_dict("records"):
        i = r["id"]; o = old.loc[i] if i in old.index else None
        moved = o is None or abs(float(o["損切り"]) - float(r["損切り"])) > 1e-6
        g0, g1 = ("表に無い", "表に無い") if o is None else (o["組_合わせ"], o["組_三角だけ"])
        if moved or g0 != r["組_合わせ"] or g1 != r["組_三角だけ"]:
            diff.append(dict(id=i, 形=r["形"], 損切り_前=r["損切り_前"], 損切り=r["損切り"], 倍率_前="" if o is None else o["倍率"], 倍率=r["倍率"], 組_合わせ_前=g0, 組_合わせ=r["組_合わせ"], 組_三角だけ_前=g1, 組_三角だけ=r["組_三角だけ"],
                             訳="損切りを直した" if moved else "ほかの行が直って持つ・持たないが変わった"))
    pd.DataFrame(diff).to_csv(TAB / "step_dw6_diff.csv", index=False)
    main = X[X.組_合わせ == "主"]; main_ids = set(main.id)
    print("dw6 行", len(X), "足した行", len(extra), "直した行", int((X.直した理由 != "").sum()), X[X.直した理由 != ""].形.value_counts().to_dict(), "主", main.形.value_counts().to_dict(), "三角だけの主", int(((X.形 == "c_cf") & (X.組_三角だけ == "主")).sum()))
    gm = pd.Series([o for o in diff]).apply(lambda z: (z["組_合わせ_前"], z["組_合わせ"])).value_counts().to_dict(); print("組の動き", {k: v for k, v in gm.items() if k[0] != k[1]})
    dw5main = old[(old.組_合わせ == "主")]; ch = X[X.id.isin(dw5main.index) & (X.直した理由 != "")]
    print("dw5 の主で直った行", ch.形.value_counts().to_dict(), "うち dw6 で", ch.組_合わせ.value_counts().to_dict())
    # ---- 設計者の表との照らし ----
    Q = pd.read_csv(TAB / "check_s6_broken_dw5_main_by_designer.csv", dtype=str, keep_default_na=False).set_index("id"); bad = []
    for r in X[X["形"] != "c"].itertuples():
        if r.id not in Q.index: continue
        mine = round(100 * (1 if r.向き == "買い" else -1) * (float(r.入る値段) - float(r.損切り)), 1); other = Q.at[r.id, "本当の直近の端の外までpips"]
        if other == "" or abs(mine - float(other)) > .05:
            x = S2[("e2", r.id)]["s6"] if r.形 == "e2" else tri[r.id]
            bad.append(dict(id=r.id, 形=r.形, 私の幅=mine, 設計者の幅=other, 私の目印の足=x["足"], 設計者の目印=Q.at[r.id, "目印"], 設計者の分=Q.at[r.id, "目印から入るまで分"], 入る時刻=r.入る時刻_utc, 組=r.組_合わせ))
    pd.DataFrame(bad, columns=["id", "形", "私の幅", "設計者の幅", "私の目印の足", "設計者の目印", "設計者の分", "入る時刻", "組"]).to_csv(TAB / "step_ei_vs_designer.csv", index=False)
    print("設計者の表と照らした", int(X[X.形 != "c"].id.isin(Q.index).sum()), "違う", len(bad), [(z["id"], z["私の幅"], z["設計者の幅"]) for z in bad[:8]])
    if not forms: return
    # ---- 比べる形 ----
    W3 = {}
    for k, w in W.items():
        z = S2[k]; sg, E = w["sg"], w["E"]
        W3[k] = dict(w, s6=None if z["s6"] is None else placed(sg, E, z["s6"]["新"]), s6b=None if z["s6b"] is None else placed(sg, E, z["s6b"]["新"]))
    linemain = None; counts = []
    for form in ("主", "k23", "e0", "e1", "s5", "s6b", "t7", "t9"):
        f = "主" if form == "k23" else form
        Wf = {k: dict(w, tp_今=w["tp_k23"]) for k, w in W3.items()} if form == "k23" else W3
        R, none = F.build(f, Wf, m, ev, main_ids)
        g = R[R.組_合わせ == "主"]; sg = np.where(g["向き"] == "買い", 1, -1); width = 100 * sg * (g["入る値段"].astype(float) - g["損切り"].astype(float))
        c_ = dict(形=form, 行=len(R), 主=len(g), 重ね=int((R.組_合わせ == "重ね").sum()), 落ちた=int((R.組_合わせ == DROP).sum()), 損切り幅の中央値=round(float(np.median(width)), 2),
                  利確幅の中央値=round(float(np.median(100 * sg * (g["利確"].astype(float) - g["入る値段"].astype(float)))), 2), 主で主にもある=int((g["主にもある場面か"] == OK).sum()),
                  主の最小の幅=round(float(width.min()), 2), 主で3pips未満=int((width < 3).sum()), 主の最大の倍率=float(g["倍率"].astype(float).max()), **none)
        counts.append(c_); print(c_)
        if form == "主": continue
        head = f"# 実験。観測専用 / 売買未使用。手順EI: 主(s6r)から {form} だけ変えた形(線の場面だけ)。主にもある場面か = step_dw6_main の主(三角を入れた組)にある線の行。勝ち負けは無い。作り方 code/step_ei.py。\n"
        (TAB / f"step_ef2_{form}.csv.gz").write_bytes(gzip.compress((head + R[OUT + ["主にもある場面か"]].to_csv(index=False)).encode(), mtime=0))
    pd.DataFrame(counts).to_csv(TAB / "step_ef2_counts.csv", index=False)
    mw = main.apply(lambda r: 100 * (1 if r.向き == "買い" else -1) * (float(r.入る値段) - float(r.損切り)), axis=1)
    print("dw6 の主: 最小の幅", round(float(mw.min()), 1), "3pips未満", int((mw < 3).sum()), "最大の倍率", float(main.倍率.max()), "真ん中の幅", round(float(mw.median()), 1))


def cut(k, n):
    W, S2 = computed(); m1, c, d = A.load(); S = F.scenes(); E_ = F.entries(); E2 = _load("eie2", "step_bj_e2.py")
    keys = sorted(W); pick = [keys[j] for j in np.random.RandomState(20270111).choice(len(keys), 30, replace=False)]; bad = []; mj = J.arrays(m1); m = arrays(m1)
    for e, i in pick[k::n]:
        x, G, B3, B2 = S[i]; Te = NS(E_[e][i][0]); ke = int(np.searchsorted(mj["t"], Te, "left"))
        mc = {kk: v[:ke + 1].copy() for kk, v in mj.items()}                   # 入る足は始値と時刻だけ残す
        for kk in ("bh", "bl", "bc", "ah", "al", "ac"): mc[kk][ke] = np.nan
        dc = V.cut_d(d, Te); assert all(dc.end[tf][-1] <= Te for tf in ("M5", "H1", "H4", "D", "W"))
        s = J.scene(dc, x, G, B3[i]); k0 = int(np.searchsorted(mc["t"], s["T"], "left"))
        if e == "e0": got_k = k0
        elif e == "e1": st, b = J.e1_find(dc, mc, s, k0); got_k = None if st != "入る" else b + 1
        else:
            st, b = E2.e2_find(dc, mc, s, k0)[:2]; got_k = k0 if st == "e0 の前にそろっていた" else b + 1 if st == "入る" else None
        diff = []
        if got_k != ke: diff.append("入る時刻")
        ms = {kk: v[:int(np.searchsorted(m["t"], Te, "left"))] for kk, v in m.items()}
        new = line_stops(ms, dc, s, Te)
        if new != S2[(e, i)]: diff.append("損切り")
        t = F.targets(dc, Te, s["sg"], W[(e, i)]["E"])
        if any(t[a] != W[(e, i)]["tp_" + a] for a in t): diff.append("利確")
        if diff: bad.append((e, i, diff))
    print("後の足を消して作り直し", len(pick[k::n]), "違い", len(bad), bad[:5])


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    a = sys.argv[1:]
    if a[0] == "stops": run_stops(int(a[1]), int(a[2]), float(a[3]))
    elif a[0] == "table": table()
    elif a[0] == "table2": table(True)
    elif a[0] == "cut": cut(int(a[1]), int(a[2]))
    else: _load("eipics", "step_ei_pics.py").main()      # pics [番号…]
