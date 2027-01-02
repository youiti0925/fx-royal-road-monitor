"""実験。観測専用 / READY通知不可 / 売買未使用。手順AM: k31_side・h の列と K29 の3つの根拠を目で確かめる絵(記録だけ。売買の線は描かない)。段の形は手順AL と同じ。
選び方(機械的。結果・見た目では選ばない): 半年分と追加2年分。AG〜AL で絵にした行は除く。
波を (元の表, 終点の時刻) の順に並べ、半年分の波を先に入れて残りは等間隔に取る。1周目は波ごとに時刻順の真ん中の行、足りなければ2周目で同じ波からもう1行(1枚目と日本時間の日が違う行の真ん中)。1つの波から2枚まで(AM21 からは行が6以下なら全部)。
AM21 からは k29_h○(無ければ h100○、無ければ今の K29○=3つとも○だが遠い行)。
python -B step_am_pics.py DIR list / DIR draw AM01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("v7stepamp", HERE / "code/step_ah_pics.py")
G, S, read, np, pd, END, TAB, plt, wave, JST = P.G, P.S, P.read, P.np, P.pd, P.END, P.TAB, P.plt, P.wave, P.JST
CACHE = "/tmp/claude-0/s/297670254253/scratchpad/stepl"
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_am"


def jday(t):
    return str(np.datetime64(t, "ns") + JST)[:10]


def even(L, n):
    return [L[int((i + .5) * len(L) / n)] for i in range(n)] if len(L) > n else list(L)


def take(C, n):
    """-> 行のリスト(最大 n、1つの波から2行まで)"""
    key = lambda r: (r.src != "半年分", r.k31_leg_to_t, r.k31_leg_from_t)
    W = {}
    for r in C.itertuples(index=False): W.setdefault(key(r), []).append(r)
    ks = sorted(W); half = [k for k in ks if not k[0]][:max(1, n // 2)]; rest = [k for k in ks if k not in half]
    chosen = sorted(half + even(rest, n - len(half))) if len(ks) > n else ks
    got = [W[k][len(W[k]) // 2] for k in chosen]
    for k in even(chosen, len(chosen)):
        if len(got) >= n: break
        first = W[k][len(W[k]) // 2]
        other = [r for r in W[k] if jday(r.time_utc) != jday(first.time_utc)] or [r for r in W[k] if r.id != first.id]
        if other: got.append(other[len(other) // 2])
    return sorted(got, key=lambda r: (r.src != "半年分", r.time_utc))


def picks(log=print):
    """-> [(名前, 組, 行)]"""
    R = pd.concat([G.read_tab(TAB / f"step_am_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    R = R.sort_values(["time_utc", "side", "id"], kind="stable")
    rows = set()
    for s in ("ai", "aj", "ak", "al"):
        K = G.read_tab(TAB / f"step_{s}_key.csv"); rows |= set(zip(K.time_utc, K.side))
    A = G.read_tab(TAB / "step_ah_halfyear.csv.gz").set_index("id")
    rows |= {(A.loc[i].time_utc, A.loc[i].side) for i in ("R0372", "R0408", "R1249", "R0388", "R0401", "R1241")}
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()): rows |= {(r.time_utc, r.side) for _n, _w, r in P.picks()}
    free = R[[(t, s) not in rows for t, s in zip(R.time_utc, R.side)]]
    groups = [("h ○", 1, 10, free[free.k31_h == "○"]), ("g ○ で h ×", 11, 5, free[(free.k31_g == "○") & (free.k31_h == "×")]),
              ("今の K31 ○ で g ×", 16, 5, free[(free.K31 == "○") & (free.k31_g == "×")])]
    for label, col in (("k29_h ○", "k29_h"), ("k29_h100 ○", "k29_h100"), ("今の K29 ○(3つとも○だが、h の基準では帯の所にない)", "K29")):
        q = R[R[col] == "○"]
        if len(q): groups.append((label, 21, 6, q)); break
    out = []
    for label, first, n, C in groups:
        got = list(C.itertuples(index=False)) if first == 21 and len(C) <= n else take(C, n)
        log(label, "使える行", len(C), "波", len(set(zip(C.k31_leg_from_t, C.k31_leg_to_t))), "取った", len(got), "枠", n,
            "AG〜AL で絵にした行", sum((r.time_utc, r.side) in rows for r in got))
        out += [(f"AM{first + i:02d}", label, r) for i, r in enumerate(got)]
    return out


def draw(d, folder, name, label, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); k29 = int(name[2:]) >= 21
    *_, e15 = G.bars(d, "M15", T); n15 = m.k31_touch_bars15
    mm = pd.Series(m._asdict())                                            # ◇ は必ず 15分足で数えた所に置く
    mm["k31_bar_tf"] = "M15"; mm["k31_last_touch_bars"] = n15; mm["k31_last_touch_t"] = str(e15[len(e15) - 1 - int(n15)])[:16] if n15 != "" else ""
    lines = []
    if k29: lines = [(float(m.k29_pxB), "#1033cc", "-."), (float(m.k29_pxC), "#008080", "--")]
    fig, ax = plt.subplots(3, 1, figsize=(20, 19)); fig.subplots_adjust(top=.778 if k29 else .808, bottom=.028, left=.045, right=.985, hspace=.17)
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (None, None, 96)): P.panel(a_, d, tf, T, mm, count, lines)
    for a_ in ax:                                                          # 左端の名札は右へ書く(切れ防止)
        for t in a_.texts:
            if t.get_text().startswith("波の") and t.xy[0] < .06 * a_.get_xlim()[1]: t.set_ha("left")
    *_, e = G.bars(d, "H4", T); n = len(e); at = lambda t: int(min(np.searchsorted(e, np.datetime64(t, "ns"), "left"), n - 1))
    i0 = at(m.k31_leg_from_t); a = max(n - 600, max(0, min(i0 - 10, n - 150)))
    for mark, px, t, col, dy, word in (("▽", m.k31_wave_max_px, m.k31_wave_max_t, "#d0006f", 32, "間の一番高い所"), ("△", m.k31_wave_min_px, m.k31_wave_min_t, "#007a3d", -32, "間の一番安い所")):
        x = at(t) - a; right = x > .75 * ax[0].get_xlim()[1]
        ax[0].annotate(mark, (x, float(px)), textcoords="offset points", xytext=(0, dy), ha="center", va="center", color=col, fontsize=17, zorder=13)
        ax[0].annotate(f"{word} {px}", (x, float(px)), textcoords="offset points", xytext=(-14 if right else 14, dy), ha="right" if right else "left", va="center", color=col, fontsize=13, zorder=13)
    lo, hi = ax[0].get_ylim(); pad = .17 * (hi - lo); ax[0].set_ylim(lo - pad, hi + pad)
    jst = lambda t: str(np.datetime64(t, "ns") + JST)[:16].replace("T", " ")
    y = [.984]
    def row(text, size=14, col="black"):
        fig.text(.02, y[0], text, fontsize=size, color=col); y[0] -= .0185
    row(f"{name}  手順AM   {m.src} {m.id} {m.side} {jst(m.time_utc)}(日本時間)   記録だけ。売買の線は描いていない", 16, "#b00")
    row(f"選んだ組: {label}   今の K31={m.K31}   向き={'上の波(帯は下)' if float(m.k31_leg_to_px) > float(m.k31_leg_from_px) else '下の波(帯は上)'}")
    row(f"side={m.k31_side}   turned={m.k31_turned or '空(帯の中)'}   g={m.k31_g}   h={m.k31_h}   h3={m.k31_h3}   f={m.k31_f}", 17, "#00506a")
    row(f"4時間足の波 {m.k31_leg_from_px}→{m.k31_leg_to_px}({m.k31_leg_pips}pips)   始点 {jst(m.k31_leg_from_t)}   終点 {jst(m.k31_leg_to_t)}(日本時間)   wave_clean={m.k31_wave_clean}   wave_bars4h={m.k31_wave_bars4h}本")
    row(f"retr_max_pct={m.k31_retr_max_pct}%   now_pct={m.k31_now_pct}%   over786={m.k31_over786}   dist_pips={m.k31_dist_pips}   dist_over_h4atr={m.k31_dist_over_h4atr}(4時間足ATR {m.k31_h4_atr_pips}pips)")
    row(f"touch_bars15={n15 or '空(触れていない)'}(15分足で数えた)   ok_wave1={m.k31_ok_wave1}   ok_wave3={m.k31_ok_wave3}   near050={m.k31_near050}   fresh24={m.k31_fresh24}")
    if k29:
        row(f"今の K29={m.K29}   k29_fib={m.k29_fib}   k29_pattern={m.k29_pattern}   k29_flip={m.k29_flip}   k29_h025={m.k29_h025}   k29_h={m.k29_h}   k29_h100={m.k29_h100}", 16, "#00506a")
        row(f"橙の帯=根拠A(帯の端まで {m.k31_dist_pips}pips)   ━・ 根拠B=型の首か抜けた型の線の今の値段 {m.k29_pxB}(今から {m.k29_pattern_dist_pips}pips)   - - 根拠C=役割が替わった線 {m.k29_pxC}(今から {m.k29_flip_dist_pips}pips)", 14, "#1033cc")
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, m.id, p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    Y = picks(print if cmd == "list" else lambda *a: None)
    if cmd == "list":
        T = pd.DataFrame([dict(pic=n, group=g, source=r.src, id=r.id, time_utc=r.time_utc, side=r.side, leg_from_t=r.k31_leg_from_t, leg_to_t=r.k31_leg_to_t, k31_side=r.k31_side,
                               g=r.k31_g, h=r.k31_h, h3=r.k31_h3, K29=r.K29, pattern_dist=r.k29_pattern_dist_pips, flip_dist=r.k29_flip_dist_pips, h4atr=r.k31_h4_atr_pips) for n, g, r in Y])
        T.to_csv(TAB / "step_am_key.csv", index=False); print(T.drop(columns=["group", "leg_from_t"]).to_string(index=False))
    if cmd == "draw":
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, label, m in Y:
            if name in sys.argv[3:]: draw(d, folder, name, label, m)
