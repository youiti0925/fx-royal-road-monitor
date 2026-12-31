"""実験。観測専用 / READY通知不可 / 売買未使用。手順AE: 見ていない12場面の K23 を v6(案。AI の仮の決め方)で数えた絵。場面の記録で、入る所ではない。
K23 の答えは変えない。勝ち負けは数えない。入る値段・利確などはこの絵に無い。
python -B step_ae_pics.py DIR key / draw AE01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


ACP = _load("v7stepaeacp", HERE / "code/step_ac_pics.py")
CT, SL, AT, S, read, np, pd, plt, I, END = ACP.CT, ACP.SL, ACP.AT, ACP.S, ACP.read, ACP.np, ACP.pd, ACP.plt, ACP.I, ACP.END
BLK, BLUE, RED, GRY = ACP.BLK, ACP.BLUE, ACP.RED, ACP.GRY
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ae"
KEY = HERE / "tables/step_ae_key.csv"
SEED = 20270101
V6 = "k23_ad_w2h_fs_pshort_dkeep_"
PERH = {"M15": 4, "H1": 1, "H4": .25}


def table(suf):
    R = pd.read_csv(HERE / f"tables/step_ac_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    D = pd.read_csv(HERE / f"tables/step_ad_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)[["id", V6 + "stops", V6 + "breaks", V6 + "nok"]]
    D.columns = ["id", "k23_stops_v6", "k23_breaks_v6", "k23_n_ok_v6"]; R = R.merge(D, on="id"); R = R[R.k23_tf != ""].copy()
    R["k23_c2_v6"] = [AT.yn(int(v) >= 3) for v in R.k23_stops_v6]; R["k23_c4_v6"] = [AT.yn(int(v) < 3) for v in R.k23_breaks_v6]
    return R


def make_key():
    T = pd.concat([table(s).assign(source=s) for s in ("halfyear", "2y_extra")]).sort_values(["time_utc", "side", "id"], kind="stable").reset_index(drop=True)
    old = pd.concat([pd.read_csv(HERE / f"tables/step_{x}_key.csv", dtype=str, keep_default_na=False) for x in ("aa", "ab", "ac")])
    ids = set(old.id); days = set(old.time_utc.str[:10]); lines = {(t, round(float(p), 3)) for t, p in zip(old.k23_tf, old.k23_px)}
    rng = np.random.default_rng(SEED); out = []
    c1, c2, c3, c4 = (T[c] == "○" for c in ("k23_c1", "k23_c2_v6", "k23_c3", "k23_c4_v6"))
    want = [("v6が4つ○", c1 & c2 & c3 & c4, 6), ("×(条件2だけ)", c1 & ~c2 & c3 & c4, 2), ("×(条件4だけ)", c1 & c2 & c3 & ~c4, 2),
            ("×(その他)", ~(c1 & c2 & c3 & c4) & ~(c1 & ~c2 & c3 & c4) & ~(c1 & c2 & c3 & ~c4), 2)]
    for label, f, per in want:
        Q = T[f]; got = []
        for i in rng.permutation(len(Q)):
            r = Q.iloc[int(i)]; line = (r.k23_tf, round(float(r.k23_px), 3))
            if r.id in ids or r.time_utc[:10] in days or line in lines: continue
            ids.add(r.id); days.add(r.time_utc[:10]); lines.add(line); got.append(r)
            if len(got) == per: break
        print(label, "行", len(Q), "取った", len(got))
        out += [dict(group=label, source=r.source, id=r.id, time_utc=r.time_utc, side=r.side, **{c: r[c] for c in ACP.COLS + ["k23_stops_v6", "k23_breaks_v6", "k23_c2_v6", "k23_c4_v6", "k23_n_ok_v6"]}) for r in got]
    out = [dict(name=f"AE{i:02d}", **x) for i, x in enumerate(out, 1)]
    pd.DataFrame(out).to_csv(KEY, index=False)
    print(pd.DataFrame(out)[["name", "group", "id", "k23_tf", "k23_stops_v6", "k23_breaks_v6", "k23_n_ok_v6", "k23_n_ok_v5", "K23"]].to_string(index=False))


def v6(d, T, tf, px, sg, line_t):
    C = AT.count(d, T, tf, px, sg, line_t); cl = d.arr[tf][3]; to = C["to"]; per = PERH[tf]

    def keep(i, s):
        x = cl[i:min(i + max(int(per), 1), to)] - px; return not bool((s * x < -read.Z).any())
    st = [i for i, s in C["touches"] if i < to and keep(i, s)]
    frm = st[0] - 1 if st else C["a"]
    x = cl[frm:to] if to > frm else cl[0:0]; side = np.where(x > px + read.Z, 1, np.where(x < px - read.Z, -1, 0)); at = np.flatnonzero(side != 0); s = side[at]
    fl = [frm + int(at[k]) for k in range(1, len(s)) if s[k] != s[k - 1]]
    return dict(C=C, stops=st, sn=CT.clus(st, CT.W6[tf]), flips=fl, bn=CT.clus(fl, int(2 * per)), frm=frm)


def draw(d, m, work, name):
    suf = m.source; A = SL.table(suf); r = next(A[A.id == m.id].itertuples())
    L, T, sg, x, k23 = SL.scene(d, r, suf); tf, px = k23; assert tf == m.k23_tf and abs(px - float(m.k23_px)) < 6e-4
    px = float(m.k23_px); v = v6(d, T, tf, px, sg, np.datetime64(m.k23_line_t, "ns")); C = v["C"]
    assert ((v["sn"] or [0])[-1], (v["bn"] or [0])[-1]) == (int(m.k23_stops_v6), int(m.k23_breaks_v6)), name
    a, z, to = C["a"], C["n"], C["to"]; _, h, l, c = d.arr[tf]; TF = I.TFJ[tf]; sno = dict(zip(v["stops"], v["sn"])); bno = dict(zip(v["flips"], v["bn"]))

    def panel(ax, start, fs, title):
        lo, hi = SL.candles(ax, d, tf, start, z); lo, hi = min(lo, px), max(hi, px); pad = .14 * (hi - lo); ax.set_ylim(lo - pad, hi + pad); n = z - start
        frm = max(v["frm"], start) - start
        if to - start > frm: ax.axvspan(frm, to - start, color="#fff3c4", alpha=.55, zorder=0)
        if 0 <= to - start <= n: xx = min(to - start, n - .5); ax.axvline(xx, color=RED, lw=1.2, ls=":"); ax.text(xx, hi + pad * .9, "今の抜け(ここから右は数に入れない)", color=RED, fontsize=11, ha="right", va="top")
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
    panel(fig.add_axes([.04, .53, .95, .44]), a, 11, f"数える範囲の全部: {TF}足 {z - a}本。止N=6時間の固まりN / 抜N=2時間の固まりN(黄色の地=最初の止めから今の抜けの前) / 通=通り抜けで外した / 後=今の抜けの後で外した / 外=範囲の外のまたぎ")
    za = max(a, z - 200)
    panel(fig.add_axes([.04, .04, .95, .43]), za, 12, f"右端の拡大: 直近の{TF}足 {z - za}本(番号は上の段と同じ)")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    lines = [(f"{name}  手順AE: v6の○の数={m.k23_n_ok_v6}(v5={m.k23_n_ok_v5} / 今={m.k23_n_ok_now})   K23の今の答え={m.K23}   {r.id} {r.side} {r.time_jst[:16]}(日本時間)   線 {px:.3f}({TF}足で数える)   場面の記録。入る所ではない", RED, 17),
             (f"v6: 止め={m.k23_stops_v6}回  抜け={m.k23_breaks_v6}回     (参考 v5: 止め={m.k23_stops_v5}回  抜け={m.k23_breaks_v5}回)     取った組: {m.group}", BLK, 16),
             (f"v6の4条件: 1 上の足で引ける={m.k23_c1}   2 止め3回以上={m.k23_c2_v6}   3 キリ番20pips以内={m.k23_c3}   4 抜け3回未満={m.k23_c4_v6}", BLK, 14),
             ("v6=抜けは2時間まとめ・最初の止めから・短い通り抜け(触れた足から1時間の中に反対側の終値)・止めは6時間まとめ。全部 AI の仮の決め方。右の一覧の「K23 v2」は前からある別の数え方", BLK, 12)]
    SL.stack([SL.banner(lines, work), top, SL.Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(AT.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str, keep_default_na=False); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
        for m in K.itertuples():
            if m.name in sys.argv[3:]: draw(d, m, work, m.name)
