"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM: K40 の帯の案(h5 = 場面の足の ATR、h6 = K31 で失効した戻りの帯を使わない、h56 = 両方)。
python -B step_bm_k40.py DIR 何本目 本数 [秒]  -> DIR/k40_{k}of{n}.pkl(続きから)。勝ち負けは数えない。時刻より後の足は使わない。"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("step_be_rows_bm", HERE / "code/step_be_rows.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
I, M, S, read, np = B.I, B.M, B.S, B.read, B.np
ZONES = I._zones


def one(d, r, rep, void):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1
    R = read.read_data(d, T)
    e, word, line_tf = M.row_line(d, T, rep, sg)
    xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else M.CLS[rep.type])
    xs = dict(xl, tf=r.tf)
    a_line, a_scene = float(I.scene_atr(xl)), float(I.scene_atr(xs))
    no_void = (lambda x: [z for z in ZONES(x) if z[2] != "戻りの帯(K31)"]) if void else ZONES
    out = dict(line_tf=line_tf, scene_tf=r.tf, atr_line_pips=round(100 * a_line, 2), atr_scene_pips=round(100 * a_scene, 2), k31_void=int(void))
    for name, zones, band in (("h3", ZONES, None), ("h5", ZONES, .25 * a_scene), ("h6", no_void, None), ("h56", no_void, .25 * a_scene)):
        I._zones = zones
        x = xl if band is None else dict(xl, band=band)
        a, why = I.k40(x); m = I.k40_mark(x)
        if band is not None: why = why.replace("(±0.25ATR)", f"(±{100 * band:.1f}pips。{r.tf}の ATR×0.25)")
        out[f"K40_{name}"] = a; out[f"K40_{name}_why"] = why
        if name == "h56": out["star"] = None if m is None or a != "○" else (m["tf"], m["t"], float(m["tip"]))
    I._zones = ZONES
    return out


def main(folder, k, n, secs=1e9):
    Path(folder).mkdir(exist_ok=True); p = Path(folder) / f"k40_{k}of{n}.pkl"
    K = pickle.loads(p.read_bytes()) if p.exists() else {}
    _, c = S.load(folder); d = read.prep(c); t0 = last = time.time(); done = 0
    for suffix in ("halfyear", "2y_extra"):
        T, groups = B.table(suffix)
        for r in list(T.itertuples(index=False))[k::n]:
            if r.id in K: continue
            if time.time() - t0 > secs: break
            B._RC.clear()
            K[r.id] = one(d, r, B.rep_line(groups, r), "失効" in r.K31_why); done += 1
            if time.time() - last > 60:
                p.write_bytes(pickle.dumps(K)); last = time.time(); print(len(K), f"{(time.time() - t0) / done:.2f}秒/行", flush=True)
    p.write_bytes(pickle.dumps(K)); print("終わり", len(K), done, f"{(time.time() - t0) / max(done, 1):.2f}秒/行", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 1e9)
