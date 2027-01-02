"""実験・観測専用 / READY通知不可 / 売買未使用。所有者 M761「何種類かの周期が複合化されてるのかな」
ドル円 5 分足(2022-02-11〜2024-01-31)。(1) 周期の強さ:30 分〜5 日の周期のどれかが、上げ下げをくじ引きにした足より強いか。
(2) 3 日分に 5 つの周期(長さ・高さ・ずれは自由)を重ねて合わせ、次の 1 日へのばす。過去にどれだけ似るか・先の向きが当たるかを、くじ引きの足と並べる。勝ち負けは無い。
数字(3 日・5 つ・1 日・30 分〜5 日)は AI の仮。python -B wave_mix_by_designer.py test|pic"""
import glob, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; o = []
for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
    d = pd.read_csv(f, usecols=["DateTime", "BidClose"]); d["DateTime"] = pd.to_datetime(d["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); o.append(d[(d.DateTime >= "2022-02-11") & (d.DateTime < "2024-02-01")])
s = pd.concat(o).drop_duplicates("DateTime").set_index("DateTime").BidClose.sort_index(); c = s.resample("5min").last().dropna(); r = c.diff().fillna(0).values; slot = (c.index.hour * 12 + c.index.minute // 5).values; N, M, K = 864, 288, 5
def fake(g):
    y = r.copy()
    for k in range(288): ix = np.where(slot == k)[0]; y[ix] = y[ix][g.permutation(len(ix))]
    return c.iloc[0] + np.cumsum(y * g.choice([-1, 1], len(y)))
T = np.arange(N + M); P = np.unique(np.round(np.geomspace(6, 2 * N, 160)).astype(int)); B = np.stack([np.exp(2j * np.pi * T / p) for p in P])
def fit(x):
    """3 日分 x に直線 1 本 + 周期 5 つを、残りを一番減らす順に足して合わせる -> 4 日分の値"""
    cols = [np.ones(N + M), T / N]; rest = x - x.mean(); used = []
    for _ in range(K):
        A = np.stack(cols, 1); w = np.linalg.lstsq(A[:N], x, rcond=None)[0]; rest = x - A[:N] @ w
        pw = np.abs(B[:, :N] @ rest); pw[[i for i, p in enumerate(P) if any(abs(np.log(p / q)) < .15 for q in used)]] = 0
        p = P[int(pw.argmax())]; used.append(p); cols += [np.cos(2 * np.pi * T / p), np.sin(2 * np.pi * T / p)]
    A = np.stack(cols, 1); w = np.linalg.lstsq(A[:N], x, rcond=None)[0]; return A @ w, used
def score(x, starts):
    ok = []; r2 = []
    for i in starts:
        a = x[i:i + N + M] - x[i]; f, _u = fit(a[:N]); r2.append(1 - np.var(a[:N] - f[:N]) / np.var(a[:N])); ok.append([np.sign(f[N - 1 + h] - f[N - 1]) == np.sign(a[N - 1 + h] - a[N - 1]) for h in (12, 48, 96, 287)])
    return np.median(r2), np.mean(ok, 0)
def spec(y):
    y = y - y.mean(); n = len(y); F = np.abs(np.fft.rfft(y)) ** 2; q = np.fft.rfftfreq(n); u = (q > 1 / 1440) & (q < 1 / 6); F = F[u]; q = q[u]
    med = pd.Series(F).rolling(401, center=True, min_periods=50).mean().values; z = F / med; i = int(z.argmax()); return z[i], 1 / q[i] / 12
if __name__ == "__main__" and sys.argv[1] == "test":
    st = np.arange(0, len(c) - N - M, 288); print("窓", len(st)); a = score(c.values, st); print("本物  似ている度合い %.2f  向きが当たる 1時間 %.3f 4時間 %.3f 8時間 %.3f 1日 %.3f" % (a[0], *a[1]))
    G = [score(fake(np.random.default_rng(k)), st) for k in range(8)]; print("くじ引き 8 本 似ている度合い %.2f" % np.mean([g[0] for g in G]), "向き まん中", np.mean([g[1] for g in G], 0).round(3), "幅", np.min([g[1] for g in G], 0).round(3), np.max([g[1] for g in G], 0).round(3))
    y = r / pd.Series(np.abs(r)).groupby(slot).transform("mean").values; print("一番強い周期 本物 強さ %.1f 長さ %.2f 時間" % spec(y))
    Z = []
    for k in range(200): Z.append(spec(y * np.random.default_rng(k).choice([-1, 1], len(y)))[0])
    print("くじ引き 200 本の一番強い物 まん中 %.1f 95%% %.1f 一番上 %.1f" % (np.median(Z), np.quantile(Z, .95), max(Z)))
if __name__ == "__main__" and sys.argv[1] == "pic":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    for f in fm.findSystemFonts():
        if "gothic" in f.lower() or "cjk" in f.lower(): fm.fontManager.addfont(f); plt.rcParams["font.family"] = fm.FontProperties(fname=f).get_name(); break
    fig, ax = plt.subplots(2, 2, figsize=(13, 8.4), dpi=100); pick = np.random.default_rng(761).choice(np.arange(0, len(c) - N - M, 288), 4, replace=False)
    for a, i in zip(ax.flat, pick):
        x = (c.values[i:i + N + M] - c.values[i]) * 100; f, u = fit(x[:N]); a.axvspan(N, N + M, color="#fff1dc"); a.plot(x, color="#24527a", lw=1.5, label="本物のドル円"); a.plot(f, color="#d9822b", lw=1.7, label="5 つの周期を重ねた線"); a.axvline(N, color="k", lw=1)
        a.set_xticks([0, 288, 576, 864, 1152]); a.set_xticklabels(["始まり", "1日後", "2日後", "3日後", "4日後"]); a.grid(alpha=.3); a.set_title(f"{c.index[i] + pd.Timedelta('9h'):%Y-%m-%d} から", fontsize=13); lo, hi = min(x.min(), f.min()), max(x.max(), f.max()); a.set_ylim(lo - .05 * (hi - lo), hi + .18 * (hi - lo)); a.text(N + 12, hi + .08 * (hi - lo), "この先は知らない", fontsize=11); a.set_ylabel("pips", labelpad=2)
    ax[0, 0].legend(loc="upper left", fontsize=11); fig.suptitle("周期を 5 つ重ねると、過去の 3 日はそっくりに描ける。でも次の 1 日は当たらない", fontsize=17)
    fig.text(.5, .005, "実験・観測専用 / READY通知不可 / 売買未使用。5 分足の終値。4 つの場所は乱数で選んだ", ha="center", fontsize=10); plt.tight_layout(rect=(0, .02, 1, .97)); p = R / "docs/research/v7_scenes/wave_why/WAVE_03_v2.png"; assert not p.exists(); fig.savefig(p)
