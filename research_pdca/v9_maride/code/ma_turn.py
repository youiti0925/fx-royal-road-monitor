"""別ルートの実験。王道の検証ではない。門は通っていない。
ma_ride.py と同じ場面(流れ・5分足の20本平均への戻り)で、入るタイミングだけを 3 通りにした表を作る。勝ち負け・結果は書かない。
止める条件は足さない。取りやめは ma_ride.py と同じ(20 と 75 の順が逆 / 届いてから 60 分 / 記録が 30 分以上切れる)。

way=first: ma_ride.py と同じ(1分足の終値が直前の足の高値を越える)。
way=hl   : 届いた足以後の 1分足で 安値L1 → 戻り高値H → 安値L2(L1 より高い)→ H を終値で越えた足の終値。売りは逆。
way=m5   : 5分足の終値が直前の 5分足の高値(売りは安値)を越えた足の終値。
損切り = first/m5 は届いてからの端、hl は L2 の 0.5 pips 外(買いは Bid の安値、売りは Ask の高値)。

AI の仮の決め方(所有者の言葉・資料に無い所):
  山谷 = 前の 2 本より低く(高く)、後ろの 2 本以下(以上)の足。後ろの 2 本が閉じるまで使わない。山谷は Bid で見る(売りも)。
  L1 は届いた足以後。L2 > L1(同じ値は切り上げにしない)。H = L1 と L2 の間の山のうち一番高い物。
  L2 を割ったらその形は捨て、次の山谷を待つ。H を越えるのは L2 より後。L2 の確定(2 本後)より前に越えていた時は、確定した足で終値がまだ外なら入る。
列: entry_from_edge_pips = 届いてから入るまでの端(Bid 安値 / Ask 高値)から入る値まで。wait_min = 届いた足から入った足まで(分)。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_ride as R  # noqa: E402
import picture_gate  # noqa: E402

LIMIT = pd.Timedelta("60min")


def scenes(m1, b5):
    """ma_ride.build と同じ状態の動き。戻り 1 回ごとに (sg, 届いた足, 何回目, first で入った足 or None)。"""
    t = m1.index
    bh, bl, bc = (m1[c].to_numpy() for c in ("BidHigh", "BidLow", "BidClose"))
    i5 = b5.index.searchsorted(t.floor("5min")) - 1
    s20, s75, d20, d75, c5, h5, l5 = (b5[c].to_numpy() for c in
                                      ("s20", "s75", "d20", "d75", "BidClose", "BidHigh", "BidLow"))
    gap = np.r_[False, (t[1:] - t[:-1]) > pd.Timedelta("30min")]
    t5 = b5.index
    out = []
    armed = {1: False, -1: False}
    pull = {1: None, -1: None}
    disarm_at = {1: t[0], -1: t[0]}
    nth = {1: 0, -1: 0}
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
                    pull[sg] = dict(sg=sg, touch=i, nth=nth[sg], first=None)
                    out.append(pull[sg])
            p = pull[sg]
            if p is None:
                continue
            if t[i] - t[p["touch"]] > LIMIT:
                pull[sg] = None
                continue
            if bc[i] > bh[i - 1] if sg > 0 else bc[i] < bl[i - 1]:
                p["first"] = i
                pull[sg] = None
                disarm_at[sg] = t[i] + pd.Timedelta("1min")
    return out


class Turn:
    def __init__(self, m1):
        self.m1 = m1
        self.t = m1.index
        for n in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskClose"):
            setattr(self, n, m1[n].to_numpy())
        self.b5, b60 = R.frames(m1)
        self.i5 = self.b5.index.searchsorted(self.t.floor("5min")) - 1
        self.i60 = b60.index.searchsorted(self.t.floor("60min")) - 1
        self.d60 = b60.d20.to_numpy()
        self.hi240 = m1.BidHigh.rolling("240min").max().to_numpy()
        self.lo240 = m1.BidLow.rolling("240min").min().to_numpy()
        for n in ("s20", "s75", "d20", "d75"):
            setattr(self, n, self.b5[n].to_numpy())
        self.gap = np.r_[False, (self.t[1:] - self.t[:-1]) > pd.Timedelta("30min")]
        f = self.t.floor("5min")
        self.last_of_5 = np.r_[f[1:] != f[:-1], False]

    def window(self, sg, p):
        """届いた足から、取りやめになるまでの 1分足の番号。"""
        for i in range(p, len(self.t)):
            k = self.i5[i]
            if (i > p and self.gap[i]) or self.t[i] - self.t[p] > LIMIT or sg * (self.s20[k] - self.s75[k]) <= 0:
                return
            yield i

    def m5(self, sg, p):
        h5, l5, c5 = (self.b5[c].to_numpy() for c in ("BidHigh", "BidLow", "BidClose"))
        for i in self.window(sg, p):
            if not self.last_of_5[i]:
                continue
            k = self.i5[i] + 1  # この 1分足で閉じる 5分足
            if c5[k] > h5[k - 1] if sg > 0 else c5[k] < l5[k - 1]:
                return i, None
        return None

    def hl(self, sg, p):
        # 買いの形にそろえる: low = 戻る側、high = 越える側(売りは上下を返す)
        low = self.BidLow if sg > 0 else -self.BidHigh
        high = self.BidHigh if sg > 0 else -self.BidLow
        close = sg * self.BidClose
        lows, highs = [], []
        for i in self.window(sg, p):
            m = i - 2  # この足で確定する山谷
            if m >= p:
                if low[m] < low[m - 2:m].min() and low[m] <= low[m + 1:i + 1].min():
                    lows.append(m)
                if high[m] > high[m - 2:m].max() and high[m] >= high[m + 1:i + 1].max():
                    highs.append(m)
            if len(lows) < 2:
                continue
            l2 = lows[-1]
            if low[l2 + 1:i + 1].min() < low[l2]:
                continue
            for l1 in reversed(lows[:-1]):
                mid = [h for h in highs if l1 < h < l2]
                if mid:
                    break
            else:
                continue
            h = max(mid, key=lambda x: high[x])
            # H を終値で越えるのは L2 の後(L2 より前に越えていた形は「越える」にしない)
            if low[l2] > low[l1] and close[h + 1:l2 + 1].max() <= high[h] and close[i] > high[h]:
                return i, (l1, h, l2)
        return None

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
        stop = round(base - sg * 0.005, 3)
        risk = round(100 * sg * (entry - stop), 1)
        if risk <= 0:
            return None
        near = self.BidLow if sg > 0 else self.BidHigh
        ks = self.i5[p:i + 1]
        deep = bool(np.any(sg * (near[p:i + 1] - self.s75[ks]) <= 0))
        r = dict(
            time=t[i], side="BUY" if sg > 0 else "SELL", entry=round(entry, 3), stop=stop,
            risk_pips=risk, spread_pips=round(100 * (self.AskClose[i] - self.BidClose[i]), 1),
            touch_time=t[p], sma20=round(s20, 3), sma75=round(s75, 3),
            entry_from_sma20_pips=round(100 * sg * (entry - s20), 1),
            slope20_pips_15m=round(100 * sg * d20, 2), slope75_pips_15m=round(100 * sg * d75, 2),
            gap20_75_pips=round(100 * sg * (s20 - s75), 1),
            pull_depth_from_sma20_pips=round(100 * sg * (s20 - end), 1),
            reached_sma75=int(deep), nth_pull=s["nth"],
            flow_still_at_entry=int(sg * d20 > 0 and sg * d75 > 0),
            same_60m=int(sg * self.d60[self.i60[i]] > 0),
            exit_a="5m close beyond SMA20 against (after one 5m close on flow side)",
            target_b="", gain_b_pips="", rr_b="", ok2x_b=0,
            exit_c="after 10 min, gain < +3 pips -> exit",
            way=way, wait_min=int((t[i] - t[p]).total_seconds() // 60),
            entry_from_edge_pips=round(100 * sg * (entry - end), 1),
            l1_time="", h_time="", h_price="", l2_time="", l2_price="")
        ext240 = self.hi240[i] if sg > 0 else self.lo240[i]
        if sg * (ext240 - entry) > 0:
            ok, _, gain, rr = picture_gate.check(sg, entry, stop, ext240)
            r.update(target_b=round(ext240, 3), gain_b_pips=gain, rr_b=round(rr, 2), ok2x_b=int(ok))
        if pts:
            l1, h, l2 = pts
            r.update(l1_time=t[l1], h_time=t[h], h_price=(self.BidHigh if sg > 0 else self.BidLow)[h],
                     l2_time=t[l2], l2_price=(self.BidLow if sg > 0 else self.BidHigh)[l2])
        return r


def main():
    m1 = R.load_m1()
    x = Turn(m1)
    ss = scenes(m1, x.b5)
    rows = []
    for n, s in enumerate(ss):
        sg, p = s["sg"], s["touch"]
        first = None if s["first"] is None else (s["first"], None)
        for way, hit in (("first", first), ("hl", x.hl(sg, p)), ("m5", x.m5(sg, p))):
            if hit:
                r = x.row(way, s, *hit)
                if r:
                    rows.append(dict(r, scene=n))
    df = pd.DataFrame(rows).sort_values(["time", "way", "side"], kind="stable")
    # first が ride_entries.csv と同じ回になっている事を確かめる
    old = pd.read_csv(R.OUT / "ride_entries.csv", parse_dates=["time"])
    f = df[df.way == "first"]
    key = lambda d: sorted(zip(d.time, d.side, d.entry.round(3), d.stop.round(3), d.nth_pull, d.ok2x_b))
    assert key(f) == key(old), (len(f), len(old))
    df.to_csv(R.OUT / "turn_entries.csv", index=False)

    n_sc = sum(1 for s in ss if R.START <= m1.index[s["touch"]] < R.END)
    half = df[(df.time >= "2022-09-01") & (df.time < "2023-03-01")]
    print("scenes(2y)", n_sc, "first same as ride_entries:", len(f))
    for name, d in (("2 years", df), ("half", half)):
        for way in ("first", "hl", "m5"):
            g = d[d.way == way]
            b = pd.to_numeric(g.gain_b_pips, errors="coerce")
            print(name, way, "n", len(g), "risk med", g.risk_pips.median(), "gain_b med", b.median(),
                  "has_b", int(b.notna().sum()), "ok2x", int(g.ok2x_b.sum()),
                  "from_edge med", g.entry_from_edge_pips.median(), "from_sma20 med", g.entry_from_sma20_pips.median(),
                  "wait med", g.wait_min.median(), "dup(time,side)", int(g.duplicated(["time", "side"]).sum()))
            o = g[g.ok2x_b == 1]
            print("    ok2x: risk med", o.risk_pips.median(), "gain med", pd.to_numeric(o.gain_b_pips).median(),
                  "from_edge med", o.entry_from_edge_pips.median(), "risk<=2:", int((o.risk_pips <= 2).sum()),
                  "| all from_edge q75/q90", g.entry_from_edge_pips.quantile([.75, .9]).round(1).tolist())


if __name__ == "__main__":
    main()
