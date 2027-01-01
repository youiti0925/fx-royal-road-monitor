"""実験。観測専用 / READY通知不可 / 売買未使用。手順BY: K09 の違いを原因ごとに1枚。届いた線と届いた足に印。場面の時刻より後の足は描かない。"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = HERE.parents[1] / "docs/research/v7_scenes/step_by"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod); return mod


S = _load("v7bys", HERE / "code/step_by_k09.py")
F = _load("v7byf", HERE / "code/step_bf_check.py"); F.setup(); plt = F.plt
np, pd, R, C = S.np, S.pd, S.R, S.C
B, P, facts = S.load()
Y = S.read_csv(TAB / "step_by_k09.csv.gz")
K31 = S.read_csv(TAB / "step_bm_items.csv.gz")[["id", "K31"]]
Y = Y.merge(K31, on="id")
last = "X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split()
Y = Y[~Y.id.isin(last) & (Y.K09_bx != Y.K09_now)]
rng = np.random.RandomState(20270122)
want = ["0 行き過ぎて戻した形も数える", "a 4時間の線の山谷", "b 見る足の本数", "c 近さの幅", "d 戻りの帯(K31C・日足の帯)", "g 端の値段だけ(今の形)"]
order = "abcdefg"
OUT.mkdir(parents=True, exist_ok=True)
for f in OUT.glob("BY_*.png"): f.unlink()


def candles(ax, b, T, bars):
    n = R.n_at(b, T); a = n - bars; o, h, l, c = (b[k][a:n] for k in "ohlc"); t = np.arange(len(c))
    assert b["end"][n - 1] <= T
    col = np.where(c >= o, "#d62728", "#1f77b4"); ax.vlines(t, l, h, color=col, lw=.7); ax.vlines(t, np.minimum(o, c), np.maximum(o, c) + 1e-4, color=col, lw=2.6 if bars < 150 else 1.3)
    ticks = list(range(0, len(c), max(1, len(c) // 5))); ax.set_xticks(ticks); ax.set_xticklabels([F.jst(b["end"][a + i]) for i in ticks], fontsize=8)
    return a, l.min(), h.max()


for no, cause in enumerate(want, 1):
    pool = Y[Y.cause == cause]; x = pool.iloc[rng.randint(len(pool))].to_dict()
    r = dict(id=x["id"], time_utc=x["time_utc"], side=x["side"], K31=x["K31"]); c = S.context(B, P, facts, r); T, sg, f = c["T"], c["sg"], c["f"]
    on = set()
    if cause[0] != "0": on = set(order[:order.index(cause[0])])
    before = set(on); after = set() if cause[0] == "0" else before | {cause[0]}
    # この原因を合わせる前と後の答えと届いた物
    if cause[0] == "0":
        import copy
        v0, got0 = x["K09_bx"], []
        v1, got1 = S.answer(c, set())
        k09_prev = v0
    else:
        v0, got0 = S.answer(c, before); v1, got1 = S.answer(c, after)
    now_v, now_got = S.answer(c, set(order))
    fig = plt.figure(figsize=(15, 8.5), dpi=80); ax = fig.add_axes([.05, .08, .62, .80]); ax4 = fig.add_axes([.72, .40, .26, .48])
    m15 = B["M15"]; n15 = R.n_at(m15, T); ago = c.get("ago_ext", 0); bars = int(max(96, min(400, ago // 3 + 30)))
    a, lo, hi = candles(ax, m15, T, bars); candles(ax4, B["H4"], T, 70)
    marks = []
    def line_and_bar(g, color, label, mine):
        name, lv, _ago = g
        if lv is None: return
        ax.axhline(lv, color=color, lw=1.3); ax4.axhline(lv, color=color, lw=1)
        ax.text(0, lv, f"{label}: {name} {lv:.3f}", color=color, fontsize=9, va="bottom")
        if mine:
            w0, w1 = n15 - C.SPAN, n15; l = m15["l"][w0:w1]; h = m15["h"][w0:w1]
            hit = np.flatnonzero((l <= lv) & (h >= lv)); j = int(hit[-1]) if len(hit) else int(np.argmin(l) if sg > 0 else np.argmax(h)); i = w0 + j
        else:
            i = int(np.searchsorted(m15["end"], B["M5"]["end"][c["win1"][1]], "left"))
        if i >= a:
            y = m15["l"][i] if sg > 0 else m15["h"][i]; ax.plot(i - a, y, "o" if mine else "s", ms=14, mfc="none", mec=color, mew=2)
            marks.append(f"{'○' if mine else '□'}={label}の届いた足 {F.jst(m15['end'][i])}")
        else: marks.append(f"{label}の届いた足は左の外 {F.jst(m15['end'][i])}")
    nl = [g for g in now_got if g[1] is not None]
    if nl: line_and_bar(min(nl, key=lambda g: abs(g[1] - f["extreme"])), "#000000", "今の表", False)
    # 作り直し側: 今の表が×で作り直しが○の行は、作り直しが届いたと言う線
    if now_v == S.NG:
        src = got0 if v0 == S.OK else got1
        if cause[0] == "0" and not src: src = got1
        ml = [g for g in src if g[1] is not None]
        if ml: line_and_bar(min(ml, key=lambda g: abs(g[1] - (f["extreme"] or g[1]))), "#2ca02c", "合わせる前", True)
    if f["extreme"] is not None:
        ax.axhline(f["extreme"], color="#ff7f0e", lw=1, ls=":"); ax.text(bars - 1, f["extreme"], f"戻りの先 {f['extreme']:.3f}", color="#ff7f0e", fontsize=9, ha="right", va="bottom")
    z = c["zone"]
    if cause[0] == "d" and z: ax.axhspan(z[0], z[1], color="#9467bd", alpha=.15); ax4.axhspan(z[0], z[1], color="#9467bd", alpha=.15); marks.append("紫の帯=作り直しの戻りの帯")
    ax.set_ylim(min(lo, *( [g[1] for g in nl if abs(g[1]-lo) < (hi-lo)] or [lo])) - (hi - lo) * .06, hi + (hi - lo) * .08)
    def names(got): return "、".join(f"{n}{'' if p is None else f' {p:.3f}'}" for n, p, _ in got[:3]) or "無し"
    info = (f"今の表 K09 {x['K09_now']}\nBX の作り直し {x['K09_bx']}\nK09_fix {x['K09_fix']}\nK09_fix_wide {x['K09_fix_wide']}\nK09_fix24 {x['K09_fix24']}\n\n"
            + (f"合わせる前 {v0}: {names(got0)}\n" if cause[0] != "0" else f"行き過ぎも数えた後 {v1}: {names(got1)}\n") + (f"合わせた後 {v1}: {names(got1)}\n" if cause[0] != "0" else "") + f"今の表の届いた物: {names(now_got)}\n\n" + "\n".join(marks))
    fig.text(.72, .34, info, fontsize=9.5, va="top")
    ax.set_title("15分足", fontsize=10, loc="left"); ax4.set_title("4時間足", fontsize=10, loc="left")
    fig.suptitle(f"実験・観測専用・入ってよいではない   BY{no} {x['id']} {x['side']} {F.jst(T, '%Y/%m/%d %H:%M')}(日本時間)\n原因: {cause}", fontsize=12)
    name = OUT / f"BY_{no:02d}_{x['id']}.png"; fig.savefig(name, dpi=80); plt.close(fig)
    if name.stat().st_size > 300_000: F.Image.open(name).convert("RGB").quantize(colors=64).save(name, optimize=True)
    print(name.name, name.stat().st_size, cause, len(pool))
