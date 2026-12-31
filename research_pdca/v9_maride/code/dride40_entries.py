"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride35 と同じ場面・向き・探す時間・利確(g1)で、合図の後の押し(戻り)を待ってから入る表。1 回の合図 1 行。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride40_entries.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from dride33_horizon import END  # noqa: E402
from dride35_entries import EPS, FIVE, M, TAB, sides  # noqa: E402

PIP = .01
CHECK = (30, 60, 120, 240, 480)
NOTE = ("# experiment only / not traded / AI-assumed (観測専用). Scenes, side, search window, target g1, FXCM 1m data <2024-02-01, "
        "BUY Bid / SELL Ask and clock-aligned 5m bars as dride35. Described for BUY (SELL mirrored). Signal S = first 5m bar "
        "closing above L = highest high of the previous 12 bars; no entry at S; signal_utc = S bar end. H = highest high from S "
        "up to the bar before the swing low. Swing low P = bar after S whose low is the lowest of itself, 2 bars before and 2 after "
        "(confirmed at the 2nd bar after), with high<=H and H-P>=3.0 pips; the first such swing is kept until broken. Entry = close "
        "of the first bar after confirmation closing above the highest high of [swing bar .. confirmation bar]; a bar with low<P "
        "before that voids the swing and a new one is searched (H keeps running). A 5m close below the dride35 stop (lowest low of "
        "12 bars + S - 1 pip) before entry = void_before_entry. S and entry bars must lie in the dride35 search window; window ends "
        "first = no_entry. g1 touched from late_utc before the entry/void/window end = target_before. Max 2 attempts: the 2nd only "
        "after a base stop or void_before_entry of the 1st (signal bar starting after it). attempt=0: no signal. entry_utc = 5m bar "
        "end; stop = P - 1.0 pip; rr = target_pips/stop_pips (all rows kept). H_at_entry = H - L in pips; pull_depth = H - P; "
        "pull_low_vs_L = P - L; pull_utc = start of the swing-low 5m bar; chase = entry - L. Walk 1m from entry_utc to <time_utc+10d, "
        "stop first then target, fill at level; life_end = last close. Path columns as dride37 (bars opening before entry+T; "
        "alive_T: out_utc>=entry+T). be_*: after a 1m bar reaches +1R the stop is the entry price from the next 1m bar (be_stop). "
        "trail_*: 5m swing lows (same 2/2 definition) whose confirmation bar starts >=entry_utc move the stop to swing low - 1 pip, "
        "only upward, from the confirmation bar end (trail_stop). Pips in trade direction, no costs. UTC.")


def walk(T, hi, lo, cl, stop, tgt):
    """向きをそろえた値(買いの形)。stop は 1 分足ごとの配列。-> (位置, 理由, 値段)"""
    hs = lo <= stop + EPS
    ht = hi >= tgt - EPS
    hit = np.flatnonzero(hs | ht)
    if len(hit):
        j = hit[0]
        return (j, "stop", stop[j]) if hs[j] else (j, "target", tgt)
    return len(T) - 1, "life_end", cl[-1]


def mirrored(f, sg, pre=""):
    """-> (高い側, 安い側, 終値)。売りは符号を返して買いと同じ形にする。"""
    h, l, c = (f[pre + k].to_numpy() for k in ("High", "Low", "Close"))
    return (h, l, c) if sg > 0 else (-l, -h, -c)


def is_swing(lo, k):
    return k >= 2 and k + 2 < len(lo) and lo[k] <= lo[k - 2:k + 3].min() + EPS


def find_entry(f, up, dn, cl, i, stop0, inside):
    """合図の足 i の後。-> (結果, 足の位置 j, 押しの足 k, H)"""
    k = H = trig = None
    j = i
    for j in range(i + 1, len(f)):
        if not inside(f.index[j]):
            break
        if cl[j] < stop0 - EPS:
            return "void_before_entry", j, None, None
        if k is not None:
            if dn[j] < dn[k] - EPS:
                k = None
            elif cl[j] > trig + EPS:
                return "entry", j, k, H
        c = j - 2  # この足で山谷が決まる
        if k is None and c > i and is_swing(dn[:j + 1], c):
            h = up[i:c].max()
            if up[c] <= h + EPS and h - dn[c] >= 3 * PIP - EPS:
                k, H, trig = c, h, up[c:j + 1].max()
    return "no_entry", None, None, None


def outcome(m1, f, sg, s, entry_t, entry, stop, tgt, life):
    """entry/stop/tgt は向きをそろえた値(売りは負)。"""
    a, z = m1.index.searchsorted(entry_t), m1.index.searchsorted(life)
    b = m1.iloc[a:z]
    assert len(b), entry_t
    T = b.index
    hi, lo, cl = mirrored(b, sg, s)
    R = entry - stop
    flat = np.full(len(b), stop)
    j, reason, price = walk(T, hi, lo, cl, flat, tgt)
    r = dict(out_utc=T[j], out_price=round(sg * price, 5), reason=reason)
    fav = (hi[:j + 1] - entry) / PIP
    adv = (lo[:j + 1] - entry) / PIP
    if reason == "stop":
        fav[-1], adv[-1] = 0.0, -R / PIP
    elif reason == "target":
        fav[-1] = (tgt - entry) / PIP
    best = np.maximum.accumulate(np.maximum(fav, 0))
    worst = np.minimum.accumulate(np.minimum(adv, 0))
    for n in (1, 2):
        hit = np.flatnonzero(fav >= n * R / PIP - 1e-6)
        r[f"t_first_{n}R_min"] = int((T[hit[0]] + M - entry_t) / M) if len(hit) else None
    for t in CHECK:
        cp = entry_t + t * M
        alive = int(T[j] >= cp)
        n = min(T.searchsorted(cp), j + 1)
        r[f"alive_{t}"] = alive
        r[f"pl_{t}"] = round(float((cl[n - 1] - entry) / PIP), 2) if alive and n else None
        r[f"mfe_{t}"] = round(float(best[n - 1]), 2) if n else None
        r[f"mae_{t}"] = round(float(worst[n - 1]), 2) if n else None

    # (a) +1R の後は建値
    be = flat.copy()
    one = np.flatnonzero(hi >= entry + R - EPS)
    if len(one):
        be[one[0] + 1:] = entry
    # (b) 入った後に決まった 5 分の山谷へ寄せる
    tr = flat.copy()
    _, dn5, _ = mirrored(f, sg)
    for c5 in range(f.index.searchsorted(entry_t), f.index.searchsorted(life)):
        k = c5 - 2
        if is_swing(dn5[:c5 + 1], k):
            at = T.searchsorted(f.index[c5] + FIVE)
            tr[at:] = np.maximum(tr[at:], dn5[k] - PIP)
    for tag, arr in (("be", be), ("trail", tr)):
        jj, why, px = walk(T, hi, lo, cl, arr, tgt)
        if why == "stop" and arr[jj] > stop + EPS:
            why = tag + "_stop"
        r.update({f"{tag}_out_utc": T[jj], f"{tag}_out_price": round(sg * px, 5), f"{tag}_reason": why})
    return r


def scene(q, m1, five):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    fav = s + ("High" if sg > 0 else "Low")
    life = q.time_utc + pd.Timedelta("10D")
    last_end = q.late_utc + pd.Timedelta("24h")
    f = five[s]
    up, dn, cl = mirrored(f, sg)
    top = f["top"].to_numpy() if sg > 0 else -f["bot"].to_numpy()
    inside = lambda t: t + FIVE <= last_end and t + FIVE < life
    base = dict(row=q.row, N=q.N, side=q.side, late_utc=q.late_utc, late_price=q.late_price, target=q.g1)

    def touched(until):
        b = m1[(m1.index >= q.late_utc) & (m1.index < until)][fav]
        return bool((sg * (b - q.g1) >= -EPS).any())

    rows, start = [], q.late_utc
    a0, z = f.index.searchsorted(q.late_utc), len(f)
    for attempt in (1, 2):
        i = next((n for n in range(max(a0, f.index.searchsorted(start)), z)
                  if not inside(f.index[n]) or cl[n] > top[n] + EPS), None)
        if i is None or not inside(f.index[i]):
            break
        L = top[i]
        stop0 = dn[i - 12:i + 1].min() - PIP
        sig_t = f.index[i] + FIVE
        kind, j, k, H = find_entry(f, up, dn, cl, i, stop0, inside)
        until = f.index[j] + FIVE if j is not None else min(last_end, life, END)
        row = dict(base, attempt=attempt, signal_utc=sig_t, L=round(sg * L, 5))
        if touched(until):
            rows.append(dict(row, reason="target_before"))
            break
        if kind != "entry":
            rows.append(dict(row, reason=kind))
            if kind == "void_before_entry":
                start = f.index[j] + FIVE
                continue
            break
        entry_t, entry, P = until, cl[j], dn[k]
        stop, tgt = P - PIP, sg * q.g1
        stop_pips, target_pips = (entry - stop) / PIP, (tgt - entry) / PIP
        row.update(H_at_entry=round((H - L) / PIP, 1), pull_depth_pips=round((H - P) / PIP, 1),
                   pull_low_vs_L_pips=round((P - L) / PIP, 1) + 0.0, pull_utc=f.index[k],
                   minutes_signal_to_entry=int((entry_t - sig_t) / M), entry_utc=entry_t,
                   entry_price=round(sg * entry, 5), stop_price=round(sg * stop, 5), stop_pips=round(stop_pips, 1),
                   target_pips=round(target_pips, 1), rr=round(target_pips / stop_pips, 2),
                   chase_pips=round((entry - L) / PIP, 1) + 0.0)
        row.update(outcome(m1, f, sg, s, entry_t, entry, stop, tgt, life))
        rows.append(row)
        if row["reason"] != "stop":
            break
        start = row["out_utc"] + M
    if not rows:
        until = min(last_end, life, END)
        rows.append(dict(base, attempt=0, reason="target_before" if touched(until) else "no_signal"))
    return rows


def main():
    t = pd.read_csv(TAB / "dride29_stops.csv", comment="#", parse_dates=["time_utc", "late_utc"])
    m1, five = sides()
    assert m1.index.max() < END
    d = pd.DataFrame([r for q in t.itertuples(index=False) for r in scene(q, m1, five)])
    cols = ("row,N,side,attempt,late_utc,late_price,signal_utc,L,H_at_entry,pull_depth_pips,pull_low_vs_L_pips,pull_utc,"
            "minutes_signal_to_entry,entry_utc,entry_price,stop_price,stop_pips,target,target_pips,rr,chase_pips,"
            "out_utc,out_price,reason,t_first_1R_min,t_first_2R_min").split(",")
    cols += [f"{k}_{n}" for n in CHECK for k in ("alive", "pl", "mfe", "mae")]
    cols += [f"{v}_{k}" for v in ("be", "trail") for k in ("out_utc", "out_price", "reason")]
    d = d[cols].copy()
    for c in ["minutes_signal_to_entry", "t_first_1R_min", "t_first_2R_min"] + [f"alive_{n}" for n in CHECK]:
        d[c] = d[c].astype("Int64")
    with open(TAB / "dride40_entries.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        d.to_csv(fh, index=False)
    print("scenes", len(t), "lines", len(d))


if __name__ == "__main__":
    main()
