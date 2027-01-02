"""30 blind scenes for the owner's own judgement. No lines, no names, no later bars, no outcome computed.
Half: detector proposals already used in discovery. Half: random active-hour moments. Data 2022-01 to 2025-06 only."""
import base64, io, json
from pathlib import Path
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = Path("/home/user/fx-royal-road-monitor"); W = R / "research_pdca/owner_eye"
rng = np.random.default_rng(2026122401); PAIRS = ["USDJPY", "EURUSD", "GBPUSD", "AUDUSD", "EURJPY"]; END = pd.Timestamp("2025-07-01")
def load(p):
    d = pd.concat(pd.read_csv(R / f"data/ohlc/fxcm_m1/{p}_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"]) for y in range(2022, 2026))
    d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); d.columns = list("ohlc")
    d = d[~d.index.duplicated()].sort_index(); return d[d.index < END]
def bars(m, t, mins, n):
    """Candles counted back from t, so the last one is complete and ends at t. Uses only minutes before t."""
    x = m[(m.index < t) & (m.index >= t - pd.Timedelta(minutes=mins * n * 2) - pd.Timedelta(days=5))]
    k = ((t - x.index - pd.Timedelta(minutes=1)) // pd.Timedelta(minutes=mins)).to_numpy()
    g = x.groupby(-k).agg({"o": "first", "h": "max", "l": "min", "c": "last"}).tail(n)
    assert x.index.max() < t and len(g) == n; return g
def draw(m, t):
    f, ax = plt.subplots(2, 1, figsize=(7.2, 9.6), dpi=130)
    for a, (mins, n) in zip(ax, ((240, 110), (15, 110))):
        g = bars(m, t, mins, n)
        for i, (o, h, l, c) in enumerate(g.itertuples(index=False)):
            col = "#1a9850" if c >= o else "#d73027"; a.plot([i, i], [l, h], color=col, lw=1)
            a.bar(i, max(abs(c - o), (g.h.max() - g.l.min()) * .001), .7, min(o, c), color=col)
        a.axhline(g.c.iloc[-1], color="#555", lw=.7, ls=":"); a.set_xlim(-1, n + 4); a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values(): s.set_color("#ccc")
    f.tight_layout(pad=.4, h_pad=1.2); b = io.BytesIO(); f.savefig(b, format="png", metadata={"Software": None}); plt.close(f); return b.getvalue()
M = {p: load(p) for p in PAIRS}; K = pd.read_csv(R / "research_pdca/imgcontext/key/key.csv"); K = K[(K.is_dup == 0) & K.tf.isin(["M15", "H1"])]
rows = []
def ok(p, t): return all(r["pair"] != p or abs(r["t"] - t) > pd.Timedelta(days=5) for r in rows)
for p in PAIRS:
    for kind in ("pattern", "random"):
        cand = pd.to_datetime(K[K.pair == p].t_decision_utc).dt.tz_localize(None).tolist() if kind == "pattern" else \
            [pd.Timestamp("2022-03-01") + pd.Timedelta(minutes=15 * int(x)) for x in rng.integers(0, 116000, 400)]
        got = 0
        for i in rng.permutation(len(cand)):
            t = cand[i]
            if got == 3: break
            if t >= END or t.weekday() > 4 or not (0 <= t.hour < 15) or not ok(p, t): continue
            if (M[p].index[M[p].index < t].max() < t - pd.Timedelta(minutes=5)): continue
            try: bars(M[p], t, 240, 110)
            except AssertionError: continue
            rows.append(dict(pair=p, t=t, kind=kind)); got += 1
order = rng.permutation(len(rows)); rows = [rows[i] for i in order]; imgs = []
(W / "img").mkdir(exist_ok=True)
for n, r in enumerate(rows, 1):
    png = draw(M[r["pair"]], r["t"]); (W / f"img/s{n:02d}.png").write_bytes(png); imgs.append(base64.b64encode(png).decode())
pd.DataFrame([dict(scene=n, **r) for n, r in enumerate(rows, 1)]).to_csv(W / "key.csv", index=False)
html = (W / "template.html").read_text().replace("__IMGS__", json.dumps(imgs))
(R / "docs/research/owner_eye/quiz.html").write_text(html); print(len(rows), pd.DataFrame(rows).kind.value_counts().to_dict(), round(len(html) / 1e6, 1), "MB")
