"""実験。観測専用 / READY通知不可 / 売買未使用。手順AJ: 今の K31 が○の行の絵(記録だけ。売買の線は描かない)。段の形は手順AH・AI と同じ。
選び方: 15波を、入れる組が少ない波から時刻順に、埋まり方(枚数/枠 8・8・4)が一番少ない組へ1波ずつ。買いか売りが無い組は、他の組と波を1つ入れ替える。波の中では、その組の行を時刻順に並べた真ん中の1行。
python -B step_aj_pics.py DIR list / DIR draw AJ01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


X = _load("v7stepajx", HERE / "code/step_ai_pics.py")
P, G, S, read, np, pd, END, CACHE, TAB, plt, wave, JST = X.P, X.G, X.S, X.read, X.np, X.pd, X.END, X.CACHE, X.TAB, X.plt, X.wave, X.JST
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_aj"
GROUPS = (("組1 f○", 1, 8, lambda R: R.k31_f == "○"), ("組2 K31○ e× d2×", 9, 8, lambda R: (R.k31_e == "×") & (R.k31_d2 == "×")),
          ("組3 K31○ e× d2○", 17, 4, lambda R: (R.k31_e == "×") & (R.k31_d2 == "○")))


def picks(log=print):
    """-> [(名前, 組, 行, 前に使った波か)]"""
    R = G.read_tab(TAB / "step_aj_2y_extra.csv.gz").sort_values(["time_utc", "side", "id"], kind="stable")
    A = G.read_tab(TAB / "step_ah_halfyear.csv.gz").set_index("id")
    prev = [A.loc[i] for i in ("R0372", "R0408", "R1249", "R0388", "R0401", "R1241")] + [r for *_x, r in P.picks()] + [r for *_x, r in X.picks(lambda *a: None)]
    used = {wave(r) for r in prev}; rows = {(r.time_utc, r.side) for r in prev}
    Q = R[R.K31 == "○"]; Q = Q[[(t, s) not in rows for t, s in zip(Q.time_utc, Q.side)]]
    C = {}
    for g, (_l, _n, _q, cond) in enumerate(GROUPS):
        for w, q in Q[cond(Q)].groupby(["k31_leg_from_t", "k31_leg_to_t"], sort=False): C.setdefault(w, {})[g] = q
    got = [[], [], []]
    for w in sorted(C, key=lambda w: (w in used, len(C[w]), w[1], w[0])):
        open_ = [g for g in C[w] if len(got[g]) < GROUPS[g][2]]
        if open_:
            g = min(open_, key=lambda g: (len(got[g]) / GROUPS[g][2], -g)); got[g].append(C[w][g].iloc[len(C[w][g]) // 2])
    side = lambda g, w: C[w][g].iloc[len(C[w][g]) // 2].side
    W = [[next(w for w in C if g in C[w] and C[w][g].iloc[len(C[w][g]) // 2].id == r.id) for r in got[g]] for g in range(3)]
    for g in range(3):                                                     # 買いと売りの両方が無い組は、他の組と波を1つ入れ替える
        for need in ("買い", "売り"):
            if any(side(g, w) == need for w in W[g]): continue
            sw = next(((h, i, j) for h in range(3) if h != g for i, a in enumerate(W[g]) for j, b in enumerate(W[h])
                       if g in C[b] and h in C[a] and side(g, b) == need and {side(h, a)} | {side(h, x) for k, x in enumerate(W[h]) if k != j} == {"買い", "売り"}), None)
            if sw: h, i, j = sw; W[g][i], W[h][j] = W[h][j], W[g][i]
    got = [[C[w][g].iloc[len(C[w][g]) // 2] for w in W[g]] for g in range(3)]
    out = []
    for g, (label, first, quota, _c) in enumerate(GROUPS):
        L = sorted(got[g], key=lambda r: r.time_utc)
        log(label, "取った", len(L), "枠", quota, "この組に入れる波", sum(g in v for v in C.values()), "買い", sum(r.side == "買い" for r in L), "売り", sum(r.side == "売り" for r in L))
        out += [(f"AJ{first + i:02d}", label, r, wave(r) in used) for i, r in enumerate(L)]
    log("波の数", len(C), "前に使っていない波", len(set(C) - used), "絵の行の重なり(AG・AH・AI)", sum((r.time_utc, r.side) in rows for _n, _g, r, _u in out))
    return out


def draw(d, W, folder, name, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns")
    fig, ax = plt.subplots(3, 1, figsize=(20, 19)); fig.subplots_adjust(top=.885, bottom=.028, left=.045, right=.985, hspace=.17)
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (None, None, 96)): P.panel(a_, d, tf, T, m, count, [])
    for a_ in ax:                                                          # 左端の名札は右へ書く(切れ防止)
        for t in a_.texts:
            if t.get_text().startswith("波の") and t.xy[0] < .06 * a_.get_xlim()[1]: t.set_ha("left")
    jst = str(T + JST)[:16].replace("T", " "); dep = G.WAVE.search(W.loc[m.id].K31_why.split(" / 参考")[0])[7]
    y = .982; row = lambda text, size, col="black": fig.text(.02, y, text, fontsize=size, color=col)
    row(f"{name}  手順AJ   {m.id} {m.side} {jst}(日本時間)   記録だけ。売買の線は描いていない", 16, "#b00"); y -= .022
    row(f"帯の端まで k31_dist={m.k31_dist}pips(今の終値から)   ATR({G.I.TFJ[m.k31_bar_tf]}足)={m.k31_atr_pips}pips → ATR の {float(m.k31_dist) / float(m.k31_atr_pips):.2f} 倍   今の K31={m.K31}   k31_f={m.k31_f}", 15); y -= .02
    touched = f"{m.k31_last_touch_bars}本前" if m.k31_last_touch_bars else "波の終点の後は無し"
    row(f"案a={m.k31_a}   案b={m.k31_b}   d05={m.k31_d05}   d1={m.k31_d1}   d2={m.k31_d2}   案e={m.k31_e}   最後に帯に触れた足: {touched}", 15); y -= .02
    row(f"4時間足の波 {m.k31_leg_from_px}→{m.k31_leg_to_px}   波の大きさ {m.k31_leg_pips}pips = 4時間足ATR({m.k31_h4_atr_pips}pips)の {m.k31_leg_over_h4atr} 倍   波の終点の後の一番深い戻り {dep}%", 14)
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True)
    print(name, m.id, m.side, "dist", m.k31_dist, "leg", m.k31_leg_pips, m.k31_leg_over_h4atr, "戻り", dep, p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    Y = picks(print if cmd == "list" else lambda *a: None)
    if cmd == "list":
        pd.DataFrame([dict(pic=n, group=g, id=r.id, time_utc=r.time_utc, side=r.side, leg_from_t=r.k31_leg_from_t, leg_to_t=r.k31_leg_to_t, wave_used_before="前に使った波" if u else "新しい波") for n, g, r, u in Y]).to_csv(TAB / "step_aj_key.csv", index=False)
        print(" ".join(n for n, *_ in Y))
    if cmd == "draw":
        W = G.read_tab(G.AF.out_path("2y_extra")).set_index("id")
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, _g, m, _u in Y:
            if name in sys.argv[3:]: draw(d, W, folder, name, m)
