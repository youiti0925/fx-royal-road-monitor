"""実験。観測専用 / READY通知不可 / 売買未使用。手順BF 3回目の絵。時刻より後の足は描かない。
python -B step_bf3_pics.py blind DIR OUTDIR [番号 ...]  (答えの列を描かない下書き。先に目で読むため)
python -B step_bf3_pics.py final DIR [番号 ...]         (DIR の c.pkl を読むだけ)"""
import importlib.util
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bf3t", HERE / "code/step_bf3_table.py")
G = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(G)
F, M, S, read, np, pd, I = G.F, G.M, G.S, G.read, G.np, G.pd, G.I
SEED = 20270103
KEYS = ("time_utc", "side", "K15", "K15_shape", "K15_big", "K15_leg", "K34", "k34_mid_atr", "K34_mid10", "K34_mid15", "K17_both", "k17_touch_gap_min", "k17_touch_span", "K17_spread", "K17_spread10", "K25_side", "k25_crossed", "gap_return", "K25_clean")


def data():
    Y = pd.read_csv(HERE / "tables/step_bf3_table.csv.gz", skiprows=2, dtype=str, keep_default_na=False)
    assert len(Y) == 9585
    return Y


def select(Y):
    k2 = pd.read_csv(HERE / "tables/step_bf2_key.csv", comment="#").set_index("pic"); k1 = pd.read_csv(HERE / "tables/step_bf_key.csv", comment="#")
    sel = [(n, k2.id[f"BF2_{p:02d}"], f"BF2_{p:02d}") for n, p in enumerate((6, 7, 8, 11, 12, 14, 16, 23), 1)]
    rng = np.random.default_rng(SEED); seen = set(k2.id) | set(k1.id); times = Y.time_utc.values.astype("datetime64[ns]")
    used = [times[Y.index[Y.id == i][0]] for _, i, _ in sel]
    n = 9
    for item, old, new in (("K15", "K15_shape", "K15_big"), ("K34", "K34", "K34_mid10"), ("K17", "K17_both", "K17_spread"), ("K25", "K25_side", "K25_clean")):
        for ans in ("×", "×", "○", "○"):
            for i in rng.permutation(Y.index[(Y[old] == "○") & (Y[new] == ans)]):
                if Y.id[i] not in seen and all(abs(times[i] - t) >= np.timedelta64(24, "h") for t in used): break
            else: raise SystemExit(f"{item} {ans} の行が足りない")
            used.append(times[i]); seen.add(Y.id[i]); sel.append((n, Y.id[i], f"{item} 前○・新{ans}")); n += 1
    return sel


def pic(d, no, r, y, note, out, blind):
    plt = F.plt
    c = F.context(d, r); R, sg, tf, T, e, lt, rep = c["R"], c["sg"], c["tf"], c["T"], c["e"], c["line_tf"], c["rep"]
    up = sg > 0; slant = rep.type == "1"; n2 = d.n_at(tf, T)
    fig = plt.figure(figsize=(21 if not blind else 15, 11))
    fig.text(.006, .988, f"実験・観測専用・入ってよいではない   BF3_{no:02d}  {F.jst(r.time_utc, '%Y-%m-%d %H:%M')}(日本時間)「戻って返した」{r.side}   {'' if blind else r.id + '  ' + note}   この時刻までに閉じた足だけ", fontsize=13, va="top")
    w = .42 if blind else .295
    box = lambda col, row: [.04 + (w + .035) * col, .53 - .48 * row, w, .41]
    # 1: K17
    n = d.n_at(lt, T); a0 = int(e["ln"][0]) if slant else n - 110
    p = F.panel(fig, box(0, 0), d, lt, T, min(max(100, n - a0 + 15), 300), f"[K17] {I.TFJ[lt]} 場面の線({M.CLS[rep.type]})")
    if slant:
        t = G.touches(e["ln"]); _, h, l, _ = d.arr[lt]; px = h if up else l
        lo, hi = p.ax.get_ylim(); p.ax.set_ylim(lo - .1 * (hi - lo), hi + .14 * (hi - lo))
        F.seg(p, e["ln"], t["a"], n, color="#6a1b9a", lw=1.6)
        F.point(p, t["a"], float(px[t["a"]]), "端1", "#6a1b9a", up, "o", 8, 0, 12); F.point(p, t["b"], float(px[t["b"]]), "端2", "#6a1b9a", up, "o", 8, 0, 12)
        for k, i in enumerate(t["t"]): F.point(p, i, float(px[i]), f"触{k + 1}", "#6a1b9a", up, "s", 6, 0, 24 + 10 * (k % 2))
        p.ax.text(.01, .02, "となり合う点の間隔(本): 端1 " + " / ".join(map(str, t["gaps"])) + " 端2", transform=p.ax.transAxes, fontsize=10, bbox=dict(fc="white", ec="none", alpha=.85))
    else:
        F.level(p, float(rep.line_px), f"線 {float(rep.line_px):.3f}", "#ef6c00", "-", 2)
    # 2: K25
    pat = R["pattern"][tf]; _, h2, l2, _ = d.arr[tf]
    start = int(min(pat["U"][0], pat["Dn"][0])) if pat["name"] != "なし" else n2 - 110
    p = F.panel(fig, box(1, 0), d, tf, T, min(max(80, n2 - start + 12), 260), f"[K25] {I.TFJ[tf]} 読みの型={pat['name']}")
    if pat["name"] != "なし":
        for key, col, nm, arr in (("U", "#1565c0", "上の線", h2), ("Dn", "#ad1457", "下の線", l2)):
            ln = pat[key]; F.seg(p, ln, ln[0], n2 - 1, color=col, lw=1.6)
            for i in (int(ln[0]), int(ln[2])): F.point(p, i, float(arr[i]), nm[0], col, key == "U", "o", 6)
        xs = np.arange(max(start, p.a), n2); gapv = F.v6h.at(pat["U"], xs) - F.v6h.at(pat["Dn"], xs)
        hit = xs[(gapv <= 0) & (xs >= int(max(pat["U"][0], pat["Dn"][0])))]
        if len(hit):
            p.ax.axvline(int(hit[0]) - p.a, color="black", lw=1, ls=":"); p.ax.text(int(hit[0]) - p.a, .03, "2本が交わった足", transform=p.ax.get_xaxis_transform(), fontsize=9, ha="right")
    # 3: K15
    q = G.leg(d, tf, T, sg)
    p = F.panel(fig, box(0, 1), d, tf, T, min(max(90, n2 - q["i0"] + 15), 230) if q else 100, f"[K15] {I.TFJ[tf]} 大きい動きと、形を決めた4つの山谷")
    lo, hi = p.ax.get_ylim(); p.ax.set_ylim(lo - .08 * (hi - lo), hi + .08 * (hi - lo))
    F.swings2(p, d, tf, n2)
    if q:
        y0, y1 = (h2[q["i0"]], l2[q["i1"]]) if up else (l2[q["i0"]], h2[q["i1"]])
        p.ax.annotate("", (q["i1"] - p.a, float(y1)), (q["i0"] - p.a, float(y0)), arrowprops=dict(arrowstyle="->", color="black", lw=1.4, ls="--"))
        pts = [float(h2[i]) for i in q["U"]] + [float(l2[i]) for i in q["D"]]
        x0 = min(q["U"] + q["D"]) - p.a - 1; x1 = n2 - 1 - p.a
        p.ax.add_patch(plt.Rectangle((x0, min(pts)), x1 - x0, max(pts) - min(pts), fill=False, ec="#2e7d32", lw=1.3))
        p.ax.text(.01, .02, f"点線の矢印=その前の逆向きの動き {100 * q['size']:.0f}pips   緑の枠=4つの山谷の幅 {100 * q['width']:.0f}pips", transform=p.ax.transAxes, fontsize=10, bbox=dict(fc="white", ec="none", alpha=.85))
    # 4: K34
    neck = I._neck(c["x"]); has = y.k34_mid_atr != ""
    if has: ia, ib = (int(np.searchsorted(d.end[tf], np.datetime64(neck[k], "ns"), "left")) for k in ("a_t", "b_t"))
    p = F.panel(fig, box(1, 1), d, tf, T, min(max(45, n2 - ia + 15), 220) if has else 70, f"[K34] {I.TFJ[tf]} " + (neck["name"] if has else "入る向きの二つの山(底)は無い"))
    if has:
        top = neck["name"].startswith("二つの山"); word = "山" if top else "底"
        lo, hi = p.ax.get_ylim(); p.ax.set_ylim(min(lo, neck["neck_px"]) - .12 * (hi - lo), max(hi, neck["neck_px"]) + .12 * (hi - lo))
        F.point(p, ia, neck["a_px"], f"{word}1", "#00838f", top, "v" if top else "^", 9); F.point(p, ib, neck["b_px"], f"{word}2", "#00838f", top, "v" if top else "^", 9)
        F.level(p, neck["neck_px"], f"首 {neck['neck_px']:.3f}", "#00838f", "-.")
        base = min(neck["a_px"], neck["b_px"]) if top else max(neck["a_px"], neck["b_px"])
        p.ax.annotate("", ((ia + ib) / 2 - p.a, neck["neck_px"]), ((ia + ib) / 2 - p.a, base), arrowprops=dict(arrowstyle="<->", color="black", lw=1.3))
    if not blind:
        for k in ("K15", "K34"): assert c["got"]["A"][k][0] == y[k], (r.id, k)
        items = [("K15", [f"前 K15={y.K15}  K15_shape={y.K15_shape}", f"新 K15_big={y.K15_big}  K15_leg={y.K15_leg or '測れない'}"]),
                 ("K34", [f"前 K34={y.K34}  深さ={y.k34_mid_atr or '-'}ATR", f"新 K34_mid10={y.K34_mid10}  K34_mid15={y.K34_mid15}", "1.0と1.5はAIの仮"]),
                 ("K17", [f"前 K17_both={y.K17_both}", f"触れ: 一番近い間隔={y.k17_touch_gap_min or '-'}本  触れ2つ目の位置={y.k17_touch_span or '-'}", f"新 K17_spread(20本)={y.K17_spread}  K17_spread10(10本・AIの仮)={y.K17_spread10}"]),
                 ("K25", [f"前 K25_side={y.K25_side}  2本={y.k25_crossed or '-'}  gap_return={y.gap_return}", f"新 K25_clean={y.K25_clean}"])]
        x, yy, lh = .968 - .0, .92, .024
        x = .04 + 2 * (w + .035)
        for head, lines in items:
            fig.text(x, yy, head, fontsize=13, weight="bold", va="top"); yy -= lh * 1.3
            for line in lines:
                for part in textwrap.wrap(line, 30, drop_whitespace=False): fig.text(x, yy, part, fontsize=11.5, va="top"); yy -= lh
            yy -= lh
    path = out / f"BF3_{no:02d}{'' if blind else '_' + r.id}.png"
    fig.savefig(path, dpi=75); plt.close(fig); F.dr.fixed(F.Image.open(path).convert("RGB"), path, 300_000)
    assert path.stat().st_size <= 300_000; print(path.name, path.stat().st_size, flush=True)


def main(mode, folder, rest):
    blind = mode == "blind"
    out = Path(rest.pop(0)) if blind else F.OUT
    out.mkdir(parents=True, exist_ok=True); nums = [int(v) for v in rest]
    F.setup(); Y = data(); sel = select(Y); d = F.load(folder); F.targets_all(); T = F.both().set_index("id", drop=False); Yi = Y.set_index("id")
    rows = []
    for no, rid, note in sel:
        yr = Yi.loc[rid]; rows.append(dict(pic=f"BF3_{no:02d}", id=rid, note=note, **{k: yr[k] for k in KEYS}))
        if nums and no not in nums: continue
        pic(d, no, type("R", (), T.loc[rid].to_dict())(), yr, note, out, blind)
    p = HERE / "tables/step_bf3_key.csv"; p.write_text(f"# 実験。観測専用 / READY通知不可 / 売買未使用。BF3 の絵の一覧。09〜24 を選ぶ乱数の種 {SEED}。\n"); pd.DataFrame(rows).to_csv(p, mode="a", index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
