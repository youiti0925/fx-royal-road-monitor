"""実験。作り物の値動き(本物ではない)。手順CR の点検と見本の絵に使う12回分。種は固定。"""
import numpy as np
import pandas as pd

START = pd.Timestamp("2030-03-04 00:00")          # 作り物と分かる先の日付(月曜)
ENTRY = pd.Timestamp("2030-03-05 12:00")
LINE, SPREAD = 150.000, 0.008


def _walk(points, first, seed, noise=0.004):
    """points=[(何分かけて, 値)] を1分足にする。区切りの値はちょうど通る。揺れは種で固定。"""
    R = np.random.RandomState(seed); rows = []; p = first; base = first
    for n, to in points:
        for k in range(1, n + 1):
            base = base + (to - base) / (n - k + 1)
            c = base + (R.uniform(-noise, noise) if k < n else 0.0)
            rows.append((p, max(p, c) + R.uniform(.0003, .0025), min(p, c) - R.uniform(.0003, .0025), c)); p = c
        base = to
    return rows


END = [(25, 150.055), (20, 150.002), (7, 150.024), (5, 150.012), (13, 150.032)]      # 抜けて、線まで戻り、返して入る(70分)
BEFORE = [  # 入る前の形。どれも合計 2160 分
    [(90, 149.955), (90, 149.905)] * 11 + [(45, 149.900), (45, 149.940), (20, 149.920)],                          # 線の下で行き来
    [(220, 149.990), (220, 149.850), (220, 149.975), (220, 149.885), (220, 149.962), (220, 149.905),
     (220, 149.952), (220, 149.922), (220, 149.948), (110, 149.930)],                                              # 幅が狭くなる
    [(1200, 149.820), (300, 149.900), (200, 149.875), (200, 149.950), (100, 149.935), (90, 149.975)],              # ゆっくり上げて詰まる
    [(900, 149.970), (500, 149.860), (300, 149.945), (300, 149.862), (90, 149.920)],                               # 二つの底
]


def _before(shape):
    return _walk(BEFORE[shape] + END, 149.93, 7 + shape)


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
    "both": [(15, 150.110), (10, 150.080), (10, 150.120), (20, 149.988), (10, 149.985), (8, 149.965), (30, 150.230), (100, 150.220)],
    "no_value": [(8, 149.950), (60, 149.930), (100, 149.920)],
    "back_entry": [(14, 149.965), (7, 150.060), (150, 150.050)],
    "deep_then_target": [(24, 149.890), (30, 150.230), (100, 150.220)],          # 損切り幅1つ分より深く行ってから利確
    "short_extend": [(8, 150.085), (8, 150.062), (8, 150.080), (18, 149.960), (150, 149.950)],   # 1つ分に届かず戻る
}
# 絵と名前から結果が分からないように、番号は並べ替えてある
IDS = dict(win="S07", quick="S02", up_back="S11", then_target="S04", gap="S09", hole_post="S01", hole_pre="S06",
           open="S12", sell_up_back="S05", both="S08", no_value="S03", back_entry="S10",
           deep_then_target="S13", short_extend="S14")
SHAPE = dict(win=0, quick=1, up_back=2, then_target=3, gap=1, hole_post=3, hole_pre=2, open=0, sell_up_back=2, both=1, no_value=3, back_entry=0,
             deep_then_target=0, short_extend=3)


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
    rows = _before(SHAPE[name])
    p = rows[-1][3]
    pts = []
    for n, to in AFTER[key]:
        if n == "gap":
            rows += _walk(pts, rows[-1][3], seed); pts = []; rows.append((to, to + .002, to - .002, to)); continue
        pts.append((n, to))
    rows += _walk(pts, rows[-1][3], seed + 1)
    if name != "open": rows += _walk([(330, rows[-1][3])], rows[-1][3], seed + 2, noise=.001)       # 出た後4時間を見られる長さ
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
                 brk_t=ENTRY - pd.Timedelta("35min"), items={"K56": "×"} if name == "no_value" else {}, looked_skip=name == "no_value")
    return trade, m
