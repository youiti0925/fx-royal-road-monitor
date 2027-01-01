"""実験。観測専用 / 売買未使用。手順CK の点検: 入る時刻より後の足を消して30行作り直し、45項目の答えが同じか。勝ち負けは計算しない。
python -B step_ck_check.py DIR  (DIR = step_ck_build.py part の出力)"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("ckb", HERE / "code/step_ck_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
np, pd = B.np, B.pd
SEED = 20270115

if __name__ == "__main__":
    full = B.load_done(sys.argv[1], "all")
    for i, v in B.load_done(sys.argv[1], "price").items(): full[i][0].update(v[0][0])
    C = B.context(); B.prepare(C)
    m1, c = B.BI.S.load(B.BI.CACHE); mins = B.BX.R.minutes()
    lines = [i for i, f in zip(C["rows"].index, C["rows"]["形"]) if f != "c"]
    # 場面の時刻より後に入る行から選ぶ(同じ時刻の行だけでは点検にならない)
    late = [i for i in lines if C["rows"].at[i, "入る時刻_utc"][:16] != C["it"].at[i, "time_utc"]]
    pick = list(np.random.RandomState(SEED).choice(late, 30, replace=False))

    def work(k, n, q):
        bad, done = [], 0
        for i in pick[k::n]:
            T = pd.Timestamp(C["rows"].at[i, "入る時刻_utc"][:16])
            m2 = m1[m1.t < T].reset_index(drop=True); c2 = B.read.v5.C(m2, T); d2 = B.read.prep(c2)
            mm = mins[mins.t < T]; Bx = {tf: B.BX.R.bars(mm, tf) for tf in ("M5", "M15", "H1", "H4", "D")}
            X = dict(C, d=d2, c=c2, BR=B.IN3.load(T), B=Bx, dow={tf: B.BX.dow_series(Bx[tf], B.BX.WING[tf]) for tf in B.BX.WING},
                     yB=Bx, yP={tf: B.BY.C.pivots(Bx[tf], B.BY.C.WING[tf]) for tf in C["yP"]})
            B.F.context.c = c2
            got = B.one_row(X, i, True)[0]; done += 1
            diff = [(k_, str(full[i][0][k_]), str(got.get(k_))) for k_ in B.ITEMS if k_ in full[i][0] and str(full[i][0][k_]) != str(got.get(k_))]
            if diff or len(got) != len(full[i][0]): bad.append((i, diff))
        q.put((done, bad))
    import multiprocessing as mp
    ctx = mp.get_context("fork"); q = ctx.Queue()
    P = [ctx.Process(target=work, args=(k, 4, q)) for k in range(4)]
    for p in P: p.start()
    got = [q.get() for _ in P]
    for p in P: p.join()
    print("後の足を消して作り直し", sum(g[0] for g in got), "違う行", sum(len(g[1]) for g in got), [b for g in got for b in g[1]])
