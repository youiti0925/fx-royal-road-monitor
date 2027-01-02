"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは PREREG_dride103.md と AI の仮の決め方。
dride95 の帯の作り方の「1時間足」の場所に 15分足を入れて、15分足が閉じるたびに同じ関数で帯と抜けを作る。
(帯 = 直近 240 本の 15分足の山谷(前後5本)を 15分足ATR の半分でまとめる。離れた足 = 帯±3pips の外で終値が端から 15分足ATR 以上。4時間足の帯は使わない)
場面 = 帯の近い端への初めての 1分足 Bid の触れ。勝ち負けは計算しない。
  python -B research_pdca/v9_maride/code/dride103_scenes.py month      出来ていない月を約 80 秒ぶん作る
  python -B research_pdca/v9_maride/code/dride103_scenes.py table      表を作る
  python -B research_pdca/v9_maride/code/dride103_scenes.py check      帯の拾い方が元の関数と同じか・後を切っても同じか"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride60_scenes as sc  # noqa: E402

_sp = importlib.util.spec_from_file_location("b95", Path(__file__).resolve().parent / "dride95_bands.py")
B = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(B)
AR, Q, A, read, np, pd, Z, EPS = B.AR, B.Q, B.A, B.read, B.np, B.pd, B.Z, B.EPS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dride103")
START, END = B.START, B.END
LOOK = read.LEVEL_LOOK["H1"]  # 240 本(dride95 の 1時間足と同じ本数)
BAR = pd.Timedelta(minutes=15)


def alias(d):
    """1時間足の場所に 15分足を入れた読みデータ。元の d は変えない。"""
    assert len(d.X["atr"]["M15"]) == len(d.arr["M15"][0])
    x = read.D(dict(d.arr, H1=d.arr["M15"]), dict(d.end, H1=d.end["M15"]), dict(d.X["atr"], H1=d.X["atr"]["M15"]))
    x.off = dict(d.off, H1=0)
    return x


def zones(d, T):
    """A.zones(d, T, "H1", LOOK) と同じ。山谷の並びを先に作って速くしただけ(check で同じか確かめる)。"""
    def f():
        Tp, Lp = read.pivots(d, "H1")
        return np.array(sorted(Tp), int), np.array(sorted(Lp), int)
    Tp, Lp = d.m(("d103piv",), f)
    n = d.n_at("H1", T)
    o, h, l, c = d.arr["H1"]
    a = max(0, n - LOOK)
    lim = n - 1 - read.WING["H1"]
    P = []
    for q in Tp[np.searchsorted(Tp, a):np.searchsorted(Tp, lim, "right")]:
        P.append((float(h[q]), float(max(o[q], c[q])), float(h[q]), int(q)))
    for q in Lp[np.searchsorted(Lp, a):np.searchsorted(Lp, lim, "right")]:
        P.append((float(l[q]), float(l[q]), float(min(o[q], c[q])), int(q)))
    P.sort()
    w = .5 * float(d.X["atr"]["H1"][n - 1])
    G = []
    for tip, lo, hi, q in P:
        if G and tip - G[-1][0] <= w + EPS:
            g = G[-1]
            g[1], g[2], g[3] = min(g[1], lo), max(g[2], hi), min(g[3], q)
        else:
            G.append([tip, lo, hi, q])
    out = []
    for _tip, lo, hi, q in G:
        if hi - lo < Z:
            m = (lo + hi) / 2
            lo, hi = m - Z / 2, m + Z / 2
        out.append((lo, hi, q))
    return out, a


def at_close(d, k):
    """15分足 k が閉じた時点で、その足で初めて離れた帯(dride95.at_close と同じ条件)。"""
    T = d.end["H1"][k]
    n1 = d.n_at("H1", T)
    _o, h, l, c = d.arr["H1"]
    atr = Q.atr_h1(d)
    i = n1 - 1
    out = []
    if n1 < LOOK or not atr[i] > 0:
        return out
    zs, a = zones(d, T)
    for zn in zs:
        lo, hi = zn[0], zn[1]
        for sg in (1, -1):
            if sg > 0 and not (l[i] > hi + Z + EPS and c[i] >= hi + AR.LEAVE * atr[i] - EPS):
                continue
            if sg < 0 and not (h[i] < lo - Z - EPS and c[i] <= lo - AR.LEAVE * atr[i] + EPS):
                continue
            s = A.study(d, T, "H1", zn, a, sg)
            if s["brk_t"] is None:
                continue
            b = int(np.searchsorted(d.end["H1"], s["brk_t"], "left")) + 1
            if b > i:
                continue
            if sg > 0:
                ok = (l[b:n1] > hi + Z + EPS) & (c[b:n1] >= hi + AR.LEAVE * atr[b:n1] - EPS)
            else:
                ok = (h[b:n1] < lo - Z - EPS) & (c[b:n1] <= lo - AR.LEAVE * atr[b:n1] + EPS)
            if not ok.any() or b + int(np.flatnonzero(ok)[0]) != i:
                continue
            out.append(dict(side=sg, lo=float(lo), hi=float(hi), gone=pd.Timestamp(T), stops=s["stops"], brk_t=pd.Timestamp(s["brk_t"])))
    return out


def month():
    WORK.mkdir(parents=True, exist_ok=True)
    todo = [str(p) for p in pd.period_range("2022-02", "2024-01", freq="M") if not (WORK / f"{p}.pkl").exists()]
    if not todo:
        print("all saved")
        return
    t0 = time.time()
    _, c = B.load()
    d = alias(read.prep(c))
    ends = d.end["H1"]
    done = 0
    for m in todo:
        if time.time() - t0 > 80:
            break
        a = pd.Timestamp(m + "-01")
        z = a + pd.offsets.MonthBegin(1)
        ks = np.flatnonzero((ends >= np.datetime64(max(a, START), "ns")) & (ends < np.datetime64(min(z, END), "ns")))
        rows = [r for k in ks for r in at_close(d, int(k))]
        (WORK / f"{m}.pkl").write_bytes(pickle.dumps(rows))
        done += 1
        print(m, "bars", len(ks), "departures", len(rows), f"{time.time() - t0:.0f}s", flush=True)
    print("left", len(todo) - done)


def raw():
    months = [str(p) for p in pd.period_range("2022-02", "2024-01", freq="M")]
    r = [r for m in months for r in pickle.loads((WORK / f"{m}.pkl").read_bytes())]
    r.sort(key=lambda r: (r["gone"], r["lo"], r["side"]))
    return r


def table():
    m1, _ = sc.load()
    assert m1.index.max() < END
    one = sc.side_px(m1, "BUY")  # Bid
    t, hi_, lo_ = one.index, one.High.to_numpy(), one.Low.to_numpy()
    h1end = one.resample("60min").agg(sc.AGG).dropna().index + sc.H
    kept, live, dropped = [], {1: [], -1: []}, 0
    departures = raw()
    for r in departures:
        buy, G = r["side"] > 0, r["gone"]
        L = live[r["side"]] = [x for x in live[r["side"]] if x["touch"] is None or x["touch"] >= G]
        if any(r["lo"] <= x["hi"] + sc.EPS and r["hi"] >= x["lo"] - sc.EPS for x in L):
            dropped += 1
            continue
        a = t.searchsorted(G)
        k = None
        for s in range(a, len(t), 3000):
            hit = np.flatnonzero(lo_[s:s + 3000] <= r["hi"] + sc.EPS) if buy else np.flatnonzero(hi_[s:s + 3000] >= r["lo"] - sc.EPS)
            if len(hit):
                k = s + int(hit[0])
                break
        r.update(k=k, touch=None if k is None else t[k])
        kept.append(r)
        L.append(r)
    out = []
    for n, r in enumerate(kept, 1):
        buy, G, lo, hi, k = r["side"] > 0, r["gone"], r["lo"], r["hi"], r["k"]
        if k is None:
            continue
        T = r["touch"]
        g = t.searchsorted(G - BAR)
        far = (hi_[g:k].max() - hi) if buy else (lo - lo_[g:k].min())
        rng = {}
        for m in (10, 30):
            p = one.iloc[t.searchsorted(T - m * sc.M):k]
            rng[m] = round((p.High.max() - p.Low.min()) * 100, 1) if len(p) else np.nan
        out.append(dict(wave=n, side="買い" if buy else "売り", tf="M15", band_lo=round(lo, 3), band_hi=round(hi, 3), width_pips=round((hi - lo) * 100, 1),
                        stops=r["stops"], break_utc=r["brk_t"], gone_utc=G, touch_utc=T, minutes=int((T - G) / sc.M), far_pips=round(far * 100, 1),
                        range10_pips=rng[10], range30_pips=rng[30], after_gap="空きの直後" if T - t[k - 1] >= 30 * sc.M else "",
                        state="触れ" if h1end.searchsorted(T, "right") >= 96 else "外す(1時間足96本不足)"))
    d = pd.DataFrame(out).sort_values(["touch_utc", "wave"]).reset_index(drop=True)
    with open(sc.TAB / "dride103_scenes_bid.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. PREREG_dride103: dride95 band rules run on 15-min bars (Bid); scene = first 1-min Bid touch of near edge. No outcome columns.\n")
        d.to_csv(fh, index=False)
    y = d[d.state == "触れ"]
    z = y[y.after_gap == ""]
    print("departures", len(departures), "| dropped overlap", dropped, "| kept", len(kept), "| never touched", len(kept) - len(d))
    print("touch", len(y), "| after gap", len(y) - len(z), "| usable", len(z), "| side", z.side.value_counts().to_dict(),
          "| width median", float(z.width_pips.median()), "| minutes median", float(z.minutes.median()))


def check():
    m1, c = B.load()
    d = alias(read.prep(c))
    ends = d.end["H1"]
    ks = np.linspace(LOOK, len(ends) - 1, 200).astype(int)
    print("zones same as original", sum(zones(d, ends[k]) == A.zones(d, ends[k], "H1", LOOK) for k in ks), "/", len(ks))
    t = pd.read_csv(sc.TAB / "dride103_scenes_bid.csv", comment="#", parse_dates=["gone_utc"])
    t = t[t.state == "触れ"].reset_index(drop=True)
    for i in np.linspace(0, len(t) - 1, 5).astype(int)[1:-1]:
        r = t.iloc[i]
        G = r.gone_utc
        c2 = read.v5.C(m1[m1.t < G].reset_index(drop=True), G)
        d2 = alias(read.prep(c2))
        k = int(np.searchsorted(d2.end["H1"], np.datetime64(G, "ns"), "left"))
        assert k == len(d2.end["H1"]) - 1
        sg = 1 if r.side == "買い" else -1
        same = [x for x in at_close(d2, k) if x["side"] == sg and abs(x["lo"] - r.band_lo) < 6e-4 and abs(x["hi"] - r.band_hi) < 6e-4]
        print("cut at", G, r.side, "same band:", bool(same), flush=True)


if __name__ == "__main__":
    {"month": month, "table": table, "check": check}[sys.argv[1]]()
