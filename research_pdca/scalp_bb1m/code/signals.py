"""実験。観測専用 / READY通知不可 / 売買未使用。
1分足 200SMA + ボリンジャーバンドの合図を出すだけ。勝ち負け・出方・pips の結果は計算しない。
決め事は ITEMS.csv(S01-S15)と ASSUMPTIONS.csv(A01-A18)。  python -B signals.py"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parent.parent
DATA = REPO / "data" / "ohlc" / "fxcm_m1"
TABLES = HERE / "tables"
NOTE = "実験。観測専用 / READY通知不可 / 売買未使用"
WARM, START, END = pd.Timestamp("2022-08-01"), pd.Timestamp("2022-09-01"), pd.Timestamp("2023-03-01")
JST = pd.Timedelta(hours=9)
PIP = 0.01


def load():
    parts = []
    for y in (2022, 2023):
        d = pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz")
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= WARM) & (d.t < END)])
    d = pd.concat(parts).sort_values("t").reset_index(drop=True)
    d = d.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskOpen="ao"))[["t", "o", "h", "l", "c", "ao"]]
    assert not d.t.duplicated().any() and d.t.max() < END
    return d


def indicators(d):
    c = d.c.values
    out = {k: np.full(len(c), np.nan) for k in ("sma200", "sma20", "sd")}
    out["sma200"][199:] = sliding_window_view(c, 200).mean(axis=1)
    w = sliding_window_view(c, 20)
    out["sma20"][19:] = w.mean(axis=1)
    out["sd"][19:] = w.std(axis=1)                                   # A12 母標準偏差
    m, s = out["sma20"], out["sd"]
    out.update(u1=m + s, l1=m - s, u2=m + 2 * s, l2=m - 2 * s)
    return out


def detect(d):
    """判断の足 k までだけで決まる合図。次の足は使わない。"""
    x = indicators(d)
    found = []
    for sg, side in ((1, "buy"), (-1, "sell")):
        # 売りは値段の符号を反転して、買いと同じ決まりで見る(S09)
        o, c = sg * d.o.values, sg * d.c.values
        lo = d.l.values if sg > 0 else -d.h.values
        inner = x["l1"] if sg > 0 else -x["u1"]
        outer = x["l2"] if sg > 0 else -x["u2"]
        base = sg * x["sma200"]
        below_c = (c < inner).tolist()
        at_or_below = (c <= inner).tolist()
        below_w = (lo < inner).tolist()
        up = ((c > inner) & (c > o)).tolist()
        filt = (outer > base).tolist()                               # A03
        first_close = None          # 今の「終値が -1σ 以下」の並びで最初に下抜けた足(A04 終値)
        wick = None                 # ひげだけの下抜け(A14)
        for i in range(200, len(c)):
            if below_c[i]:
                wick = None
            elif below_w[i] and at_or_below[i] is False and wick is None:
                wick = i
            if up[i]:
                if first_close is not None and at_or_below[i - 1]:   # A05
                    if filt[i]:
                        found.append((i, side, sg, "close", first_close))
                elif wick is not None and not at_or_below[i - 1]:
                    if filt[i]:
                        found.append((i, side, sg, "wick", wick))
                wick = None
            if at_or_below[i]:
                if below_c[i] and first_close is None:
                    first_close = i
            else:
                first_close = None
    rows = []
    for i, side, sg, by, b in sorted(found):
        ext = d.l.values[b:i + 1] if sg > 0 else d.h.values[b:i + 1]
        above = bool(np.all(sg * (ext - x["sma200"][b:i + 1]) > 0))
        outer = x["l2"][i] if sg > 0 else x["u2"][i]
        rows.append(dict(k=i, break_k=b, side=side, sg=sg, break_by=by, trigger_utc=d.t.iat[i],
                         break_utc=d.t.iat[b], bars_break_to_trigger=i - b,
                         sma200=x["sma200"][i], sma20=x["sma20"][i], u1=x["u1"][i], l1=x["l1"][i], u2=x["u2"][i], l2=x["l2"][i],
                         filter_pips=sg * (outer - x["sma200"][i]) / PIP, candles_above="○" if above else "×"))
    return rows


def sessions(t_jst):
    h = t_jst.hour + t_jst.minute / 60
    return dict(tokyo=9 <= h < 17, london=h >= 16 or h < 1, ny=h >= 21 or h < 6)     # S14


def session_name(f):
    n = [j for k, j in (("tokyo", "東京"), ("london", "ロンドン"), ("ny", "NY")) if f[k]]
    return "+".join(n) if n else "時間外"


def events():
    e = pd.read_csv(REPO / "research_pdca" / "events" / "events.csv", usecols=["ts_utc", "type", "unscheduled"])
    e["ts"] = pd.to_datetime(e.ts_utc)
    return e[(e.unscheduled == 0) & (e.ts >= START - pd.Timedelta(days=1)) & (e.ts < END)]


def attach(d, rows):
    """入る値段(次の足の始値)と記録の列。"""
    ev = events()
    out = []
    for r in rows:
        i = r["k"]
        if r["trigger_utc"] < START or i + 1 >= len(d):
            continue
        sg, t = r["sg"], d.t.iat[i + 1]
        entry = d.ao.iat[i + 1] if sg > 0 else d.o.iat[i + 1]        # A07
        near = ev[(ev.ts - t).abs() <= pd.Timedelta(minutes=60)]
        f = sessions(t + JST)
        stop = sg * (entry - (r["l2"] if sg > 0 else r["u2"])) / PIP
        tgt = sg * ((r["u2"] if sg > 0 else r["l2"]) - entry) / PIP
        out.append(dict(r, trigger_jst=r["trigger_utc"] + JST, entry_utc=t, entry_jst=t + JST,
                        entry_gap_min=int((t - r["trigger_utc"]).total_seconds() // 60),
                        session=session_name(f), **f, entry=entry,
                        spread_pips=(d.ao.iat[i + 1] - d.o.iat[i + 1]) / PIP,
                        stop_pips=stop, target1_pips=tgt,
                        news_60m="○" if len(near) else "×", news_types="/".join(sorted(set(near["type"])))))
    last = {}
    for r in out:                                                    # A11: 今回は全部並べて印だけ
        v = r["break_by"]
        r["overlaps_prev"] = "○" if v in last and r["k"] - last[v] <= 10 else "×"
        last[v] = r["k"]
    n = {}
    for r in out:
        v = r["break_by"]
        n[v] = n.get(v, 0) + 1
        r["id"] = f"{v[0].upper()}{n[v]:05d}"
    return pd.DataFrame(out)


COLS = ("id break_by side trigger_utc trigger_jst entry_utc entry_jst entry_gap_min session tokyo london ny entry spread_pips "
        "break_utc bars_break_to_trigger stop_pips target1_pips filter_pips candles_above sma200 sma20 u1 l1 u2 l2 "
        "news_60m news_types overlaps_prev").split()


def write(df, name):
    TABLES.mkdir(exist_ok=True)
    with open(TABLES / name, "w", encoding="utf-8") as f:
        f.write(f"# {NOTE}\n")
        df.to_csv(f, index=False, float_format="%.4f")


def frequency(d, s):
    bars = d[(d.t >= START)][["t"]].copy()
    jst = bars.t + JST
    h = jst.dt.hour
    mask = dict(all=np.ones(len(bars), bool), tokyo=((h >= 9) & (h < 17)).values, london=((h >= 16) | (h < 1)).values,
                ny=((h >= 21) | (h < 6)).values)
    mask["時間外"] = ~(mask["tokyo"] | mask["london"] | mask["ny"])
    block = bars.t.dt.floor("4h")
    size = block.value_counts()
    full = size[size >= 200].index.sort_values()          # 4時間のうち200本以上ある区切り
    rows = []
    for v in ("close", "wick", "close+wick"):
        sv = s if v == "close+wick" else s[s.break_by == v]
        groups = [("all", "all", sv, mask["all"]), ("side", "buy", sv[sv.side == "buy"], mask["all"]),
                  ("side", "sell", sv[sv.side == "sell"], mask["all"])]
        groups += [("session", k, sv[sv[k]], mask[k]) for k in ("tokyo", "london", "ny")]
        groups += [("session", "時間外", sv[sv.session == "時間外"], mask["時間外"])]
        for gt, g, sub, m in groups:
            n, nb = len(sub), int(m.sum())
            row = dict(break_by=v, group_type=gt, group=g, signals=n, signals_not_within10=int((sub.overlaps_prev == "×").sum()),
                       market_bars=nb, per_day_1440bars=n / nb * 1440, per_4h=n / nb * 240)
            if gt != "session":
                c = (sub.entry_utc - pd.Timedelta(minutes=1)).dt.floor("4h").value_counts().reindex(full, fill_value=0)
                row.update(block4h_count=len(full), block4h_median=c.median(), block4h_p10=c.quantile(.1),
                           block4h_p90=c.quantile(.9), block4h_max=c.max())
            row["slide_S15_per_4h"] = 9
            rows.append(row)
    return pd.DataFrame(rows)


def distribution(s):
    rows = []
    for v in ("close", "wick", "close+wick"):
        sv = s if v == "close+wick" else s[s.break_by == v]
        for side in ("all", "buy", "sell"):
            x = sv if side == "all" else sv[sv.side == side]
            for col in ("stop_pips", "target1_pips", "spread_pips", "filter_pips", "bars_break_to_trigger"):
                q = x[col].quantile([.1, .5, .9])
                rows.append(dict(break_by=v, side=side, value=col, n=len(x), p10=q[.1], median=q[.5], p90=q[.9]))
    return pd.DataFrame(rows)


def cut_check(d, rows, s, n=30, seed=1):
    pick = np.random.RandomState(seed).choice(len(s), n, replace=False)
    out = []
    for j in sorted(pick):
        r = s.iloc[j]
        full = next(x for x in rows if x["k"] == r.k and x["side"] == r.side and x["break_by"] == r.break_by)
        part = d.iloc[:r.k + 1].reset_index(drop=True)
        got = [x for x in detect(part) if x["k"] == r.k and x["side"] == r.side and x["break_by"] == r.break_by]
        diff = [k for k in full if not got or got[0][k] != full[k]]
        out.append(dict(id=r.id, break_by=r.break_by, side=r.side, trigger_utc=r.trigger_utc, bars_in_cut=len(part),
                        same=int(not diff), diff=" ".join(diff)))
    return pd.DataFrame(out)


def main():
    d = load()
    rows = detect(d)
    s = attach(d, rows)
    write(s[COLS], "signals.csv")
    write(frequency(d, s), "frequency.csv")
    write(distribution(s), "distribution.csv")
    cc = cut_check(d, rows, s)
    write(cc, "cut_check.csv")
    print(len(d), "bars", d.t.min(), d.t.max())
    print(s.groupby(["break_by", "side"]).size())
    print("cut same", cc.same.sum(), "/", len(cc))
    for col in ("session", "candles_above", "news_60m", "overlaps_prev", "entry_gap_min"):
        print(s.groupby("break_by")[col].value_counts().unstack(0).to_string())
    for v, x in s.groupby("break_by"):
        print(v, "stop<=0:", (x.stop_pips <= 0).sum(), "target<=0:", (x.target1_pips <= 0).sum())
    pd.set_option("display.width", 200)
    print(frequency(d, s).drop(columns=["slide_S15_per_4h"]).round(2).to_string(index=False))
    print(distribution(s)[lambda t: t.side == "all"].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
