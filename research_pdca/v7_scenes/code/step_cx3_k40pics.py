"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。K40 の絵 4 枚(三角 × とまだ、線の「K40 × / K40_s2 ○」2 場面)。足は入る時刻まで。
python -B code/step_cx3_k40pics.py [line]
線の行は別の Judge を使う(三角で差し替えた J.one を使い回すと、別の場面の足が描かれる)。"""
import importlib.util
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


L = _load("c3pl", "step_cx3_k40s2.py"); R5, R3, rd, np, pd, K24, OK, NG = L.R5, L.R3, L.rd, L.np, L.pd, L.K24, L.OK, L.NG
TRO = _load("c3po", "step_cx2_trirows_out.py")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from PIL import Image
for f in fm.findSystemFonts():
    if "gothic" in f.lower() or "cjk" in f.lower():
        fm.fontManager.addfont(f); plt.rcParams["font.family"] = fm.FontProperties(fname=f).get_name(); break
jst = R3.jst


def draw(C, x, tri, out_name, text, marks):
    b = C.J.b5; sg = 1 if x["向き"] == "買い" else -1; T = x["入る時刻_utc"][:16]
    if tri:
        r = C.k24(x); brk, n = r["brk"], r["n"]
    else:
        r = K24.one(C.J, x["id"], T); brk, n, line = r["_o"]["_brk"], r["_o"]["_n"], r["_o"]["_line"]
    Z = R5.zones(C, x); E, st, G = float(x["入る値段"]), float(x["損切り"]), float(x["利確"])
    a = max(min(brk - 20, n - 70), n - 220, 0); J = range(a, n); xs = np.arange(len(J))
    fig, ax = plt.subplots(figsize=(15, 8.2), dpi=100)
    for i, j in enumerate(J):
        col = "#e0524a" if b["c"][j] >= b["o"][j] else "#3b6fd1"
        ax.vlines(i, b["l"][j], b["h"][j], color=col, lw=.8); ax.add_patch(plt.Rectangle((i - .35, min(b["o"][j], b["c"][j])), .7, max(abs(b["c"][j] - b["o"][j]), .001), color=col))
    if tri:
        lines = []
        for t, word in (("upper", "三角の上の線"), ("lower", "三角の下の線")):
            f = C.lines(x, t); lines.append((word, [f(j) for j in J]))
    else:
        lines = [("抜けた線", [float(line(j)) for j in J])]
    lo, hi = min(b["l"][a:n].min(), st, E, *[min(v) for _w, v in lines]), max(b["h"][a:n].max(), st, E, *[max(v) for _w, v in lines]); pad = .25 * (hi - lo); lo, hi = lo - pad, hi + pad
    last = b["end"][n - 1]; t_ = np.datetime64(T, "ns"); assert t_ - np.timedelta64(10, "m") < last <= t_, ("足と行が合わない", x["id"], str(last), T)
    print(x["id"], "絵の最後の足", str(last)[:16], "入る時刻", T, "(UTC)。10分以内", flush=True)
    for word, v in lines:
        ax.plot(xs, v, color="#b7861b", lw=1.6); ax.text(0, v[0], word, fontsize=10, color="#8a6510", va="bottom")
    seen = [z for z in Z if z[1] >= lo and z[0] <= hi]
    for z0, z1, name in seen:
        ax.axhspan(z0, z1, color="#16a085" if name == "4時間足の戻りの帯" else "#2471a3", alpha=.16, zorder=0); ax.text(len(J) * .38, min(z1, hi - .04 * (hi - lo)), f"上の足の帯: {name} {z0:.3f}〜{z1:.3f}", fontsize=8.5, color="#1a5276", va="bottom")
    near = sorted([z for z in Z if z not in seen], key=lambda z: abs((z[0] + z[1]) / 2 - E))[:2] if tri else []
    ax.text(1, lo + .02 * (hi - lo), f"上の足の帯 {len(Z)} 本のうち絵の中は {len(seen)} 本" + ("。外で近いのは " + "、".join(f"{z[2]} {(z[0] + z[1]) / 2:.3f}" for z in near) if near else ""), fontsize=10, color="#1a5276")
    if lo < G < hi:
        ax.axhline(G, color="#2471a3", ls="--", lw=1); ax.text(len(J) + 1, G, f"利確 {G:.3f}", fontsize=10, color="#2471a3", va="center")
    else:
        ax.text(len(J) + 1, hi if G > hi else lo, f"利確 {G:.3f}\n(絵の外{'↑' if G > hi else '↓'})", fontsize=10, color="#2471a3", va="top" if G > hi else "bottom")
    ax.axhline(E, color="black", lw=.9); ax.text(len(J) + 1, E, f"入る {E:.3f}", fontsize=10, va="center")
    ax.axhline(st, color="#c0392b", ls="--", lw=1); ax.text(len(J) + 1, st, f"損切り {st:.3f}", fontsize=10, color="#c0392b", va="center")
    for k, (t, word, col, dy, side) in enumerate(marks(brk)):
        j = int(np.searchsorted(b["end"], np.datetime64(t, "ns"), "left")) if isinstance(t, str) else t
        if not a <= j < n:
            continue
        price = b["l"][j] if side else b["h"][j]
        ax.annotate(word, (j - a, price), (max(j - a - int((.28 + .22 * k) * len(J)), 2), float(np.clip(price + (-dy if side else dy) * (hi - lo), lo + .07 * (hi - lo), hi - .1 * (hi - lo)))), fontsize=10, color=col, arrowprops=dict(arrowstyle="->", color=col))
    ax.set_xlim(-2, len(J) + 22); ax.set_ylim(lo, hi)
    tk = xs[::max(len(J) // 8, 1)]; ax.set_xticks(tk); ax.set_xticklabels([jst(b["end"][a + i]) for i in tk], fontsize=9)
    ax.set_title(f"実験・観測専用  {'三角' if tri else '線の行'} {x['id']}  {x['向き']}  5分足  入る {jst(x['入る時刻_utc'])}(日本時間)  {PG.headline(sg, E, st, G)}\n{text}。足は入る時刻までに閉じた物だけ", fontsize=11.5)
    fig.tight_layout(); buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    data = buf.getvalue(); q = 256
    while len(data) > 300000:
        t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(t, "PNG", optimize=True); data = t.getvalue(); q //= 2
    out = ROOT / "docs/research/v7_scenes/step_cx2"; p = out / f"{out_name}.png"; v = 1
    while p.exists():
        v += 1; p = out / f"{out_name}_v{v}.png"
    p.write_bytes(data); print(p.name, x["id"], len(data), text)


def main():
    rs = np.random.RandomState(515); C = R3.Ctx(); T5 = rd("step_cx2_trirows5.csv.gz"); ban = TRO.ban()
    ok = T5[(T5.印_最後の20 == NG)].drop_duplicates(["入る時刻_utc", "向き"])
    # 三角: × と、まだ(K40_s2 は ○)
    for no, z in () if "line" in sys.argv else ((1, ok[(ok.K40 == NG) & (ok.K40_s2 == NG)]), (2, ok[(ok.K40 == R3.UNK) & (ok.K40_s2 == OK)])):
        x = z.iloc[rs.randint(len(z))].to_dict(); sg = 1 if x["向き"] == "買い" else -1

        def marks(brk, x=x, sg=sg):
            m = [(brk, f"外へ出た足 {jst(C.J.b5['end'][brk])}", "black", .18, sg < 0)]
            if x["K40_s2"] == OK:
                m.append((x["K40_s2_bar_t"], f"印の足(K40_s2) {jst(x['K40_s2_bar_t'])}\n{x['K40_s2_bar_name']}", "#7d3c98", .16, sg > 0))
            return m
        why = x["K40_why"].split("。")[1].replace(" → ×", "").replace(" → まだ", "")
        draw(C, x, True, f"CX3_K40_{no:02d}", f"K40 = {x['K40']}({why}) / K40_s2(印の足) = {x['K40_s2']}", marks)
    # 線の行: K40 × / K40_s2 ○(主)。選んだ印が違う物を 1 枚ずつ
    S2 = rd("step_cx3_k40s2.csv.gz"); M = rd("step_dw5_main.csv.gz").set_index("id")
    z = S2[(S2.K40_今 == NG) & (S2.K40_s2 == OK) & (S2.組_合わせ == "主") & ~S2.id.isin(ban)]
    C = L.Ctx()
    for no, part in ((3, z[z.印の種類 == "帯の外で閉じたひげの足"]), (4, z[z.印の種類 == "ピンバー"])):
        q = part[part.id == {3: "X0818", 4: "X3930"}[no]].iloc[0].to_dict(); m = M.loc[q["id"]]          # 最初の絵と同じ 2 場面
        x = dict(id=q["id"], 向き=q["向き"], 入る時刻_utc=q["時刻"], 入る値段=m["入る値段"], 損切り=m["損切り"], 利確=m["利確"]); sg = 1 if x["向き"] == "買い" else -1

        j_ = int(np.searchsorted(C.J.b5["end"], np.datetime64(q["足の時刻"], "ns"), "left")); c_ = C.J.candle(j_)
        assert q["名前の付く反転の足がある"] == NG and not L.BK.I.rev_candle(c_, sg)
        reason = f"帯に重なる印の足は今の K40 の反転の足でない(ひげ = 普段の値幅の {c_['lw' if sg > 0 else 'uw']:.2f} 倍、実体 {c_['body']:.2f} 倍。片側ひげは 0.5 倍以上が要る)"

        def marks(brk, q=q, sg=sg):
            return [(brk, f"抜けた足 {jst(C.J.b5['end'][brk])}", "black", .18, sg < 0),
                    (q["足の時刻"], f"印の足 {jst(q['足の時刻'])}\n{q['印の種類']}\n当たった帯: {q['帯']} {q['帯_下']}〜{q['帯_上']}", "#7d3c98", .2, sg > 0)]
        t_ = np.datetime64(x["入る時刻_utc"][:16], "ns"); r_ = K24.one(C.J, x["id"], x["入る時刻_utc"][:16])
        assert t_ - np.timedelta64(10, "m") < C.J.b5["end"][r_["_o"]["_n"] - 1] <= t_ and abs(C.J.b5["c"][r_["_o"]["_n"] - 1] - float(x["入る値段"])) < 1, ("足と行が合わない", x["id"])
        draw(C, x, False, f"CX3_K40_{no:02d}", f"K40 今 = × / K40_s2(印の足が「{q['帯']}」に重なる) = ○\n今の×の理由: {reason}", marks)


if __name__ == "__main__":
    main()
