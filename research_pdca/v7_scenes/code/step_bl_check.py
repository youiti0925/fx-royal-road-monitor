"""実験。観測専用。手順BL の別の書き方の確かめ: 表の線の2点(時刻と値段)だけから、pandas で足を作り直して、終値の抜けと線に触れた分を出し直す。勝ち負けは計算しない。python -B step_bl_check.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7blt", HERE / "code/step_bl_table.py")
T = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(T)
np, pd = T.np, T.pd


def main():
    m1 = T.A.load()[0]; q = m1.set_index("t"); R = T.read_tab("step_bl_tri.csv.gz"); bars = {}
    for tf, rule in (("M5", "5min"), ("M15", "15min")):
        f = q.resample(rule).agg({"BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
        bars[tf] = ((f.index + pd.Timedelta(rule)).values.astype("datetime64[ns]"), f.BidClose.values)
    mt = m1.t.values.astype("datetime64[ns]"); bh, bl = m1.BidHigh.values, m1.BidLow.values; bad = []; n = 0
    for y in R.to_dict("records"):
        end, C = bars[y["tf"]]; ix = lambda v: int(np.searchsorted(end, np.datetime64(v, "ns"), "left"))
        line = {}
        for tag in ("upper", "lower"):
            a, b = ix(y[tag + "_a_t"]), ix(y[tag + "_b_t"]); pa, pb = float(y[tag + "_a_px"]), float(y[tag + "_b_px"]); line[tag] = (a, pa, (pb - pa) / (b - a))
        v = lambda tag, i: line[tag][1] + line[tag][2] * (i - line[tag][0])
        nf = ix(y["found_t"]) + 1
        # 終値の抜け: 見つけた足の次から
        i = next((i for i in range(nf, len(C)) if C[i] > v("upper", i) + T.OVER or C[i] < v("lower", i) - T.OVER), None)
        got = ("抜け無し", "") if i is None else ("上" if C[i] > v("upper", i) else "下", str(end[i])[:16])
        want = (y["c_side"][:1] if i is not None else y["c_side"], y["c_break_t"])
        if got != want: bad.append((y["id"], "終値", got, want))
        # 触れた分: 見つけた足が終わった後の 1分足
        k = int(np.searchsorted(mt, np.datetime64(y["found_t"], "ns"), "left"))
        while True:
            j = int(np.searchsorted(end, mt[k], "right"))
            u, d = bh[k] >= v("upper", j) - 1e-6, bl[k] <= v("lower", j) + 1e-6
            if u or d: break
            k += 1
        got = ("同じ1分に両方" if u and d else "上" if u else "下", str(mt[k])[:16])
        if got != (y["k_side"], y["k_t"]): bad.append((y["id"], "触れ", got, (y["k_side"], y["k_t"])))
        n += 1
    print("別の書き方で確かめた行", n, "違い", len(bad), bad[:8])


if __name__ == "__main__":
    main()
