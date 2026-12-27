"""越えられた4時間足の線の絵。乱数で選ぶ(良い例を選ばない)。判断の足まで。使い方: python pic.py 作業フォルダ"""
from mine import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
jp = [f.name for f in fm.fontManager.ttflist if any(k in f.name for k in ("CJK", "IPA", "Noto Sans JP", "TakaoP"))]; plt.rcParams["font.family"] = jp[:1] or ["DejaVu Sans"]
W = World(sys.argv[1]); t = pd.read_pickle(Path(sys.argv[1]) / "my_大4h.pkl"); q = t[t.my_slant_htf_value.notna() & (t.my_slant_htf == 0)].drop_duplicates(["side", "opp"]); q = q.iloc[np.sort(np.random.default_rng(11).choice(len(q), 3, replace=False))]
fig, ax = plt.subplots(3, 1, figsize=(10, 13))
for p, x in zip(ax, q.itertuples()):
    s = 1 if x.side == "long" else -1; H = W.V[s, "H4"]; n = int(np.searchsorted(H.end, W.F["M15"].end[int(x.i)], side="right")); c = [z for z in W.lines(s, "H4", n, 1) if len(z["mid"]) + len(z["late"]) >= 2]; u = max(c, key=lambda z: (abs(z["g"]), -z["b"])); r = np.arange(max(0, n - 250), n); f = W.F["H4"]
    p.vlines(r, f.l[r], f.h[r], color="#999", lw=1); z = np.arange(u["a"], n); y = lambda v: s * (v["ya"] + v["g"] * (z - v["a"])); p.plot(z, y(u), color="#d1670c", lw=2, label="残した線(一番急)"); p.plot([u["a"], u["b"]], [s * H.l[u["a"]], s * H.l[u["b"]]], "s", color="#d1670c", ms=8, mfc="none")
    k = [i for i in range(u["a"] + 1, n) if H.c[i] < u["ya"] + u["g"] * (i - u["a"])]; p.axvline(k[0], color="#c0392b", ls=":", label="終値が初めて割った所"); p.axhline(s * s * x.entry if s > 0 else x.entry, color="k", lw=1, label="入る値段")
    g = [v for v in c if v["now"] <= s * x.entry]
    if g: p.plot(z, y(max(g, key=lambda v: abs(v["g"]))), color="#2c6fbb", lw=1.5, ls="--", label="まだ支えている中で一番急な線")
    p.set_title(f"{'買い' if s > 0 else '売り'}  判断 {x.time}(世界標準時)  4時間足  最初に割ってから {n - 1 - k[0]} 本"); p.legend(fontsize=9); p.set_xticks([])
plt.tight_layout(); plt.savefig(HERE / "crossed.png", dpi=80)
