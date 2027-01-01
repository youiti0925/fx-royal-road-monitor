"""手順BM の後の足の試験。新しく計算したのは K40 の帯の案だけ。30行で、時刻 T より後の1分足を消して作り直し、同じか(主の run の pickle とも比べる)。
python -B step_bm_cut.py DIR"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("step_bm_k40_c", HERE / "code/step_bm_k40.py"); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
B, S, read, np = K.B, K.S, K.read, K.np


def main(folder):
    B.fast_dtw(folder); m1, c = S.load(folder)
    saved = {}
    for f in Path(folder).glob("k40_*of4.pkl"): saved.update(pickle.loads(f.read_bytes()))
    rng = np.random.default_rng(20270108); bad = 0; n = 0
    for suffix in ("halfyear", "2y_extra"):
        T, groups = B.table(suffix)
        # 半分は K40 の答えが変わった行から、半分は全部の行から
        ids = [i for i, o in saved.items() if i in set(T.id) and not (o["K40_h3"] == o["K40_h5"] == o["K40_h6"])]
        take = list(rng.choice(sorted(ids), 7, replace=False)) + list(rng.choice(sorted(set(T.id) - set(ids)), 8, replace=False))
        for i in take:
            r = next(T[T.id == i].itertuples(index=False)); rep = B.rep_line(groups, r)
            t = np.datetime64(r.time_utc, "ns")
            c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), B.pd.Timestamp(r.time_utc)); d2 = read.prep(c2)
            B._RC.clear(); got = K.one(d2, r, rep, "失効" in r.K31_why)
            same = got == saved[i]; bad += not same; n += 1
            print(suffix, i, r.time_utc, "同じ" if same else "違い", flush=True)
    print(f"違う行 {bad} / {n}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
