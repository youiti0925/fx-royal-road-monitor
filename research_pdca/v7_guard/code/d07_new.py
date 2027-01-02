"""実験。観測専用 / READY通知不可 / 売買未使用。D07 の1段目: 12場面の足と、新しい読みの山谷・型を控えに出す。
python -B d07_new.py 作業フォルダ(読みの控え c.pkl もここ)"""
import sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "v7_reading/code"))
import test_read                                             # noqa: E402
import read                                                  # noqa: E402
from v6h import np                                           # noqa: E402

work = Path(sys.argv[1])
m1, c = test_read.load(work)
d = read.prep(c)
sizes = test_read.pd.read_csv(HERE.parent / "v6_three_ways/tables/breaks.csv", comment="#").set_index("id")
out = {}
for bid, t in test_read.times()[:12]:
    T = np.datetime64(t, "ns"); R = read.read(c, t)
    stf = dict(BIG="M15", SMALL="M5")[sizes.loc[bid, "size"]]
    S = dict(T=t, stf=stf, side=sizes.loc[bid, "side"], tf={})
    for tf in (stf, "H1"):
        n = d.n_at(tf, T); a = max(0, n - 1000)
        o, h, l, cl = (x[a:n].copy() for x in d.arr[tf])
        H, L = read.pivots(d, tf); k = read.WING[tf]
        piv = sorted([(q - a, "H") for q in H if a <= q and q + k <= n - 1] + [(q - a, "L") for q in L if a <= q and q + k <= n - 1])
        S["tf"][tf] = dict(o=o, h=h, l=l, c=cl, end=d.end[tf][a:n].copy(), new=piv, wing=k, off=a,
                           pattern=R["pattern"].get(tf), neck=R["neck"].get(tf), flow=R["flow"][tf], shape=R["shape"][tf])
    out[bid] = S
    print(bid, stf, flush=True)
(work / "d07_new.pkl").write_bytes(pickle.dumps(out))
