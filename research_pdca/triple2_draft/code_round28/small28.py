"""小さい版(1時間足の波→5分足 S1、→15分足 S6)。25回目の entry25 を読むだけで使い、入る合図を旗・三角・くさびの線抜けに替えた行を作る。
python small28.py   -> round28/small_events.csv, small_funnel.csv, small_existing.csv。判断の足より後は使わない。成績なし。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCR = "/tmp/claude-0/s/297670254253/scratchpad/r28"
os.environ.setdefault("TRIPLE2_CACHE", SCR + "/cache_small")
sys.path.insert(0, str(HERE.parent / "code_round25"))
import entry25 as G
import report25 as R25

import numpy as np
import pandas as pd

import shapes28 as S

OUT = HERE.parent / "round28"
MINLEN, MAXLEN = G.MINBARS, 136      # 6本(25回目の C2 と同じ) 〜136本(16回目の上限を流用。AIの仮定)
ALT = {"": {}, "max500": dict(maxlen=500), "pts3": dict(npts=3)}


def key_of(Ld, D, side, p, e5):
    """同じ押し = 同じ向き・同じ波の脚・同じ波の端の時刻(1時間単位。S1 と S6 をそろえる)。"""
    return (side, int(p), str(pd.Timestamp(D.times[e5]).floor("1h")))


def build(P, bars, T, name, maxlen=MAXLEN, npts=S.NPTS):
    Ld = G.Ladder(P, bars, name)
    rows, stages = [], {}
    for s in (1, -1):
        side = "long" if s > 0 else "short"
        D, recs = Ld.D[s], Ld.recs[s]
        h, l, c, a = (np.asarray(x, float) for x in (D.h, D.l, D.c, D.a))
        sh, sl = S.pivots(h, l)
        done, waiting = set(), {}

        def bump(k, v):
            stages[k] = max(stages.get(k, 0), v)

        for t in sorted(recs):
            r = recs[t]
            j, p, i0, e5, L, ret, start, end, share = r
            if ret > G.HI or ret < G.LO:
                continue
            if D.wopen[t] >= 0 and D.tend[t] - D.times[D.wopen[t]] <= G.W.R3_WAIT:
                continue
            mk = Ld.marks(s, t, r)
            if mk["adj_new"] or mk["span_hole"] or mk["wbars"] < G.MINBARS or mk["one_share"] > R25.BASE["f3"] + 1e-9:
                continue
            k = key_of(Ld, D, side, p, e5)
            bump(k, 0)
            if not T.at(D.tend[t], side)[R25.BASE["t1"]]:
                continue
            bump(k, 1)
            pk = (p, e5)
            if pk in done:
                continue
            stage, hit = S.detect(h, l, c, a, sh, sl, t, e5, end - start, MINLEN, maxlen, npts=npts)
            bump(k, stage)
            # T2 待つ: 抜けた足の時の線の値(level)より上で閉じ続けている間だけ、15分足の向き直りを待つ。
            # 一度でも内側へ戻ったら取り消し(斜めの線を先へ伸ばし続けると、古い抜けで入ってしまうため。AIの仮定)
            line_at = lambda w, i: h[w["s"]] + (h[w["b"]] - h[w["s"]]) / (w["b"] - w["s"]) * (i - w["s"])
            alive = lambda w: bool((c[w["break_bar"]:t + 1] > w["level"]).all())
            w = waiting.get((pk, L))
            if w and not alive(w):
                w = None
                del waiting[pk, L]
            if hit and not w:
                w = waiting[pk, L] = dict(hit, break_bar=t, level=float(line_at(hit, t)))
            cand = w if w and Ld.turn(s, t, L) else None
            if not cand:
                continue
            s_, b_ = cand["s"], cand["b"]
            entry, stop = c[t], l[cand["low_bar"]] - G.B.STOP * a[t]
            rr = (end - entry) / (entry - stop) if entry > stop else -1
            su = (h[b_] - h[s_]) / (b_ - s_)
            sdn = (l[cand["c2"]] - l[cand["c1"]]) / (cand["c2"] - cand["c1"])
            rv = lambda v: round(float(s * v), 3)
            ok = entry > stop and rr >= 2 - 1e-9
            bump(k, 7 if ok else 6)
            rows.append(dict(
                status="ok" if ok else "rr_under_2", side=side, ladder=name, i=t, time=str(pd.Timestamp(D.tend[t])),
                start_p=int(p), j=int(j), start_i=int(i0), end_i=int(e5), low_i=int(L), key_end=k[2], **{x: y for x, y in cand.items() if x != "level"}, level=round(float(s * cand["level"]), 3), entry=rv(entry), stop=rv(stop),
                target=rv(end), stop_pips=round(float((entry - stop) * 100), 1), target_pips=round(float((end - entry) * 100), 1),
                rr=round(float(rr), 3), wave_start=rv(start), wave_end=rv(end), up0=rv(h[s_]), up1=rv(h[s_] + su * (t - s_)),
                lo0=rv(l[cand["c1"]]), lo1=rv(l[cand["c1"]] + sdn * (t - cand["c1"]))))
            if ok:
                done.add(pk)                       # 25回目と同じ: 利確2倍を満たす最初の足
    return pd.DataFrame(rows), stages


def load():
    P = G.F.params()
    bars = G.F.all_bars(P)
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
    for x in bars.values():
        for col in ("o", "h", "l", "c", "atr"):
            x[col] = x[col].astype(float)
    return P, bars, G.Trend(P, bars)


def existing(P, bars, T):
    c = {}
    for n in G.ORDER:
        x = G.Ladder(P, bars, n).cands()
        tr = pd.DataFrame([T.at(t, s) for t, s in zip(x.time, x.side)]).add_prefix("t_")
        c[n] = pd.concat([x.reset_index(drop=True), tr], axis=1)
    d = G.scenes(c, **R25.BASE)
    d.insert(0, "number", range(1, len(d) + 1))
    return d


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    P, bars, T = load()
    ex = existing(P, bars, T)
    old = pd.read_csv(HERE.parent / "round25/scenes_BASE25.csv", encoding="utf-8-sig")
    assert len(ex) == len(old) == 20 and list(ex.time) == list(old.time) and list(ex.side) == list(old.side) and np.allclose(ex.entry, old.entry)
    print("reproduced 25th-round scenes:", len(ex), flush=True)
    ex["key_end"] = [str(pd.Timestamp(bars[G.B.LADDERS[r.ladder][1]].t.iloc[int(r.end_i)]).floor("1h")) for r in ex.itertuples()]
    ex.to_csv(OUT / "small_existing.csv", index=False, encoding="utf-8-sig")
    funnel = []
    for label, kw in ALT.items():
        evs = []
        for name in G.ORDER:
            ev, stages = build(P, bars, T, name, **kw)
            evs.append(ev)
            funnel += [dict(alt=label, ladder=name, side=k[0], start_p=k[1], key_end=k[2], stage=v) for k, v in stages.items()]
        ev = pd.concat(evs)
        ev.to_csv(OUT / f"small_events{'_' + label if label else ''}.csv", index=False, encoding="utf-8-sig")
        ok = ev[ev.status == "ok"]
        print(label or "base", "ok", len(ok), ok["shape"].value_counts().to_dict(), ok.ladder.value_counts().to_dict(), flush=True)
    pd.DataFrame(funnel).to_csv(OUT / "small_funnel.csv", index=False, encoding="utf-8-sig")
