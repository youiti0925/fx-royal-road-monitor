"""1つの組の候補の行と印を作る。  CUR=<通貨> python gen44.py prep | <組> <whole|leg>"""
import sys, time
from types import SimpleNamespace
sys.dont_write_bytecode = True
import lib44 as M
from lib44 import G, L, np, pd

T0 = time.time()
if sys.argv[1] == "prep":
    if M.CUR != "USDJPY" or M.CUT:
        M.make_data()
    else:
        (M.SCR / "data/ohlc").mkdir(parents=True, exist_ok=True)
        if not M.DATADIR.exists():
            M.make_data()
    P, bars = L.Z.load()
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp(M.CUT or "2025-07-01")
    print("prep", M.TAG, len(bars["M1"]), bars["M1"].t.min(), bars["M1"].t.max(), round(time.time() - T0))
    sys.exit()

name, walk = sys.argv[1], sys.argv[2]
if walk == "leg":
    M.Q.Lite.recs = M.recs_leg
K = G.book(name, "leg" if walk == "leg" else "base")
Ld = K.lad[name]
o, _ = G.generate(K, name, "plain")                      # brk / nxt / ret(round39 と同じ作り)
hs_brk, shaped = M.hs_scan(Ld)
hs_brk = [dict(r, brk_time=r["time"]) for r in hs_brk if r["time"] >= G.FROM]
hs_nxt, hs_ret = M.hs_rows(Ld, hs_brk)
rows = o["nxt"] + o["ret"] + hs_nxt + hs_ret
raw = len(rows)

# 印が重いので、どの表でも必須の物を先に掛ける: 利確2倍(K56)、帯は一番広い38.2〜78.6%、損切りに先に届いた形は使わない
keep = []
for r in rows:
    r.setdefault("brk_retrace", r["retrace"])
    sg = 1 if r["side"] == "long" else -1
    risk = (r["entry"] - r["stop"]) * sg
    if r["dead0"] or risk <= 0 or (r["wave_end"] - r["entry"]) * sg < (2 - 1e-9) * risk:
        continue
    if not (0.382 <= r["retrace"] <= 0.786 and 0.382 <= r["brk_retrace"] <= 0.786):
        continue
    keep.append(r)
keep.sort(key=lambda r: (r["time"], r["side"], r["form"], r["etype"]))

SK = SimpleNamespace(P=K.P, bars=K.bars, lad={name: Ld})
C = M.Ctx(SK)
M.calendar(C)
bars = K.bars
b = bars[L.B.LADDERS[name][1]]
tt = b.t.values


def pattern(r, sg, D, sl):
    """形の点。(足, 値段) の一覧と、首の2点。"""
    px = lambda i, k: [str(pd.Timestamp(tt[i])), round(float(sg * (D.l[i] if k == "L" else D.h[i])), 3), int(i)]
    A = r["low_i"]
    f = r["form"]
    if f == "HS":
        pts = [px(r["hs_p1"], "L"), px(r["hs_n1"], "H"), px(A, "L"), px(r["hs_n2"], "H"), px(r["hs_p2"], "L")]
        return pts, [pts[1], pts[3]]
    if f == "SH":
        pts = [px(r["s_i"], "H"), px(r["b_i"], "H"), px(r["c1_i"], "L"), px(r["c2_i"], "L")]
        return pts, [pts[0], pts[1]]
    neck = px(r["a1"], "H")
    if f == "C3":
        t0 = r.get("break_i", r["i"] - 1 if r["etype"] == "抜け" else r["i"])
        x = [int(i) for i in sl if A + 2 <= i and i + 3 <= t0 and D.l[i] > D.l[A]]
        pts = [px(A, "L"), neck] + ([px(x[0], "L")] if x else []) + [px(r["low3_i"], "L")]
    else:
        x = [int(i) for i in sl if r["end_i"] < i < r["a1"] and abs(D.l[i] - D.l[A]) <= 0.5 * D.a[r["i"]]]
        pts = ([px(x[-1], "L")] if x else []) + [neck, px(A, "L")]
    return pts, [neck, [r["time"], neck[1], int(r["i"])]]      # 水平の首: 2点目は判断の時の同じ値段


out = []
for r in keep:
    f = C.fair(r)
    sg = 1 if r["side"] == "long" else -1
    D = Ld.X.D[sg]
    d = {k: f[k] for k in G.KEEPF}
    px = D.l[r["low_i"]] if r["form"] == "HS" else D.l[r["ref_i"]]       # 形の端 = 形の一番深い点(三尊は頭)
    end, start = sg * r["wave_end"], sg * r["wave_start"]
    d["pattern_frac"] = float((end - px) / (end - start))
    A = r["low_i"]
    if r["form"] == "C3":
        d["axis_b_new"] = bool(abs(D.l[r["low3_i"]] - D.l[A]) <= 0.5 * D.a[r["i"]])     # 直し2: 手前の高い谷だけでは三尊にしない
    else:
        d["axis_b_new"] = bool(d["axis_b"])
    d["hs_shaped"] = r["form"] in ("C2", "C3") and (sg, r["i"] - 1 if r["etype"] == "抜け" else r["break_i"], r["low_i"]) in shaped
    pts, neck = pattern(r, sg, D, Ld.X.sl3b[sg])
    d.update(pattern_points=pts, neck1=neck[0], neck2=neck[1],
             wave_start_time=str(pd.Timestamp(tt[r["start_i"]])), wave_end_time=str(pd.Timestamp(tt[r["end_i"]])),
             stop_point_time=str(pd.Timestamp(tt[r["ref_i"]])))
    out.append(dict(r, **d))

d = pd.DataFrame(out)
if len(d):
    import tab41 as T41                                    # 向きの作り方(state)だけ使う
    T41.P, T41.BARS, T41.m1 = K.P, bars, bars["M1"]

    def direction(tf, how):
        end, v = T41.state(tf, how)
        n = np.searchsorted(end, pd.to_datetime(d.time).values, side="right")
        return np.where(n > 0, v[np.maximum(n - 1, 0)], 0) * np.where(d.side == "long", 1, -1)

    d["dir_h4_hl"] = direction("H4", "hl")
    d["dir_h4_push"] = direction("H4", "push")
    d["dir_a1_push"] = direction(M.ABOVE1[name], "push")
    d["wk_push"] = direction("W", "push")
    d["dy_push"] = direction("D", "push")
    assert (d.dir_h4_hl == d.h4).all(), "4時間足の古い式が round39 と合わない"
    d["spread_pips"] = np.asarray(L.spread(d.time), float)
    # 入る前の波の速さで、利確まで何日ぶんか(週末を除く。目安)
    mins = {"M1": 1, "M5": 5, "M15": 15}[L.B.LADDERS[name][1]]
    wave_days = (d.end_i - d.start_i) * mins / 1440
    d["pace_days"] = (d.wave_end - d.entry).abs() / ((d.wave_end - d.wave_start).abs() / wave_days)
(M.SCR / "out").mkdir(parents=True, exist_ok=True)
d.to_pickle(M.SCR / "out" / f"{name}_{walk}.pkl")
print(M.TAG, name, walk, "raw", raw, "kept", len(d), "hs_brk", len(hs_brk), "hs_shaped", len(shaped), round(time.time() - T0), flush=True)
