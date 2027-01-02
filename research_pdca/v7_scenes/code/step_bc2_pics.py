"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC 2回目の絵。1枚に1本の線。前の数と新しい数を両方書く。入る所の絵ではない。売買の線は無い。
python -B step_bc2_pics.py key | draw BC2_01 ... / table"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N = _load("v7stepbc2pt", HERE / "code/step_bc2_table.py")
VP = _load("v7stepbc2vp", HERE / "code/step_av_pics.py")
P1 = _load("v7stepbc2p1", HERE / "code/step_bc_pics.py")
B, AF, AV, read, np, pd, I, TAB, plt = N.B, N.AF, N.AV, N.read, N.np, N.pd, N.I, N.TAB, VP.plt
OUT = P1.OUT
KEY = TAB / "step_bc2_key.csv"
jst, candles, SHORT, JST = P1.jst, P1.candles, P1.SHORT, P1.JST
REASON = {"通": "通", "浅前": "浅", "浅後": "浅", "途中": "途"}


def table_all():
    return pd.concat([AF.read_tab(TAB / f"step_bc2_{n}.csv.gz").assign(source=n) for n in B.NAMES], ignore_index=True)


def make_key():
    X = table_all(); old = AF.read_tab(TAB / "step_bc_key.csv")
    times = [np.datetime64(t, "ns") for t in old.time_utc]; out = []
    for i, m in enumerate(old.itertuples(), 1):
        out.append(dict(name=f"BC2_{i:02d}", line=m.line, want="前と同じ場面", source=m.source, id=m.id, time_utc=m.time_utc, side=m.side))
    rng = np.random.default_rng(20270102)
    for k, ok in P1.WANT:
        n = pd.to_numeric(X[f"bc2_{k}_n_k05"], errors="coerce"); Q = X[(n == 4) if ok else (n < 4)]
        for i in rng.permutation(len(Q)):
            r = Q.iloc[int(i)]; t = np.datetime64(r.time_utc, "ns")
            if any(abs(t - u) < np.timedelta64(24, "h") for u in times): continue
            times.append(t); out.append(dict(name=f"BC2_{len(out) + 1:02d}", line=k, want="○" if ok else "×", source=r.source, id=r.id, time_utc=r.time_utc, side=r.side)); break
        print(k, ok, "行", len(Q))
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out).to_string(index=False))


def old_name(k):
    return {"d": "dnow"}.get(k, k)


def draw(d, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); sg = 1 if m.side == "買い" else -1; k = m.line
    A, V = B.rows_of(m.source); r = next(A[A.id == m.id].itertuples()); v = next(V[V.id == m.id].itertuples())
    X = AF.read_tab(TAB / f"step_bc2_{m.source}.csv.gz"); row = X[X.id == m.id].iloc[0]
    tf, px, lt, nm = N.lines2(d, T, sg, r, v)[k]; q = N.measure(d, T, tf, px, sg, lt)
    C, cls = q["C"], q["clusters"]; a, n, to = C["a"], C["n"], C["to"]; _, h, l, c = d.arr[tf]; TF = I.TFJ[tf]; now = AV.now_price(d, T)
    yen = float(np.round(px)); gap = 100 * abs(px - yen)
    o = old_name(k); new = {key: [row[f"bc2_{k}_{x}"] for x in ("c1", f"c2_{key}", "c3", "c4")] for key in ("k05", "k10")}
    s5, s10, br = int(row[f"bc2_{k}_stops_k05"]), int(row[f"bc2_{k}_stops_k10"]), int(row[f"bc2_{k}_breaks"])
    assert (sum(x["why"]["k05"] == "" for x in cls), sum(x["why"]["k10"] == "" for x in cls), q["breaks"]) == (s5, s10, br), m.name
    fig = plt.figure(figsize=(20, 22))

    def panel(ax, start, title):
        lo, hi = candles(ax, d, tf, start, n); lo, hi = min(lo, px), max(hi, px); pad = .13 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
        ax.axhspan(px - read.Z, px + read.Z, color="#888", alpha=.22); ax.axhline(px, color="black", ls="--", lw=1.4)
        ax.text(0, px, f"{SHORT[k]} {px:.3f}", fontsize=13, va="bottom", bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="black", lw=.8), zorder=9)
        if lo - pad < yen < hi + pad:
            ax.axhline(yen, color="#00803c", ls=":", lw=2)
            ax.text((n - start) * .45, yen, f"キリ番 {yen:.0f}円 離れ {gap:.1f}pips", color="#00803c", fontsize=12, va="top", zorder=9, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="#00803c", lw=.8))
        if lt is not None and to >= start:
            ax.axvline(to - start - .5, color="#c00", ls=":", lw=1.4); ax.text(to - start - .5, hi + pad * .6, "抜けた足(ここから右の触れは数えない)", color="#c00", fontsize=12, ha="right")
        no = 0
        for j, x in enumerate(cls):
            w5, w10 = x["why"]["k05"], x["why"]["k10"]
            if w5 == "": no += 1
            if x["last"] < start: continue
            i, s = max(((i, s) for i, s in x["touches"] if i >= start), key=lambda p: abs((l[p[0]] if p[1] > 0 else h[p[0]]) - px))
            y = float(l[i] if s > 0 else h[i])
            if w5 == "" and w10 == "": col, text, ms = "#1546d0", f"止{no}", 16
            elif w5 == "": col, text, ms = "#1546d0", f"止{no}(1.0は{REASON[w10]})", 14
            else: col, text, ms = "#999", REASON[w5], 11
            ax.plot(i - start, y, "o", ms=ms, mfc="none", mec=col, mew=2.2 if w5 == "" else 1.4, zorder=7)
            ax.annotate(text, (i - start, y), textcoords="offset points", xytext=(0, (-19 - 12 * (j % 3)) if s > 0 else (12 + 12 * (j % 3))), ha="center", fontsize=12 if w5 == "" else 10, color=col, zorder=8)
        for j, i in enumerate(sorted(q["flip_no"])):
            if i < start: continue
            up = c[i] > px
            ax.plot(i - start, float(c[i]), "x", ms=9, mew=2, color="#a000a0", zorder=7)
            ax.annotate(f"抜{q['flip_no'][i]}", (i - start, float(c[i])), textcoords="offset points", xytext=(0, (9 + 10 * (j % 3)) if up else (-17 - 10 * (j % 3))), ha="center", fontsize=10, color="#a000a0", zorder=8)
        ax.plot(n - 1 - start, now, "o", ms=7, color="black", zorder=9); ax.annotate(f"今 {now:.3f}", (n - 1 - start, now), textcoords="offset points", xytext=(9, 0), va="center", fontsize=11)
        ax.set_title(title, loc="left", fontsize=13)

    panel(fig.add_axes([.04, .645, .94, .25]), a, f"数える範囲の全部: {TF}足 {n - a}本(日本時間)。青丸=数えた止め 灰丸=数えない(通=来た側と違う側へ行った/浅=線から ATR×k 離れていない/途=まだ離れ終わっていない) 紫×=抜け")
    first = min([x["first"] for x in cls] + [n - 60]); z = max(a, n - max(60, min(200, n - first + 10)))
    panel(fig.add_axes([.04, .345, .94, .255]), z, f"右の方を大きく: {TF}足 直近{n - z}本。丸は固まりの中で一番先まで行った足に1つ")
    utf, w, last = ("D", 5, 800) if tf == "H4" else ("H4", 2, 600)
    ax = fig.add_axes([.04, .035, .94, .255]); un = d.n_at(utf, T); ua = max(0, un - last); o_, h_, l_, c_ = (y[ua:un] for y in d.arr[utf])
    UP, UPW = read.upper_swings(d, T, tf); PV = read.upper.pivots_k(pd.DataFrame(dict(o=o_, h=h_, l=l_, c=c_)), w)
    show = max(ua, un - (260 if utf == "H4" else 300)); near = [(p, ua + i) for p, i in PV if abs(p - px) <= UPW + 1e-9]
    if near: show = max(ua, min(show, max(i for _, i in near) - 20))
    lo, hi = candles(ax, d, utf, show, un); lo, hi = min(lo, px), max(hi, px); pad = .08 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
    ax.axhspan(px - UPW, px + UPW, color="#f0b400", alpha=.3); ax.axhline(px, color="black", ls="--", lw=1.2)
    for p, i in PV:
        if ua + i - show < 0: continue
        hit = abs(p - px) <= UPW + 1e-9; ax.plot(ua + i - show, p, "D" if hit else ".", ms=10 if hit else 6, mfc="#f0b400" if hit else "#555", mec="black" if hit else "#555", zorder=7)
    ax.set_title(f"条件1 上の足で引けるか: {I.TFJ[utf]}足の山谷(黒点)。黄色の帯=線±{100 * UPW:.1f}pips に山谷があれば○ → {len(near)}個", loc="left", fontsize=13)

    def ans(f): return "4つ全部 ○" if f == ["○"] * 4 else f"{f.count('○')}/4 ×"
    old = [row[f"bc_{o}_c{i}"] for i in (1, 2, 3, 4)]
    fig.text(.02, .983, f"{m.name}  実験・観測専用・入ってよいではない   手順BC 2回目  {m.source} {m.id} {m.side} {jst(T)}(日本時間 {str(T + JST)[:4]}年)   線: {SHORT[k]} {px:.3f} {TF}足", fontsize=15, color="#b00")
    fig.text(.02, .963, f"前(1回目{'の今まで数える形' if k == 'd' else ''}): {ans(old)}   止め{row[f'bc_{o}_stops']}回 抜け{row[f'bc_{o}_breaks']}回", fontsize=16, color="#555")
    fig.text(.02, .944, f"新 k=0.5: {ans(new['k05'])}  止め{s5}回        新 k=1.0: {ans(new['k10'])}  止め{s10}回        抜け{br}回   1 上の足={new['k05'][0]}  3 キリ番={new['k05'][2]}({gap:.1f}pips)  4 抜け3回未満={new['k05'][3]}", fontsize=16)
    fig.text(.02, .926, f"線の中身: {nm}。数え方と数字(k・6時間・2時間・20pips)は AI の仮。" + ("抜けていない線・役割の線は今の時刻まで数える。" if lt is None else "場面の線は抜けた足の前まで。"), fontsize=13)
    OUT.mkdir(parents=True, exist_ok=True); tmp = N.WORK / f"{m.name}.png"; fig.savefig(tmp, dpi=75); plt.close(fig)
    p = OUT / f"{m.name}.png"; Image.open(tmp).convert("RGB").quantize(64).save(p, optimize=True)
    print(m.name, m.id, k, tf, px, "k05", new["k05"], s5, "k10", new["k10"], s10, "抜け", br, p.stat().st_size)


def before_after():
    K = AF.read_tab(KEY).iloc[:12]; X = table_all().set_index("id")
    for i, m in enumerate(K.itertuples(), 1):
        k, r = m.line, X.loc[m.id]; o = k
        print(f"BC{i:02d} {k}: 止め {r[f'bc_{o}_stops']} → {r[f'bc2_{k}_stops_k05']}/{r[f'bc2_{k}_stops_k10']}  抜け {r[f'bc_{o}_breaks']} → {r[f'bc2_{k}_breaks']}  ○の数 {r[f'bc_{o}_n']} → {r[f'bc2_{k}_n_k05']}/{r[f'bc2_{k}_n_k10']}  途中 {r[f'bc2_{k}_mid_k05'] or '-'}/{r[f'bc2_{k}_mid_k10'] or '-'}" + (f"  (役割の今まで形の前: 止め{r['bc_dnow_stops']} 抜け{r['bc_dnow_breaks']} ○{r['bc_dnow_n']})" if k == "d" else ""))


if __name__ == "__main__":
    if sys.argv[1] == "key": make_key()
    elif sys.argv[1] == "table": before_after()
    else:
        d = B.load(); K = AF.read_tab(KEY)
        for m in K.itertuples():
            if m.name in sys.argv[2:]: draw(d, m)
