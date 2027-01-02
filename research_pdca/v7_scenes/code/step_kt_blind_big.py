"""K06 と K01 を、文(draft_count/items_text_big.csv)と 1 分足だけから作り直す。観測専用・実験。
勝ち負けは読まない。使い方: python3 -B step_kt_blind_big.py 出力フォルダ
"""
import glob, sys
from pathlib import Path
import numpy as np
import pandas as pd

V7 = Path(__file__).resolve().parents[1]
RP = V7.parent
ROOT = RP.parent
CUT = pd.Timestamp("2024-02-01")
H1 = pd.Timedelta(hours=1)
LAST20 = ("X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 "
          "X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256").split()


def table(path, **kw):
    return pd.read_csv(path, dtype=str, keep_default_na=False, comment="#", **kw)


def load_m1():
    parts = []
    for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
        d = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.t < CUT])  # 2024-02-01 以後はすぐ捨てる
    d = pd.concat(parts).sort_values("t", kind="stable")
    d = d.drop_duplicates("t", keep="first")  # どれを残すかは文に無い
    d.columns = ["o", "h", "l", "c", "t"]
    return d.set_index("t")


AGG = dict(o="first", h="max", l="min", c="last")


def bars_h1(m):
    b = m.groupby(m.index.floor("h")).agg(AGG)
    b["end"] = b.index + H1
    return b


def bars_h4(m):
    ny = m.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    key = (ny + pd.Timedelta(hours=7)).floor("4h")
    b = m.groupby(key).agg(AGG)
    end_ny = b.index + pd.Timedelta(hours=4) - pd.Timedelta(hours=7)
    b["end"] = (end_ny.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward")
                .tz_convert("UTC").tz_localize(None))
    pc = b.c.shift()
    tr = np.maximum(b.h - b.l, np.maximum((b.h - pc).abs(), (b.l - pc).abs()))
    tr.iloc[0] = b.h.iloc[0] - b.l.iloc[0]
    b["atr"] = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    return b


class Bars:
    def __init__(self, m):
        self.m = m
        self.h1 = bars_h1(m)
        self.h4 = bars_h4(m)
        self.h1end = self.h1.end.values
        self.h4end = self.h4.end.values


def k06(B, T, side):
    # 閉じた 1 時間足(閉じる時刻 <= T)
    n = int(np.searchsorted(B.h1end, np.datetime64(T), side="right"))
    part = B.m.iloc[B.m.index.searchsorted(T.floor("h")):B.m.index.searchsorted(T)]
    need = 23 if len(part) else 24
    start = n - need
    if start < 1:
        return dict(K06="文に無い", why="足が足りない")
    w = B.h1.iloc[start:n]
    o, h, l, c = [list(w[x].values) for x in "ohlc"]
    first = w.index[0]
    if len(part):
        o.append(part.o.iloc[0]); h.append(part.h.max()); l.append(part.l.min()); c.append(part.c.iloc[-1])
    base = B.h1end[start - 1]
    j = int(np.searchsorted(B.h4end, base, side="right")) - 1
    A = B.h4.atr.iloc[j] if j >= 0 else np.nan
    h, l = np.array(h), np.array(l)
    drop = np.maximum.accumulate(h) - l
    rise = h - np.minimum.accumulate(l)
    jf, jr = int(drop.argmax()), int(rise.argmax())  # argmax は古い方
    D, R = drop[jf], rise[jr]
    if not np.isfinite(A):
        mark = "文に無い"
    elif max(D, R) < 3 * A:
        mark = "なし"
    elif jf == jr and int(h[:jf + 1].argmax()) == jf and int(l[:jr + 1].argmin()) == jr:
        mark = "急落" if c[jf] < o[jf] else "急騰"
    else:
        mark = "急落" if D >= R else "急騰"
    if mark == "急落":
        ans = "×"
    elif mark == "急騰" and side == 1 and D >= 3 * A and jf > jr:
        ans = "×"
    elif mark == "文に無い":
        ans = "文に無い"
    else:
        ans = "○"
    if T - first > pd.Timedelta(hours=120):
        ans = "分からない"
    return dict(K06=ans, mark=mark, A_pips=round(A * 100, 1), drop_atr=round(D / A, 2),
                rise_atr=round(R / A, 2), jf=jf, jr=jr, nbars=len(h))


class Funda:
    def __init__(self):
        def num(path, dc, vc):
            d = table(path)
            d[vc] = pd.to_numeric(d[vc], errors="coerce")
            d = d.dropna(subset=[vc]).sort_values(dc)
            return d[[dc, vc]].rename(columns={dc: "d", vc: "v"}).reset_index(drop=True)
        self.us = num(RP / "rates_direction/data/DGS10.csv", "observation_date", "DGS10")
        self.jp = num(RP / "v7_checks/data/jgb10y_mof.csv", "date", "jp10y")
        self.sp = num(RP / "yucheru_claims/data/SP500.csv", "observation_date", "SP500")
        self.fed = table(RP / "funda_data/data/fed_stance.csv").sort_values("datetime_utc")
        self.boj = table(RP / "funda_data/data/boj_stance.csv").sort_values("datetime_utc")
        cs = table(RP / "funda_data/data/currency_strength_daily.csv")
        cs = cs[cs.date < "2024-02-01"].sort_values("date")
        self.cs = cs

    def k01(self, T, side):
        D = T.tz_localize("UTC").tz_convert("America/New_York").strftime("%Y-%m-%d")
        f = {}
        us = self.us[self.us.d < D]
        f["rate"] = None
        if len(us) >= 21:
            now, prev = us.iloc[-1], us.iloc[-21]
            jn, jp = self.jp[self.jp.d < D], self.jp[self.jp.d <= prev.d]
            if len(jn) and len(jp):
                f["rate"] = sign(round((now.v - jn.v.iloc[-1]) - (prev.v - jp.v.iloc[-1]), 6))
        ts = T.strftime("%Y-%m-%d %H:%M")
        fed = self.fed[self.fed.datetime_utc.str[:16] < ts]
        boj = self.boj[self.boj.datetime_utc.str[:16] < ts]
        f["cb"] = None
        if len(fed) and len(boj):
            fp = sign(float(fed.change_bp.iloc[-1]))
            bp = {"tightening_step": -1, "easing_kept": 1}.get(boj.label.iloc[-1], 0)
            f["cb"] = sign(fp + bp)
        cs = self.cs[self.cs.usable_from <= D].tail(20)
        f["cur"] = None
        if len(cs) == 20:
            f["cur"] = sign(round(cs.strength_USD.astype(float).sum() - cs.strength_JPY.astype(float).sum(), 6))
        sp = self.sp[self.sp.d < D]
        f["risk"] = None
        if len(sp) >= 21:
            f["risk"] = sign(round((sp.v.iloc[-1] / sp.v.iloc[-21] - 1) * 100, 6))
        g = sum(v == side for v in f.values() if v is not None)
        b = sum(v == -side for v in f.values() if v is not None)
        ans = "分からない" if g + b == 0 else ("○" if g > b else "×")
        return dict(K01=ans, g=g, b=b, **{k: ("無し" if v is None else v) for k, v in f.items()})


def sign(x):
    return int(x > 0) - int(x < 0)


def scenes():
    s = table(V7 / "tables/step_dw7_main.csv.gz", usecols=["id", "向き", "入る時刻_utc", "組_合わせ"])
    ex = set(LAST20) | {i + "_cf" for i in LAST20}
    return s[~s.id.isin(ex)].reset_index(drop=True)


def side_of(x):
    return {"買い": 1, "上": 1, "1": 1, "+1": 1, "売り": -1, "下": -1, "-1": -1}[x]


def main(out):
    out = Path(out)
    m = load_m1()
    B, F, s = Bars(m), Funda(), scenes()
    rows = []
    for r in s.itertuples(index=False):
        T, side = pd.Timestamp(r.入る時刻_utc).tz_localize(None), side_of(r.向き)
        rows.append(dict(id=r.id, 組=r.組_合わせ, **k06(B, T, side), **F.k01(T, side)))
    a = pd.DataFrame(rows)
    a.to_csv(out / "answers.csv", index=False)
    print("rows", len(a), a.K06.value_counts().to_dict(), a.K01.value_counts().to_dict())

    # 入る時刻より後を全部消した 20 行
    pick = list(range(0, len(s), max(1, len(s) // 20)))[:20]
    bad = []
    for i in pick:
        r = s.iloc[i]
        T, side = pd.Timestamp(r["入る時刻_utc"]).tz_localize(None), side_of(r["向き"])
        D = T.tz_localize("UTC").tz_convert("America/New_York").strftime("%Y-%m-%d")
        ts = T.strftime("%Y-%m-%d %H:%M")
        G = Funda()
        G.us, G.jp, G.sp = G.us[G.us.d < D], G.jp[G.jp.d < D], G.sp[G.sp.d < D]
        G.fed = G.fed[G.fed.datetime_utc.str[:16] < ts]
        G.boj = G.boj[G.boj.datetime_utc.str[:16] < ts]
        G.cs = G.cs[G.cs.usable_from <= D]
        x = k06(Bars(m[m.index < T]), T, side)
        y = G.k01(T, side)
        if x["K06"] != a.K06.iloc[i] or y["K01"] != a.K01.iloc[i]:
            bad.append(r["id"])
    print("cut-after-T rows", len(pick), "changed", len(bad), bad)


if __name__ == "__main__":
    main(sys.argv[1])
