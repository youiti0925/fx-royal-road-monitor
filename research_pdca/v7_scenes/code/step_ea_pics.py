"""実験。観測専用 / READY通知不可 / 売買未使用。手順EA(4): 3つの根拠の値段を1枚に描く。主で axis_n>=2 から種で3枚 + 3個の行を1枚。
入る時刻までに閉じた1時間足だけ。勝ち負けは読まない。同じ名前は書き換えない。python -B step_ea_pics.py  -> docs/research/v7_scenes/step_ea/EA_<id>.png"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


P = _load("eap", "step_dv_pics.py"); K = _load("eak", "step_cx2_k36.py"); BI2 = _load("eabi2", "step_bi2_table.py")
np, pd, plt, rd = P.np, P.pd, P.plt, P.rd
read = BI2.read
gate = _load("eapg", "../../../scripts/picture_gate.py")                 # 見出しの文は scripts/picture_gate から
OUT = ROOT / "docs/research/v7_scenes/step_ea"


def plan():
    A = rd("step_ea_axes.csv.gz"); m = A[(A.組_3回 == "主") & (A.axis_n.astype(int) >= 2)]
    ban = set(re.findall(r"(?<![A-Z])(?:BL|R|X)\d{4}", (HERE / "FINAL32.md").read_text(encoding="utf-8")))
    ids = sorted(i for i in m.id if i[:6 if i.startswith("BL") else 5] not in ban)
    three = [i for i in ids if m.set_index("id").axis_n[i] == "3"]; two = [i for i in ids if i not in three]
    rng = np.random.RandomState(20270106)
    return list(rng.choice(two, 3, replace=False)) + three[:1], len(m), m.axis_n.value_counts().to_dict()


def levels(d, A, i, T, sg):
    """-> {軸: (下, 上, 呼び名)}。表の距離と合うことを確かめる。"""
    a = A.loc[i]; px = float(a.入る値段); got = {}
    w = read.wave_big(d, "H4", T)
    if a.K31 == "○" and w["dir"] != 0 and w["ok"]:
        q = BI2.k31(d, T, sg, f"{w['depth']:.3f}")
        if q["k31C_start_px"] != "":
            s, e = float(q["k31C_start_px"]), float(q["k31C_end_px"]); lo, hi = sorted((e + .5 * (s - e), e + .618 * (s - e))); got["fib"] = (lo, hi, "戻りの帯(4時間足の脚の50〜61.8%)")
    if a.K33_main == "○":
        t = rd("step_dt_k33.csv.gz").set_index("id").loc[i]
        if a.pat_src == "首": got["pat"] = (float(t.首), float(t.首), f"型の線({t.型}の首)")
        elif a.pat_src:
            v = float(rd("step_bl_tri.csv.gz").set_index("id").at[i.replace("_cf", ""), "c_line_px"]); got["pat"] = (v, v, "型の線(三角の抜けた線)")
    if a.K36 == "○":
        rp = K.kept(d, T, sg)["rp"]; got["flip"] = (float(rp["lo"]), float(rp["hi"]), f"役割が変わった帯({P.TFJ[rp['tf']]})")
    for k, (lo, hi, _n) in got.items():
        dist = 100 * max(lo - px, px - hi, 0.0); assert abs(dist - float(a[k + "_dist_pips"])) <= .11, ("距離が表と違う", i, k, dist, a[k + "_dist_pips"])
    return got


def draw(d, A, W, i):
    a = A.loc[i]; T = P.NS(a.入る時刻_utc); w = W.loc[i]; sg = 1 if w.向き == "買い" else -1
    px, stop, tp = float(w.入る値段), float(w.損切り), float(w.利確_3回); atr = float(a.atr_h1_pips); got = levels(d, A, i, T, sg)
    n = d.n_at("H1", T); s = max(n - 150, 0)
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .07, .72, .76]); P.candles(ax, d, "H1", s, n, 8, extra=4)
    y0, y1 = ax.get_ylim(); ys = [px, stop, tp] + [v for g in got.values() for v in g[:2]]
    y0, y1 = min([y0] + ys), max([y1] + ys); p = (y1 - y0) * .04; ax.set_ylim(y0 - p, y1 + p)
    col = dict(fib="#f9a825", pat="#00838f", flip="#1565c0")
    for k, (lo, hi, _nm) in got.items():
        if hi - lo > 1e-9: ax.axhspan(lo, hi, color=col[k], alpha=.25, zorder=0)
        else: ax.axhline(lo, color=col[k], ls="-.", lw=1.8)
    for v, c, t in ((px, "#000000", "入る値段" if gate.check(sg, px, stop, tp)[0] else gate.entry_label(sg, px, stop, tp)), (stop, "#c62828", "損切り"), (tp, "#2e7d32", "利確")):
        ax.axhline(v, color=c, ls="--", lw=1.1, zorder=3); ax.text(-.5 if c == "#000000" else n - s + 3.5, v, f"{t} {v:.3f}", ha="left" if c == "#000000" else "right", va="bottom", fontsize=9.5, color=c, bbox=dict(fc="white", ec="none", alpha=.8, pad=1))
    ax.set_title("1時間足(入る時刻までに閉じた足)。右の欄が3つの根拠の値段と、入る値段からの距離", fontsize=11)
    names = dict(fib="戻りの帯", pat="型の線", flip="役割が変わった帯"); item = dict(fib="K31", pat="K33_main", flip="K36"); y = .78
    for k in ("fib", "pat", "flip"):
        if k in got:
            lo, hi, nm = got[k]; dist = 100 * max(lo - px, px - hi, 0.0); ok = a["ax_" + k] == "○"
            val = f"{lo:.3f}" if hi - lo < 1e-9 else f"{lo:.3f}〜{hi:.3f}"
            text = f"{nm}\n  {val}\n  入る値段から {dist:.1f}pips = ATRの{dist / atr:.2f}本\n  軸 {'○(1本以内)' if ok else '×(1本より遠い)'}"
        else:
            text = f"{names[k]}\n  この行は {item[k]} が {a[item[k]]}\n  軸 ×(値段なし)"
        fig.text(.79, y, text, fontsize=11, va="top", color=col[k], bbox=dict(fc="white", ec=col[k], lw=1.2, pad=5)); y -= .2
    fig.text(.79, y, f"1時間足 ATR {atr:.1f}pips\n根拠の数 {a.axis_n}(前は {a.axis_n_前})\nK36 {a.K36}(前は {a.K36_前})", fontsize=11, va="top")
    fig.text(.01, .975, f"EA {i}  根拠の数={a.axis_n}  {w.向き}  入る {P.jy(a.入る時刻_utc)}(日本時間) {px:.3f}   {gate.headline(sg, px, stop, tp)}", fontsize=13.5)
    on = [names[k] for k in ("fib", "pat", "flip") if a["ax_" + k] == "○"]
    fig.text(.01, .943, "根拠:入る値段から1時間足ATR1本以内にあるのは " + "・".join(on), fontsize=12, color="#1b5e20")
    fig.text(.01, .915, "実験・観測専用・入ってよいではない。入った後は描かない。利確は手順DW4(3回)の値。", fontsize=9.5, color="#555555")
    OUT.mkdir(parents=True, exist_ok=True); path = OUT / f"EA_{i}.png"; m = 1
    while path.exists():
        m += 1; path = OUT / f"EA_{i}_v{m}.png"
    from PIL import Image
    fig.savefig(path, dpi=85); plt.close(fig)
    if path.stat().st_size > 300_000: Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(path.name, path.stat().st_size, flush=True)


if __name__ == "__main__":
    ids, total, dist = plan(); print("主で2以上", total, dist, "選んだ", ids)
    old = " ".join(p.name for p in (ROOT / "docs/research/v7_scenes/step_dt").glob("*.png"))
    A = rd("step_ea_axes.csv.gz").set_index("id"); W = rd("step_dw4_target3.csv.gz").set_index("id"); d = K.context()
    for i in ids:
        if re.search(rf"_{i}(_v\d+)?\.png", old): print(i, "DT の絵と同じ")
        else: draw(d, A, W, i)
