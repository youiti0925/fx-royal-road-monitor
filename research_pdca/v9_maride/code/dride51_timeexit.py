"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride48 と同じ 224 回。元の入り・損切り・利確のまま、T 分以内に向きが確かめられなければ T 分の終値で早く降りる。
合計・勝ち数・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride51_timeexit.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride48_delayed import END, KEY, M, PIP, TAB, entries, load, walk  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d51w")
VARIANTS = [(x, t) for x in (.3, .5) for t in (15, 30, 60)]

NOTE = """# experiment only / not traded / AI-assumed (観測専用). One row per entry x (X,T) (224 x 6). FXCM 1m < 2024-02-01. No totals.
# keys: row,N,scene_side,side,rng_rule,entry_utc (UTC). group: used128 / pictured96 as dride48_delayed.csv. Original entry, stop, target, 8h life. BUY chart side = Bid, SELL = Ask. R = original stop_pips.
# X, T: confirmed=yes if a 1m close at or beyond entry_price + X*R (trade direction) came in a bar ending within T minutes of entry_utc and BEFORE the bar of the original exit. confirm_utc = end of that bar (blank if no).
# A trade already ended by stop / target within T minutes keeps the original exit even with confirmed=no. If not confirmed and still open after the minute-T bar: reason=time_exit, out at the close of the last bar ending at or before entry_utc+T (BUY Bid, SELL Ask; same side as the original exits).
# out_utc = 1m bar label. out_price, reason (stop / target / life_end / time_exit). real_pips = trade-direction (out_price - original real_entry_price). real_orig_pips, orig_reason: copied unchanged.
# time_exit rows only: pips_at_exit_r = real_pips / stop_pips. later_target / later_stop: yes if the original (unchanged) trade ended afterwards at target / stop (stop first within a bar); both no = it ran to life_end."""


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
    print(f"timeexit: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows, checked = [], 0
    for i, q in enumerate(d.itertuples(index=False)):
        sg = 1 if q.side == "BUY" else -1
        x = data[q.side]
        at = pd.Timestamp(q.entry_utc)
        e, stop, tgt = float(q.entry_price), float(q.stop_price), float(q.target_price)
        R, real = float(q.stop_pips) * PIP, float(q.real_entry_price)
        ot, op, ow = walk(x, at, sg, stop, tgt)
        assert ow == q.orig_reason and ot == pd.Timestamp(q.orig_out_utc), (q.row, q.N, q.entry_utc)
        for X, T in VARIANTS:
            w = x.iloc[x.index.searchsorted(at):x.index.searchsorted(min(at + T * M, ot))]
            hit = w.index[sg * (w.Close - e) >= X * R - 1e-7]
            confirmed = len(hit) > 0
            out, price, why = ot, op, ow
            last = x.index[x.index.searchsorted(at + T * M) - 1]  # T 分までに終わった最後の足
            assert last >= at
            if not confirmed and ot > last:
                out, price, why = last, float(x.Close.at[last]), "time_exit"
            pips = round(float(sg * (price - real) / PIP), 2) + 0.0
            if confirmed:
                assert abs(pips - float(q.real_orig_pips)) < .011, (q.row, q.N, q.entry_utc, pips, q.real_orig_pips)
                checked += 1
            te = why == "time_exit"
            r = {k: getattr(q, k) for k in KEY}
            r.update(group=q.group, X=X, T=T, confirmed="yes" if confirmed else "no",
                     confirm_utc=hit[0] + M if confirmed else "", out_utc=out, out_price=round(float(price), 5),
                     reason=why, real_pips=pips, real_orig_pips=q.real_orig_pips, orig_reason=q.orig_reason,
                     pips_at_exit_r=round(pips / float(q.stop_pips), 2) + 0.0 if te else "",
                     later_target=("yes" if ow == "target" else "no") if te else "",
                     later_stop=("yes" if ow == "stop" else "no") if te else "")
            rows.append(r)
        if (i + 1) % 32 == 0 or i + 1 == len(d):
            print(f"timeexit: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else TAB) / "dride51_timeexit.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("entries", len(d), "rows", len(rows), "confirmed=yes rows with real_pips == real_orig_pips:", checked,
          "of", sum(r["confirmed"] == "yes" for r in rows), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
