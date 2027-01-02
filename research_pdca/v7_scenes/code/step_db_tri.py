"""実験。観測専用 / READY通知不可 / 売買未使用。手順DB(4・5): 三角の「線に触れて入る形」の利確を CY と同じ一番近い壁にする。
両側に仕掛けた記録(終値で抜けた形)。勝ち負け・合計は計算しない。行は減らさない・止める条件は足さない。前の表は書き換えない。
入る値段・損切りは step_bl_table.trade、利確は step_cy_build.walls、2 倍は scripts/picture_gate と同じ check。
出力: step_db_tri_k.csv.gz(線に触れて入る形。入る時刻までの物)
      step_db_tri_both.csv.gz(三角を見つけた時の上下の線の値段と、先に終値で抜けた側の入る値段・損切り・利確)
      step_db_tri_both_after.csv.gz(★後から分かる物: 反対側へ抜けた時の入る値段・損切り・利確。入る判断を書き終えるまで開かない)
python -B step_db_tri.py part I N / merge / cut"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/db_tri")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


L = _load("dbl", "step_bl_table.py"); CY = _load("dby", "step_cy_build.py")
np, pd, rd, NS, A, at, gate, ts, OVER = L.np, L.pd, CY.rd, CY.NS, CY.A, L.at, L.gate, L.ts, L.OVER
SIDE = {"上": 1, "下": -1}


def line(d, y, tag):
    """step_bl_tri の列から線を作り直す(2 点は足の値段そのもの)。"""
    end = d.end[y.tf]
    ia, ib = (int(np.searchsorted(end, NS(y[f"{tag}_{k}_t"]), "left")) for k in "ab")
    assert ts(end[ia]) == y[f"{tag}_a_t"] and ts(end[ib]) == y[f"{tag}_b_t"], y.id
    pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); s = (pb - pa) / (ib - ia)
    assert abs(100 * s - float(y[f"{tag}_slope_pips_per_bar"])) < 2e-3, (y.id, tag, 100 * s)
    return (ia, pa, ib, s)


def order(d, T, sg, E, stop):
    """利確 = CY の一番近い壁。-> 利確・種類・損切り幅・利確幅・倍率・2倍"""
    tp, kind = CY.nearest(CY.walls(d, T, sg, E), sg)
    o = dict(target=tp, target_kind=kind, stop_pips="", target_pips=round(100 * sg * (tp - E), 1), rr="", K56="損切りが置けない")
    if stop != "" and sg * (E - float(stop)) > 1e-9:
        ok, risk, gain, rr = gate.check(sg, E, float(stop), tp)
        o.update(stop_pips=risk, rr=round(rr, 2), K56="○" if ok else "×")
    return o


def entry(d, m, ln, sg, ic, tf):
    """終値で抜けた足 ic の次の 1 分足の始値で入る(BL の c の形と同じ)。"""
    end = d.end[tf]; ke = int(np.searchsorted(m["t"], end[ic], "left"))
    if ke >= len(m["t"]): return dict(status="まだ")
    Te = m["t"][ke]; E = float(m["ao" if sg > 0 else "bo"][ke])
    q = L.trade(d, Te, sg, E, float(at(ln, ic)), ln, tf)
    o = dict(status="抜けた", break_t=ts(end[ic]), entry_t=ts(Te), entry_px=q["entry_px"], line_px=round(float(at(ln, ic)), 3), stop=q["stop_px"], K53=q["K53"])
    o.update(order(d, Te, sg, q["entry_px"], q["stop_px"]))
    return o


def one(d, m, y, walls_c):
    end = d.end[y.tf]; C = d.arr[y.tf][3]; U, Dn = line(d, y, "upper"), line(d, y, "lower")
    # ---- 4) 線に触れて入る形 ----
    k = dict(id=y.id, tf=y.tf, name=y["name"], status=y.k_status, side=y.k_side, entry_t=y.k_t, entry_px=y.k_entry_px, stop=y.k_stop_px, after_apex=y.k_after_apex,
             target_old=y.k_t10_px, K56_old=y.k_K56_t10)
    if y.k_side in SIDE and y.k_entry_px != "":
        k.update(order(d, NS(y.k_t), SIDE[y.k_side], float(y.k_entry_px), y.k_stop_px))
    # ---- 5) 両側(終値で抜けた形) ----
    F = int(np.searchsorted(end, NS(y.found_t), "left"))
    b = dict(id=y.id, tf=y.tf, name=y["name"], found_t=y.found_t, upper_line_at_found=round(float(at(U, F)), 3), lower_line_at_found=round(float(at(Dn, F)), 3),
             first_side=y.c_side, first_status=y.c_status, first_after_apex=y.c_after_apex)
    a = dict(id=y.id, other_side="", status="先の側が無い")
    if y.c_status == "抜けた":
        sg = SIDE[y.c_side]; ic = int(np.searchsorted(end, NS(y.c_break_t), "left")); ln, other = (U, Dn) if sg > 0 else (Dn, U)
        q = entry(d, m, ln, sg, ic, y.tf)
        assert q["status"] == "抜けた" and q["entry_t"] == y.c_entry_t and abs(q["entry_px"] - float(y.c_entry_px)) < 1e-6 and str(q["stop"]) == str(y.c_stop_px if y.c_stop_px == "" else float(y.c_stop_px)), (y.id, q, y.c_entry_px, y.c_stop_px)
        if y.id in walls_c: assert abs(q["target"] - walls_c[y.id]) < 1e-6, ("CY と利確が違う", y.id, q["target"], walls_c[y.id])
        p = "up" if sg > 0 else "down"
        b.update({f"{p}_{key}": v for key, v in q.items() if key != "status"})
        ot = next((i for i in range(ic + 1, len(C)) if sg * (C[i] - at(other, i)) < -OVER), None)
        a = dict(id=y.id, other_side="下" if sg > 0 else "上", status="抜け無し(データの終わりまで)")
        if ot is not None:
            left = max(U[0], Dn[0]); gap = Dn[3] - U[3]; apex = left + float(at(U, left) - at(Dn, left)) / gap if gap > 0 else np.inf
            a.update(entry(d, m, other, -sg, ot, y.tf)); a["after_apex"] = "○" if ot > apex else "×"
    return k, b, a


def bl():
    return rd("step_bl_tri.csv.gz")


def run(ids=None, dd=None):
    m1, c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"
    m = L.arrays(m1); W = rd("step_cy_walls.csv.gz"); W = {r.id: float(r.target) for r in W.itertuples() if r.form == "c"}
    return d, m, W


def part(i, n):
    d, m, W = run(); WORK.mkdir(parents=True, exist_ok=True)
    got = [one(d, m, y, W) for _j, y in bl().iloc[i::n].iterrows()]
    (WORK / f"{i}_{n}.pkl").write_bytes(pickle.dumps(got)); print(i, len(got))


def save(rows, order_, f, note):
    import gzip
    t = pd.DataFrame(rows).set_index("id").reindex(order_).reset_index().fillna("")
    (CY.V.TAB / f).write_bytes(gzip.compress((f"# 実験。観測専用。手順DB。{note}勝ち負けは計算していない。作り方 code/step_db_tri.py。\n" + t.to_csv(index=False)).encode(), mtime=0))
    return t


def merge():
    got = [g for f in sorted(WORK.glob("*.pkl")) for g in pickle.loads(f.read_bytes())]; ids = list(bl().id)
    assert sorted(g[0]["id"] for g in got) == sorted(ids)
    K = save([g[0] for g in got], ids, "step_db_tri_k.csv.gz", "線に触れて入る形。利確は一番近い壁(target_old は前の式)。")
    B = save([g[1] for g in got], ids, "step_db_tri_both.csv.gz", "上下の線と、先に抜けた側の注文。up_=上に抜けた場合 / down_=下に抜けた場合(先に抜けた側だけ埋まる)。")
    save([g[2] for g in got], ids, "step_db_tri_both_after.csv.gz", "★後から分かる物(反対側へ抜けた時の注文)。入る判断を書き終えるまで開かない。")
    z = K[K.rr.astype(str) != ""]
    print("三角", len(K), "線に触れて入る: 利確を付けた", len(z), "前と利確が違う", int((pd.to_numeric(z.target) != pd.to_numeric(z.target_old, errors="coerce")).sum()),
          "2倍 ○", int((z.K56 == "○").sum()), "×", int((z.K56 == "×").sum()), "先に終値で抜けた側あり", int((B.first_status == "抜けた").sum()))


def cut():
    """後の足を切って同じになるか(線に触れて入る形 60 行)。"""
    d, m, W = run(); K = rd("step_db_tri_k.csv.gz"); K = K[K.rr != ""]; bad = []
    pick = K.iloc[[int((j + .5) * len(K) / 60) for j in range(60)]]
    for r in pick.itertuples():
        sg = SIDE[r.side]; T = NS(r.entry_t); dc = CY.V.cut_d(d, T); tp, kind = CY.nearest(CY.walls(dc, T, sg, float(r.entry_px)), sg)
        if abs(tp - float(r.target)) > 1e-6 or kind != r.target_kind: bad.append((r.id, tp, r.target))
    print("後の足を切って", len(pick), "行で違い", len(bad), bad[:5])


if __name__ == "__main__":
    if sys.argv[1] == "part": part(int(sys.argv[2]), int(sys.argv[3]))
    else: dict(merge=merge, cut=cut)[sys.argv[1]]()
