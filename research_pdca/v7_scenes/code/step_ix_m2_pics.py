"""実験。観測専用 / 売買未使用。手順IX(M9・M10・M16〜M22)の絵。主から種20270102で8場面。入る時刻までに閉じた足だけを描く。結果は描かない。
python3 -B step_ix_m2_pics.py   -> docs/research/v7_scenes/step_ix/IX_m2_01.png・02.png(あれば上書きしないで止まる。直しは python3 -B step_ix_m2_pics.py _v2 2)"""
import importlib.util
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sp = importlib.util.spec_from_file_location("ixm2", Path(__file__).resolve().parent / "step_ix_m2.py"); I = importlib.util.module_from_spec(sp); sp.loader.exec_module(I)
np, pd, read = I.np, I.pd, I.read
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False, "font.size": 9})
OUTDIR = I.ROOT / "docs/research/v7_scenes/step_ix"
UP, DN = "#1a9641", "#d7191c"
J = np.timedelta64(9, "h")


def jst(t, f="%m/%d %H:%M"):
    return (pd.Timestamp(t) + pd.Timedelta("9h")).strftime(f) if str(t) else ""


def candles(ax, d, tf, a, z):
    o, h, l, c = (v[a:z] for v in d.arr[tf]); x = np.arange(a, z)
    col = np.where(c >= o, UP, DN)
    ax.vlines(x, l, h, colors=col, linewidth=.7)
    ax.bar(x, np.maximum(np.abs(c - o), .002), bottom=np.minimum(o, c), width=.7, color=col)
    ticks = [int(v) for v in np.linspace(a, z - 1, 4)]
    ax.set_xticks(ticks); ax.set_xticklabels([jst(d.end[tf][i]) for i in ticks], fontsize=7)
    ax.set_xlim(a - 1, z + 2)


def sma(ax, d, tf, a, z, p, color):
    v = pd.Series(d.arr[tf][3][:z]).rolling(p).mean().values
    ax.plot(np.arange(a, z), v[a:z], color=color, linewidth=1, label=f"{p}本平均")


def hline(ax, v, color, text, ls="--"):
    ax.axhline(v, color=color, linewidth=1, linestyle=ls); ax.annotate(text, (1.0, v), xycoords=("axes fraction", "data"), fontsize=7, color=color, va="center")


def fit(ax, d, tf, a, z, extra=()):
    h, l = d.arr[tf][1][a:z], d.arr[tf][2][a:z]; lo = min([l.min(), *extra]); hi = max([h.max(), *extra]); m = (hi - lo) * .05
    ax.set_ylim(lo - m, hi + m)


def scene(row, d, r, o):
    T = I.ns(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1; lp = float(o["M17_線の値段"]); px = float(r["入る値段"])
    a4, a1, a5, txt = row
    # 4時間足
    z = d.n_at("H4", T); a = max(z - 110, 0)
    ext = [lp]
    if o["M19_前の山谷の値段"]:
        j = int(np.searchsorted(d.end["H4"], I.ns(o["M19_前の山谷の時刻"]), "left")); s = int(np.searchsorted(d.end["H4"], I.ns(o["M19_波の始まりの時刻"]), "left"))
        a = max(min(a, j - 5), z - 260, 0)
    candles(a4, d, "H4", a, z); sma(a4, d, "H4", a, z, 20, "#e08214"); sma(a4, d, "H4", a, z, 75, "#542788")
    for k, m, dy in ((2, "2", 1), (5, "5", 2.6), (10, "10", 4.2)):
        H, L = I.piv_k(d, "H4", k); span = d.arr["H4"][1][a:z].max() - d.arr["H4"][2][a:z].min()
        for P, col, side in ((H, 1, 1), (L, 2, -1)):
            for q in P[P + k <= z - 1][-2:]:
                if q >= a: a4.text(q, d.arr["H4"][col][q] + side * dy * span * .025, m, ha="center", va="center", fontsize=7, color="k")
    if o["M19_前の山谷の値段"]:
        v = float(o["M19_前の山谷の値段"])
        if j >= a: a4.plot([j, z], [v, v], color="#0571b0", linewidth=1); a4.text(j, v, "前の山谷", fontsize=7, color="#0571b0", va="bottom")
        else: hline(a4, v, "#0571b0", "前の山谷", "-")
        if s >= a: a4.annotate("波の始まり", (s, float(o["M19_波の始まりの値段"])), xytext=(0, 18 * sg), textcoords="offset points", fontsize=7, ha="center", arrowprops=dict(arrowstyle="->", lw=.8))
    fit(a4, d, "H4", a, z); a4.set_title(f"4時間足(橙20・紫75本平均。数字=左右2/5/10本の直近2つの山谷)", fontsize=8)
    # 1時間足
    z = d.n_at("H1", T); a = z - 60
    candles(a1, d, "H1", a, z); sma(a1, d, "H1", a, z, 20, "#e08214"); sma(a1, d, "H1", a, z, 75, "#542788")
    a1.axvspan(z - 3.5, z - .5, color="#ffd92f", alpha=.3)
    hline(a1, lp, "#0571b0", "線", "-")
    if o["M20_入った帯の下"]:
        lo, hi = float(o["M20_入った帯の下"]), float(o["M20_入った帯の上"]); k = int(np.searchsorted(d.end["H1"], I.ns(o["M20_入った帯の時刻"]), "left"))
        a1.fill_between([max(k, a) - .5, z], lo, hi, color="#80b1d3", alpha=.35)
        a1.text(max(k, a), hi, f"大きい足の前の箱({jst(o['M20_入った帯の時刻'])})", fontsize=7, va="bottom")
    fit(a1, d, "H1", a, z, [lp]); a1.set_title("1時間足(黄=直近3本。青い箱=M20)", fontsize=8)
    # 5分足
    z = d.n_at("M5", T); a = z - 80
    if o["M16_前の時刻"]: a = max(min(a, int(np.searchsorted(d.end["M5"], I.ns(o["M16_前の時刻"]), "left")) - 3), z - 160)
    candles(a5, d, "M5", a, z)
    atr = float(o["M17_ATR_pips"]) / 100
    a5.axhspan(lp - .25 * atr, lp + .25 * atr, color="#0571b0", alpha=.12); hline(a5, lp, "#0571b0", "線", "-")
    near = []
    lo0, hi0 = d.arr["M5"][2][a:z].min(), d.arr["M5"][1][a:z].max(); m = hi0 - lo0
    outs = []
    for key, name, col in (("H1_20", "1時間20", "#e08214"), ("H1_75", "1時間75", "#542788"), ("H4_20", "4時間20", "#b35806"), ("H4_75", "4時間75", "#2d004b")):
        if not o[f"M17_{key}"]: continue
        v = float(o[f"M17_{key}"])
        if lo0 - m <= v <= hi0 + m: hline(a5, v, col, name, ":"); near.append(v)
        else: outs.append(f"{name}={v}")
    if o["M21_値段"]: hline(a5, float(o["M21_値段"]), "#8c510a", "5分の押し安値" if sg > 0 else "5分の戻り高値", "-."); near.append(float(o["M21_値段"]))
    for n, tk, pk in (("前", "M16_前の時刻", "M16_前の値段"), ("後", "M16_後の時刻", "M16_後の値段")):
        if o[tk]:
            q = int(np.searchsorted(d.end["M5"], I.ns(o[tk]), "left"))
            if q >= a: a5.plot(q, float(o[pk]), "^" if sg > 0 else "v", color="k", ms=6); a5.text(q, float(o[pk]) - sg * m * .08, ("谷" if sg > 0 else "山") + n, fontsize=7, ha="center", va="center")
    a5.plot(z + .5, px, "<", color="#0571b0", ms=8)
    fit(a5, d, "M5", a, z, [lp, px, *near])
    a5.set_title("5分足(青帯=線±0.25×1時間ATR。右の◀=入る値段)" + (" 画面外:" + " ".join(outs) if outs else ""), fontsize=8)
    # 文
    txt.axis("off")
    st = lambda k: o[k] if o[k] != "" else "(空)"
    why = lambda m: f"({o[m + '_理由']})" if o[m + "_理由"] else ""
    m22 = " / ".join(f"{tf[1:]}分 {o['M22_' + tf][17:]}" for tf in ("M1", "M5", "M15") if o["M22_" + tf])
    lines = [f"{r['id']} {r['形']} {r['向き']}  入る {jst(r['入る時刻_utc'])}(日本時間) {px}",
             f"M9 上の足の向き(b) {o['M9']}  a={o['M9_a']} b={o['M9_b']} c={o['M9_c']}",
             f"   日足 {o['M9_日の流れ']}・形{o['M9_日の形']} / 4時間 {o['M9_4時間の流れ']}・形{o['M9_4時間の形']}",
             f"M10 山谷の大きさ3通り {st('M10')}  左右2={o['M10_左右2']} 5={o['M10_左右5']} 10={o['M10_左右10']} {why('M10')}",
             f"M16 5分の底の切り上げ(売りは山の切り下がり) {o['M16']}",
             f"M17 大きい足の平均線が線に重なる数 {st('M17')} {o['M17_重なった名前']} {why('M17')}",
             f"M18 1時間足の反転の形 {o['M18']}  毛抜き={o['M18_毛抜き']} はらみ={o['M18_はらみ足']} ひげ={o['M18_長いひげ']} {why('M18')}",
             f"M19 波の起点の強さ {o['M19']} {why('M19')}",
             (f"   前の山谷 {o['M19_前の山谷の値段']}  波の一番先の終値 {o['M19_一番先の終値']}" if o["M19_前の山谷の値段"] else ""),
             f"M20 大きい足の前の箱に線 {o['M20']}  生きている箱 {o['M20_帯の本数']} {why('M20')}",
             f"M21 5分の押し安値/戻り高値が生きている {o['M21']}  {o['M21_値段']}" + (f" 割れた {jst(o['M21_割った足'])}" if o["M21_割った足"] else ""),
             f"M22 直前の足の反転の型 {o['M22']} {why('M22')}",
             f"   {m22}"]
    txt.text(0, 1, "\n".join(x for x in lines if x), va="top", fontsize=9, transform=txt.transAxes, linespacing=1.5)


def main():
    R = I.main_rows(); X = I.rd("step_ix_m2.csv.gz").set_index("id"); _m1, d = I.base()
    pick = [R[i] for i in np.random.RandomState(20270102).choice(len(R), 8, replace=False)]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    pages = [int(v) for v in sys.argv[2:]] or [1, 2]
    names = {n: OUTDIR / f"IX_m2_{n:02d}{SUF}.png" for n in pages}
    assert not any(p.exists() for p in names.values()), "絵は上書きしない"
    for n, p in ((m - 1, names[m]) for m in pages):
        fig, ax = plt.subplots(4, 4, figsize=(22, 15), gridspec_kw=dict(width_ratios=[1.15, 1, 1.25, .95]))
        for k, r in enumerate(pick[4 * n:4 * n + 4]): scene(ax[k], d, r, X.loc[r["id"]].to_dict())
        fig.suptitle(f"実験・観測専用。案の列 M9・M10・M16〜M22({n + 1}/2)。入る前の足だけ。緑=上げ・赤=下げ。時刻は日本時間", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .98), w_pad=3)
        b = io.BytesIO(); fig.savefig(b, format="png", dpi=80); plt.close(fig); b.seek(0)
        Image.open(b).convert("RGB").quantize(48).save(p, optimize=True); print(p, p.stat().st_size // 1000, "KB")


def m16_pics():
    """M16 を直して答えが変わった行(22)から、買い 3・売り 3(種 20270102)。同じ値の谷(山)を 2 つに数えていた前の組と、まとめた後の組。"""
    out = OUTDIR / "IX_M16_01.png"; assert not out.exists(), "絵は上書きしない"
    X = I.rd("step_ix_m2.csv.gz"); _m1, d = I.base(); rs = np.random.RandomState(20270102)
    ch = X[X.M16 != X.M16_前]
    pick = [i for s in ("買い", "売り") for i in rs.choice(ch[ch.向き == s].index, min(3, (ch.向き == s).sum()), replace=False)]
    fig, ax = plt.subplots(3, 2, figsize=(16, 12))
    for a5, i in zip(ax.ravel(), pick):
        r = X.loc[i]; T = I.ns(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
        z = d.n_at("M5", T); v = d.arr["M5"][2 if sg > 0 else 1]
        _a, old, _w = I.m16(d, T, sg, merge=False); _b, new, _w2 = I.m16(d, T, sg)
        idx = lambda t: int(np.searchsorted(d.end["M5"], I.ns(t), "left"))
        a = min(idx(new["前の時刻"]), idx(old["前の時刻"]), z - 40) - 4
        candles(a5, d, "M5", a, z); fit(a5, d, "M5", a, z)
        lo, hi = a5.get_ylim(); step = (hi - lo) * .06; a5.set_ylim(lo - step * 3 * (sg > 0), hi + step * 3 * (sg < 0))
        for o, mark, col, dy in ((old, "前", "#7b3294", 1), (new, "後", "#0571b0", 2.3)):
            for k in ("前", "後"):
                q = idx(o[f"{k}の時刻"])
                a5.text(q, v[q] - sg * dy * step, mark, color=col, ha="center", va="center", fontsize=9, fontweight="bold")
            a5.plot([idx(o["前の時刻"]), idx(o["後の時刻"])], [o["前の値段"], o["後の値段"]], color=col, lw=1, ls="--" if mark == "前" else "-")
        word = "谷" if sg > 0 else "山"; chg = "切り上げ" if sg > 0 else "切り下げ"
        a5.set_title(f"{r['id']} {r['向き']}  入る {jst(r['入る時刻_utc'], '%Y-%m-%d %H:%M')}\n"
                     f"前(紫の点線): {word} {old['前の値段']} と {old['後の値段']}(同じ値) → {r['M16_前']}   後(青の線): {new['前の値段']} → {new['後の値段']} = {chg} {r['M16']}", fontsize=10)
    fig.suptitle("実験・観測専用。M16 5分足の底の切り上げ(売りは山の切り下げ)。同じ値のとなりの山谷を1つにまとめた。5分足・入る前の足だけ。緑=上げ・赤=下げ。日本時間", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, .97))
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=80); plt.close(fig); b.seek(0)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    Image.open(b).convert("RGB").quantize(48).save(out, optimize=True); print(out, out.stat().st_size // 1000, "KB")


SUF = sys.argv[1] if len(sys.argv) > 1 else ""
if __name__ == "__main__":
    m16_pics() if SUF == "m16" else main()
