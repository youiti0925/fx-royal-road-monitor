"""ボリンジャー第 80 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
r73(T=30)の場面を 1 場面 1 行に並べるだけ。合計・勝ち数・勝率は出さない。
場面の pips は r79_count.py と同じ決まり(1 回入るたびに 0.5 pips 引く。入り直しは rr_ok=yes の物だけで、そうでない回とその後は捨てる)。
入る前の状況は r74_state.csv の「入る前」の列をそのまま(r78 の区切りの組も足す)。d3_move / range24 は 1 分足(2024-01-31 まで)から計算。
BUY は Bid、SELL は Ask。使う足は開始時刻が entry_utc より前の足だけ。
  python3 -B research_pdca/bb_playbook/code/r80_scenes.py"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
TAB = ROOT / "research_pdca/bb_playbook/tables"
K = ["row", "N", "attempt", "side", "entry_utc"]
CUT = pd.Timestamp("2024-02-01")
PRE = ["h1_sma20_slope_pips", "h1_close_vs_sma20_pips", "h4_sma20_slope_pips", "d3_pos", "pre30_move_pips", "pre120_move_pips",
       "m5_atr14_pips", "stop_over_atr", "m5_bb_width_pips", "m1_last5_range_pips", "hour_utc", "weekday"]


def bars():
    out = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", chunksize=20000):
            ch["DateTime"] = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
            out.append(ch[ch.DateTime < CUT])
            if (ch.DateTime >= CUT).any():
                break
    d = pd.concat(out).drop_duplicates("DateTime").sort_values("DateTime").set_index("DateTime")
    assert d.index[-1] < CUT
    return d


def main():
    R = pd.read_csv(TAB / "r73_reentry.csv", comment="#")
    R = R[R["T"] == 30].sort_values(K + ["leg"]).reset_index(drop=True)
    bad = R[(R.leg > 1) & (R.rr_ok != "yes")].groupby(K).leg.min().rename("cut")
    U = R.merge(bad, on=K, how="left")
    U = U[U.cut.isna() | (U.leg < U.cut)].copy()
    U["pips"] = (U.leg_out_price - U.leg_entry_price) * np.where(U.side == "buy", 1, -1) * 100 - 0.5
    assert U.pips.notna().all()
    assert round(U.pips.sum()) == 3990  # r78_count.py と同じ確かめ(表示はしない)
    c = U.groupby(K).agg(legs=("leg", "size"), scene_pips=("pips", "sum"), first_stop_pips=("leg_stop_pips", "first"),
                         first_exit=("leg_reason", "first"), last_exit=("leg_reason", "last"),
                         exits=("leg_reason", " ".join)).reset_index()
    S = pd.read_csv(TAB / "r74_state.csv", comment="#")
    d = c.merge(S[K + ["entry_price", "stop_pips", "target"] + PRE], on=K, how="left", validate="one_to_one")
    assert len(d) == len(c) and d.entry_price.notna().all()
    assert np.allclose(d.first_stop_pips, d.stop_pips, atol=0.051)

    D = bars()
    T = D.index
    new = []
    for q in d.itertuples(index=False):
        sg = 1 if q.side == "buy" else -1
        p = "Bid" if sg > 0 else "Ask"
        t = pd.Timestamp(q.entry_utc)
        C = D[p + "Close"]
        i = T.searchsorted(t)
        last = C.iloc[i - 1]
        old = C.iloc[T.searchsorted(t - pd.Timedelta(hours=72)) - 1]
        w = D.iloc[T.searchsorted(t - pd.Timedelta(hours=24)):i]
        move = round(float(sg * (last - old) * 100), 1)
        pre120 = round(float(sg * (last - C.iloc[T.searchsorted(t - pd.Timedelta(minutes=120)) - 1]) * 100), 1)
        new.append(dict(d3_move_pips=move, d3_same_dir="○" if move > 0 else "×", range24_bars=len(w),
                        range24_pips=round(float(w[p + "High"].max() - w[p + "Low"].min()) * 100, 1) if len(w) else np.nan,
                        pre120_check=pre120))
    d = pd.concat([d, pd.DataFrame(new)], axis=1)
    diff = int((~np.isclose(d.pre120_check, d.pre120_move_pips, atol=0.051)).sum())
    d = d.drop(columns="pre120_check")

    t = pd.to_datetime(d.entry_utc)
    d.insert(0, "scene", [f"{r.row}-{r.N}-{r.attempt}-{r.side}" for r in d[K].itertuples(index=False)])
    d.insert(1, "year", t.dt.year)
    d.insert(2, "half", t.dt.year.astype(str) + np.where(t.dt.month <= 6, "H1", "H2"))
    d["stop_group"] = pd.cut(d.stop_pips, [0, 15, 25, 40, 999], labels=["0-15", "15-25", "25-40", "40超"])
    d["pre120_group"] = pd.cut(d.pre120_move_pips, [-999, -20, 0, 20, 999], labels=["-20以下", "-20〜0", "0〜20", "20超"])
    d["hour_group"] = pd.cut(d.hour_utc, [-1, 4, 11, 16, 23], labels=["0-4", "5-11", "12-16", "17-23"])
    d["target_pips"] = ((d.target - d.entry_price).abs() * 100).round(1)
    d = d.rename(columns={"scene_pips": "pips"}).drop(columns="first_stop_pips")
    d["pips"] = d.pips.round(2)
    d = d.sort_values(["entry_utc", "row", "N", "attempt"]).reset_index(drop=True)
    d.to_csv(TAB / "r80_scenes_2y.csv", index=False)

    print("rows", len(d), "unique scene", d.scene.nunique(), "empty pips", int(d.pips.isna().sum()))
    print("empty cells", {k: int(v) for k, v in d.isna().sum().items() if v})
    print("pre120 recomputed differs from r74:", diff, "rows")
    print("distinct entry_utc+side", len(d.drop_duplicates(["entry_utc", "side"])), "distinct row,N,side", len(d.drop_duplicates(["row", "N", "side"])))
    print("range24 bars min", d.range24_bars.min(), "median", d.range24_bars.median(), "rows under 720:", int((d.range24_bars < 720).sum()))
    print("range24 under 720 weekdays", d[d.range24_bars < 720].weekday.value_counts().to_dict())
    print("d3_move == 0:", int((d.d3_move_pips == 0).sum()))
    print("columns", ",".join(d.columns))


if __name__ == "__main__":
    main()
