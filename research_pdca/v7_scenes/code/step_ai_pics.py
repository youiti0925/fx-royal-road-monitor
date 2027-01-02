"""実験。観測専用 / READY通知不可 / 売買未使用。手順AI: K31 の帯の絵20枚と K29 の絵3枚(記録だけ。売買の線は描かない)。段の形は手順AH と同じ。
python -B step_ai_pics.py DIR list / DIR draw AI01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("v7stepaip", HERE / "code/step_ah_pics.py")
G, S, read, np, pd, END, CACHE, TAB, plt, wave, even, WAVE_KEY, JST, LCOL = (P.G, P.S, P.read, P.np, P.pd, P.END, P.CACHE, P.TAB, P.plt, P.wave, P.even, P.WAVE_KEY, P.JST, P.LCOL)
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ai"
GROUPS = (("組1 b○", lambda R: R.k31_b == "○"), ("組2 b× d05○", lambda R: (R.k31_b == "×") & (R.k31_d05 == "○")),
          ("組3 e× d2○", lambda R: (R.k31_e == "×") & (R.k31_d2 == "○")), ("組4 e× d2× 今のK31○", lambda R: (R.k31_e == "×") & (R.k31_d2 == "×") & (R.K31 == "○")))


def picks(log=print):
    """-> [(名前, 組, 行)]。決まりだけで取る。波は AG・AH と、前の組で取った波を除く。"""
    R = G.read_tab(TAB / "step_ai_2y_extra.csv.gz").sort_values(["time_utc", "side", "id"], kind="stable")
    A = G.read_tab(TAB / "step_ah_halfyear.csv.gz").set_index("id")
    ah = P.picks(); used = {wave(A.loc[i]) for i in ("R0372", "R0408", "R1249", "R0388", "R0401", "R1241")} | {wave(r) for _n, _w, r in ah}
    fresh = lambda Q, u: Q[[w not in u for w in zip(Q.k31_leg_from_t, Q.k31_leg_to_t)]].drop_duplicates(WAVE_KEY, keep="first")
    out = []
    for g, (label, cond) in enumerate(GROUPS):
        Q = fresh(R[cond(R) & (R.k31_lo != "")], used)
        got = [Q.iloc[i] for i in even(Q, 5)]; used |= {wave(r) for r in got}
        log(label, "使える波", len(Q), "取った", len(got))
        out += [(f"AI{g * 5 + i + 1:02d}", label, r) for i, r in enumerate(got)]
    prev = [r for n, _w, r in ah if int(n[2:]) >= 13]; uk = {wave(r) for r in prev}; ids = {r.id for r in prev}
    near = R[R.k29_near1 == "○"]; log("K29 near1○の行", len(near), list(near.id))
    first = near.iloc[0]; out.append(("AI21", "k29_near1 が○の行", first)); uk.add(wave(first)); ids.add(first.id)
    Q = R[R.k29_far != ""]; Q = Q.assign(f=Q.k29_far.astype(float)).sort_values(["f", "time_utc", "side", "id"], kind="stable")
    Q = fresh(Q[~Q.id.isin(ids)], uk)
    out += [(f"AI{22 + i}", "k29_far が小さい順(AH13〜15 と別の波)", Q.iloc[i]) for i in range(2)]
    return out


def draw(d, W, folder, name, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); k29 = int(name[2:]) >= 21
    lines = [(float(m[px]), col, ls) for px, _d, _w, col, ls in LCOL if m[px] != ""] if k29 else []
    fig, ax = plt.subplots(3, 1, figsize=(20, 19)); fig.subplots_adjust(top=.855 if k29 else .885, bottom=.028, left=.045, right=.985, hspace=.17)
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (None, None, 96)): P.panel(a_, d, tf, T, m, count, lines)
    for a_ in ax:                                                          # 左端の名札は右へ書く(切れ防止)
        for t in a_.texts:
            if t.get_text().startswith("波の") and t.xy[0] < .06 * a_.get_xlim()[1]: t.set_ha("left")
    jst = str(T + JST)[:16].replace("T", " "); dep = G.WAVE.search(W.loc[m.id].K31_why.split(" / 参考")[0])[7]
    y = .982; row = lambda text, size, col="black": fig.text(.02, y, text, fontsize=size, color=col)
    row(f"{name}  手順AI   {m.id} {m.side} {jst}(日本時間)   記録だけ。売買の線は描いていない", 16, "#b00"); y -= .022
    atr = float(m.k31_atr_pips)
    row(f"帯の端まで k31_dist={m.k31_dist}pips(今の終値から)   ATR({G.I.TFJ[m.k31_bar_tf]}足)={m.k31_atr_pips}pips → ATR の {float(m.k31_dist) / atr:.2f} 倍   今の K31={m.K31}", 15); y -= .02
    touched = f"{m.k31_last_touch_bars}本前" if m.k31_last_touch_bars else "波の終点の後は無し"
    row(f"案a={m.k31_a}   案b={m.k31_b}   d05={m.k31_d05}   d1={m.k31_d1}   d2={m.k31_d2}   案e={m.k31_e}   最後に帯に触れた足: {touched}", 15); y -= .02
    row(f"4時間足の波 {m.k31_leg_from_px}→{m.k31_leg_to_px}。波の終点の後の一番深い戻り {dep}%", 14); y -= .02
    if k29:
        row(f"今の K29={m.K29}   3つの離れの最大={m.k29_far}pips   near1={m.k29_near1}", 15); y -= .02
        for i, (px, dist, label, col, ls) in enumerate(LCOL):
            fig.text(.02 + .32 * i, y, f"{ {'-': '━', '-.': '━・', '--': '- -'}[ls]} {label}: {m[px]}(今から{m[dist]}pips)", fontsize=13, color=col)
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, m.id, "K31", m.K31, "dist", m.k31_dist, "ATR", m.k31_atr_pips, "far", m.k29_far, p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    X = picks(print if cmd == "list" else lambda *a: None)
    if cmd == "list":
        pd.DataFrame([dict(pic=n, group=g, id=r.id, time_utc=r.time_utc, side=r.side, leg_from_t=r.k31_leg_from_t, leg_to_t=r.k31_leg_to_t) for n, g, r in X]).to_csv(TAB / "step_ai_key.csv", index=False)
    if cmd == "draw":
        W = G.read_tab(G.AF.out_path("2y_extra")).set_index("id")
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, _g, m in X:
            if name in sys.argv[3:]: draw(d, W, folder, name, m)
