"""打ち切り試験: 判断の時より後の1分足を消したデータから作り直し、その時までの場面と絵が同じかを見る。
組ごとに2件、計10件。  python cut39.py list → 一覧 / python cut39.py <k>"""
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
OUT = HERE.parent / "round39"
SCR = Path(os.environ.get("R39_SCR", "/tmp/claude-0/s/297670254253/scratchpad/r39"))
PAIRS = ("S1", "S6", "S4", "S2", "S3")


def cases():
    out = []
    for n in PAIRS:
        p = pd.read_csv(SCR / f"pictures_{n}.csv", encoding="utf-8-sig").sort_values("decision_utc").reset_index(drop=True)
        for i in (len(p) // 4, 3 * len(p) // 4):
            r = p.iloc[i]
            out.append((n, int(r.number), r.picture))
    return out


if __name__ == "__main__":
    if sys.argv[1] == "list":
        for k, c in enumerate(cases()):
            print(k, c)
        sys.exit()
    k = int(sys.argv[1])
    name, number, picture = cases()[k]
    full = pd.read_csv(OUT / f"scenes_{name}_z38.csv", encoding="utf-8-sig")
    until = pd.Timestamp(full[full.number == number].iloc[0].time)
    tmp = SCR / "cut" / str(k)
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
    os.environ["R34_SCR"] = str(tmp / "r34")
    import lib39
    L = lib39.L
    import common
    import finder
    common.DATA = finder.DATA = data_dir
    L.REPO = tmp                                               # 売値と買値の差も切ったデータから読む
    assert str(common.CACHE) == str(finder.CACHE) == str(tmp / "cache") and not (tmp / "cache/all.pkl").exists()
    lib39.SCR = tmp / "rows"                                   # 行は自分の場所に作り直す
    lib39.SCR.mkdir()
    sys.argv = ["gen39.py", "noext", name]
    import runpy
    runpy.run_path(str(HERE / "gen39.py"), run_name="__main__")
    import tab39 as T
    import draw39 as D
    assert all(d.t.max() < until for d in T.BARS.values()) and T.BARS["M1"].t.max() == kept
    d = T.scenes("noext", (name,), "z38", "swing")
    d.to_csv(tmp / "new.csv", index=False, encoding="utf-8-sig")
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
    hit = D.D.rows_of(got[got.number == number])
    same_pic = False
    if len(hit):
        D.draw(T.BARS, next(hit.itertuples(index=False)), tmp / "cut.webp")
        same_pic = (tmp / "cut.webp").read_bytes() == (OUT / "pictures" / picture).read_bytes()
    o = dict(k=k, pair=name, picture=picture, decision_utc=str(until), last_minute_kept=str(kept), rows_up_to_here=len(old),
             columns=len(old.columns), rows_same=not diff, differs=";".join(diff), picture_same=same_pic)
    pd.DataFrame([o]).to_csv(SCR / "cut" / f"cut_{k}.csv", index=False)
    print(o, flush=True)
    for x in ("data", "cache", "rows", "r34"):
        shutil.rmtree(tmp / x, ignore_errors=True)
