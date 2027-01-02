"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride95_bands の「離れた帯」から、同じ向きで重なりまだ触れていない帯がある物を捨て、離れた後に 1分足が初めて手前の端に触れた分を場面にする。
表(dride95_scenes.csv)と、作る組から時刻順に等間隔の 24 枚(空きの直後は外す)。売買の線は描かない。勝ち負けは計算しない。
  python -B research_pdca/v9_maride/code/dride95_pics.py 最初 最後   (24 枚の中の番号)"""
import io
import pickle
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

DOC = sc.ROOT / "docs/research/v9_maride/dride95"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dride95")


def scenes(one):
    months = [str(p) for p in pd.period_range("2022-02", "2024-01", freq="M")]
    raw = [r for m in months for r in pickle.loads((WORK / f"{m}.pkl").read_bytes())]
    raw.sort(key=lambda r: (r["gone"], r["tf"] != "H4", r["lo"], r["side"]))
    t, hi_, lo_ = one.index, one.High.to_numpy(), one.Low.to_numpy()
    h1end = one.resample("60min").agg(sc.AGG).dropna().index + sc.H
    kept, dropped = [], 0
    for r in raw:
        buy, G = r["side"] > 0, r["gone"]
        if any(x["side"] == r["side"] and r["lo"] <= x["hi"] + sc.EPS and r["hi"] >= x["lo"] - sc.EPS and (x["touch"] is None or x["touch"] >= G) for x in kept):
            dropped += 1
            continue
        a = t.searchsorted(G)
        hit = np.flatnonzero(lo_[a:] <= r["hi"] + sc.EPS) if buy else np.flatnonzero(hi_[a:] >= r["lo"] - sc.EPS)
        r.update(k=a + hit[0] if len(hit) else None, touch=t[a + hit[0]] if len(hit) else None)
        kept.append(r)
    out = []
    for n, r in enumerate(kept, 1):
        buy, G, lo, hi, k = r["side"] > 0, r["gone"], r["lo"], r["hi"], r["k"]
        row = dict(wave=n, side="買い" if buy else "売り", tf=r["tf"], band_lo=round(lo, 3), band_hi=round(hi, 3), width_pips=round((hi - lo) * 100, 1),
                   stops=r["stops"], break_utc=r["brk_t"], gone_utc=G, state="触れ無し")
        if k is not None:
            T = r["touch"]
            g = t.searchsorted(G - sc.H)
            far = (hi_[g:k].max() - hi) if buy else (lo - lo_[g:k].min())
            rng = {}
            for m in (10, 30):
                p = one.iloc[t.searchsorted(T - m * sc.M):k]
                rng[m] = round((p.High.max() - p.Low.min()) * 100, 1) if len(p) else np.nan
            row.update(state="触れ" if h1end.searchsorted(T, "right") >= 96 else "外す(1時間足96本不足)", touch_utc=T, minutes=int((T - G) / sc.M),
                       far_pips=round(far * 100, 1), range10_pips=rng[10], range30_pips=rng[30], after_gap="空きの直後" if T - t[k - 1] >= 30 * sc.M else "")
        out.append(row)
    d = pd.DataFrame(out)
    x = d[d.state == "触れ"]
    d["same_minute"] = ""
    d.loc[x.index[x.duplicated(["touch_utc", "side"], keep=False)], "same_minute"] = "重なり"
    d["group"], d["name"] = "", ""
    use = x.sort_values(["touch_utc", "wave"]).index
    d.loc[use[::2], "group"] = "作る組"
    d.loc[use[1::2], "group"] = "確かめる組"
    pool = d.loc[use[::2]]
    pool = pool[pool.after_gap != "空きの直後"]
    pick = pool.index[np.round(np.linspace(0, len(pool) - 1, 24)).astype(int)]
    d.loc[pick, "name"] = [f"V{i + 1:03d}" for i in range(24)]
    d["minutes"] = d.minutes.astype("Int64")
    cols = ["group", "name", "wave", "side", "tf", "band_lo", "band_hi", "width_pips", "stops", "break_utc", "gone_utc", "touch_utc", "minutes",
            "far_pips", "range10_pips", "range30_pips", "after_gap", "same_minute", "state"]
    d = d.sort_values(["touch_utc", "wave"])[cols].reset_index(drop=True)
    with open(sc.TAB / "dride95_scenes.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. v7 bands rebuilt at each H1 close (data up to then only), recorded on the first clear-departure bar; "
                 "overlapping untouched same-side bands dropped; scene = first 1-min Bid touch of near edge. No outcome columns.\n")
        d.to_csv(fh, index=False)
    y = d[d.state == "触れ"]
    make = y[y.group == "作る組"]
    print("departures raw", len(raw), "| dropped overlap", dropped, "| kept", len(kept), "|", d.state.value_counts().to_dict())
    print("touch", len(y), "| make", len(make), "| check", int((y.group == "確かめる組").sum()), "| after gap", int((y.after_gap != "").sum()), "(make", int((make.after_gap != "").sum()), ")",
          "| same minute rows", int((y.same_minute != "").sum()), "| side", y.side.value_counts().to_dict(), "| tf", y.tf.value_counts().to_dict())
    print("minutes median", float(y.minutes.median()), "90%", float(y.minutes.quantile(.9)), "max", int(y.minutes.max()), "| far median", float(y.far_pips.median()), "| width median", float(y.width_pips.median()))
    return d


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
    fig.text(.03, .968, f"{q['name']}  {q.side}   触れた時刻 {jst:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   離れた一番遠い所 {q.far_pips} pips   離れてから {q.minutes} 分   触れる前 10 分の値幅 {q.range10_pips} pips", fontsize=12)
    fig.text(.03, .945, f"後の動きまで描いた絵(作る組)      帯の足 {q.tf}・幅 {q.width_pips} pips・抜ける前の止め {q.stops} 回", fontsize=14, color="#a00000")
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
    DOC.mkdir(parents=True, exist_ok=True)
    pics = d[d["name"] != ""].sort_values("name").reset_index(drop=True)
    for i in range(int(sys.argv[1]), min(int(sys.argv[2]), len(pics))):
        draw(pics.iloc[i], one)


if __name__ == "__main__":
    main()
