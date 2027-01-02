"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC 5回目の絵。入る所の絵ではない。売買の線は無い。
python -B step_bc5_pics.py key | blind BC5_xx ... | draw BC5_xx ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


T5 = _load("v7stepbc5pt", HERE / "code/step_bc5_table.py")
P4 = _load("v7stepbc5p4", HERE / "code/step_bc4_pics.py")
P3, T4, N, B, AF, np, pd, I, TAB, plt = P4.P3, T5.T4, T5.N, T5.B, T5.AF, T5.np, T5.pd, T5.I, T5.TAB, P4.plt
KEY = TAB / "step_bc5_key.csv"
BLIND = T5.WORK / "blind"


def table_all():
    return pd.concat([AF.read_tab(TAB / f"step_bc5_{n}.csv.gz").assign(source=n) for n in B.NAMES], ignore_index=True)


def make_key():
    X = table_all(); ix = X.set_index("id"); out = []
    for m in AF.read_tab(TAB / "step_bc4_key.csv").itertuples():
        r = ix.loc[m.id]; was, now = str(r[f"bc4_{m.line}_n_20_k05"]) == "4", str(r[f"bc5_{m.line}_n_1_k05"]) == "4"
        if was != now: out.append(dict(line=m.line, want=f"{m.name} と同じ場面(答えが変わった)", source=m.source, id=m.id, time_utc=m.time_utc, side=m.side))
    changed = len(out)
    seen = pd.concat([AF.read_tab(TAB / f"step_bc{x}_key.csv") for x in ("", "2", "3", "4")])
    times = [np.datetime64(t, "ns") for t in seen.time_utc]; rng = np.random.default_rng(20270106)
    num = lambda c: pd.to_numeric(X[c], errors="coerce")
    for want in ("○", "×"):
        for k in ("c4h", "a", "b", "c1h", "cyen", "d"):
            new = num(f"bc5_{k}_n_1_k05")
            pools = [(want, new == 4)] if want == "○" else [("前は○で×", (new < 4) & (num(f"bc3_{k}_n_all_k05") == 4)), ("×", new < 4)]
            got = False
            for label, mask in pools + [(f"{want}(c4h が無いので a)", num("bc5_a_n_1_k05") == 4 if want == "○" else num("bc5_a_n_1_k05") < 4)]:
                line = "a" if "無いので" in label else k; Q = X[mask]
                for i in rng.permutation(len(Q)):
                    r = Q.iloc[int(i)]; t = np.datetime64(r.time_utc, "ns")
                    if any(abs(t - u) < np.timedelta64(24, "h") for u in times): continue
                    times.append(t); out.append(dict(line=line, want=label, source=r.source, id=r.id, time_utc=r.time_utc, side=r.side)); got = True; break
                if got: break
    K = pd.DataFrame(out); K.insert(0, "name", [f"BC5_{i:02d}" for i in range(1, len(K) + 1)])
    K["blind"] = [f"S{i:02d}" for i in np.random.default_rng(12).permutation(len(K)) + 1]
    K.to_csv(KEY, index=False); print("変わった", changed, "全部", len(K)); print(K[["name", "line", "want"]].to_string(index=False))


def context(d, m):
    T, tf, px, lt, nm, q, a, to, ball, num = P3.context(d, m); sg = 1 if m.side == "買い" else -1
    A, V = B.rows_of(m.source); r = next(A[A.id == m.id].itertuples()); v = next(V[V.id == m.id].itertuples())
    L = N.lines2(d, T, sg, r, v); stf = L["a"][0] if "a" in L else tf
    return T, tf, px, lt, a, to, ball, num, stf, T5.count5(d, T, tf, px, lt, sg, stf)[1]


def draw(d, m):
    T, tf, px, lt, a, to, ball, num, stf, info = context(d, m); k = m.line; _, h, l, c = d.arr[tf]
    row = table_all().set_index("id").loc[m.id]
    groups, drop = info[("1", "k05")]
    assert len(groups) == int(row[f"bc5_{k}_stops_both1_k05"]), m.name

    def marks(ax, s, e):
        for cls, tag in [(g, n + 1) for n, g in enumerate(groups)] + [([c_], 0) for c_ in drop]:
            for j, x in enumerate(cls):
                got = [(i, sd) for i, sd in x["touches"] if s <= i < e]
                if not got: continue
                i, sd = max(got, key=lambda p: abs((l[p[0]] if p[1] > 0 else h[p[0]]) - px)); y = float(l[i] if sd > 0 else h[i])
                col = "#1546d0" if tag else "#c06000"; text = "一瞬のひげ(除く)" if not tag else (f"止{tag}" if j == 0 else f"止{tag}と同じ")
                ax.plot(i - s, y, "o", ms=15 if tag and j == 0 else 10, mfc="none", mec=col, mew=2.2 if tag and j == 0 else 1.4, zorder=7)
                ax.annotate(text, (i - s, y), textcoords="offset points", xytext=(0, (-20 - 11 * (j % 2)) if sd > 0 else (13 + 11 * (j % 2))), ha="center", fontsize=11, color=col, zorder=8)
        for i in sorted(num):
            if s <= i < e:
                ax.plot(i - s, float(c[i]), "x", ms=8, mew=1.6, color="#a000a0", zorder=6)

    fig = plt.figure(figsize=(20, 14))
    P3.halves(fig, d, tf, px, a, to, .87, .43, marks)
    ans = lambda v: "4つ全部○" if v == "4" else f"{v}/4 ×"
    fig.text(.02, .975, f"{m.name}  実験・観測専用・入ってよいではない   手順BC 5回目  {m.source} {m.id} {m.side} {P3.jst(T)}(日本時間 {str(T + P3.JST)[:4]}年)  線: {P3.SHORT[k]} {px:.3f} {I.TFJ[tf]}足", fontsize=15, color="#b00")
    fig.text(.02, .950, f"k=0.5  3回目: 止め{row[f'bc2_{k}_stops_k05']}回 {ans(row[f'bc3_{k}_n_all_k05'])}   4回目(×2.0): {row[f'bc4_{k}_stops_both20_k05']}回 {ans(row[f'bc4_{k}_n_20_k05'])}", fontsize=15)
    fig.text(.02, .927, f"5回目: 一瞬のひげ ×1.0 を除いてまとめる {row[f'bc5_{k}_stops_both1_k05']}回 {ans(row[f'bc5_{k}_n_1_k05'])}   ×0.5 の案 {row[f'bc5_{k}_stops_both05_k05']}回 {ans(row[f'bc5_{k}_n_05_k05'])}   抜け{ball}回", fontsize=15)
    fig.text(.02, .905, f"丸は ×1.0 の数え方。まとめる離れ={I.TFJ[stf]}足の ATR×2.0。紫×=抜け。数字は AI の仮", fontsize=13)
    p = P3.OUT / f"{m.name}.png"; P3.save(fig, p)
    print(m.name, k, tf, "both1", row[f"bc5_{k}_stops_both1_k05"], "抜け", ball, p.stat().st_size)


def blind(d, m):
    T, tf, px, lt, a, to, *_, stf, info = context(d, m)
    fig = plt.figure(figsize=(20, 13))
    fig.text(.02, .975, f"{m.blind}  実験・観測専用・入ってよいではない  答え無し  {I.TFJ[tf]}足 {to - a}本  線 {px:.3f}  (目安 ATR 線の足 {100 * T4.atr_at(d, tf, T):.0f}pips・場面の足 {100 * T4.atr_at(d, stf, T):.0f}pips)", fontsize=15, color="#b00")
    P3.halves(fig, d, tf, px, a, to, .96, .475)
    BLIND.mkdir(parents=True, exist_ok=True); P3.save(fig, BLIND / f"{m.blind}.png")


if __name__ == "__main__":
    if sys.argv[1] == "key": make_key()
    else:
        d = B.load(); K = AF.read_tab(KEY)
        for m in K.sort_values("blind").itertuples():
            if m.name not in sys.argv[2:] and m.blind not in sys.argv[2:]: continue
            (blind if sys.argv[1] == "blind" else draw)(d, m)
