"""実験。観測専用 / READY通知不可 / 売買未使用。手順HN の絵 12 枚(直し1の後の版。H6 を替えた後は _v3)(1 枚 1 場面、入る時刻まで)。勝ち負け・入った後の値動きは読まない。
python3 -B step_hn_pics.py 出す先のフォルダ 番号..(1〜12) / --pick"""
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
sp = importlib.util.spec_from_file_location("hnb", CODE / "step_hn_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False, "font.size": 10})
SEED = 310
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def pick(X):
    """主の行から、買い・売り × 2022・2023(世界時の暦の年)を 3 つずつ。FINAL32.md に載っている番号は除く。"""
    ex = set(re.findall(r"\b(?:X|R|BL)\d{4}\b", (HERE / "FINAL32.md").read_text()))
    m = X[(X["組_合わせ"] == "主") & ~X.id.str.replace("_cf", "").isin(ex)]
    rs = np.random.RandomState(SEED); got = []
    for y in ("2022", "2023"):
        for s in ("買い", "売り"):
            ids = sorted(m[(m["入る時刻_utc"].str[:4] == y) & (m["向き"] == s)].id); got += list(rs.choice(ids, 3, replace=False))
    return got


def hm(m): return B.STAMP(m)[11:16]


def yen_names(s):
    return s.replace("EURJPY", "ユーロ円").replace("GBPJPY", "ポンド円").replace("AUDJPY", "豪ドル円")


def scene_lines(i, form, start_kind):
    """-> [(名前, 時刻(分)の関数)] 場面の線。"""
    if form == "e2":
        p = rd("step_co_points.csv.gz"); q = p[(p.src == "行") & (p.id == i)].iloc[0]
        sg = 1 if q.side == "買い" else -1; t0 = B.MINS(q.C_t); L = float(q.C_line_px)
        slope = float(q.slope_per_h) * float(q.unit_pips) / 100 * sg / 60
        return [(q.line_name, lambda m: L + slope * (m - t0))]
    t = rd("step_bl_tri.csv.gz").set_index("id").loc[i.replace("_cf", "")]; out = []
    for side, name in (("upper", "三角の上の線"), ("lower", "三角の下の線")):
        t0 = B.MINS(t[f"{side}_b_t"]); L = float(t[f"{side}_b_px"]); s = float(t[f"{side}_slope_pips_per_bar"]) / 100 / 5
        out.append((name, lambda m, t0=t0, L=L, s=s: L + s * (m - t0)))
    return out


def roll_strength(bk, p, T, times, L=15):
    """各分の「直前15分の動き ÷ ふだんの大きさ(入る日の直前20日)」。足が無い分は nan。"""
    v = []
    for t in times:
        x, _e = bk.strength(p, t + 1, L)      # 始まりが t の足までを使う
        v.append(np.nan if x is None else x)
    return np.array(v)


def gaps(t, y):
    """足が 3 分より離れた所は線を切る。"""
    t = np.asarray(t, float); y = np.asarray(y, float)
    i = np.flatnonzero(np.diff(t) > 3) + 1
    return np.insert(t, i, np.nan), np.insert(y, i, np.nan)


def draw(bk, n, i, X, M, out):
    r = M.loc[i]; v = X.loc[i]
    T = B.MINS(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1; E, S, G = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
    u = bk.S["USDJPY"]; a, b = np.searchsorted(u["t"], [T - 180, T]); t = u["t"][a:b]
    assert len(t) and t.max() <= T - 1, i
    date = B.STAMP(T)[:10]
    assert date == r["入る時刻_utc"][:10] and B.STAMP(t[-1])[:10] in (date, B.STAMP(T - 5)[:10]), i
    fig = plt.figure(figsize=(15, 12.6), dpi=90)
    left, w = .055, .585
    ax = fig.add_axes([left, .525, w, .40]); ah = fig.add_axes([left + w + .004, .525, .075, .40], sharey=ax)
    subs = [fig.add_axes([left, y, w, .072], sharex=ax) for y in (.425, .325, .225, .125, .035)]
    xl = (T - 182, T + 3)
    # 上段: 1分足
    for k, m in enumerate(t):
        o_, h_, l_, c_ = (u[x][a + k] for x in "ohlc"); col = "#d33" if c_ >= o_ else "#25b"
        ax.vlines(m, l_, h_, color=col, lw=.8); ax.vlines(m, min(o_, c_), max(max(o_, c_), min(o_, c_) + .001), color=col, lw=2.6)
    lo, hi = min(u["l"][a:b].min(), E, S, G), max(u["h"][a:b].max(), E, S, G); pad = (hi - lo) * .08
    ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(*xl)
    for px, name, col, ls in ((E, entry_label(sg, E, S, G), "#000", "-"), (S, "損切り", "#a0a", "--"), (G, "利確", "#080", "--")):
        ax.axhline(px, color=col, lw=1, ls=ls)
        ax.text(T - 181, px, f"{name} {px:.3f}", color=col, va="bottom", fontsize=10, bbox=dict(fc="white", ec="none", alpha=.75, pad=.3))
    xs = np.linspace(t[0], T, 100)
    for k, (name, f) in enumerate(scene_lines(i, r["形"], v["H4_起点の種類"])):
        col = ("#e80", "#a60")[k]; ax.plot(xs, f(xs), color=col, lw=1.4, label=f"場面の線: {name}")
    start = None
    if v["H4_起点の時刻"] != B.UNK:
        start = B.MINS(v["H4_起点の時刻"])      # C の足の終わり(三角は抜けの足の終わり)
        if start > t[0]:
            name = "C の足の終わり" if v["H4_起点の種類"] == "C" else "抜けの足の終わり"
            ax.axvline(start, color="#000", lw=1, ls=":", label=f"点線 = {name} {hm(start)}(H4 はここから)")
            j = int(np.searchsorted(u["t"], start - 1, "right")) - 1
            ax.plot(u["t"][j], u["c"][j], "o", ms=11, mfc="none", mec="#000", mew=1.8, label=("○ = C の足の終わりの終値" if name[0] == "C" else "○ = 抜けの足の終値"))
    tb = None
    if v["H2_Bの時刻"] != B.UNK:
        tb = B.MINS(v["H2_Bの時刻"]); j = int(np.searchsorted(u["t"], tb))
        if tb >= t[0]:
            py = u["h"][j] if sg > 0 else u["l"][j]
            ax.plot(tb, py, "D", ms=9, mfc="none", mec="#b50", mew=1.8, label=f"◇ = B(抜けた後に一番進んだ所){hm(tb)}")
            ax.annotate("B", (tb, py), xytext=(0, 8 if sg > 0 else -20), textcoords="offset points", ha="center", fontsize=13, color="#b50")
    h_, l_ = ax.get_legend_handles_labels()
    fig.legend(h_, l_, loc="lower left", bbox_to_anchor=(.742, .012), fontsize=9, title="左の1分足の印", title_fontsize=10)
    ax.set_title("1分足(直前3時間。時刻は世界時)", fontsize=11, loc="left")
    # 右端: 直前24時間の終値がいた値段
    c24 = u["c"][max(b - 1440, 0):b]
    y0, y1 = ax.get_ylim(); step = .01 if (y1 - y0) < 1.2 else .02
    bins = np.arange(np.floor(y0 / step) * step, y1 + step, step); cnt, _ = np.histogram(c24, bins=bins)
    mid = (bins[:-1] + bins[1:]) / 2
    zone = np.where((sg * (mid - E) > 0) & (sg * (mid - G) <= 0), "#7b7", np.where((sg * (mid - E) < 0) & (sg * (mid - S) >= 0), "#c8c", "#bbb"))
    ah.barh(mid, cnt, height=step * .9, color=list(zone))
    for px, col, ls in ((E, "#000", "-"), (S, "#a0a", "--"), (G, "#080", "--")): ah.axhline(px, color=col, lw=1, ls=ls)
    ah.tick_params(labelleft=False, labelsize=8); ah.set_title("直前1440本いた値段\n緑=利確側 紫=損切り", fontsize=8)
    # 下の段
    tk = t
    def zero(x): x.axhline(0, color="#999", lw=.8)
    def label(x, s): x.text(.002, 1.03, s, transform=x.transAxes, fontsize=10, va="bottom")
    x = subs[0]
    pt = np.full((len(tk), 3), np.nan)
    for j, m in enumerate(tk):
        got, _e = B.parts(bk, int(m) + 1, 15)
        if got is not None: pt[j] = np.array(got) * sg * E * 100
    x.plot(*gaps(tk, pt[:, 2]), color="#999", lw=2.6, ls=":", label="ドル円の動き(=2本の和)")
    x.plot(*gaps(tk, pt[:, 1]), color="#c30", lw=1.1, label="円の分"); x.plot(*gaps(tk, pt[:, 0]), color="#06a", lw=1.1, label="ドルの分"); zero(x)
    label(x, "円の分・ドルの分(直前15分。およそのpips。上=入る向き)"); x.legend(loc="lower right", bbox_to_anchor=(1, 1.0), fontsize=8, ncol=3, frameon=False, borderaxespad=0.1)
    x = subs[1]
    base = {}
    for p, col in (("USDJPY", "#999"), ("EURJPY", "#c60"), ("GBPJPY", "#609"), ("AUDJPY", "#085")):
        q = bk.S[p]; i0, i1 = np.searchsorted(q["t"], [T - 180, T]); tt = q["t"][i0:i1]
        bk.strength(p, T, 15); med = bk.cache.get((p, 15, T // 1440))
        if not med or not len(tt): continue
        x.plot(*gaps(tt, sg * (q["c"][i0:i1] - q["c"][i0]) / med), color=col, lw=1.4 if p != "USDJPY" else 1, ls="--" if p == "USDJPY" else "-",
               label={"USDJPY": "ドル円(比べ)", "EURJPY": "ユーロ円", "GBPJPY": "ポンド円", "AUDJPY": "豪ドル円"}[p])
    if tb is not None: x.axvspan(tb - 15, min(tb + 15, T - 1), color="#fb3", alpha=.18, lw=0)
    zero(x); label(x, "ほかの円の組の動き(上=入る向き。黄色=Bの前後15分)"); x.legend(loc="lower right", bbox_to_anchor=(1, 1.0), fontsize=8, ncol=4, frameon=False, borderaxespad=0.1)
    x = subs[2]
    x.plot(*gaps(t, 100 * (u["a"][a:b] - u["c"][a:b])), color="#333", lw=.9)
    if v["H3_ふだんpips"] != B.UNK:
        x.axhline(float(v["H3_ふだんpips"]), color="#e80", lw=1, ls="--"); label(x, "買値と売値の差(pips)。赤=直前15分の平均 橙の点線=ふだんの同じ15分")
    else: label(x, "買値と売値の差(pips)。ふだんは分からない")
    x.axvspan(T - 15, T - 1, color="#fb3", alpha=.18, lw=0)
    if v["H3_差pips"] != B.UNK: x.hlines(float(v["H3_差pips"]), T - 15, T - 1, color="#c00", lw=2)
    x.set_ylim(bottom=0)
    x = subs[3]
    if v["H4"] != B.UNK:
        s = int(np.searchsorted(u["t"], start - 1, "right")) - 1; up = B.updates(u["t"], u["c"], sg, s, b - 1) + 1
        pts = np.r_[start, up, T]; g = np.diff(pts)
        assert abs(g.max() / (T - start) - float(v["H4"])) < 6e-4, i
        if len(up): x.vlines(pts[1:-1], 0, g[:-1], color="#333", lw=3)
        x.vlines(T, 0, g[-1], color="#999", lw=6)
        x.annotate(f"一番長い {int(g.max())}分", (pts[1 + int(np.argmax(g))], g.max()), xytext=(-6, -2), textcoords="offset points", ha="right", va="top", fontsize=9)
        for m in up: x.plot(m, 0, "^", color="#c30", ms=5, clip_on=False)
    if start is not None: x.axvline(start, color="#000", lw=1, ls=":")
    x.set_ylim(bottom=0); label(x, "足踏みの長さ(分)。黒=更新で終わった 灰=入る時の途中 ▲=更新")
    x = subs[4]
    wid = 100 * (u["h"][a:b] - u["l"][a:b]); x.bar(t, wid, width=.8, color=["#e80" if m >= T - 15 else "#888" for m in t])
    i4 = int(np.searchsorted(u["t"], T - 240)); med4 = 100 * np.median((u["h"] - u["l"])[i4:b]); x.axhline(med4, color="#000", lw=.9, ls="--")
    label(x, "1分足の幅(pips)。橙=直前15分。点線=直前4時間のまん中")
    ticks = [m for m in range(int(T - 180), int(T + 1)) if m % 30 == 0]
    for x in subs:
        x.set_xticks(ticks); x.set_xticklabels([hm(m) for m in ticks], fontsize=8); x.tick_params(labelsize=8, labelbottom=x is subs[4])
    ax.tick_params(labelbottom=False, labelsize=9)
    # 題と右の値
    head = headline(sg, E, S, G)
    fig.text(left, .977, f"HN_{n:02d}  {i}  ドル円 {r['向き']}  {date} {r['入る時刻_utc'][11:16]}(世界時)まで。入った後は描いていない", fontsize=14)
    fig.text(left, .955, head, fontsize=12, color="#c00" if head.startswith("見送り") else "#222")

    def val(c, fmt="{}"):
        return "分からない" if v[c] == B.UNK else fmt.format(float(v[c]) if "{:" in fmt else v[c])
    why = {p.split(":", 1)[0]: p.split(":", 1)[1] for p in v["分からない理由"].split(" / ") if p}
    share = val("H1_円の分の割合_15分")
    items = [
        ("H1", "ドル円の15分の動きは誰の分か", v["H1"], f"ドルの分 {val('H1_ドルの分_15分', '{:+.1f}')} + 円の分 {val('H1_円の分_15分', '{:+.1f}')} pips\n円の分の割合 {share}(+が入る向き)"),
        ("H2", "Bの前後15分に付いてきた円の組", val("H2", "{} / 3"), f"付いた組: {yen_names(v['H2_付いてきた組'])}\nB は {v['H2_Bの時刻'][11:16]}(入る {val('H2_Bから入る時刻まで分')}分前)"),
        ("H3", "直前15分の差の平均 ÷ ふだん", val("H3", "{:.2f} 倍"), f"今 {val('H3_差pips')} / ふだん {val('H3_ふだんpips')} pips"),
        ("H4", "一番長い足踏みの割合", val("H4", "{:.2f}"), f"一番長い {val('H4_一番長い足踏み分')}分 / 起点から {val('H4_起点から分')}分\n更新 {val('H4_更新の回数')}回。0=進み続けた 1=止まっていた"),
        ("H5", "30分の正味 ÷ 歩いた距離", val("H5", "{:+.2f}"), "+1=まっすぐ入る向き、0=行き来"),
        ("H6", "30分の足1本の大きさ 進む÷戻す", val("H6", "{:.2f} 倍"), f"1超=進む足が大。本数割合 {val('H6_本数')}"),
        ("H7", "刻んだ足の最後の6つで向きの数", val("H7", "{} / 6"), f"{val('H7_並び')}(右が新しい)\n1つ {val('H7_刻みpips')} pips"),
        ("H8", "いた時間の濃さ 利確側÷損切り側", val("H8", "{:.2f}"), f"利確側 {val('H8_利確側の分')}分 / 損切り側 {val('H8_損切り側の分')}分\n小さい=進む道が空いている"),
        ("H9", "足の幅 直前15分÷4時間", val("H9", "{:.2f}"), "1より小さい=揺れが縮んでいる"),
    ]
    y = .925; rx = .742
    fig.text(rx, y, "入る時の9つの値", fontsize=13); y -= .028
    for key, name, main, sub in items:
        fig.text(rx, y, f"{key} {name}", fontsize=11); y -= .022
        fig.text(rx + .01, y, main, fontsize=15, color="#036"); y -= .018
        if key in why: sub = "理由: " + why[key]
        sub = "\n".join(s[k:k + 27] for s in sub.split("\n") for k in range(0, len(s), 27))
        fig.text(rx + .01, y, sub, fontsize=9.5, va="top", color="#444", linespacing=1.35); y -= .016 * (sub.count("\n") + 1) + .022
    assert y > .11, (i, y)
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    path = Path(out) / f"HN_{n:02d}_v3.png"; assert not path.exists(), path
    Image.open(buf).convert("RGB").quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
    assert path.stat().st_size < 300_000, path.stat().st_size
    print(path.name, i, path.stat().st_size)


def main():
    X = rd("step_hn_ways.csv.gz").set_index("id", drop=False); ids = pick(X)
    if sys.argv[1] == "--pick": print(ids); return
    M = rd("step_dw6_main.csv.gz").set_index("id", drop=False); bk = B.Book(B.load_raw())
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    for n in map(int, sys.argv[2:]): draw(bk, n, ids[n - 1], X, M, sys.argv[1])


if __name__ == "__main__":
    main()
