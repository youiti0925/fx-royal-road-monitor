"""実験。観測専用 / READY通知不可 / 売買未使用。手順BJ の e2 の絵(12 行。1分足を大きく。底・山・押し・越えた足)。
見出しと入る所の文字は scripts/picture_gate.py(step_bj_pics.picture_gate)。python -B step_bj_pics2.py 始め 終わり"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bjp1", HERE / "code/step_bj_pics.py")
J = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(J)
O, plt, np, pd, TAB, picture_gate, jst, candles = J.O, J.plt, J.np, J.pd, J.TAB, J.picture_gate, J.jst, J.candles
MIN = O.MIN
OUT = J.OUT
ENTER = ("入る", "e0 の前にそろっていた")
COL = dict(e0="#1a4fd0", e1="#008080", e2="#c000c0")


def draw(c, y, r, no):
    s = c.s; sg = s["sg"]; m = c.m; stop, tp = s["stop"], s["tp"]; end5 = c.end
    t64 = lambda v: np.datetime64(v, "ns")
    idx = lambda v: int(np.searchsorted(m["t"], t64(v), "left"))
    k0 = idx(y["e0_entry_t"] if y.get("e0_entry_t") else y["e0_t"]); b = idx(y["e2_bottom_t"])
    entered = y["e2_status"] in ENTER
    ents = [e for e in ("e0", "e1", "e2") if y[f"{e}_status"] in ENTER]
    ks = [idx(y[f"{e}_t"]) for e in ents]
    broke = None
    if y["e2_status"] == "入らない(底を割った)":
        low = m["bl"] if sg > 0 else -m["bh"]; broke = next(k for k in range(k0, len(m["t"])) if low[k] < low[b] - 1e-9)
    a = max(0, min(b, k0) - 20); z = min(len(m["t"]), max(ks + [broke or 0, k0 + 30]) + 15)
    fig = plt.figure(figsize=(18, 12))
    fig.text(.006, .992, f"実験・観測専用・入ってよいではない   {no}  {r['id']}  {r['side']}  {r['line']}  {jst(s['T'], '%Y-%m-%d %H:%M')}(日本時間)   1分足の切り替わり(e2)の確かめ", fontsize=13, va="top")
    why = y["e2_status"] + ("(= e0 と同じ時刻・値段)" if y["e2_status"] == "e0 の前にそろっていた" else "")
    heads = []
    for e in ("e0", "e1", "e2"):
        if e in ents:
            h = picture_gate.headline(sg, float(y[f"{e}_px"]), stop, tp) if sg * (float(y[f"{e}_px"]) - stop) > 0 and sg * (tp - float(y[f"{e}_px"])) > 0 else None
            note = f"  [{why}]" if e == "e2" else ""
            if h is None: heads.append((f"{e}: 損切りか利確が置けない(利確がもう手前)" + note, "#555"))
            else: heads.append((f"{e}: {h}" + note, "#c00" if h.startswith("見送り") else "#0a6"))
        else: heads.append((f"{e}: {y[e + '_status']}", "#555"))
    push = None
    if entered and y["e2p_stop_px"]:
        push = float(y["e2p_stop_px"])
        if sg * (tp - float(y["e2_px"])) > 0:
            h = picture_gate.headline(sg, float(y["e2_px"]), push, tp); heads.append((f"e2(損切りを押しの外にした時): {h}", "#c00" if h.startswith("見送り") else "#0a6"))
    elif entered: heads.append(("e2(損切りを押しの外にした時): 置けない", "#555"))
    for k, (txt, col) in enumerate(heads): fig.text(.006, .970 - .019 * k, txt, fontsize=12.5, color=col, va="top")
    ax = fig.add_axes([.04, .28, .75, .58])
    candles(ax, *(m[k_][a:z] for k_ in ("bo", "bh", "bl", "bc"))); n = z - a
    ax.plot(np.arange(n), [s["fn"](int(np.searchsorted(end5, m["t"][k], "right"))) for k in range(a, z)], color="#b8860b", lw=1.6)
    seg = (m["bl"][a:z].min(), m["bh"][a:z].max()); span = seg[1] - seg[0]; ylo, yhi = seg[0] - .22 * span, seg[1] + .22 * span
    ax.set_ylim(ylo, yhi)
    lv = [(stop, "#d00", "--", "損切り s6"), (tp, "#080", "--", "利確 t7")] + ([(push, "#d00", ":", "損切り(押しの外)")] if push is not None and abs(push - stop) > 1e-9 else [])
    for v, col, ls, name in lv:
        if ylo <= v <= yhi: ax.axhline(v, color=col, lw=1.2, ls=ls); ax.text(n + .3, v, f"{name} {v:.3f}", color=col, fontsize=10, va="center")
        else:
            up = v > yhi; ax.text(n + .3, yhi - .03 * span if up else ylo + .03 * span, f"{name} {v:.3f}\n(枠の{'上' if up else '下'}の外)", color=col, fontsize=10, va="top" if up else "bottom")
    low_side = -1 if sg > 0 else 1        # 底の印を置く向き(買いは下、売りは上)

    def point(t, px, text, side, col="#000", off=30):
        x = idx(t) - a; ax.plot(x, float(px), "o", mfc="none", mec=col, ms=13, mew=1.8)
        ax.annotate(text, (x, float(px)), textcoords="offset points", xytext=(0, side * off), ha="center", va="center", fontsize=12, color=col,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=col), arrowprops=dict(arrowstyle="-", color=col))
    point(y["e2_bottom_t"], y["e2_bottom_px"], "底" if sg > 0 else "底(売りは天井)", low_side)
    if y["e2_peak_t"]: point(y["e2_peak_t"], y["e2_peak_px"], "山" if sg > 0 else "山(売りは谷)", -low_side)
    if y["e2_push_t"]: point(y["e2_push_t"], y["e2_push_px"], "押し" if sg > 0 else "戻り", low_side, off=62 if abs(idx(y["e2_push_t"]) - b) < 6 else 46)
    if y["e2_peak_t"]:
        x1 = idx(y["e2_peak_t"]) - a; x2 = (idx(y["e2_break_t"]) - a) if y["e2_break_t"] else n - 1
        ax.hlines(float(y["e2_peak_px"]), x1, x2, color="#000", lw=.9, ls="-.")
    if y["e2_break_t"]: point(y["e2_break_t"], round(float(m["bc"][idx(y["e2_break_t"])]), 3), "越えた足(終値)", -low_side, "#c000c0", off=62)
    if broke is not None: point(str(m["t"][broke])[:16], m["bl" if sg > 0 else "bh"][broke], "ここで底を割った", low_side, "#c00")
    got = {}
    for e in ents: got.setdefault((idx(y[f"{e}_t"]), float(y[f"{e}_px"])), []).append(e)
    for j, ((k, px), es) in enumerate(sorted(got.items())):
        e = es[-1]; label = J.gate_text(sg, {f"{e}_entry_px": px}, e, stop, tp, picture_gate.entry_label) or "入れない"
        ax.plot(k - a, px, "^" if sg > 0 else "v", color=COL[e], ms=11)
        ax.annotate(f"{'・'.join(es)} {label} {px:.3f}", (k - a, px), xytext=(.74, (.05 + .055 * j) if sg > 0 else (.95 - .055 * j)), textcoords="axes fraction", ha="left", va="center", fontsize=11, color=COL[e],
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=COL[e]), arrowprops=dict(arrowstyle="->", color=COL[e]))
    ax.axvline(k0 - a - .5, color="#1a4fd0", lw=.8, ls=":"); ax.text(k0 - a - .5, yhi - .02 * span, " e0 の時刻", color="#1a4fd0", fontsize=10, va="top")
    ax.ticklabel_format(axis="y", useOffset=False, style="plain"); ax.set_xlim(-1, n); step = max(1, n // 14); ax.set_xticks(range(0, n, step)); ax.set_xticklabels([jst(m["t"][a + i]) for i in range(0, n, step)], fontsize=9)
    ax.text(0, 1.005, "1分足(Bid)。茶=線、一点鎖線=越える山の値段", transform=ax.transAxes, fontsize=10)
    # ---- 下: 5分足(前後の流れ)と e2 の降りた所 ----
    ax = fig.add_axes([.04, .04, .75, .19])
    exits = [(st, r.get(f"e2_{st}_t", ""), r.get(f"e2_{st}_px", "")) for st in ("xA", "xB", "xC", "xD")] if entered else []
    ts = [t64(m["t"][k]) for k in ks + [k0]] + [t64(t) for _s, t, p in exits if p]
    a5 = max(0, int(np.searchsorted(end5, t64(m["t"][b]), "left")) - 24); z5 = min(len(end5), int(np.searchsorted(end5, max(ts), "right")) + 8)
    candles(ax, *(v[a5:z5] for v in (c.O, c.H, c.L, c.C))); ax.plot(np.arange(z5 - a5), [s["fn"](j) for j in range(a5, z5)], color="#b8860b", lw=1.2)
    at5 = lambda t: int(np.searchsorted(end5[a5:z5], t64(t), "right"))
    for v, col in ((stop, "#d00"), (tp, "#080")): ax.axhline(v, color=col, lw=.9, ls="--")
    for e in ents: ax.plot(at5(y[f"{e}_t"]), float(y[f"{e}_px"]), "^" if sg > 0 else "v", color=COL[e], ms=8, mfc="none")
    same = {}
    for st, t, p in exits:
        if p: same.setdefault((t, float(p)), []).append(st)
    for (t, p), names in same.items():
        ax.plot(at5(t), p, "X", color="#000", ms=8); ax.annotate("e2:" + "・".join(names), (at5(t), p), textcoords="offset points", xytext=(4, 9), fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain"); n5 = z5 - a5; ax.set_xlim(-1, n5); step = max(1, n5 // 14); ax.set_xticks(range(0, n5, step)); ax.set_xticklabels([jst(end5[a5 + i] - np.timedelta64(5, "m")) for i in range(0, n5, step)], fontsize=9)
    ax.text(0, 1.01, "5分足(前後)。×=e2 で入った後に降りた所", transform=ax.transAxes, fontsize=10)
    # ---- 右: 数字 ----
    L = [f"e2: {y['e2_status']}", "", f"底 {jst(y['e2_bottom_t'])} {float(y['e2_bottom_px']):.3f}"]
    for name, k in (("山", "peak"), ("押し", "push")):
        L.append(f"{name} {jst(y['e2_' + k + '_t'])} {float(y['e2_' + k + '_px']):.3f}" if y[f"e2_{k}_t"] else f"{name} 無し")
    L.append(f"越えた足 {jst(y['e2_break_t'])}" if y["e2_break_t"] else "越えた足 無し")
    if entered:
        L += [f"入る {jst(y['e2_t'])} {float(y['e2_px']):.3f}", f"e0 から {y['e2_from_e0_min']} 分", f"線から {y['e2_line_pips']}pips(ATR {y['e2_line_atr']}倍)",
              "", f"損切り s6: {y['e2_stop_pips']}pips", f"利確 t7: {y['e2_tp_pips']}pips", f"倍率 {y['e2_rr']} {y['e2_judge']}",
              "", f"押しの外: {y['e2p_stop_pips'] or '置けない'}pips", f"倍率 {y['e2p_rr']} {y['e2p_judge']}",
              "", "j1 j2 j3 j4 j5 j6", " ".join(y[f"e2_{j}"][:1] for j in ("j1", "j2", "j3", "j4", "j5", "j6")), "", "入った後(s6・t7)"]
        for st, t, p in exits: L.append(f"{st} {r.get('e2_' + st + '_reason', '')} {jst(t) + ' ' + format(float(p), '.3f') if p else ''}")
    for k, t in enumerate(L): fig.text(.888, .84 - .019 * k, t, fontsize=10, va="top")
    p = OUT / f"{no}.png"; fig.savefig(p, dpi=75); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(128).save(p, optimize=True)
    assert p.stat().st_size <= 300_000; print(p.name, p.stat().st_size)


def main(a, b):
    U = pd.read_csv(O.USED, comment="#", dtype=str).iloc[a - 1:b]
    R = pd.read_csv(TAB / "step_bj_check12.csv", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
    for (i, c, y), no in zip(O.context(list(U.id)), U.no): draw(c, y, R.loc[i].to_dict(), f"BJ_{int(no[3:]) + 12}")


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
