"""実験。作り物の値動き(本物ではない)。手順CR の点検と見本の絵に使う12回分。種は固定。"""
import numpy as np
import pandas as pd

START = pd.Timestamp("2030-03-04 00:00")          # 作り物と分かる先の日付(月曜)
ENTRY = pd.Timestamp("2030-03-05 12:00")
LINE, SPREAD = 150.000, 0.008


def _walk(points, first, seed, noise=0.0008):
    """points=[(何分かけて, 値)] を1分足にする。"""
    R = np.random.RandomState(seed); rows = []; p = first
    for n, to in points:
        for k in range(1, n + 1):
            c = p if k == 0 else None
            c = p + (to - p) / (n - k + 1) + (R.uniform(-noise, noise) if k < n else 0.0)
            rows.append((p, max(p, c) + .0015, min(p, c) - .0015, c)); p = c
    return rows


def _before(seed):
    """入る前:線の下で行き来 → 上げて抜ける → 線まで戻る → 返して入る。合計 2160 分。"""
    pts = []
    for _ in range(11): pts += [(90, 149.955), (90, 149.905)]          # 1980分
    pts += [(45, 149.900), (45, 149.940), (20, 149.920),               # 110 → 2090
            (25, 150.055), (20, 150.002),                              # 抜けて、線まで戻る 2135
            (7, 150.024), (5, 150.012), (13, 150.032)]                 # 返して、小さい山を越える 2160
    return _walk(pts, 149.93, seed)


AFTER = {   # 入った後の道(Bid)。入る値段は Ask = 150.040、損切り 149.975、利確 150.200
    "win": [(12, 150.075), (6, 150.055), (20, 150.130), (8, 150.110), (20, 150.215), (120, 150.230)],
    "quick": [(8, 149.950), (60, 149.930), (100, 149.920)],
    "up_back": [(15, 150.110), (10, 150.080), (10, 150.120), (10, 150.065), (10, 150.085), (25, 149.960), (150, 149.950)],
    "then_target": [(24, 149.960), (9, 150.230), (100, 150.220)],
    "gap": [(10, 150.045), ("gap", 149.940), (60, 149.930), (100, 149.930)],
    "hole_post": [(12, 150.075), (6, 150.055), (20, 150.130), (8, 150.110), (20, 150.215), (120, 150.230)],
    "hole_pre": [(12, 150.075), (6, 150.055), (20, 150.130), (8, 150.110), (20, 150.215), (120, 150.230)],
    "open": [(60, 150.050), (60, 150.020), (60, 150.060), (60, 150.040)],
    "sell_up_back": None,
    "both": [(15, 150.110), (10, 150.080), (10, 150.120), (25, 149.965), (30, 150.230), (100, 150.220)],
    "no_value": [(8, 149.950), (60, 149.930), (100, 149.920)],
    "back_entry": [(14, 149.965), (7, 150.060), (150, 150.050)],
}
# 絵と名前から結果が分からないように、番号は並べ替えてある
IDS = dict(win="S07", quick="S02", up_back="S11", then_target="S04", gap="S09", hole_post="S01", hole_pre="S06",
           open="S12", sell_up_back="S05", both="S08", no_value="S03", back_entry="S10")


def exit_of(side, m, entry_t, stop, target):
    """作り物の出口。買いは Bid、売りは Ask。同じ足で両方なら損切り。窓は始値(利確は線の値段)。"""
    sg = 1 if side == "買い" else -1; p = "Bid" if sg > 0 else "Ask"
    for r in m[m.t >= entry_t].itertuples():
        o, hi, lo = getattr(r, p + "Open"), getattr(r, p + ("High" if sg > 0 else "Low")), getattr(r, p + ("Low" if sg > 0 else "High"))
        if sg * (lo - stop) <= 1e-9: return r.t, (min(stop, o) if sg > 0 else max(stop, o)), "損切り"
        if sg * (hi - target) >= -1e-9: return r.t, target, "利確"
    return None, None, None


def case(name, spread=SPREAD):
    """-> (trade, 1分足)"""
    key = "up_back" if name == "sell_up_back" else name
    seed = 100 + sorted(AFTER).index(key)
    rows = _before(7)
    p = rows[-1][3]
    pts = []
    for n, to in AFTER[key]:
        if n == "gap":
            rows += _walk(pts, p, seed); pts = []; rows.append((to, to + .002, to - .002, to)); p = to; continue
        pts.append((n, to))
    rows += _walk(pts, rows[-1][3], seed + 1)
    B = np.array(rows); t = pd.date_range(START, periods=len(B), freq="min")
    m = pd.DataFrame(B, columns=["BidOpen", "BidHigh", "BidLow", "BidClose"])
    for k in ("Open", "High", "Low", "Close"): m["Ask" + k] = m["Bid" + k] + spread
    m.insert(0, "t", t)
    assert t[2160] == ENTRY
    side = "買い"; line, stop = LINE, 149.975; target = 150.082 if name == "no_value" else 150.200
    if name == "sell_up_back":                                    # 上下を返す(300 を軸に。Bid と Ask は入れ替わる)
        side = "売り"; n = m.copy()
        for a, b in (("Open", "Open"), ("High", "Low"), ("Low", "High"), ("Close", "Close")):
            n["Bid" + a] = 300 - m["Ask" + b]; n["Ask" + a] = 300 - m["Bid" + b]
        m = n; line, stop, target = 300 - line - spread, 300 - stop, 300 - target      # 線は Bid の足、損切り・利確は出る側の値段
    if name == "hole_post": m = m[~m.t.between(ENTRY + pd.Timedelta("20min"), ENTRY + pd.Timedelta("24min"))]
    if name == "hole_pre": m = m[~m.t.between(ENTRY - pd.Timedelta("9min"), ENTRY - pd.Timedelta("7min"))]
    m = m.reset_index(drop=True)
    entry = float(m.loc[m.t == ENTRY, "AskOpen" if side == "買い" else "BidOpen"].iat[0])
    xt, xp, why = exit_of(side, m, ENTRY, stop, target)
    trade = dict(id=IDS[name], side=side, entry_t=ENTRY, entry_px=round(entry, 3), stop=round(stop, 3), target=round(target, 3),
                 exit_t=xt, exit_px=None if xp is None else round(float(xp), 3), exit_reason=why, line=dict(px=round(line, 3)),
                 brk_t=ENTRY - pd.Timedelta("35min"), items={"K56": "×"} if name == "no_value" else {})
    return trade, m
