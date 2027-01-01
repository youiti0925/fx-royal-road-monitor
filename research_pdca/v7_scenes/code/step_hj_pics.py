"""実験。観測専用 / READY通知不可 / 売買未使用。手順HJ の絵 3 枚(1 枚 2 場面、入る時刻まで)。勝ち負け・入った後の値動きは読まない。
主の行(FINAL32.md の番号は除く)を id 順に並べて等間隔の 6 場面。
python3 -B step_hj_pics.py 出す先のフォルダ 1 [2 3]"""
import importlib.util
import io
import re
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

CODE = Path(__file__).resolve().parent; HERE = CODE.parent; TAB = HERE / "tables"; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from picture_gate import entry_label, headline      # noqa: E402
sp = importlib.util.spec_from_file_location("hjw", CODE / "step_hj_ways.py"); W = importlib.util.module_from_spec(sp); sp.loader.exec_module(W)
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False, "font.size": 9})
rd = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False)


def pick(X):
    ex = set(re.findall(r"\b(?:X|R|BL)\d{4}\b", (HERE / "FINAL32.md").read_text()))
    ids = sorted(X[(X["組_合わせ"] == "主") & ~X.id.str.replace("_cf", "").isin(ex)].id)
    return [ids[len(ids) * (2 * k + 1) // 12] for k in range(6)]


hm = lambda m: W.STAMP(m)[11:16]


def clock(ax, t, n=4):
    ix = np.linspace(0, len(t) - 1, n).astype(int); ax.set_xticks(ix); ax.set_xticklabels([hm(t[i]) for i in ix])


def val(v, c, fmt="{:.2f}"):
    return "分からない" if v[c] == W.UNK else fmt.format(float(v[c]))


def scene(fig, axes, bk, i, v, r):
    T = W.MINS(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1; E, S, G = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
    x = bk.S["USDJPY"]; k = bk.last("USDJPY", T); assert x["t"][k] <= T - 1
    assert W.STAMP(T)[:10] == r["入る時刻_utc"][:10]
    (a0, a1, a2), (a3, a4, a5), (a6, a7, a8) = axes
    # 値段
    s = k - 179; t = x["t"][s:k + 1]; c = x["c"][s:k + 1]; n = np.arange(len(t))
    a0.vlines(n, x["l"][s:k + 1], x["h"][s:k + 1], color="#999", lw=.7); a0.plot(n, c, color="#222", lw=.9)
    for px, name, col, ls in ((E, entry_label(sg, E, S, G), "#000", "-"), (S, "損切り", "#a0a", "--"), (G, "利確", "#080", "--")):
        a0.axhline(px, color=col, lw=1, ls=ls); a0.text(0, px, f"{name} {px:.3f}", color=col, va="bottom", fontsize=8)
    lo_, hi_ = min(x["l"][s:k + 1].min(), E, S, G), max(x["h"][s:k + 1].max(), E, S, G); a0.set_ylim(lo_ - .04 * (hi_ - lo_), hi_ + .12 * (hi_ - lo_))
    clock(a0, t); a0.set_title("1分足 直前3時間(終値と上下の幅)", loc="left")
    # J1
    w = bk.recent(T, 61)
    if w is not None:
        a, b = w; mid = (x["c"][a:b + 1] + x["a"][a:b + 1]) / 2; d = np.round(sg * np.diff(mid), 6)
        spr = 100 * (x["a"][a + 1:b + 1] - x["c"][a + 1:b + 1])
        a1.bar(np.arange(60), spr, color=np.where(d > 0, "#d33", np.where(d < 0, "#25b", "#bbb")))
        for col, key, lab in (("#d33", "J1_進む差pips", "進む分の平均"), ("#25b", "J1_戻す差pips", "戻す分の平均")):
            if v[key] != W.UNK: a1.axhline(float(v[key]), color=col, lw=1.2, label=f"{lab} {float(v[key]):.2f}")
        a1.legend(fontsize=7, loc="upper left"); clock(a1, x["t"][a + 1:b + 1])
    a1.set_title(f"J1 進む時÷戻す時の 売値買値の差 = {val(v, 'J1')}\n赤=進んだ分 青=戻した分(pips、直前60分)", loc="left")
    # J2
    got, _ = bk.bars(T, W.TFMIN[v["tf"]], 400)
    if got is not None:
        tb, H, L, C = got; y = L if sg > 0 else H; ix = W.swings(L if sg > 0 else -H)
        first = max(len(tb) - 70, 0) if len(ix) < 7 else int(ix[-7]) - 3; first = max(first, 0); nn = np.arange(first, len(tb))
        a2.vlines(nn - first, L[first:], H[first:], color="#999", lw=1); a2.plot(nn - first, C[first:], color="#222", lw=.8)
        use = ix[ix >= first]; a2.plot(use - first, y[use], "^" if sg > 0 else "v", color="#e60", ms=7)
        a2.axvline(use[-1] - first, color="#e60", lw=1, ls=":")
        clock(a2, tb[first:])
    word = "谷" if sg > 0 else "山"
    a2.set_title(f"J2 最後の{word}からの本数÷{word}の間隔のまん中 = {val(v, 'J2')}\n{v['tf']} 間隔 {v['J2_間隔の並び']} / 最後の{word}から {val(v, 'J2_たった本数', '{:.0f}')}本", loc="left")
    # J3
    w = bk.recent(T, 60)
    if w is not None:
        cc = x["c"][w[0]:w[1] + 1]; tri = np.lib.stride_tricks.sliding_window_view(cc, 3); order = np.argsort(tri, axis=1, kind="stable")
        perms = [(0, 1, 2), (0, 2, 1), (1, 0, 2), (2, 0, 1), (1, 2, 0), (2, 1, 0)]
        cnt = [int((order == p).all(axis=1).sum()) for p in perms]
        names = ["上上", "上下\n(高く終)", "下上\n(高く終)", "上下\n(安く終)", "下上\n(安く終)", "下下"]
        a3.bar(range(6), cnt, color="#678"); a3.axhline(58 / 6, color="#e80", ls="--", lw=1); a3.set_xticks(range(6)); a3.set_xticklabels(names, fontsize=7)
    a3.set_title(f"J3 並び方のばらけ = {val(v, 'J3')}\n3本ずつの並び6通りの回数(点線=全部同じ回数)", loc="left")
    # J4
    got, _ = bk.bars(T, 5, 288)
    if got is not None:
        tb, H, L, C = got; tip = H if sg > 0 else -L; vis = W.visible(tip, sg * x["c"][k]); nn = np.arange(len(tb))
        a4.vlines(nn[~vis], L[~vis], H[~vis], color="#ccc", lw=1); a4.vlines(nn[vis], L[vis], H[vis], color="#e60", lw=1.6)
        price = x["c"][k]; a4.plot(len(tb), price, "o", color="#000", ms=5)
        for j in np.flatnonzero(vis): a4.plot([len(tb), j], [price, H[j] if sg > 0 else L[j]], color="#e60", lw=.5, alpha=.5)
        clock(a4, tb)
    a4.set_title(f"J4 見通し(見える足の割合) = {val(v, 'J4', '{:.3f}')}\n24時間の5分足 橙=見える {val(v, 'J4_見える本数', '{:.0f}')}本 黒丸=今", loc="left")
    # J5
    b5, _ = bk.bars(T, 5, 48); b60, _ = bk.bars(T, 60, 48)
    if b5 is not None and b60 is not None:
        for got, col, lab in ((b5, "#06a", "5分足48本"), (b60, "#c30", "1時間足48本")):
            cc = got[3]; a5.plot((cc - cc.mean()) / (cc.std() or 1), color=col, lw=1.1, label=lab)
        a5.legend(fontsize=7, loc="upper left"); a5.set_xticks([0, 47]); a5.set_xticklabels(["48本前", "今"])
    a5.set_title(f"J5 小さい波と大きい波の形の一致 = {val(v, 'J5', '{:+.2f}')}\n終値を同じ大きさにそろえて重ねた", loc="left")
    # J6
    y = bk.S["EURJPY"]; z = bk.S["EURUSD"]; lo = T - 60
    ms = np.intersect1d(np.intersect1d(x["t"][(x["t"] >= lo) & (x["t"] < T)], y["t"]), z["t"])
    mid = lambda p, m: (p["c"][np.searchsorted(p["t"], m)] + p["a"][np.searchsorted(p["t"], m)]) / 2
    if len(ms):
        diff = 100 * (mid(y, ms) / mid(z, ms) - mid(x, ms)) * sg
        a6.plot(ms - T, diff, color="#333", lw=.9); a6.axhline(0, color="#999", lw=.8); a6.axvspan(-3, -1, color="#fb3", alpha=.3)
    a6.set_title(f"J6 計算上の値段とのずれ÷差 = {val(v, 'J6', '{:+.2f}')}\nユーロ円÷ユーロドル − ドル円(pips。上=ほかが先)黄=使う3分", loc="left")
    # J9
    s = k - 2880 + 1; cc = x["c"][max(s, 0):k + 1]; tt = x["t"][max(s, 0):k + 1]
    show = min(len(cc), 720); a7.plot(cc[-show:], color="#222", lw=.8)
    wid = W.bar_width(bk, T)
    if wid and v["J9"] != W.UNK:
        for m, col, mk in ((3, "#999", "."), (6, "#06a", "o"), (12, "#c30", "s")):
            got = W.dc_walk(cc, m * wid)
            if got is None: continue
            mode, at, conf, ext = got; j = at - (len(cc) - show)
            if j >= 0: a7.plot(j, conf, mk, color=col, ms=7, label=f"θ{m} {'上' if mode > 0 else '下'}へ 行き過ぎ {float(v[f'J9_θ{m}_行き過ぎ倍']):.1f}倍")
            else: a7.plot([], [], mk, color=col, label=f"θ{m} {'上' if mode > 0 else '下'}へ 行き過ぎ {float(v[f'J9_θ{m}_行き過ぎ倍']):.1f}倍(変わりは絵の左外)")
        a7.legend(fontsize=7, loc="best")
    clock(a7, tt[-show:])
    a7.set_title(f"J9 向きが変わった後の行き過ぎ = {val(v, 'J9', '{:+.2f}')}\n印=向きが変わった所(直前12時間。+=入る向き)", loc="left")
    # J7・J8
    w = bk.recent(T, 61)
    if w is not None:
        a, b = w; d = 100 * np.abs(np.diff(x["c"][a:b + 1])); col = np.full(60, "#999", dtype=object); col[int(np.argmax(d))] = "#c00"; col = list(col)
        a8.bar(np.arange(60), d, color=col); a8.axvspan(29.5, 59.5, color="#fb3", alpha=.15); clock(a8, x["t"][a + 1:b + 1])
    j7 = (f"J7 直前30分の幅(黄){val(v, 'J7_今の値幅pips', '{:.1f}')}pips ÷ ふだん {val(v, 'J7_ふだんの値幅pips', '{:.1f}')} = {val(v, 'J7')}" if v["J7"] != W.UNK
          else "J7 = 分からない(直前20日が足りないなど)")
    a8.set_title(f"J8 一番大きい1分÷全部 = {val(v, 'J8', '{:.3f}')}(赤)\n" + j7, loc="left")
    for ax in (a0, a2, a4, a7): ax.ticklabel_format(axis="y", useOffset=False)


SUFFIX = ""


def main():
    global SUFFIX
    if sys.argv[-1].startswith("_v"): SUFFIX = sys.argv.pop()
    X = rd("step_hj_ways2.csv.gz").set_index("id", drop=False); ids = pick(X)
    M = pd.read_csv(TAB / "step_dw6_main.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
    W.check_hn(); bk = W.Book(W.load()); out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for n in map(int, sys.argv[2:]):
        fig = plt.figure(figsize=(15, 19), dpi=80)
        outer = fig.add_gridspec(2, 1, hspace=.17, left=.045, right=.985, top=.955, bottom=.025)
        for half, i in enumerate(ids[2 * n - 2:2 * n]):
            g = outer[half].subgridspec(3, 3, hspace=.55, wspace=.16)
            axes = [[fig.add_subplot(g[a, b]) for b in range(3)] for a in range(3)]
            r = M.loc[i]; v = X.loc[i]
            scene(fig, axes, bk, i, v, r)
            top = outer[half].get_position(fig).y1
            sg = 1 if r["向き"] == "買い" else -1
            fig.text(.045, top + .022, f"HJ_{n:02d}-{half + 1}  {i}  ドル円 {r['向き']}  {r['入る時刻_utc'][:10]} {r['入る時刻_utc'][11:16]}(世界時)まで。入った後は描いていない   "
                     + headline(sg, *(float(r[c]) for c in ("入る値段", "損切り", "利確"))), fontsize=13)
        buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
        path = out / f"HJ_{n:02d}{SUFFIX}.png"; assert not path.exists(), path
        Image.open(buf).convert("RGB").quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, path.stat().st_size
        print(path.name, ids[2 * n - 2:2 * n], path.stat().st_size)


if __name__ == "__main__":
    main()
