"""実験。観測専用 / READY通知不可 / 売買未使用。手順DN の確かめ: 入る時刻より後に閉じる足を全部消して作り直し、答えが変わらないか。40 行。"""
import importlib.util
from pathlib import Path
import sys
import time
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("dncols", HERE / "code/step_dn_cols.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
np, read = C.np, C.read


def cut(d, T):
    arr, end = {}, {}
    for tf in d.arr:
        n = int(np.searchsorted(d.end[tf], T, "right"))
        arr[tf] = tuple(v[:n] for v in d.arr[tf]); end[tf] = d.end[tf][:n]
    off = d.off
    atr = {tf: v[:max(0, len(arr[tf][0]) - off.get(tf, 0))] for tf, v in d.X["atr"].items()}
    x = read.D(arr, end, atr); x.off = dict(off)
    return x


def main():
    d, d2, B = C.prepare(); C.HP = C.HP; full = C.HP; R = C.rows().to_dict("records"); rng = np.random.RandomState(20270104)
    t0 = time.time(); n = bad = 0
    for i in rng.permutation(len(R)):
        r = R[i]; T = np.datetime64(r["入る時刻_utc"][:16], "ns")
        a = C.one(d, d2, B, r)
        x, x2 = cut(d, T), cut(d2, T)
        Bc = {tf: dict(end=x.end[tf], **dict(zip("ohlc", x.arr[tf]))) for tf in ("M5", "H1")}
        C.HP = C.Y.C.pivots(Bc["H1"], C.Y.C.WING["H1"]); b = C.one(x, x2, Bc, r); C.HP = full
        n += 1; bad += a != b
        if a != b: print("違う", r["id"], [k for k in a if a[k] != b[k]])
        if n == 40 or time.time() - t0 > 45: break
    print("確かめた行", n, "違った行", bad)


if __name__ == "__main__":
    main()
