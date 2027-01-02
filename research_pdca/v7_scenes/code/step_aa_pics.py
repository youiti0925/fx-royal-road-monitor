"""実験。観測専用 / READY通知不可 / 売買未使用。手順AA の絵: K23 の止め(丸)と抜け(×)を、数える範囲の足に固まりの番号で描く。下の5分足と45項目の絵は前の K23 の絵(手順L)と同じ。場面の記録で、入る所ではない。
python -B step_aa_pics.py DIR key / draw AA01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


SL = _load("v7stepaasl", HERE / "code/step_l_pics.py")
AT = _load("v7stepaat", HERE / "code/step_aa_table.py")
S, read, np, pd, plt, I, END = SL.S, SL.read, SL.np, SL.pd, SL.plt, SL.I, SL.END
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_aa"
KEY = HERE / "tables/step_aa_key.csv"
BLK, BLUE, RED, GRY = "#000000", SL.BLUE, "#c62828", "#8a8a8a"


def table(suf):
    R = pd.read_csv(HERE / f"tables/step_aa_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False); return R[R.k23_tf != ""]


def make_key():
    out = []
    for suf in ("halfyear", "2y_extra"):
        R = table(suf).sort_values(["time_utc", "side"], kind="stable"); v = R.k23_n_ok_v3.astype(int)
        for label, q in (("4", R[v == 4]), ("3", R[v == 3]), ("2以下", R[v <= 2])):
            n = min(4, len(q)); print(suf, "n_ok_v3", label, "行", len(q), "取った", n)
            for k in range(n):
                r = q.iloc[int((k + .5) * len(q) / n)]
                out.append(dict(source=suf, group=label, id=r.id, time_utc=r.time_utc, side=r.side, **{c: r[c] for c in AT.NEW}, K23=r.K23))
    out = [dict(name=f"AA{i:02d}", **x) for i, x in enumerate(out, 1)]
    pd.DataFrame(out).to_csv(KEY, index=False)
    print(pd.DataFrame(out)[["name", "id", "k23_tf", "k23_stops_now", "k23_stops_c24", "k23_stops_c96", "k23_breaks_now", "k23_breaks_since", "k23_breaks_since_c24", "k23_n_ok_now", "k23_n_ok_v3"]].to_string(index=False))


def draw(d, m, work, name):
    suf = m.source; A = SL.table(f"{suf}"); r = next(A[A.id == m.id].itertuples())
    L, T, sg, x, k23 = SL.scene(d, r, suf); tf, px = k23; assert tf == m.k23_tf and abs(px - float(m.k23_px)) < 6e-4, (k23, m.k23_tf, m.k23_px)
    Ln = pd.read_csv(HERE / f"tables/scene_lines_{suf}.csv", comment="#", dtype=str, keep_default_na=False)
    g = Ln[(Ln.after_outcome == "戻って返した") & (Ln.after_back_t == r.time_utc) & (Ln.side == r.side) & Ln.type.isin(["4"] if "水平の線" in r.K23_why else ["2", "3"])]
    line_t = np.datetime64(min(g[(g.line_px.astype(float) - px).abs() < 6e-4].time_utc), "ns")
    px = float(m.k23_px)
    C = AT.count(d, T, tf, px, sg, line_t); st = [i for i, _ in C["touches"]]; fl = [i for i, _ in C["since"]]
    g24, g96, b24 = (AT.merge(v, gap) if v else [] for v, gap in ((st, 24), (st, 96), (fl, 24)))
    assert (len(st), max(g24, default=0), max(g96, default=0), len(C["now"]), len(fl), max(b24, default=0)) == tuple(int(getattr(m, c)) for c in ("k23_stops_now", "k23_stops_c24", "k23_stops_c96", "k23_breaks_now", "k23_breaks_since", "k23_breaks_since_c24"))
    a, z = C["a"], C["n"]; _, h, l, c = d.arr[tf]; TF = I.TFJ[tf]

    def marks(ax, start, fs):
        for k, ((i, s), no) in enumerate(zip(C["touches"], g24)):
            if i >= start: SL.tag(ax, i - start, float(l[i] if s > 0 else h[i]), f"止{no}", BLUE, s < 0, k, ms=9, fs=fs)
        num = dict(zip(fl, b24))
        for k, (i, s) in enumerate(C["now"]):
            if i < start: continue
            inn = i in num; col = BLK if inn else GRY
            ax.plot(i - start, float(c[i]), "x", ms=9 if inn else 7, color=col, mew=2 if inn else 1.3, zorder=6)
            ax.annotate(f"抜{num[i]}" if inn else "外", (i - start, float(c[i])), textcoords="offset points", xytext=(0, (10 + 11 * (k % 3)) * (1 if s > 0 else -1)),
                        ha="center", va="bottom" if s > 0 else "top", color=col, fontsize=fs - 1 if inn else fs - 3, zorder=7)

    def panel(ax, start, fs, title):
        lo, hi = SL.candles(ax, d, tf, start, z); lo, hi = min(lo, px), max(hi, px); pad = .14 * (hi - lo); ax.set_ylim(lo - pad, hi + pad); n = z - start
        frm, to = max(C["frm"], start) - start, C["to"] - start
        if to > frm: ax.axvspan(frm, to, color="#fff3c4", alpha=.55, zorder=0)
        if 0 <= to < n: ax.axvline(to, color=RED, lw=1.2, ls=":"); ax.text(to, hi + pad * .9, "今の抜け(ここから右は抜けの数に入れない)", color=RED, fontsize=11, ha="right", va="top")
        ax.axhspan(px - read.Z, px + read.Z, color="#808080", alpha=.2); SL.level(ax, n, px, f"K23の線 {px:.3f}", BLK, "--", 1.3)
        for no in sorted(set(g96)):                                        # 96本まとめの固まりは下の青い横線
            ii = [i for i, g_ in zip(st, g96) if g_ == no and i >= start]
            if ii: y = lo - pad * .65; ax.plot([ii[0] - start - n * .002, ii[-1] - start + n * .002], [y, y], color=BLUE, lw=5, solid_capstyle="butt"); ax.text((ii[0] + ii[-1]) / 2 - start, y - pad * .08, f"96-{no}", color=BLUE, fontsize=fs - 1, ha="center", va="top")
        marks(ax, start, fs); ax.set_title(title, fontsize=13, loc="left")

    def overlay(fig, p):
        lo, hi = min(p.lo, px - .03), max(p.hi, px + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi); SL.level(p.ax, p.n - p.a, px, f"K23が数えた線 {px:.3f}", BLK, "--", 1.6)
    top = SL.base_picture(d, r, L, work, overlay)
    fig = plt.figure(figsize=(22, 14))
    panel(fig.add_axes([.04, .53, .95, .44]), a, 11, f"数える範囲の全部: {TF}足 {z - a}本(右端=この場面の時刻)。止N=24本まとめの固まりN / 96-N=96本まとめ(下の青い横線) / 抜N=今の抜けの前の固まりN(黄色の地の中) / 外=今の数にだけ入る")
    za = max(a, z - 200)
    panel(fig.add_axes([.04, .04, .95, .43]), za, 12, f"右端の拡大: 直近の{TF}足 {z - za}本(番号は上の段と同じ)")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    f = [m.k23_c1, m.k23_c2_now, m.k23_c3, m.k23_c4_now]
    lines = [(f"{name}  手順AA: K23の今の答え={m.K23}   ○の数 今={m.k23_n_ok_now} → v3={m.k23_n_ok_v3}   {r.id} {r.side} {r.time_jst[:16]}(日本時間)   線 {px:.3f}({TF}足で数える)   場面の記録。入る所ではない", RED, 17),
             (f"止め: 今={m.k23_stops_now}回 / 24本まとめ={m.k23_stops_c24}回 / 96本まとめ={m.k23_stops_c96}回      抜け: 今={m.k23_breaks_now}回 / 最初の止めから今の抜けの前まで={m.k23_breaks_since}回 / それを24本まとめ={m.k23_breaks_since_c24}回", BLK, 16),
             (f"条件1 上の足で引ける={m.k23_c1}   条件2 止め3回以上: 今={m.k23_c2_now} / c24={m.k23_c2_c24} / c96={m.k23_c2_c96}   条件3 キリ番20pips以内={m.k23_c3}   条件4 抜け3回未満: 今={m.k23_c4_now} / 範囲を限る={m.k23_c4_since} / +24本まとめ={m.k23_c4_since_c24}", BLK, 14),
             ("今の形=条件1,2今,3,4今   v3=条件1,2のc24,3,4の「範囲を限る+24本まとめ」。まとめ方と範囲は全部 AI の仮の決め方(資料に本数の決まりは無い)。丸=帯(線の±3pips)に触れて返した最初の足。×=終値が帯の反対側へ移った足", BLK, 12)]
    SL.stack([SL.banner(lines, work), top, SL.Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(AT.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str, keep_default_na=False); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
        for m in K.itertuples():
            if m.name in sys.argv[3:]: draw(d, m, work, m.name)
