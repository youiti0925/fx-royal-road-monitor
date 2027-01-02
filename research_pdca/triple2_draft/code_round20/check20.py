"""打ち切りの確かめ: 1分足の元ファイルを判断の時より前で切り、足から作り直して、同じ行(利確の置き方も)と同じ絵になるか。
python check20.py 0..7 / table"""
import gzip
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import legwave as W
import run20 as R
import common

import pandas as pd

F = W.F
# (版, 段, 脚の順で何番目の割合)
PICKS = [("BASE20", "S1", .1), ("BASE20", "S5", .9), ("BASE20", "S4", .1), ("BASE20", "S4", .9),
         ("B20_a", "S1", .5), ("B20_a", "S2", .5), ("BASE20", "S1", .9), ("BASE20", "S4", .5)]


def cut(k):
    variant, name, frac = PICKS[k]
    f = W.firsts(R.load(name)["res"][variant])
    idx = int(frac * len(f))
    r = f.iloc[idx]
    until = pd.Timestamp(r.time)
    lim = until.strftime("%Y%m%d%H:%M:%S")
    pics = W.OUT / "pictures"
    saved = pd.read_csv(W.OUT / "pictures.csv", encoding="utf-8-sig")
    with tempfile.TemporaryDirectory(dir=W.SCRATCH) as tmp:
        tmp = Path(tmp)
        (tmp / "data").mkdir()
        for year in range(2022, 2026):
            src = common.DATA / f"USDJPY_m1_{year}.csv.gz"
            with gzip.open(src, "rt") as a, gzip.open(tmp / "data" / src.name, "wt", compresslevel=1) as g:
                g.write(a.readline())
                for line in a:
                    t = line[:19]
                    if t[6:10] + t[0:2] + t[3:5] + t[11:19] < lim:
                        g.write(line)
        common.DATA = F.DATA = tmp / "data"
        common.CACHE = F.CACHE = tmp / "cache"
        P = F.params()
        bars = F.all_bars(P)
        for b in bars.values():          # 切った後に空になる年があると値の列の型が崩れるので、数の型に直して保存し直す
            for c in ("o", "h", "l", "c"):
                b[c] = b[c].astype(float)
        pd.to_pickle(bars, F.CACHE / "all.pkl")
        tf = W.LADDERS[name][1]
        assert bars["M1"].t.max() < until and bars[tf].end.iloc[-1] == until, "切れていない"
        rules, opt = next((x, o) for key, _, x, o in R.VARIANTS if key == variant)
        L, ev = R.build(name, [rules], bars)
        new = R.chosen20(ev[rules], **opt)
        rr = new[(new.time == r.time) & (new.side == r.side) & (new.kind == r.kind)]
        assert len(rr) == 1, (name, r.time, len(rr))
        cols = [c for c in r.index if c != "scene"]

        def eq(a, b):
            return a == b or (pd.isna(a) and pd.isna(b)) or (not isinstance(a, str) and abs(float(a) - float(b)) < 1e-9)
        diff = [c for c in cols if not eq(rr.iloc[0][c], r[c])]
        # 同じ絵になるか(切ったデータで描き直す)
        import plain20 as P20
        row = saved[(saved.decision_utc == r.time) & (saved.ladder == name) & (saved["set"].isin(["BASE20", "REF_A"]))
                    & (saved["set"] == ("BASE20" if variant == "BASE20" else "REF_A"))]
        pic_same = "not_drawn"
        if len(row) == 1:
            row = row.iloc[0]
            files = P20.files_of(tmp, row["set"], name, int(row.scene_in_set) - 1)
            P20.draw(row["set"], name, int(row.number), P20.row_tuple(rr.iloc[[0]]), files)
            pic_same = all(x.read_bytes() == (pics / x.name).read_bytes() for x in files)
        out = dict(k=k, variant=variant, ladder=name, time_utc=r.time, side=r.side, last_minute_after_cut=str(bars["M1"].t.max()),
                   columns_compared=len(cols), same_row=not diff, differs=";".join(diff), same_3_pictures=pic_same)
    pd.DataFrame([out]).to_csv(Path(W.SCRATCH) / f"cut20_{k}.csv", index=False)
    print(out)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        t = pd.concat([pd.read_csv(Path(W.SCRATCH) / f"cut20_{k}.csv") for k in range(len(PICKS))])
        t.to_csv(W.OUT / "check_cut.csv", index=False, encoding="utf-8-sig")
        print(t.to_string(index=False))
    else:
        cut(int(sys.argv[1]))
