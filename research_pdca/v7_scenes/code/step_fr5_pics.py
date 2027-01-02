"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR5 の絵: 抜けの始まり(FR5_01・02)と、弱かった K41×・K27○ の描き直し(FR5_03)。
損切りは描かない。入る時刻より後の足は描かない。勝ち負けは読まない。python3 -B code/step_fr5_pics.py 下書きのフォルダ 01|02|03"""
import hashlib, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]
sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import importlib.util
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import picture_gate as PG


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


B = L("fr5b", "step_fr5_brk.py")
np, pd, rd, BI, FO, KB, ns = B.np, B.pd, B.rd, B.BI, B.FO, B.KB, B.ns
for f in font_manager.findSystemFonts():
    if "ipag" in f.lower() or "NotoSansCJK" in f: font_manager.fontManager.addfont(f); plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name(); break


def candles(ax, d, a, z):
    o, h, l, c = (x[a:z] for x in d.arr["M5"])
    for k in range(z - a):
        col = "#d9534f" if c[k] >= o[k] else "#3b6fd1"
        ax.plot([k, k], [l[k], h[k]], color=col, lw=.8); ax.add_patch(plt.Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), .001), color=col))
    t = [str(d.end["M5"][a + k])[5:16].replace("T", " ") for k in range(z - a)]
    ax.set_xticks(range(0, z - a, max((z - a) // 6, 1))); ax.set_xticklabels(t[::max((z - a) // 6, 1)], fontsize=8); ax.tick_params(axis="y", labelsize=8); ax.set_xlim(-1, z - a + 2)


def box(ax, d, k, a, col, word, up=True, fill=False):
    h, l = float(d.arr["M5"][1][k]), float(d.arr["M5"][2][k]); y0, y1 = ax.get_ylim(); pad = (y1 - y0) * .008
    ax.add_patch(plt.Rectangle((k - a - .6, l - pad), 1.2, h - l + 2 * pad, fill=fill, ec=col, lw=2, zorder=5, alpha=.35 if fill else 1))
    if word: ax.annotate(word, (k - a, h + pad if up else l - pad), xytext=(-30, 22 if up else -26), textcoords="offset points", color=col, fontsize=9, fontweight="bold", arrowprops=dict(arrowstyle="->", color=col))


def base(C, ax, i, a, n, lo_extra=()):
    d = C["d"]; r = C["M"].set_index("id").loc[i]; sg = 1 if r["向き"] == "買い" else -1; E = float(r["入る値段"])
    _typ, _tf, f, _ib, _px, q = B.line_of(C, i); candles(ax, d, a, n)
    ys = [f(k) for k in range(a, n)]; ax.plot(range(n - a), ys, color="#7c3aed", lw=1.6); ax.text(n - a - .5, ys[-1], " 場面の線", color="#7c3aed", fontsize=8)
    lo, hi = min(float(d.arr["M5"][2][a:n].min()), min(ys), E, *lo_extra), max(float(d.arr["M5"][1][a:n].max()), max(ys), E, *lo_extra); m = (hi - lo) * .14
    ax.set_ylim(lo - m, hi + m); ax.axhline(E, color="black", ls="--", lw=.8); ax.text(0, E, f"入る値段 {E:.3f}", fontsize=8, va="bottom")
    ax.axvline(n - a - .4, color="#555", lw=.9); ax.text(n - a - .2, lo - m * .8, "入る", fontsize=8)
    return r, sg, E, f, q


def head(C, ax, i, text):
    r = C["M"].set_index("id").loc[i]; sg = 1 if r["向き"] == "買い" else -1
    st = None if r["損切り"] == "" else float(r["損切り"])
    t = f"{i}(線・{r['向き']})入る {r['入る時刻_utc'][:16].replace('T', ' ')} UTC\n" + text + ("" if st is None else "\n" + PG.headline(sg, float(r["入る値段"]), st, float(r["利確"])))
    ax.set_title(t, fontsize=9.5, loc="left")


def start_panel(C, T, ax, i):
    d = C["d"]; x = T.loc[i]; e = d.end["M5"]; ix = lambda t: int(np.searchsorted(e, ns(t)))
    j, s = ix(x["前の抜けた足"]), ix(x["抜けの始まり"]); n = int((e <= ns(x["入る時刻"])).sum()); a = max(s - 30, 0)
    base(C, ax, i, a, n)
    box(ax, d, j, a, "#9ca3af", "" if j == s else "前の抜けた足", up=False, fill=True); box(ax, d, s, a, "#b91c1c", "抜けの始まり")
    if x["K42_確認の足の時刻"]: box(ax, d, ix(x["K42_確認の足の時刻"]), a, "#15803d", "確認の足(K42)", up=False)
    head(C, ax, i, f"線の種類={x['線の種類']}  抜けの始まり {x['抜けの始まり'][5:16]}(前の抜けた足 {x['前の抜けた足'][5:16]} より {x['前に外で閉じた本数']} 本前)\n"
                   f"K42 {x['前の_K42_main']}→{x['K42_main']}  K27 {x['前の_K27_main']}→{x['K27_main']}  始まりの足の実体=普段の幅の {x['始まりの足の実体÷普段の幅']} 本分")


def k27_panel(C, T, ax, i):
    d = C["d"]; x = T.loc[i]; r = C["M"].set_index("id").loc[i]; sg = 1 if r["向き"] == "買い" else -1; tf = x["K27の足"]; old = x["前の抜けた足"]
    it = C["it"].loc[i]; s = BI.setup(d, dict(src=C["src"][i], time_utc=it.time_utc, side=it.side)); o = BI.k27_cols(d, s, old)
    ref = d.n_at(tf, ns(old) - np.timedelta64(5, "m")); lv, A, near, other = B.FO.I.k27_cluster(s["xl"], s["e"], ref)
    e5 = d.end["M5"]; n = int((e5 <= ns(x["入る時刻"])).sum()); at5 = lambda q: int(np.searchsorted(e5, d.end[tf][q], "right")) - 1
    a = at5(max(ref - 100 if other else ref - 24, 0)); a = min(a, at5(ref - 24)); swings = [q for q in other if at5(q) >= a]
    _r, sg, E, f, _q = base(C, ax, i, a, n)
    h, l = d.arr[tf][1], d.arr[tf][2]; wid = []
    for k, (p, q, col, word) in enumerate(((ref - 20, ref - 10, "#6b7280", "前の10本"), (ref - 10, ref, "#ea580c", "抜ける直前の10本"))):
        x0, x1 = at5(p - 1) + 1 - a, at5(q - 1) - a; top, bot = float(h[p:q].max()), float(l[p:q].min()); wid.append(100 * (top - bot))
        ax.add_patch(plt.Rectangle((x0 - .5, bot), x1 - x0 + 1, top - bot, fill=False, ec=col, lw=2)); ax.text(x0, top if k == 0 else bot, f"{word} 幅{wid[-1]:.1f}pips", color=col, fontsize=8.5, va="bottom" if k == 0 else "top", fontweight="bold")
    for q in swings:
        y = float((h if sg > 0 else l)[q]); ax.plot(at5(q) - a, y, marker="v" if sg > 0 else "^", color="#0f766e", ms=9, zorder=6)
    ax.axhspan(lv - .5 * A, lv + .5 * A, color="#0f766e", alpha=.10)
    box(ax, d, int(np.searchsorted(e5, ns(old))), a, "#b91c1c", "抜けた足")
    up = BI.BH.bar_cols(d, ns(old), sg)
    head(C, ax, i, f"K27 の今の答え {x['前の_K27_main']}(足={tf}) 値幅 {wid[0]:.1f}→{wid[1]:.1f}pips=比 {o['k27_squeeze_ratio_10']}  緑の三角=線の外側の注文がたまる山谷 {len(other)} 個(絵の中 {len(swings)} 個。緑の帯の中)\n"
                   f"上の足の向き(抜けた時): 日足={up['k08_d_flow']}(形 {up['k08_d_shape']}) 4時間足={up['k08_h4_flow']}(形 {up['k08_h4_shape']}) → 入る向き({r['向き']})と同じ={up['K08_strict_fs']}")


def k41_panel(C, ax, tax, i, FD, fd, bars):
    d = C["d"]; r = C["M"].set_index("id").loc[i]; sg = 1 if r["向き"] == "買い" else -1; x = fd.loc[i]; e = d.end["M5"]
    n = int((e <= ns(r["入る時刻_utc"][:16])).sum()); k = int(x.K41_見た本数)
    js = [n - 1] if x.K41_source == "今の足" else list(range(n - k, n))
    if x.K41_source != "今の足": assert str(e[js[0]])[:16] == x.K24_start_t[:16], (i, str(e[js[0]]), x.K24_start_t)
    base(C, ax, i, n - 30, n); rows = []
    o, h, l, c = d.arr["M5"]
    for m, j in enumerate(js):
        box(ax, d, j, n - 30, "#b91c1c", "", fill=False); ax.text(j - (n - 30), float(h[j]), str(m + 1), color="#b91c1c", fontsize=10, ha="center", va="bottom", fontweight="bold")
        A = float(d.X["atr"]["M5"][j]); body = abs(c[j] - o[j]); lw, uw = min(o[j], c[j]) - l[j], h[j] - max(o[j], c[j]); mine, opp = (lw, uw) if sg > 0 else (uw, lw)
        K = B.FO.I._m5(dict(d=d), j, j + 1)[0]; col = "陽線" if c[j] > o[j] else "陰線" if c[j] < o[j] else "同値"
        why = [("ピンバー(入る向き)なし" if K["pin"] != sg else "ピンバーあり"), ("包み足(入る向き)なし" if K["engulf"] != sg else "包み足あり"), ("はらみ足" if K["inside"] else "はらみ足でない"),
               f"大きい{'陽' if sg > 0 else '陰'}線でない(実体 {body / A:.2f} 本分・{col})" if not (K["colour"] == sg and K["body"] >= 2) else "大きい足あり",
               f"入る側のひげ {100 * mine:.1f}pips と実体 {100 * body:.1f}pips(逆側 {100 * opp:.1f})"]
        rows.append(f"{m + 1}) {str(e[j])[11:16]}  " + " / ".join(why))
        assert not bars.shapes("M5", j, sg)[0], (i, j, bars.shapes("M5", j, sg))
    head(C, ax, i, f"K41 = {x.K41_main}  見た足: {x.K41_source}(赤枠 {len(js)} 本)。数える形=ピンバー・包み足・はらみ足・大陽線/大陰線・片側の長いひげ(入る向き)")
    import textwrap
    tax.axis("off"); tax.text(0, 1, "\n".join("\n".join(textwrap.wrap(q, 62, subsequent_indent="     ")) for q in rows), fontsize=8.5, va="top")


def save(fig, out, name):
    from PIL import Image
    p = Path(out) / name; assert not p.exists(), p; fig.savefig(p, dpi=95); plt.close(fig)
    for colors in (96, 48, 32, 16):
        Image.open(p).convert("RGB").quantize(colors).save(p, optimize=True)
        if p.stat().st_size <= 300_000: break
    print(name, p.stat().st_size // 1000, "KB")


def main(out, which):
    Path(out).mkdir(parents=True, exist_ok=True); C = B.setup(); T = rd("step_fr5_brk.csv.gz").set_index("id")
    T["入る時刻"] = C["M"].set_index("id").loc[T.index, "入る時刻_utc"].str[:16]
    ban = set(re.findall(r"(?:BL|R|X)\d{4}", (H / "FINAL32.md").read_text(encoding="utf-8")))
    order = sorted((i for i in T.index if i.split("_")[0] not in ban and T.at[i, "組"] == "主" and T.at[i, "形"] == "e2"), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    moved = [i for i in order if T.at[i, "抜けの始まり"] != T.at[i, "前の抜けた足"]]
    xo = lambda i, k, a, b: T.at[i, f"前の_{k}_main"] == a and T.at[i, f"{k}_main"] == b
    if which in ("01", "02"):
        flat = [i for i in moved if T.at[i, "線の種類"] == "水平" and xo(i, "K42", "×", "○")]; neck = [i for i in moved if T.at[i, "線の種類"] == "首" and xo(i, "K42", "×", "○")]
        ids = flat[:2] + neck[:2]; print("引く元 水平", len(flat), "首", len(neck))
        if which == "02":
            c27 = [i for i in moved if T.at[i, "K27_main"] != T.at[i, "前の_K27_main"]]; still = [i for i in moved if xo(i, "K42", "×", "×") and i not in c27[:2]]
            ids = c27[:2] + still[:2]; print("引く元 K27変わる", len(c27), "×のまま", len(still))
        fig, axs = plt.subplots(2, 2, figsize=(17, 11))
        for ax, i in zip(axs.flat, ids): start_panel(C, T, ax, i)
        print(which, ids); fig.tight_layout(); save(fig, out, f"FR5_{which}.png")
    else:
        FD = L("fr5fd", "step_fd_cols.py"); fd = rd("step_fd_cols.csv.gz").set_index("id"); bars = FD.Bars(C["d"])
        fig = plt.figure(figsize=(17, 13)); g = fig.add_gridspec(3, 2, height_ratios=[3.2, 1.6, 3.6])
        for col, i in enumerate(("R1584", "X6516")): k41_panel(C, fig.add_subplot(g[0, col]), fig.add_subplot(g[1, col]), i, FD, fd, bars)
        for col, i in enumerate(("X1148", "X6210")): k27_panel(C, T, fig.add_subplot(g[2, col]), i)
        fig.tight_layout(); save(fig, out, "FR5_03.png")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
