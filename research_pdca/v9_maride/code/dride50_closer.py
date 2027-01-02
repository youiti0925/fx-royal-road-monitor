"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride48 と同じ 224 回・同じ確かめで、確かめの終値で入り、損切りを近く置く。降り方は同じ。合計・勝ち数・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride50_closer.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride48_delayed import END, EPS, KEY, LIFE, M, PIP, TAB, entries, load, walk  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d50w")
VARIANTS = [(x, 30) for x in (.3, .5)]
SAME48 = ["status", "new_entry_utc", "new_entry_price", "new_stop_pips", "new_target_pips", "rr_ok", "out_utc",
          "out_price", "reason", "real_pips", "real_orig_pips", "orig_reason"]

NOTE = """# experiment only / not traded / AI-assumed (観測専用). One row per entry x (X,W) x S (224 x 2 x 2). FXCM 1m < 2024-02-01. No totals.
# keys: row,N,scene_side,side,rng_rule,entry_utc (UTC; the ORIGINAL signal time). group: used128 / pictured96 as dride48_delayed.csv. BUY chart side = Bid, SELL = Ask.
# X, W: confirmation and entry exactly as dride48 (1m close at least X*R beyond the original entry_price within W minutes, original stop not touched first; R = original stop_pips).
# S: orig = original stop_price (same as dride48). swing = most adverse chart-side price of the 1m bars from the original signal bar (the 1m bar ending at entry_utc) through the confirming bar, both included (BUY lowest Bid low, SELL highest Ask high), moved 1.0 pip further away; if farther than the original stop_price, the original is used.
# status: stopped_before_confirm / no_confirm / entered. new_entry_utc: end of the confirming bar. new_entry_price: BUY = Ask close, SELL = Bid close of that bar. new_stop_price: the stop used. new_stop_pips / new_target_pips: from new_entry_price, rounded to 0.1 (target price = original). rr_ok: yes if new_target_pips >= 2*new_stop_pips.
# out_utc, out_price, reason: from the bar after entry, stop first then target on the chart side, fill at level, else life_end at the last close before new_entry_utc+8h. out_utc = 1m bar label. real_pips = trade-direction (out_price - new_entry_price).
# after_stop_then_target: only for reason=stop: yes if a bar AFTER the stop bar, still before new_entry_utc+8h, reached the original target on the chart side. real_orig_pips, orig_reason: copied unchanged. Blank = not applicable."""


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
    real = {"BUY": m1.AskClose, "SELL": m1.BidClose}
    print(f"closer: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows = []
    for i, q in enumerate(d.itertuples(index=False)):
        sg = 1 if q.side == "BUY" else -1
        x = data[q.side]
        at = pd.Timestamp(q.entry_utc)
        e, stop, tgt, R = float(q.entry_price), float(q.stop_price), float(q.target_price), float(q.stop_pips) * PIP
        for X, W in VARIANTS:
            status, new = "no_confirm", None
            for t, high, low, close in x.iloc[x.index.searchsorted(at):x.index.searchsorted(at + W * M)].itertuples():
                if sg * ((low if sg > 0 else high) - stop) <= EPS:
                    status = "stopped_before_confirm"
                    break
                if sg * (close - e) >= X * R - 1e-7:
                    status, new = "entered", t + M
                    break
            for S in ("swing", "orig"):
                r = {k: getattr(q, k) for k in KEY}
                r.update(group=q.group, X=X, W=W, S=S, status=status, new_entry_utc="", new_entry_price="",
                         new_stop_price="", new_stop_pips="", new_target_pips="", rr_ok="", out_utc="", out_price="",
                         reason="", real_pips="", real_orig_pips=q.real_orig_pips, orig_reason=q.orig_reason,
                         after_stop_then_target="")
                rows.append(r)
                if new is None:
                    continue
                used = stop
                if S == "swing":
                    assert (at - M) in x.index
                    w = x.loc[at - M:new - M]
                    used = round(float(w.Low.min() if sg > 0 else w.High.max()) - sg * PIP, 5)
                    if sg * (stop - used) > EPS:
                        used = stop
                p = float(real[q.side].at[new - M])
                risk = round(sg * (p - used) / PIP, 1) + 0.0
                gain = round(sg * (tgt - p) / PIP, 1) + 0.0
                assert risk > 0, (q.row, q.N, q.entry_utc, S)
                ot, op, why = walk(x, new, sg, used, tgt)
                after = ""
                if why == "stop":
                    rest = x[(x.index > ot) & (x.index < new + LIFE)]
                    far = rest.High if sg > 0 else rest.Low
                    after = "yes" if (sg * (far - tgt) >= -EPS).any() else "no"
                r.update(new_entry_utc=new, new_entry_price=round(p, 5), new_stop_price=round(used, 5), new_stop_pips=risk,
                         new_target_pips=gain, rr_ok="yes" if gain / risk >= 2 - 1e-9 else "no", out_utc=ot,
                         out_price=round(float(op), 5), reason=why, real_pips=round(float(sg * (op - p) / PIP), 2) + 0.0,
                         after_stop_then_target=after)
        if (i + 1) % 32 == 0 or i + 1 == len(d):
            print(f"closer: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else TAB) / "dride50_closer.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)

    # 確かめ: S=orig は dride48_delayed.csv の同じ X, W と同じ
    k = KEY + ["X", "W"]
    a = pd.read_csv(path, comment="#", dtype=str)
    a = a[a.S == "orig"].set_index(k)[SAME48]
    b = pd.read_csv(TAB / "dride48_delayed.csv", comment="#", dtype=str).set_index(k)[SAME48].loc[a.index]
    pd.testing.assert_frame_equal(a.fillna(""), b.fillna(""))
    print("entries", len(d), "rows", len(rows), "S=orig equals dride48:", len(a), "rows x", len(SAME48), "columns",
          f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
