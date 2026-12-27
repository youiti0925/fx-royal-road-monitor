"""M238 の 1 回だけの確認。決まりは ../PREREG.md。実験であり王道の本番の成績ではない(study_gate は通していない)。
点検役のきびしい当て方(experiment_1y/check/mine.py の mode='ask')と同じ式。"""
import gzip, io, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1] / "tables"
P = 0.01
ORIG = "元の一覧(反転の型+抜けた線)"
START, END = pd.Timestamp("2023-02-01"), pd.Timestamp("2024-02-01")
NEV = 10 ** 9


def load(end=END):
    """end より前の 1 分足だけを解く(end の行に当たったら読むのをやめる)。"""
    parts = []
    for y in range(2022, end.year + 1):
        buf = io.StringIO()
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            buf.write(f.readline())
            last = None
            for line in f:
                day = pd.Timestamp(year=int(line[6:10]), month=int(line[:2]), day=int(line[3:5]))
                if day >= end:
                    break
                assert last is None or day >= last       # 日付順であること
                last = day
                buf.write(line)
        buf.seek(0)
        d = pd.read_csv(buf)
        d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d)
    m = pd.concat(parts).sort_values("t").reset_index(drop=True)
    assert m.t.max() < end
    return m


class Mk:
    def __init__(self, M):
        self.M = M
        self.T = M.t.values.astype("datetime64[ns]")
        self.B = {k: M["Bid" + k].values for k in ("Open", "High", "Low", "Close")}
        self.A = {k: M["Ask" + k].values for k in ("Open", "High", "Low", "Close")}
        self.bars = {}
        for tf, f in (("M5", "5min"), ("M15", "15min")):
            g = M.groupby(M.t.dt.floor(f)).BidClose.last()
            self.bars[tf] = ((g.index + pd.Timedelta(f)).values.astype("datetime64[ns]"), g.values)

    def first(self, mask_fn, i, cut):
        L, j, n = 2048, i, min(cut, len(self.T))
        while j < n:
            k = min(n, j + L)
            m = mask_fn(j, k)
            if m.any():
                return j + int(np.argmax(m))
            j, L = k, L * 4
        return NEV

    def trade(self, tf, when, s, ref, ds, dt, tstop, extra):
        """when=合図の足の終わり、ref=その bid 終値。戻り (net pips, 決着の分足, kind, 入る分足)。"""
        T, A, B = self.T, self.A, self.B
        ends = self.bars[tf][0]
        i = int(np.searchsorted(T, when))
        if i >= len(T):
            return (np.nan, NEV, "open", i)
        e = int(np.searchsorted(ends, when))
        cut = NEV
        if tstop and e + tstop < len(ends):
            cut = int(np.searchsorted(T, ends[e + tstop]))
        stop, tgt = round(ref - s * ds, 6), round(ref + s * dt, 6)
        side_in, side_out = (A, B) if s > 0 else (B, A)
        entry = side_in["Open"][i]
        H, Lo = side_out["High"], side_out["Low"]
        if s > 0:
            si = self.first(lambda a, b: Lo[a:b] <= stop, i, cut)
            ti = self.first(lambda a, b: H[a:b] >= tgt - 1e-9, i, cut)
        else:
            si = self.first(lambda a, b: H[a:b] >= stop, i, cut)
            ti = self.first(lambda a, b: Lo[a:b] <= tgt + 1e-9, i, cut)
        if si == NEV and ti == NEV:
            if cut >= NEV:
                return (np.nan, NEV, "open", i)
            x = min(cut, len(T) - 1)
            px, kind = side_out["Open"][x], "time"
        elif si <= ti:
            x, kind = si, "stop"
            o = side_out["Open"][x]
            px = min(stop, o) if s > 0 else max(stop, o)
        else:
            x, kind, px = ti, "target", tgt
        return (s * (px - entry) / P - extra, x, kind, i)


# 出口: (入る足, 損切りの倍率, 利確(損切り幅, 一覧の利確幅), 時間切れの本数, 足の組)
FORMS = {"H1>M5(主)": ("M5", 2.0, lambda ds, dt: 0.1 * dt, None, ("H1>M5",)),
         "M15>M5(参考)": ("M5", 1.5, lambda ds, dt: 0.1 * dt, 48, ("M15>M5",)),
         "大きい波(参考)": ("M15", 1.5, lambda ds, dt: 0.3 * ds, None, ("H4>M15", "H1>M15"))}


def pick(d, lads):
    x = d[d.ladder.isin(lads)]
    return x.sort_values("time", kind="stable").drop_duplicates(["side", "opp"]).reset_index(drop=True)


def run(mk, d, form, extra):
    tf, sm, tfn, ts, _ = FORMS[form]
    rows = []
    for r in d.itertuples():
        s = 1 if r.side == "long" else -1
        ds = sm * s * (r.entry - r.stop)
        dt = tfn(ds, s * (r.target - r.entry))
        net, x, kind, i = mk.trade(tf, np.datetime64(r.time, "ns"), s, r.entry, ds, dt, ts, extra)
        rows.append(dict(time=r.time, side=r.side, etype=r.etype, pattern=r.pattern, signal_close=r.entry,
                         stop=round(r.entry - s * ds, 5), target=round(r.entry + s * dt, 5),
                         stop_pips=round(ds / P, 1), target_pips=round(dt / P, 1),
                         fill=(mk.A if s > 0 else mk.B)["Open"][i] if i < len(mk.T) else np.nan,
                         exit_time=pd.Timestamp(mk.T[x]) if x < NEV else pd.NaT, kind=kind, net=net))
    return pd.DataFrame(rows)
