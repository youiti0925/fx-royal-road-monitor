"""実験。観測専用 / READY通知不可 / 売買未使用。手順HB の絵 6 枚(1 枚 1 場面、入る時刻まで。入った後は描かない)。勝ち負けは読まない。
場面の選び方(AI の仮。結果では選ばない): B1〜B6 が全部出ている行だけ。主 4・重ね 2、買い 3・売り 3。
B3 大 = その組・向きの B3 の下から 97% の所の行、B2 大 = B2 の 97%、B6 − = B6 の 3% の所の行。
python3 -B step_hb_pics.py 出す先 [番号...] [_v2]"""
import importlib.util
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

CODE = Path(__file__).resolve().parent; ROOT = CODE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from picture_gate import headline      # noqa: E402
sp = importlib.util.spec_from_file_location("hbw", CODE / "step_hb_ways3.py"); W = importlib.util.module_from_spec(sp); sp.loader.exec_module(W)
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False, "font.size": 10})
PICK = [("主", "買い", "B3", .97), ("主", "売り", "B3", .97), ("主", "買い", "B2", .97),
        ("主", "売り", "B6", .03), ("重ね", "買い", "B6", .03), ("重ね", "売り", "B2", .97)]
WHY = {"B3": "帯の中の場所(B3)が大きい場面", "B2": "広がり方(B2)が大きい場面", "B6": "反対側の線が戻っている(B6が−)場面"}


def pick(X):
    full = X[(X[W.B] != W.UNK).all(axis=1)]; used = []
    for g, side, col, q in PICK:
        s = full[(full["組_合わせ"] == g) & (full["向き"] == side) & ~full.id.isin(used)]
        s = s.assign(v=s[col].astype(float)).sort_values(["v", "id"])
        used.append(s.id.iloc[int(round(q * (len(s) - 1)))])
    return used


def load_ohlc():
    parts = []
    names = ["BidOpen", "BidHigh", "BidLow", "BidClose"]
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime"] + names, chunksize=20000):
            t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < pd.Timestamp("2024-02-01")).values
            x = ch.loc[keep, names].copy(); x["t"] = t[keep].values; parts.append(x)
            if not keep.all(): break
    x = pd.concat(parts).sort_values("t").drop_duplicates("t")
    x.index = x.t.values.astype("datetime64[m]").astype(np.int64)
    return x[x.index >= W.START]


def text(r):
    f = lambda k: float(r[k])
    b1, b2, b3, b4, b5, b6 = (f(k) for k in W.B)
    up, dn = int(f("B4_外で閉じた_入る向き")), int(f("B4_外で閉じた_逆"))
    return [
        ("B1 ふだんより狭いか(15分足)", f"{b1:.2f}\n帯の幅 {f('B1_今の幅pips'):.1f} pips。直前{int(f('B1_比べた日数'))}日の中で\n下から {b1 * 100:.0f}% の所(0=一番狭い、1=一番広い)"),
        ("B2 広がり始めたか(5分足)", f"{b2:.2f} 倍\n帯の幅は30分前 {f('B2_6本前の幅pips'):.1f} → 今 {f('B2_今の幅pips'):.1f} pips\n({'広がっている' if b2 > 1 else '狭くなっている'})"),
        ("B3 帯の中の場所(15分足)", f"{b3:+.2f}\n0=真ん中の線、+1=入る向きの外の線(2σ)\n" + ("外の線より先で入っている(追いかけ)" if b3 > 1 else "入る向きの側にいる" if b3 > 0 else "まだ反対側にいる")),
        ("B4 帯に沿って進んでいるか(1時間足10本)", f"{int(b4):+d}\n入る向きの1σより外で閉じた {up}本\n逆向きの1σより外で閉じた {dn}本"),
        ("B5 真ん中の線の傾き(1時間足)", f"{b5:+.2f}\n5本でσの{abs(b5):.2f}倍、{'入る向きへ傾いている' if b5 > 0 else '逆へ傾いている'}"),
        ("B6 反対側の線が開いているか(5分足)", f"{b6:+.2f}\n反対側の外の線が30分でσの{abs(b6):.2f}倍、\n{'外へ開いた(+)' if b6 > 0 else '真ん中の方へ戻って来た(−)'}"),
    ]


def draw(r, e, x, out, n, suffix, why):
    T = W.MINS(r["入る時刻_utc"]); sg = W.sign(r["向き"]); E = float(e["入る値段"])
    x = x.iloc[x.index.searchsorted(T - 30 * 1440):x.index.searchsorted(T)]; assert x.index.max() < T
    fig = plt.figure(figsize=(15, 13), dpi=80)
    gs = fig.add_gridspec(3, 1, left=.05, right=.68, top=.93, bottom=.04, hspace=.3)
    for row, (m, name) in enumerate(((60, "1時間足"), (15, "15分足"), (5, "5分足"))):
        g = x.groupby(x.index // m).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
        g = g[(g.index + 1) * m <= T]; mid = g.c.rolling(20).mean(); sd = g.c.rolling(20).std(ddof=0); v = g.tail(60); mid, sd = mid.tail(60), sd.tail(60)
        ax = fig.add_subplot(gs[row]); k = np.arange(len(v))
        col = np.where(v.c >= v.o, "#c33", "#25a")
        ax.vlines(k, v.l, v.h, color=col, lw=.9); ax.bar(k, np.maximum((v.c - v.o).abs(), .002), bottom=np.minimum(v.o, v.c), color=col, width=.65)
        ax.plot(k, mid, color="#222", lw=1.4, label="真ん中の線(20本平均)")
        for mult, ls, cc, lab in ((1, "--", "#e80", "±1σ"), (2, "-", "#096", "±2σ")):
            ax.plot(k, mid + mult * sd, color=cc, ls=ls, lw=1.1, label=lab); ax.plot(k, mid - mult * sd, color=cc, ls=ls, lw=1.1)
        ax.axhline(E, color="#a0a", lw=1.1, ls=":", label="入る値段"); ax.plot(len(v) + .8, E, "<", color="#a0a", ms=9)
        ax.set_xlim(-1, len(v) + 2)
        ix = [0, 15, 30, 45, len(v) - 1]
        ax.set_xticks(ix); ax.set_xticklabels([str(np.datetime64(int(v.index[i] * m), "m")).replace("T", " ")[5:] for i in ix])
        ax.ticklabel_format(axis="y", useOffset=False); ax.grid(alpha=.2)
        ax.set_title(f"{name}(入る時刻までに閉じた直前{len(v)}本)", loc="left")
        if row == 0: ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=4, fontsize=9, frameon=False)
    way = r["向き"]; when = r["入る時刻_utc"].replace("T", " ")
    fig.text(.05, .975, f"HB_{n:02d}  {r['id']}({r['組_合わせ']})ドル円 {way}  {when}(世界時)  入る値段 {E:.3f}。入った後は描いていない", fontsize=14)
    fig.text(.05, .955, headline(sg, E, float(e["損切り"]), float(e["利確"])) + f"。この場面を選んだ理由: {why}", fontsize=11)
    y = .915
    fig.text(.70, y, "帯で見た6つ(+ は入る向き)", fontsize=13)
    for title, body in text(r):
        y -= .045 if title.startswith("B1") else .125
        fig.text(.70, y, title, fontsize=12, fontweight="bold"); fig.text(.70, y - .008, body, fontsize=11, va="top", linespacing=1.5)
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    path = out / f"HB_{n:02d}{suffix}.png"; assert not path.exists(), path
    Image.open(buf).convert("RGB").quantize(colors=48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
    assert path.stat().st_size <= 300_000, path.stat().st_size
    print(path.name, r["id"], r["組_合わせ"], way, path.stat().st_size, {k: r[k] for k in W.B})


def main():
    suffix = sys.argv.pop() if sys.argv[-1].startswith("_v") else ""
    X = pd.read_csv(W.OUT, dtype=str, keep_default_na=False); ids = pick(X); X = X.set_index("id", drop=False)
    M = W.scenes().set_index("id", drop=False); x = load_ohlc(); out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for n in (list(map(int, sys.argv[2:])) or range(1, 7)):
        i = ids[n - 1]; draw(X.loc[i], M.loc[i], x, out, n, suffix, WHY[PICK[n - 1][2]])


if __name__ == "__main__":
    main()
