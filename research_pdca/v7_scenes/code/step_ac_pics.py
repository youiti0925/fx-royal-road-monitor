"""実験。観測専用 / READY通知不可 / 売買未使用。手順AC の絵: 手順AB と同じ3段。止め・抜けに v5 の固まりの番号。場面の記録で、入る所ではない。
python -B step_ac_pics.py DIR key / draw AC01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


ABP = _load("v7stepacabp", HERE / "code/step_ab_pics.py")
CT = _load("v7stepacct", HERE / "code/step_ac_table.py")
SL, AT, S, read, np, pd, plt, I, END = ABP.SL, CT.AT, ABP.S, ABP.read, ABP.np, ABP.pd, ABP.plt, ABP.I, ABP.END
BLK, BLUE, RED, GRY = ABP.BLK, ABP.BLUE, ABP.RED, ABP.GRY
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ac"
KEY = HERE / "tables/step_ac_key.csv"
SEED = 20261231
REDO = ["AA02", "AA03", "AA04", "AA13", "AA14", "AA15", "AA18", "AB01", "AB02", "AB06", "AB14", "AB23", "AB24", "AB07", "AB08", "AB15"]
COLS = ["k23_tf", "k23_px", "k23_line_t", "k23_stops_c24", "k23_breaks_since", "k23_n_ok_v4", "k23_stops_v5", "k23_breaks_v5", "k23_c1", "k23_c2_v5", "k23_c3", "k23_c4_v5", "k23_n_ok_v5",
        "k23_stops_v5b", "k23_breaks_v5b", "k23_n_ok_v5b", "k23_n_ok_now", "k23_n_ok_v3", "K23"]


def table(suf):
    R = pd.read_csv(HERE / f"tables/step_ac_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False); return R[R.k23_tf != ""]


def make_key():
    T = {s: table(s) for s in ("halfyear", "2y_extra")}
    old = pd.concat([pd.read_csv(HERE / f"tables/step_{x}_key.csv", dtype=str, keep_default_na=False) for x in ("aa", "ab")]).set_index("name")
    row = lambda group, source, r: dict(group=group, source=source, id=r.id, time_utc=r.time_utc, side=r.side, **{c: r[c] for c in COLS})
    out = [row("描き直し " + n, old.source[n], T[old.source[n]].set_index("id", drop=False).loc[old.id[n]]) for n in REDO]
    ids = set(old.id); days = set(old.time_utc.str[:10]); lines = {(t, round(float(p), 3)) for t, p in zip(old.k23_tf, old.k23_px)}
    rng = np.random.default_rng(SEED)
    want = [("v5が4", lambda R: R.k23_n_ok_v5 == "4", 2), ("v4は4でv5は3以下", lambda R: (R.k23_n_ok_v4 == "4") & (R.k23_n_ok_v5.astype(int) <= 3), 1),
            ("v4は3以下でv5は4", lambda R: (R.k23_n_ok_v5 == "4") & (R.k23_n_ok_v4.astype(int) <= 3), 1)]
    for label, f, per in want:
        for suf, R in T.items():
            Q = R[f(R)].sort_values(["time_utc", "side"], kind="stable"); got = []
            for i in rng.permutation(len(Q)):
                r = Q.iloc[int(i)]; line = (r.k23_tf, round(float(r.k23_px), 3))
                if r.id in ids or r.time_utc[:10] in days or line in lines: continue
                ids.add(r.id); days.add(r.time_utc[:10]); lines.add(line); got.append(r)
                if len(got) == per: break
            print(label, suf, "行", len(Q), "取った", len(got)); out += [row(label, suf, r) for r in got]
    out = [dict(name=f"AC{i:02d}", **x) for i, x in enumerate(out, 1)]
    pd.DataFrame(out).to_csv(KEY, index=False)
    print(pd.DataFrame(out)[["name", "group", "id", "k23_tf", "k23_stops_c24", "k23_breaks_since", "k23_n_ok_v4", "k23_stops_v5b", "k23_stops_v5", "k23_breaks_v5", "k23_n_ok_v5b", "k23_n_ok_v5"]].to_string(index=False))


def draw(d, m, work, name):
    suf = m.source; A = SL.table(suf); r = next(A[A.id == m.id].itertuples())
    L, T, sg, x, k23 = SL.scene(d, r, suf); tf, px = k23; assert tf == m.k23_tf and abs(px - float(m.k23_px)) < 6e-4
    px = float(m.k23_px); V = CT.v5(d, T, tf, px, sg, np.datetime64(m.k23_line_t, "ns")); C = V["C"]; v = V["v5"]
    assert ((v["sn"] or [0])[-1], (v["bn"] or [0])[-1]) == (int(m.k23_stops_v5), int(m.k23_breaks_v5))
    a, z, to = C["a"], C["n"], C["to"]; _, h, l, c = d.arr[tf]; TF = I.TFJ[tf]; sno = dict(zip(v["stops"], v["sn"])); bno = dict(zip(v["flips"], v["bn"]))

    def panel(ax, start, fs, title):
        lo, hi = SL.candles(ax, d, tf, start, z); lo, hi = min(lo, px), max(hi, px); pad = .14 * (hi - lo); ax.set_ylim(lo - pad, hi + pad); n = z - start
        frm = max(v["frm"], start) - start
        if to - start > frm: ax.axvspan(frm, to - start, color="#fff3c4", alpha=.55, zorder=0)
        if 0 <= to - start < n: ax.axvline(to - start, color=RED, lw=1.2, ls=":"); ax.text(to - start, hi + pad * .9, "今の抜け(ここから右は数に入れない)", color=RED, fontsize=11, ha="right", va="top")
        ax.axhspan(px - read.Z, px + read.Z, color="#808080", alpha=.2); SL.level(ax, n, px, f"K23の線 {px:.3f}", BLK, "--", 1.3)
        for k, (i, s) in enumerate(C["touches"]):
            if i < start: continue
            y = float(l[i] if s > 0 else h[i])
            if i in sno: SL.tag(ax, i - start, y, f"止{sno[i]}", BLUE, s < 0, k, ms=9, fs=fs)
            else: SL.tag(ax, i - start, y, "後" if i >= to else "通", GRY, s < 0, k, ms=8, fs=fs)
        for k, (i, s) in enumerate(C["now"]):
            if i < start: continue
            inn = i in bno; col = BLK if inn else GRY
            ax.plot(i - start, float(c[i]), "x", ms=9 if inn else 7, color=col, mew=2 if inn else 1.3, zorder=6)
            ax.annotate(f"抜{bno[i]}" if inn else "外", (i - start, float(c[i])), textcoords="offset points", xytext=(0, (10 + 11 * (k % 3)) * (1 if s > 0 else -1)),
                        ha="center", va="bottom" if s > 0 else "top", color=col, fontsize=fs - 1 if inn else fs - 3, zorder=7)
        ax.set_title(title, fontsize=13, loc="left")

    def overlay(fig, p):
        lo, hi = min(p.lo, px - .03), max(p.hi, px + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi); SL.level(p.ax, p.n - p.a, px, f"K23が数えた線 {px:.3f}", BLK, "--", 1.6)
    top = SL.base_picture(d, r, L, work, overlay)
    fig = plt.figure(figsize=(22, 14))
    panel(fig.add_axes([.04, .53, .95, .44]), a, 11, f"数える範囲の全部: {TF}足 {z - a}本。止N・抜N=v5の6時間({V['w']}本)の固まりN(黄色の地=最初の止めから今の抜けの前) / 通=通り抜けで外した / 後=今の抜けの後で外した / 外=範囲の外のまたぎ")
    za = max(a, z - 200)
    panel(fig.add_axes([.04, .04, .95, .43]), za, 12, f"右端の拡大: 直近の{TF}足 {z - za}本(番号は上の段と同じ)")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    lines = [(f"{name}  手順AC: ○の数 v4={m.k23_n_ok_v4} → v5={m.k23_n_ok_v5}(v5b={m.k23_n_ok_v5b})   {r.id} {r.side} {r.time_jst[:16]}(日本時間)   線 {px:.3f}({TF}足で数える)   場面の記録。入る所ではない", RED, 17),
             (f"止め: v4={m.k23_stops_c24}回 → v5={m.k23_stops_v5}回(v5b={m.k23_stops_v5b}回)     抜け: v4={m.k23_breaks_since}回 → v5={m.k23_breaks_v5}回(v5b={m.k23_breaks_v5b}回)     K23の今の答え={m.K23}(今の○の数={m.k23_n_ok_now} / v3={m.k23_n_ok_v3})", BLK, 16),
             (f"v5の4条件: 1 上の足で引ける={m.k23_c1}   2 止め3回以上={m.k23_c2_v5}   3 キリ番20pips以内={m.k23_c3}   4 抜け3回未満={m.k23_c4_v5}      取った組: {m.group}", BLK, 14),
             ("数え方は全部 AI の仮の決め方。丸=帯(線の±3pips)に触れて返した最初の足。×=終値が帯の反対側へ移った足。右の一覧の「K23 v2」は前からある別の数え方", BLK, 12)]
    SL.stack([SL.banner(lines, work), top, SL.Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(AT.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str, keep_default_na=False); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
        for m in K.itertuples():
            if m.name in sys.argv[3:]: draw(d, m, work, m.name)
