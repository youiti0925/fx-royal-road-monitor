"""checker: (A) 抽出の再現 (B) 全294件の座標を元データと照合"""
import pickle, sys, numpy as np, pandas as pd
sys.path.insert(0, "/tmp/claude-0/s/297670254253/scratchpad/visual_check")
import build
from build import ROOT, OUT, SCR, LEVEL, LINE
B = pickle.load(open(SCR / "bundle.pkl", "rb")); s = B["samples"]
csv = pd.read_csv(OUT / "samples.csv")
# A
s2 = build.sample()
print("A resample identical ids:", list(s2.id) == list(s.id) == list(csv.trigger_id), len(s2))
print("A win/loss per cell:", s.groupby(["dataset","kind","tf","win"]).size().value_counts().to_dict())
# raw price
def raw(p):
    d = pd.read_csv(p); t = pd.to_datetime(d.t_utc, utc=True).dt.tz_localize(None).values.astype("datetime64[s]").astype("int64")
    return t, d.open.values, d.high.values, d.low.values, d.close.values
R = {"H1": raw(build.H1CSV), "M5": raw(build.M5CSV)}
SEC = {"M5": 300, "M15": 900, "H1": 3600}
bad = []
def chk(cond, msg):
    if not cond: bad.append(msg)
# bars vs raw
for (ds, tf), (t, o, h, l, c) in B["bars"].items():
    rt, ro, rh, rl, rc = R["H1" if tf == "H1" else "M5"]
    if tf != "M15":
        idx = np.searchsorted(rt, t); ok = (rt[idx] == t).all() and np.allclose(ro[idx], o) and np.allclose(rh[idx], h) and np.allclose(rl[idx], l) and np.allclose(rc[idx], c)
    else:
        df = pd.DataFrame(dict(t=rt, o=ro, h=rh, l=rl, c=rc)); df = df[df.t <= t[-1] + 899]
        g = df.groupby(df.t // 900 * 900).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
        g = g.reindex(t); ok = np.allclose(g.o, o) and np.allclose(g.h, h) and np.allclose(g.l, l) and np.allclose(g.c, c)
    print("bars==raw csv", ds, tf, len(t), ok, "last bar", pd.Timestamp(t[-1], unit="s"))
pip = 1e-4
stats = dict(n=0, exit_in_window=0, at_open_like=0)
for r in s.to_dict("records"):
    g = B["geo"][(r["dataset"], r["id"])]; tf = r["tf"]; k = int(r["k"]); id_ = r["id"]
    t, o, h, l, c = B["bars"][(r["dataset"], tf)]
    stats["n"] += 1
    chk(t[k] + SEC[tf] == r["t_close_k"], f"{id_} t_close")
    chk(r["entry_t"] >= r["t_close_k"], f"{id_} entry before close")
    # entry = next sim bar open (sim tf: H1 for p_h1, M5 otherwise)
    st, so, sh, sl, sc = R["H1" if r["dataset"] == "c2_p_h1" else "M5"]
    e = np.searchsorted(st, r["entry_t"]); chk(st[e] == r["entry_t"], f"{id_} entry_t not a bar")
    chk(e == np.searchsorted(st, r["t_close_k"]), f"{id_} entry not first bar after trigger")
    d = (r["entry"] - so[e]) / pip
    if r["side"] == "LONG": chk(any(abs(d - x) < 1e-6 for x in (0.8, 1.2, 2.7)), f"{id_} long entry-open {d}")
    else: chk(abs(d + 0.2) < 1e-6, f"{id_} short entry-open {d}")
    # chart entry marker bar == k+1
    ei = int(np.searchsorted(t, r["entry_t"], side="right") - 1)
    chk(ei == k + 1, f"{id_} entry marker bar {ei} != k+1")
    N = 20 if r["dataset"] == "c2_p_h1" else 10
    sg = 1 if r["side"] == "LONG" else -1
    chk(abs(r["exit_stop"] - (r["entry"] - sg * N * pip)) < 1e-9, f"{id_} stop")
    chk(abs(r["target"] - (r["entry"] + sg * N * pip)) < 1e-9, f"{id_} target")
    chk(r["exit_t"] > r["entry_t"], f"{id_} exit_t")
    if r["outcome"] == "TARGET": chk(abs(r["exit"] - r["target"]) < 1e-9, f"{id_} exit!=target")
    xi = int(np.searchsorted(t, r["exit_t"] - 1, side="right") - 1)
    stats["exit_in_window"] += xi <= min(len(t) - 1, k + 40)
    if xi <= len(t) - 1:
        lo_, hi_ = l[xi] - 3.5 * pip, h[xi] + 3.5 * pip
        if not (lo_ <= r["exit"] <= hi_):
            stats["at_open_like"] += 1
            chk(xi + 1 < len(t) and l[xi + 1] - 3.5 * pip <= r["exit"] <= h[xi + 1] + 3.5 * pip, f"{id_} exit price not in exit bar or next ({r['outcome']})")
    chk((r["win"] and r["r"] > 0) or (not r["win"] and r["r"] <= 0), f"{id_} win flag")
    for kk in ("b1_k", "break_k", "retest_k", "created_k", "made_k", "conf_k"):
        if g.get(kk) is not None: chk(g[kk] <= k, f"{id_} {kk}={g[kk]} > k")
    if g["type"] == "level":
        chk(abs(g["price"] - r["level_price"]) < 1e-9, f"{id_} level price")
        if g["level_type"].startswith("sw_"):
            chk(int(g["anchor"].split(":")[1]) < r["t_close_k"], f"{id_} sw anchor after trigger")
    elif g["type"] == "line":
        chk(g["i0"] < g["i1"] <= g["made_k"] <= k, f"{id_} anchors order {g['i0']},{g['i1']},{g['made_k']},{k}")
        chk(abs(g["p_ref"] + g["slope"] * (k - g["i_ref"]) - r["level_price"]) < 1e-9, f"{id_} line price at k")
        src = h if g["kind"] == "HIGH" else l
        for i in (g["i0"], g["i1"]):
            pv = g["p_ref"] + g["slope"] * (i - g["i_ref"])
            if abs(pv - src[i]) > 1e-9: bad.append(f"{id_} anchor {i} line {pv:.6f} vs bar {'high' if g['kind']=='HIGH' else 'low'} {src[i]:.6f} (diff {(pv-src[i])/pip:.2f}p)")
        chk(r["object_id"].split("#")[0].split("|")[-2:] == [str(g["i0"]), str(g["i1"])], f"{id_} id anchors")
        if "channel" in g:
            chk(g["channel"]["a"] <= k, f"{id_} channel a")
            for (ir, pr, sl_, i0, i1) in g["channel"]["lines"]: chk(i0 < i1 <= k - 1, f"{id_} channel anchors")
    elif g["type"] == "pattern":
        chk(abs(g["neck"] - r["level_price"]) < 1e-9, f"{id_} neck")
        top = r["side"] == "SHORT"
        for i, p in g["peaks"]: chk(i <= g["conf_k"] and abs(p - (h if top else l)[i]) < 1e-9, f"{id_} peak {i}")
        for i, p in g["valleys"]: chk(i <= g["conf_k"] and abs(p - (l if top else h)[i]) < 1e-9, f"{id_} valley {i}")
        vs = [p for _, p in g["valleys"]]
        chk(len(vs) > 0 and any(abs(p - g["neck"]) < 1e-9 for p in vs), f"{id_} neck not a valley {g['pn_type']} n_peaks {len(g['peaks'])} valleys {len(vs)}")
        want = {"DOUBLE": 2, "TRIPLE": 3, "HS": 3, "IHS": 3}[g["pn_type"].split("_")[0]]
        chk(len(g["peaks"]) == want, f"{id_} peaks {len(g['peaks'])} != {want}")
    else:
        cs = pd.Series(c[:k + 1]); s20 = cs.rolling(20).mean().iloc[-1]; s50 = cs.rolling(50).mean().iloc[-1]
        chk(abs(s20 - g["vals"]["sma20"]) < 1e-9 and abs(s50 - g["vals"]["sma50"]) < 1e-9, f"{id_} sma")
print(stats); print("problems", len(bad)); [print(" ", x) for x in bad[:60]]
