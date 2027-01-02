"""打ち切り試験: 判断の時より後の1分足を消したデータから作り直し、その時までの行と絵が同じかを見る。
絵を描いた場面から10件(5分・15分足7、1分足3)。  python cut36.py list → 一覧 / python cut36.py <k>"""
import gzip
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / "round36"
BASE = Path(os.environ.get("R36_SCR", "/tmp/claude-0/s/297670254253/scratchpad/r36")) / "cut"


def cases():
    p = pd.read_csv(OUT / "pictures.csv", encoding="utf-8-sig")
    out = []
    for s, want in (("a", 7), ("b", 3)):
        d = p[p.set == s].sort_values("decision_utc")
        first = d.drop_duplicates(["etype", "form"])            # 入りの種類と形ごとに1つずつ
        rest = d.drop(first.index)
        rest = rest.iloc[[int((i + 0.5) * len(rest) / want) for i in range(want)]]
        pick = pd.concat([first, rest]).iloc[:want]
        out += [(s, int(r.n), r.picture, r.etype, r.form) for r in pick.itertuples()]
    return out


if __name__ == "__main__":
    if sys.argv[1] == "list":
        for k, c in enumerate(cases()):
            print(k, c)
        sys.exit()

    k = int(sys.argv[1])
    s, number, picture, etype, form = cases()[k]
    name, lads = ("scenes_main_m5_4hsame", ("S1", "S6")) if s == "a" else ("scenes_main_m1_4hsame", ("S4",))
    full = pd.read_csv(OUT / f"{name}.csv", encoding="utf-8-sig")
    until = pd.Timestamp(full[full.number == number].iloc[0].time)
    tmp = BASE / str(k)
    shutil.rmtree(tmp, ignore_errors=True)
    data_dir = tmp / "data/ohlc/fxcm_m1"
    data_dir.mkdir(parents=True)
    kept = None
    for y in (2022, 2023, 2024, 2025):
        fn = f"USDJPY_m1_{y}.csv.gz"
        with gzip.open(REPO / "data/ohlc/fxcm_m1" / fn, "rt") as fh:
            head = fh.readline()
            lines = [] if pd.Timestamp(f"{y}-01-01") >= until else fh.readlines()
        if lines:
            ts = pd.to_datetime(pd.Series([x[:23] for x in lines]), format="%m/%d/%Y %H:%M:%S.%f")
            keep = ((ts < until) & (ts < pd.Timestamp("2025-07-01"))).values
            lines = [x for x, f in zip(lines, keep) if f]
            if keep.any():
                kept = ts[keep].max() if kept is None else max(kept, ts[keep].max())
        with gzip.open(data_dir / fn, "wt", compresslevel=1) as fh:
            fh.write(head)
            fh.writelines(lines)
    assert kept < until

    os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
    import lib36 as L
    import common
    import finder
    common.DATA = finder.DATA = data_dir
    L.REPO = tmp                                               # 売値と買値の差も切ったデータから読む
    assert str(common.CACHE) == str(finder.CACHE) == str(tmp / "cache") and not (tmp / "cache/all.pkl").exists()
    import tab36 as T
    import draw36 as D
    P, bars = L.Z.load()
    assert all(d.t.max() < until for d in bars.values()) and bars["M1"].t.max() == kept
    K = L.Book(list(lads), "whole", P=P, bars=bars)
    C = L.Ctx(K)
    data = {n: L.make(K.lad[n], C) for n in lads}
    d = T.sel(data, lads, wave="whole", same4=True)
    sp = np.asarray(L.spread(d.time), float)          # 空の年のファイルがあると型が崩れる
    x = L.Q.table_out(d)
    x["spread_pips"] = np.round(sp, 2)
    x["still_2x_after_spread"] = (d.target_pips.values - sp) >= 2 * (d.stop_pips.values + sp) - 1e-6
    x.to_csv(tmp / "new.csv", index=False, encoding="utf-8-sig")
    got = pd.read_csv(tmp / "new.csv", encoding="utf-8-sig")
    old = full[pd.to_datetime(full.time) <= until].reset_index(drop=True)
    got = got[pd.to_datetime(got.time) <= until].reset_index(drop=True)
    diff = []
    if len(got) != len(old):
        diff.append(f"rows {len(got)} != {len(old)}")
    else:
        for c in old.columns:
            if c not in got:
                if old[c].notna().any():
                    diff.append("no column " + c)
                continue
            a, b = got[c], old[c]
            ok = np.allclose(a.astype(float), b.astype(float), equal_nan=True) if b.dtype.kind in "fib" and a.dtype.kind in "fib" \
                else (a.fillna("").astype(str) == b.fillna("").astype(str)).all()
            if not ok:
                diff.append(c)
    same_pic = False
    hit = D.rows_of(got[got.number == number])
    if len(hit):
        D.draw_one(bars, next(hit.itertuples(index=False)), tmp / "cut.webp")
        same_pic = (tmp / "cut.webp").read_bytes() == (OUT / "pictures" / picture).read_bytes()
    o = dict(k=k, set=s, picture=picture, etype=etype, form=form, decision_utc=str(until), last_minute_kept=str(kept),
             rows_up_to_here=len(old), columns=len(old.columns), rows_same=not diff, differs=";".join(diff), picture_same=same_pic)
    pd.DataFrame([o]).to_csv(BASE / f"cut_{k}.csv", index=False)
    print(o, flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
