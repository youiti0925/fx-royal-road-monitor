"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2 の三角の絵の描き直し: K33 を K33_tri(step_cx2_k33tri)で出し、役割の帯が端で切れないようにした版。step_cx2_tri.py の写しを直した物。
数は step_bn_items.one(数える表の三角の行を作った関数)をそのまま呼んで取る。○× は数える表(入る時刻=抜けた足の終わり)、K36 は直した K36_kept。
足は入る時刻までに閉じた物だけ。勝ち負けは計算しない。
python -B code/step_cx2_tri_k33.py 番号:id ..  -> CX2_TK_番号.png"""
import importlib.util
import os
import pickle
import re
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
os.environ["CX2_TRADES"] = "step_cy_trades.csv.gz"; os.environ["CX2_TIME"] = "entry"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import picture_gate as PG                                        # 見出しと入る所の文字は必ずここから
B = _load("cx2tb", "step_cx2_pics_b.py")
np, pd, plt, rd, CX, jst, idx, panel, ROOT = B.np, B.pd, B.plt, B.rd, B.CX, B.jst, B.idx, B.panel, B.ROOT
OUT = B.OUT
KS = "K28 K33 K34 K36 K38 K42 K43".split()
NAMES = dict(K28="終値の実体で抜けた", K33="下の足の反転の型", K34="二つの山(底)の高さ", K36="役割が変わった線", K38="どの型か認識した", K42="実体がATR1倍以上", K43="戻って返した")


def ban():
    got = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l))); assert len(got) == 20
    return got


def facts(ids):
    bn = _load("cx2tbn", "step_bn_items.py"); m1, c, d = bn.A.load(); R = bn.tri_rows(); order = bn.tris(d); new = bn.news(); out = {}
    real = bn.line_entry; got = {}

    def spy(*a):
        got["e"], N = real(*a); return got["e"], N
    bn.line_entry = spy
    for i in ids:
        k = int(np.flatnonzero(R.id == i)[0]); y = R.iloc[k].to_dict(); o = bn.one(d, c, y, order[int(i[2:]) - 1][1], new)
        out[i] = dict(y=y, o={a: str(b) for a, b in o.items()}, e=got["e"]); print(i, o["errors"], flush=True)
    return out, d


def draw(d, i, v, x, k36r, k33r, no):
    y, o, e = v["y"], v["o"], v["e"]; T = np.datetime64(y["c_break_t"], "ns"); sg = 1 if y["c_side"] == "上" else -1; tf = y["tf"]
    assert str(T)[:16] == x["入る時刻_utc"][:16]
    fig = plt.figure(figsize=(21, 12.5)); gs = fig.add_gridspec(3, 3, width_ratios=[1, 1, 1.15], hspace=.22, wspace=.16, left=.035, right=.99, top=.92, bottom=.04)
    k36 = B.k36_info(d, T, sg); assert k36["kept"] == k36r["K36_kept"]
    nm = B.CK_necks(d, T, tf)["bottoms" if sg > 0 else "tops"]
    ln = e["ln"]; line_at = lambda k: ln[1] + ln[3] * (k - ln[0])
    ends = {w: (idx(d, tf, y[f"{w}_a_t"]), float(y[f"{w}_a_px"]), idx(d, tf, y[f"{w}_b_t"]), float(y[f"{w}_b_px"])) for w in ("upper", "lower")}
    first = min(min(q[0], q[2]) for q in ends.values())
    brk = idx(d, "M5", e["brk_t"]) if e["brk_t"] else None; dec = idx(d, "M5", e.get("dec_t") or e["brk_t"]) if e["brk_t"] else None
    n5 = int(np.searchsorted(d.end["M5"], T, "right")); H5, L5, C5 = d.arr["M5"][1], d.arr["M5"][2], d.arr["M5"][3]
    for k, (t, name, _key, count) in enumerate(CX.TFS):
        ax = fig.add_subplot(gs[k // 2, k % 2])
        n = int(np.searchsorted(d.end[t], T, "right"))
        if t == tf: count = int(min(max(60, n - first + 8), 400))
        if t == "M5" and tf != "M5": count = int(min(max(60, n5 - (brk if brk is not None else n5) + 30), 200))
        if t == "H1" and k36["marks"]: count = int(min(max(count, n - min(j for j, _w, _k in k36["marks"]) + 5), 400))
        a, n = panel(ax, d, t, T, count, slice(5, 10) if t in ("W", "D") else slice(5, 16))
        ax.set_title(name + ("(三角の足)" if t == tf else ""), fontsize=11, loc="left"); lo, hi = ax.get_ylim()
        if k36["band"]:
            b0, b1 = k36["band"][1], k36["band"][2]
            if b1 >= lo and b0 <= hi:                              # 帯の上下が両方見えるまで縦の範囲を広げる
                pad = (hi - lo) * .03; ax.set_ylim(min(lo, b0 - pad), max(hi, b1 + pad))
                ax.axhspan(b0, b1, color="#8e44ad", alpha=.16, zorder=0); ax.text(0, b1, "役割の帯(K36)", fontsize=8, color="#6c3483", va="top")
        if t == "H1" and k36["marks"]: B.k36_marks(ax, d, k36, a, sg)
        if t == tf:                                               # 三角の 2 本の線(表の 2 点ずつ)
            for w, word in (("upper", "上の線"), ("lower", "下の線")):
                i0, p0, i1, p1 = ends[w]; sl = (p1 - p0) / (i1 - i0); xs = np.arange(max(min(i0, i1), a), n)
                ax.plot(xs - a, p0 + sl * (xs - i0), color="#b8860b", lw=1.6, zorder=3)
                for j, p in ((i0, p0), (i1, p1)):
                    if a <= j < n: ax.plot(j - a, p, "o", ms=8, mfc="none", mec="#b8860b", mew=1.6, zorder=4)
                j0 = max(i0, a); ax.annotate(word, (j0 - a, p0 + sl * (j0 - i0)), textcoords="offset points", xytext=(6, 8 if w == "upper" else -12), fontsize=8, color="#7d6608")
        if t == "M5" and tf != "M5":                              # 三角の足の線を 5分足の時刻に写す(読みと同じ段つき)
            for w in ("upper", "lower"):
                i0, p0, i1, p1 = ends[w]; sl = (p1 - p0) / (i1 - i0)
                ax.plot(np.arange(n - a), [p0 + sl * (d.n_at(tf, B.CK_prev5(d, j)) - i0) for j in range(a, n)], color="#b8860b", lw=1.4, zorder=3)
        if t in ("M5", tf) and brk is not None:                   # 抜けた足・状態を決めた足・次の足
            marks = [(brk, "外へ出た足", "#000000"), (dec, "決めた足", "#1b5e20"), (dec + 1, "次の足", "#c0392b")]
            if "届いた足は無い" in o["K28_why"]: marks = [(brk, "外へ出た足", "#000000")] + ([(dec, "線の外の最後の足", "#1b5e20")] if dec != brk else [])
            if dec == brk: marks = [(brk, "外へ出た足=決めた足", "#000000")] + [m for m in marks if m[1] == "次の足"]
            for j, word, col in marks:
                if j >= n5: continue
                jj = j if t == "M5" else idx(d, t, str(d.end["M5"][j])[:16])
                if a <= jj < n:
                    yy = d.arr[t][1][jj] if sg > 0 else d.arr[t][2][jj]
                    if t == "M5" or word == "外へ出た足":
                        off = 42 if word.startswith("外へ出た足") else 8 if word == "次の足" else 24
                        ax.annotate(word, (jj - a, yy), textcoords="offset points", xytext=(-52 if word != "次の足" else 22, off * sg), ha="center", fontsize=9, color=col, fontweight="bold",
                                    arrowprops=dict(arrowstyle="->", color=col, lw=1), zorder=8)
        if t == tf and nm["name"] != "なし":
            for no_, key in ((1, "a"), (2, "b")):
                j = idx(d, t, nm[f"{key}_t"])
                if a <= j < n: ax.annotate(f"型{no_}", (j - a, nm[f"{key}_px"]), textcoords="offset points", xytext=(0, -22 if sg > 0 else 14), ha="center", fontsize=10, color="#6c3483", fontweight="bold")
            CX.level(ax, float(nm["neck_px"]), f"首({nm['name']})", "#6c3483", n - a, "--")
        if t == "M5":
            CX.level(ax, float(x["入る値段"]), PG.entry_label(sg, float(x["入る値段"]), float(x["損切り"]), float(x["利確"])), "black", n - a, lw=.9)
            CX.level(ax, float(x["損切り"]), "損切り", "#c0392b", n - a, "--"); CX.level(ax, float(x["利確"]), "利確", "#2471a3", n - a, "--")
        CX.labels(ax)
    has_next = dec is not None and dec + 1 < n5
    num = dict(K28=o["K28_why"] + ("" if has_next else "。次の足は入る時刻より後なので描いていない"),
               K33=f"K33_tri={k33r['K33_tri']}({k33r['理由']})。元の列 K33={x['K33']}。首の型: " + o.get("K33_why", "").split(" / 型の抜け")[0], K34=("二つの山(底)が無い" if x["K34"] == "対象外" else o.get("K34_why", "")),
               K36=(f"帯 {k36['band'][0]} {k36['band'][1]:.3f}〜{k36['band'][2]:.3f}。" if k36["band"] else "") + f"{k36['stage']}: {k36['text']}",
               K38=o["K38_why"], K42=o.get("K42_why", "") + f"(抜けた足から入るまでの一番大きい実体 ATRの {o.get('k42_max_body_atr')} 倍)", K43="三角は抜けた足の終わりで入る(戻りを待たない)ので対象外")
    local = lambda m: str(np.datetime64(m[0], "m") + CX.JST)[5:].replace("T", " ")      # 数の中の時刻(UTC)を日本時間に
    num = {k_: re.sub(r"(?:\d{4}-)?\d\d-\d\dT\d\d:\d\d", lambda m: local(m) if len(m[0]) > 11 else local(["2022-" + m[0]]), t_) for k_, t_ in num.items()}
    rules = dict(K28="実体の終値で ATR×0.3 以上外へ+次の足も同じ向き", K33="首の型が成立で○。無ければ三角の抜けが K28 ○ の時だけ○、0.3ATR 未満・次の足まだ=まだ、戻った=×", K34="高さの差 ATR×0.5 以内", K36="2回抑えられ、強く抜け、逆の役になった帯で入る。抜け返されたら×", K38="型の名前が付く", K42="抜けの向きに実体 ATR×1.0 以上の足", K43="線まで戻り、返す")
    axt = fig.add_subplot(gs[:, 2]); axt.axis("off"); yy = 1.0
    for item in KS:
        mark = k36["kept"] if item == "K36" else k33r["K33_tri"] if item == "K33" else x[item]; col = {"○": "#1e8449", "×": "#c0392b"}.get(mark, "#555555")
        axt.text(0, yy, f"{mark}  {item} {NAMES[item]}", fontsize=13, fontweight="bold", color=col, va="top"); yy -= .024
        for line in textwrap.wrap("数: " + num[item], 47): axt.text(.02, yy, line, fontsize=10.5, va="top"); yy -= .0185
        for line in textwrap.wrap("決まり: " + rules[item], 47): axt.text(.02, yy, line, fontsize=10, va="top", color="#555555"); yy -= .0178
        yy -= .012
    diff = [k for k in ("K28", "K38", "K42") if o.get(k) != x[k]]
    if diff: axt.text(0, yy, "呼び直した答えが表と違う: " + " ".join(f"{k}={o.get(k)}" for k in diff), fontsize=11, color="#c0392b", va="top")
    head = PG.headline(sg, float(x["入る値段"]), float(x["損切り"]), float(x["利確"]))
    fig.suptitle(f"実験・観測専用   三角   {i}  {x['向き']}  入る {jst(x['入る時刻_utc'])}(日本時間、抜けた足の終わり)   {head}\n足は入る時刻までに閉じた物だけ。金色=三角の2本の線と元の2点、紫=首と役割の帯", fontsize=13)
    p = OUT / f"CX2_TK_{no:02d}.png"; fig.savefig(p, dpi=85); plt.close(fig)
    from PIL import Image
    for colors in (96, 64, 48, 32, 24):                           # 1 枚 300KB 以下
        if p.stat().st_size <= 300_000: break
        Image.open(p).convert("RGB").quantize(colors=colors).save(p, optimize=True)
    assert p.stat().st_size <= 300_000, (p.name, p.stat().st_size)
    print(p.name, i, p.stat().st_size, "表と違う", diff, "見出し", head)


def main(args):
    nos = dict((a.split(":")[1], int(a.split(":")[0])) for a in args); ids = list(nos)
    assert not set(ids) & ban()
    X = rd("step_cy_trades.csv.gz").set_index("id"); K = rd("step_cx2_k36.csv.gz").set_index("id"); got, d = facts(ids)
    Q = rd("step_cx2_k33tri.csv.gz").set_index("id")
    for i in ids: draw(d, i, got[i], X.loc[i], K.loc[i], Q.loc[i], nos[i])


if __name__ == "__main__":
    main(sys.argv[1:])
