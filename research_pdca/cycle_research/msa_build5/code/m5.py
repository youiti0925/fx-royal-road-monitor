"""5回目: 所有者の答え・資料との突き合わせ。回数だけ。成績は計算しない(決めた足より後は読まない)。
msa_build4/code/core.py は読むだけ。意味(MSA)は所有者未確認。"""
import sys
sys.dont_write_bytecode = True
from bisect import bisect_left
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(OUT.parent / "msa_build4/code"))
import core as C

PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
NOTE = "所有者に確認中(ほかの通貨を見てよいか)"
MONTHS = pd.period_range("2022-01", "2025-06", freq="M").astype(str)
WEEKS, NMON = (pd.Timestamp("2025-07-01") - pd.Timestamp("2022-01-01")).days / 7, 42
K28 = 0.3     # 資料 K28: 抜けは ATR×0.3 以上
NEAR = 0.3    # 戻りで線に触れた幅・線の向こうに戻って失敗(round34 と同じ。AIの仮定)


def load(pair, cut=None):
    """1分足の中値と差(spread)。日付で切る。"""
    assert pair in PAIRS
    out = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(C.ROOT / f"data/ohlc/fxcm_m1/{pair}_m1_{y}.csv.gz")
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        d = d[(d.index >= C.START) & (d.index < C.END)]
        x = pd.DataFrame({k: (d["Bid" + k] + d["Ask" + k]) / 2 for k in ("Open", "High", "Low", "Close")})
        x["spread"] = d["AskClose"] - d["BidClose"]
        out.append(x)
    m = pd.concat(out).sort_index()
    m = m[~m.index.duplicated()]
    if cut is not None:
        m = m[m.index < cut]
    assert m.index.min() >= pd.Timestamp("2022-01-01") and m.index.max() < pd.Timestamp("2025-07-01")
    return m


def pivots(h, l, k):
    """big_wave/code/common.py pivot_flags の写し。"""
    n = len(h)
    hi, lo = np.ones(n, bool), np.ones(n, bool)
    hi[:k] = lo[:k] = False
    hi[n - k:] = lo[n - k:] = False
    for j in range(1, k + 1):
        hi[j:] &= h[j:] > h[:-j]
        lo[j:] &= l[j:] < l[:-j]
        hi[:-j] &= h[:-j] >= h[j:]
        lo[:-j] &= l[:-j] <= l[j:]
    return hi, lo


def m166(x, k=5):
    """M166: 押し安値・戻り高値を終値で割るまで同じ向き(左右k本)。code_round36/lib36.py push_states の写し
    (1本が山と谷の両方の時の1分足順の並べ替えは省いた)。戻り値 1 / -1 / 0(まだ無い)。"""
    h, l, c = x.High.to_numpy(), x.Low.to_numpy(), x.Close.to_numpy()
    hi, lo = pivots(h, l, k)
    seq, st, ext = [], 0, -1
    out = np.zeros(len(x), int)
    for i in range(len(x)):
        j = i - k
        if j >= 0:
            for kind, flag, price in (("H", hi, h), ("L", lo, l)):
                if flag[j]:
                    if seq and seq[-1][0] == kind:
                        if price[j] > seq[-1][2] if kind == "H" else price[j] < seq[-1][2]:
                            seq[-1] = (kind, j, price[j])
                    else:
                        seq.append((kind, j, price[j]))
        highs = [p[1] for p in seq[-200:] if p[0] == "H"]
        lows = [p[1] for p in seq[-200:] if p[0] == "L"]
        if st == 0:
            up = highs and c[i] > h[highs[-1]]
            dn = lows and c[i] < l[lows[-1]]
            if up or dn:
                st, ext = (1 if up else -1), i
        elif st == 1:
            if h[i] > h[ext]:
                ext = i
            p = next((v for v in reversed(lows) if v < ext), None)
            if p is not None and c[i] < l[p]:
                st, ext = -1, ext + int(np.argmin(l[ext:i + 1]))
        else:
            if l[i] < l[ext]:
                ext = i
            p = next((v for v in reversed(highs) if v < ext), None)
            if p is not None and c[i] > h[p]:
                st, ext = 1, ext + int(np.argmax(h[ext:i + 1]))
        out[i] = st
    return out


def prepare(raw, pair):
    d = C.prepare(raw[["Open", "High", "Low", "Close"]])
    s = C.shift(raw[["Open", "High", "Low", "Close"]])
    s = s[~s.index.duplicated()]
    d["pip"] = 0.01 if pair.endswith("JPY") else 0.0001
    for name, rule, obj in (("h4", "4h", d["h4"]), ("d1", "1D", None), ("w1", "W-FRI", None)):
        x = obj.x if obj is not None else C.bars(s, "1D")
        if name == "w1":
            x = x.groupby(x.index - pd.to_timedelta(x.index.dayofweek, unit="D")).agg(
                {"Open": "first", "High": "max", "Low": "min", "Close": "last"})
            end = (x.index + pd.Timedelta("5D")).to_numpy()
        else:
            end = (x.index + pd.Timedelta(rule)).to_numpy()
        d["m_" + name] = (m166(x), end)
    sp = C.shift(raw[["spread"]])
    d["spread"] = sp[~sp.index.duplicated()].spread.resample("5min").last().reindex(d["x"].index).to_numpy()
    return d


def find(d, k28=False, retest=False, **prm):
    """k28: 抜けは ATR×0.3 以上 + 次の足が続く(その足が決めた足)。retest: 抜けた線へ戻って返した足(別記録)。"""
    N5, LOW_K, PEAK_K = prm.get("N5", C.N5), prm.get("LOW_K", C.LOW_K), prm.get("PEAK_K", C.PEAK_K)
    PUSH_MIN, FIRST_ONLY = prm.get("PUSH_MIN", N5), prm.get("FIRST_ONLY", True)
    MARG, NEXT = prm.get("MARG", True), prm.get("NEXT", True)   # K28 の 2 つの部分
    x, ends, h1, h4, sw, pip = d["x"], d["ends"], d["h1"], d["h4"], d["sw"], d["pip"]
    O, H, L, Cl, A = (x[k].to_numpy() for k in ("Open", "High", "Low", "Close", "atr"))
    p1, p4, pw = h1.at(ends), h4.at(ends), sw.at(ends)
    pd_ = np.searchsorted(d["d_end"], ends, side="right") - 1
    at = {k: (d["m_" + k][0], np.searchsorted(d["m_" + k][1], ends, side="right") - 1) for k in ("h4", "d1", "w1")}
    c1 = h1.x.Close.to_numpy()
    w1h, w1l = sw.x.High.to_numpy(), sw.x.Low.to_numpy()
    wc = sw.x.Close.to_numpy()
    rows = []
    for side, op, hi, lo, cl in ((1, O, H, L, Cl), (-1, -O, -L, -H, -Cl)):
        top_flag, low_flag, peak_flag = C.flags(hi, N5), C.flags(-lo, LOW_K), C.flags(hi, PEAK_K)
        peaks = np.flatnonzero(peak_flag)
        margin = K28 * np.nan_to_num(A) if ((k28 and MARG) or retest) else np.zeros(len(A))
        top = c = None
        done = set()

        def make(i, m, level, etype, brk):
            """決めた足 i の行。"""
            if p1[i] < 0 or p4[i] < 0 or pw[i] < 0 or pd_[i] < 0 or not np.isfinite(A[i]) or not np.isfinite(d["d_atr"][pd_[i]]):
                return
            j = p1[i] - C.PROG_DAYS * 24
            prog = bool(j >= 0 and side * (c1[p1[i]] - c1[j]) >= prm.get("PROG_K", C.PROG_K) * d["d_atr"][pd_[i]])
            hs, ls = sw.state[pw[i]]
            last = ls if side == 1 else hs
            if not last:
                return
            q = last[-1]
            swing = w1l[q] if side == 1 else w1h[q]
            after = side * wc[q + 1:pw[i] + 1]
            entry, stop, target = cl[i], lo[c] - C.STOP_ATR * A[i], hi[top]
            sd, td = (entry - stop) / pip, (target - entry) / pip
            if not sd > 0:
                return
            a0 = max(top - 287, 0)
            start = a0 + int(np.argmin(lo[a0:top + 1]))
            pace = ((target - entry) / ((target - lo[start]) / ((top - start) * 5 / 1440))) if top > start and target > lo[start] else np.nan
            h4m, i4 = at["h4"]
            dm, iD = at["d1"]
            wm, iW = at["w1"]
            r = dict(top_i=top, low_i=c, peak_i=m, brk_i=brk, etype=etype, entry=side * entry, stop=side * stop,
                     target=side * target, level=side * level, sd=sd, td=td,
                     h4_old=bool(h4.dir[p4[i]] != -side), h1_dow=bool(h1.dir[p1[i]] == side),
                     h4_m166=bool(i4[i] >= 0 and h4m[i4[i]] == side),
                     d_ok=bool(iD[i] < 0 or dm[iD[i]] != -side), w_ok=bool(iW[i] < 0 or wm[iW[i]] != -side),
                     prog=prog, swing_wick=bool(lo[c] >= side * swing), swing_close=bool((after >= side * swing).all()),
                     ext=bool(hi[top] >= hi[max(i - prm.get("EXT_N", C.EXT_N) + 1, 0):i + 1].max()),
                     spread_pct=float(d["spread"][i] / pip / sd * 100), pace_days=float(pace))
            rows.append(C.common(r, x, ends, i, side, side * lo[c]))

        for i in range(len(hi)):
            k = i - N5
            if k >= 0 and top_flag[k]:
                t2 = k + int(np.argmax(hi[k:i + 1]))
                if top is None or t2 != top:
                    top = t2
                    c = top + 1 + int(np.argmin(lo[top + 1:i + 1])) if top < i else None
            if top is None:
                continue
            if hi[i] > hi[top]:
                top, c = i, None
                continue
            if i == top:
                continue
            if c is None or lo[i] < lo[c]:
                c = i
            if c - top < PUSH_MIN or i < c + LOW_K or (top, c) in done:
                continue
            if not low_flag[c]:
                continue
            q = bisect_left(peaks, c) - 1
            if q < 0 or peaks[q] <= top or peaks[q] + PEAK_K > i:
                continue
            m = int(peaks[q])
            level = hi[m]
            if not cl[i] > level + margin[i] or (FIRST_ONLY and (cl[c + LOW_K:i] > level + margin[c + LOW_K:i]).any()):
                continue
            if FIRST_ONLY:
                done.add((top, c))
            made = len(rows)
            if not ((k28 and NEXT) or retest):
                make(i, m, level, "抜け", i)
            elif not retest:                                   # K28: 次の足が同じ向きの色で、抜けた足の終値より先
                n = i + 1
                if (n < len(hi) and cl[n] > cl[i] and cl[n] > op[n] and hi[n] <= hi[top]
                        and lo[n] > lo[c] - C.STOP_ATR * A[n]):
                    make(n, m, level, "抜け次足", i)
            else:                                              # 戻り(別記録)
                touched = False
                for u in range(i + 1, len(hi)):
                    if hi[u] > hi[top] or lo[u] < lo[c] or cl[u] < level - NEAR * A[u]:
                        break
                    touched = touched or lo[u] <= level + NEAR * A[u]
                    if touched and cl[u] > level and cl[u] > op[u] and cl[u] > cl[u - 1]:
                        make(u, m, level, "戻り", i)
                        break
            if not FIRST_ONLY and len(rows) > made:
                done.add((top, c))
    return sorted(rows, key=lambda r: (r["time"], -r["side"]))


# ---- 条件 ----  cfg: 使う決まりの名前の集合
BASE = ("ext", "h4_old", "prog", "swing_wick", "stop10", "rr2", "per_top", "gap")


def select(rows, on):
    out, seen, last = [], set(), {}
    for r in rows:
        e_ok = True
        for k in on:
            if k in ("per_top", "gap", "k28"):
                continue
            ok = r["sd"] >= C.MIN_STOP if k == "stop10" else (r["td"] > 0 and r["td"] / r["sd"] >= C.RATIO) if k == "rr2" else r[k]
            if not ok:
                e_ok = False
                break
        if not e_ok or r["td"] <= 0 and "rr2" in on:
            continue
        s = r["side"]
        if "per_top" in on and (s, r["top_i"]) in seen:
            continue
        if "gap" in on and s in last and r["time"] - last[s] < C.GAP:
            continue
        seen.add((s, r["top_i"]))
        last[s] = r["time"]
        out.append(r)
    return out


def version(d, on, retest=False, cache=None, **prm):
    key = ("k28" in on, retest, tuple(sorted(prm.items())))
    cache = {} if cache is None else cache
    if key not in cache:
        cache[key] = find(d, k28="k28" in on and not retest, retest=retest, **prm)
    return select(cache[key], on)


def utc(r):
    return C.to_utc(r["time"]).tz_convert("UTC").tz_localize(None)


def opps(items, hours):
    """items: (side, time, 出所)。同じ向きで hours 以内はつなぐ。戻り値 [(side, 最初, 最後, 出所の集合)]。"""
    out, open_ = [], {}
    for s, t, src in sorted(items, key=lambda v: v[1]):
        g = open_.get(s)
        if g is not None and t - g[2] <= pd.Timedelta(hours=hours):
            g[2] = t
            g[3].add(src)
        else:
            open_[s] = g = [s, t, t, {src}]
            out.append(g)
    return out


def items(rows, src):
    return [(r["side"], utc(r), src) for r in rows]


def stats(name, rows):
    n = len(rows)
    med = lambda k: round(float(np.nanmedian([r[k] for r in rows])), 2) if n else None
    o4, o1 = opps(items(rows, "m"), 4), opps(items(rows, "m"), 1)
    have = {t.strftime("%Y-%m") for _, t, _, _ in o4}
    return dict(version=name, scenes=n, opp4h=len(o4), opp1h=len(o1), opp4h_per_month=round(len(o4) / NMON, 2),
                opp4h_per_week=round(len(o4) / WEEKS, 3), opp1h_per_month=round(len(o1) / NMON, 2),
                opp1h_per_week=round(len(o1) / WEEKS, 3), months_zero=len([m for m in MONTHS if m not in have]),
                buy=sum(r["side"] == 1 for r in rows), sell=sum(r["side"] == -1 for r in rows), stop_pips_med=med("sd"),
                target_pips_med=med("td"), spread_pct_of_stop_med=med("spread_pct"), days_to_target_guide_med=med("pace_days"))
