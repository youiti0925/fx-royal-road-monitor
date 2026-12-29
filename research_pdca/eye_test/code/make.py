"""EXPERIMENT (実験). Blind pictures (../PREREG.md). python -B make.py [--key PATH]
Writes docs/research/round148/blind/blind_NNN.png and the secret key (outside the repo)."""
import argparse, io
from common import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import MultipleLocator
from PIL import Image
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

OUT = ROOT / "docs/research/round148/blind"
KEY = "/tmp/claude-0/s/297670254253/scratchpad/eye_test_key.csv"
N, APART = 120, 3
H4_BACK, H1_BACK, AHEAD = pd.Timedelta("56D"), pd.Timedelta("14D"), pd.Timedelta("14D")


def moments(m):
    """N decision times (H1 bar close, UTC), trading days (NY 17:00 roll) >= APART apart."""
    rng = np.random.default_rng(SEED)
    end = pd.DatetimeIndex(own.bars(m, "H1")["end"])
    ok = (end - H4_BACK >= T0) & (end <= T1 - pd.Timedelta("21D"))
    ok &= ~((end - H4_BACK < HOLE[1]) & (end + AHEAD > HOLE[0]))
    end = end[ok]
    ny = (end - pd.Timedelta("1h")).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    s = pd.Series(end, index=ny.normalize())
    s = s[s.index.dayofweek < 5]
    s = s[s.groupby(level=0).transform("size") >= 12]
    days = s.index.unique().sort_values()
    pick = np.sort(rng.choice(len(days) - (APART - 1) * (N - 1), N, replace=False)) + (APART - 1) * np.arange(N)
    T = [pd.Timestamp(rng.choice(s[s.index == days[i]].values)) for i in pick]
    order = rng.permutation(N)                      # picture number <-> time
    mirrored = rng.permutation(np.r_[np.ones(N // 2, bool), np.zeros(N - N // 2, bool)])
    return [(f"blind_{k+1:03d}", T[order[k]], bool(mirrored[k])) for k in range(N)], len(days)


def window(m, T, back, tf):
    a, b = np.searchsorted(m.t.values, [np.datetime64(T - back), np.datetime64(T)])
    d = own.bars(m.iloc[a:b], tf)                   # only M1 rows that started before T
    if tf == "H4":
        ny = pd.DatetimeIndex(d["start"]).tz_localize("UTC").tz_convert("America/New_York")
        keep = ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        d = {k: v[keep] for k, v in d.items()}
    return d


def panel(ax, d, unit, mir, per_day, step, title):
    o, h, l, c = (d[k] / unit for k in "ohlc")
    if mir:
        o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c
    n = len(c); k = np.arange(n); up = c >= o
    ax.vlines(k, l, h, color="#333", lw=.8, zorder=2)
    body = np.maximum(np.abs(c - o), .005)
    ax.bar(k[up], body[up], .7, np.minimum(o, c)[up], color="white", edgecolor="#222", lw=.6, zorder=3)
    ax.bar(k[~up], body[~up], .7, np.minimum(o, c)[~up], color="#333", edgecolor="#333", lw=.6, zorder=3)
    rg = h.max() - l.min()
    lo, hi = l.min() - .04 * rg, h.max() + .04 * rg
    ax.set_xlim(-2, n + 1); ax.set_ylim(lo, hi)
    ax.yaxis.set_minor_locator(MultipleLocator(.5))
    ax.yaxis.set_major_locator(MultipleLocator(1 if hi - lo <= 16 else 2 if hi - lo <= 32 else 5))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.1f}")
    ax.grid(axis="y", which="both", color="#cccccc", lw=.6); ax.set_axisbelow(True)
    days = [x for x in range(step, 100, step) if n - 1 - x * per_day >= 0]
    ax.set_xticks([n - 1 - x * per_day for x in days] + [n - 1], [f"−{x}日" for x in days] + ["0"])
    ax.tick_params(labelsize=11, labelright=True, right=True, which="major")
    ax.axvline(n - .5, color="#d00000", lw=1.5)
    ax.text(n - .5, 1.005, "今", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=15, color="#d00000")
    ax.text(0, 1.008, title, transform=ax.transAxes, ha="left", va="bottom", fontsize=13)


def draw(m, T, mir, pid, path):
    a = window(m, T, H4_BACK, "H4"); b = window(m, T, H1_BACK, "H1")
    last = float(b["c"][-1]); assert a["c"][-1] == last
    unit = last / 100
    fig = plt.figure(figsize=(14, 9), dpi=100)
    fig.text(.5, .993, "【実験】観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=13, color="#a00000")
    fig.text(.01, .993, pid, ha="left", va="top", fontsize=13)
    panel(fig.add_axes([.045, .545, .91, .385]), a, unit, mir, 6, 5, "4時間足（8週間）　今の値段 = 100.00　目盛りの細い線は 0.5 ごと")
    panel(fig.add_axes([.045, .045, .91, .425]), b, unit, mir, 24, 1, "1時間足（2週間）　日数は「今」から何営業日前か")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", metadata={"Software": None}); plt.close(fig)
    buf.seek(0)
    Image.open(buf).convert("RGB").quantize(48, dither=Image.Dither.NONE).save(path, optimize=True)
    return unit, last


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--key", default=KEY); args = ap.parse_args()
    m = load()
    gap = m.t.diff()
    print("data", m.t.min(), "->", m.t.max(), "| gaps > 4 days:", [(str(m.t[i-1]), str(m.t[i])) for i in gap[gap > pd.Timedelta("4D")].index])
    L, ndays = moments(m)
    rows = []
    for pid, T, mir in L:
        unit, last = draw(m, T, mir, pid, OUT / f"{pid}.png")
        rows.append(dict(id=pid, time_utc=str(T), mirrored=int(mir), price_per_unit=repr(unit), last_close=last))
    pd.DataFrame(rows).to_csv(args.key, index=False)
    sizes = [p.stat().st_size for p in OUT.glob("blind_*.png")]
    print("eligible trading days", ndays, "| pictures", len(sizes), "| max bytes", max(sizes), "| total MB", round(sum(sizes) / 1e6, 1), "| mirrored", sum(r["mirrored"] for r in rows))


if __name__ == "__main__":
    main()
