"""実験。観測専用 / READY通知不可 / 売買未使用。手順AN: 帯の端の幅の列(AN01〜20)と、h ○ の波の線と型の首の見落とし(AN21〜)を目で確かめる絵(記録だけ。売買の線は描かない)。
選び方(機械的): (a) h× で t10○ の行を波ごとに時刻の早い順に1行、最大8枚。(b) g○・向こう側・越えた幅が ATR の 0.1超〜0.3倍(t10×)の行を同じ取り方で最大6枚。
(a)(b) は AL・AM で描いた行を除く。(c) h ○ で AH〜AM で描いていない行を時刻順に等間隔で6枚。
python -B step_an_pics.py DIR list / DIR draw AN01 ..."""
import contextlib
import io
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AM = _load("v7stepanam", HERE / "code/step_am_pics.py")
A = _load("v7stepant", HERE / "code/step_an_table.py")
P, G, S, read, np, pd, END, TAB, plt, JST = AM.P, AM.G, AM.S, AM.read, AM.np, AM.pd, AM.END, AM.TAB, AM.plt, AM.JST
CACHE = AM.CACHE
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_an"
jst = lambda t: str(np.datetime64(t, "ns") + JST)[:16].replace("T", " ")


def picks(log=print):
    """-> [(名前, 組, 行)]"""
    R = pd.concat([G.read_tab(TAB / f"step_an_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    R = R.sort_values(["time_utc", "side", "id"], kind="stable")
    keys = lambda names: {(t, s) for n in names for K in [G.read_tab(TAB / f"step_{n}_key.csv")] for t, s in zip(K.time_utc, K.side)}
    near = keys(("al", "am")); every = keys(("ai", "aj", "ak", "al", "am"))
    H = G.read_tab(TAB / "step_ah_halfyear.csv.gz").set_index("id")
    every |= {(H.loc[i].time_utc, H.loc[i].side) for i in ("R0372", "R0408", "R1249", "R0388", "R0401", "R1241")}
    with contextlib.redirect_stdout(io.StringIO()): every |= {(r.time_utc, r.side) for _n, _w, r in P.picks()}
    cut = lambda used: R[[(t, s) not in used for t, s in zip(R.time_utc, R.side)]]
    atr = lambda q: pd.to_numeric(q.k31_beyond_atr, errors="coerce")
    f = cut(near); first = lambda q: q.drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"])
    a = first(f[(f.k31_h == "×") & (f.k31_h_t10 == "○")])
    b = first(f[(f.k31_g == "○") & (f.k31_h_t10 == "×") & (atr(f) > .1) & (atr(f) <= .3)])
    e = cut(every); c = e[e.k31_h == "○"]
    groups = [("(a) t10 で ×→○ に変わる行", a.iloc[:8]), ("(b) 越えた幅が ATR の 0.1〜0.3倍で × のまま", b.iloc[:6]), ("(c) h ○ でまだ絵にしていない行", c.iloc[AM.even(list(range(len(c))), 6)])]
    out = []
    for label, q in groups:
        log(label, "取った", len(q))
        out += [(f"AN{len(out) + i + 1:02d}", label, r) for i, r in enumerate(q.itertuples(index=False))]
    return out


def save(fig, folder, name, colors=96):
    from PIL import Image
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(colors).save(p, optimize=True); print(name, p.stat().st_size)


def dress(ax, d, T, m):
    for a_ in ax:                                                          # 左端の名札は右へ書く(切れ防止)
        for t in a_.texts:
            if t.get_text().startswith("波の") and t.xy[0] < .06 * a_.get_xlim()[1]: t.set_ha("left")


def scene_mm(d, T, m):
    """◇ は必ず 15分足で数えた所に置く。"""
    *_, e15 = G.bars(d, "M15", T); n15 = m.k31_touch_bars15; mm = pd.Series(m._asdict())
    mm["k31_bar_tf"] = "M15"; mm["k31_last_touch_bars"] = n15; mm["k31_last_touch_t"] = str(e15[len(e15) - 1 - int(n15)])[:16] if n15 != "" else ""
    return mm


def head(m):
    up = float(m.k31_leg_to_px) > float(m.k31_leg_from_px)
    return [f"side={m.k31_side}   turned={m.k31_turned or '空(帯の中)'}   g={m.k31_g}   h={m.k31_h}   h3={m.k31_h3}   h_t05={m.k31_h_t05}   h_t10={m.k31_h_t10}"
            + (f"   帯の深い側を越えた幅 {m.k31_beyond_pips}pips = ATR の {m.k31_beyond_atr}倍" if m.k31_beyond_pips else ""),
            f"4時間足の{'上の波(帯は下)' if up else '下の波(帯は上)'} {m.k31_leg_from_px}→{m.k31_leg_to_px}({m.k31_leg_pips}pips)   始点 {jst(m.k31_leg_from_t)}   終点 {jst(m.k31_leg_to_t)}(日本時間)   wave_bars4h={m.k31_wave_bars4h}本",
            f"今の K31={m.K31}   now_pct={m.k31_now_pct}%   dist_pips={m.k31_dist_pips}   4時間足ATR {m.k31_h4_atr_pips}pips   touch_bars15={m.k31_touch_bars15 or '空(触れていない)'}(15分足で数えた)"]


def draw(d, folder, name, label, m):
    T = np.datetime64(m.time_utc, "ns"); mm = scene_mm(d, T, m)
    fig, ax = plt.subplots(3, 1, figsize=(20, 19)); fig.subplots_adjust(top=.885, bottom=.028, left=.045, right=.985, hspace=.17)
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (None, None, 96)): P.panel(a_, d, tf, T, mm, count, [])
    dress(ax, d, T, m); lo, hi = ax[0].get_ylim(); pad = .1 * (hi - lo); ax[0].set_ylim(lo - pad, hi + pad)
    fig.text(.02, .982, f"{name}  手順AN   {m.src} {m.id} {m.side} {jst(m.time_utc)}(日本時間)   記録だけ。売買の線は描いていない", fontsize=16, color="#b00")
    fig.text(.02, .962, f"選んだ組: {label}", fontsize=14)
    for k, (text, size, col) in enumerate(zip(head(m), (16, 14, 14), ("#00506a", "black", "black"))): fig.text(.02, .944 - .018 * k, text, fontsize=size, color=col)
    save(fig, folder, name)


def draw_lines(d, folder, name, label, r, T_):
    """r=step_an の表の行、T_=step_an_lines.csv のその行の分。"""
    T = np.datetime64(r.time_utc, "ns"); mm = scene_mm(d, T, r); L = T_.fillna("")
    lv = L[L.kind == "K36の線"]; nk = L[L.kind.str.startswith("首")]
    percol = max(1, -(-len(L) // 3)); table_in = .2 * (percol + 2); H = 19 + table_in
    fig = plt.figure(figsize=(20, H)); frac = lambda inch: inch / H
    ax = [fig.add_axes([.045, frac(table_in + .5 + 5.55 * (2 - k)), .9, frac(5.0)]) for k in range(3)]
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (None, None, 96)):
        P.panel(a_, d, tf, T, mm, count, [])
        y0, y1 = a_.get_ylim(); px = [float(p) for p in L.px if p != ""]
        if px: a_.set_ylim(min(y0, min(px) - .03), max(y1, max(px) + .03))
        x1 = a_.get_xlim()[1]; a_.set_xlim(-2, x1 * 1.04); col_n = 0
        for q in L.itertuples():
            if q.px == "": continue
            neck = q.kind.startswith("首"); two = not neck and q.strong == "○" and int(float(q.stops)) >= 2
            color, ls, lw = ("#0a7a3a", "-.", 1.4) if neck else ("#c000c0", "-", 2.2) if q.ans != "×" else ("#1033cc", "-", .7) if two else ("#777777", ":", .8)
            a_.axhline(float(q.px), color=color, ls=ls, lw=lw, zorder=3)
            a_.text(1.001 + .014 * (col_n % 4), float(q.px), str(q.no if neck else int(float(q.no))), transform=a_.get_yaxis_transform(), fontsize=9, color=color, va="center", clip_on=False); col_n += 1
    dress(ax, d, T, r)
    top = lambda inch: 1 - inch / H
    fig.text(.02, top(.35), f"{name}  手順AN(B)   {r.src} {r.id} {r.side} {jst(r.time_utc)}(日本時間)   この波で最初に h ○ になった行   記録だけ。売買の線は描いていない", fontsize=16, color="#b00")
    for k, text in enumerate(head(r)): fig.text(.02, top(.68 + .3 * k), text, fontsize=13)
    one = L.iloc[0]
    fig.text(.02, top(1.6), f"今の K36={one.K36_now}   今の K33={one.K33_now}(場面の足 {one.tf_scene})   今の値段から4時間足ATR({one.h4_atr_pips}pips)の2倍以内: K36の線 {len(lv)}本(±3pipsは1本)・型の首 {len(nk)}本", fontsize=15, color="#00506a")
    fig.text(.02, top(1.95), "線の色: 紫の太線=2回止め+強い抜け+反対の役(条件を全部通る/まだ)。青=2回止めと強い抜けはあるが他で×。灰の点線=2回止めか強い抜けが無い。緑の━・=型の首。K36 が距離で見るのは ATR 1倍以内だけ。", fontsize=13)
    y_top = table_in - .2
    fig.text(.02, frac(y_top), "番号 足 値段 今から(ATR倍) 答え | 止=反対側から止めた回数 強=強く抜けた 反=反対の役で反応 | 足りない・外れた理由", fontsize=12, color="#b00")
    for k, q in enumerate(L.itertuples()):
        col, row = divmod(k, percol)
        if q.kind == "候補の線なし": text = q.lack
        elif q.kind.startswith("首"):
            text = f"{q.no} {q.tf} {float(q.px):.3f} {q.dist_atr}倍 {q.ans} {q.kind} | {q.lack.replace('この場面の足ではない', '場面の足でない').replace('ATR1倍より先(K33は距離を見ない)', '1倍より先') or '首を抜けた'}"
        else:
            why = q.lack.split("・本体は")[0]
            for a_, b_ in (("強い抜けが無い", ""), ("反対の役の反応が無い", ""), ("遠い(ATR1倍より先)", "遠い"), ("抜けた後に終値で戻した", "戻した"), ("後で逆向きに強く抜けた", "後で逆抜け"), ("(3回以上)", "")): why = why.replace(a_, b_)
            why = "・".join(w for w in why.split("・") if w and not w.startswith("2回止め"))
            text = f"{int(float(q.no))} {q.tf} {float(q.px):.3f} {q.dist_atr}倍 {q.ans} 止{int(float(q.stops))}強{q.strong}反{q.returned if q.strong == '○' else '-'} {why}" + (" ※本体はまとめで見ていない" if "本体は" in q.lack else "")
        fig.text(.02 + .327 * col, frac(y_top - .2 * (row + 1)), text, fontsize=10.5, color="#c000c0" if q.ans == "○" or q.ans == "まだ" else "black")
    save(fig, folder, name, 64)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    Y = picks(print if cmd == "list" else lambda *a: None)
    lines = pd.read_csv(TAB / "step_an_lines.csv", dtype=str, keep_default_na=False)
    B = []
    for k, (label, r, _w) in enumerate(A.first_rows()):
        m = next(G.read_tab(TAB / f"step_an_{'halfyear' if label == '半年分' else '2y_extra'}.csv.gz").query("id == @r.id").assign(src=label).itertuples(index=False))
        B.append((f"AN{21 + k:02d}", "(B) 波で最初の h ○", m))
    if cmd == "list":
        T = pd.DataFrame([dict(pic=n, group=g, source=r.src, id=r.id, time_utc=r.time_utc, side=r.side, leg_to_t=r.k31_leg_to_t, h=r.k31_h, t05=r.k31_h_t05, t10=r.k31_h_t10, beyond_pips=r.k31_beyond_pips, beyond_atr=r.k31_beyond_atr) for n, g, r in Y + B])
        T.to_csv(TAB / "step_an_key.csv", index=False); print(T.drop(columns=["group"]).to_string(index=False))
    if cmd == "draw":
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, label, m in Y:
            if name in sys.argv[3:]: draw(d, folder, name, label, m)
        for name, label, m in B:
            if name in sys.argv[3:]: draw_lines(d, folder, name, label, m, lines[(lines.id == m.id) & (lines.source == m.src)])
