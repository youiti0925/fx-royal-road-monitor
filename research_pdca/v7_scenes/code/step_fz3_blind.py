"""実験。観測専用。FZ3: PREREG_clean.md の 1・2 の文だけで、入る時刻・値段・損切り・利確・2倍以上を作り直す(読みは notes/FZ3_yomi.md)。
入る足より後は読まない(入る足は始値だけ)。勝ち負けは計算しない。  build → compare の順。"""
import pickle, sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H_ = Path(__file__).resolve().parents[1]
SRC = Path("/tmp/claude-0/s/297670254253/scratchpad/fz"); W = Path("/tmp/claude-0/s/297670254253/scratchpad/fz3"); W.mkdir(exist_ok=True)
T0 = time.time()
S = pickle.load(open(SRC / "scenes.pkl", "rb")); B = pickle.load(open(SRC / "bars.pkl", "rb")); M = pickle.load(open(SRC / "m1.pkl", "rb"))
LIM = np.datetime64("2024-02-01", "ns"); mt = M["t"].astype("datetime64[ns]"); assert mt[-1] < LIM
MIN = np.timedelta64(1, "m").astype("timedelta64[ns]"); NEVER = np.datetime64("2100-01-01", "ns")
END = {k: B["end"][k].astype("datetime64[ns]") for k in B["end"]}
PIP = 0.01; EPS = 1e-7

def mirror(s):
    """買いの向きにそろえた値段。売りは符号を返して高安を入れ替える。"""
    if s == 1:
        m1 = (M["BidOpen"], M["BidHigh"], M["BidLow"], M["BidClose"]); ent = M["AskOpen"]; bars = B["arr"]
    else:
        m1 = (-M["BidOpen"], -M["BidLow"], -M["BidHigh"], -M["BidClose"]); ent = -M["BidOpen"]
        bars = {k: (-v[0], -v[2], -v[1], -v[3]) for k, v in B["arr"].items()}
    return m1, ent, bars

def pivots(x, left, right, strict_left):
    """x の山(大きい方)。左 left 本、右 right 本。右は同じ値よい。"""
    n = len(x); ok = np.zeros(n, bool); ok[left:n - right] = True
    for k in range(1, left + 1):
        prev = np.roll(x, k); ok &= (x > prev) if strict_left else (x >= prev)
    for k in range(1, right + 1):
        ok &= x >= np.roll(x, -k)
    return np.nonzero(ok)[0]

def first_after(close, ends, level, t_from):
    i = np.searchsorted(ends, t_from, "right"); hit = close[i:] > level + PIP + EPS
    return ends[i + int(np.argmax(hit))] if hit.any() else NEVER

def levels(bars):
    """利確の候補の表:(足, 山の番号, 値段, 決まった時, 越えられた時)"""
    c5 = bars["M5"][3]; e5 = END["M5"]; h1c = bars["H1"][3]; eh1 = END["H1"]
    def dead(tf, k, lv):
        t = END[tf][k]
        d = min(first_after(bars[tf][3], END[tf], lv, t), first_after(c5, e5, lv, t))
        if t < e5[0]:
            pre = first_after(h1c, eh1, lv, t)
            if pre < e5[0]: d = min(d, pre)
        return d
    out = {}
    def add(name, tf, x, sign, left, right, strict, need_dead):
        ks = pivots(x, left, right, strict); lv = sign * x[ks]
        conf = END[tf][ks + right]
        dd = np.array([dead(tf, k, v) for k, v in zip(ks, lv)], dtype="datetime64[ns]") if need_dead else np.full(len(ks), NEVER)
        out.setdefault(name, []).append((tf, ks, lv, conf, dd))
    for tf in ("H1", "H4", "D"): add("大" + tf, tf, bars[tf][1], 1, 5, 5, True, True)
    add("小H1", "H1", bars["H1"][1], 1, 2, 2, False, True)
    for tf, n, name in (("D", 5, "壁D"), ("W", 2, "壁W")):
        add(name, tf, bars[tf][1], 1, n, n, False, False)
        add(name, tf, -bars[tf][2], -1, n, n, False, False)   # 反対の山谷
    add("昔W", "W", bars["W"][1], 1, 5, 5, False, True)
    return out

WIN = {"大H4": 600, "小H1": 500, "壁D": 800, "壁W": 200}

def target(lev, c5, entry, Te):
    lo = entry + 0.0005; best = (np.inf, "")
    for name, lst in lev.items():
        for tf, ks, lv, conf, dd in lst:
            n = np.searchsorted(END[tf], Te, "right")
            ok = (conf <= Te) & (dd > Te) & (lv > lo)
            if name in WIN: ok &= ks >= n - WIN[name]
            if name == "昔W": ok &= ks < n - 200
            if ok.any():
                v = lv[ok].min()
                if v < best[0]: best = (v, name)
    r = np.floor(lo) + 1
    e5 = END["M5"]; i = np.searchsorted(e5, Te - 24 * 60 * MIN, "right"); j = np.searchsorted(e5, Te, "right")
    while True:
        d = np.sign(np.round(c5[i:j] - r, 6)); d = d[d != 0]
        if (d[1:] != d[:-1]).sum() < 3: break
        r += 1
    if r < best[0]: best = (r, "1円")
    return best

def entry_e2(m1, bars, line5, a, touch, T):
    o, h, l, c = m1; e5 = END["M5"]; c5 = bars["M5"][3]
    start = np.searchsorted(mt, touch - 5 * MIN, "left")
    bi, bot = None, np.inf; peaks = []; pair = None; sig = False
    for i in range(start, len(mt)):
        t = mt[i]
        if t >= T and sig: return i, "場面の前の合図"
        if t + MIN > T + 30 * MIN: return None, "30分超"
        if l[i] < bot - EPS:
            if t >= T: return None, "底割れ"
            bi, bot = i, l[i]; peaks = []; pair = None; sig = False
        if t >= T:
            j0 = np.searchsorted(e5, T, "right"); j1 = np.searchsorted(e5, t + MIN, "right")
            if j1 > j0 and (c5[j0:j1] < line5[j0 - a:j1 - a] - EPS).any(): return None, "5分終値が線の元の側"
        k = i - 2
        if k > bi:
            if h[k] > h[k - 1] + EPS and h[k] > h[k - 2] + EPS and h[k] >= h[k + 1] - EPS and h[k] >= h[k + 2] - EPS:
                peaks.append(k)
            if l[k] < l[k - 1] - EPS and l[k] < l[k - 2] - EPS and l[k] <= l[k + 1] + EPS and l[k] <= l[k + 2] + EPS and l[k] > bot + EPS:
                for p in reversed(peaks):
                    if p < k and c[p + 1:k + 1].max() <= h[p] + EPS:
                        if pair is None or p >= pair: pair = p
                        break
        if pair is not None and c[i] > h[pair] + EPS:
            if t < T: sig = True
            else: return i + 1, "合図"
    return None, "足が終わり"

def stop(m1, bars, line5, a, Te, swings):
    l5 = bars["M5"][2]; e5 = END["M5"]
    n = np.searchsorted(e5, Te, "right")
    p = np.searchsorted(swings, n - 3, "right") - 1
    while p >= 0:
        k = swings[p]; j = k - a
        lv = line5[j] if 0 <= j < len(line5) else line5[0] + j * (line5[1] - line5[0])
        if l5[k] < lv - EPS:
            i0 = np.searchsorted(mt, e5[k], "left"); i1 = np.searchsorted(mt, Te, "left")
            low = m1[2][i0:i1].min() if i1 > i0 else np.inf
            return min(l5[k], low) - PIP, k
        p -= 1
    return np.nan, None

def build():
    res = {}
    for s, name in ((1, "買い"), (-1, "売り")):
        m1, ent, bars = mirror(s); lev = levels(bars); sw = pivots(-bars["M5"][2], 2, 2, False)
        for rid, v in S.items():
            if v["side"] != name: continue
            line = s * v["line"]; a = v["a"]
            T = v["T"].astype("datetime64[ns]"); tc = v["touch"].astype("datetime64[ns]")
            i, why = entry_e2(m1, bars, line, a, tc, T)
            if i is None: res[rid] = dict(side=name, why=why); continue
            Te = mt[i]; e = ent[i]
            sl, _ = stop(m1, bars, line, a, Te, sw); tp, kind = target(lev, bars["M5"][3], e, Te)
            res[rid] = dict(side=name, why=why, t=Te, e=round(s * e, 3), sl=round(s * sl, 3), tp=round(s * tp, 3), kind=kind,
                            two=bool(tp - e >= 2 * abs(e - sl) - EPS))
        print(name, len(res), round(time.time() - T0), "秒", flush=True)
    pickle.dump(res, open(W / "built_first.pkl", "wb"))

def compare():
    res = pickle.load(open(W / "built_first.pkl", "rb"))
    D = pd.read_csv(H_ / "tables/step_dw7_main.csv.gz", skiprows=1); D = D[D["組_合わせ"].isin(["主", "重ね"])]
    D.to_pickle(W / "table_rows.pkl")
    cache = {}
    rows = []
    for r in D.itertuples():
        d = r._asdict(); rid = d["id"]; form = d["形"]
        now = dict(入る時刻=pd.Timestamp(d["入る時刻_utc"]).tz_localize(None), 入る値段=d["入る値段"], 損切り=d["損切り"], 利確=d["利確"], 二倍=d.get("_10", None))
        now["二倍"] = D.at[r.Index, "2倍以上"]
        if form == "e2":
            b = res[rid]
            new = dict(入る時刻=pd.Timestamp(b["t"]) if "t" in b else None, 入る値段=b.get("e"), 損切り=b.get("sl"), 利確=b.get("tp"), 二倍=b.get("two"))
        else:
            s = 1 if d["向き"] == "買い" else -1
            if s not in cache:
                m1, ent, bars = mirror(s); cache[s] = (ent, bars, levels(bars))
            ent, bars, lev = cache[s]
            Te = now["入る時刻"].to_datetime64().astype("datetime64[ns]"); i = np.searchsorted(mt, Te, "left"); assert mt[i] == Te
            tp, kind = target(lev, bars["M5"][3], ent[i], Te)
            new = dict(入る時刻="作れない", 入る値段=f"借り:{round(s * ent[i], 3)}", 損切り="作れない", 利確=round(s * tp, 3), 二倍="作れない")
            b = dict(why="三角", kind=kind)
        for k, v in now.items():
            n = new[k]
            if isinstance(n, str) and n == "作れない": same = "作れない"; vv = n
            elif isinstance(n, str) and n.startswith("借り:"): vv = n; same = "借り物"
            else:
                if n is None: same = "違う"
                elif k == "入る時刻": same = "同じ" if n == v else "違う"
                elif k == "二倍": same = "同じ" if str(n) == str(v) or bool(n) == (str(v) in ("True", "1", "1.0", "○", "はい")) else "違う"
                else: same = "同じ" if abs(float(n) - float(v)) < 0.0006 else "違う"
                vv = n
            rows.append(dict(id=rid, 形=form, 項目=k, 今の値=v, 作り直した値=vv, 同じか=same, 見立て="", why=b.get("why"), kind=b.get("kind", ""), 今の利確の種類=d["利確の種類"]))
    R = pd.DataFrame(rows); R.to_pickle(W / "cmp.pkl")
    print(D["2倍以上"].value_counts().to_dict(), len(D), D["形"].value_counts().to_dict())
    print(R.groupby(["形", "項目", "同じか"]).size())

def write():
    R = pd.read_pickle(W / "cmp.pkl"); out = H_ / "tables/step_fz3_blind.csv.gz"; assert not out.exists()
    half = {"X2854", "X3570", "X3681", "X5236", "X5240", "X6489", "X5879"}
    def why(r):
        if r["同じか"] == "違う":
            if r["id"] in half: return "プログラムが文と違う疑い:終値がちょうど1pip先の山を「越えた」にしている(文は「1pipより先」)"
            if r["id"] == "X0565": return "プログラムが文と違う疑い:手で足した昔の週足の壁(直した理由304)。日足・5分足の終値は越えていた"
            return "未分類"
        if r["同じか"] == "作れない": return "文が足りない:三角の線の点が控えに無く、見つけ方が1・2の節に無い"
        if r["同じか"] == "借り物": return "表の入る時刻の始値を借りた(比べていない)"
        if r["形"] == "c_cf" and r["項目"] == "利確": return "表の入る時刻と向きを借りて作った"
        return ""
    R["見立て"] = R.apply(why, axis=1)
    R = R[["id", "形", "項目", "今の値", "作り直した値", "同じか", "見立て"]].rename(columns={"見立て": "違う理由の見立て"})
    R.to_csv(out, index=False, compression="gzip"); print(len(R), R["違う理由の見立て"].value_counts().to_dict())

if __name__ == "__main__":
    {"build": build, "compare": compare, "write": write}[sys.argv[1]]()
