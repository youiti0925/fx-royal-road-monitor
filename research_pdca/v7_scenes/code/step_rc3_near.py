"""手順RC3-2: 手前の端(記録だけ。○×にも止める条件にも入れない)。
主+重ねの各行で、入る時刻までに閉じた1分足(Bid)だけを見て、
 A=抜けてから(抜けた5分足を含む)入るまで / B=入る前24時間 の一番先の値(売り=安値、買い=高値)。
距離=入る向きの先を正(線と同じBidの端。買いの入る値段はAskなので、その分だけ短く出る)。1時間足の山谷=read.pivots と同じ左右5本(小=左右2本、v6h.local と同じ)で、入る時刻に決まっていたか。
照らし: python step_rc3_near.py check (100行を生のファイルから別の書き方 / 30行は後の足を消す)。"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent.parent
TAB = HERE / "tables"
M5, DAY = np.timedelta64(5, "m"), np.timedelta64(24, "h")


def rd(n): return pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)


def load():
    s = importlib.util.spec_from_file_location("rc3cy", HERE / "code/step_cy_build.py"); Y = importlib.util.module_from_spec(s); s.loader.exec_module(Y)
    m1, c, d = Y.A.load(); return Y, m1, d


def rows():
    M = rd("step_dw7_main.csv.gz"); M = M[M.組_合わせ.isin(["主", "重ね"])]
    ev = rd("step_bn_events.csv.gz").set_index("id").brk_t; tri = rd("step_bl_tri.csv.gz").set_index("id").c_break_t
    cf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")      # 三角: 確かめの向きに届いた足。同じ向きの最初の抜けがそれより前ならそちら
    brk = [(min(tri[i[:-3]], cf.届いた足_終わり[i[:-3]]) if cf.向きが今と[i[:-3]] == "同じ" else cf.届いた足_終わり[i[:-3]]) if f == "c_cf" else ev[i] for i, f in zip(M.id, M.形)]
    return M.assign(抜けた時刻=brk).reset_index(drop=True)


def pivot(a, q, n, k):
    """a=山なら高値・谷なら-安値。足qが、時刻Tまでに閉じた足 n 本で、左右k本の山に決まっているか。"""
    if q < k or q + k > n - 1: return False
    left, right = a[q - k:q].max(), a[q + 1:q + k + 1].max()
    return bool(a[q] > left and a[q] >= right) if k == 5 else bool(a[q] >= left and a[q] >= right)


def one(r, mt, lo, hi, op, ask, hend, hh, hl):
    sg = 1 if r.向き == "買い" else -1; T = np.datetime64(r.入る時刻_utc, "ns"); E = float(r.入る値段)
    risk = sg * (E - float(r.損切り)); tp = sg * (float(r.利確) - E)
    i1 = int(np.searchsorted(mt, T, "left")); assert mt[i1] == T and abs((ask if sg > 0 else op)[i1] - E) < 5e-4, r.id      # 買いは売値の始値、売りは買値の始値
    n = int(np.searchsorted(hend, T, "right")); o = {}
    for key, start in (("抜け後", np.datetime64(r.抜けた時刻, "ns") - M5), ("24h", T - DAY)):
        i0 = int(np.searchsorted(mt, start, "left")); assert i1 > i0, (r.id, key)
        x = hi[i0:i1] if sg > 0 else lo[i0:i1]
        j = i0 + int(np.argmax(sg * x)); v = float(x[j - i0]); dist = sg * (v - E)
        mark = "入る値段より先に無い" if dist <= 1e-9 else ("利確より手前" if dist < tp - 1e-9 else "利確の所まで・先まで付けた")
        # その値を持つ1時間足(開始の時刻が分の入っている時間)
        q = int(np.searchsorted(hend, mt[j], "right")); a = hh if sg > 0 else -hl
        same = q < n and abs(a[q] - sg * v) < 5e-4
        o.update({f"{key}_値": round(v, 3), f"{key}_時刻": str(mt[j])[:16], f"{key}_本数": i1 - i0, f"{key}_pips": round(100 * dist, 1),
                  f"{key}_損切り幅の倍": round(dist / risk, 2), f"{key}_利確との位置": mark,
                  f"{key}_1h山谷": "決まっていた" if same and pivot(a, q, n, 5) else "決まっていない",
                  f"{key}_1h小山谷": "決まっていた" if same and pivot(a, q, n, 2) else "決まっていない"})
    return dict(id=r.id, 形=r.形, 向き=r.向き, 入る時刻_utc=r.入る時刻_utc, 入る値段=r.入る値段, 損切り=r.損切り, 利確=r.利確, 組=r.組_合わせ,
                抜けた時刻=r.抜けた時刻, 損切り幅_pips=round(100 * risk, 1), 利確幅_pips=round(100 * tp, 1), **o)


def arrays(m1, d):
    return (m1.t.values.astype("datetime64[ns]"), m1.BidLow.values, m1.BidHigh.values, m1.BidOpen.values, m1.AskOpen.values, d.end["H1"], d.arr["H1"][1], d.arr["H1"][2])


def build():
    Y, m1, d = load(); A = arrays(m1, d)
    out = pd.DataFrame([one(r, *A) for r in rows().itertuples(index=False)])
    p = TAB / "step_rc3_near.csv.gz"
    import gzip
    with gzip.GzipFile(p, "wb", mtime=0) as f:
        f.write(("# 手順RC3-2 手前の端。記録だけ(○×にも止める条件にも入れない)。Bidの1分足、入る時刻までに閉じた足。\n" + out.to_csv(index=False)).encode())
    print(len(out), out.組.value_counts().to_dict())
    for key in ("抜け後", "24h"):
        for col in ("pips", "損切り幅の倍"):
            v = out[f"{key}_{col}"]; print(key, col, "下1割", round(v.quantile(.1), 2), "まん中", round(v.median(), 2), "上1割", round(v.quantile(.9), 2))
        for g in ("主", "重ね"):
            x = out[out.組 == g]; print(key, g, x[f"{key}_利確との位置"].value_counts().to_dict(), "手前のうち1h決まっていない", int(((x[f"{key}_利確との位置"] == "利確より手前") & (x[f"{key}_1h山谷"] == "決まっていない")).sum()),
                                   "小も無し", int(((x[f"{key}_利確との位置"] == "利確より手前") & (x[f"{key}_1h小山谷"] == "決まっていない")).sum()))
    print("R0193", out[out.id == "R0193"].T.to_string())


def check():
    base = Path(__file__).resolve().parents[3] / "data/ohlc/fxcm_m1"
    z = []
    for y in (2022, 2023, 2024):
        x = pd.read_csv(base / f"USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidHigh", "BidLow"])
        x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); z.append(x[x.t < "2024-02-01"])
    x = pd.concat(z).set_index("t").sort_index()
    H = x.resample("1h").agg({"BidHigh": "max", "BidLow": "min"}).dropna()
    T_ = rd("step_rc3_near.csv.gz"); R = rows().set_index("id"); bad = 0
    for rec in T_.sample(100, random_state=3).to_dict("records"):
        r = type("R", (), rec)
        sg = 1 if r.向き == "買い" else -1; T = pd.Timestamp(r.入る時刻_utc); col = "BidHigh" if sg > 0 else "BidLow"
        closed = H[H.index + pd.Timedelta("1h") <= T][col] * sg; v = list(closed.values[-400:]); times = list(closed.index[-400:])
        for key, start in (("抜け後", pd.Timestamp(R.抜けた時刻[r.id]) - pd.Timedelta("5min")), ("24h", T - pd.Timedelta("24h"))):
            w = x.loc[(x.index >= start) & (x.index < T), col] * sg; ext = w.max(); te = w.idxmax()
            got = getattr(r, f"{key}_値"); bad += abs(ext * sg - float(got)) > 5e-4
            bad += abs(round(100 * (ext - sg * float(r.入る値段)), 1) - float(getattr(r, f"{key}_pips"))) > .11
            for k, name in ((5, f"{key}_1h山谷"), (2, f"{key}_1h小山谷")):
                yes = False; hr = te.floor("1h")
                if hr in times:
                    q = times.index(hr)
                    if k <= q and q + k < len(v) and abs(v[q] - ext) < 5e-4:
                        yes = all((v[q] > v[q - s]) if k == 5 else (v[q] >= v[q - s]) for s in range(1, k + 1)) and all(v[q] >= v[q + s] for s in range(1, k + 1))
                bad += ("決まっていた" if yes else "決まっていない") != getattr(r, name)
    print("別の書き方100行: 違い", int(bad))
    Y, m1, d = load(); A = arrays(m1, d); diff = 0
    for r in rows().sample(30, random_state=5).itertuples(index=False):
        T = np.datetime64(r.入る時刻_utc, "ns"); i = int(np.searchsorted(A[0], T, "left")); n = int(np.searchsorted(A[5], T, "right"))
        cut = [A[0][:i + 1], A[1][:i + 1].copy(), A[2][:i + 1].copy(), A[3][:i + 1], A[4][:i + 1], A[5][:n], A[6][:n], A[7][:n]]
        cut[1][i] = cut[2][i] = np.nan                     # 入る足は始値だけ残す
        diff += one(r, *A) != one(r, *cut)
    print("後の足を消して30行: 違い", diff)


if __name__ == "__main__":
    check() if "check" in sys.argv else build()
