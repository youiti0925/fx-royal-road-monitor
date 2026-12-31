"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride48 と同じ 224 回。1 分の終値で向きを確かめた後、元の入る値段まで戻ったら指値で入る。降り方は同じ。
合計・勝ち数・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride49_pullback.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride48_delayed import END, EPS, KEY, M, PIP, TAB, entries, load, walk  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d49w")
VARIANTS = [(x, 30) for x in (.3, .5)]
PS = (30, 60, 120)

NOTE = """# experiment only / not traded / AI-assumed (観測専用). One row per entry x (X,W) x P (224 x 2 x 3). FXCM 1m < 2024-02-01. No totals.
# keys: row,N,scene_side,side,rng_rule,entry_utc (UTC; the ORIGINAL signal time). group: used128 / pictured96 as dride48_delayed.csv. BUY chart side = Bid, SELL = Ask. R = original stop_pips.
# X, W: confirmation as dride48 (1m close at least X*R beyond the original entry_price within W minutes, original stop not touched first). P: minutes a limit order at the original chart-side entry_price stays after the confirming bar.
# status: stopped_before_confirm / no_confirm: as dride48. target_before_fill: confirmed, but the original target price was touched before the fill (from entry_utc on, incl. the wait for confirmation; a fill bar that touches the target but not the stop also counts here). no_fill: no fill within P minutes. entered.
# confirm_utc: end of the confirming bar (also given for target_before_fill / no_fill). fill_utc: end of the first later 1m bar whose range reaches entry_price (BUY Bid low <= it, SELL Ask high >= it), ending within P minutes. fill_price: BUY = entry_price + spread, SELL = entry_price - spread; spread = AskClose - BidClose of the fill bar.
# new_stop_pips / new_target_pips: from fill_price to the ORIGINAL stop_price / target_price, rounded to 0.1. rr_ok: yes if new_target_pips >= 2*new_stop_pips.
# out_utc, out_price, reason: a fill bar that also touches the original stop = stop on that bar; otherwise exit as dride48 from the bar after the fill bar (the fill bar's target side is never counted), life 8h from fill_utc. out_utc = 1m bar label. real_pips = trade-direction (out_price - fill_price).
# minutes_confirm_to_fill: fill_utc - confirm_utc. max_favourable_r_before_fill: furthest chart-side price beyond entry_price, in R, from the confirming close through the bars before the fill bar (fill bar excluded, order unknown).
# real_orig_pips, orig_reason: copied unchanged from the original entry's table. Blank = not applicable."""


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = entries().iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    data = {side: m1[[s + k for k in ("High", "Low", "Close")]].set_axis(["High", "Low", "Close"], axis=1)
            for side, s in (("BUY", "Bid"), ("SELL", "Ask"))}
    spread = m1.AskClose - m1.BidClose
    prev = pd.read_csv(TAB / "dride48_delayed.csv", comment="#", dtype=str).set_index(KEY + ["X", "W"])
    print(f"pullback: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows, both = [], 0
    for i, q in enumerate(d.itertuples(index=False)):
        sg = 1 if q.side == "BUY" else -1
        x = data[q.side]
        at = pd.Timestamp(q.entry_utc)
        e, stop, tgt, R = float(q.entry_price), float(q.stop_price), float(q.target_price), float(q.stop_pips) * PIP

        def stop_hit(high, low):
            return sg * ((low if sg > 0 else high) - stop) <= EPS

        def tgt_hit(high, low):
            return sg * ((high if sg > 0 else low) - tgt) >= -EPS

        for X, W in VARIANTS:
            status, confirm, touched, close_at = "no_confirm", None, False, None
            for t, high, low, close in x.iloc[x.index.searchsorted(at):x.index.searchsorted(at + W * M)].itertuples():
                if stop_hit(high, low):
                    status = "stopped_before_confirm"
                    break
                touched |= bool(tgt_hit(high, low))
                if sg * (close - e) >= X * R - 1e-7:
                    status, confirm, close_at = "confirmed", t + M, close
                    break
            old = prev.loc[tuple(getattr(q, k) for k in KEY) + (str(X), str(W))]
            assert old.status == ("entered" if confirm is not None else status)
            assert confirm is None or pd.Timestamp(old.new_entry_utc) == confirm
            for P in PS:
                r = {k: getattr(q, k) for k in KEY}
                r.update(group=q.group, X=X, W=W, P=P, status=status, confirm_utc="", fill_utc="", fill_price="",
                         new_stop_pips="", new_target_pips="", rr_ok="", out_utc="", out_price="", reason="",
                         real_pips="", minutes_confirm_to_fill="", max_favourable_r_before_fill="",
                         real_orig_pips=q.real_orig_pips, orig_reason=q.orig_reason)
                rows.append(r)
                if confirm is None:
                    continue
                r.update(confirm_utc=confirm, status="target_before_fill" if touched else "no_fill")
                if touched:
                    continue
                best = close_at
                w = x.iloc[x.index.searchsorted(confirm):x.index.searchsorted(confirm + P * M)]
                for t, high, low, close in w.itertuples():
                    if sg * ((low if sg > 0 else high) - e) <= EPS:
                        stopped = bool(stop_hit(high, low))
                        if tgt_hit(high, low):
                            both += 1
                            if not stopped:
                                r["status"] = "target_before_fill"
                                break
                        fill, p = t + M, float(e + sg * spread.at[t])
                        risk = round(sg * (p - stop) / PIP, 1) + 0.0
                        gain = round(sg * (tgt - p) / PIP, 1) + 0.0
                        assert risk > 0
                        ot, op, why = (t, stop, "stop") if stopped else walk(x, fill, sg, stop, tgt)
                        r.update(status="entered", fill_utc=fill, fill_price=round(p, 5), new_stop_pips=risk,
                                 new_target_pips=gain, rr_ok="yes" if gain / risk >= 2 - 1e-9 else "no",
                                 out_utc=ot, out_price=round(float(op), 5), reason=why,
                                 real_pips=round(float(sg * (op - p) / PIP), 2) + 0.0,
                                 minutes_confirm_to_fill=int((fill - confirm) / M),
                                 max_favourable_r_before_fill=round(float(sg * (best - e) / R), 2))
                        break
                    if tgt_hit(high, low):
                        r["status"] = "target_before_fill"
                        break
                    far = high if sg > 0 else low
                    best = far if sg * (far - best) > 0 else best
        if (i + 1) % 32 == 0 or i + 1 == len(d):
            print(f"pullback: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else TAB) / "dride49_pullback.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("entries", len(d), "rows", len(rows), "fill bar also touching target", both, f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
