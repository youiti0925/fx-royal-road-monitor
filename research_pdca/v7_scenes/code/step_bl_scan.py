"""実験。観測専用 / READY通知不可 / 売買未使用。手順BL: 今の型の読み(read.pattern。K33 などが使う三角の関数)を 2022-02-11〜2024-01-31 の足の終わりごとに当て、三角を全部拾う。型の決まりは変えない。
M15 の読みは 15分足が終わるまで変わらないので 15分足の終わりごと、M5 は 5分足の終わりごと。同じ三角(足の種類と2本の線の両端が同じ)は 1 行(最初に見つけた時)。
python -B step_bl_scan.py 足の種類 i n"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7blba3", HERE / "code/step_ba3_table.py")
A3 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(A3)
A, V, M, read, np, pd, TAB, gate = A3.A, A3.V, A3.M, A3.read, A3.np, A3.pd, A3.TAB, A3.picture_gate
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bl")
START, END = np.datetime64("2022-02-11", "ns"), np.datetime64("2024-02-01", "ns")


def scan(d, tf, a, b):
    """足の番号 a〜b-1 が終わった時ごと(n = i+1)。-> {鍵: 最初に見つけた時}"""
    end = d.end[tf]; got = {}
    for i in range(a, b):
        q = read.pattern(d, end[i], tf)
        if "三角" not in q["name"]: continue
        U, Dn = q["U"], q["Dn"]; key = (tf, U[0], U[2], Dn[0], Dn[2])
        if key not in got: got[key] = dict(tf=tf, n_found=i + 1, ago=q["ago"], name=q["name"], U=U, Dn=Dn, seen=1, last=i + 1, names={q["name"]})
        else: g = got[key]; g["seen"] += 1; g["last"] = i + 1; g["names"].add(q["name"])
    return got


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); tf, i, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    m1, c, d = A.load(); e = d.end[tf]
    a, b = int(np.searchsorted(e, START, "right")), int(np.searchsorted(e, END, "right"))
    cuts = np.linspace(a, b, n + 1).astype(int); got = scan(d, tf, cuts[i], cuts[i + 1])
    (WORK / f"scan_{tf}_{i:02d}.pkl").write_bytes(pickle.dumps(got)); print(tf, i, cuts[i + 1] - cuts[i], "三角", len(got))
