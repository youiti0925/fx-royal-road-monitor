"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
絵にした 224 回(dride44 の 128 回 + dride43_count の 96 回)を「向きが変わったのを 1 分の終値で確かめてから、遅れて入る」に変えた表。
降り方は元(dride42_exits の orig)と同じ。合計・勝ち数・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride48_delayed.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride33_horizon import END, load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

TAB = Path(__file__).resolve().parents[1] / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d48w")
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
USE = KEY + ["entry_price", "stop_price", "stop_pips", "target_price", "orig_out_price", "orig_out_utc",
             "orig_reason", "real_entry_price", "real_orig_pips"]
PIP, EPS = .01, 1e-9
M, LIFE = pd.Timedelta("1min"), pd.Timedelta("8h")
VARIANTS = [(x, w) for x in (.3, .5) for w in (15, 30)]

NOTE = """# experiment only / not traded / AI-assumed (観測専用). One row per entry x variant (224 x 4). FXCM 1m < 2024-02-01. No totals.
# keys: row,N,scene_side,side,rng_rule,entry_utc (UTC; entry_utc = the ORIGINAL signal/entry time, end of its 1m bar).
# group: used128 = rows of dride44_exits.csv; pictured96 = the rows of dride41_key.csv + dride42_key.csv (values from dride43_spread.csv).
# X, W: variant. After entry_utc, 1m bars ending within W minutes are walked (BUY on Bid, SELL on Ask). R = original stop_pips.
# status: stopped_before_confirm = the original stop price was touched first (a bar that both touches it and closes beyond the level counts as stopped); entered = a 1m close at least X*R beyond the original entry_price in the trade direction; no_confirm = neither within W minutes. A touch of the original target before confirming does not cancel (see target_touched_before).
# new_entry_utc: end of the confirming 1m bar. new_entry_price: real entry side, BUY = Ask close, SELL = Bid close of that bar (same spread convention as dride43_spread).
# new_stop_pips / new_target_pips: from new_entry_price to the ORIGINAL stop_price / target_price, in the trade direction, rounded to 0.1. rr_ok: yes if new_target_pips >= 2*new_stop_pips (row kept either way).
# out_utc, out_price, reason: exit as dride42_exits orig (stop/target prices unchanged, judged on the chart side BUY Bid / SELL Ask, stop first then target, fill at level; else life_end at the last close before new_entry_utc+8h). out_utc = 1m bar label. real_pips = trade-direction (out_price - new_entry_price).
# target_touched_before: yes if the original target price was touched in the bars up to and including the confirming bar (entered rows only). real_orig_pips, orig_reason: copied unchanged from the original entry's table.
# Blank = not applicable (no entry)."""


def entries():
    a = pd.read_csv(TAB / "dride44_exits.csv", comment="#", usecols=USE, dtype=str).assign(group="used128")
    s = pd.read_csv(TAB / "dride43_spread.csv", comment="#", usecols=USE, dtype=str)
    k = pd.concat([pd.read_csv(TAB / f"dride{n}_key.csv", comment="#", usecols=KEY, dtype=str) for n in (41, 42)])
    b = s.merge(k, on=KEY, validate="one_to_one").assign(group="pictured96")
    d = pd.concat([a, b], ignore_index=True)
    assert len(a) == 128 and len(b) == len(k) == 96 and not d.duplicated(KEY).any()
    return d


def walk(x, at, sg, stop, tgt):
    """dride42 の orig と同じ降り方。at から 8 時間。"""
    a, z = x.index.searchsorted(at), x.index.searchsorted(at + LIFE)
    T = x.index[a:z]
    h, l, c = (x[k].to_numpy()[a:z] for k in ("High", "Low", "Close"))
    fav, adv = (h, l) if sg > 0 else (l, h)
    for j in range(len(T)):
        if sg * (adv[j] - stop) <= EPS:
            return T[j], stop, "stop"
        if sg * (fav[j] - tgt) >= -EPS:
            return T[j], tgt, "target"
    return T[-1], c[-1], "life_end"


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
    print(f"delayed: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows = []
    for i, q in enumerate(d.itertuples(index=False)):
        sg = 1 if q.side == "BUY" else -1
        x = data[q.side]
        at = pd.Timestamp(q.entry_utc)
        e, stop, tgt, R = float(q.entry_price), float(q.stop_price), float(q.target_price), float(q.stop_pips) * PIP

        # 確かめ: 元の入りの降り方と本当の値段の損益が元の表と一致する
        ot, op, ow = walk(x, at, sg, stop, tgt)
        assert ow == q.orig_reason and ot == pd.Timestamp(q.orig_out_utc) and abs(op - float(q.orig_out_price)) < 2e-5, (q.row, q.N, q.entry_utc)
        assert abs(real[q.side].at[at - M] - float(q.real_entry_price)) < 2e-5
        assert abs(sg * (op - float(q.real_entry_price)) / PIP - float(q.real_orig_pips)) < .02

        for X, W in VARIANTS:
            r = {k: getattr(q, k) for k in KEY}
            r.update(group=q.group, X=X, W=W, status="no_confirm", new_entry_utc="", new_entry_price="",
                     new_stop_pips="", new_target_pips="", rr_ok="", out_utc="", out_price="", reason="",
                     real_pips="", target_touched_before="", real_orig_pips=q.real_orig_pips, orig_reason=q.orig_reason)
            w = x.iloc[x.index.searchsorted(at):x.index.searchsorted(at + W * M)]  # 足の終わりが at+W まで
            touched = False
            for t, high, low, close in w.itertuples():
                if sg * ((low if sg > 0 else high) - stop) <= EPS:
                    r["status"] = "stopped_before_confirm"
                    break
                touched |= bool(sg * ((high if sg > 0 else low) - tgt) >= -EPS)
                if sg * (close - e) >= X * R - 1e-7:
                    new, p = t + M, float(real[q.side].at[t])
                    risk = round(sg * (p - stop) / PIP, 1) + 0.0
                    gain = round(sg * (tgt - p) / PIP, 1) + 0.0
                    assert risk > 0
                    ot2, op2, ow2 = walk(x, new, sg, stop, tgt)
                    r.update(status="entered", new_entry_utc=new, new_entry_price=round(p, 5), new_stop_pips=risk,
                             new_target_pips=gain, rr_ok="yes" if gain / risk >= 2 - 1e-9 else "no",
                             out_utc=ot2, out_price=round(float(op2), 5), reason=ow2,
                             real_pips=round(float(sg * (op2 - p) / PIP), 2) + 0.0,
                             target_touched_before="yes" if touched else "no")
                    break
            rows.append(r)
        if (i + 1) % 32 == 0 or i + 1 == len(d):
            print(f"delayed: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else TAB) / "dride48_delayed.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("entries", len(d), d.group.value_counts().to_dict(), "rows", len(rows), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
