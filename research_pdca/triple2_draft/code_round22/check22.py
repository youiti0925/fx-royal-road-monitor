"""打ち切り試験と行の点検。
python check22.py cut <段> <版> <場面の順番(0..)>   判断の時より後の1分足を全部消して作り直す
python check22.py rows                             場面の行を、足の表から別の書き方で確かめる"""
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad")
OUT = HERE.parent / "round22"
import numpy as np
import pandas as pd

BASE_NUM = {"C1": 100, "C2_6": 200, "C3": 300}


def eq(a, b):
    a, b = (np.nan if isinstance(x, str) and x == "" else x for x in (a, b))
    if isinstance(a, str) or isinstance(b, str):
        return str(a) == str(b) or (pd.isna(a) and pd.isna(b))
    return (pd.isna(a) and pd.isna(b)) or abs(float(a) - float(b)) < 1e-9


def cut(ladder, variant, k):
    tmp = SCR / f"cut22_{ladder}_{variant}_{k}"
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "data").mkdir(parents=True)
    os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
    ref = pd.read_csv(OUT / f"scenes_{ladder}.csv", encoding="utf-8-sig")
    ref = ref[ref.variant == variant].reset_index(drop=True)
    r = ref.iloc[k]
    until = pd.Timestamp(r.time)
    for y in range(2022, 2026):
        src = REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz"
        df = pd.read_csv(src)
        t = pd.to_datetime(df.iloc[:, 0], format="%m/%d/%Y %H:%M:%S.%f")
        df[(t < until).values].to_csv(tmp / "data" / src.name, index=False, compression={"method": "gzip", "compresslevel": 1})
    sys.path.insert(0, str(HERE))
    import entry22 as E
    import common
    common.DATA = E.F.DATA = tmp / "data"
    assert str(common.CACHE) == str(E.F.CACHE) == str(tmp / "cache")
    bars = E.F.all_bars(E.F.params())
    assert all(d.t.max() < until for d in bars.values())
    for d in bars.values():
        for col in ("o", "h", "l", "c", "atr"):
            d[col] = d[col].astype(float)
    pd.to_pickle(bars, E.F.CACHE / "all.pkl")
    new = E.Ladder(E.F.params(), bars, ladder).build("z38")[variant]
    row = new[(new.time == r.time) & (new.side == r.side)]
    cols = [c for c in ref.columns if c not in ("ladder", "variant")]
    diff = [c for c in cols if len(row) != 1 or not eq(row.iloc[0][c], r[c])]
    out = dict(ladder=ladder, variant=variant, scene=k, decision_utc=r.time, last_minute_after_cut=str(bars["M1"].t.max()),
               columns=len(cols), same=bool(len(row) == 1 and not diff), differs=";".join(diff),
               rows_up_to_then=int((pd.to_datetime(ref.time) <= until).sum()), rows_in_cut=len(new), pictures_same="")
    drawn = pd.read_csv(OUT / "pictures.csv", encoding="utf-8-sig")
    hit = drawn[(drawn.variant == variant) & (drawn.ladder == ladder) & (drawn.scene == k + 1)]
    if len(hit):
        import plain22 as P
        files = P.files_of(tmp, variant, ladder, k)
        P.draw_one(variant, ladder, int(hit.number.iloc[0]), next(row.itertuples()), files)
        out["pictures_same"] = sum(f.read_bytes() == (P.PNG / f.name).read_bytes() for f in files)
    pd.DataFrame([out]).to_csv(SCR / f"check22_cut_{ladder}_{variant}_{k}.csv", index=False)
    print(out)
    shutil.rmtree(tmp, ignore_errors=True)


def rows():
    sys.path.insert(0, str(HERE))
    import entry22 as E
    bars = E.F.all_bars(E.F.params())
    bad, total = [], 0
    for n in E.ORDER:
        d = pd.read_csv(OUT / f"scenes_{n}.csv", encoding="utf-8-sig")
        b = bars[E.LADDERS[n][1]]
        for v, g in d.groupby("variant"):
            assert not g.duplicated(["side", "start_p", "end_i"]).any()
            for r in g.itertuples():
                total += 1
                s = 1 if r.side == "long" else -1
                t, e5, L = r.i, r.end_i, r.low_i
                x = b.iloc[:t + 1]
                o, c = x.o.values * s, x.c.values * s
                h, l = (x.h.values, x.l.values) if s > 0 else (-x.l.values, -x.h.values)
                end, start = h[e5], s * r.wave_start
                stop = l[r.stop_i] - 0.5 * x.atr.iloc[t]
                pivot = lambda a, m, sign: m + 2 <= t and all(sign * a[m] >= sign * a[m + j] for j in (-2, -1, 1, 2))
                tests = dict(
                    time=str(x.end.iloc[t]) == r.time, entry=abs(s * r.entry - c[t]) < 0.002,
                    low=abs(l[L] - l[e5 + 1:t + 1].min()) < 1e-9, target=abs(s * r.target - end) < 0.002 and h[e5:t + 1].max() <= end + 1e-9,
                    stop=abs(s * r.stop - stop) < 0.002, rr=(end - c[t]) / (c[t] - stop) >= 2 - 1e-6,
                    zone_deep=(end - l[L]) / (end - start) <= 0.618 + 1e-9,
                    zone_low=v in ("C0", "C1") or (end - l[L]) / (end - start) >= 0.382 - 1e-9)
                lv = s * r.level
                if v == "C1":
                    a = r.a1
                    ap = x.atr.iloc[a - 1]
                    tests.update(next_bar=a == t - 1 and c[t] > h[a] and abs(lv - h[a]) < 0.002,
                                 size=c[a] - o[a] >= ap - 1e-9 or min(o[a], c[a]) - l[a] >= ap - 1e-9)
                if v.startswith("C2"):
                    m, need = r.a1, {"C2_3": 3, "C2_6": 6, "C2_12": 12, "C2_6r": 6}[v]
                    tests.update(pivot=e5 < m < L and pivot(h, m, 1) and abs(lv - h[m]) < 0.002, bars=t - L >= need, brk=c[t] > lv,
                                 first=(c[t - 1] <= lv + 1e-9) if v == "C2_6r" else not (c[L + 1:t] > lv + 1e-9).any())
                if v in ("C3", "C3h", "C4"):
                    nb, low3, m = r.a1, r.a2, r.a3
                    tests.update(pivot=pivot(l, m, -1) and l[m] > l[L], order=L < nb < m <= low3 <= t or L < nb < low3 <= t,
                                 bounce=abs(lv - h[nb]) < 0.002 and h[nb] >= h[L + 1:m].max() - 1e-9, brk=c[t] > lv,
                                 first=not (c[m + 2:t] > lv + 1e-9).any(), higher=l[low3] > l[L])
                bad += [(n, v, r.Index, k) for k, ok in tests.items() if not ok]
    pd.DataFrame(bad, columns=["ladder", "variant", "row", "test"]).to_csv(OUT / "check_rows.csv", index=False)
    print("rows", total, "bad", len(bad), bad[:8])


if __name__ == "__main__":
    if sys.argv[1] == "cut":
        cut(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    else:
        rows()
