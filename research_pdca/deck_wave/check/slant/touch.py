"""first の線は、2つの端の間で何回触れているか。と、絵14枚の場面の値。使い方: python touch.py studyの出力 作業フォルダ"""
from mk import *
G, TMP = sys.argv[1:3]; W = M.World(TMP)
def touches(L, q, t, w, sep=3):
    """端から3本より離れた足で、高値が線の ATR×w 以内に来た所。3本以内に続く物は1回。"""
    i = np.arange(q + sep, t - sep + 1); 
    if not len(i): return 0
    y = L.h[q] + (L.h[t] - L.h[q]) / (t - q) * (i - q); k = i[L.h[i] >= y - w * L.a[i]]; return int(1 + (np.diff(k) > sep).sum()) if len(k) else 0
def table(name, L, items):
    for w in (.6, .3, .1): v = np.array([touches(L[s], q, t, w) for s, q, t in items]); print("  ", name, "幅 ATR×", w, "数", len(v), "0回", int((v == 0).sum()), "1回", int((v == 1).sum()), "2回以上", int((v >= 2).sum()), f"→ 2回より少ない {(v < 2).mean():.0%}")
for ht, lt in BIG:
    fun = [set() for _ in range(4)]; S = {s: Side(W, ht, lt, s) for s in (1, -1)}; ds = [slant(S[s], fun) for s in (1, -1)]; L = {s: S[s].L for s in S}; table(f"{ht}>{lt} 全部の線", L, sorted(fun[0])); table("   抜けた線", L, sorted({k[:3] for k in fun[1]}))
    d = pd.concat(ds); d = d[d.ok & (d.rr >= 2)].drop_duplicates(["side", "time"]); table("   入りの線(2倍以上)", L, [(1 if r.side == "long" else -1, r.a_i, r.b_i) for r in d.itertuples()])
g = pd.concat([pd.read_pickle(p) for p in Path(G).glob("slant/USDJPY_*_ltf.pkl")]); g = g[(g.period == 60) & (g.reading == "first") & (g.group == "A") & (g.pull_over == 0) & (g.news == 0) & (g.fall == 0) & (g.band == 0) & (g.rr_top >= 2)]
for lt, x in g.groupby(g.ladder.str.split(">").str[1]):
    L = {s: R.flip(W.F[lt], s) for s in (1, -1)}; x = x.drop_duplicates(["side", "time"]); table(f"入る足 {lt} の入り全部", L, [(1 if r.side == "long" else -1, r.a_i, r.b_i) for r in x.itertuples()])
