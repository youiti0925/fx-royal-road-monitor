"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2: 三角の上下の線の 2 点ずつが、入る時刻(抜けた足の終わり)までに山谷と決まっていたか。読むだけ。
決まり: 点の足 i の右 2 本が閉じている(i+2 <= n-1)かつ、その時刻までの足だけで左右 2 本の一番(v6h.local と同じ)。
python -B code/step_cx2_tripts.py -> tables/step_cx2_tripts.csv.gz"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


K = _load("cx2tpk", "step_cx2_k36.py")
np, pd, read = K.np, K.pd, K.read
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def main():
    d = K.context(); X = rd("step_cy_trades.csv.gz"); X = X[X["形"] == "c"]; Y = rd("step_bl_tri.csv.gz").set_index("id"); rows = []
    for r in X.itertuples():
        y = Y.loc[r.id]; tf = y.tf; T = np.datetime64(r.入る時刻_utc, "ns"); n = d.n_at(tf, T); _o, h, l, _c = d.arr[tf]; e = d.end[tf]
        found = d.n_at(tf, np.datetime64(y.found_t, "ns")); born = found - int(y.found_ago_bars)
        for side, a, sg in (("上", h, 1), ("下", l, -1)):
            for k in "ab":
                w = "upper" if side == "上" else "lower"; t = y[f"{w}_{k}_t"]; i = int(np.searchsorted(e, np.datetime64(t, "ns"), "left"))
                assert str(e[i])[:16] == t[:16] and (k == "b" or abs(a[i] - float(y[f"{w}_{k}_px"])) < .002), (r.id, side, k)
                win = sg * a[max(i - 2, 0):min(i + 3, n)]
                rows.append(dict(id=r.id, tf=tf, 線=side, 点=k, 点の時刻=t, 入るまでに閉じた右の本数=n - 1 - i, 線を見つけた時の右の本数=born - 1 - i,
                                 山谷と決まった=bool(i + 2 <= n - 1 and sg * a[i] >= win.max())))
    R = pd.DataFrame(rows)
    head = "# 実験。観測専用。三角の線の点が入る時刻までに山谷と決まっていたか。作り方 code/step_cx2_tripts.py。\n"
    (TAB / "step_cx2_tripts.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print("行", R.id.nunique(), "点", len(R), "決まっていない点", int((~R.山谷と決まった).sum()), R[~R.山谷と決まった].id.unique().tolist())
    print("右の本数の最小: 入る時刻", R.入るまでに閉じた右の本数.min(), "線を見つけた時", R.線を見つけた時の右の本数.min())
    print(R[R.id == "BL0294"].to_string(index=False))


if __name__ == "__main__":
    main()
