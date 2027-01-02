"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
ma_ride.py / ma_turn.py の形を足だけ上げた表。平均と戻りの基準 = 60分足、入る足 = 5分足。入った後の結果は書かない。
way=first: 届いた足以後、5分足の終値が直前の5分足の高値(売りは安値)を越えた最初の終値。
way=hl   : 5分足で L1 → 戻り高値 H → 切り上げた L2 → H を終値で越えた足の終値(ma_turn.Turn.hl をそのまま使う)。
損切り = first は届いてからの端、hl は L2 の 1 pips 外(買いは Bid の安値、売りは Ask の高値)。
利確 b = 閉じた60分足 48 本と、今の1時間の入る足までの高値(売りは安値)。入る値より先にある時だけ。

AI の仮の置き換え:
  流れ = 閉じた60分足で 20>75、両方とも 3 本前より上、直前の60分終値が75の上(売りは逆)。
  戻り = 5分足の安値が直前に閉じた60分足の20平均に届く(60分の中では平均は動かないので1分足で見ても同じ)。
         その前に、平均より完全に上の60分足が1本あること。
  取りやめ = 20 と 75 の順が逆 / 届いてから 300 分(元は1分足60本 → 5分足60本)/ 記録が30分以上切れる。
  4時間足 = UTC 0,4,8… 区切り。日足 = ニューヨーク17時区切り。向き = 閉じた足の20本平均が1本前より上か下か。
列: time = 入った5分足の始まりの時刻(今までの表と同じ付け方)。entry_close_time = その足が閉じる時刻(実際に入る時)。
    wait_min = 届いた5分足の始まりから入った足の始まりまで。dup = 同じ時刻・同じ向き・同じ way が前にもある。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_ride as R  # noqa: E402
import ma_turn as T  # noqa: E402
import picture_gate  # noqa: E402

T.LIMIT = pd.Timedelta("300min")
STOP_OUT = 0.01


def bars(m1):
    agg = {"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last",
           "AskHigh": "max", "AskClose": "last"}
    m = m1.assign(gap=np.r_[False, (m1.index[1:] - m1.index[:-1]) > pd.Timedelta("30min")])
    b5 = m.resample("5min").agg({**agg, "gap": "max"}).dropna()
    b60 = R.bars(m1, "60min")
    b60["s20"] = b60.BidClose.rolling(20).mean()
    b60["s75"] = b60.BidClose.rolling(75).mean()
    b60["d20"] = b60.s20.diff(3)
    b60["d75"] = b60.s75.diff(3)
    return b5, b60


def higher_dir(m1, t5, key):
    """t5 の各5分足の時点で閉じている最後の上位足の、20本平均の向き(1本前との差)。"""
    k = key(m1.index)
    close = m1.BidClose.groupby(k).last()
    d = close.rolling(20).mean().diff().to_numpy()
    i = close.index.searchsorted(key(t5)) - 1
    return np.where(i >= 0, d[i], np.nan)


def h4_key(t):
    return t.floor("4h")


def day_key(t):
    ny = t.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    return (ny + pd.Timedelta("7h")).floor("D")


class H1(T.Turn):
    def __init__(self, m1):
        b5, b60 = bars(m1)
        self.m5, self.b60 = b5, b60
        self.t = b5.index
        for n in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskClose"):
            setattr(self, n, b5[n].to_numpy())
        self.i5 = b60.index.searchsorted(self.t.floor("60min")) - 1  # 閉じた最後の60分足(親の名前は i5)
        for n in ("s20", "s75", "d20", "d75"):
            setattr(self, n, b60[n].to_numpy())
        self.gap = b5.gap.astype(bool).to_numpy()
        self.h4 = higher_dir(m1, self.t, h4_key)
        self.dd = higher_dir(m1, self.t, day_key)
        hour = self.t.floor("60min")
        sofar_hi = b5.BidHigh.groupby(hour).cummax().to_numpy()
        sofar_lo = b5.BidLow.groupby(hour).cummin().to_numpy()
        k = np.maximum(self.i5, 0)
        self.hi48 = np.fmax(b60.BidHigh.rolling(48).max().to_numpy()[k], sofar_hi)
        self.lo48 = np.fmin(b60.BidLow.rolling(48).min().to_numpy()[k], sofar_lo)

    def scenes(self):
        """ma_ride.build と同じ状態の動き。平均の足 = 60分、見る足 = 5分。"""
        t, bh, bl, bc = self.t, self.BidHigh, self.BidLow, self.BidClose
        s20, s75, d20, d75 = self.s20, self.s75, self.d20, self.d75
        c60, h60, l60 = (self.b60[c].to_numpy() for c in ("BidClose", "BidHigh", "BidLow"))
        t60 = self.b60.index
        out = []
        armed = {1: False, -1: False}
        pull = {1: None, -1: None}
        disarm_at = {1: t[0], -1: t[0]}
        nth = {1: 0, -1: 0}
        flow_on = {1: False, -1: False}
        last = -1
        for i in range(1, len(t)):
            k = self.i5[i]
            if k < 80:
                continue
            if self.gap[i]:
                armed = {1: False, -1: False}
                pull = {1: None, -1: None}
            new = k != last
            last = k
            for sg in (1, -1):
                if sg * (s20[k] - s75[k]) <= 0:
                    armed[sg], pull[sg], flow_on[sg], nth[sg] = False, None, False, 0
                    continue
                flow = sg * d20[k] > 0 and sg * d75[k] > 0 and sg * (c60[k] - s75[k]) > 0
                if flow:
                    flow_on[sg] = True
                edge = l60[k] if sg > 0 else h60[k]
                if new and pull[sg] is None and t60[k] >= disarm_at[sg] and sg * (edge - s20[k]) > 0:
                    armed[sg] = True
                near = bl[i] if sg > 0 else bh[i]
                if pull[sg] is None and armed[sg] and sg * (near - s20[k]) <= 0:
                    armed[sg] = False
                    disarm_at[sg] = t[i] + pd.Timedelta("5min")
                    if flow_on[sg]:
                        nth[sg] += 1
                    if flow:
                        pull[sg] = dict(sg=sg, touch=i, nth=nth[sg], first=None)
                        out.append(pull[sg])
                p = pull[sg]
                if p is None:
                    continue
                if t[i] - t[p["touch"]] > T.LIMIT:
                    pull[sg] = None
                    continue
                if bc[i] > bh[i - 1] if sg > 0 else bc[i] < bl[i - 1]:
                    p["first"] = i
                    pull[sg] = None
                    disarm_at[sg] = t[i] + pd.Timedelta("5min")
        return out

    def row(self, way, s, i, pts):
        sg, p, t = s["sg"], s["touch"], self.t
        if not R.START <= t[i] < R.END:
            return None
        k = self.i5[i]
        s20, s75, d20, d75 = self.s20[k], self.s75[k], self.d20[k], self.d75[k]
        adverse = self.BidLow if sg > 0 else self.AskHigh
        worst = np.min if sg > 0 else np.max
        end = worst(adverse[p:i + 1])
        base = worst(adverse[pts[2]:i + 1]) if pts else end
        entry = self.AskClose[i] if sg > 0 else self.BidClose[i]
        stop = round(base - sg * STOP_OUT, 3)
        risk = round(100 * sg * (entry - stop), 1)
        if risk <= 0:
            return None
        near = self.BidLow if sg > 0 else self.BidHigh
        deep = bool(np.any(sg * (near[p:i + 1] - self.s75[self.i5[p:i + 1]]) <= 0))
        r = dict(
            time=t[i], entry_close_time=t[i] + pd.Timedelta("5min"), way=way,
            side="BUY" if sg > 0 else "SELL", entry=round(entry, 3), stop=stop, risk_pips=risk,
            spread_pips=round(100 * (self.AskClose[i] - self.BidClose[i]), 1),
            touch_time=t[p], sma20=round(s20, 3), sma75=round(s75, 3),
            target_b="", gain_b_pips="", rr_b="", ok2x_b=0,
            same_4h=int(sg * self.h4[i] > 0) if np.isfinite(self.h4[i]) else "",
            same_daily=int(sg * self.dd[i] > 0) if np.isfinite(self.dd[i]) else "",
            flow_still_at_entry=int(sg * d20 > 0 and sg * d75 > 0),
            step_pips="", wait_min=int((t[i] - t[p]).total_seconds() // 60), nth_pull=s["nth"],
            entry_from_sma20_pips=round(100 * sg * (entry - s20), 1),
            entry_from_edge_pips=round(100 * sg * (entry - end), 1),
            pull_depth_from_sma20_pips=round(100 * sg * (s20 - end), 1), reached_sma75=int(deep),
            slope20_pips_3h=round(100 * sg * d20, 2), slope75_pips_3h=round(100 * sg * d75, 2),
            gap20_75_pips=round(100 * sg * (s20 - s75), 1),
            l1_time="", l1_price="", h_time="", h_price="", l2_time="", l2_price="")
        ext = self.hi48[i] if sg > 0 else self.lo48[i]
        if sg * (ext - entry) > 0:
            ok, _, gain, rr = picture_gate.check(sg, entry, stop, ext)
            r.update(target_b=round(ext, 3), gain_b_pips=gain, rr_b=round(rr, 2), ok2x_b=int(ok))
        if pts:
            l1, h, l2 = pts
            low = self.BidLow if sg > 0 else self.BidHigh
            high = self.BidHigh if sg > 0 else self.BidLow
            r.update(l1_time=t[l1], l1_price=low[l1], h_time=t[h], h_price=high[h], l2_time=t[l2],
                     l2_price=low[l2], step_pips=round(100 * sg * (low[l2] - low[l1]), 1))
        return r


def main():
    m1 = R.load_m1()
    x = H1(m1)
    ss = x.scenes()
    rows = []
    for n, s in enumerate(ss):
        first = None if s["first"] is None else (s["first"], None)
        for way, hit in (("first", first), ("hl", x.hl(s["sg"], s["touch"]))):
            if hit:
                r = x.row(way, s, *hit)
                if r:
                    rows.append(dict(r, scene=n))
    df = pd.DataFrame(rows).sort_values(["time", "way", "side"], kind="stable")
    df["dup"] = df.duplicated(["time", "side", "way"]).astype(int)
    df.to_csv(R.OUT / "h1_entries.csv", index=False)

    weeks = (R.END - R.START).days / 7
    print("scenes(2y)", sum(1 for s in ss if R.START <= x.t[s["touch"]] < R.END), "weeks", round(weeks, 1))
    for way in ("first", "hl"):
        for lab, g in (("all", df[df.way == way]), ("unique", df[(df.way == way) & (df.dup == 0)])):
            o = g[g.ok2x_b == 1]
            b = pd.to_numeric(g.gain_b_pips, errors="coerce")
            print(way, lab, "n", len(g), "per week", round(len(g) / weeks, 2), "BUY", int((g.side == "BUY").sum()),
                  "risk med", g.risk_pips.median(), "has_b", int(b.notna().sum()), "gain_b med", b.median(),
                  "| ok2x", len(o), "per week", round(len(o) / weeks, 2), "risk med", o.risk_pips.median(),
                  "gain med", pd.to_numeric(o.gain_b_pips).median(), "| wait med", g.wait_min.median())


if __name__ == "__main__":
    main()
