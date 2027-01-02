"""実験。観測専用 / READY通知不可 / 売買未使用。手順BJ の e2(底→山→底より高い押し→山を終値で越えた次の始値)の入る前の列(9,585行)。入った後の動きは読まない。勝ち負けは計算しない。
python -B step_bj_e2.py part 名前 i n / merge / cut i n / brute i n"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bjpre2", HERE / "code/step_bj_table.py")
B = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(B)
A, read, np, pd, TAB, gate, MIN, PIP, EPS, WAIT_MIN = B.A, B.read, B.np, B.pd, B.TAB, B.gate, B.MIN, B.PIP, B.EPS, B.WAIT_MIN
WORK = B.WORK / "e2"
ENTER = ("入る", "e0 の前にそろっていた")
M5 = np.timedelta64(5, "m")


def frame(m, sg):
    """買いの向きに返した 1分足(Bid)。hi=順の端、lo=逆の端、cl=終値。"""
    return (m["bh"], m["bl"], m["bc"]) if sg > 0 else (-m["bl"], -m["bh"], -m["bc"])


def piv_hi(x, p):
    return x[p] > x[p - 1] and x[p] > x[p - 2] and x[p] >= x[p + 1] and x[p] >= x[p + 2]


def piv_lo(x, p):
    return x[p] < x[p - 1] and x[p] < x[p - 2] and x[p] <= x[p + 1] and x[p] <= x[p + 2]


def touch_start(d, m, s):
    """線に触れた 5分足の始まり(分)。そこからの一番安い 1分足が底。"""
    return int(np.searchsorted(m["t"], d.end["M5"][s["jt"]] - M5, "left"))


def e2_find(d, m, s, k0):
    """-> (状態, 越えた足の番号 or None, 底, 山, 押し)。e0 の前にそろっていた時の入る足は k0。"""
    sg, fn, T = s["sg"], s["fn"], s["T"]; end5 = d.end["M5"]; hi, lo, cl = frame(m, sg)
    b = None; peaks = []; pair = None; done = None; limit = m["t"][k0] + np.timedelta64(WAIT_MIN, "m")
    for k in range(min(touch_start(d, m, s), k0), len(m["t"])):
        wait = k >= k0; close_t = m["t"][k] + MIN
        if k == k0 and done: return ("e0 の前にそろっていた",) + done
        if wait and close_t > limit: return ("入らない(来ない)", None, b) + (pair or (None, None))
        if b is None or lo[k] < lo[b] - EPS:
            if wait and b is not None: return ("入らない(底を割った)", None, b) + (pair or (None, None))
            b, peaks, pair, done = k, [], None, None
        if wait:
            j = int(np.searchsorted(end5, close_t, "left"))
            if j < len(end5) and end5[j] == close_t and close_t > T and sg * (d.arr["M5"][3][j] - fn(j)) < -EPS: return ("入らない(戻された)", None, b) + (pair or (None, None))
        p = k - 2                                   # この足が閉じた時に確定する山谷
        if p > b:
            if piv_hi(hi, p): peaks.append(p)
            if piv_lo(lo, p) and lo[p] > lo[b] + EPS:
                for h in reversed(peaks):
                    if h < p and cl[h + 1:p + 1].max() <= hi[h] + EPS:      # 押しより前に終値で越えていない山のうち、一番新しい物
                        if pair is None or h >= pair[0]: pair = (h, p)
                        break
        if pair and cl[k] > hi[pair[0]] + EPS:
            if wait:
                if k + 1 >= len(m["t"]): break
                return ("入る", k, b) + pair
            if done is None: done = (k, b) + pair
    return ("まだ", None, b) + (pair or (None, None))


def brute(d, m, s, k0):
    """別の書き方: 足ごとに最初から数え直す(確かめ用)。"""
    sg, fn, T = s["sg"], s["fn"], s["T"]; end5 = d.end["M5"]; hi, lo, cl = frame(m, sg); kt = min(touch_start(d, m, s), k0)
    limit = m["t"][k0] + np.timedelta64(WAIT_MIN, "m"); first_done = {}
    def state(k):
        b = kt + int(np.argmin(lo[kt:k + 1])); conf = range(b + 1, k - 1)
        H = [p for p in conf if piv_hi(hi, p)]; Q = [q for q in conf if piv_lo(lo, q) and lo[q] > lo[b] + EPS]
        ok = [(h, q) for h in H for q in Q if h < q and max(cl[h + 1:q + 1]) <= hi[h] + EPS]
        return b, (max(ok) if ok else None)
    for k in range(kt, len(m["t"])):
        close_t = m["t"][k] + MIN; wait = k >= k0
        if k == k0:
            b0 = kt + int(np.argmin(lo[kt:k0])) if k0 > kt else None
            if b0 is not None:
                for i in range(b0, k0):
                    bb, pr = state(i)
                    if pr and cl[i] > hi[pr[0]] + EPS: return ("e0 の前にそろっていた", i, bb) + pr
        if wait:
            prev = state(k - 1) if k > kt else (None, None)
            if close_t > limit: return ("入らない(来ない)", None, prev[0]) + (prev[1] or (None, None))
            if k > kt and lo[k] < lo[prev[0]] - EPS: return ("入らない(底を割った)", None, prev[0]) + (prev[1] or (None, None))
            j = int(np.searchsorted(end5, close_t, "left"))
            if j < len(end5) and end5[j] == close_t and close_t > T and sg * (d.arr["M5"][3][j] - fn(j)) < -EPS:
                b = kt + int(np.argmin(lo[kt:k + 1])); return ("入らない(戻された)", None, b) + ((prev[1] if prev[0] == b else None) or (None, None))
            b, pr = state(k)
            if pr and cl[k] > hi[pr[0]] + EPS: return ("入る", k, b) + pr
    return ("まだ", None, None, None, None)


def push_stop(d, m, s, ke):
    """e2 の押しの外: 入る時点で確定した一番新しい 5分足の押し安値(戻り高値)の 1pip 外。"""
    sg = s["sg"]; Te = m["t"][ke]; E = round(float(m["ao" if sg > 0 else "bo"][ke]), 3)
    n = int(np.searchsorted(d.end["M5"], Te, "right")); x = d.arr["M5"][2] if sg > 0 else -d.arr["M5"][1]
    o = dict(swing_t="", swing_px="", stop_px="", stop_pips="", rr="", judge="損切りが置けない")
    p = next((p for p in range(n - 3, max(n - 3000, 1), -1) if piv_lo(x, p)), None)
    if p is None: return o
    v = sg * float(x[p]); st = round(v - sg * PIP, 3); o.update(swing_t=str(d.end["M5"][p])[:16], swing_px=round(v, 3))
    if sg * (E - st) <= EPS: return o
    o.update(stop_px=st, stop_pips=round(100 * sg * (E - st), 1))
    if s["tp"] is None or sg * (s["tp"] - E) <= EPS: o["judge"] = "利確が無い"
    else:
        ok, _r, _g, rr = gate.check(sg, E, st, s["tp"]); o.update(rr=round(rr, 2), judge="倍率合格" if ok else "見送り")
    return o


def one(d, m, x, G, ba2, ba3):
    s = B.scene(d, x, G, ba3); T = s["T"]; brk = ba2["break_t"] if np.datetime64(s["r"].time_utc, "ns") <= np.datetime64(s["r"].after_touch_t, "ns") else ""
    o = dict(id=x.id)
    k0 = int(np.searchsorted(m["t"], T, "left"))
    if k0 >= len(m["t"]): o["e2_status"] = "まだ"; return o
    st, k, b, h, q = e2_find(d, m, s, k0); o["e2_status"] = st
    ts = lambda i: "" if i is None else str(m["t"][i])[:16]
    px = lambda i, col: "" if i is None else round(float(m[col][i]), 3)
    up = s["sg"] > 0
    o.update(e2_bottom_t=ts(b), e2_bottom_px=px(b, "bl" if up else "bh"), e2_peak_t=ts(h), e2_peak_px=px(h, "bh" if up else "bl"),
             e2_push_t=ts(q), e2_push_px=px(q, "bl" if up else "bh"), e2_break_t=ts(k))
    if st in ENTER:
        ke = k0 if st != "入る" else k + 1
        o["e2_from_e0_min"] = int((m["t"][ke] - m["t"][k0]) / MIN)
        o.update({f"e2_{n}": v for n, v in {**B.price_cols(d, m, s, ke), **B.signs(d, m, s, ke, brk)}.items()})
        o.update({f"e2p_{n}": v for n, v in push_stop(d, m, s, ke).items()})
    return o


def read_out():
    return pd.read_csv(TAB / "step_bj_e2.csv.gz", comment="#", dtype=str, keep_default_na=False)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); m1, c, d = A.load(); m = B.arrays(m1); X, G, _b, B2, B3 = B.rows_of(name)
        rows = [one(d, m, x, G, B2[x.id], B3[x.id]) for x in list(X.itertuples(index=False))[i::n]]
        (WORK / f"{name}_{i}_{n}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    elif mode == "merge":
        rows = [r for f in sorted(WORK.glob("*_*_*.pkl")) for r in pickle.loads(f.read_bytes())]
        R = pd.DataFrame(rows).set_index("id"); ids = [i for name in A.NAMES for i in B.rows_of(name)[0].id]
        assert len(R) == len(ids) == 9585 and R.index.is_unique
        R = R.loc[ids].reset_index()
        for c_ in [c_ for c_ in R.columns if c_.endswith(("_bars", "_min_ago", "from_e0_min"))]: R[c_] = R[c_].map(lambda v: "" if v == "" or pd.isna(v) else int(v))
        head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BJ の e2 の入る前の列。e2_ は損切り s6、e2p_ は押しの外(5分足の直近の押し安値/戻り高値の1pip外)。利確は t7。勝ち負けは計算していない。決め方は AI の仮を含む(../notes/step_bj.md)。\n"
        (TAB / "step_bj_e2.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
        cnt = []
        def add(c_, s_):
            for v, k in s_.fillna("").value_counts().items(): cnt.append(dict(column=c_, value=v, rows=int(k)))
        add("e2_status", R.e2_status)
        E = R[R.e2_status.isin(ENTER)]; N = R[R.e2_status == "入る"]
        mins = N.e2_from_e0_min.astype(int)
        add("e2_from_e0_min(入る行)", pd.cut(mins, [-1, 1, 2, 5, 10, 15, 20, 25, 31], labels=["1分以下", "2分", "3〜5分", "6〜10分", "11〜15分", "16〜20分", "21〜25分", "26〜30分"]).astype(str))
        for nm, q in (("下から1割", .1), ("4分の1", .25), ("中央値", .5), ("4分の3", .75), ("上から1割", .9)): cnt.append(dict(column="e2_from_e0_min(分位)", value=nm, rows=float(mins.quantile(q))))
        for c_ in ["e2_judge", "e2p_judge"] + [f"e2_{j}" for j in ("j1", "j2", "j3", "j4", "j4r", "j5", "j5b", "j6")]:
            add(c_, E[c_]); add(c_ + "(入るのみ)", N[c_])
        for c_ in ["e2_line_pips", "e2_stop_pips", "e2_tp_pips", "e2p_stop_pips"]:
            v = pd.to_numeric(E[c_], errors="coerce").dropna()
            for nm, q in (("中央値", .5), ("下から1割", .1), ("上から1割", .9)): cnt.append(dict(column=c_, value=nm, rows=round(float(v.quantile(q)), 2)))
        pd.DataFrame(cnt).to_csv(TAB / "step_bj_e2_counts.csv", index=False); print(pd.DataFrame(cnt).to_string(index=False))
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c, d = A.load(); R = read_out(); P = pd.read_csv(TAB / "step_bj_pre.csv.gz", comment="#", dtype=str, keep_default_na=False)
        tab = {name: B.rows_of(name) for name in A.NAMES}; bad = []; done = 0
        cnt = 30 if mode == "cut" else 1500
        pick = [int((j + .5) * len(R) / cnt) for j in range(cnt)][i::n]
        for idx in pick:
            y = R.iloc[idx].to_dict(); name = "halfyear" if y["id"][0] == "R" else "2y_extra"; X, G, _b, B2, B3 = tab[name]; x = next(X[X.id == y["id"]].itertuples(index=False))
            T = pd.Timestamp(P.time_utc.iat[idx]); assert P.id.iat[idx] == y["id"]
            if mode == "brute":
                m = B.arrays(m1); s = B.scene(d, x, G, B3[x.id]); k0 = int(np.searchsorted(m["t"], s["T"], "left"))
                a, b_ = e2_find(d, m, s, k0), brute(d, m, s, k0); done += 1
                if a != b_: bad.append((x.id, a, b_))
                continue
            last = pd.Timestamp(y["e2_t"]) if y["e2_status"] in ENTER else T + pd.Timedelta(minutes=WAIT_MIN + 5)
            m2 = m1[m1.t <= last].reset_index(drop=True).copy()
            if y["e2_status"] in ENTER and m2.t.iat[-1] == last:      # 入る足は始値だけ残す
                for side in ("Bid", "Ask"):
                    for k in ("High", "Low", "Close"): m2.loc[m2.index[-1], side + k] = m2[side + "Open"].iat[-1]
            d2 = read.prep(read.v5.C(m2, last)); got = {k: str(v) for k, v in one(d2, B.arrays(m2), x, G, B2[x.id], B3[x.id]).items()}; done += 1

            def same(a, b):
                if a == b: return True
                try: return abs(float(a) - float(b)) < 1e-9
                except ValueError: return False
            diff = [(k, y[k], got.get(k, "")) for k in y if not same(y[k], got.get(k, ""))]
            if diff: bad.append((y["id"], diff[:5]))
        print(mode, "確かめた行", done, "違う行", len(bad), bad[:5])
