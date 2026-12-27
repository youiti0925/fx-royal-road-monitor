"""python -B count_ai.py [pics]  Second material (ai_fx). EXPERIMENT; rules in ../PREREG.md (addition)."""
from count import *

W = H1(); m = W.D.m
b = W.D.B["H4"]
def keep(tf):
    x = W.D.B[tf]
    ny = pd.DatetimeIndex(x["start"]).tz_localize("UTC").tz_convert("America/New_York")
    k = np.asarray(~((ny.dayofweek == 4) & (ny.hour >= 17)))
    return {n: v[k] for n, v in x.items()}, np.asarray(ny.hour)[k]
H4, NYH = keep("H4"); DY, _ = keep("D")
n = len(H4["c"]); C = pd.Series(H4["c"])
s20, s75 = C.rolling(20).mean().values, C.rolling(75).mean().values
e20 = C.ewm(span=20, adjust=False).mean().values
dc = pd.Series(DY["c"]); de = dc.ewm(span=20, adjust=False).mean()
jd = np.searchsorted(DY["end"], H4["end"], side="right") - 1          # last closed day
daily = {"D1": np.sign((dc - de).values)[jd], "D2": np.sign((de - de.shift(5)).values)[jd]}
year = np.zeros(n, int)
for y, (p, q) in own.YEARS.items():
    year[(H4["end"] >= np.datetime64(p)) & (H4["end"] < np.datetime64(q))] = y

B = Book.__new__(Book)
K = own.Walk(W.D); B.N = len(W.D.t); B.cache = {}
B.fm = np.searchsorted(W.D.t, H4["end"])
B.M = {}
for s in (1, -1):
    inn, out = (K.ask, K.bid) if s > 0 else (K.bid, K.ask)
    o, h, l, c = out
    B.M[s] = dict(fill=s * inn[0], o=s * o, h=s * (h if s > 0 else l), l=s * (l if s > 0 else h), c=s * c)


def trade(s, j):
    i = int(B.fm[j])
    if i >= B.N: return None
    return B.trade(s, j, B.M[s]["fill"][i] - 10 * PIP, None)      # 1:1 -> target = fill + 10 pips


def state(fast, filt, s):
    ok = s * (fast - s75) > 0
    return ok & (daily[filt] == s) if filt else ok


def signals(fast, filt):
    out = []
    for i in range(76, n):
        if not year[i]: continue
        for s in (1, -1):
            if s * (fast[i] - s75[i]) > 0 and s * (fast[i-1] - s75[i-1]) <= 0 and (not filt or daily[filt][i] == s):
                out.append((i, s))
    return out


ROWS = (("AI1 4H 20SMA/75SMA cross 10/10", s20, None), ("AI2 20EMA cross + daily D1", e20, "D1"), ("AI2 20EMA cross + daily D2", e20, "D2"))


def run():
    out, trades = [], []
    for name, fast, filt in ROWS:
        T = [(i, s, trade(s, i)) for i, s in signals(fast, filt)]
        for y in (1, 2):
            rng = np.random.default_rng(102 + y)
            got = [(i, s, r) for i, s, r in T if year[i] == y and r]
            tot = np.zeros(DRAWS); wins = np.zeros(DRAWS)
            for i, s, r in got:
                pool = np.flatnonzero(state(fast, filt, s) & (year == y) & (NYH == NYH[i]))
                val = np.array([q["pips"] for q in (trade(s, int(j)) for j in pool) if q])
                d = val[rng.integers(len(val), size=DRAWS)]; tot += d; wins += d > 0
            p = np.array([r["pips"] for *_, r in got]); k = len(p)
            seq = [r["pips"] for *_, r in sorted(got, key=lambda t: t[2]["k"])]
            cum = np.r_[0, np.cumsum(seq)]
            w, lo = p[p > 0], p[p <= 0]; a, z = own.YEARS[y]
            aw, al = w.mean() if len(w) else 0, -lo.mean() if len(lo) else 0
            out.append(dict(group="ai_fx", change="", entry=name, stop="10pips", early_exit="no", flat_filter="-", year=y, entries=k,
                            no_trade=sum(1 for i, s, r in T if year[i] == y and not r), wins=len(w), losses=len(lo),
                            win_pct=round(100 * len(w) / k, 1), breakeven_pct=round(100 * al / (aw + al), 1), pips=round(float(p.sum())),
                            yen=round(float(p.sum()) * 100), worst_pips=round(float(p.min())),
                            maxdd_pips=round(float((np.maximum.accumulate(cum) - cum).max())), per_week=round(k / ((z - a).days / 7), 2),
                            median_width_pips=10.0, early_exits=0, open_at_end=sum(r["how"] == "end" for *_, r in got),
                            rand_mean=round(float(tot.mean())), rand_p95=round(float(np.percentile(tot, 95))),
                            rand_p=round(float((tot >= p.sum() - 1e-9).mean()), 3), rand_win_pct=round(float(100 * wins.mean() / k), 1)))
        trades += [dict(row=name, year=int(year[i]), side=s, signal_close=pd.Timestamp(H4["end"][i]), pips=round(r["pips"], 1), exit=r["how"],
                        exit_time=pd.Timestamp(W.D.t[r["k"]])) for i, s, r in T if r]
    D = pd.DataFrame(out); D.to_csv(HERE / "tables/rows_ai_fx.csv", index=False)
    pd.DataFrame(trades).to_csv(HERE / "tables/trades_ai_fx.csv", index=False)
    pd.set_option("display.width", 300)
    print(D.drop(columns=["group", "change", "stop", "early_exit", "flat_filter"]).to_string(index=False))


def pics():
    from pics import draw, note, plt, OUT
    E = signals(s20, None); rng = np.random.default_rng(102)
    view = dict(start=H4["start"], S={1: dict(o=H4["o"], h=H4["h"], l=H4["l"], c=H4["c"], s20=s20, s75=s75)})
    from types import SimpleNamespace
    V = SimpleNamespace(**view)
    for num, k in enumerate(sorted(rng.choice(len(E), 4, replace=False)), 1):
        i, s = E[k]; mi = int(B.fm[i])
        px = max(K.ask[0][mi], K.bid[0][mi]) if s > 0 else K.bid[0][mi]
        fig, ax, a, b_ = draw(V, i, f"別の資料 場面{num}  {pd.Timestamp(H4['end'][i]):%Y-%m-%d %H時}  {'買い' if s > 0 else '売り'}(4時間足・線の交差・10pips)", "")
        N = b_ - a; lo, hi = ax.get_ylim(); span = (hi - lo) * 1.3; lo, hi = lo - span * .12, hi + span * .12; ax.set_ylim(lo, hi); span = hi - lo
        for price, col, label, dy in ((px + s * .10, "#4fd18b", "利確 10pips", s), (px, "#f2c200", "入る", 0), (px - s * .10, "#ff6b6b", "損切り 10pips", -s)):
            ax.plot([N - 1.5, N + 6], [price, price], color=col, lw=2)
            ax.text(N + 6.5, px + dy * span * .085, f"{label}\n{price:.3f}", color=col, fontsize=17, va="center")
        note(ax, f"20本の線が75本の線を{'上' if s > 0 else '下'}に抜けた(確定)", (N - 1, s20[i]), (N * .6, hi - span * .08 if s > 0 else lo + span * .08), BLUE)
        fig.savefig(OUT / f"ai_fx_entry_{num}.png", facecolor=BG); plt.close(fig)
    print("crosses", len(E))


if __name__ == "__main__":
    if sys.argv[1:] == ["pics"]:
        from pics import BG, BLUE
        globals().update(BG=BG, BLUE=BLUE)
        pics()
    else:
        run()
