"""実験。観測専用。手順CK: K09・K14・K29 が前の表と違う行を、時刻だけ場面に戻して作り直し、前の表の答えに戻るかを数える。勝ち負けは計算しない。
python -B step_ck_why70.py DIR"""
import importlib.util
import multiprocessing as mp
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("ckb", HERE / "code/step_ck_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
X = B.rd("step_ck_items.csv.gz").set_index("id"); K = ("K09", "K14", "K29")
pick = [i for i in X.index if X.at[i, "形"] != "c" and any(X.at[i, k] != X.at[i, f"{k}_scene"] for k in K)]
print("対象の行", len(pick), {k: int(sum(X[k] != X[f"{k}_scene"])) for k in K}, "三角の行の違い", int(sum(((X[k] != X[f"{k}_scene"]) & (X["形"] == "c")).sum() for k in K)), flush=True)

if __name__ == "__main__":
    C = B.context(); B.prepare(C)

    def work(k, n, q):
        out = {}
        for i in pick[k::n]:
            C["rows"].at[i, "入る時刻_utc"] = C["it"].at[i, "time_utc"]
            try:
                A = B.one_row(C, i, True)[0]; A["K29"] = B.k29_of(C["last"][0])
                out[i] = {x: str(A[x]) for x in K}
            except Exception as e: out[i] = repr(e)
        q.put(out)
    ctx = mp.get_context("fork"); q = ctx.Queue(); P = [ctx.Process(target=work, args=(k, 3, q)) for k in range(3)]
    for p in P: p.start()
    got = {}
    for p in P: got.update(q.get())
    for p in P: p.join()
    (Path(sys.argv[1]) / "why70.pkl").write_bytes(pickle.dumps(got))
    for x in K:
        d = [i for i in pick if X.at[i, x] != X.at[i, f"{x}_scene"]]
        back = [i for i in d if isinstance(got[i], dict) and got[i][x] == X.at[i, f"{x}_scene"]]
        print(x, "違う", len(d), "場面の時刻に戻すと前の答え", len(back), "戻らない", [i for i in d if i not in back][:8])
