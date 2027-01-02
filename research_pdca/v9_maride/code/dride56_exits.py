"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
321 回の入り・元の損切り・元の利確は変えず、得した後の守り方を 1 分足で順に追って列にする。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride56_exits.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride48_delayed import END, KEY, LIFE, M, PIP, TAB, load  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d56w")
FIVE = pd.Timedelta("5min")
EPS = 1e-8
VARS = ["X0", "B10", "B15", "B20", "H10", "T5", "L10"]

NOTE = """# experiment only / not traded / AI-assumed (観測専用). Rows and keys = dride55_pre321.csv (321). Entry, original stop and target unchanged. No totals.
# Chart side: BUY = Bid, SELL = Ask (both "reached" tests and exit prices). 1m bars from entry_utc to <entry+8h. Within one bar the adverse side is judged first. FXCM 1m < 2024-02-01. R = stop_pips (distance from chart-side entry_price).
# <v>_pips: real pips = trade-direction (exit price - real entry price), so the spread is included. <v>_reason: stop / target / life_end / be_stop / trail_stop / lock_stop. <v>_min: end of the exit bar minus entry_utc.
# A moved stop works from the bar AFTER the trigger bar; if that bar already opens beyond it, the fill is the open (worse), else the level. The original stop and the target fill at their level, as before.
# X0: original exit. B10 / B15 / B20: once price is 1.0 / 1.5 / 2.0 R in favour, stop -> entry_price (chart side).
# H10: half out at +1.0R, other half = B10 (stop -> entry_price, original target); pips = average of the halves; reason "1R+<reason of the other half>"; minutes = the later half. If +1R is never reached it equals X0.
# T5: after +1.0R, stop = max(entry_price, latest confirmed 5m swing low - 1 pip) (SELL mirrored: min(entry, swing high + 1 pip)); never worse than entry_price; only tightens. Swing = 2 bars each side (ties count), clock-aligned 5m, known when the 2nd later bar has closed, may predate entry; a swing level not behind the last 1m close is not used.
# L10: after +1.0R, stop -> entry_price + 0.5 R in favour.
# fav_before_exit_x: best favourable move / R before the X0 exit (the stop bar's favourable side not counted; a target exit counts up to the target). reached_10 / 15 / 20: end (UTC) of the first bar reaching +1.0 / 1.5 / 2.0 R before the X0 exit; blank if not."""


def all321():
    use = KEY + ["entry_price", "stop_price", "stop_pips", "target_price", "real_entry_price"]
    src = pd.concat([pd.read_csv(TAB / f, comment="#", usecols=use, dtype=str) for f in ("dride44_exits.csv", "dride43_spread.csv")])
    p = pd.read_csv(TAB / "dride55_pre321.csv", comment="#", usecols=KEY + ["group", "real_pips"], dtype=str)
    d = p.merge(src, on=KEY, how="left", validate="one_to_one")
    assert len(d) == 321 and d.entry_price.notna().all()
    return d


def prepare(m1):
    out = {}
    for side, s in (("BUY", "Bid"), ("SELL", "Ask")):
        sg = 1 if side == "BUY" else -1
        x = m1[[s + k for k in ("Open", "High", "Low", "Close")]].set_axis(["o", "h", "l", "c"], axis=1)
        f = x.resample("5min").agg(dict(h="max", l="min")).dropna()
        v = f.l if sg > 0 else -f.h
        is_sw = (v <= v.rolling(5, center=True).min() + EPS).to_numpy()
        idx = [i for i in range(2, len(f) - 2) if is_sw[i]]
        known = pd.DatetimeIndex([f.index[i + 2] + FIVE for i in idx])
        level = [(f.l.iat[i] - PIP) if sg > 0 else (f.h.iat[i] + PIP) for i in idx]
        out[side] = (x, known, level)
    return out


def trade(q, data):
    """-> (案ごとの dict(price, reason, at), 参考の dict)"""
    sg = 1 if q.side == "BUY" else -1
    x, known, level = data[q.side]
    at = pd.Timestamp(q.entry_utc)
    e, stop, tgt = float(q.entry_price), float(q.stop_price), float(q.target_price)
    R = float(q.stop_pips) * PIP
    a, z = x.index.searchsorted(at), x.index.searchsorted(at + LIFE)
    T = x.index[a:z]
    o, h, l, c = (x[k].to_numpy()[a:z] for k in ("o", "h", "l", "c"))
    fav, adv = (h, l) if sg > 0 else (l, h)

    def reach(j, k):
        return sg * (fav[j] - (e + sg * k * R)) >= -1e-7

    def run(k=None, move=None, why=""):
        cur, trig = stop, None
        for j in range(len(T)):
            if trig is not None:
                cur = move(j, cur)
            moved = abs(cur - stop) > EPS
            if sg * (adv[j] - cur) <= EPS:
                px = o[j] if moved and sg * (o[j] - cur) < 0 else cur
                return dict(j=j, price=px, reason=why if moved else "stop")
            if trig is None and k and reach(j, k):
                trig = j
            if sg * (fav[j] - tgt) >= -EPS:
                return dict(j=j, price=tgt, reason="target")
        return dict(j=len(T) - 1, price=c[-1], reason="life_end")

    def swing(j, cur):
        cand = e if sg * (e - cur) > 0 else cur
        n = known.searchsorted(T[j], side="right")
        if n and sg * (level[n - 1] - cand) > EPS and sg * (c[j - 1] - level[n - 1]) > EPS:
            cand = level[n - 1]
        return cand

    res = {"X0": run()}
    for name, k in (("B10", 1.0), ("B15", 1.5), ("B20", 2.0)):
        res[name] = run(k, lambda j, cur: e, "be_stop")
    res["T5"] = run(1.0, swing, "trail_stop")
    res["L10"] = run(1.0, lambda j, cur: e + sg * .5 * R, "lock_stop")

    x0 = res["X0"]
    end = x0["j"] if x0["reason"] == "stop" else x0["j"] + 1  # 元の出口までの足(損切りの足は含めない)
    info = {}
    for name, k in (("reached_10", 1.0), ("reached_15", 1.5), ("reached_20", 2.0)):
        info[name] = next((T[j] + M for j in range(end) if reach(j, k)), "")
    best = max((sg * (fav[j] - e) for j in range(end)), default=0.0)
    if x0["reason"] == "target":
        best = sg * (tgt - e)
    info["fav_before_exit_x"] = round(max(float(best / R), 0.0), 2)

    for v in res.values():
        v["at"] = T[v["j"]]
    if info["reached_10"] != "":
        b = res["B10"]
        res["H10"] = dict(b, reason="1R+" + b["reason"], half_price=e + sg * R, half_at=info["reached_10"] - M)
    else:
        res["H10"] = dict(x0)
    real = float(q.real_entry_price)
    for name, v in res.items():
        px = (v["price"] + v["half_price"]) / 2 if "half_price" in v else v["price"]
        v["pips"] = round(float(sg * (px - real) / PIP), 2) + 0.0
        v["min"] = int((v["at"] + M - at) / M)
    return res, info


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = all321().iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    data = prepare(m1)
    print(f"exits: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows, bad = [], 0
    for i, q in enumerate(d.itertuples(index=False)):
        res, info = trade(q, data)
        r = {k: getattr(q, k) for k in KEY}
        r.update(group=q.group, stop_pips=q.stop_pips)
        for v in VARS:
            r.update({f"{v}_pips": res[v]["pips"], f"{v}_reason": res[v]["reason"], f"{v}_min": res[v]["min"]})
        r.update(fav_before_exit_x=info["fav_before_exit_x"], reached_10=info["reached_10"],
                 reached_15=info["reached_15"], reached_20=info["reached_20"])
        bad += abs(res["X0"]["pips"] - float(q.real_pips)) > .011
        rows.append(r)
        if (i + 1) % 64 == 0 or i + 1 == len(d):
            print(f"exits: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else TAB) / "dride56_exits.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("rows", len(rows), "X0 mismatch with original real_pips:", int(bad), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
