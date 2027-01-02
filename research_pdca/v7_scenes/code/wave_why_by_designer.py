"""実験・観測専用 / READY通知不可 / 売買未使用。所有者 M760「ある程度周期的な波あるように見えるよね。なんで起こると思う?」
ドル円 5 分足(2022-02-11〜2024-01-31)の波の間隔を、同じ時刻どうしで日を入れ替え・向きをでたらめにした足と比べる。勝ち負けは無い。"""
import glob
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
R = Path(__file__).resolve().parents[3]
for f in fm.findSystemFonts():
    if "gothic" in f.lower() or "cjk" in f.lower(): fm.fontManager.addfont(f); plt.rcParams["font.family"] = fm.FontProperties(fname=f).get_name(); break
o = []
for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
    d = pd.read_csv(f, usecols=["DateTime", "BidClose"]); d["DateTime"] = pd.to_datetime(d["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); o.append(d[(d.DateTime >= "2022-02-11") & (d.DateTime < "2024-02-01")])
s = pd.concat(o).drop_duplicates("DateTime").set_index("DateTime").BidClose.sort_index(); c = s.resample("5min").last().dropna(); r = c.diff().fillna(0); slot = (c.index.hour * 12 + c.index.minute // 5).values
rng = np.random.default_rng(760)
def fake():
    y = r.values.copy()
    for k in range(288): ix = np.where(slot == k)[0]; y[ix] = y[ix][rng.permutation(len(ix))]
    return c.iloc[0] + np.cumsum(y * rng.choice([-1, 1], len(y)))
n = 288 * 3; real = int(rng.integers(0, 4)); fig, ax = plt.subplots(2, 2, figsize=(13, 8), dpi=100)
for k, a in enumerate(ax.flat):
    x = c.values if k == real else fake(); i = int(rng.integers(0, len(x) - n)); a.plot((x[i:i + n] - x[i]) * 100, lw=1.3, color="#24527a"); a.set_title("アイウエ"[k], fontsize=18); a.set_xticks([0, 288, 576, 864]); a.set_xticklabels(["始まり", "1日後", "2日後", "3日後"]); a.set_ylabel("始まりからの動き(pips)"); a.grid(alpha=.3)
fig.suptitle("本物のドル円は 1 つだけ。残り 3 つは、上げ下げをくじ引きで決めた作り物", fontsize=18); fig.text(.5, .005, "実験・観測専用。5 分足の終値、3 日分。場所は乱数で選んだ", ha="center", fontsize=10); plt.tight_layout(rect=(0, .02, 1, .97)); fig.savefig(R / "docs/research/v7_scenes/wave_why/WAVE_01.png") if not (R / "docs/research/v7_scenes/wave_why/WAVE_01.png").exists() else None; plt.close(fig)
g = (s.resample("1h").max() - s.resample("1h").min()).dropna() * 100; w = g.groupby((g.index.hour + 9) % 24).median()
order = [(7 + k) % 24 for k in range(24)]; fig, a = plt.subplots(figsize=(13, 5.2), dpi=100); hot = {9, 10, 15, 16, 17, 21, 22, 23, 0}
a.bar(range(24), [w[h] for h in order], color=["#d9822b" if h in hot else "#9db4c8" for h in order]); a.set_xticks(range(24)); a.set_xticklabels([f"{h}時" for h in order]); a.set_ylabel("1 時間の値幅(pips、まん中)")
for x0, t in ((2.5, "東京"), (9, "ロンドン"), (15.5, "ニューヨーク")): a.text(x0, 31, t, ha="center", fontsize=15)
a.set_ylim(0, 34); a.set_title("本物の周期はこれ:動く大きさは、毎日同じ時刻に大きくなる(日本時間)", fontsize=17); fig.text(.5, .005, "実験・観測専用。ドル円 2022-02-11〜2024-01-31。夏時間と冬時間は分けていない", ha="center", fontsize=10); plt.tight_layout(rect=(0, .03, 1, 1)); fig.savefig(R / "docs/research/v7_scenes/wave_why/WAVE_02_v2.png")
print("本物", "アイウエ"[real], w.round(1).to_dict())
