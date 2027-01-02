"""打ち切り試験と行の点検。
python check21.py cut <段> <場面の順番(0..)> <通し番号か0>   判断の時より後の1分足を全部消して作り直す
python check21.py rows                                      基本の場面の行を、足の表から別の書き方で確かめる"""
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad")
OUT = HERE.parent / "round21"
import pandas as pd


def cut(ladder, k, number):
    tmp = SCR / f"cut21_{ladder}_{k}"
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "data").mkdir(parents=True)
    os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
    ref = pd.read_csv(OUT / f"scenes_{ladder}.csv", encoding="utf-8-sig")
    r = ref.iloc[k]
    until = pd.Timestamp(r.time)
    for y in range(2022, 2026):
        src = REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz"
        df = pd.read_csv(src)
        t = pd.to_datetime(df.iloc[:, 0], format="%m/%d/%Y %H:%M:%S.%f")
        df[(t < until).values].to_csv(tmp / "data" / src.name, index=False, compression={"method": "gzip", "compresslevel": 1})
    sys.path.insert(0, str(HERE))
    import entry21 as E
    import common
    common.DATA = E.F.DATA = tmp / "data"
    assert str(common.CACHE) == str(E.F.CACHE) == str(tmp / "cache")
    bars = E.F.all_bars(E.F.params())
    assert all(d.t.max() < until for d in bars.values())
    for d in bars.values():                      # 空になった年のファイルで列が文字の型になるので数に戻す
        for col in ("o", "h", "l", "c", "atr"):
            d[col] = d[col].astype(float)
    pd.to_pickle(bars, E.F.CACHE / "all.pkl")
    new = E.trades(E.Ladder(E.F.params(), bars, ladder).candidates("z38", "ANY"))
    row = new[(new.time == r.time) & (new.side == r.side)]
    cols = [c for c in ref.columns if c != "ladder"]

    def eq(a, b):
        if isinstance(a, str) or isinstance(b, str):
            return str(a) == str(b)
        return (pd.isna(a) and pd.isna(b)) or abs(float(a) - float(b)) < 1e-9
    diff = [c for c in cols if len(row) != 1 or not eq(row.iloc[0][c], r[c])]
    out = dict(ladder=ladder, scene=k, decision_utc=r.time, last_minute_after_cut=str(bars["M1"].t.max()), columns=len(cols),
               same=bool(len(row) == 1 and not diff), differs=";".join(diff), rows_up_to_then=int((pd.to_datetime(ref.time) <= until).sum()),
               rows_in_cut=len(new), pictures_same="")
    if number:
        import plain21 as P
        files = P.files_of(tmp, ladder, k)
        P.draw(ladder, number, next(row.itertuples()), files)
        out["pictures_same"] = sum(f.read_bytes() == (P.PNG / f.name).read_bytes() for f in files)
    pd.DataFrame([out]).to_csv(SCR / f"check21_cut_{ladder}_{k}.csv", index=False)
    print(out)
    shutil.rmtree(tmp, ignore_errors=True)


def rows():
    sys.path.insert(0, str(HERE))
    import entry21 as E
    bars = E.F.all_bars(E.F.params())
    bad, total = [], 0
    for n in E.ORDER:
        d = pd.read_csv(OUT / f"scenes_{n}.csv", encoding="utf-8-sig")
        b = bars[E.LADDERS[n][1]]
        for r in d.itertuples():
            total += 1
            s = 1 if r.side == "long" else -1
            t, e5 = r.i, r.end_i
            x = b.iloc[:t + 1]
            o, c = x.o * s, x.c * s
            h, l = (x.h, x.l) if s > 0 else (-x.l, -x.h)
            end, low, start = h.iloc[e5], l.iloc[e5 + 1:t + 1].min(), s * r.wave_start
            stop = low - 0.5 * x.atr.iloc[t]
            body, ap = c.iloc[t] - o.iloc[t], x.atr.iloc[t - 1]
            up, dn = h.iloc[t] - max(o.iloc[t], c.iloc[t]), min(o.iloc[t], c.iloc[t]) - l.iloc[t]
            ok = dict(
                P=body > 0 and dn >= 2 * body - 1e-9 and up <= 0.5 * body + 1e-9,
                E=body > 0 and c.iloc[t - 1] < o.iloc[t - 1] and o.iloc[t] <= c.iloc[t - 1] + 1e-9 and c.iloc[t] >= o.iloc[t - 1] - 1e-9
                  and body > o.iloc[t - 1] - c.iloc[t - 1] and up <= body + 1e-9,
                H=body > 0 and c.iloc[t - 2] < o.iloc[t - 2] and c.iloc[t] > h.iloc[t - 2]
                  and max(o.iloc[t - 1], c.iloc[t - 1]) <= o.iloc[t - 2] + 1e-9 and min(o.iloc[t - 1], c.iloc[t - 1]) >= c.iloc[t - 2] - 1e-9,
                L=body >= ap - 1e-9 and up <= body + 1e-9)
            zl = [l.iloc[t - 1 if k == "H" else t] for k in r.types.split("+")]
            tests = dict(
                time=str(x.end.iloc[t]) == r.time, entry=abs(s * r.entry - c.iloc[t]) < 0.002,
                target=abs(s * r.target - end) < 0.002 and h.iloc[e5:t + 1].max() <= end + 1e-9,
                stop=abs(s * r.stop - stop) < 0.002, rr=(end - c.iloc[t]) / (c.iloc[t] - stop) >= 2 - 1e-6,
                types=all(ok[k] for k in r.types.split("+")),
                zone_low=all(0.382 - 1e-9 <= (end - v) / (end - start) <= 0.618 + 1e-9 for v in zl),
                zone_deep=(end - low) / (end - start) <= 0.618 + 1e-9)
            bad += [(n, r.Index, k) for k, v in tests.items() if not v]
        assert not d.duplicated(["side", "start_p", "end_i"]).any()
    pd.DataFrame(bad, columns=["ladder", "row", "test"]).to_csv(OUT / "check_rows.csv", index=False)
    print("rows", total, "bad", len(bad), bad[:5])


if __name__ == "__main__":
    if sys.argv[1] == "cut":
        cut(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else:
        rows()
