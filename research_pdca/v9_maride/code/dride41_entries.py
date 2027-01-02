"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
もみ合い(レンジ)の端で、向きが変わったのを確かめてから入る表。1 回の入り 1 行。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride41_entries.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from dride33_horizon import END, load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)
from dride35_entries import TAB  # noqa: E402

PIP, EPS = .01, 1e-9
M, FIVE = pd.Timedelta("1min"), pd.Timedelta("5min")
NOTE = ("# experiment only / not traded / AI-assumed (観測専用). Scenes = rows of dride29_stops.csv (as dride35/40). FXCM 1m <2024-02-01. "
        "BUY uses Bid / SELL uses Ask (as dride40); 5m bars clock-aligned. Both directions are searched in every scene (scene_side is "
        "only recorded). Described for SELL (BUY mirrored). rng_rule 40 and 60 are run independently. Range = the 36 5m bars before "
        "bar t (skipped if they span >4h): range_top = highest high, range_bot = lowest low, rng_pips = top-bot <= rng_rule; rng60 = "
        "rng_pips<=60. Touch = bar t (start >= late_utc) high >= top-3p and close <= top+3p; top/bot then stay fixed. A 5m close > "
        "top+3p before entry voids. 5m swing = bar k>=t whose high is the max of 2 bars each side, >= top-3p and the highest since t; "
        "known at end of bar k+2; dropped if price later exceeds it (search again). Entry = first 1m close after that which crosses "
        "below the latest known 1m swing low (min of 3 bars each side, previous close not below it); entry_utc = 1m bar end, "
        "<= touch bar end+90min, <= late_utc+24h, < time_utc+10d. stop = swing high + 1p; target = bot + 2p (BUY top - 2p); rr = "
        "target_pips/stop_pips (all kept; target not beyond entry: reason no_target, outcome blank). Next entry in the same scene and "
        "rule only after the trade ends. dup=1: same rule, side, entry_utc, stop as an earlier row (other scene). line = L of the "
        "scene's latest dride40 signal with signal_utc <= entry_utc (line_src dride40), else the same 12-bar level at late_utc in the "
        "scene's direction (scene_start). with_line_side=1: BUY above / SELL below line; dist_line_pips = entry-line signed by trade "
        "direction. edge_touches = separate runs of bars within 3p of that edge among the 36 bars before t. hour_utc = entry hour. "
        "Outcome: 1m from entry_utc to <entry+8h, stop first then target, fill at level, else life_end at last close; out_utc = 1m "
        "bar label; mfe/mae_pips up to exit; t_1R_min = minutes to first +1R; be_*: stop = entry from the 1m bar after +1R. "
        "Pips in trade direction, no costs. UTC.")


class Side:
    """u=+1: SELL(上端)、u=-1: BUY(下端)。BUY は符号を返し、どちらも「上端で売り」の形にする。"""

    def __init__(self, m1, side):
        s, self.u, self.side = ("Ask", 1, side) if side == "SELL" else ("Bid", -1, side)
        hi, lo, cl = (m1[s + k].to_numpy() for k in ("High", "Low", "Close"))
        if self.u < 0:
            hi, lo, cl = -lo, -hi, -cl
        self.T, self.hi, self.lo, self.cl = m1.index, hi, lo, cl
        f = pd.DataFrame(dict(h=hi, l=lo, c=cl), index=m1.index).resample("5min").agg(
            dict(h="max", l="min", c="last")).dropna()
        self.F, self.H, self.L, self.C = f.index, f.h.to_numpy(), f.l.to_numpy(), f.c.to_numpy()
        self.top = f.h.rolling(36).max().shift(1).to_numpy()
        self.opp = f.l.rolling(36).min().shift(1).to_numpy()
        roll = pd.Series(lo).rolling(7, center=True).min().to_numpy()
        is_low = np.flatnonzero(lo <= roll + EPS)
        # sw[i] = 足 i の前に決まっていた(k+3<=i-1)一番新しい 1 分の谷
        at = np.searchsorted(is_low, np.arange(len(lo)) - 4, side="right") - 1
        self.sw = np.where(at >= 0, is_low[np.maximum(at, 0)], -1)

    def confirm(self, t, edge, deadline):
        """-> (入りの 1 分足の位置, 5 分の山の足, 1 分の谷の値) か (None, 最後に見た 5 分足, None)"""
        swing = None
        for j in range(t, len(self.F)):
            end = self.F[j] + FIVE
            if end >= deadline or self.C[j] > edge + 3 * PIP + EPS:
                return None, j, None
            if swing is not None and self.H[j] > self.H[swing] + EPS:
                swing = None
            c = j - 2
            if (swing is None and c >= t and self.H[c] >= self.H[c - 2:c + 3].max() - EPS
                    and self.H[c] >= edge - 3 * PIP - EPS and self.H[c] >= self.H[t:j + 1].max() - EPS):
                swing = c
            if swing is None:
                continue
            for i in range(self.T.searchsorted(end), self.T.searchsorted(end + FIVE)):
                if self.T[i] + M > deadline:
                    break
                if self.hi[i] > self.H[swing] + EPS:
                    swing = None
                    break
                k = self.sw[i]
                if k >= 0 and self.cl[i] < self.lo[k] - EPS and self.cl[i - 1] >= self.lo[k] - EPS:
                    return i, swing, self.lo[k]
        return None, len(self.F) - 1, None

    def first_entry(self, start, last, rule):
        t = max(self.F.searchsorted(start), 36)
        while t < len(self.F) and self.F[t] + FIVE < last:
            edge, opp = self.top[t], self.opp[t]
            if (edge - opp <= rule * PIP + EPS and self.F[t] - self.F[t - 36] <= pd.Timedelta("4h")
                    and self.H[t] >= edge - 3 * PIP - EPS and self.C[t] <= edge + 3 * PIP + EPS):
                i, j, level = self.confirm(t, edge, min(self.F[t] + FIVE + 90 * M, last))
                if i is not None:
                    return dict(S=self, t=t, i=i, k=j, level=level, edge=edge, opp=opp, at=self.T[i] + M)
                t = max(j, t) + 1
                continue
            t += 1
        return None


def outcome(e, entry, stop, tgt):
    """向きをそろえた値(上端で売りの形。下がれば得)。"""
    S, at = e["S"], e["at"]
    a, z = S.T.searchsorted(at), S.T.searchsorted(at + pd.Timedelta("8h"))
    T, fav, adv, cl = S.T[a:z], (entry - S.lo[a:z]) / PIP, (entry - S.hi[a:z]) / PIP, S.cl[a:z]
    R, gain = (stop - entry) / PIP, (entry - tgt) / PIP

    def walk(stops):
        hs, ht = S.hi[a:z] >= stops - EPS, S.lo[a:z] <= tgt + EPS
        hit = np.flatnonzero(hs | ht)
        if len(hit):
            j = hit[0]
            return (j, "stop", stops[j]) if hs[j] else (j, "target", tgt)
        return len(T) - 1, "life_end", cl[-1]

    flat = np.full(len(T), stop)
    j, why, px = walk(flat)
    f, v = fav[:j + 1].copy(), adv[:j + 1].copy()
    if why == "stop":
        f[-1], v[-1] = 0, -R
    elif why == "target":
        f[-1] = gain
    one = np.flatnonzero(f >= R - 1e-6)
    r = dict(out_utc=T[j], out_price=round(S.u * px, 5), reason=why, mfe_pips=round(max(f.max(), 0), 1),
             mae_pips=round(min(v.min(), 0), 1), t_1R_min=int((T[one[0]] + M - at) / M) if len(one) else None)
    be = flat.copy()
    reach = np.flatnonzero(fav >= R - 1e-6)
    if len(reach):
        be[reach[0] + 1:] = entry
    jj, bwhy, bpx = walk(be)
    if bwhy == "stop" and be[jj] < stop - EPS:
        bwhy = "be_stop"
    r.update(be_out_utc=T[jj], be_out_price=round(S.u * bpx, 5), be_reason=bwhy)
    return r


def row_of(e, q, rule, signals, line0):
    S, t, at, u = e["S"], e["t"], e["at"], e["S"].u
    entry, stop, tgt = S.cl[e["i"]], S.H[e["k"]] + PIP, e["opp"] + 2 * PIP
    stop_pips, target_pips = (stop - entry) / PIP, (entry - tgt) / PIP
    price, sg = u * entry, -u
    known = signals[signals.signal_utc <= at]
    line, src = (known.L.iloc[-1], "dride40") if len(known) else (line0, "scene_start")
    near = S.H[t - 36:t] >= e["edge"] - 3 * PIP - EPS
    touches = int(near[0]) + int((near[1:] & ~near[:-1]).sum())
    top, bot = (e["edge"], e["opp"]) if u > 0 else (-e["opp"], -e["edge"])
    rng = (e["edge"] - e["opp"]) / PIP
    r = dict(row=q.row, N=q.N, scene_side=q.side, side=S.side, rng_rule=rule, rng_pips=round(rng, 1), rng60=int(rng <= 60 + 1e-6),
             late_utc=q.late_utc, touch_utc=S.F[t], range_top=round(top, 5), range_bot=round(bot, 5), swing_utc=S.F[e["k"]],
             swing_price=round(u * S.H[e["k"]], 5), m1_level=round(u * e["level"], 5), entry_utc=at,
             entry_price=round(price, 5), stop_price=round(u * stop, 5), stop_pips=round(stop_pips, 1),
             target_price=round(u * tgt, 5), target_pips=round(target_pips, 1), rr=round(target_pips / stop_pips, 2),
             line=round(line, 5), line_src=src, with_line_side=int(sg * (price - line) > EPS),
             dist_line_pips=round(sg * (price - line) / PIP, 1) + 0.0, edge_touches=touches, hour_utc=at.hour)
    if target_pips <= 1e-6:
        r["reason"] = "no_target"
    else:
        r.update(outcome(e, entry, stop, tgt))
    return r


def main():
    t = pd.read_csv(TAB / "dride29_stops.csv", comment="#", parse_dates=["time_utc", "late_utc"])
    d40 = pd.read_csv(TAB / "dride40_entries.csv", comment="#", usecols=["row", "N", "signal_utc", "L"],
                      parse_dates=["signal_utc"]).dropna().sort_values("signal_utc")
    m1 = load()
    assert m1.index.max() < END
    sides = [Side(m1, "BUY"), Side(m1, "SELL")]
    rows = []
    for q in t.itertuples(index=False):
        signals = d40[(d40.row == q.row) & (d40.N == q.N)]
        # 場面の向きの線(dride35/40 と同じ 12 本。場面の始め): BUY は高値(Bid)、SELL は安値(Ask)
        buy = q.side == "BUY"
        S = sides[0] if buy else sides[1]
        k = S.F.searchsorted(q.late_utc)
        # BUY の Side は符号を返してあるので -L が Bid の高値。SELL の Side の L は Ask の安値。
        line0 = -S.L[k - 12:k].min() if buy else S.L[k - 12:k].min()
        last = min(q.late_utc + pd.Timedelta("24h"), q.time_utc + pd.Timedelta("10D") - M, END)
        for rule in (40, 60):
            start = q.late_utc
            while True:
                found = [e for e in (S.first_entry(start, last, rule) for S in sides) if e]
                if not found:
                    break
                r = row_of(min(found, key=lambda e: e["at"]), q, rule, signals, line0)
                rows.append(r)
                start = r["out_utc"] + M if "out_utc" in r else r["entry_utc"]
    d = pd.DataFrame(rows)
    d["dup"] = d.duplicated(["rng_rule", "side", "entry_utc", "stop_price"]).astype(int)
    d["t_1R_min"] = d.t_1R_min.astype("Int64")
    with open(TAB / "dride41_entries.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        d.to_csv(fh, index=False)
    a = d[d.rr >= 2]
    print("scenes", len(t), "rows", d.groupby("rng_rule").size().to_dict(), "rr>=2", a.groupby("rng_rule").size().to_dict(),
          "distinct rr>=2", a[a.dup == 0].groupby("rng_rule").size().to_dict())
    print("median stop_pips", d.groupby("rng_rule").stop_pips.median().to_dict(), "rr>=2", a.groupby("rng_rule").stop_pips.median().to_dict())
    print("no_target", int((d.reason == "no_target").sum()), "line_src", d.line_src.value_counts().to_dict())


if __name__ == "__main__":
    main()
