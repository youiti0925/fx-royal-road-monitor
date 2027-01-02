"""実験。観測専用 / READY通知不可 / 売買未使用。手順CY: 利確 = 入る値段より先の壁のうち一番近い物、で表を作り直す。入る所・損切りは変えない。勝ち負けは計算しない。
壁(入る時刻までに右側の足が閉じて決まった物だけ): 日足・週足の山谷(stops.dw_swings。K10 と同じ一覧)、越えられていない1時間足・4時間足・日足の山谷(日足は持っている全部の期間)と1時間足の小さい山谷
(step_ba3.pivots_alive。1時間足は 2022-02-11 より前の足も使う)、1円のキリ番(入る値段より先で、24時間の越えが2回未満の一番近い物)。
python -B step_cy_build.py walls / cut / table"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


V = _load("cyv", HERE / "code/step_cv_build.py"); ST = _load("cyst", HERE.parent / "v7_stops/code/stops.py")
np, pd, rd, NS, A, A3 = V.np, V.pd, V.rd, V.NS, V.A, V.A3
OK, NG, EPS = V.OK, V.NG, 5e-4
AV = A3.V; START = AV.start_of; read = V.read


def walls(d, T, sg, E, old_h1=True, old_d=True):  # K58
    """-> [(値段, 種類)] 入る値段 E より先の壁。old_h1=False は比べる用(1時間足を 2022-02-11 より後だけ)。"""
    AV.start_of = lambda d_, tf, n: 0 if (tf == "H1" and old_h1) or (tf == "D" and old_d) else START(d_, tf, n)   # D: 持っている日足の全部(終値で越えられていない物)
    try: got = [(p, src) for p, src, gone in A3.pivots_alive(d, T, sg) if not gone]
    finally: AV.start_of = START
    got += [(m["px"], m["name"]) for m in ST.dw_swings(d, T)]
    k = np.floor(E + EPS) + 1 if sg > 0 else np.ceil(E - EPS) - 1
    while A.crossings(d, T, float(k)) >= 2: k += sg
    got.append((float(k), "1円のキリ番"))
    return [(round(float(p), 3), s) for p, s in got if sg * (p - E) > EPS]


def nearest(W, sg):  # K57
    """-> (利確, 種類)。同じ値段の壁は種類を全部書く。"""
    p = min((w for w, _s in W), key=lambda w: sg * w)
    return p, "・".join(sorted({s for w, s in W if abs(w - p) < 1e-9}))


def old_daily(d, T, sg, E):
    """日足800本の窓より昔の、終値でまだ越えられていない日足の山谷(入る向きの先)。"""
    n = d.n_at("D", T); P = np.array(sorted(read.pivots(d, "D")[0 if sg > 0 else 1]), int); P = P[P < n - AV.LOOK["D"]]
    px = d.arr["D"][1 if sg > 0 else 2][P]; ok = sg * (px - E) > EPS; P, px = P[ok], px[ok]
    if not len(P): return []
    keep = ~AV.broken_mask(d, "D", T, P, px, sg); P, px = P[keep], px[keep]
    gone = A3.beyond_after(d, T, sg, "D", P, px, d.end["M5"][0]) if len(P) else []
    return [float(p) for p, g in zip(px, gone) if not g]


def candidates():
    """入る形の候補すべて: e2 で入って損切りが置ける線の行 + 三角(主の条件)。"""
    e2 = rd("step_bj_e2.csv.gz").set_index("id"); S = rd("step_cv_stops.csv.gz"); pre = rd("step_bj_pre.csv.gz").set_index("id")
    out = [dict(id=r.id, form="e2", side=pre.side[r.id], t=e2.e2_t[r.id], E=float(e2.e2_px[r.id]), stop=float(r.stop_s6)) for r in S.itertuples() if r.stop_s6 != ""]
    y = rd("step_bl_tri.csv.gz")
    y = y[(y.id == y.c_break_key_first) & (y.c_status == "抜けた") & (y.c_after_apex == NG) & (y.pre_broken == NG) & (y.c_stop_ok == "置ける")]
    out += [dict(id=r.id, form="c", side="買い" if r.c_side == "上" else "売り", t=r.c_entry_t, E=float(r.c_entry_px), stop=float(r.c_stop_px)) for r in y.itertuples()]
    return out


def run_walls():
    m1, c, d = A.load(); out = []
    for q in candidates():
        sg = 1 if q["side"] == "買い" else -1; T = NS(q["t"]); E = q["E"]
        W = walls(d, T, sg, E); tp, kind = nearest(W, sg); tp_cut, _k = nearest(walls(d, T, sg, E, old_h1=False), sg); tp_d, _k = nearest(walls(d, T, sg, E, old_d=False), sg)
        out.append(dict(id=q["id"], form=q["form"], side=q["side"], entry_t=q["t"], entry_px=E, stop=q["stop"], target=tp, target_kind=kind, target_h1_from_only=tp_cut, target_old_d_none=tp_d))
    R = pd.DataFrame(out)
    V.put(R, "step_cy_walls.csv.gz", "手順CY: 候補すべての新しい利確。作り方 code/step_cy_build.py。")
    print("候補", len(R), R.form.value_counts().to_dict(), "古い1時間足で利確が変わる行", int((R.target.astype(float) != R.target_h1_from_only.astype(float)).sum()),
          "昔の日足で利確が変わる行", int((R.target.astype(float) != R.target_old_d_none.astype(float)).sum()))


def cut():
    m1, c, d = A.load(); R = rd("step_cy_walls.csv.gz"); bad = []
    pick = [R.iloc[int((j + .5) * len(R) / 200)] for j in range(200)] + [R.iloc[k] for k in np.flatnonzero(R.target_old_d_none != R.target)]
    for r in pick:
        sg = 1 if r.side == "買い" else -1; T = NS(r.entry_t)
        dc = V.cut_d(d, T); assert all(dc.end[tf][-1] <= T for tf in ("M5", "H1", "H4", "D", "W"))
        tp, kind = nearest(walls(dc, T, sg, float(r.entry_px)), sg)
        if abs(tp - float(r.target)) > 1e-6 or kind != r.target_kind: bad.append((r.id, tp, r.target))
    print("後の足を切って", len(pick), "行(200+昔の日足で利確が変わる行)で違い", len(bad), bad[:6])


def table():
    W = rd("step_cy_walls.csv.gz").set_index("id"); old = rd("step_cv_trades.csv.gz"); o_ = old.set_index("id")
    e2 = rd("step_bj_e2.csv.gz").set_index("id")
    sg = W.side.map({"買い": 1, "売り": -1}); E = W.entry_px.astype(float); tp = W.target.astype(float); st = W.stop.astype(float)
    risk = (100 * sg * (E - st)).round(1); gain = (100 * sg * (tp - E)).round(1); ok = (risk > 0) & (gain / risk >= 2 - 1e-9)
    live = set(old.id[old.CV != "落ちた"]); added = sorted(set(W.index[ok]) - set(old.id))
    print("新しく入る行", len(added), "落ちた行のうち戻る行", len(set(W.index[ok]) & (set(old.id) - live)))
    assert not (set(W.index[ok]) & (set(old.id) - live)) and all(W.form[i] == "e2" for i in added)
    # 増える行の訳: 前の利確が入る値段の後ろ(もう過ぎた値段)だったか
    t10 = rd("step_ba5_t10.csv.gz").set_index("id")
    behind = [i for i in added if t10.t10_px[i] != "" and sg[i] * (float(t10.t10_px[i]) - E[i]) <= 1e-9]
    print("増える行のうち前の利確が入る値段の後ろ", len(behind), "/", len(added))
    t10n = t10.copy()
    for i in W.index[W.form == "e2"]: t10n.at[i, "t10_px"] = W.target[i]; t10n.at[i, "t10_src"] = W.target_kind[i]
    new_rows = V.table(t10n).set_index("id", drop=False).loc[added]          # 増える行の列は手順CVと同じ作り方
    new_rows["t10_src"] = t10.t10_src.reindex(added).values

    R = pd.concat([old, new_rows[old.columns]], ignore_index=True)
    R["利確_old"] = [o_["利確"].get(i, t10.t10_px.get(i, "")) for i in R.id]
    R["倍率_old2"] = [o_["倍率"].get(i, "") for i in R.id]
    cy, kind = [], []
    for n, i in enumerate(R.id):
        if i not in W.index:                                                    # 損切りが置けない等(表には無いはず)
            raise AssertionError(i)
        s = 1 if R.at[n, "向き"] == "買い" else -1; px = float(R.at[n, "入る値段"]); tpn = float(W.target[i]); sp = float(R.at[n, "スプレッド"])
        assert abs(float(R.at[n, "損切り"]) - float(W.stop[i])) < 1e-6 and abs(px - E[i]) < 1e-6, i
        rk, gn, rr = V.ratio(s, px, float(W.stop[i]), tpn)
        R.at[n, "利確"] = str(tpn); R.at[n, "倍率"] = str(round(rr, 2)); R.at[n, "rr"] = str(float(np.round(rr, 2)))
        spk = OK if gn > 0 and gn - sp >= 2 * (rk + sp) - 1e-9 else NG
        R.at[n, "spread_rr"] = str(float(np.round((gn - sp) / (rk + sp), 3))) if gn > 0 else ""; R.at[n, "spread_K56"] = spk; R.at[n, "K56_spread"] = spk
        R.at[n, "利確_pips"] = str(round(100 * s * (tpn - px), 1)); R.at[n, "利確100pips超"] = OK if round(100 * s * (tpn - px), 1) > 100 else NG
        kind.append(W.target_kind[i]); cy.append("増えた" if i in added else "前から" if i in live and ok[i] else "落ちた")
    R["利確の種類"] = kind; R["CY"] = cy

    # 持っているか(残る行だけで作り直す)
    CF = _load("cycf", HERE / "code/step_cf_held.py"); N = CF.N
    ev = rd("step_bn_events.csv.gz").set_index("id"); m1 = A.load()[0]
    q = R[R.CY != "落ちた"].merge(ev[["brk_t", "line_tf", "line_key", "entry_t"]], left_on="id", right_index=True, how="left", validate="1:1")
    assert (q["入る時刻_utc"] == q.entry_t).all()
    U = pd.DataFrame(dict(id=q.id, side=q["向き"], t=q.entry_t, e2_t="", tf_rank=q.line_tf.map(N.TFRANK), brk_t=q.brk_t, line_key=q.line_key, src="行",
                          e2_status="入る", e2_px=q["入る値段"], stop=q["損切り"].astype(str), tp=q["利確"].astype(str))).reset_index(drop=True)
    mm = dict(t=m1.t.values.astype("datetime64[ns]"), bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
    H = N.holding(mm, U); assert ((H.held_same_side == "○") | (H.opens == "○")).all()
    held = dict(zip(U.id, H.held_same_side))
    R["held_main_old"] = [o_.held_main.get(i, "") for i in R.id]
    R["held_main"] = [held.get(i, "") for i in R.id]
    R["数える組"] = ["落ちた(数えない)" if i not in held else "主" if held[i] == "×" else "重ね" for i in R.id]
    # K10_old: K10(場面の値段から 3ATR の中に壁が無い)に、800本より昔のまだ越えられていない日足の山谷を足すと答えが変わる行だけ ×
    d = A.load()[2]; ba = pd.concat([rd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    pre = rd("step_bj_pre.csv.gz").set_index("id"); bl = rd("step_bl_tri.csv.gz").set_index("id"); k10old = []
    for r_ in R.to_dict("records"):
        i = r_["id"]; s_ = 1 if r_["向き"] == "買い" else -1
        if r_["形"] == "e2": T_, E_, tf = NS(pre.time_utc[i]), float(ba.entry[i]), ba.tf[i]
        else: T_, E_, tf = NS(r_["入る時刻_utc"]), float(r_["入る値段"]), bl.tf[i]
        w = old_daily(d, T_, s_, E_); a = float(d.X["atr"][tf][d.n_at(tf, T_) - 1 - d.off.get(tf, 0)])
        k10old.append(NG if r_["K10"] == OK and w and min(s_ * (p - E_) for p in w) <= 3 * a + 1e-9 else "")
    R["K10_old"] = k10old
    print("K10_old で答えが変わる行", sum(v != "" for v in k10old))
    # またいだ回数(記録だけ。外さない)と、増えた行が前の利確をどれだけ過ぎて入るか
    d = A.load()[2]
    R["利確_またぎ回数24h"] = [A.crossings(d, NS(t_), float(p_)) for t_, p_ in zip(R["入る時刻_utc"], R["利確"])]
    past_p, past_a = [], []
    for r_ in R.to_dict("records"):
        if r_["CY"] != "増えた": past_p.append(""); past_a.append(""); continue
        s_ = 1 if r_["向き"] == "買い" else -1; T_ = NS(r_["入る時刻_utc"]); g = s_ * (float(r_["入る値段"]) - float(r_["利確_old"]))
        past_p.append(round(100 * g, 1)); past_a.append(round(g / float(d.X["atr"]["M5"][d.n_at("M5", T_) - 1]), 2))
    R["前の利確を過ぎた_pips"], R["前の利確を過ぎた_ATR"] = past_p, past_a
    x = pd.to_numeric(R["前の利確を過ぎた_ATR"], errors="coerce").dropna(); y = pd.to_numeric(R["前の利確を過ぎた_pips"], errors="coerce").dropna()
    print("増えた行: 過ぎた pips まん中・最大", y.median(), y.max(), " ATR比 まん中・最大", x.median(), x.max())
    V.put(R, "step_cy_trades.csv.gz", "手順CY: step_cv_trades の列 + CY・利確_old・倍率_old2・利確の種類。利確は入る値段より先の一番近い壁。K47・K50・K56・K57 の列は作り直し前(増えた行は仮)。")
    chg = R[(R.CY != "前から") | (R["利確"].astype(float) != pd.to_numeric(R["利確_old"], errors="coerce")) | (R.held_main != R.held_main_old)]
    chg = chg[~((chg.CY == "落ちた") & (chg.CV == "落ちた"))]
    chg[["id", "形", "CY", "利確_old", "利確", "利確の種類", "倍率_old2", "倍率", "held_main_old", "held_main", "数える組"]].to_csv(V.TAB / "step_cy_changed.csv", index=False)
    d = R[(R.CY == "前から")]; mv = (d["利確"].astype(float) - d["利確_old"].astype(float)) * d["向き"].map({"買い": 1, "売り": -1})
    print("表", len(R), R.CY.value_counts().to_dict(), R["数える組"].value_counts().to_dict())
    print(R.groupby(["CY", "形"]).size().to_dict()); print(R.groupby(["数える組", "形"]).size().to_dict())
    print("残った行で利確が近く", int((mv < -1e-6).sum()), "同じ", int((mv.abs() <= 1e-6).sum()), "遠く", int((mv > 1e-6).sum()), "changed", len(chg))
    h1 = W.index[W.target.astype(float) != W.target_h1_from_only.astype(float)]
    print("古い1時間足で利確が変わる: 候補", len(h1), "表の行", R[R.id.isin(h1)].CY.value_counts().to_dict(), list(h1))


if __name__ == "__main__":
    dict(walls=run_walls, cut=cut, table=table)[sys.argv[1]]()
