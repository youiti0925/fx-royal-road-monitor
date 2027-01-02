"""実験。観測専用 / READY通知不可 / 売買未使用。手順BT(1): K14 の「崩れていない」の直し。値段の足の次からの終値を全部見る(新しい山を作った足 t も数える)。
python -B step_bt_k14.py part DIR i n / merge DIR n / cut i n"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7btb3", HERE / "code/step_bi3_table.py")
Q = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(Q)
F, S, read, np, pd = Q.F, Q.S, Q.read, Q.np, Q.pd
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BT(1)。K14 の直した列。元の列は変えない。勝ち負けは計算していない。決め方 ../notes/step_bt.md\n"


def row(d, r):
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1; o = dict(id=r["id"])
    beyond = lambda tf, v, j: bool((sg * (d.arr[tf][3][j + 1:d.n_at(tf, T)] - v) < -1e-9).any())
    for k, tf in (("m5", "M5"), ("scene", r["tf"]), ("h4", "H4"), ("d", "D")):
        got = Q.level(d, T, tf, sg); old = r[f"k14_{k}_held"]
        o[f"k14_{k}_held_fix"] = old if got is None else Q.yn(not beyond(tf, got[0], got[1]))
    q = read.pull(d, T, sg)                                  # 元の K14(items45)が使う 5 分足の押し安値/戻り高値
    if not q["found"]: o.update(k14_item_held=Q.UNK, k14_item_held_fix=Q.UNK); return o
    j = int(np.searchsorted(d.end["M5"], np.datetime64(q["t"], "ns"), "left"))
    o.update(k14_item_held=Q.yn(not q["broken"]), k14_item_held_fix=Q.yn(not (q["broken"] or beyond("M5", q["px"], j))))
    return o


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "part":
        folder, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); d = F.load(Q.CACHE)
        (Path(folder) / f"k{i}.pkl").write_bytes(pickle.dumps([row(d, r) for r in Q.base().to_dict("records")[i::n]]))
    elif mode == "merge":
        folder, n = sys.argv[2], int(sys.argv[3]); A = Q.base()
        rows = [x for i in range(n) for x in pickle.loads((Path(folder) / f"k{i}.pkl").read_bytes())]
        order = {v: k for k, v in enumerate(A.id)}; rows.sort(key=lambda x: order[x["id"]]); T = pd.DataFrame(rows); assert len(T) == 9585 and T.id.is_unique
        (TAB / "step_bt_k14.csv.gz").write_bytes(gzip.compress((HEAD + T.to_csv(index=False)).encode(), mtime=0))
        m = T.merge(A, on="id"); out = []
        for k in ("m5", "scene", "h4", "d"):
            a, b = m[f"k14_{k}_held"], m[f"k14_{k}_held_fix"]
            out.append(dict(column=f"k14_{k}", old_ok=int((a == "○").sum()), new_ok=int((b == "○").sum()), changed=int((a != b).sum()), ng_to_ok=int(((a == "×") & (b == "○")).sum())))
        a, b = T.k14_item_held, T.k14_item_held_fix
        out.append(dict(column="k14_item", old_ok=int((a == "○").sum()), new_ok=int((b == "○").sum()), changed=int((a != b).sum()), ng_to_ok=0))
        pd.DataFrame(out).to_csv(TAB / "step_bt_k14_counts.csv", index=False); print(pd.DataFrame(out).to_string(index=False))
        print("指定の9行:", m[m.id.isin("R2483 R2484 R2486 X6350 X3894 X1968 X3116 X1264 X4862".split())].k14_m5_held_fix.tolist())
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c = S.load(Q.CACHE); d = read.prep(c); A = Q.base()
        todo = A.iloc[np.sort(np.random.RandomState(20270113).choice(len(A), 30, replace=False))].to_dict("records")[i::n]
        bad = []
        for r in todo:
            T = pd.Timestamp(r["time_utc"]); m2 = m1[m1.t < T].reset_index(drop=True)
            if row(d, r) != row(read.prep(read.v5.C(m2, T)), r): bad.append(r["id"])
        print("分け", i, "確かめた", len(todo), "違う行", len(bad), bad)
