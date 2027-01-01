"""実験。観測専用 / READY通知不可 / 売買未使用。手順BI3 の絵 6枚。行の時刻までに閉じた足だけ。
python -B step_bi3_pics.py [BI3_01 ...]"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Q = _load("v7bi3T", HERE / "code/step_bi3_table.py")
P = _load("v7bi3P", HERE / "code/step_bi_pics.py")
np, pd, F, I, read, M, TAB, plt = Q.np, Q.pd, Q.F, Q.I, Q.read, Q.M, Q.TAB, P.plt
OUT = ROOT / "docs/research/v7_scenes/step_bi3"


def rows():
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    A = Q.base(); T = A.merge(rd("step_bi3_table.csv.gz"), on="id").merge(P.B.base()[["id", "entry"]], on="id").merge(rd("step_bi2_table.csv.gz")[["id", "k31C_past786"]], on="id")
    rng = np.random.RandomState(20270112)
    pick = lambda m: T.id[m].tolist()[rng.randint(int(m.sum()))]
    L = [("K14", "X3961"), ("K20", "X4676"), ("K31", "X0296"), ("K14", pick(T.k14b_h4_how == "取り直した")),
         ("K20", pick(T.k20_pattern_line_lost == "○")), ("K31", pick(T.k31_fix == "○"))]
    return [(f"BI3_{n + 1:02d}", k, i) for n, (k, i) in enumerate(L)], T.set_index("id", drop=False)


def draw(d, name, item, o):
    T = np.datetime64(o["time_utc"], "ns"); sg = 1 if o["side"] == "買い" else -1; tf = o["tf"]; E = float(o["entry"])
    fig = plt.figure(figsize=(14, 7.6), dpi=80); ax = fig.add_axes([.06, .34, .92, .56]); text = []
    title = dict(K14="K14 押し安値・戻り高値の古さと取り直し", K20="K20 場面の線と、足した条件で消えた線", K31="K31 端の後の一番深い戻り")[item]
    if item == "K14":
        got = Q.level(d, T, "H4", sg); n = d.n_at("H4", T); v, j, br = got
        a = max(0, min(n - 100, j - 10)); P.candles(ax, d, "H4", a, n, "4時間足(閉じた足だけ)")
        word = "押し安値" if sg > 0 else "戻り高値"
        ax.plot([j, n], [v, v], color="#6a1b9a", lw=1.6, ls="--", label=f"元の{word} {v:.3f}"); ax.plot(j, v, "o", ms=9, color="#6a1b9a")
        if br is not None: ax.plot(br, d.arr["H4"][3][br], "X", ms=12, color="#c62828", label="実体で崩れた最初の足")
        if o["k14b_h4_px"] and o["k14b_h4_how"] == "取り直した":
            vb = float(o["k14b_h4_px"]); jb = n - 1 - int(o["k14b_h4_age"])
            ax.plot([jb, n], [vb, vb], color="#00838f", lw=1.8, label=f"取り直した{word} {vb:.3f}"); ax.plot(jb, vb, "o", ms=9, color="#00838f")
        text += [f"元: {o['k14_h4_age']}本前 / 今の値段から {o['k14_h4_dist_pips']}pips({o['k14_h4_dist_atr']}ATR) / 崩れていない={o['k14_h4_held']}  (マイナス=崩れた側)",
                 f"取り直し({o['k14b_h4_how']}): {o['k14b_h4_age'] or '-'}本前 / {o['k14b_h4_dist_pips'] or '-'}pips({o['k14b_h4_dist_atr'] or '-'}ATR) / 崩れていない={o['k14b_h4_held']}"]
    elif item == "K20":
        g = F.context.targets[o["src"]][(o["time_utc"], o["side"])]; rep = M.ranked(d, T, g, sg, M.RANK)[0]
        e, _w, ltf = M.row_line(d, T, rep, sg); up = sg > 0; brk = np.datetime64(rep.time_utc, "ns")
        n = d.n_at(tf, T); ref = d.n_at(tf, brk - np.timedelta64(5, "m")); p = read.pattern(d, T, tf)
        pl = p["U" if up else "Dn"] if p["name"] != "なし" else None
        a = max(0, min(n - 150, int(pl[0]) - 10 if pl is not None else n - 150)); P.candles(ax, d, tf, a, n, f"場面の足 {tf}")
        lo, hi = float(d.arr[tf][2][a:n].min()), float(d.arr[tf][1][a:n].max())
        got = {}
        for N in I.v6h.WINDOWS:
            for k, q in Q.owner(d, tf, up, ref, N).items(): got.setdefault(k, q)
        px = d.arr[tf][1 if up else 2]; s = 1 if up else -1
        lost = [q for q in got.values() if Q.why_lost(q) in ("触れの間4本", "端の間を終値で割った")]
        now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
        lost = sorted(lost, key=lambda q: abs(float(px[q["a"]]) + s * q["slope"] * (ref - q["a"]) - now))[:2]
        def seg(x0, y0, sl, **kw):
            xs = np.arange(max(a, x0), n + 1); ax.plot(xs, y0 + sl * (xs - x0), **kw)
        for k, q in enumerate(lost): seg(q["a"], float(px[q["a"]]), s * q["slope"], color="#ef6c00", lw=1.4, ls="--", label=f"本当に消えた線({Q.why_lost(q)})")
        if pl is not None: ax.plot(np.arange(max(a, int(pl[0])), n + 1), [float(I.v6h.at(pl, i)) for i in range(max(a, int(pl[0])), n + 1)], color="#1565c0", lw=2, label="型の線(入る向きで抜ける側)")
        if rep.type == "1" and ltf == tf:
            ax.plot(np.arange(max(a, int(e["ln"][0])), n + 1), [float(I.v6h.at(e["ln"], i)) for i in range(max(a, int(e["ln"][0])), n + 1)], color="#2e7d32", lw=2, label="場面の線(斜め)")
        elif rep.type != "1": ax.axhline(float(rep.line_px), color="#2e7d32", lw=1.6, label=f"場面の線({P.B.M.CLS[rep.type]}) {float(rep.line_px):.3f}")
        ax.axvline(ref, color="gray", ls=":", lw=1, label="場面の線を抜けた足")
        ax.set_ylim(min(lo, E) - (hi - lo) * .08, max(hi, E) + (hi - lo) * .08)
        text += [f"場面の斜めの線: 所有者の引き方の一覧に={o['k20_scene_line_in_owner']} 消えた側に={o['k20_scene_line_lost']}{o['k20_scene_line_lost_why']} / 型の線: 一覧に={o['k20_pattern_line_in_owner']} 消えた側に={o['k20_pattern_line_lost']}{o['k20_pattern_line_lost_why']}",
                 f"本当に消えた線 {o['k20_lost_true']}本(橙は近い2本まで) / 後で割れただけ(消したのではない) {o['k20_broken_not_lost']}本"]
    else:
        w = read.wave_big(d, "H4", T); st = w["dir"]; Fp = w["end_px"]; e4 = d.end["H4"]; k = int(np.searchsorted(e4, np.datetime64(w["end_t"], "ns")))
        m = Q.raw5(); m = m[(m.index >= pd.Timestamp(e4[k - 1])) & (m.index < pd.Timestamp(T))]
        g = m.resample("5min", label="right", closed="left").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
        for i, r in enumerate(g.itertuples()):
            col = "#e0524a" if r.BidClose >= r.BidOpen else "#3b6fd1"; ax.plot([i, i], [r.BidLow, r.BidHigh], color=col, lw=.7)
            ax.add_patch(plt.Rectangle((i - .33, min(r.BidOpen, r.BidClose)), .66, max(abs(r.BidClose - r.BidOpen), .003), color=col))
        ticks = list(range(0, len(g), max(1, len(g) // 6))); ax.set_xticks(ticks); ax.set_xticklabels([(g.index[i] + pd.Timedelta("9h")).strftime("%m-%d %H:%M") for i in ticks], fontsize=8)
        ax.set_title("端を含む4時間足の始まりから場面の時刻まで(5分足)", fontsize=11, loc="left"); ax.set_xlim(-1, len(g) + 2); ax.grid(alpha=.25)
        far = g.BidHigh.values if st > 0 else g.BidLow.values
        hits = np.flatnonzero(st * (far - Fp) >= -6e-4)
        ax.axhline(Fp, color="#6a1b9a", lw=1, ls="--", label=f"流れの端 {Fp:.3f}")
        ax.plot(hits[0], far[hits[0]], "o", ms=10, color="#6a1b9a", label="端に最初に届いた足")
        if len(hits) > 1 and hits[-1] > hits[0] + 1: ax.plot(hits[-1], far[hits[-1]], "s", ms=10, mfc="none", color="#6a1b9a", label="同じ値段にもう一度届いた足")
        for h, col, nm in (("B", "#c62828", "B"), ("C", "#1565c0", "C")):
            start = w["start_px"] if h == "B" else float(o["k31C_start_px"])
            for key, ls, word in (("depth", ":", "前の列"), ("depth_fix", "-", "直した列")):
                if h == "C" and not (key == "depth" and o["k31C_depth"] == o["k31C_depth_fix"]):
                    px = Fp - st * float(o[f"k31C_{key}"]) * st * (Fp - start)
                    ax.axhline(px, color="#1565c0" if key == "depth_fix" else "#ef6c00", lw=1.2, ls=ls, label=f"C の一番深い戻り({word}) {o['k31C_' + key]}")
                elif h == "C": ax.axhline(Fp - float(o["k31C_depth"]) * (Fp - start), color="#1565c0", lw=1.4, label=f"C の一番深い戻り(直しなし) {o['k31C_depth']}")
        text += [f"前の列: B {o['k31B_depth']} / C {o['k31C_depth']}   直した列: B {o['k31B_depth_fix']} / C {o['k31C_depth_fix']}   直した行={o['k31_fix']}",
                 "端は最初に届いた時とする(元の B と同じ)。端が5分足の始まる前の行は、1分足の控えから5分足を作って測り直す。"]
    ax.axhline(E, color="black", lw=1.1, ls="-.", label=f"入る値段 {E:.3f}")
    fig.suptitle(f"{name}  {o['id']}  {o['side']}  {str(np.datetime64(T + P.JST, 'm')).replace('T', ' ')}(日本時間)  {title}", fontsize=13, x=.01, ha="left")
    h_, l_ = ax.get_legend_handles_labels(); fig.legend(h_, l_, loc="upper left", bbox_to_anchor=(.02, .29), ncol=4, fontsize=10, frameon=False)
    P.footer(fig, text, y=.14)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{name}.png"; fig.savefig(p); plt.close(fig); assert p.stat().st_size <= 300_000


if __name__ == "__main__":
    L, T = rows(); d = F.load(Q.CACHE); F.targets_all()
    for name, item, i in L:
        if len(sys.argv) == 1 or name in sys.argv[1:]:
            draw(d, name, item, T.loc[i].to_dict()); print(name, item, i)
