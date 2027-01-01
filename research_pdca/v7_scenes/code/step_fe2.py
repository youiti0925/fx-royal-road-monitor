"""実験。観測専用 / READY通知不可 / 売買未使用。手順FE の続き: step_dw7_main(dw6 の2行だけ直し)と、1円のキリ番の記録の列。勝ち負けは読まない。dw6 は変えない。
python -B step_fe2.py main | kiri"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
OK, NG, EPS = "○", "×", 5e-4
DROP = "落ちた(数えない)"


def put(X, name, head):
    (TAB / name).write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))


def main():
    A = rd("step_dw6_main.csv.gz"); Y = rd("step_fe_tp.csv").set_index("id"); B = A.copy()
    assert list(Y.index) == ["X0565", "X0566"]
    for i, y in Y.iterrows():
        n = B.index[B.id == i][0]
        B.loc[n, "利確"] = y.利確_新; B.loc[n, "利確の種類"] = "週足の山谷"; B.loc[n, "倍率"] = y.倍率_新; B.loc[n, "2倍以上"] = NG if y.落ちる else OK
        B.loc[n, "組_合わせ"] = y.組_合わせ_新; B.loc[n, "組_三角だけ"] = y.組_三角だけ_新
        B.loc[n, "直した理由"] = "・".join(v for v in (B.at[n, "直した理由"], "昔の週足の壁を足した(304)") if v)
    lines = gzip.decompress((TAB / "step_dw6_main.csv.gz").read_bytes()).decode().splitlines()
    head = "".join(l + "\n" for l in lines if l.startswith("#")).rstrip("\n") + " 手順 FE で 2 行だけ直した(code/step_fe2.py)。\n"
    put(B, "step_dw7_main.csv.gz", head)
    C = rd("step_dw7_main.csv.gz")
    assert list(C.columns) == list(A.columns) and list(C.id) == list(A.id) and len(C) == 2892
    diff = A.values != C.values
    print("dw6 と違う行", int(diff.any(1).sum()), {C.id[n]: list(C.columns[diff[n]]) for n in np.flatnonzero(diff.any(1))})
    # 持つ・持たないの当て直し
    def load(n, f):
        sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
    EI = load("fe2ei", "step_ei.py"); m1 = EI.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    ev = rd("step_bn_events.csv.gz").set_index("id"); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); bl = rd("step_bl_tri.csv.gz").set_index("id")
    D5 = rd("step_dw5_main.csv.gz"); old3 = dict(zip(D5.id, D5.組_三角だけ))
    X = C.copy(); X["前の三角だけ"] = [old3.get(i, EI.CMP) for i in X.id]; X["ok"] = X["2倍以上"] == OK
    a, b = EI.regroup(X, EI.arrays(m1), ev, conf, bl)
    print("当て直しと dw7 の違い: 組_合わせ", int((np.array(a) != C.組_合わせ.values).sum()), "組_三角だけ", int((np.array(b) != C.組_三角だけ.values).sum()))
    for name, T in (("前", A), ("後", C)):
        print(name, T.組_合わせ.value_counts().to_dict(), "三角だけの主(c_cf)", int(((T.形 == "c_cf") & (T.組_三角だけ == "主")).sum()))


def kiri():
    M = rd("step_dw7_main.csv.gz"); K = rd("step_dw6_k10.csv.gz").set_index("id").K10; rows = []
    for r in M.to_dict("records"):
        sg = 1 if r["向き"] == "買い" else -1; E, tp = float(r["入る値段"]), float(r["利確"])
        L = [k for k in range(int(np.floor(min(E, tp))) - 1, int(np.ceil(max(E, tp))) + 2) if sg * (k - E) > EPS and sg * (tp - k) > EPS]
        k = min(L, key=lambda v: sg * v) if L else None
        rows.append(dict(id=r["id"], 間のキリ番の数=len(L), 一番手前の値段="" if k is None else k, 距離pips="" if k is None else round(100 * sg * (k - E), 1),
                         利確までの何割="" if k is None else round(sg * (k - E) / (sg * (tp - E)), 2), K10=K[r["id"]]))
    X = pd.DataFrame(rows)
    put(X, "step_fe_kiri.csv.gz", "# 実験。観測専用 / 売買未使用。手順FE: 入る値段と利確(step_dw7_main)の間の 1 円のキリ番。記録の列(止めない)。勝ち負けは無い。作り方 code/step_fe2.py。\n")
    has = X.間のキリ番の数 > 0
    print("行", len(X), "間にキリ番がある", int(has.sum()), "数", X.間のキリ番の数.value_counts().sort_index().to_dict(), "ある行の K10", X[has].K10.value_counts().to_dict())


if __name__ == "__main__":
    dict(main=main, kiri=kiri)[sys.argv[1]]()
