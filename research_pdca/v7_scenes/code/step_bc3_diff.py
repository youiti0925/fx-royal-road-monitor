"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC 3回目: 点検役の数え(check_step_bc2_by_designer.py の mine)と係の数え(bc2)の違いを分ける。勝ち負けは無い。
点検役の関数とH1の作り方は、そのファイルから読んでそのまま使う。リポジトリの根で python -B research_pdca/v7_scenes/code/step_bc3_diff.py"""
import ast
import glob
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N = _load("v7stepbc3dn", HERE / "code/step_bc2_table.py")
B, AF, AT, read, np, pd, TAB = N.B, N.AF, N.AT, N.read, N.np, N.pd, N.TAB
src = (HERE / "code/check_step_bc2_by_designer.py").read_text(); tree = ast.parse(src)
want = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == "mine") or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", getattr(getattr(n.targets[0], "value", None), "id", "")) in ("m", "c", "g", "H")) or isinstance(n, ast.Expr) and "m.drop_dup" in ast.unparse(n)]
G = dict(pd=pd, np=np, glob=glob)
exec(compile(ast.Module(body=want, type_ignores=[]), "designer", "exec"), G)
H, mine = G["H"], G["mine"]
d = B.load()
he = H.index.tz_localize(None).values + np.timedelta64(1, "h")


def count(T, px, o):
    """o: cand=v5(係の止まった触れ)/all(帯に重なる足)、atr=d/sma、back=窓の前も見る、cut=反対側へ抜けた所で幅を切る。-> 止めの数"""
    C = AT.count(d, T, "H1", px, 1, T + B.FIVE); a, n = C["a"], C["n"]; _, h, l, c = d.arr["H1"]
    if o["full"]: a = max(0, n - read.LEVEL_LOOK["H1"])
    base = max(0, a - (read.LEVEL_LOOK["H1"] if o["back"] else 0))
    if o["atr"] == "sma":
        j = np.searchsorted(he, d.end["H1"][:n]); atr_at = lambda i: float(H.atr.values[j[i]])
    else:
        atr_at = lambda i: float(d.X["atr"]["H1"][max(0, i - d.off.get("H1", 0))])
    if o["cand"] == "v5": hit = [i for i, _ in C["touches"] if i < C["to"]]
    else: hit = [int(i) for i in np.flatnonzero((h[a:n] >= px - .03) & (l[a:n] <= px + .03)) + a]
    groups = []
    for i in hit:
        if groups and i - groups[-1][0] <= 6: groups[-1][1] = i
        else: groups.append([i, i])
    x = c[base:n] - px; side = np.where(x > .03, 1, np.where(x < -.03, -1, 0)); dist = np.abs(x); st = 0

    def reach(s, dd):
        nz = np.flatnonzero(s)
        if not len(nz): return 0, 0.0
        y = s[nz[0]]; opp = np.flatnonzero(s == -y); end = opp[0] if (o["cut"] and len(opp)) else len(s)
        return int(y), float(dd[:end][s[:end] == y].max())
    for g, (f, last) in enumerate(groups):
        lo = groups[g - 1][1] + 1 if g else base; hi = groups[g + 1][0] if g + 1 < len(groups) else n
        p, dp = reach(side[lo - base:f - base][::-1], dist[lo - base:f - base][::-1]); q, dq = reach(side[last + 1 - base:hi - base], dist[last + 1 - base:hi - base])
        need = .5 * atr_at(f) - 1e-9
        st += bool(p and p == q and dp >= need and dq >= need)
    return st


X = pd.concat([AF.read_tab(TAB / f"step_bc3_{s}.csv.gz") for s in ("halfyear", "2y_extra")], ignore_index=True)
x = X[X.bc2_cyen_c1 != ""].copy()
for col in ("bc2_cyen_stops_k05", "bc2_cyen_breaks", "bc3_cyen_breaks_all", "bc2_cyen_n_k05"): x[col] = x[col].astype(int)
x = x.sample(600, random_state=11)
times = [np.datetime64(t, "ns") for t in x.time_utc]; px = x.bc_cyen_px.astype(float).values
R = np.array([mine(pd.Timestamp(t, tz="UTC"), p, .03) for t, p in zip(x.time_utc, px)])
theirs = dict(cand="all", atr="sma", back=False, cut=False, full=True); ours = dict(cand="v5", atr="d", back=True, cut=True, full=False)
steps = [("点検役の数え方", theirs)]
cur = dict(theirs)
for label, key in (("数え始め(期間の初めは係の窓が240本より短い)を係に", "full"), ("ATR の作り方を係に", "atr"), ("数え始め(窓の前の足も見る)を係に", "back"), ("反対側へ抜けた後の幅を数えないを係に", "cut"), ("止めの候補(v5: ATR×1.0 を6本で離れた触れだけ)を係に", "cand")):
    cur = dict(cur, **{key: ours[key]}); steps.append((label, dict(cur)))
V = {label: np.array([count(t, p, o) for t, p in zip(times, px)]) for label, o in steps}
ST = x.bc2_cyen_stops_k05.values
assert (V[steps[-1][0]] == ST).all(), int((V[steps[-1][0]] != ST).sum())
off = d.off["H1"]; nn = np.array([d.n_at("H1", t) for t in times]); print("600行のうち窓が240本より短い行", int((nn - off < 240).sum()), "全9585行では", int(sum(d.n_at("H1", np.datetime64(t, "ns")) - off < 240 for t in X.time_utc)))
print("点検役の関数を同じ作りで写した物と、元の関数の違う行", int((V["点検役の数え方"] != R[:, 0]).sum()))
rows = []; prev = R[:, 0]
for label, _ in steps:
    v = V[label]; rows.append(dict(step=label, count_changed_from_prev=int((v != prev).sum()), ge3_changed_from_prev=int(((v >= 3) != (prev >= 3)).sum()), count_differs_from_ours=int((v != ST).sum()), ge3_differs_from_ours=int(((v >= 3) != (ST >= 3)).sum()), rows_ge3=int((v >= 3).sum()))); prev = v
for label, key in (("これ1つだけ係に: 短い窓", "full"), ("これ1つだけ係に: ATR", "atr"), ("これ1つだけ係に: 数え始め", "back"), ("これ1つだけ係に: 抜けた後の幅", "cut"), ("これ1つだけ係に: 候補", "cand")):
    v = np.array([count(t, p, dict(theirs, **{key: ours[key]})) for t, p in zip(times, px)])
    rows.append(dict(step=label, count_changed_from_prev=int((v != R[:, 0]).sum()), ge3_changed_from_prev=int(((v >= 3) != (R[:, 0] >= 3)).sum()), count_differs_from_ours=int((v != ST).sum()), ge3_differs_from_ours=int(((v >= 3) != (ST >= 3)).sum()), rows_ge3=int((v >= 3).sum())))
al = x.bc3_cyen_breaks_all.values; since = x.bc2_cyen_breaks.values
rows.append(dict(step="抜け: 点検役の全部 と 係の breaks_all", count_differs_from_ours=int((R[:, 1] != al).sum()), ge3_differs_from_ours=int(((R[:, 1] >= 3) != (al >= 3)).sum())))
rows.append(dict(step="抜け: 点検役の全部 と 係の breaks_since(数え始めの違い)", count_differs_from_ours=int((R[:, 1] != since).sum()), ge3_differs_from_ours=int(((R[:, 1] >= 3) != (since >= 3)).sum())))
atr = np.array([float(d.X["atr"]["H1"][d.n_at("H1", t) - 1 - d.off["H1"]]) for t in times]); sm = np.array([float(H.atr.values[np.searchsorted(he, d.end["H1"][d.n_at("H1", t) - 1])]) for t in times])
print("ATR 点検役÷係 まん中", round(float(np.median(sm / atr)), 3), "10%", round(float(np.quantile(sm / atr, .1)), 3), "90%", round(float(np.quantile(sm / atr, .9)), 3), "線の帯 点検役 0.03 / 係", read.Z)
R_ = pd.DataFrame(rows); R_.to_csv(TAB / "step_bc3_diff.csv", index=False); print(R_.to_string(index=False))
