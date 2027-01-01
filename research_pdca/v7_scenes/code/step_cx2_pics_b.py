"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2 の分け B: K28 K33 K34 K36 K38 K39 K42 K43 の ○× を目で確かめる絵。
並べ方は step_cx1 と同じ(左に 6 つの足、右に 項目・○×・数・決まり)。足は入る時刻までに閉じた物だけ。勝ち負けは計算しない。
python3 -B step_cx2_facts.py id..  のあと  python3 -B step_cx2_pics_b.py id..
K39 は行ごとの○×ではなく、今の読みの山谷と前のアプリの波の点を重ねて見せる(FIX_HISTORY 1513 行目の決め)。"""
import importlib.util
import pickle
import re
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
for p in ("v7_reading/code", "v6/code", "v5/code"): sys.path.append(str(ROOT / "research_pdca" / p))


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG
CX = _load("cx2bcx1", "step_cx1_pics.py"); FX = _load("cx2bfx", "step_cx2_facts.py")
np, pd, plt, rd, JST = CX.np, CX.pd, CX.plt, CX.rd, CX.JST
OUT = ROOT / "docs/research/v7_scenes/step_cx2"
KS = "K28 K33 K34 K36 K38 K39 K42 K43".split()


def jst(t):
    return str(np.datetime64(t, "m") + JST)[5:].replace("T", " ")


def panel(ax, d, tf, T, count, fmt):
    o, h, l, c = d.arr[tf]; end = d.end[tf]; n = int(np.searchsorted(end, T, "right")); a = max(n - count, 0); assert end[n - 1] <= T
    CX.candles(ax, o[a:n], h[a:n], l[a:n], c[a:n], end[a:n], fmt); ax.set_xlim(-1, n - a + max(8, (n - a) // 5))
    return a, n


def idx(d, tf, t):
    return int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))


def text_rows(v, x):
    """-> [(項目, ○×, 測った数, 決まり)]。○× は表(x)の値。数は facts の控え。"""
    wy, F, neck, k39 = v["wy"], v["F"], v["neckc"], v["k39"]; one = F["one"]
    m = re.search(r"抜け幅([\d.]+)pips=5分ATRの([\d.]+)倍.*?次の足は(同じ向き|逆)[((]([+\-\d.]+)pips", one.get("K28_why", ""))
    n28 = f"抜けの足の実体が線の外へ {m[1]}pips = 5分ATRの {m[2]} 倍。次の足は{m[3]}({m[4]}pips)" if m else one.get("K28_why", "")
    nm = v["necks"]["bottoms" if v["side"] == "買い" else "tops"]
    n33 = (f"首の型={nm['name']}、首 {nm['neck_px']:.3f}。首がはっきり={'○' if neck.get('neck_is_extreme') == '○' and neck.get('neck_head_out') != '×' else '×'}"
           f"(型より外の値段が {neck.get('neck_extreme_excess_atr')}ATR ある。0 以下なら一番外)") if nm["name"] != "なし" else "入る向きの二つの山(底)・三尊が無い"
    bf = F.get("bf5", {})
    m = re.search(r"差([\d.]+)pips=.*?の([\d.]+)倍", one.get("K34_why", ""))
    n34 = f"2つの高さの差 {m[1]}pips = ATRの {m[2]} 倍。間の振れ(実体の端から)= ATRの {bf.get('k34_mid_body_atr')} 倍" if m else "二つの山(底)が無い"
    n36 = wy.get("K36", "").split("(step_au")[0]
    n36 += "。どの条件で○×が決まったかは、まだ数で出せていない"
    n38 = wy.get("K38", "") + (f"。首の型は首がはっきりの時だけ○(型より外 {neck.get('neck_extreme_excess_atr')}ATR)" if neck else "")
    n39 = (f"同じ点 {k39['same']}・前のアプリだけ {k39['old_only']}・今の読みだけ {k39['new_only']}。前のアプリの型={k39['best'].get('kind', 'なし')}"
           f"({'まだ候補' if k39['best'].get('status') == 'forming' else k39['best'].get('status', '')})、今の型={nm['name']}")
    k42 = F.get("k42", {})
    n42 = f"抜けた足から入るまでの、入る向きの一番大きい実体 = ATRの {k42.get('k42_max_body_atr')} 倍"
    w = one.get("K43_why", "")
    d1 = re.search(r"深さ([\d.]+)ATR", w); d2 = re.search(r"戻り(\d+)回", w); d3 = re.search(r"返しの幅[^ ]*?([\d.]+)pips", w)
    b3 = F.get("bb3", {}); b3 = b3[0] if isinstance(b3, tuple) else b3
    n43 = (f"戻りの回数 {d2[1] if d2 else '?'} 回。戻りの深さ = 抜けた後に進んだ幅から {b3.get('k43_depth_atr_movepre_scene')}ATR"
           f"(進んだ幅 {b3.get('k43_movepre_pips')}pips)")
    return [
        ("K28 終値の実体で抜けた", x["K28"], n28, "実体の終値で ATR×0.3 以上外へ+次の足も同じ向き"),
        ("K33 下の足の反転の型", x["K33"], n33, "二つの山(底)・三尊が首を実体で抜けて成立。首がはっきりしない型は×(AIの仮)"),
        ("K34 二つの山(底)の高さ", x["K34"], n34, "高さの差 ATR×0.5 以内、かつ間の振れ ATR×0.5 以上(後はAIの仮)"),
        ("K36 役割が変わった線", x["K36"], n36, "2回抑えられ、強く抜け、逆の役になった帯で入る"),
        ("K38 どの型か認識した", x["K38"], n38, "型の名前が付き、形がはっきりしている"),
        ("K39 波の形(○×なし)", "—", n39, "型の点を1つずつ絵で示す。「型を見る足」の絵:●今の読み ◇前のアプリ"),
        ("K42 実体がATR1倍以上", x["K42"], n42, "抜けの向きに実体 ATR×1.0 以上の足"),
        ("K43 戻って返した", x["K43"], n43, "線まで戻り、深さ ATR×0.3〜1.0、戻り1〜2回"),
    ]


def draw(d, i, v, x, no):
    T = np.datetime64(v["T"], "ns"); sg = 1 if v["side"] == "買い" else -1; stf, ltf = v["stf"], v["ltf"]
    fig = plt.figure(figsize=(21, 12.5)); gs = fig.add_gridspec(3, 3, width_ratios=[1, 1, 1.15], hspace=.22, wspace=.16, left=.035, right=.99, top=.92, bottom=.04)
    wy_band = re.search(r"帯 (\w+) ([\d.]+)〜([\d.]+)", v["wy"].get("K36", ""))
    nm = v["necks"]["bottoms" if sg > 0 else "tops"]
    for k, (tf, name, _key, count) in enumerate(CX.TFS):
        ax = fig.add_subplot(gs[k // 2, k % 2])
        if tf == "M5":
            starts = [idx(d, "M5", v["ev"].get("a_t") or v["T"])]
            count = int(min(max(int(np.searchsorted(d.end["M5"], T, "right")) - min(starts) + 5, 60), 170))
        a, n = panel(ax, d, tf, T, count, slice(5, 10) if tf in ("W", "D") else slice(5, 16))
        ax.set_title(name + ("(場面の線の足)" if tf == ltf else "") + ("(型を見る足)" if tf == stf else ""), fontsize=11, loc="left")
        lo, hi = ax.get_ylim()
        if wy_band:
            b0, b1 = float(wy_band[2]), float(wy_band[3])
            if b1 >= lo and b0 <= hi:
                ax.axhspan(max(b0, lo), min(b1, hi), color="#8e44ad", alpha=.16, zorder=0); ax.text(0, min(b1, hi), "役割の帯(K36)", fontsize=8, color="#6c3483", va="top")
        if tf == ltf and v["ln"] is not None:                      # 場面の線と触れた点
            ia, pa, ib, sl, tc = v["ln"]; xs = np.arange(max(ia, a), n)
            ax.plot(xs - a, pa + sl * (xs - ia), color="#b8860b", lw=1.6, zorder=3)
            for p, word in [(ia, "線の端"), (ib, "線の端")] + [(int(t), "触れ") for t in tc]:
                if a <= p < n:
                    y = pa + sl * (p - ia); ax.plot(p - a, y, "o", ms=8, mfc="none", mec="#b8860b", mew=1.6, zorder=4)
                    ax.annotate(word, (p - a, y), textcoords="offset points", xytext=(0, -14 if sg > 0 else 8), ha="center", fontsize=8, color="#7d6608")
        if tf == "M5":
            lo, hi = ax.get_ylim()
            marks = [(t, w) for t, w in ((v["ev"].get("brk_t"), "①"), (v["ev"].get("dec_t"), "②"), (v["ev"].get("touch_t"), "③"), (v["ev"].get("back_t"), "④")) if t]
            for m, (t, w) in enumerate(marks):
                j = idx(d, "M5", t)
                if a <= j < n:
                    ax.axvline(j - a, color="#2e7d32", ls=":", lw=1, zorder=1); ax.text(j - a, hi - (hi - lo) * (.04 + .08 * m), w, fontsize=10, color="#1b5e20", ha="center")
            CX.level(ax, float(x["入る値段"]), PG.entry_label(sg, float(x["入る値段"]), float(x["損切り"]), float(x["利確"])), "black", n - a, lw=.9)
            CX.level(ax, float(x["損切り"]), "損切り", "#c0392b", n - a, "--"); CX.level(ax, float(x["利確"]), "利確", "#2471a3", n - a, "--")
        if tf == stf:                                              # 型の点と首、K39 の重ね
            o_, h, l, c = d.arr[tf]; k39 = v["k39"]
            for pts, mk, col, ms, off in ((k39["new"], "o", "black", 4, 0), (k39["old"], "D", "#e67e22", 8, 0)):
                for p, s in pts:
                    if a <= p < n:
                        y = h[p] if s == "H" else l[p]
                        ax.plot(p - a, y, mk, ms=ms, mfc="none" if mk == "D" else col, mec=col, mew=1.4, zorder=5)
            if nm["name"] != "なし":
                for no_, key in ((1, "a"), (2, "b")):
                    j = idx(d, tf, nm[f"{key}_t"])
                    if a <= j < n:
                        ax.annotate(f"型{no_}", (j - a, nm[f"{key}_px"]), textcoords="offset points", xytext=(0, -24 if sg > 0 else 16), ha="center", fontsize=10, color="#6c3483", fontweight="bold")
                CX.level(ax, float(nm["neck_px"]), f"首({nm['name']})", "#6c3483", n - a, "--")
        CX.labels(ax)
    axt = fig.add_subplot(gs[:, 2]); axt.axis("off"); y = 1.0
    for item, mark, num, rule in text_rows(v, x):
        col = {"○": "#1e8449", "×": "#c0392b"}.get(mark, "#555555")
        axt.text(0, y, f"{mark}  {item}", fontsize=13, fontweight="bold", color=col, va="top"); y -= .024
        for line in textwrap.wrap("数: " + num, 47):
            axt.text(.02, y, line, fontsize=10.5, va="top"); y -= .0185
        for line in textwrap.wrap("決まり: " + rule, 47):
            axt.text(.02, y, line, fontsize=10, va="top", color="#555555"); y -= .0178
        y -= .012
    diff = [k for k in KS if k != "K39" and v["A"].get(k) != x[k]]
    if diff: axt.text(0, y, "作り直した答えが表と違う: " + " ".join(f"{k}={v['A'].get(k)}" for k in diff), fontsize=11, color="#c0392b", va="top")
    head = PG.headline(sg, float(x["入る値段"]), float(x["損切り"]), float(x["利確"]))
    fig.suptitle(f"実験・観測専用   {i}  {v['side']}  入る {jst(v['T'])}(日本時間)   {head}\n足は入る時刻までに閉じた物だけ。緑の点線=5分足の出来事(①外へ出た ②抜けた ③戻った ④返した)、金色=場面の線と触れた点、紫=首と役割の帯", fontsize=13)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"CX2_B_{no:02d}.png"; fig.savefig(p, dpi=85); plt.close(fig)
    if p.stat().st_size > 500_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(colors=96).save(p, optimize=True)
    print(p.name, i, p.stat().st_size, "表と違う", diff)


def main(ids):
    store = pickle.loads(FX.cache().read_bytes()); X = rd(FX.TRADES).set_index("id"); d = CX.Data().d
    ban = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(l for l in (HERE / "FINAL32.md").read_text().splitlines() if "最後の 20(" in l))); assert len(ban) == 20
    for no, i in enumerate(ids, 1):
        assert i not in ban; draw(d, i, store[i], X.loc[i], no)


if __name__ == "__main__":
    main(sys.argv[1:])
