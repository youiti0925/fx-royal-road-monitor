"""実験。観測専用 / READY通知不可 / 売買未使用。38B の降りた所の絵 24 回(答え合わせの後。結果を見た後の絵)。合計・割合は出さない。
tables/step_jb_exit_result.csv の 形=JB・理由=見込み から、id を並べ、最後の 20 場面(FINAL20B.md)を外して、乱数の種 20270103 で 24 回。
python3 -B step_jb_pics.py  -> docs/research/v7_scenes/step_jb/JB_001〜006.png(同じ名前があれば止まる)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent; FOLDER = CODE.parent; ROOT = FOLDER.parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "tests"))
import picture_gate  # noqa: E402
from test_last20 import reserved  # noqa: E402
import io
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image

sp = importlib.util.spec_from_file_location("jb_exit", CODE / "step_jb_exit.py"); X = importlib.util.module_from_spec(sp); sys.modules["jb_exit"] = X; sp.loader.exec_module(X)
S, B = X.S, X.B
OUT = ROOT / "docs/research/v7_scenes/step_jb"
JST = pd.Timedelta("9h")
jst = lambda t, f="%m/%d %H:%M": (pd.Timestamp(t) + JST).strftime(f)


def bars(df, rule):
    g = df.groupby(df.t.dt.floor(rule).values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    return g


def draw(ax, g, five, rule):
    for i, q in enumerate(g.itertuples()):
        col = "#d9453d" if q.c >= q.o else "#2f63c8"
        ax.plot([i, i], [q.l, q.h], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((i - .32, min(q.o, q.c)), .64, max(abs(q.c - q.o), .001), color=col))
    # 帯は 5 分足の 20 本。描く足が閉じた時までの値
    k = np.searchsorted(five.index.values, (g.index + pd.Timedelta(rule)).values, "left") - 1
    m = five.c.rolling(20).mean().values[k]; d = five.c.rolling(20).std(ddof=0).values[k]; x = np.arange(len(g))
    ax.fill_between(x, m - 2 * d, m + 2 * d, color="#888888", alpha=.15, lw=0)
    ax.plot(x, m, color="#888888", lw=.7)
    ticks = [int(v) for v in np.linspace(0, len(g) - 1, 5)]
    ax.set_xticks(ticks); ax.set_xticklabels([jst(g.index[i], "%d日%H:%M") for i in ticks], fontsize=8)
    ax.tick_params(axis="y", labelsize=8); ax.ticklabel_format(axis="y", useOffset=False)


def main():
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    paths = [OUT / f"JB_{i:03d}.png" for i in range(1, 7)]
    if any(p.exists() for p in paths): raise SystemExit("止まる: 同じ名前の絵がある")
    R = pd.read_csv(FOLDER / "tables/step_jb_exit_result.csv", dtype={"id": str}, keep_default_na=False)
    out20 = reserved((FOLDER / "FINAL20B.md").read_text(encoding="utf-8")); assert len(out20) == 20
    ids = sorted(set(R.id[(R["形"] == "JB") & (R["理由"] == "見込み")]) - out20)
    pick = [ids[i] for i in np.random.RandomState(20270103).choice(len(ids), 24, replace=False)]
    row = R.set_index(["id", "形"])
    df = S.load_df(); 足 = B.足(df); scenes = {s.id: s for s in B.主の場面()}
    OUT.mkdir(parents=True, exist_ok=True)
    for page, path in enumerate(paths):
        fig, axs = plt.subplots(4, 2, figsize=(17, 19), dpi=72, gridspec_kw=dict(width_ratios=[1, 1.5]))
        for n, i in enumerate(pick[page * 4:page * 4 + 4]):
            sc = scenes[i]; s, E, st, tp = sc.s, sc.入る値段, sc.損切り, sc.利確
            t0 = pd.Timestamp(sc.入る時刻); main_, jb, again = (row.loc[(i, k)] for k in ("主", "JB", "JB再"))
            tm, tj = pd.Timestamp(main_["出た時刻"]), pd.Timestamp(jb["出た時刻"])
            o = X.reentry(足, sc, np.datetime64(tj, "ns")); assert o["状態"] == (again["入り直し"] or None), (i, o, again["入り直し"])
            end = tm
            if o["状態"] == "入る": end = max(end, pd.Timestamp(again["出た時刻"]))
            w = df[(df.t >= t0 - pd.Timedelta("5D")) & (df.t < end + pd.Timedelta("5D"))]
            five = bars(w, "5min")
            left = five[five.index + pd.Timedelta("5min") <= t0].tail(60)
            cut = w[(w.t >= t0) & (w.t < end + pd.Timedelta("2h"))]
            rule, name = next(((r, nm) for r, nm in (("5min", "5分足"), ("15min", "15分足"), ("60min", "1時間足")) if len(bars(cut, r)) <= 240 or r == "60min"))
            right = bars(cut, rule)
            a, b = axs[n]
            draw(a, left, five, "5min"); draw(b, right, five, rule)
            for ax, g in ((a, left), (b, right)):
                for v, label, col in ((E, "入る", "black"), (st, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
                    ax.axhline(v, color=col, lw=1, ls="--")
                    ax.text(0, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=9)
            x = lambda t: int(np.searchsorted(right.index.values, np.datetime64(t), "right")) - 1
            pips = lambda px, e=E: s * (px - e) * 100
            b.scatter([x(tj)], [jb["値段"] and float(jb["値段"])], marker="o", s=150, facecolors="none", edgecolors="#e67e00", linewidths=2.5, zorder=5)
            b.scatter([x(tm)], [float(main_["値段"])], marker="X", s=110, color="#6a1b9a", zorder=5)
            text = [f"橙の丸 JB が降りた {jst(tj)}  {pips(float(jb['値段'])):+.1f}pips",
                    f"紫の× 主が出た {jst(tm)}  {main_['理由']} {pips(float(main_['値段'])):+.1f}pips"]
            if o["状態"] == "入る":
                t1, px1, s1 = pd.Timestamp(o["時刻"]), o["値段"], o["損切り"]; t2, px2 = pd.Timestamp(again["出た時刻"]), float(again["値段"])
                b.scatter([x(t1)], [px1], marker="^" if s > 0 else "v", s=130, color="#00897b", zorder=6)
                b.scatter([x(t2)], [px2], marker="s", s=80, color="#00897b", zorder=6)
                b.plot([x(t1), x(t2) + .5], [s1, s1], color="#00897b", lw=1, ls=":")
                why = again["理由"].replace("入り直し", "")
                text.append(f"緑の三角 入り直し {jst(t1)} {px1:.3f}(損切り {pips(px1, s1):.1f}pips・緑の点線)→ 緑の四角 {jst(t2)} {why} {pips(px2, px1):+.1f}pips")
            else:
                text.append("入り直し なし" + {"2倍に足りない": "(合図は出たが利確が損切りの2倍に足りない)", "置けない": "(合図は出たが損切りが置けない)", "谷なし": "(合図は出たが谷が無い)"}.get(o["状態"], ""))
            a.set_title(f"{page * 4 + n + 1}番  {i}  {'買い' if s > 0 else '売り'}  入った時刻 {jst(t0, '%Y/%m/%d %H:%M')}(日本時間)\n"
                        f"損切り {abs(E - st) * 100:.1f}pips / 利確 {abs(tp - E) * 100:.1f}pips  左:入る前の5分足60本", fontsize=10.5, loc="left")
            b.set_title(f"入った後({name})  " + "\n".join(text), fontsize=10, loc="left")
            lo = min(right.l.min(), st, E, tp); hi = max(right.h.max(), st, E, tp); pad = (hi - lo) * .07
            b.set_ylim(lo - pad, hi + pad); b.set_xlim(-1, max(len(right), 30))
        fig.suptitle(f"JB_{page + 1:03d}  38B の降りた所  実験・観測専用・入ってよいではない  【結果を見た後の絵】\n"
                     "灰色の帯 = 5分足 20本のボリンジャー 2σ。足は買値(売りの決済は売値なので印が少しずれる)。時刻は日本時間", fontsize=13)
        fig.tight_layout(rect=(0, 0, 1, .965))
        buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
        for colors in (64, 32, 16):
            Image.open(buf).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
            if path.stat().st_size <= 300_000: break
        print(path.name, path.stat().st_size // 1000, "KB", pick[page * 4:page * 4 + 4])


if __name__ == "__main__":
    main()
