"""実験。観測専用 / READY通知不可 / 売買未使用。手順CV(c): 利確 t10 の点検。直さない。数と例だけ。入る時刻より後の足は読まない。勝ち負けなし。
壁 = 1時間足の小さい山谷・1時間足・4時間足・日足(越えられていない物。step_ba3.pivots_alive)、日足・週足の K10 の壁(stops.dw_swings)、1円のキリ番(24時間で2回以上越えた物は除く)。
python -B step_cv_target.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("cvt", HERE / "code/step_cv_build.py"); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)
np, pd, rd, NS, A, A3 = V.np, V.pd, V.rd, V.NS, V.A, V.A3
sp = importlib.util.spec_from_file_location("cvst", HERE.parent / "v7_stops/code/stops.py"); ST = importlib.util.module_from_spec(sp); sp.loader.exec_module(ST)
EPS = 5e-4


def walls(d, T, sg, px, tp):
    """T の時点で分かる壁のうち、px より先で tp より手前の物。-> {(種類, 値段)}"""
    got = [(src, p) for p, src, gone in A3.pivots_alive(d, T, sg) if not gone]
    got += [("K10の" + m["name"], m["px"]) for m in ST.dw_swings(d, T)]
    for k in range(int(np.floor(min(px, tp))), int(np.ceil(max(px, tp))) + 1):
        if A.crossings(d, T, float(k)) < 2: got.append(("1円のキリ番", float(k)))
    return {(s, round(float(p), 3)) for s, p in got if sg * (p - px) > EPS and sg * (tp - p) > EPS}


def main():
    m1, c, d = A.load(); mt = m1.t.values.astype("datetime64[ns]"); bh, bl, al, ah = (m1[k].values for k in ("BidHigh", "BidLow", "AskLow", "AskHigh"))
    t = rd("step_cv_trades.csv.gz"); t = t[t.CV != "落ちた"]; pre = rd("step_bj_pre.csv.gz").set_index("id")
    out = []
    for r in t.to_dict("records"):
        i = r["id"]; sg = 1 if r["向き"] == "買い" else -1; Et = NS(r["入る時刻_utc"]); px, tp = float(r["入る値段"]), float(r["利確"])
        T = NS(pre.time_utc[i]) if r["形"] == "e2" else Et
        now = walls(d, Et, sg, px, tp); before = walls(d, T, sg, px, tp) if T != Et else now
        k0, k1 = (int(np.searchsorted(mt, q, "left")) for q in (T, Et))                  # 場面の時刻から入る分の前まで(Bid の足)
        reached = passed = False
        if k1 > k0:
            ext = bh[k0:k1].max() if sg > 0 else bl[k0:k1].min(); reached = sg * (ext - tp) >= -EPS
            passed = sg * (ext - tp) > EPS
        new = now - before
        src = lambda S: ";".join(sorted({s for s, _p in S}))
        out.append(dict(id=i, form=r["形"], 数える組=r["数える組"], 向き=r["向き"], scene_t=str(T)[:16], entry_t=r["入る時刻_utc"], entry_px=px, target=tp, t10_src=r["t10_src"],
                        nearer_walls=";".join(f"{s} {p:.3f}" for s, p in sorted(now, key=lambda q: sg * q[1])), n_nearer=len(now), nearer_kinds=src(now),
                        n_new_during_wait=len(new), new_kinds=src(new), n_old_but_ahead=len(now - new),
                        target_reached_during_wait="○" if reached else "×", target_passed_during_wait="○" if passed else "×"))
    R = pd.DataFrame(out)
    V.put(R, "step_cv_target.csv.gz", "利確の点検(直していない)。作り方 code/step_cv_target.py。")
    for f, g in R.groupby("form"):
        print(f, len(g), "手前に壁あり", int((g.n_nearer > 0).sum()), "うち待つ間に新しく", int((g.n_new_during_wait > 0).sum()), "前からあった壁", int((g.n_old_but_ahead > 0).sum()),
              "利確に届いた(待つ間)", int((g.target_reached_during_wait == "○").sum()), "越えた", int((g.target_passed_during_wait == "○").sum()))
    kinds = pd.Series([k for s in R.nearer_kinds for k in s.split(";") if k]).value_counts(); print("手前の壁の種類(行の数)", kinds.to_dict())
    kn = pd.Series([k for s in R.new_kinds for k in s.split(";") if k]).value_counts(); print("待つ間に新しい壁の種類", kn.to_dict())
    print("主だけ: 手前に壁", int(((R.n_nearer > 0) & (R["数える組"] == "主")).sum()), "/", int((R["数える組"] == "主").sum()))
    print(R[R.n_nearer > 0].head(4)[["id", "entry_px", "target", "nearer_walls"]].to_string(index=False))
    print(R[R.n_new_during_wait > 0].head(3)[["id", "scene_t", "entry_t", "nearer_walls"]].to_string(index=False))
    print(R[R.target_reached_during_wait == "○"].head(4)[["id", "scene_t", "entry_t", "entry_px", "target"]].to_string(index=False))
    x = R[R.id == "X0010"]
    print(x.T.to_string())
    if len(x):
        r = x.iloc[0]; E0 = float(rd("step_ba_2y_extra.csv.gz").set_index("id").entry["X0010"]); print("X0010 場面の値段", E0, "場面の時刻の H1 の壁", [(p, s, g) for p, s, g in A3.pivots_alive(d, NS(r.scene_t), 1 if r["向き"] == "買い" else -1) if min(r.entry_px, r.target) < p < max(r.entry_px, r.target)])


if __name__ == "__main__":
    main()
