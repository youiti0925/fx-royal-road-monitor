"""実験。観測専用 / READY通知不可 / 売買未使用。手順AK: 波の形と戻りの列を確かめる絵6枚(記録だけ。売買の線は描かない)。段の形は手順AJ と同じ。
選び方: 半年分と追加2年分の今の K31 が○の行。前に絵にした行は除く。組ごとに、AI・AJ で使っていない波を先に、波を時刻順に並べて等間隔、波の中は時刻順の真ん中の行。波は重ねない(組に波が1つしか無ければ同じ波の2行)。少ない組から取る。
python -B step_ak_pics.py DIR list / DIR draw AK01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


J = _load("v7stepakj", HERE / "code/step_aj_pics.py")
X, P, G, S, read, np, pd, END, CACHE, TAB, plt, wave, JST = J.X, J.P, J.G, J.S, J.read, J.np, J.pd, J.END, J.CACHE, J.TAB, J.plt, J.wave, J.JST
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ak"
# (組の言葉, 名前, 枚数, 条件)
GROUPS = (("波の間に行き過ぎがある(wave_clean ×)", ("AK01", "AK02"), lambda R, b: R.k31_wave_clean == "×"),
          ("行き過ぎ無し・4時間足3本以上・戻り78.6%未満", ("AK03", "AK04"), lambda R, b: (R.k31_wave_clean == "○") & (b >= 3) & (R.k31_over786 == "×")),
          ("終点の後に78.6%以上戻した(over786 ○)", ("AK05",), lambda R, b: R.k31_over786 == "○"),
          ("波が4時間足1本未満(bars4h<1)", ("AK06",), lambda R, b: b < 1))


def picks(log=print):
    """-> [(名前, 組, 行, 元の表, AI・AJ で使った波か)]"""
    R = pd.concat([G.read_tab(TAB / f"step_ak_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    R = R.sort_values(["time_utc", "side", "id"], kind="stable")
    A = G.read_tab(TAB / "step_ah_halfyear.csv.gz").set_index("id")
    ai_aj = [r for *_x, r in X.picks(lambda *a: None)] + [r for _n, _g, r, _u in J.picks(lambda *a: None)]
    prev = [A.loc[i] for i in ("R0372", "R0408", "R1249", "R0388", "R0401", "R1241")] + [r for *_x, r in P.picks()] + ai_aj
    used = {wave(r) for r in ai_aj}; rows = {(r.time_utc, r.side) for r in prev}
    Q = R[R.K31 == "○"]; Q = Q[[(t, s) not in rows for t, s in zip(Q.time_utc, Q.side)]]
    taken, got = set(), {}
    for g in sorted(range(len(GROUPS)), key=lambda g: (len(GROUPS[g][1]) != 1, g == 1, -g)):
        label, names, cond = GROUPS[g]; C = Q[cond(Q, Q.k31_wave_bars4h.astype(float))]
        W = list(dict.fromkeys(zip(C.k31_leg_from_t, C.k31_leg_to_t))); free = [w for w in W if w not in taken]
        new, old = [w for w in free if w not in used], [w for w in free if w in used]
        even = lambda L, n: [L[int((i + .5) * len(L) / n)] for i in range(n)] if len(L) > n else L
        sel = even(new, len(names)); sel = sel + even(old, len(names) - len(sel)) if len(sel) < len(names) else sel
        log(label, "行", len(C), "波", len(W), "うち AI・AJ で使っていない波", len(set(W) - used), "取った", len(sel))
        L = []
        for w in sel:
            q = C[(C.k31_leg_from_t == w[0]) & (C.k31_leg_to_t == w[1])]; L.append(q.iloc[len(q) // 2]); taken.add(w)
        if len(sel) == 1 and len(names) == 2:                             # 波が1つしか無い組は、同じ波の行を時刻順に等間隔で2つ
            q = C[(C.k31_leg_from_t == sel[0][0]) & (C.k31_leg_to_t == sel[0][1])]; L = [q.iloc[int((i + .5) * len(q) / 2)] for i in range(2)]
        got[g] = sorted(L, key=lambda r: r.time_utc)
    return [(n, GROUPS[g][0], r, r.src, wave(r) in used) for g in range(len(GROUPS)) for n, r in zip(GROUPS[g][1], got[g])]


def draw(d, folder, name, label, m, src, old):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns")
    fig, ax = plt.subplots(3, 1, figsize=(20, 19)); fig.subplots_adjust(top=.845, bottom=.028, left=.045, right=.985, hspace=.17)
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (None, None, 96)): P.panel(a_, d, tf, T, m, count, [])
    for a_ in ax:                                                          # 左端の名札は右へ書く(切れ防止)
        for t in a_.texts:
            if t.get_text().startswith("波の") and t.xy[0] < .06 * a_.get_xlim()[1]: t.set_ha("left")
    *_, e = G.bars(d, "H4", T); n = len(e); at = lambda t: int(min(np.searchsorted(e, np.datetime64(t, "ns"), "left"), n - 1))
    i0 = at(m.k31_leg_from_t); a = max(n - 600, max(0, min(i0 - 10, n - 150)))
    for mark, px, t, col, dy, va in (("▽", m.k31_wave_max_px, m.k31_wave_max_t, "#d0006f", 34, "bottom"), ("△", m.k31_wave_min_px, m.k31_wave_min_t, "#007a3d", -34, "top")):
        word = "間の一番高い所" if mark == "▽" else "間の一番安い所"
        x = at(t) - a; right = x > .75 * ax[0].get_xlim()[1]; dy = 32 if dy > 0 else -32   # 印は点の上下、言葉は印の横(波の名札と重ねない)
        ax[0].annotate(mark, (x, float(px)), textcoords="offset points", xytext=(0, dy), ha="center", va="center", color=col, fontsize=17, zorder=13)
        ax[0].annotate(f"{word} {px}", (x, float(px)), textcoords="offset points", xytext=(-14 if right else 14, dy), ha="right" if right else "left", va="center", color=col, fontsize=13, zorder=13)
    lo, hi = ax[0].get_ylim(); pad = .17 * (hi - lo); ax[0].set_ylim(lo - pad, hi + pad)
    jst = str(T + JST)[:16].replace("T", " ")
    y = .984; row = lambda text, size=14, col="black": fig.text(.02, y, text, fontsize=size, color=col)
    row(f"{name}  手順AK   {src} {m.id} {m.side} {jst}(日本時間)   記録だけ。売買の線は描いていない" + ("   前に使った波" if old else ""), 16, "#b00"); y -= .021
    row(f"選んだ組: {label}   今の K31={m.K31}   k31_f={m.k31_f}"); y -= .019
    row(f"4時間足の波 {m.k31_leg_from_px}→{m.k31_leg_to_px}({m.k31_leg_pips}pips = 4時間足ATRの{m.k31_leg_over_h4atr}倍)   始点 {str(np.datetime64(m.k31_leg_from_t) + JST)[:16].replace('T', ' ')}   終点 {str(np.datetime64(m.k31_leg_to_t) + JST)[:16].replace('T', ' ')}(日本時間)"); y -= .019
    row(f"wave_clean={m.k31_wave_clean}   wave_over_pips={m.k31_wave_over_pips}   wave_bars4h={m.k31_wave_bars4h}本   wave_minutes={m.k31_wave_minutes}分(時刻の差)"); y -= .019
    row(f"retr_max_pct={m.k31_retr_max_pct}%   over786={m.k31_over786}   over100={m.k31_over100}   now_pct={m.k31_now_pct}%"); y -= .019
    row(f"dist_pips={m.k31_dist_pips}   dist_over_h4atr={m.k31_dist_over_h4atr}(4時間足ATR {m.k31_h4_atr_pips}pips)   dist_over_leg={m.k31_dist_over_leg}"); y -= .019
    row(f"touch_bars15={m.k31_touch_bars15 or '空(触れていない)'}   turned={m.k31_turned or '空(帯の中)'}")
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, m.id, p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    Y = picks(print if cmd == "list" else lambda *a: None)
    if cmd == "list":
        K = pd.DataFrame([dict(pic=n, group=g, source=s, id=r.id, time_utc=r.time_utc, side=r.side, leg_from_t=r.k31_leg_from_t, leg_to_t=r.k31_leg_to_t, wave_used_in_AI_AJ="前に使った波" if u else "使っていない波") for n, g, r, s, u in Y])
        K.to_csv(TAB / "step_ak_key.csv", index=False); print(K.drop(columns="group").to_string(index=False))
    if cmd == "draw":
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, label, m, src, old in Y:
            if name in sys.argv[3:]: draw(d, folder, name, label, m, src, old)
