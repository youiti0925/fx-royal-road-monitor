"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。列の作りは AI の仮の決め方(dride102)。
dride99・100・101 の A_result=入る の場面に、流れの向き・端で戻った回数などの列を足す。
入る時刻 A_entry_utc より前に閉じた Bid の足だけで測る。勝ち負け・pips の結果は読まない、作らない。
  python -B research_pdca/v9_maride/code/dride102_cols.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

H, M, EPS, PIP = sc.H, sc.M, sc.EPS, sc.PIP
SRC = ("dride99", "dride100", "dride101")
USE = ["name", "side", "touch_utc", "A_result", "band_lo", "band_hi", "A_entry_utc", "A_entry"]  # 結果の列は読まない


def rows():
    out = []
    for src in SRC:
        t = pd.read_csv(sc.TAB / f"{src}_entries.csv", comment="#", usecols=USE, parse_dates=["touch_utc", "A_entry_utc"])
        out.append(t[t.A_result == "入る"].assign(src=src))
    return pd.concat(out, ignore_index=True)


def measure(one, q):
    """one は Bid の 1 分足。E より前に閉じた足だけを使う。"""
    E, T = q.A_entry_utc, q.touch_utc
    past = one[(one.index >= E - 45 * 24 * H) & (one.index < E)]
    h = past.resample("60min").agg(sc.AGG).dropna()
    h = h[h.index + H <= E].iloc[-96:]  # 閉じた 1 時間足 96 本(週末は数えない)
    assert len(h) == 96
    sg = 1 if q.side == "買い" else -1
    near, far = (q.band_hi, q.band_lo) if sg > 0 else (q.band_lo, q.band_hi)
    hi, lo, cl = h.High.to_numpy(), h.Low.to_numpy(), h.Close.to_numpy()
    r = dict(name=q["name"], src=q.src, side=q.side)

    def rejects(n):
        x = lo if sg > 0 else hi
        c = 0
        for i in range(len(h) - n, len(h)):
            if abs(x[i] - near) <= 5 * PIP + EPS and any(sg * (cl[j] - near) >= 10 * PIP - EPS for j in (i, i + 1) if j < len(h)):
                c += 1
        return c

    r["edge_rejects_4d"], r["edge_rejects_1d"] = rejects(96), rejects(24)

    state, same, against, last = 0, 0, 0, None
    for i, c in enumerate(cl):
        now = 1 if c > q.band_hi + EPS else -1 if c < q.band_lo - EPS else 0
        if now == 0:
            continue
        if state and now != state:
            if now == sg:  # 売りなら上から下へ(now=-1)、買いなら下から上へ
                same, last = same + 1, i
            else:
                against += 1
        state = now
    r["crossed_4d"], r["crossed_against_4d"] = same, against
    r["break_move_pips"] = r["hours_since_break"] = r["touches_since_break"] = ""
    if last is not None:
        ext = hi[last:].max() - far if sg > 0 else far - lo[last:].min()
        r["break_move_pips"] = round(ext / PIP, 1)
        r["hours_since_break"] = round((E - (h.index[last] + H)) / H, 2)
        after = h.iloc[last + 1:]
        after = after[after.index + H <= T]  # 今回触れた足より前の足だけ
        x = after.Low <= near + EPS if sg > 0 else after.High >= near - EPS
        r["touches_since_break"] = int(x.sum())

    tops = [hi[i] for i in range(3, len(h) - 3) if hi[i] > max(hi[i - 3:i].max(), hi[i + 1:i + 4].max()) + EPS]
    bots = [lo[i] for i in range(3, len(h) - 3) if lo[i] < min(lo[i - 3:i].min(), lo[i + 1:i + 4].min()) - EPS]
    d = "横"
    if len(tops) >= 2 and len(bots) >= 2:
        if tops[-1] < tops[-2] - EPS and bots[-1] < bots[-2] - EPS:
            d = "下"
        elif tops[-1] > tops[-2] + EPS and bots[-1] > bots[-2] + EPS:
            d = "上"
    r["h1_swing_dir"] = d
    r["swing_with"] = "△" if d == "横" else "○" if (d == "上") == (sg > 0) else "×"
    r["pos_in_range_4d"] = round((q.A_entry - lo.min()) / (hi.max() - lo.min()), 3)
    f = past[past.index >= E - 5 * 24 * H].resample("5min").agg(sc.AGG).dropna()
    f = f[f.index + 5 * M <= E].iloc[-3:]
    r["last5m_bar_pips"] = round((f.Close - f.Open).abs().max() / PIP, 1)
    return r


def main():
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    one = sc.side_px(m1, "BUY")  # Bid
    q = rows()
    res = [measure(one, x) for _, x in q.iterrows()]
    for (_, x), r in zip(q.iterrows(), res):  # 入る時刻より後を切っても同じ値
        assert measure(one[one.index < x.A_entry_utc], x) == r, ("cut", r["name"])
    t = pd.DataFrame(res)
    with open(sc.TAB / "dride102_cols.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. dride102 measured columns (Bid, bars closed before A_entry_utc only). No win/loss or pips-result columns.\n")
        t.to_csv(fh, index=False)
    print("rows", len(t), t.src.value_counts(sort=False).to_dict(), "| cut same", len(t))
    print("empty", {c: int((t[c].astype(str) == "").sum()) for c in t.columns if (t[c].astype(str) == "").any()})
    for c in t.columns[3:]:
        s = pd.to_numeric(t[c], errors="coerce")
        if s.notna().any():
            print(c, "min", s.min(), "median", round(s.median(), 3), "max", s.max(), "zero", int((s == 0).sum()))
        else:
            print(c, t[c].value_counts().to_dict())
    print("pos outside 0-1:", int(((t.pos_in_range_4d < 0) | (t.pos_in_range_4d > 1)).sum()))


if __name__ == "__main__":
    main()
