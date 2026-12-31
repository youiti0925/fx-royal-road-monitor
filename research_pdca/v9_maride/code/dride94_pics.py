"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride93 と同じ波を使い、場面の時刻を「はっきり離れた後、1分足が初めて帯の手前の端に触れた分」にする(1分足の Bid だけで決める)。売買の線は描かない。勝ち負けは計算しない。
注意: 波そのものは、触れた後の足まで見て決まる k36_v5=○ の行から取っている(触れた時点では分からない選び方)。
  python -B research_pdca/v9_maride/code/dride94_pics.py 最初 最後   (作る組の中の番号。0 6 で W001〜W006)"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride93_pics as p93  # noqa: E402

DOC = sc.ROOT / "docs/research/v9_maride/dride94"


def scenes(one):
    w = pd.read_csv(sc.TAB / "dride93_scenes.csv", comment="#", parse_dates=["time_utc", "gone_utc"])
    w = w.sort_values(["time_utc", "side", "band_lo", "id"]).reset_index(drop=True)
    h1end = one.resample("60min").agg(sc.AGG).dropna().index + sc.H
    t, hi_, lo_ = one.index, one.High.to_numpy(), one.Low.to_numpy()
    out = []
    for n, r in enumerate(w.itertuples(), 1):
        buy = r.side == "買い"
        a = t.searchsorted(r.gone_utc)  # 離れた足が閉じた後の最初の分
        hit = np.flatnonzero(lo_[a:] <= r.band_hi + sc.EPS) if buy else np.flatnonzero(hi_[a:] >= r.band_lo - sc.EPS)
        row = dict(wave=n, side=r.side, band_lo=r.band_lo, band_hi=r.band_hi, gone_utc=r.gone_utc, state="触れ無し")
        if len(hit):
            k = a + hit[0]
            T = t[k]
            g = t.searchsorted(r.gone_utc - sc.H)  # 離れた足の始まり
            far = (hi_[g:k].max() - r.band_hi) if buy else (r.band_lo - lo_[g:k].min())
            prev = one.iloc[t.searchsorted(T - 30 * sc.M):k]
            f5 = one.iloc[t.searchsorted(T - 6 * sc.H):k].resample("5min").agg(sc.AGG).dropna()
            f5 = f5[f5.index + 5 * sc.M <= T].iloc[-3:]
            row.update(state="触れ" if h1end.searchsorted(T, "right") >= 96 else "外す(1時間足96本不足)", far_pips=round(far * 100, 1), touch_utc=T,
                       minutes=int((T - r.gone_utc) / sc.M), range30_pips=round((prev.High.max() - prev.Low.min()) * 100, 1),
                       m5_dirs="".join("上" if c > o else "下" if c < o else "同" for o, c in zip(f5.Open, f5.Close)))
        out.append(row)
    d = pd.DataFrame(out)
    d["group"], d["name"] = "", ""
    use = d[d.state == "触れ"].sort_values(["touch_utc", "wave"]).index
    d.loc[use[::2], "group"] = "作る組"
    d.loc[use[1::2], "group"] = "確かめる組"
    d.loc[use[::2], "name"] = [f"W{i + 1:03d}" for i in range(len(use[::2]))]
    d["minutes"] = d.minutes.astype("Int64")
    cols = ["group", "name", "wave", "side", "band_lo", "band_hi", "gone_utc", "far_pips", "touch_utc", "minutes", "range30_pips", "m5_dirs", "state"]
    d = d.sort_values(["touch_utc", "wave"])[cols]
    with open(sc.TAB / "dride94_scenes.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Waves of dride93; time = first 1-min Bid touch of the near band edge after departure. Waves come from k36_v5=○ rows (decided with bars after the touch). No outcome columns.\n")
        d.to_csv(fh, index=False)
    return d.reset_index(drop=True)


def draw(q, one):
    T, lo, hi, H, M = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.H, sc.M
    buy = q.side == "買い"
    h1 = one[(one.index >= T - 40 * 24 * H) & (one.index < T)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= T].iloc[-96:]
    f5 = one[(one.index >= T - 4 * H) & (one.index < T + 4 * H)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < T + 120 * M)]
    fig, axes = plt.subplots(3, 1, figsize=(15, 14), dpi=90)
    fig.subplots_adjust(left=.03, right=.94, top=.91, bottom=.04, hspace=.22)
    p93.candles(axes[0], h1, None, lo, hi, 12, "%m/%d %H:%M")
    p93.candles(axes[1], f5, T.floor("5min"), lo, hi, 12, "%H:%M")
    p93.candles(axes[2], f1, T, lo, hi, 15, "%H:%M")
    start = q.gone_utc - H
    seen = start in h1.index
    if seen:
        i = h1.index.get_loc(start)
        axes[0].annotate("▲" if buy else "▼", (i, h1.Low.iat[i] if buy else h1.High.iat[i]), xytext=(0, -12 if buy else 12), textcoords="offset points",
                         ha="center", va="center", fontsize=15, color="black", zorder=5)
        y0, y1 = axes[0].get_ylim()
        axes[0].set_ylim(y0 - (y1 - y0) * .06, y1 + (y1 - y0) * .06)
    mark = f"{'▲' if buy else '▼'} = はっきり離れた足" if seen else "離れた足は 96 本より前"
    for ax, title in zip(axes, (f"1時間足 {len(h1)}本(触れた時刻より前に閉じた足まで)  {mark}", "5分足 前4時間〜後4時間(点線 = 触れた足の手前)", "1分足 前60分〜後120分(点線 = 触れた分の手前)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    jst = T + 9 * H
    fig.text(.03, .968, f"{q['name']}  {q.side}   触れた時刻 {jst:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   離れた一番遠い所 {q.far_pips} pips   離れてから {q.minutes} 分", fontsize=13)
    fig.text(.03, .945, "後の動きまで描いた絵(作る組)", fontsize=14, color="#a00000")
    buf = io.BytesIO()
    fig.savefig(buf)
    plt.close(fig)
    path = DOC / f"{q['name']}.png"
    for n in (256, 128, 64, 32):
        buf.seek(0)
        Image.open(buf).convert("RGB").quantize(n).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    print(q["name"], T, q.side, "far", q.far_pips, "min", q.minutes, "KB", path.stat().st_size // 1000)


def main():
    m1, _ = sc.load()  # 2022-02-11 より前は使わない
    assert m1.index.max() < sc.END
    one = sc.side_px(m1, "Bid")
    d = scenes(one)
    x = d[d.state == "触れ"]
    print("waves", len(d), "|", d.state.value_counts().to_dict(), "|", d.group.value_counts().to_dict())
    print("minutes median", float(x.minutes.median()), "max", int(x.minutes.max()), ">2days", int((x.minutes > 2880).sum()), "| far median", float(x.far_pips.median()),
          "| side", x.side.value_counts().to_dict(), "| same minute+side", int(x.duplicated(["touch_utc", "side"]).sum()))
    DOC.mkdir(parents=True, exist_ok=True)
    make = d[d.group == "作る組"].reset_index(drop=True)
    for i in range(int(sys.argv[1]), min(int(sys.argv[2]), len(make))):
        draw(make.iloc[i], one)


if __name__ == "__main__":
    main()
