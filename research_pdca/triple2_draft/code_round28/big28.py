"""大きい版(4時間足の波→15分足)。16回目の finder/run16 を読むだけで使い、入る合図を旗・三角・くさびの線抜けに替えた行を作る。
python big28.py   -> round28/big_events.csv, big_funnel.csv, big_existing.csv。判断の足より後は使わない。成績なし。"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCR = "/tmp/claude-0/s/297670254253/scratchpad/r28"
os.environ.setdefault("TRIPLE2_CACHE", SCR + "/cache_big")
sys.path.insert(0, str(HERE.parent / "code_round16"))
import finder as F
import run16 as R

import numpy as np
import pandas as pd

import shapes28 as S

OUT = HERE.parent / "round28"
NAME, TF = "L0", "M15"
MINLEN, MAXLEN = F.G1_K * 4, F.G1_MAX        # 12〜136本(16回目の形の長さのまま)
W1 = R.BASE_N                                # 27本(16回目のまま)
ALT = {"": {}, "max500": dict(maxlen=500), "pts3": dict(npts=3)}     # 数だけ比べる版


def build(P, bars, maxlen=MAXLEN, npts=S.NPTS):
    R.switch(W1, 1)
    b, st, ext, daily = F.context(P, bars, NAME)
    ix = F.build_index({"M5": b[TF], "H1": bars["H1"], "H4": bars["H4"], "D": bars["D"], "W": bars["W"]})
    ix["ext"] = ext
    rows, stages = [], {}
    for sign in (1, -1):
        side = "long" if sign > 0 else "short"
        d = b[TF] if sign > 0 else F.mirror(b[TF])
        h4 = b["H4"] if sign > 0 else F.mirror(b["H4"])
        o, h, l, c, a = (d[x].astype(float).values for x in ("o", "h", "l", "c", "atr"))
        H4h, H4l, H4c = h4.h.values, h4.l.values, h4.c.values
        state = st if sign > 0 else np.array([F.FLIP[x] for x in st])
        dstate = daily if sign > 0 else np.array([F.FLIP[x] for x in daily])
        held = F.held_end(SimpleNamespace(P=P, H4_h=H4h, H4_l=H4l, H4_c=H4c, state={"H4": state}), ix)
        hi5, last5 = ix["hi5"][side], ix["last5_of_h4"]
        times, tend = b[TF].t.values, b[TF].end.values
        gap = np.r_[False, np.diff(times) > np.timedelta64(3, "h")]
        adj = gap | np.r_[gap[1:], False]
        wopen = F.last_index(np.r_[False, np.diff(times) > F.WEEK_GAP])
        sh, sl = S.pivots(h, l)
        key, L, done = None, -1, set()
        for t in range(1, len(d)):
            j, jd = ix["H4"][t], ix["D"][t]
            if j < 0 or jd < 0 or not np.isfinite(a[t]) or held[j] < 0:
                key = None
                continue
            e4 = int(held[j])
            i0, window = F.start_index(H4l, e4, P.lookback, F.SW["F2"])
            start, end, e5 = H4l[i0], H4h[e4], int(hi5[e4])
            s = last5[j] + 1
            if s <= t and h[s:t + 1].max() > end:
                e5 = s + int(np.argmax(h[s:t + 1]))
                end, e4 = h[e5], j + 1
            if end <= start or e5 >= t:
                key = None
                continue
            if (i0, e5) != key:
                key, L = (i0, e5), e5 + 1 + int(np.argmin(l[e5 + 1:t + 1]))
            elif l[t] < l[L]:
                L = t
            ret = (end - l[L]) / (end - start)
            if not (.382 <= ret <= .786) or dstate[jd] == "down" or t <= L:
                continue
            wl, wh = H4l[i0:min(e4, j) + 1], H4h[i0:min(e4, j) + 1]
            part = np.minimum(wh, end) - np.maximum(wl, start)
            if e4 > j:
                part = np.r_[part, min(h[s:t + 1].max(), end) - max(l[s:t + 1].min(), start)]
            one_bar = float(part.max() / (end - start))
            if i0 >= e4 or one_bar > 0.5:                 # 急な1本の波は使わない(16回目のまま)
                continue
            pk = (side, e5)
            stages[pk] = max(stages.get(pk, 0), 1)
            if pk in done:
                continue
            stage, hit = S.detect(h, l, c, a, sh, sl, t, e5, end - start, MINLEN, maxlen, early_until=L + W1, npts=npts)
            stages[pk] = max(stages[pk], stage)
            if not hit:
                continue
            why = None
            if wopen[t] >= 0 and tend[t] - times[wopen[t]] <= F.R3_WAIT:
                why = "r3_week_open"
            elif t - L < W1:
                why = "w1_too_early"
            elif h[t] - l[t] > F.R2_RANGE * a[t - 1] or c[t] - (h[hit["s"]] + (h[hit["b"]] - h[hit["s"]]) / (hit["b"] - hit["s"]) * (t - hit["s"])) > F.R2_BEYOND * a[t - 1]:
                why = "r2_big_break"
            elif adj[[L, hit["s"], hit["b"], hit["c1"], hit["c2"]]].any():
                why = "gap_next_to_weekend"
            if why:
                rows.append(dict(status=why, side=side, i=t, end_i=e5, low_i=L, **hit))
                continue
            done.add(pk)                                   # 押しごとに最初の1回(16回目と同じ: 利確の確かめはその後)
            stages[pk] = 6
            s_, b_ = hit["s"], hit["b"]
            entry, stop = c[t], l[hit["low_bar"]] - F.STOP * a[t]
            rr = (end - entry) / (entry - stop)
            if rr >= 2 - 5e-4:
                stages[pk] = 7
            su = (h[b_] - h[s_]) / (b_ - s_)
            sdn = (l[hit["c2"]] - l[hit["c1"]]) / (hit["c2"] - hit["c1"])
            rv = lambda v: round(float(sign * v), 3)
            rows.append(dict(
                status="ok" if rr >= 2 - 5e-4 else "rr_under_2", side=side, i=t, end_i=e5, low_i=L, **hit,
                time=str(pd.Timestamp(tend[t])), ladder=NAME, entry=rv(entry), stop=rv(stop), target=rv(end),
                stop_pips=round(float((entry - stop) * 100), 1), target_pips=round(float((end - entry) * 100), 1),
                rr=round(float(rr), 3), wave_start=rv(start), wave_end=rv(end), wave_start_i=i0, wave_end_i=e4,
                up0=rv(h[s_]), up1=rv(h[s_] + su * (t - s_)), lo0=rv(l[hit["c1"]]), lo1=rv(l[hit["c1"]] + sdn * (t - hit["c1"])),
                key_end=str(pd.Timestamp(times[e5]))))
    return pd.DataFrame(rows), stages


def existing(P, bars):
    R.switch(W1, 1)
    ev = F.run(P, F.context(P, bars, NAME), F.LADDERS[NAME][1], 5)[0]
    return R.firsts(R.chosen(ev))


def load():
    P = F.params()
    bars = F.all_bars(P)
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
    for x in bars.values():
        for col in ("o", "h", "l", "c", "atr"):
            x[col] = x[col].astype(float)
    return P, bars


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    P, bars = load()
    ex = existing(P, bars)
    old = pd.read_csv(HERE.parent / "round16/scenes_L0.csv", encoding="utf-8-sig").drop_duplicates(["side", "end_i"])
    assert len(ex) == len(old) == 11 and list(ex.time) == list(old.time) and np.allclose(ex.entry, old.entry) and np.allclose(ex.stop, old.stop)
    print("reproduced 16th-round scenes:", len(ex))
    base = bars[TF]
    ex = ex.assign(key_end=[str(pd.Timestamp(base.t.iloc[int(i)])) for i in ex.end_i], target=ex.g1)
    ex.to_csv(OUT / "big_existing.csv", index=False, encoding="utf-8-sig")
    funnel = []
    for label, kw in ALT.items():
        ev, stages = build(P, bars, **kw)
        ev.to_csv(OUT / f"big_events{'_' + label if label else ''}.csv", index=False, encoding="utf-8-sig")
        for k, v in stages.items():
            funnel.append(dict(alt=label, side=k[0], end_i=k[1], stage=v))
        ok = ev[ev.status == "ok"]
        print(label or "base", "pullbacks", len(stages), "ok", len(ok), ok["shape"].value_counts().to_dict(),
              "status", ev.status.value_counts().to_dict(), flush=True)
    pd.DataFrame(funnel).to_csv(OUT / "big_funnel.csv", index=False, encoding="utf-8-sig")
