"""手順RC2:追記 16 の比べる形(s5・s6b・t7・t9・円の節目の別の数え方・e0・e1)の入る所・損切り・利確を、今の主の表(step_dw7_main)の決まりで作り直す。
勝ち負けは作らない。部品は主を作った関数を呼ぶ:損切り = step_ei.line_stops(A3.swing_stop + D69 の repair)、利確 = step_ef.targets(壁)、
週足の壁の直し = step_dw6_k10.old_weeks(step_fe と同じ置き直し)、2 倍 = step_ei.ratio、入る所 = step_ef.entries。
s5 の D69:目印が山谷の物(右の肩・戻りの端)だけ、目印の 5 分足を値段で探して step_ei.repair を通す(線が元の物は目印が山谷でないので直さない)。
使い方(リポジトリの根で):python -B step_rc2_forms.py build 秒 | tri | table | cut 秒 | hand | pics"""
import gzip, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/rc2")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


EI = _load("rc2ei", "step_ei.py"); F, J, A, np, pd, rd, NS = EI.F, EI.J, EI.A, EI.np, EI.pd, EI.rd, EI.NS
K = _load("rc2k", "step_dw6_k10.py"); CY = K._load("rc2cy", "step_cy_build.py")
FORMS = ("s5", "s6b", "t7", "t9", "円の節目", "e0", "e1")
TP = {"t7": "t7", "t9": "t9", "円の節目": "k23"}
SWING_S5 = ("右の肩(底)の1pip外", "戻りの端の外")
PX = 6e-4


def main_rows():
    M = rd("step_dw7_main.csv.gz"); M = M[M["組_合わせ"] == "主"]
    return M


def weekly(d, T, sg, E, tp):
    """200 本より昔の週足の山谷が今の利確より手前にあれば、そこに置き直す(step_fe.newtp と同じ)。tp = (値段, 種類) か None"""
    L = [round(float(p), 3) for p, _q in K.old_weeks(CY, d, T, sg, E) if sg * (p - E) > 5e-4]
    if tp is None: return tp
    L = [p for p in L if sg * (tp[0] - p) > 5e-4]
    return (min(L, key=lambda p: sg * p), "週足の山谷") if L else tp


def targets(d, T, sg, E):
    return {k: weekly(d, T, sg, E, v) for k, v in F.targets(d, T, sg, E).items()}


def s5_stop(d, m, s, b2, Te):
    """-> (D69 の後の値段, 前の値段, 種類, 目印の足が見つかったか)"""
    sg = s["sg"]; src = b2["s5_src"]
    if b2["s5_ok"] != "置ける": return None, None, src, ""
    old = float(b2["s5_px"])
    if src not in SWING_S5: return old, old, src, "目印は山谷でない(線)"
    mark = old + sg * .01; n = d.n_at("M5", s["T"]); x = d.arr["M5"][2 if sg > 0 else 1][:n]
    # 戻りの端は、step_ba_table の s2 と同じ範囲(線に触れた後の足)の中だけで探す。右の肩は、場面の時刻より前で一番新しい同じ値の 5 分足
    jt = int(np.searchsorted(d.end["M5"], np.datetime64(s["r"].after_touch_t, "ns"), "left")) if src == "戻りの端の外" else 0
    q = jt + np.flatnonzero(np.abs(x[jt:] - mark) < PX)
    if not len(q): return old, old, src, "目印の足が見つからない"
    return EI.repair(m, d, sg, int(q[-1]), Te)["新"], old, src, "直しを通した"


def pieces(d, m, i, S, E_, row):
    """1 場面の部品。row = 主の表の行(線の場面)。"""
    x, G, B3, B2 = S[i]; s = J.scene(d, x, G, B3[i]); o = {}
    for e in ("e2", "e0", "e1"):
        if e == "e2": T, E = NS(row["入る時刻_utc"]), float(row["入る値段"])
        elif i in E_[e]: T, E = NS(E_[e][i][0]), float(E_[e][i][1])
        else: o[e] = None; continue
        z = EI.line_stops(m, d, s, T)
        o[e] = dict(T=str(T)[:16], E=E, s6=None if z["s6"] is None else z["s6"]["新"], s6b=None if z["s6b"] is None else z["s6b"]["新"], tp=targets(d, T, s["sg"], E))
        if e == "e2": o["s5"] = s5_stop(d, m, s, B2[i], T)
    return o


def build(sec):
    m1, c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"; m = EI.arrays(m1); S = F.scenes(); E_ = F.entries(); t0 = time.time()
    p = WORK / "p.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; M = main_rows()
    for r in M.to_dict("records"):
        i = r["id"]
        if i in done: continue
        if time.time() - t0 > sec: break
        if r["形"] == "e2": done[i] = pieces(d, m, i, S, E_, r)
        else:
            T, E, sg = NS(r["入る時刻_utc"]), float(r["入る値段"]), 1 if r["向き"] == "買い" else -1
            done[i] = dict(e2=dict(T=str(T)[:16], E=E, tp=targets(d, T, sg, E)))
    p.write_bytes(pickle.dumps(done)); print("部品", len(done), "/", len(M), f"{time.time() - t0:.0f}秒")


def s5():
    """部品の表の s5 だけ作り直す。"""
    m1, c, d = A.load(); m = EI.arrays(m1); S = F.scenes(); p = WORK / "p.pkl"; done = pickle.loads(p.read_bytes())
    for i, w in done.items():
        if "s5" not in w: continue
        x, G, B3, B2 = S[i]; s = J.scene(d, x, G, B3[i]); w["s5"] = s5_stop(d, m, s, B2[i], NS(w["e2"]["T"]))
    p.write_bytes(pickle.dumps(done)); print("s5 済み", len(done))


def tri():
    m1, c, d = A.load(); (WORK / "tri.pkl").write_bytes(pickle.dumps(EI.tri_stops(d, m1))); print("三角の損切り 済み")


def placed(sg, E, st):
    return None if st is None else EI.placed(sg, E, st)


def make(r, w):
    """-> 7 形の行"""
    sg = 1 if r["向き"] == "買い" else -1; out = []
    main = dict(入る時刻_utc=r["入る時刻_utc"][:16], 入る値段=float(r["入る値段"]), 損切り=float(r["損切り"]), 利確=float(r["利確"]))
    for f in FORMS:
        o = dict(main); why = ""; before = ""
        if f in ("s5", "s6b", "e0", "e1") and r["形"] != "e2": why = {"s5": "三角には s5 の決まりが無い(線の種類で決める物)", "s6b": "三角には s6b の決まりが無い(作った関数は線だけ)"}.get(f, "三角には e0・e1 が無い")
        elif f == "s5":
            new, old, src, note = w["s5"]; st = placed(sg, o["入る値段"], new); before = "" if old is None else old
            why = "" if st is not None else "損切りが置けない(入る値段の反対側に無い)"; o["損切り"] = st
        elif f == "s6b":
            st = placed(sg, o["入る値段"], w["e2"]["s6b"]); why = "" if st is not None else "損切りが置けない(抜けた足より前の山谷が無い・反対側に無い)"; o["損切り"] = st
        elif f in TP:
            t = w["e2"]["tp"][TP[f]]; why = "" if t else "利確の壁が無い"; o["利確"] = t[0] if t else None
        else:
            z = w[f]
            if z is None: why = f"{f} では入らない"; o = dict.fromkeys(main)
            else:
                st = placed(sg, z["E"], z["s6"]); t = z["tp"]["今"]; o = dict(入る時刻_utc=z["T"], 入る値段=z["E"], 損切り=st, 利確=t[0] if t else None)
                why = "損切りが置けない" if st is None else "" if t else "利確の壁が無い"
        full = not why
        ok = ""
        if full:
            assert sg * (o["入る値段"] - o["損切り"]) > 0 and sg * (o["利確"] - o["入る値段"]) > 0, (r["id"], f, o)
            ok = "○" if EI.ratio(sg, o["入る値段"], o["損切り"], o["利確"])[1] else "×"
        diff = [] if not full else [k for k in main if (o[k] != main[k] if k == "入る時刻_utc" else abs(o[k] - main[k]) > 5e-4)]
        out.append(dict(id=r["id"], 形=f, 向き=r["向き"], 入る時刻_utc=o["入る時刻_utc"], 入る値段=o["入る値段"], 損切り=o["損切り"], 利確=o["利確"], **{"2倍以上": ok}, 主と違う所="・".join(diff), 作れない理由=why, s5の直し前の損切り=before if f == "s5" else ""))
    return out


def table():
    done = pickle.loads((WORK / "p.pkl").read_bytes()); M = main_rows(); tri_ = pickle.loads((WORK / "tri.pkl").read_bytes()); assert len(done) == len(M)
    # (a) 同じ作り方で主を作り直す
    bad = []
    for r in M.to_dict("records"):
        i = r["id"]; sg = 1 if r["向き"] == "買い" else -1; w = done[i]["e2"]; E = float(r["入る値段"])
        st = placed(sg, E, w["s6"] if r["形"] == "e2" else tri_[i]["新"]); tp = w["tp"]["今"]
        if st is None or abs(st - float(r["損切り"])) > 5e-4: bad.append((i, "損切り", st, r["損切り"]))
        if tp is None or abs(tp[0] - float(r["利確"])) > 5e-4: bad.append((i, "利確", tp, r["利確"]))
    E_ = F.entries(); te = sum(1 for r in M.to_dict("records") if r["形"] == "e2" and (E_["e2"][r["id"]][0][:16] != r["入る時刻_utc"][:16] or abs(float(E_["e2"][r["id"]][1]) - float(r["入る値段"])) > 5e-4))
    print("(a) 主の作り直し", len(M), "行: 損切り・利確の違い", len(bad), bad[:6], "入る所の違い(線)", te)
    X = pd.DataFrame([o for r in M.to_dict("records") for o in make(r, done[r["id"]])])
    head = "# 実験。観測専用 / 売買未使用。手順RC2: 比べる形の値段(step_dw7_main の主 1,693 行)。勝ち負けは無い。作り方 code/step_rc2_forms.py。\n"
    (TAB / "step_rc2_forms.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    for f in FORMS:
        g = X[X["形"] == f]; print(f, "作れた", int((g.作れない理由 == "").sum()), "作れない", g.作れない理由[g.作れない理由 != ""].value_counts().to_dict(), "2倍", int((g["2倍以上"] == "○").sum()), "違う所", g.主と違う所.value_counts().to_dict())
    notes = pd.Series([f"{w['s5'][2]}|{w['s5'][3]}" for w in done.values() if "s5" in w]).value_counts().to_dict(); print("s5 の内訳", notes)
    s5 = X[(X["形"] == "s5") & (X.作れない理由 == "")]; print("s5 を D69 で直した行", int((abs(s5.損切り.astype(float) - s5.s5の直し前の損切り.astype(float)) > 5e-4).sum()))
    # e0・e1 の入る所が e2 と同じ時は、損切り・利確も主と同じはず
    M_ = M.set_index("id")
    for f in ("e0", "e1"):
        g = X[(X["形"] == f) & (X.作れない理由 == "")]; s = g[g.入る時刻_utc.values == M_.loc[g.id, "入る時刻_utc"].str[:16].values]
        print(f, "入る時刻が主と同じ", len(s), "そのうち損切り・利確が違う", int(s.主と違う所.str.contains("損切り|利確").sum()))
    # ef(前の決まり)との違い
    for f, n in (("t7", "t7"), ("t9", "t9"), ("円の節目", None)):
        old = rd(f"step_ef2_{n or 'k23'}.csv.gz").set_index("id"); g = X[(X["形"] == f)].set_index("id"); k = g.index.intersection(old.index)
        print(f, "step_ef2 と利確が違う", int((abs(g.loc[k, "利確"].astype(float) - old.loc[k, "利確"].astype(float)) > 5e-4).sum()), "/", len(k))
    for f in ("e0", "e1", "s6b", "s5"):
        old = rd(f"step_ef2_{f}.csv.gz").set_index("id"); g = X[(X["形"] == f) & (X.作れない理由 == "")].set_index("id"); k = g.index.intersection(old.index)
        print(f, "step_ef2 と違う: 損切り", int((abs(g.loc[k, "損切り"].astype(float) - old.loc[k, "損切り"].astype(float)) > 5e-4).sum()), "利確", int((abs(g.loc[k, "利確"].astype(float) - old.loc[k, "利確"].astype(float)) > 5e-4).sum()), "/", len(k))


def cut(sec):
    """(c) 入る時刻より後の足を消して、同じ値になるか。30 行(線 28・三角 2)。"""
    t0 = time.time(); done = pickle.loads((WORK / "p.pkl").read_bytes()); M = main_rows(); m1, c, d = A.load(); S = F.scenes(); E_ = F.entries(); mj = J.arrays(m1); m = EI.arrays(m1)
    V = _load("rc2v", "step_cv_build.py"); E2 = _load("rc2e2", "step_bj_e2.py")
    rs = np.random.RandomState(20270112); pick = list(rs.choice(M.id[M["形"] == "e2"], 28, replace=False)) + list(rs.choice(M.id[M["形"] != "e2"], 2, replace=False))
    p = WORK / "cut.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}; R = M.set_index("id", drop=False)
    for i in pick:
        if i in got: continue
        if time.time() - t0 > sec: break
        r = R.loc[i]; bad = []
        for e in ("e2", "e0", "e1"):
            w = done[i].get(e)
            if not w: continue
            T = NS(w["T"]); dc = V.cut_d(d, T); assert all(dc.end[tf][-1] <= T for tf in ("M5", "H1", "H4", "D", "W"))
            sg = 1 if r["向き"] == "買い" else -1
            if targets(dc, T, sg, w["E"]) != w["tp"]: bad.append((e, "利確"))
            if r["形"] != "e2": continue
            x, G, B3, B2 = S[i]; s = J.scene(dc, x, G, B3[i]); ms = {k: v[:int(np.searchsorted(m["t"], T, "left"))] for k, v in m.items()}
            z = EI.line_stops(ms, dc, s, T)
            if tuple(None if z[n] is None else z[n]["新"] for n in ("s6", "s6b")) != (w["s6"], w["s6b"]): bad.append((e, "損切り"))
            if e == "e2" and s5_stop(dc, ms, s, B2[i], T) != done[i]["s5"]: bad.append((e, "s5"))
            ke = int(np.searchsorted(mj["t"], T, "left")); mc = {k: v[:ke + 1].copy() for k, v in mj.items()}
            for k in ("bh", "bl", "bc", "ah", "al", "ac"): mc[k][ke] = np.nan
            k0 = int(np.searchsorted(mc["t"], s["T"], "left"))
            if e == "e0": at = k0
            elif e == "e1": st, b = J.e1_find(dc, mc, s, k0); at = None if st != "入る" else b + 1
            else:
                st, b = E2.e2_find(dc, mc, s, k0)[:2]; at = k0 if st == "e0 の前にそろっていた" else b + 1 if st == "入る" else None
            if at != ke: bad.append((e, "入る時刻"))
        got[i] = bad
    p.write_bytes(pickle.dumps(got)); print("(c) 後の足を消して作り直し", len(got), "/", len(pick), "違う行", sum(bool(v) for v in got.values()), {k: v for k, v in got.items() if v})


def raw():
    m1 = A.load()[0]; return m1.set_index("t")


def forms_table():
    return pd.read_csv(TAB / "step_rc2_forms.csv.gz", comment="#", dtype=str, keep_default_na=False)


def hand():
    """(b) 表の値を、生の 1 分足だけで別にたどる(7 形 × 2 場面)。主の関数は呼ばない。"""
    X = forms_table(); m = raw(); rs = np.random.RandomState(20270113)
    bars = {k: m.resample(r, label="left", closed="left").agg({"BidHigh": "max", "BidLow": "min"}).dropna() for k, r in (("5分", "5min"), ("1時間", "1h"), ("4時間", "4h"), ("日", "1D"))}
    for f in FORMS:
        g = X[(X["形"] == f) & (X.作れない理由 == "") & (X.主と違う所 != "")]
        if f == "s5": g = g[abs(g.損切り.astype(float) - pd.to_numeric(g.s5の直し前の損切り)) > 5e-4]      # D69 で直った行をたどる
        for _n, r in g.iloc[rs.choice(len(g), 2, replace=False)].iterrows():
            sg = 1 if r.向き == "買い" else -1; T = pd.Timestamp(r.入る時刻_utc); E, st, tp = float(r.入る値段), float(r.損切り), float(r.利確)
            o = m.loc[T, "AskOpen" if sg > 0 else "BidOpen"]
            b = bars["5分"]; b = b[(b.index < T) & (b.index >= T - pd.Timedelta(days=5))]; col = "BidLow" if sg > 0 else "BidHigh"
            mark = (float(r.s5の直し前の損切り) if f == "s5" else st) + sg * .01
            hit = b.index[abs(b[col] - mark) < PX]
            if len(hit):
                after = m[(m.index >= hit[-1]) & (m.index < T)][col]; ext = after.min() if sg > 0 else after.max()
                stop_txt = f"目印 {mark:.3f}({str(hit[-1])[5:16]} の5分足)、その後入る前の端 {ext:.3f} = " + ('越えていない' if sg * (ext - mark) > -PX else f'越えている → 端の1pip外 {ext - sg * .01:.3f}')
            else: stop_txt = "5分足に同じ値の目印なし(線が元)"
            col2 = "BidHigh" if sg > 0 else "BidLow"
            if abs(tp - round(tp)) < 1e-9: tp_txt = "利確は1円の節目"
            else:
                found = []
                for tf in ("日", "4時間", "1時間"):
                    y = bars[tf]; y = y[y.index + pd.Timedelta(hours={"日": 24, "4時間": 4, "1時間": 1}[tf]) <= T]; q = y.index[abs(y[col2] - tp) < PX]
                    if len(q):
                        later = m[(m.index >= q[-1] + pd.Timedelta(hours={"日": 24, "4時間": 4, "1時間": 1}[tf])) & (m.index < T)][col2]
                        far = (later.max() if sg > 0 else later.min()) if len(later) else None
                        found.append(f"{tf}足 {str(q[-1])[5:16]} の{'高値' if sg > 0 else '安値'}と一致、その後の端 {'なし' if far is None else f'{far:.3f}'}"); break
                tp_txt = found[0] if found else "持っている1分足の1時間・4時間・日足に同じ値なし(週足・昔の山谷)"
            print(f"{f} {r.id} {r.向き} {r.入る時刻_utc} 入る {E:.3f}(1分足の始値 {o:.3f}{'=' if abs(o - E) < PX else ' 違う'}) 損切り {st:.3f} {stop_txt} | 利確 {tp:.3f} {tp_txt} | 2倍 {r['2倍以上']} (幅 {100 * sg * (E - st):.1f}/{100 * sg * (tp - E):.1f})")


def pics():
    sys.path.insert(0, str(ROOT / "scripts"))
    import picture_gate
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "IPAGothic"
    X = forms_table(); m = raw(); M = main_rows().set_index("id")
    full = X.groupby("id").apply(lambda g: (g.作れない理由 == "").sum(), include_groups=False)
    vary = X[X.作れない理由 == ""].groupby("id").apply(lambda g: g.損切り.nunique() + g.利確.nunique() + g.入る時刻_utc.nunique(), include_groups=False)
    line = [i for i in vary.sort_values(ascending=False, kind="stable").index if full[i] == 7 and M.at[i, "形"] == "e2"]
    trir = [i for i in vary.sort_values(ascending=False, kind="stable").index if M.at[i, "形"] != "e2"]
    for n, i in enumerate((line[0], line[len(line) // 3], trir[0]), 1):
        r = M.loc[i]; sg = 1 if r["向き"] == "買い" else -1
        rows = [dict(形="主", 入る時刻_utc=r["入る時刻_utc"][:16], 入る値段=r["入る値段"], 損切り=r["損切り"], 利確=r["利確"], 作れない理由="")] + X[X.id == i].to_dict("records")
        prices = [float(o[k]) for o in rows if not o["作れない理由"] for k in ("入る値段", "損切り", "利確")]
        fig, axes = plt.subplots(2, 4, figsize=(16, 8.5), sharey=True)
        for ax, o in zip(axes.ravel(), rows):
            if o["作れない理由"]:
                ax.set_title(o["形"] + ":無い", fontsize=11); ax.text(.5, .5, o["作れない理由"], ha="center", va="center", transform=ax.transAxes, fontsize=9, wrap=True); ax.set_xticks([]); continue
            T = pd.Timestamp(o["入る時刻_utc"]); E, st, tp = (float(o[k]) for k in ("入る値段", "損切り", "利確"))
            b = m[(m.index < T.floor("15min")) & (m.index >= T - pd.Timedelta(days=4))].resample("15min").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna().tail(80)
            for k, q in enumerate(b.itertuples()):
                col = "#c33" if q.BidClose >= q.BidOpen else "#36c"; ax.plot([k, k], [q.BidLow, q.BidHigh], color=col, lw=.7); ax.plot([k, k], [q.BidOpen, q.BidClose], color=col, lw=2.6)
            for v, lab, col in ((E, picture_gate.entry_label(sg, E, st, tp), "black"), (st, "損切り", "#e07000"), (tp, "利確", "#008000")):
                ax.axhline(v, color=col, lw=1.2, ls="--" if lab != "利確" else "-"); ax.text(len(b) + 1, v, f"{lab}\n{v:.3f}", color=col, fontsize=8, va="center")
            ax.set_xlim(-1, len(b) + 22); ax.set_title(f"{o['形']} {str(T)[5:16]}\n" + picture_gate.headline(sg, E, st, tp).replace("(", "\n(", 1), fontsize=9)
            prices += [float(b.BidLow.min()), float(b.BidHigh.max())]; ax.set_xticks([])
        lo, hi = min(prices), max(prices); axes[0, 0].set_ylim(lo - (hi - lo) * .12, hi + (hi - lo) * .12)
        fig.suptitle(f"{i} {r['向き']}({'三角' if r['形'] != 'e2' else '線'}) 比べる形の値段(15分足。入る時刻より前の足だけ。勝ち負けは描かない)", fontsize=13); fig.tight_layout()
        d_ = ROOT / "docs/research/v7_scenes/step_rc"; p = d_ / f"RC2_0{n}.png"; v = 1
        while p.exists(): v += 1; p = d_ / f"RC2_0{n}_v{v}.png"
        fig.savefig(p, dpi=85); plt.close(fig); print(p, i, p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); a = sys.argv[1:]
    if a[0] in ("build", "cut"): {"build": build, "cut": cut}[a[0]](float(a[1]))
    else: {"s5": s5, "tri": tri, "table": table, "hand": hand, "pics": pics}[a[0]]()
