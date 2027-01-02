"""実験。観測専用 / READY通知不可 / 売買未使用。手順BF 2回目の絵: 前の答えと後の列を並べる。時刻より後の足は描かない。
python -B step_bf2_pics.py DIR [番号 ...]   (番号なし=24枚全部。DIR の c.pkl を読むだけ)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bf2t", HERE / "code/step_bf2_table.py")
B = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(B)
F, M, S, read, np, pd, I = B.F, B.M, B.S, B.read, B.np, B.pd, B.I
OUT = F.OUT
SEED = 20270102


def data():
    p = HERE / "tables/step_bf2_table.csv.gz"
    Y = pd.read_csv(p, skiprows=2, dtype=str, keep_default_na=False)
    assert len(Y) == 9585
    return Y


def changed(r):
    return dict(K17=r.K17 != r.K17_both, K25=r.K25 != r.K25_side, K06=r.K06 != r.K06_now, K15=r.K15 != r.K15_shape)


def select(Y):
    old = pd.read_csv(HERE / "tables/step_bf_key.csv", comment="#").set_index("pic")
    Yi = Y.set_index("id")
    rest = [p for p in "A3 A4 B5 C1 C2 C3 C5 C6".split()]
    more = sorted(rest, key=lambda p: (-sum(changed(Yi.loc[old.id[p]]).values()), p))[:2]
    first = "A1 A2 A5 A6 B1 B2 B3 B4 B6 C4".split() + more
    sel = [(n, old.id[p], f"前の絵 {p}") for n, p in enumerate(first, 1)]
    rng = np.random.default_rng(SEED); order = rng.permutation(len(Y)); times = Y.time_utc.values.astype("datetime64[ns]")
    used = [times[Y.index[Y.id == i][0]] for _, i, _ in sel]
    V = {}
    for k in ("K17", "K25", "K06", "K15"):
        new = dict(K17="K17_both", K25="K25_side", K06="K06_now", K15="K15_shape")[k]
        app = Y[k].isin(["○", "×"]).values
        V[(k, "変わる")] = app & (Y[k] != Y[new]).values; V[(k, "変わらない")] = app & (Y[k] == Y[new]).values
    depth = pd.to_numeric(Y.k34_mid_atr.replace("", np.nan)).values
    V[("K34", "浅い(1ATR未満)")] = depth < 1.0; V[("K34", "深い(2ATR以上)")] = depth >= 2.0
    V[("gap", "あり")] = (Y.gap_return == "あり").values; V[("gap", "なし")] = (Y.gap_return == "なし").values
    V[("tie", "あり")] = (Y.tie != "").values; V[("spike", "あり")] = (Y.spike_sell != "").values
    V = {k: v[order] for k, v in V.items()}; need = {k: 2 for k in V}
    seen = set(old.id) ; oid = Y.id.values[order]
    for n in range(13, 25):
        score = sum(V[k].astype(int) * (1 if need[k] > 0 else 0) for k in V)
        ok = ~np.isin(oid, list(seen))
        for t in used: ok &= np.abs(times[order] - t) >= np.timedelta64(24, "h")
        j = int(np.argmax(np.where(ok, score, -1))); i = int(order[j])
        used.append(times[i]); seen.add(Y.id.iat[i]); sel.append((n, Y.id.iat[i], "見ていない行"))
        for k in need:
            if V[k][j]: need[k] -= 1
    left = {f"{a}{b}": n for (a, b), n in need.items() if n > 0}
    if left: print("13〜24で足りない", left)
    return sel


def arrow(a, b):
    return f"{a} → {b}" + ("   ★変わった" if a != b else "")


def pic(d, no, r, y, note):
    plt = F.plt
    c = F.context(d, r); R, sg, tf, T, e, lt, rep = c["R"], c["sg"], c["tf"], c["T"], c["e"], c["line_tf"], c["rep"]
    up = sg > 0; slant = rep.type == "1"
    fig = plt.figure(figsize=(22, 13))
    fig.text(.006, .988, f"実験・観測専用・入ってよいではない   BF2_{no:02d}  {r.id}  {F.jst(r.time_utc, '%Y-%m-%d %H:%M')}(日本時間)「戻って返した」{r.side}   {note}   この時刻までに閉じた足だけ", fontsize=13, va="top")
    box = lambda col, row: [.035 + .315 * col, .665 - .312 * row, .27, .262]
    # 1: 場面の線(K17)
    n = d.n_at(lt, T); N = e.get("N", 0); a0 = int(e["ln"][0]) if slant else n - 110
    bars = max(110, n - a0 + 12, n - e["born"] + N + 5 if slant and N else 0); bars = min(bars, 300)
    p = F.panel(fig, box(0, 0), d, lt, T, bars, f"[D53 K17] {I.TFJ[lt]} 場面の線({M.CLS[rep.type]})")
    _, h, l, cl = d.arr[lt]; px = h if up else l
    lo, hi = p.ax.get_ylim(); p.ax.set_ylim(lo - .08 * (hi - lo), hi + .14 * (hi - lo))
    if slant:
        ln = e["ln"]; a, b = int(ln[0]), int(ln[2]); F.seg(p, ln, a, n, color="#6a1b9a", lw=1.8)
        F.point(p, a, float(px[a]), "端1", "#6a1b9a", up); F.point(p, b, float(px[b]), "端2", "#6a1b9a", up)
        for i in ln[4]: F.point(p, int(i), float(px[int(i)]), "触", "#6a1b9a", up, "s", 6)
        s, _ = I.owner_lines(d, lt, up, e["born"], N)
        if s is not None: F.point(p, s, float(px[s]), "窓の一番外=端" + ("1" if s == a else "2" if s == b else "でない"), "#c62828", up, "*", 14, 0, 18)
        if e["born"] - N >= p.a: p.ax.axvline(e["born"] - N - p.a, color="gray", lw=.8, ls="--")
    else:
        F.level(p, float(rep.line_px), f"線 {float(rep.line_px):.3f}", "#ef6c00", "-", 2)
    # 2: 型の2本(K25)
    n2 = d.n_at(tf, T); pat = R["pattern"][tf]; _, h2, l2, _ = d.arr[tf]
    start = int(min(pat["U"][0], pat["Dn"][0])) if pat["name"] != "なし" else n2 - 110
    p = F.panel(fig, box(1, 0), d, tf, T, min(max(80, n2 - start + 12), 260), f"[D54 K25] {I.TFJ[tf]} 読みの型={pat['name']}")
    if pat["name"] != "なし":
        for key, col, nm, arr in (("U", "#1565c0", "上の線", h2), ("Dn", "#ad1457", "下の線", l2)):
            ln = pat[key]; F.seg(p, ln, ln[0], n2 - 1, color=col, lw=1.6)
            for i in (int(ln[0]), int(ln[2])): F.point(p, i, float(arr[i]), nm[0], col, key == "U", "o", 6)
        xs = np.arange(max(start, p.a), n2); gapv = F.v6h.at(pat["U"], xs) - F.v6h.at(pat["Dn"], xs)
        left = int(max(pat["U"][0], pat["Dn"][0])); hit = xs[(gapv <= 0) & (xs >= left)]
        if len(hit):
            x = int(hit[0]); p.ax.axvline(x - p.a, color="black", lw=1, ls=":")
            p.ax.text(x - p.a, .03, "2本が交わった足", transform=p.ax.get_xaxis_transform(), fontsize=9, ha="right")
        mine, other = ("上", "下") if up else ("下", "上")
        p.ax.text(.01, .97, f"入る向き={r.side}の側の線は{mine}の線", transform=p.ax.transAxes, fontsize=9.5, va="top", bbox=dict(fc="white", ec="none", alpha=.8))
    # 3: 入る足の山谷(K15)
    p = F.panel(fig, box(0, 1), d, tf, T, 90, f"[D56 K15] {I.TFJ[tf]} 入る足の山谷  流れ={I.ARROW[R['view'][tf]]} 形={I.shape_word(R, tf)[:3]}")
    lo, hi = p.ax.get_ylim(); p.ax.set_ylim(lo - .08 * (hi - lo), hi + .08 * (hi - lo))
    F.swings2(p, d, tf, n2)
    if b_ := R["shape_broken"][tf]: F.level(p, b_["px"], f"{b_['px']:.3f} を終値で{'割った' if b_['dir'] > 0 else '超えた'}", "#c62828", "--")
    # 4: 首の型(K34)
    neck = I._neck(c["x"]); has = y.k34_mid_atr != ""
    ia = ib = None
    if has:
        ia, ib = (int(np.searchsorted(d.end[tf], np.datetime64(neck[k], "ns"), "left")) for k in ("a_t", "b_t"))
    p = F.panel(fig, box(1, 1), d, tf, T, min(max(40, n2 - ia + 10), 220) if has else 60, f"[D58 K34] {I.TFJ[tf]} " + (f"{neck['name']} 間の振れ={y.k34_mid_atr}ATR" if has else "入る向きの二つの山(底)は無い"))
    if has:
        top = neck["name"].startswith("二つの山"); arr = h2 if top else l2
        lo, hi = p.ax.get_ylim(); p.ax.set_ylim(min(lo, neck["neck_px"]) - .1 * (hi - lo), max(hi, neck["neck_px"]) + .1 * (hi - lo))
        word = "山" if top else "底"
        F.point(p, ia, neck["a_px"], f"{word}1", "#00838f", top, "v" if top else "^", 9); F.point(p, ib, neck["b_px"], f"{word}2", "#00838f", top, "v" if top else "^", 9)
        F.level(p, neck["neck_px"], f"首 {neck['neck_px']:.3f}", "#00838f", "-.")
        base = min(neck["a_px"], neck["b_px"]) if top else max(neck["a_px"], neck["b_px"])
        xm = (ia + ib) / 2 - p.a
        p.ax.annotate("", (xm, neck["neck_px"]), (xm, base), arrowprops=dict(arrowstyle="<->", color="black", lw=1.3))
        p.ax.text(xm + .8, (neck["neck_px"] + base) / 2, f"{100 * abs(base - neck['neck_px']):.1f}pips", fontsize=9.5, bbox=dict(fc="white", ec="none", alpha=.8))
    # 5: 急落(K06)
    p = F.panel(fig, box(0, 2), d, "H1", T, 60, "[D55 K06] 1時間足  灰=返した時刻までの24時間")
    a, fall, rise = F.moves(d, T); n1 = d.n_at("H1", T); p.ax.axvspan(a - p.a - .5, n1 - p.a - .5, color="gray", alpha=.1)
    _, h1, l1, _ = d.arr["H1"]
    lo, hi = p.ax.get_ylim(); p.ax.set_ylim(lo - .1 * (hi - lo), hi + .12 * (hi - lo))
    for (v, i, j), nm, col, isrise in ((fall, "下げ", "#c62828", False), (rise, "上げ", "#1565c0", True)):
        if i is None: continue
        y0, y1 = (l1[i], h1[j]) if isrise else (h1[i], l1[j])
        p.ax.plot([i - p.a, j - p.a], [y0, y1], color=col, lw=1.4, ls="--"); F.point(p, j, float(y1), f"{nm}{100 * v:.0f}pips", col, isrise)
    # 6: 抜けた足から返した足
    brk = np.datetime64(y.brk_t, "ns"); i = d.n_at("M5", brk) - 1; z = d.n_at("M5", T) - 1
    p = F.panel(fig, box(1, 2), d, "M5", T, min(max(40, z - i + 12), 320), "[追加 gap] 5分足 抜けた足→返した足")
    _, h5, l5, c5 = d.arr["M5"]
    lo, hi = p.ax.get_ylim(); p.ax.set_ylim(lo - .1 * (hi - lo), hi + .1 * (hi - lo))
    F.point(p, i, float(c5[i]), "抜けた足", "black", not up); F.point(p, z, float(c5[z]), "返した足", "black", up, "*", 13)
    if y.gap_t:
        j = int(np.searchsorted(d.end["M5"], np.datetime64(y.gap_t, "ns"), "left"))
        p.ax.axvline(j - p.a - .5, color="#e65100", lw=1.5)
        p.ax.text(j - p.a - 1, .5, f"30分以上の空き\n窓 {float(y.gap_pips):+.1f}pips", transform=p.ax.get_xaxis_transform(), color="#e65100", fontsize=9.5, ha="right", bbox=dict(fc="white", ec="none", alpha=.8))
    # 右の文
    cr = S.crisis(F.context.c, T, sg); why = lambda k: c["got"]["A"][k][1]
    for k in ("K17", "K25", "K06", "K15", "K34", "K08"): assert c["got"]["A"][k][0] == y[k], (r.id, k)
    items = [("D53 K17 → K17_both", arrow(y.K17, y.K17_both), [why("K17")]),
             ("D54 K25 → K25_side", arrow(y.K25, y.K25_side), [why("K25")] + ([f"2本: {y.k25_crossed}"] if y.k25_crossed else [])),
             ("D55 K06 → K06_now", arrow(y.K06, y.K06_now), [f"前(抜けた時刻の状態): {c['g'].K06_state.iat[0]}", f"後(返した時刻): {y.K06_now_state} 下げ{cr['K06_fall_pips']}pips({cr['K06_fall_atr']}倍) 上げ{cr['K06_rise_pips']}pips({cr['K06_rise_atr']}倍) 基準3倍",
                                                          f"spike_sell={y.spike_sell or 'なし'}  tie={y.tie or 'なし'}"]),
             ("D56 K15(流れ) → K15_shape(形)", arrow(y.K15, y.K15_shape), [why("K15")]),
             ("D58 K34 と k34_mid_atr", y.K34 + (f"  振れ {y.k34_mid_atr}ATR" if has else ""), [why("K34"), "振れの基準の数字は資料に無いので○×は付けない"]),
             ("gap_return", y.gap_return + (f"  {float(y.gap_pips):+.1f}pips" if y.gap_pips else ""), [f"抜けた足 {F.jst(y.brk_t)} → 返した足 {F.jst(r.time_utc)}"]),
             ("k08_detail(K08 は前のまま)", y.K08, [f"入る向き({r.side})に逆か: 日足の流れ={y.k08_d_flow} 日足の形={y.k08_d_shape}", f"4時間の流れ={y.k08_h4_flow} 4時間の形={y.k08_h4_shape}"])]
    yy = .945; lh = 9.8 * 1.38 / 72 / 13
    import textwrap
    for head, ans, lines in items:
        fig.text(.655, yy, head, fontsize=11.5, va="top", weight="bold"); yy -= lh * 1.35
        fig.text(.665, yy, ans, fontsize=13, va="top", color="#c62828" if "★" in ans else "black"); yy -= lh * 1.5
        for line in lines:
            for part in textwrap.wrap(line, 48, drop_whitespace=False): fig.text(.665, yy, part, fontsize=9.8, va="top"); yy -= lh
        yy -= lh * .6
    F.finish(fig, f"BF2_{no:02d}_{r.id}.png")


def main(folder, nums):
    F.setup(); Y = data(); sel = select(Y); d = F.load(folder); F.targets_all(); T = F.both().set_index("id", drop=False); Yi = Y.set_index("id")
    rows = []
    for no, rid, note in sel:
        y = Yi.loc[rid]
        rows.append(dict(pic=f"BF2_{no:02d}", id=rid, note=note, **{k: y[k] for k in ("time_utc", "side", "K17", "K17_both", "K25", "K25_side", "k25_crossed", "K06", "K06_now", "spike_sell", "tie", "K15", "K15_shape", "K34", "k34_mid_atr", "gap_return", "gap_pips", "K08")}))
        if nums and no not in nums: continue
        for f in OUT.glob(f"BF2_{no:02d}_*.png"): f.unlink()
        r = type("R", (), T.loc[rid].to_dict())()
        pic(d, no, r, y, note)
    out = HERE / "tables/step_bf2_key.csv"; out.write_text(f"# 実験。観測専用 / READY通知不可 / 売買未使用。BF2 の絵の一覧。13〜24 を選ぶ乱数の種 {SEED}。\n"); pd.DataFrame(rows).to_csv(out, mode="a", index=False)


if __name__ == "__main__":
    main(sys.argv[1], [int(x) for x in sys.argv[2:]])
