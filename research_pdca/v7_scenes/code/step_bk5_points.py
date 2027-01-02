"""実験。観測専用 / READY通知不可 / 売買未使用。手順BK5: BK4 の B を「抜けた足から C の足より前までの一番遠い所」に直す。勝ち負けは読まない。
C = 戻りの足から D までで一番線に近い(向こうへ入った)所(BK4 の一番はじめの決め方)。抜けた足が C の時だけ B=C=その足(Cは終値)。
三角は戻りが無く C が B より後で決まるので変えない。元の表 step_bk4_points.csv.gz は残す。
python3 -B step_bk5_points.py part i n / merge / cut i n / pics"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7bk5k", HERE / "code/step_bk4_keypoints.py"); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
np, pd, TAB, NS, MIN, TF, BACK = K.np, K.pd, K.TAB, K.NS, K.MIN, K.TF, K.BACK
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bk5")
TABLE = TAB / "step_bk5_points.csv.gz"


def scene_row(d, x, r):
    """BK4 の scene_row と同じで、B と C の取り方だけ違う。取れない行は BK4 の結果をそのまま返す。"""
    o = K.scene_row(d, x, r)
    if o["ok"] != "○": return o
    T = NS(x.time_utc); sg = 1 if x.side == "買い" else -1; e5 = d.end["M5"]
    e = int(np.searchsorted(e5, T, "right")) - 1
    u = K.unit(d, e); _k, line, _s = K.row_line(d, T, r, sg)
    h, l, c = d.arr["M5"][1], d.arr["M5"][2], d.arr["M5"][3]
    far, near = (h, l) if sg > 0 else (-l, -h)
    ic = e - o["break_ago_bars"]
    it = e
    if r.after_touch_t:
        it = int(np.searchsorted(e5, NS(r.after_touch_t), "right")) - 1
        if it < ic: it = e
    it = min(it, e)
    i_c = it + int(np.argmin(near[it:e + 1]))
    c_close = i_c == ic
    ib = ic if c_close else ic + int(np.argmax(far[ic:i_c]))
    ia = int(np.searchsorted(e5, NS(o["A_t"]), "left"))
    for k in [k for k in o if k[:2] in ("A_", "B_", "C_", "D_", "AB", "BC", "CD")]: del o[k]
    K.measure(d, sg, line, ia, ib, i_c, e, u, o, c_close)
    n = K.count_bottoms(far, near, ib, e, u); o["bottoms"] = "一つ" if n == 1 else "二つ" if n == 2 else "三つ以上"
    notes = [v for v in o["note"].split(" / ") if v and v not in ("抜けの大きさが1本分に足りない", "C=今の足", "BとCが同じ足(Cはその足の終値)")]
    if o["B_pos"] < 1: notes.append("抜けの大きさが1本分に足りない")
    if i_c == e: notes.append("C=今の足")
    if c_close: notes.append("BとCが同じ足(Cはその足の終値)")
    o["note"] = " / ".join(notes)
    return o


def merge():
    old = pd.read_csv(K.TABLE, comment="#", dtype=str, keep_default_na=False)
    by = {r["id"]: r for f in sorted(WORK.glob("part_*.pkl")) for r in pickle.loads(f.read_bytes())}
    assert len(by) == int((old.src == "行").sum())
    rows = []
    for q in old.to_dict("records"):
        if q["src"] == "行":
            n = by[q["id"]]
            q = {k: ("" if n.get(k) is None else str(n[k])) if k not in ("bk3_had", "bk3_reason") else q[k] for k in q}
        rows.append(q)
    R = pd.DataFrame(rows, columns=old.columns)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BK5 の4点(BK4 の B を C の足より前にした物)。列は step_bk4_points と同じ。勝ち負けは読んでいない。決め方は code/step_bk5_points.py の頭。\n"
    TABLE.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    old = old.set_index("id"); R = R.set_index("id")
    ch = {k: (old[f"{k}_t"] != R[f"{k}_t"]) | (pd.to_numeric(old[f"{k}_px"]) - pd.to_numeric(R[f"{k}_px"])).abs().gt(5e-4) for k in "ABCD"}
    any_ = ch["A"] | ch["B"] | ch["C"] | ch["D"]
    print("変わった行", int(any_.sum()), "A", int(ch["A"].sum()), "B", int(ch["B"].sum()), "C", int(ch["C"].sum()), "D", int(ch["D"].sum()))
    for kd in ("水平", "首", "斜め", "三角"):
        m = R.kind == kd; print(kd, "行", int(m.sum()), "変わった", int((any_ & m).sum()), "B", int((ch["B"] & m).sum()), "C", int((ch["C"] & m).sum()))
    # B が抜けた足から C の足まで(C の足は除く)で一番遠いか(表の値だけでなく足から確かめる)
    _m1, _c, d = K.A.load(); e5 = d.end["M5"]; h, l = d.arr["M5"][1], d.arr["M5"][2]; bad = 0
    for i, q in R[R.src == "行"].iterrows():
        sg = 1 if q.side == "買い" else -1
        ib, ic_ = (int(np.searchsorted(e5, NS(q[f"{k}_t"]), "left")) for k in "BC")
        e = int(np.searchsorted(e5, NS(q.D_t), "left")); i0 = e - int(q.break_ago_bars)
        far = h if sg > 0 else -l
        bad += not (ib == ic_ == i0 or (i0 <= ib < ic_ and far[ib] >= far[i0:ic_].max()))
    print("直した後、B が一番遠くない行", bad)
    (WORK / "changed.txt").write_text("\n".join(any_[any_].index))
    print("B が C の向こうでない(B_pos<C_pos)行", int((pd.to_numeric(R.B_pos) < pd.to_numeric(R.C_pos)).sum()))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "merge": merge()
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, _c, d = K.A.load()
        if mode == "part":
            got = [scene_row(d, x, r) for x, r in K.all_rows()[i::n]]
            (WORK / f"part_{i}_{n}.pkl").write_bytes(pickle.dumps(got)); print("part", i, len(got))
        else:
            rows = K.all_rows(); pick = np.random.RandomState(7).choice(len(rows), 200, replace=False); bad = done = 0
            for k in pick[i::n]:
                x, r = rows[k]; T = pd.Timestamp(x.time_utc)
                d2 = K.BP.E2.A.read.prep(K.BP.E2.A.read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
                done += 1; bad += str(scene_row(d, x, r)) != str(scene_row(d2, x, r))
            print("後の足を消して作り直し", done, "違う行", bad)
