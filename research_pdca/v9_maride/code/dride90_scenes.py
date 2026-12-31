"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
抜けた後、5 分足の終値が箱の中へ戻ったのを確かめてから、戻る向きに入る。結果の列は作らない。入った後の値動きは読まない。
  python -B research_pdca/v9_maride/code/dride90_scenes.py"""
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M, H, H4, FIVE = sc.PIP, sc.EPS, sc.M, sc.H, sc.H4, sc.FIVE
BOXES = [(15, 6), (15, 12), (15, 24), (240, 3)]
NOTE = """# experiment only / not traded / AI-assumed. NO outcome columns. Breakout = tf bar close outside the box of the N bars before (range <= 1.0 ATR14(4h), 24h spacing per breakout direction, tf, N). break = up / down, side = the ENTRY (opposite).
# Entry = first 5m close back inside the box within 2 clock hours after the signal bar (same price series as the box: up = Bid, down = Ask). stop = farthest price of the breakout from the signal bar start to the entry bar (sell: AskHigh, buy: BidLow) + the entry spread. t2 = 2R.
# far_edge_R = entry to the other box edge / R. exc_pips = farthest beyond the broken edge. d1_with = breakout direction = daily SMA20 slope (5 days). h4_with / h1_with = bar close and SMA20 slope in the breakout direction, at the signal time. Labels only, not stop rules.
# Removed: signal_utc within +-3h of an in_utc of dride82_trades, dride87_a, dride89_scenes. Same side and in_utc (no-return rows: same side and signal time) = one row, longest box in time; fired = all. state: 置ける / 見送り (R<3) / 見送り40 (R>=40) / 戻らず."""


def frames(main, old):
    fr = {}
    for brk in ("BUY", "SELL"):  # 抜けの向き(上 = BUY 側 = Bid)
        one, f4, day, h1, f5 = sc.frames(main, old, brk)
        h1 = h1.copy()
        h1["sma"] = h1.Close.rolling(20).mean()
        fr[brk] = dict(one=one, f4=f4, day=day, h1=h1, f5=f5, tf={t: one.resample(f"{t}min").agg(sc.AGG).dropna() for t, _ in BOXES})
    return fr


def breakouts(brk, fr, tf, L):
    sg = 1 if brk == "BUY" else -1
    x = fr[brk]
    f4, day, h1, bar = x["f4"], x["day"], x["h1"], x["tf"][tf]
    ends4 = f4.index + H4
    atr = f4.atr.to_numpy()
    dsma = day.rolling(20).mean()
    end = bar.index + tf * M
    di = day.index.searchsorted(sc.ny_day(end)) - 1
    hi, lo, cl = bar.High.to_numpy(), bar.Low.to_numpy(), bar.Close.to_numpy()
    last = None
    for i in range(L, len(bar)):
        now, k = end[i], di[i]
        if now > sc.END or k < 24:
            continue
        p = ends4.searchsorted(now, side="right") - 1
        if p < 52:
            continue
        top, bot = hi[i - L:i].max(), lo[i - L:i].min()
        if top - bot > 1.0 * atr[p] + EPS or not (cl[i] > top + EPS if sg > 0 else cl[i] < bot - EPS):
            continue
        if last is not None and not now - last > 24 * H:
            continue
        last = now
        n = h1.index.searchsorted(now - H, side="right") - 1
        mark = lambda ok: "○" if ok else "×"
        yield dict(brk=brk, tf=tf, n_box=L, signal_utc=now, box_top=round(float(top), 5), box_bot=round(float(bot), 5),
                   d1_with=mark(sg * (dsma.iat[k] - dsma.iat[k - 5]) > EPS),
                   h4_with=mark(sg * (f4.Close.iat[p] - f4.sma.iat[p]) > EPS and sg * (f4.sma.iat[p] - f4.sma.iat[p - 5]) > EPS),
                   h1_with=mark(sg * (h1.Close.iat[n] - h1.sma.iat[n]) > EPS and sg * (h1.sma.iat[n] - h1.sma.iat[n - 5]) > EPS))


def enter(q, main, fr):
    """戻りの確かめと入り。使うのは入る足まで。"""
    up = q["brk"] == "BUY"
    sg = -1 if up else 1  # 入る向き
    f5 = fr[q["brk"]]["f5"]
    now = q["signal_utc"]
    a = f5.index.searchsorted(now)
    z = f5.index.searchsorted(now + 2 * H)
    edge = q["box_top"] if up else q["box_bot"]
    c = f5.Close.to_numpy()[a:z]
    back = np.flatnonzero(c < edge - EPS if up else c > edge + EPS)
    q.update(side="SELL" if up else "BUY", **{"break": "up" if up else "down"})
    if not len(back):
        q.update(state="戻らず", in_utc=pd.NaT)
        return q
    j = a + int(back[0])
    t = f5.index[j] + FIVE
    last = main.iloc[main.index.searchsorted(t) - 1]
    spread = float(last.AskClose - last.BidClose)
    price = round(float(f5.Close.iat[j]), 5)
    start = main.index.searchsorted(now - q["tf"] * M)
    w = main.iloc[start:main.index.searchsorted(t)]
    stop = round(float(w.AskHigh.max() + spread if up else w.BidLow.min() - spread), 5)
    R = round(sg * (price - stop) / PIP, 1) + 0.0
    far = q["box_bot"] if up else q["box_top"]
    beyond = (w.BidHigh.max() - edge) if up else (edge - w.AskLow.min())
    level = math.floor(price + 1e-9) + 1 if sg > 0 else math.ceil(price - 1e-9) - 1
    f5i = main.index[main.index.searchsorted(t - 3 * H):main.index.searchsorted(t)].floor("5min").unique()
    q.update(in_utc=t, in_price=price, stop=stop, R_pips=R, t2=round(price + 2 * (price - stop), 5),
             far_edge_R=round(float(sg * (far - price) / PIP / R), 2), exc_pips=round(float(beyond / PIP), 1), bars_back=int(back[0]) + 1,
             round_pips=round(sg * (level - price) / PIP, 1), bars5m=len(f5i), state="見送り" if R < 3 else ("見送り40" if R >= 40 else "置ける"))
    return q


def old_times():
    return pd.concat([pd.read_csv(sc.TAB / f, comment="#", usecols=["in_utc"], parse_dates=["in_utc"]).in_utc for f in ("dride82_trades.csv", "dride87_a.csv", "dride89_scenes.csv")])


def signals(main, old, boxes=BOXES):
    fr = frames(main, old)
    return [enter(r, main, fr) for tf, L in boxes for b in fr for r in breakouts(b, fr, tf, L)]


def main():
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    cand = signals(m1, old)
    t = old_times()
    assert len(t) == 152 + 50 + 145
    far = [r for r in cand if not (abs(t - r["signal_utc"]) <= 3 * H).any()]
    rows = {}
    for r in sorted(far, key=lambda r: (r["signal_utc"], r["side"], -r["tf"] * r["n_box"], -r["tf"])):
        key = (r["side"], r["in_utc"]) if r["state"] != "戻らず" else (r["side"], "none", r["signal_utc"])
        if key in rows:
            rows[key]["fired"] += f"+{r['tf']}x{r['n_box']}"
        else:
            rows[key] = dict(r, fired=f"{r['tf']}x{r['n_box']}")
    rows = sorted(rows.values(), key=lambda r: (r["signal_utc"] if r["state"] == "戻らず" else r["in_utc"], r["side"]))
    v = n = 0
    for r in rows:
        if r["state"] == "置ける":
            v += 1
            r["name"] = f"V{v:03d}"
        else:
            n += 1
            r["name"] = f"N{n:03d}"
    cols = ["name", "side", "break", "tf", "n_box", "fired", "signal_utc", "in_utc", "in_price", "stop", "R_pips", "t2", "box_top", "box_bot", "far_edge_R", "exc_pips", "bars_back",
            "round_pips", "bars5m", "d1_with", "h4_with", "h1_with", "state"]
    d = pd.DataFrame(rows)[cols]
    d["bars_back"], d["bars5m"] = d.bars_back.astype("Int64"), d.bars5m.astype("Int64")
    for fname, note, data in (("dride90_scenes.csv", NOTE, d), ("dride90_key.csv", "# experiment only. picture file = name (V = 置ける).", d[["name", "side", "tf", "n_box", "fired", "state"]])):
        with open(sc.TAB / fname, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            data.to_csv(fh, index=False)
    x = d[d.in_utc.notna()]
    print("signals", len(cand), "| removed near old", len(cand) - len(far), "| merged", len(far) - len(rows), "| rows", len(d))
    print("state", d.state.value_counts().to_dict())
    print("tf x N (representative)", d.groupby(["tf", "n_box"]).size().to_dict(), "| fired", pd.Series([f for s in d.fired for f in s.split("+")]).value_counts().to_dict())
    print("side all", d.side.value_counts().to_dict(), "| side 置ける", d[d.state == "置ける"].side.value_counts().to_dict())
    print("R median/max entered", float(x.R_pips.median()), float(x.R_pips.max()), "| R 置ける median/max", float(d[d.state == "置ける"].R_pips.median()), float(d[d.state == "置ける"].R_pips.max()))
    print("entry within 3h of old", int(sum((abs(t - u) <= 3 * H).any() for u in x.in_utc)), "| 置ける d1_with", d[d.state == "置ける"].d1_with.value_counts().to_dict(),
          "| 置ける bars5m<36", int((d[d.state == "置ける"].bars5m < 36).sum()), "| same side within 3h pairs (置ける)", int((d[d.state == "置ける"].sort_values(["side", "in_utc"]).groupby("side").in_utc.diff() <= 3 * H).sum()))
    ok = [r for r in rows if r["state"] == "置ける"]  # 先読みの確かめ: 入る時刻より後を切り落とす
    for i in np.round(np.linspace(0, len(ok) - 1, 5)).astype(int):
        q = ok[i]
        cut = m1.iloc[:m1.index.searchsorted(q["in_utc"])]
        again = {(r["brk"], r["signal_utc"]): r for r in signals(cut, old, [(q["tf"], q["n_box"])])}[(q["brk"], q["signal_utc"])]
        same = all(again[k] == q[k] for k in ("in_utc", "in_price", "stop", "exc_pips", "bars_back", "d1_with", "h4_with", "h1_with", "bars5m"))
        print("cut-check", q["name"], "same" if same else "DIFFERENT")
        assert same


if __name__ == "__main__":
    main()
