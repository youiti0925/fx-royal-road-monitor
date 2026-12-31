"""別ルートの実験。王道の検証ではない。門は通っていない。
平均線の戻りで乗る形の「入る回」の表を作る。勝ち負け・結果は書かない。

所有者 M326「SMAのみで判断してエントリーして、乗って降りて…」、M331「どこで乗ってるの？」
資料(所有者の SMA 1時間足スライド): 75 SMA が流れ、20 SMA が引き金、20 SMA に寄って反発を確かめて入る。
AI の仮の決め方(資料・所有者の言葉に無い所):
  足 = 5分足の平均 + 1分足で入る。平均の向き = 閉じた5分足の 3 本前との差。
  流れ(戻りが平均に届いた時点)= 20>75、両方上向き、直前の5分終値が75の上(売りは逆)。
  戻り = 1分足の安値が直前に閉じた5分足の20平均に届く。その前に、平均より完全に上の5分足が1本あること。
  入る = 届いた足以後、1分足の終値が直前の1分足の高値を越えた最初の足の終値(買いは Ask、売りは Bid)。
  取りやめ = 20 と 75 の順が逆になる / 届いてから 60 分 / 値段の記録が 30 分以上切れる。
  損切り = 戻りの端の 0.5 pips 外(買いは Bid の最安値、売りは Ask の最高値)。
  利確 b = 入る足まで 240 分の高値(安値)。入る値より先にある時だけ。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate  # noqa: E402

OUT = ROOT / "research_pdca/v9_maride/tables"
START, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")


def load_m1():
    parts = []
    for y in (2022, 2023, 2024):
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.index < END])  # 2024-02-01 以降は読んだ直後に捨てる
    d = pd.concat(parts).sort_index()
    return d[~d.index.duplicated()]


def bars(m1, rule):
    return m1.resample(rule, label="left", closed="left").agg(
        {"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()


def frames(m1):
    b5 = bars(m1, "5min")
    b5["s20"] = b5.BidClose.rolling(20).mean()
    b5["s75"] = b5.BidClose.rolling(75).mean()
    b5["d20"] = b5.s20.diff(3)
    b5["d75"] = b5.s75.diff(3)
    b60 = bars(m1, "60min")
    b60["d20"] = b60.BidClose.rolling(20).mean().diff()
    return b5, b60


def build(m1):
    b5, b60 = frames(m1)
    t = m1.index
    bo, bh, bl, bc = (m1[c].to_numpy() for c in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
    ah, ac = m1.AskHigh.to_numpy(), m1.AskClose.to_numpy()
    # 各1分足の時点で閉じている最後の5分足・60分足
    i5 = b5.index.searchsorted(t.floor("5min")) - 1
    i60 = b60.index.searchsorted(t.floor("60min")) - 1
    s20, s75, d20, d75, c5, h5, l5 = (b5[c].to_numpy() for c in
                                      ("s20", "s75", "d20", "d75", "BidClose", "BidHigh", "BidLow"))
    d60 = b60.d20.to_numpy()
    hi240 = m1.BidHigh.rolling("240min").max().to_numpy()
    lo240 = m1.BidLow.rolling("240min").min().to_numpy()
    gap = np.r_[False, (t[1:] - t[:-1]) > pd.Timedelta("30min")]
    t5 = b5.index

    rows = []
    armed = {1: False, -1: False}
    pull = {1: None, -1: None}
    disarm_at = {1: t[0], -1: t[0]}   # この時刻より後に始まる5分足だけが、次の戻りの準備になる
    nth = {1: 0, -1: 0}               # 流れが始まってから何回目の戻りか
    flow_on = {1: False, -1: False}
    last5 = -1
    for i in range(1, len(t)):
        k = i5[i]
        if k < 80:
            continue
        if gap[i]:
            armed = {1: False, -1: False}
            pull = {1: None, -1: None}
        new5 = k != last5
        last5 = k
        for sg in (1, -1):
            if sg * (s20[k] - s75[k]) <= 0:
                armed[sg], pull[sg], flow_on[sg], nth[sg] = False, None, False, 0
                continue
            flow = sg * d20[k] > 0 and sg * d75[k] > 0 and sg * (c5[k] - s75[k]) > 0
            if flow:
                flow_on[sg] = True
            edge = l5[k] if sg > 0 else h5[k]
            if new5 and pull[sg] is None and t5[k] >= disarm_at[sg] and sg * (edge - s20[k]) > 0:
                armed[sg] = True
            near = bl[i] if sg > 0 else bh[i]
            if pull[sg] is None and armed[sg] and sg * (near - s20[k]) <= 0:
                armed[sg] = False
                disarm_at[sg] = t[i] + pd.Timedelta("1min")
                if flow_on[sg]:
                    nth[sg] += 1
                if flow:
                    pull[sg] = dict(touch=i, ext=np.inf * sg, deep=False, nth=nth[sg])
            p = pull[sg]
            if p is None:
                continue
            p["ext"] = min(p["ext"], bl[i]) if sg > 0 else max(p["ext"], ah[i])
            p["deep"] = p["deep"] or sg * (near - s75[k]) <= 0
            if t[i] - t[p["touch"]] > pd.Timedelta("60min"):
                pull[sg] = None
                continue
            broke = bc[i] > bh[i - 1] if sg > 0 else bc[i] < bl[i - 1]
            if not broke:
                continue
            pull[sg] = None
            disarm_at[sg] = t[i] + pd.Timedelta("1min")
            if not START <= t[i] < END:
                continue
            entry = ac[i] if sg > 0 else bc[i]
            stop = round(p["ext"] - sg * 0.005, 3)
            risk = round(100 * sg * (entry - stop), 1)
            if risk <= 0:
                continue
            ext240 = hi240[i] if sg > 0 else lo240[i]
            row = dict(
                time=t[i], side="BUY" if sg > 0 else "SELL", entry=round(entry, 3), stop=stop,
                risk_pips=risk, spread_pips=round(100 * (ac[i] - bc[i]), 1),
                touch_time=t[p["touch"]], sma20=round(s20[k], 3), sma75=round(s75[k], 3),
                entry_from_sma20_pips=round(100 * sg * (entry - s20[k]), 1),
                slope20_pips_15m=round(100 * sg * d20[k], 2), slope75_pips_15m=round(100 * sg * d75[k], 2),
                gap20_75_pips=round(100 * sg * (s20[k] - s75[k]), 1),
                pull_depth_from_sma20_pips=round(100 * sg * (s20[k] - p["ext"]), 1),
                reached_sma75=int(p["deep"]), nth_pull=p["nth"],
                flow_still_at_entry=int(sg * d20[k] > 0 and sg * d75[k] > 0),
                same_60m=int(sg * d60[i60[i]] > 0),
                exit_a="5m close beyond SMA20 against (after one 5m close on flow side)",
                target_b="", gain_b_pips="", rr_b="", ok2x_b=0,
                exit_c="after 10 min, gain < +3 pips -> exit")
            if sg * (ext240 - entry) > 0:
                ok, _, gain, rr = picture_gate.check(sg, entry, stop, ext240)
                row.update(target_b=round(ext240, 3), gain_b_pips=gain, rr_b=round(rr, 2), ok2x_b=int(ok))
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    df = build(load_m1())
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "ride_entries.csv", index=False)
    half = df[(df.time >= "2022-09-01") & (df.time < "2023-03-01")]
    for name, d, days in (("2 years", df, None), ("half year", half, None)):
        n_days = d.time.dt.date.nunique()
        b = pd.to_numeric(d.gain_b_pips, errors="coerce")
        print(name, "n", len(d), "days", n_days, "per day", round(len(d) / n_days, 2),
              "| risk median", d.risk_pips.median(), "| has b", int(b.notna().sum()),
              "gain_b median", b.median(), "| ok2x", int(d.ok2x_b.sum()),
              "not ok2x", int((d.ok2x_b == 0).sum()))
        o = d[d.ok2x_b == 1]
        print("  ok2x: risk median", o.risk_pips.median(), "gain median", pd.to_numeric(o.gain_b_pips).median())
        print("  entry_from_sma20 quartiles", d.entry_from_sma20_pips.quantile([.25, .5, .75]).tolist(),
              "risk quartiles", d.risk_pips.quantile([.25, .5, .75]).tolist())


if __name__ == "__main__":
    main()
