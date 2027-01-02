"""実験。観測専用 / 売買未使用。手順CN-4: そろった後の線の点どうしが一番近い所の本数と、その間に反対側へ動いた幅(ATR)。○×には使わない。
python -B step_cn_touch.py CG_DIR
gap = 隣り合う2点の足の番号の差(一番小さい組。同じなら先の組)。swing: 上の点の組 = (2点の高値の低い方 − 間の一番低い安値)/ATR、
下の点の組 = (間の一番高い高値 − 2点の安値の高い方)/ATR。間は2点の足も含む。マイナスは0。点が2つ未満は空。値段は Bid、ATR は型の足の時刻 T の値。"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


FA = _load("v7cntfa", "step_cg_facts.py")
read, np, pd, R = FA.read, FA.np, FA.pd, FA.R


def touch(d, tf, T, s):
    _o, h, l, _c = d.arr[tf]; atr = float(d.X["atr"][tf][d.n_at(tf, np.datetime64(T, "ns")) - 1])
    idx = lambda t: int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))
    up, dn = [idx(t) for t in s["up_t"]], [idx(t) for t in s["dn_t"]]; start = max(min(up), min(dn)); out = {}
    for name, pts in (("up", sorted(p for p in up if p >= start)), ("dn", sorted(p for p in dn if p >= start))):
        if len(pts) < 2: out[f"both_{name}_gap"] = out[f"both_{name}_swing"] = ""; continue
        a, b = min(zip(pts, pts[1:]), key=lambda q: q[1] - q[0])
        v = min(h[a], h[b]) - l[a:b + 1].min() if name == "up" else h[a:b + 1].max() - max(l[a], l[b])
        out[f"both_{name}_gap"] = b - a; out[f"both_{name}_swing"] = round(max(0.0, float(v)) / atr, 2)
    return out


def main(folder):
    m1, c = FA.S.load(FA.BI.CACHE); d = read.prep(c); F = {}
    for f in Path(folder).glob("cg_*of4.pkl"): F.update(pickle.loads(f.read_bytes()))
    X = R("step_cl_items.csv.gz"); Y = R("step_cl_items_tri.csv.gz"); bi = R("step_bi_table.csv.gz").set_index("id"); bl = R("step_bl_tri.csv.gz").set_index("id")
    rows = []
    for src, t, ix, key in (("線", X[X.K38_both2 != ""], bi, "time_utc"), ("三角", Y, bl, "c_break_t")):
        for i in t.id:
            rows.append(dict(id=i, src=src, tf=ix.at[i, "tf"], **touch(d, ix.at[i, "tf"], ix.at[i, key], F[i]["shape"])))
    out = pd.DataFrame(rows); assert out.id.is_unique
    head = "# 実験。観測専用 / 売買未使用。手順CN。○×には使わない。決め方 ../notes/step_cn.md\n"
    import gzip
    with open(HERE / "tables" / "step_cn_touch.csv.gz", "wb") as f, gzip.GzipFile("", "wb", fileobj=f, mtime=0) as g: g.write((head + out.to_csv(index=False)).encode())
    print("行", len(out), out.src.value_counts().to_dict())
    for k in ("both_up_gap", "both_dn_gap", "both_up_swing", "both_dn_swing"):
        v = pd.to_numeric(out[k], errors="coerce").dropna(); print(k, "ある行", len(v), "下から25%・まん中・75%", v.quantile([.25, .5, .75]).tolist())
    print(out[out.id == "X0877"].to_string(index=False))
    # 後の足を切る確かめ 30 行
    rng = np.random.RandomState(20270126); pick = out.id.values[np.sort(rng.choice(len(out), 30, replace=False))]; bad = 0; o = out.set_index("id")
    for i in pick:
        when = pd.Timestamp(bi.at[i, "time_utc"] if o.at[i, "src"] == "線" else bl.at[i, "c_break_t"]); d2 = read.prep(read.v5.C(m1[m1.t < when].reset_index(drop=True), when))
        got = touch(d2, o.at[i, "tf"], when, F[i]["shape"]); bad += any(got[k] != o.at[i, k] for k in got)
    print("後の足を切る確かめ 30 行、違い", bad)


if __name__ == "__main__":
    main(sys.argv[1])
