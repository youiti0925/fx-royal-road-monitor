"""実験。観測専用 / READY通知不可 / 売買未使用。手順CY: 利確 = 入る値段より先の壁のうち一番近い物、で表を作り直す。入る所・損切りは変えない。勝ち負けは計算しない。
壁(入る時刻までに右側の足が閉じて決まった物だけ): 日足・週足の山谷(stops.dw_swings。K10 と同じ一覧)、越えられていない1時間足・4時間足・日足の山谷と1時間足の小さい山谷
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
AV = A3.V; START = AV.start_of


def walls(d, T, sg, E, old_h1=True):
    """-> [(値段, 種類)] 入る値段 E より先の壁。old_h1=False は比べる用(1時間足を 2022-02-11 より後だけ)。"""
    if old_h1: AV.start_of = lambda d_, tf, n: 0 if tf == "H1" else START(d_, tf, n)
    try: got = [(p, src) for p, src, gone in A3.pivots_alive(d, T, sg) if not gone]
    finally: AV.start_of = START
    got += [(m["px"], m["name"]) for m in ST.dw_swings(d, T)]
    k = np.floor(E + EPS) + 1 if sg > 0 else np.ceil(E - EPS) - 1
    while A.crossings(d, T, float(k)) >= 2: k += sg
    got.append((float(k), "1円のキリ番"))
    return [(round(float(p), 3), s) for p, s in got if sg * (p - E) > EPS]


def nearest(W, sg):
    """-> (利確, 種類)。同じ値段の壁は種類を全部書く。"""
    p = min((w for w, _s in W), key=lambda w: sg * w)
    return p, "・".join(sorted({s for w, s in W if abs(w - p) < 1e-9}))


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
        W = walls(d, T, sg, E); tp, kind = nearest(W, sg); tp_cut, _k = nearest(walls(d, T, sg, E, old_h1=False), sg)
        out.append(dict(id=q["id"], form=q["form"], side=q["side"], entry_t=q["t"], entry_px=E, stop=q["stop"], target=tp, target_kind=kind, target_h1_from_only=tp_cut))
    R = pd.DataFrame(out)
    V.put(R, "step_cy_walls.csv.gz", "手順CY: 候補すべての新しい利確。作り方 code/step_cy_build.py。")
    print("候補", len(R), R.form.value_counts().to_dict(), "古い1時間足で利確が変わる行", int((R.target.astype(float) != R.target_h1_from_only.astype(float)).sum()))


def cut():
    m1, c, d = A.load(); R = rd("step_cy_walls.csv.gz"); bad = []
    for j in range(200):
        r = R.iloc[int((j + .5) * len(R) / 200)]; sg = 1 if r.side == "買い" else -1; T = NS(r.entry_t)
        dc = V.cut_d(d, T); assert all(dc.end[tf][-1] <= T for tf in ("M5", "H1", "H4", "D", "W"))
        tp, kind = nearest(walls(dc, T, sg, float(r.entry_px)), sg)
        if abs(tp - float(r.target)) > 1e-6 or kind != r.target_kind: bad.append((r.id, tp, r.target))
    print("後の足を切って 200 行で違い", len(bad), bad[:6])


if __name__ == "__main__":
    dict(walls=run_walls, cut=cut)[sys.argv[1]]()
