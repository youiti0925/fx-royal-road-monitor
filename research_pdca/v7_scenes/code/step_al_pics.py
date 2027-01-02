"""実験。観測専用 / READY通知不可 / 売買未使用。手順AL: 足した列の区切りを目で確かめる絵20枚(記録だけ。売買の線は描かない)。段の形は手順AK と同じ。
選び方: 半年分と追加2年分。AG〜AK で絵にした行は除く。dist と touch の組は k31_ok_wave1 が○の行だけ(AI の仮の決め方)。
行が少ない組から1枚ずつ取る: この20枚で使っていない日(日本時間) → この20枚で使った回数が少ない波 → AI〜AK で使っていない波 の順で残し、波を時刻順に並べた真ん中の波の、時刻順の真ん中の行。
python -B step_al_pics.py DIR list / DIR draw AL01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


K = _load("v7stepalk", HERE / "code/step_ak_pics.py")
J, X, P, G, S, read, np, pd, END, CACHE, TAB, plt, wave, JST = K.J, K.X, K.P, K.G, K.S, K.read, K.np, K.pd, K.END, K.CACHE, K.TAB, K.plt, K.wave, K.JST
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_al"


def between(R, col, lo, hi):
    v = pd.to_numeric(R[col], errors="coerce")
    return (R.k31_ok_wave1 == "○") & (v >= lo - 1e-9) & (v <= hi + 1e-9)


GROUPS = (("f○ g×", 4, lambda R: (R.k31_f == "○") & (R.k31_g != "○")), ("f× g○", 4, lambda R: (R.k31_f != "○") & (R.k31_g == "○")),
          ("帯まで 4時間足ATRの0.2〜0.3倍", 3, lambda R: between(R, "k31_dist_over_h4atr", .2, .3)),
          ("帯まで 4時間足ATRの0.4〜0.6倍", 3, lambda R: between(R, "k31_dist_over_h4atr", .4, .6)),
          ("帯まで 4時間足ATRの0.9〜1.1倍", 3, lambda R: between(R, "k31_dist_over_h4atr", .9, 1.1)),
          ("帯に触れたのが15分足20〜30本前", 3, lambda R: between(R, "k31_touch_bars15", 20, 30)))


def jday(t):
    return (pd.to_datetime(t) + pd.Timedelta("9h")).dt.strftime("%Y-%m-%d")


def picks(log=print):
    """-> [(名前, 組, 行, 元の表, AI〜AK で使った波か)]"""
    R = pd.concat([G.read_tab(TAB / f"step_al_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    R = R.sort_values(["time_utc", "side", "id"], kind="stable")
    A = G.read_tab(TAB / "step_ah_halfyear.csv.gz").set_index("id")
    later = [r for *_x, r in X.picks(lambda *a: None)] + [r for _n, _g, r, _u in J.picks(lambda *a: None)] + [r for _n, _g, r, _s, _u in K.picks(lambda *a: None)]
    prev = [A.loc[i] for i in ("R0372", "R0408", "R1249", "R0388", "R0401", "R1241")] + [r for *_x, r in P.picks()] + later
    used = {wave(r) for r in later}; rows = {(r.time_utc, r.side) for r in prev}
    R = R[[(t, s) not in rows for t, s in zip(R.time_utc, R.side)]]
    C = [R[cond(R)] for _l, _n, cond in GROUPS]; got = [[] for _ in GROUPS]; days, count = set(), {}
    order = sorted(range(len(GROUPS)), key=lambda g: (len(C[g].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"])), len(C[g])))
    for k in range(max(n for _l, n, _c in GROUPS)):
        for g in order:
            if k >= GROUPS[g][1]: continue
            q = C[g][[(t, s) not in rows for t, s in zip(C[g].time_utc, C[g].side)]]
            if not len(q): continue
            q2 = q[~jday(q.time_utc).isin(days)]; q = q2 if len(q2) else q
            key = [(count.get(w, 0), w in used) for w in zip(q.k31_leg_from_t, q.k31_leg_to_t)]; best = min(key)
            q = q[[x == best for x in key]]
            W = sorted(set(zip(q.k31_leg_from_t, q.k31_leg_to_t))); w = W[len(W) // 2]
            q = q[(q.k31_leg_from_t == w[0]) & (q.k31_leg_to_t == w[1])]; r = q.iloc[len(q) // 2]
            got[g].append(r); rows.add((r.time_utc, r.side)); days.add(str(np.datetime64(r.time_utc, "ns") + JST)[:10]); count[w] = count.get(w, 0) + 1
    out = []; no = 1
    for g, (label, n, _c) in enumerate(GROUPS):
        log(label, "行", len(C[g]), "波", len(C[g].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"])), "取った", len(got[g]), "枠", n)
        for r in sorted(got[g], key=lambda r: r.time_utc): out.append((f"AL{no:02d}", label, r, r.src, wave(r) in used)); no += 1
    return out


def draw(d, folder, name, label, m, src, old):
    from PIL import Image
    keep, save = K.OUT, plt.close
    K.OUT = OUT; plt.close = lambda *a: None
    try: K.draw(d, folder, name, label, m, src, old)
    finally: K.OUT, plt.close = keep, save
    fig = plt.gcf()
    fig.texts[0].set_text(fig.texts[0].get_text().replace("手順AK", "手順AL"))
    fig.subplots_adjust(top=.808)
    y = fig.texts[-1].get_position()[1] - .019
    fig.text(.02, y, f"ok_wave1={m.k31_ok_wave1}   ok_wave3={m.k31_ok_wave3}   near025={m.k31_near025}   near050={m.k31_near050}   near100={m.k31_near100}   fresh8={m.k31_fresh8}   fresh24={m.k31_fresh24}   fresh96={m.k31_fresh96}", fontsize=15, color="#00506a")
    fig.text(.02, y - .019, f"g={m.k31_g}(ok_wave1 と near050 と fresh24。AI の仮の基準)   f={m.k31_f}", fontsize=15, color="#00506a")
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, m.id, p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    Y = picks(print if cmd == "list" else lambda *a: None)
    if cmd == "list":
        T = pd.DataFrame([dict(pic=n, group=g, source=s, id=r.id, time_utc=r.time_utc, side=r.side, leg_from_t=r.k31_leg_from_t, leg_to_t=r.k31_leg_to_t,
                               wave_used_in_AI_AK="前に使った波" if u else "使っていない波", f=r.k31_f, g=r.k31_g, dist_over_h4atr=r.k31_dist_over_h4atr, touch_bars15=r.k31_touch_bars15) for n, g, r, s, u in Y])
        T.to_csv(TAB / "step_al_key.csv", index=False); print(T.drop(columns=["group", "leg_from_t"]).to_string(index=False))
    if cmd == "draw":
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, label, m, src, old in Y:
            if name in sys.argv[3:]: draw(d, folder, name, label, m, src, old)
