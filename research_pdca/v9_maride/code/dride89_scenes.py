"""実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride72・80 と同じ形・同じ数字で、箱を作る足だけ 30 分足・120 分足にした場面。結果は計算しない。
  python -B research_pdca/v9_maride/code/dride89_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M, H, H4, FIVE = sc.PIP, sc.EPS, sc.M, sc.H, sc.H4, sc.FIVE
TFS, NS = (30, 120), (3, 6, 12)
NOTE = """# experiment only / not traded / AI-assumed. NO outcome columns. Same rules as dride72/80: daily SMA20 slope, box (N bars of the tf) range <= 1.0 ATR14(4h), tf bar close beyond the box, next 5m close, stop = last 12 5m bars before the signal time,
# 24h spacing per side, tf and N, 4h and 60m side/slope in the trade direction. Only the box/signal bar is 30 or 120 minutes (N = 3 / 6 / 12). Removed: in_utc within +-3h of one of the 152 (dride82_trades), either side.
# Same side and in_utc = one row; tf / n_box = the longest box in time, fired = all tf x N that gave it. state 見送り: stop width under 3 pips. past_pips = in_price beyond the box edge (+ = trade direction).
# seen87: 1 = same side within +-3h of a dride86/87 entry. near_new: other new scenes, same side, within 3h. bars5m: 5m bars that exist in the 3 hours before in_utc (36 = full)."""


def frames(main, old):
    fr = {}
    for side in ("BUY", "SELL"):
        one, f4, day, h1, f5 = sc.frames(main, old, side)
        h1 = h1.copy()
        h1["sma"] = h1.Close.rolling(20).mean()
        fr[side] = dict(one=one, f4=f4, day=day, h1=h1, f5=f5, tf={t: one.resample(f"{t}min").agg(sc.AGG).dropna() for t in (30, 60, 120)})
    return fr


def signals(side, main, fr, tf, L):
    """dride80 の signals を、箱と合図の足の長さ tf 分にしたもの。"""
    sg = 1 if side == "BUY" else -1
    x = fr[side]
    one, f4, day, f5, bar = x["one"], x["f4"], x["day"], x["f5"], x["tf"][tf]
    ends4 = f4.index + H4
    atr = f4.atr.to_numpy()
    dsma = day.rolling(20).mean()
    end = bar.index + tf * M
    di = day.index.searchsorted(sc.ny_day(end)) - 1
    op, hi, lo, cl = (bar[k].to_numpy() for k in sc.AGG)
    last = None
    for i in range(L, len(bar)):
        now, k = end[i], di[i]
        if now > sc.END or k < 24 or not sg * (dsma.iat[k] - dsma.iat[k - 5]) > EPS:
            continue
        p = ends4.searchsorted(now, side="right") - 1
        if p < 52:
            continue
        top, bot = hi[i - L:i].max(), lo[i - L:i].min()
        if top - bot > 1.0 * atr[p] + EPS or not (cl[i] > top + EPS if sg > 0 else cl[i] < bot - EPS):
            continue
        if last is not None and not now - last > 24 * H:
            continue
        j = f5.index.searchsorted(now)
        n5 = f5.index.searchsorted(now - FIVE, side="right")
        if j >= len(f5) or n5 < 12:
            continue
        in_utc = f5.index[j] + FIVE
        if in_utc > sc.END:
            continue
        last = now
        last1 = one.index[one.index.searchsorted(in_utc) - 1]
        spread = float(main.AskClose.at[last1] - main.BidClose.at[last1])
        price = round(float(f5.Close.iat[j]) + sg * spread, 5)
        stop = round((float(f5.Low.iloc[n5 - 12:n5].min()) - spread) if sg > 0 else (float(f5.High.iloc[n5 - 12:n5].max()) + spread), 5)
        yield dict(side=side, tf=tf, n_box=L, signal_utc=now, in_utc=in_utc, in_price=price, stop=stop, line=round(float(top if sg > 0 else bot), 5),
                   box_top=round(float(top), 5), box_bot=round(float(bot), 5))


def keep(q, fr):
    """4 時間足と 60 分足の向き・傾き(dride69 の cols と同じ式)。"""
    sg = 1 if q["side"] == "BUY" else -1
    f4, h1, t = fr[q["side"]]["f4"], fr[q["side"]]["h1"], q["in_utc"]
    p = f4.index.searchsorted(t - H4, side="right") - 1
    n = h1.index.searchsorted(t - H, side="right") - 1
    return (sg * (f4.Close.iat[p] - f4.sma.iat[p]) > EPS and sg * (f4.sma.iat[p] - f4.sma.iat[p - 5]) > EPS
            and sg * (q["in_price"] - h1.sma.iat[n]) > EPS and sg * (h1.sma.iat[n] - h1.sma.iat[n - 5]) > EPS)


def candidates(main, old, tfs=TFS, ns=NS):
    fr = frames(main, old)
    return [r for tf in tfs for L in ns for s in fr for r in signals(s, main, fr, tf, L) if keep(r, fr)]


def merge(cand):
    rows = {}
    for r in sorted(cand, key=lambda r: (r["in_utc"], r["side"], -r["tf"] * r["n_box"], -r["tf"])):
        k = (r["side"], r["in_utc"])
        if k in rows:
            rows[k]["fired"] += f"+{r['tf']}x{r['n_box']}"
        else:
            rows[k] = dict(r, fired=f"{r['tf']}x{r['n_box']}")
    return list(rows.values())


def finish(rows):
    for i, q in enumerate(rows):
        sg = 1 if q["side"] == "BUY" else -1
        q.update(name=f"U{i + 1:03d}", R_pips=round(sg * (q["in_price"] - q["stop"]) / PIP, 1) + 0.0, past_pips=round(sg * (q["in_price"] - q["line"]) / PIP, 1) + 0.0)
        q["state"] = "置ける" if q["R_pips"] >= 3 else "見送り"
    return rows


def main():
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    # 照合: 60 分足・N=6 にすると dride72 の 77 場面が同じ値段で出る
    six = {(r["side"], r["in_utc"]): r for r in candidates(m1, old, (60,), (6,))}
    base = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["in_utc"])
    for q in base.to_dict("records"):
        r = six[(q["side"], q["in_utc"])]
        assert abs(r["in_price"] - q["in_price"]) < 1e-4 and abs(r["stop"] - q["stop"]) < 1e-4
    print("60x6 reproduces the 77:", len(base), "of", len(six))
    t = pd.read_csv(sc.TAB / "dride82_trades.csv", comment="#", usecols=["side", "in_utc"], parse_dates=["in_utc"])
    assert len(t) == 152
    cand = candidates(m1, old)
    far = [r for r in cand if not (abs(t.in_utc - r["in_utc"]) <= 3 * H).any()]
    side_only = sum(not ((t.side == r["side"]) & (abs(t.in_utc - r["in_utc"]) <= 3 * H)).any() for r in cand)
    rows = finish(merge(far))
    seen = pd.concat([pd.read_csv(sc.TAB / f, comment="#", usecols=["side", "in_utc"], parse_dates=["in_utc"]) for f in ("dride86_a.csv", "dride87_a.csv")])
    f5 = m1.index.floor("5min").unique()
    for q in rows:
        t = q["in_utc"]
        q["seen87"] = int(((seen.side == q["side"]) & (abs(seen.in_utc - t) <= 3 * H)).any())
        q["near_new"] = "+".join(o["name"] for o in rows if o is not q and o["side"] == q["side"] and abs(o["in_utc"] - t) <= 3 * H)
        q["bars5m"] = int(((f5 >= t - 3 * H) & (f5 < t)).sum())
    d = pd.DataFrame(rows)[["name", "side", "tf", "n_box", "signal_utc", "in_utc", "in_price", "stop", "R_pips", "line", "box_top", "box_bot", "past_pips", "state", "fired", "seen87", "near_new", "bars5m"]]
    for fname, note, data in (("dride89_scenes.csv", NOTE, d), ("dride89_key.csv", "# experiment only. picture file = name.", d[["name", "side", "tf", "n_box", "fired"]])):
        with open(sc.TAB / fname, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            data.to_csv(fh, index=False)
    print("seen87", int(d.seen87.sum()), "| with near_new", int((d.near_new != "").sum()), "| bars5m<36", int((d.bars5m < 36).sum()))
    fired = pd.Series([f for s in d.fired for f in s.split("+")])
    print("candidates", len(cand), "| removed near 152", len(cand) - len(far), "(same side only would leave", side_only, "not", len(far), ") | merged", len(far) - len(rows), "| scenes", len(d), d.side.value_counts().to_dict())
    print("by fired", fired.value_counts().sort_index().to_dict())
    print("by representative", d.groupby(["tf", "n_box"]).size().to_dict(), "| 見送り", int((d.state == "見送り").sum()))
    x = d.sort_values(["side", "in_utc"])
    print("within 3h of another new scene (same side)", int((x.groupby("side").in_utc.diff() <= 3 * H).sum()))
    seen = pd.concat([pd.read_csv(sc.TAB / f, comment="#", usecols=["side", "in_utc"], parse_dates=["in_utc"]) for f in ("dride86_a.csv", "dride87_a.csv")])
    print("within 3h of a dride86/87 scene (same side)", sum(bool(((seen.side == q.side) & (abs(seen.in_utc - q.in_utc) <= 3 * H)).any()) for q in d.itertuples()))
    for i in sorted({0, len(rows) // 4, len(rows) // 2, 3 * len(rows) // 4, len(rows) - 1}):  # 先読みの確かめ
        q = rows[i]
        cut = m1.iloc[:m1.index.searchsorted(q["in_utc"])]
        again = {(r["side"], r["in_utc"], r["tf"], r["n_box"]): r for r in candidates(cut, old, (q["tf"],), (q["n_box"],))}
        r = again[(q["side"], q["in_utc"], q["tf"], q["n_box"])]
        same = all(r[k] == q[k] for k in ("signal_utc", "in_price", "stop", "line", "box_top", "box_bot"))
        print("cut-check", q["name"], "same" if same else "DIFFERENT")
        assert same


if __name__ == "__main__":
    main()
