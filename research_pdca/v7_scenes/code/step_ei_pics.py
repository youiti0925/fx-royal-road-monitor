"""実験。観測専用 / READY通知不可 / 売買未使用。手順EI(4): 損切りを直した主の行の絵2枚(ずれの大きい順3・中くらい3)。5分足・入る時刻まで。勝ち負けは描かない。
python -B step_ei_pics.py"""
import hashlib
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


gate = _load("eipg", ROOT / "scripts/picture_gate.py")
E = _load("eimain", HERE / "code/step_ei.py")
np, pd, rd, NS = E.np, E.pd, E.rd, E.NS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False; plt.rcParams["font.weight"] = 500
OUT = ROOT / "docs/research/v7_scenes/step_ei"


def banned():
    line = next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l)
    return set(re.findall(r"[RX]\d{4}|BL\d{4}", line))


def bars(m1, Te, start):
    """1分足(Bid)から5分足を作る。入る時刻より前の1分足だけ(入る足と後は読まない)。"""
    z = m1[(m1.t >= start) & (m1.t < Te)]
    return z.groupby(z.t.dt.floor("5min")).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))


def panel(ax, m1, r, x):
    sg = 1 if r.向き == "買い" else -1; Te = pd.Timestamp(r.入る時刻_utc); sw = pd.Timestamp(x["足"]); five = pd.Timedelta(minutes=5)
    age = int((Te - sw) / five); g = bars(m1, Te, sw - five * max(12, 48 - age))
    at = m1[m1.t == Te]; Eentry = float(r.入る値段); none = r.損切り_前 == ""; old, new, tp = x["前"] if none else float(r.損切り_前), float(r.損切り), float(r.利確)
    # 題の場面と足が合うかを止めて確かめる
    assert len(at) == 1 and abs(float(at["AskOpen" if sg > 0 else "BidOpen"].iat[0]) - Eentry) < 6e-4, (r.id, "入る値段がその時刻の足と違う")
    assert g.index[-1] < Te and Te - g.index[-1] <= pd.Timedelta(days=3), (r.id, "最後の足が題の時刻と合わない", g.index[-1], Te)
    assert sw in g.index and abs(float(g.loc[sw, "l" if sg > 0 else "h"]) - x["山谷"]) < 6e-4, (r.id, "目印の足が違う")
    p = g.index.get_loc(sw); seg = g.iloc[p:]; ext = seg.l if sg > 0 else seg.h
    assert abs((ext.min() if sg > 0 else ext.max()) - x["端"]) < 6e-4 and abs(new - (x["端"] - sg * .01)) < 6e-4 and abs(old - (x["山谷"] - sg * .01)) < 6e-4, (r.id, "端・損切りが合わない")
    for k, q in enumerate(g.itertuples()):
        col = "#d33" if q.c >= q.o else "#17a"; ax.vlines(k, q.l, q.h, color=col, lw=.8); ax.add_patch(plt.Rectangle((k - .35, min(q.o, q.c)), .7, max(abs(q.c - q.o), .001), color=col))
    end = len(g) + 1
    lines = [(Eentry, "black", "-", "入る値段"), (old, "gray", "--", "前の形(置けない)" if none else "前の損切り"), (new, "#c00", "-", "直した損切り"), ]
    low, high = min(g.l.min(), new, old), max(g.h.max(), new, old, Eentry); span = high - low; ax.set_ylim(low - .25 * span, high + .25 * span)
    ys = []
    for v, col, ls, name in sorted(lines):                      # 右の文字は下から順に、重ならない高さへずらす
        ax.hlines(v, -1, end, colors=col, linestyles=ls, lw=1.1); y = v if not ys else max(v, ys[-1] + .075 * span); ys.append(y)
        ax.annotate(f"{name} {v:.3f}", (end, v), xytext=(end + .8, y), fontsize=7, va="center", color=col, arrowprops=dict(arrowstyle="-", color=col, lw=.5))
    ax.axvline(len(g) - .4, color="black", lw=.6, ls=":")
    first = p + int(np.argmax((sg * (x["山谷"] - ext.values)) > 1e-9)); far = p + int(ext.values.argmin() if sg > 0 else ext.values.argmax())
    ax.plot(p, x["山谷"], marker="^" if sg > 0 else "v", ms=11, mfc="none", mec="purple", ls="")
    ax.annotate(f"目印の山谷 {sw:%m-%d %H:%M} {x['山谷']:.3f}", (p, x["山谷"]), fontsize=8, color="purple", xytext=(max(p + 3, 12), .06 if sg > 0 else .91), textcoords=("data", "axes fraction"), ha="center", bbox=dict(fc="white", ec="none", pad=1), arrowprops=dict(arrowstyle="->", color="purple", lw=.8))
    y1 = float(ext.values[first - p]); fx = min(max(first + 7, 8), len(g) - 6)
    ax.annotate(f"越えた足 {g.index[first]:%H:%M}(一番端 {g.index[far]:%H:%M} {x['端']:.3f})", (first, y1), fontsize=8, color="#c60", xytext=(fx, .91 if sg > 0 else .06), textcoords=("data", "axes fraction"), ha="center", bbox=dict(fc="white", ec="none", pad=1), arrowprops=dict(arrowstyle="->", color="#c60", lw=1.4))
    ok, w1, gain, rr = gate.check(sg, Eentry, new, tp)
    if none:
        assert sg * (Eentry - old) <= 1e-9, (r.id, "前の形が置けない理由が違う")
        head = f"前は置けない:目印の{'谷' if sg > 0 else '山'} {x['山谷']:.3f} の1pip外 {old:.3f} が、入る値段 {Eentry:.3f} より{'上' if sg > 0 else '下'}(逆側)\n損切り幅 {w1}pips"
    else: head = f"損切り幅 {gate.check(sg, Eentry, old, tp)[1]}→{w1}pips"
    ax.set_title(f"{r.id} {r.向き} 入る {Te:%Y-%m-%d %H:%M}(世界時) {head}  利確 {tp:.3f} まで {gain}pips={rr:.1f}倍{'' if ok else ' 見送り'}", fontsize=9, color="black" if ok else "#c00")
    ticks = list(range(0, len(g), max(1, len(g) // 8))); ax.set_xticks(ticks); ax.set_xticklabels([f"{g.index[k]:%m-%d %H:%M}" for k in ticks])
    ax.set_xlim(-2, end + 16); ax.tick_params(labelsize=7)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    X = rd("step_dw6_main.csv.gz").set_index("id", drop=False); W, S2 = E.computed(); m1 = E.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    ban = banned()
    pool = [i for i in X.index if X.at[i, "組_合わせ"] == "主" and X.at[i, "直した理由"] and X.at[i, "損切り_前"] and X.at[i, "形"] == "e2" and i not in ban]
    gap = {i: round(100 * abs(float(X.at[i, "損切り"]) - float(X.at[i, "損切り_前"])), 1) for i in pool}
    order = sorted(pool, key=lambda i: (-gap[i], i)); mid = len(order) // 2
    groups = [("ずれの大きい順 3", order[:3]), ("ずれが中くらい 3", order[mid - 1:mid + 2])]
    D = rd("step_dw5_main.csv.gz"); added = [i for i in X.index if i not in set(D.id)]
    groups = [(n_, ids_, no_, 2) for no_, (n_, ids_) in enumerate(groups, 1)] + [("前は損切りが置けなかった行 4", added, 3, None)]
    only = [int(v) for v in sys.argv[2:]]
    print("直った主", len(pool), "ずれ(pips) 最大・真ん中・最小", gap[order[0]], gap[order[mid]], gap[order[-1]])
    for name, ids, no, total in groups:
        if only and no not in only: continue
        assert not set(ids) & ban, ids
        path = OUT / f"EI_S6R_{no:02d}.png"
        k = 2
        while path.exists(): path = OUT / f"EI_S6R_{no:02d}_v{k}.png"; k += 1
        fig, axs = plt.subplots(len(ids), 1, figsize=(10, 3.5 * len(ids)), dpi=80)
        for ax, i in zip(axs, ids):
            r = X.loc[i]; panel(ax, m1, r, S2[("e2", i)]["s6"])
        fig.suptitle(f"実験・観測専用・入ってよいではない  損切りの直し {name}(5分足・入る時刻より前まで)" + (f" {no}/{total}" if total else ""), fontsize=11)
        fig.tight_layout(); fig.savefig(path); plt.close(fig)
        assert path.stat().st_size <= 300_000, path.stat().st_size
        print(path, path.stat().st_size, [(i, gap.get(i)) for i in ids])


if __name__ == "__main__":
    main()
