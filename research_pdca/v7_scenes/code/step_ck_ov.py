"""実験。観測専用 / 売買未使用。手順CK: 主に使う列(K36_kept)が前と違う線の行は、K47〜K50 の式をその列で作り直す。勝ち負けは計算しない。
python -B step_ck_ov.py DIR NPROC   (DIR = step_ck_build.py の出力。結果は DIR/ov_*.pkl)"""
import importlib.util
import multiprocessing as mp
import pickle
import sys
import time
import traceback
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("ckb", HERE / "code/step_ck_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
B.OVERRIDE = {"K36": ("step_cx2_k36.csv.gz", "K36_kept")}

if __name__ == "__main__":
    folder, nproc = Path(sys.argv[1]), int(sys.argv[2])
    full = B.load_done(folder, "all"); done_ov = B.load_done(folder, "ov")
    rows = B.rd(B.IN_ROWS).set_index("id"); new = B.rd(B.OVERRIDE["K36"][0]).set_index("id")["K36_kept"]
    ids = [i for i in rows.index if rows.at[i, "形"] != "c" and i in full and full[i][0] and str(full[i][0]["K36"]) != new[i] and i not in done_ov]
    print("走らせる行", len(ids), "済み", len(done_ov), flush=True)
    if not ids: sys.exit()
    C = B.context(); B.prepare(C); run_id = int(time.time())

    def work(k):
        done, t0 = {}, time.time()
        save = lambda: (folder / f"ov_{run_id}_{k}.pkl").write_bytes(pickle.dumps(done))
        for i in ids[k::nproc]:
            try:
                r = B.price_row(C, i, full); done[i] = (r, B.sig(C["rows"].loc[i]), "")
            except Exception: done[i] = (None, None, traceback.format_exc()[-700:])
            if len(done) % 20 == 0: save(); print(k, len(done), f"{time.time() - t0:.0f}秒", flush=True)
        save(); print("終わり", k, len(done), f"{time.time() - t0:.0f}秒", flush=True)
    P = [mp.get_context("fork").Process(target=work, args=(k,)) for k in range(nproc)]
    for p in P: p.start()
    for p in P: p.join()
