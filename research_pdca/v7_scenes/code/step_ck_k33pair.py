"""実験。観測専用 / 売買未使用。手順CK: 三角と同じ組の線の行は K33 に三角の行の場面の時刻の答えを写していた。写さずに入る時刻で作り直し、K47〜K50 もその K33 で作り直す。勝ち負けは計算しない。
python -B step_ck_k33pair.py DIR   (結果は DIR/k33pair.pkl)"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("ckb", HERE / "code/step_ck_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
folder = Path(sys.argv[1])
full = B.load_done(folder, "all")
for i, v in B.load_done(folder, "price").items(): full[i][0].update(v[0])
C = B.context(); B.prepare(C)
pick = [i for i in C["rows"].index if C["rows"].at[i, "形"] != "c" and i in C["der"].index and C["der"].at[i, "tri_ids"].split()]
print("三角と同じ組の線の行", len(pick), pick, flush=True)
k36 = B.rd("step_cx2_k36.csv.gz").set_index("id").K36_kept
res = {}
for i in pick:
    keep = C["der"].at[i, "tri_ids"]; C["der"].at[i, "tri_ids"] = ""
    A = B.one_row(C, i, True)[0]; why = C["last"][1]
    C["der"].at[i, "tri_ids"] = keep
    own = C["own"][keep.split()[0]].K33_own
    # K47〜K50: 前と同じ入力で K33 だけ替える(K36 は K36_kept)
    row = C["rows"].loc[i]; T_s = row["入る時刻_utc"][:16]
    C["override"] = {"K33": B.pd.Series({i: A["K33"]}), "K36": B.pd.Series({i: k36[i]})}
    p, pwhy = B.price_row(C, i, full)
    C["override"] = {}
    res[i] = dict(K33=str(A["K33"]), why=why.get("K33", ""), own=own, price={k: str(p[k]) for k in ("K47", "K48", "K49", "K50")})
    print(i, "写していた", own, "→ 入る時刻", A["K33"], why.get("K33", "")[:150], res[i]["price"], flush=True)
(folder / "k33pair.pkl").write_bytes(pickle.dumps(res))
