"""実験。観測専用 / READY通知不可 / 売買未使用。手順CF-1: 「同じ向きの分を前から持っているか」を、数える表(step_bp_main.csv の 2,483 行)だけで作り直す。
勝ち負けは計算しない(step_bn_events.holding と同じで、前の分が損切りか利確に届いた時刻だけを見る)。同じ分なら 線の足が大きい → 先に抜けた → id。
出力: tables/step_cf_held.csv(数える表の行)、tables/step_cf_excluded.csv(step_bn_events では持つ側に入るが、数える表に無い行とその訳)。
  python3 -B step_cf_held.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7cfbn", HERE / "code/step_bn_events.py")
N = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(N)
ENTER = ("入る", "e0 の前にそろっていた")          # step_bj_e2.ENTER と同じ
np, pd, TAB, read, gate = N.np, N.pd, N.TAB, N.read_tab, N.gate
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CF: {}勝ち負けは計算していない。\n"


def put(df, name, what):
    (TAB / name).write_text(HEAD.format(what)); df.to_csv(TAB / name, mode="a", index=False)


def main():
    P = read("step_bp_main.csv"); E = read("step_bn_events.csv.gz")
    assert P.id.is_unique and E.id.is_unique
    q = P.merge(E[["id", "brk_t", "line_tf", "line_key", "entry_t", "side", "held_same_side_with_tri"]], on="id", how="left", suffixes=("", "_ev"), validate="1:1")
    assert q.brk_t.notna().all() and (q["入る時刻_utc"] == q.entry_t).all() and (q.side == q.side_ev).all()
    U = pd.DataFrame(dict(id=q.id, side=q.side, t=q.entry_t, e2_t="", tf_rank=q.line_tf.map(N.TFRANK), brk_t=q.brk_t, line_key=q.line_key,
                          src="行", e2_status="入る", e2_px=q["入る値段"], stop=q["損切り"], tp=q["利確"]))
    m1 = N.A.load()[0]
    m = dict(t=m1.t.values.astype("datetime64[ns]"), bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float),
             ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
    H = N.holding(m, U)
    assert ((H.held_same_side == "○") | (H.opens == "○")).all(), "持っていないのに入らない行がある"
    R = pd.DataFrame(dict(id=q.id, held_main=H.held_same_side, held_main_from_id=H.held_from_id, held_before_cf=q.held_same_side_with_tri))
    put(R, "step_cf_held.csv", "数える表の行だけで作った「持っているか」held_main。held_before_cf は前の列。")
    print("held_main", R.held_main.value_counts().to_dict(), "前の列と違う", int((R.held_main != R.held_before_cf).sum()), R[R.held_main != R.held_before_cf].values.tolist()[:12])

    # 後の足を消して作り直す(30 行)
    order = U.sort_values(["t", "id"]).index; bad = []
    for j in range(30):
        i = order[int((j + .5) * len(U) / 30)]; T = np.datetime64(U.t[i], "ns"); ke = int(np.searchsorted(m["t"], T, "left"))
        W = U[U.t <= U.t[i]].reset_index(drop=True); h = N.holding({k: v[:ke] for k, v in m.items()}, W)
        if h.held_same_side.iat[list(W.id).index(U.id[i])] != H.held_same_side.iat[i]: bad.append(U.id[i])
    print("後の足を消して作り直し 30 違う行", len(bad), bad)

    # step_bn_events では持つ側に入る条件を満たすが、数える表に無い行
    got = []
    Y = read("step_bl_tri.csv.gz"); Y = Y[(Y.id == Y.c_break_key_first) & (Y.c_status == "抜けた")]
    for r in Y[~Y.id.isin(set(P.id))].itertuples(index=False):
        if r.c_stop_ok != "置ける" or r.c_t10_px == "": continue
        sg = 1 if r.c_side == "上" else -1; px, st, tp = float(r.c_entry_px), float(r.c_stop_px), float(r.c_t10_px)
        if not (sg * (px - st) > N.EPS and sg * (tp - px) > N.EPS and gate.check(sg, px, st, tp)[0]): continue
        why = [w for w, bad_ in (("2本の線が交わった後の抜け", r.c_after_apex != "×"), ("見つける前に抜けていた", r.pre_broken != "×")) if bad_]
        got.append(dict(id=r.id, kind="三角", why="・".join(why) or "訳が分からない"))
    e2 = read("step_bj_e2.csv.gz").set_index("id"); t10 = read("step_ba5_t10.csv.gz").set_index("id"); pre = read("step_bj_pre.csv.gz").set_index("id")
    L = E[(E.src == "行") & E.e2_status.isin(ENTER)]
    for i in L[~L.id.isin(set(P.id))].id:
        st_, tp_ = pre.stop_s6.get(i, ""), t10.t10_px.get(i, "")
        if st_ == "" or tp_ == "": continue
        sg = 1 if E.side[E.id == i].iat[0] == "買い" else -1; px, st, tp = float(e2.e2_px[i]), float(st_), float(tp_)
        if sg * (px - st) > N.EPS and sg * (tp - px) > N.EPS and gate.check(sg, px, st, tp)[0]: got.append(dict(id=i, kind="線", why="訳が分からない"))
    X = pd.DataFrame(got, columns=["id", "kind", "why"])
    put(X, "step_cf_excluded.csv", "数える表に無いが、前の列では持つ側に入っていた行。")
    print("表に無い行", len(X), X.groupby(["kind", "why"]).size().to_dict())
    un = P[~P.id.isin(set(E.id))]; print("数える表にあって bn に無い", len(un))
    print("表に無い行の id", X.id.tolist())


if __name__ == "__main__":
    main()
