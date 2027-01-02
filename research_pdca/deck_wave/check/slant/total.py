"""足し合わせた回数(study の一覧。中身は rebuild.py で一致)。同じ場面は1回。使い方: python total.py studyの出力 作業フォルダ"""
from mk import *
G = Path(sys.argv[1]); DAYS, WEEKS = 873, 177
def ok(d): return d[(d.pull_over == 0) & (d.news == 0) & (d.fall == 0) & (d.band == 0) & (d.rr_top >= 2)]
def base(l, m): d = pd.read_pickle(G / f"c3/USDJPY_{l}_base.pkl"); return ok(d[d.method.isin(m)]).assign(src="base", opp_ret=lambda x: x.opp)
def sl(l, r): d = pd.read_pickle(G / f"slant/USDJPY_{l}_ltf.pkl"); return ok(d[(d.period == 60) & (d.reading == r) & (d.group == "A")]).assign(src="slant")
def tri(l): d = pd.read_pickle(G / f"tri/USDJPY_{l}_base.pkl"); return ok(d[(d.group == "A") & (d.first_plain == 1)]).assign(src="tri", opp_ret=lambda x: x.opp)
def wk(t): t = pd.to_datetime(t) + pd.Timedelta("7h"); d = t.dt.floor("D"); return d - pd.to_timedelta(d.dt.weekday, unit="D")
def linked(d):
    """底が同じ(押しの底か、戻りの底)入りをつないで1つの場面にする。"""
    par = {}
    def f(x):
        par.setdefault(x, x)
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for s, a, b in zip(d.side, d.opp, d.opp_ret): par[f((s, a))] = f((s, b))
    return len({f((s, a)) for s, a in zip(d.side, d.opp)})
def line(name, parts, big):
    d = pd.concat(parts, ignore_index=True)[["side", "time", "opp", "opp_ret", "top_time", "src"]].sort_values(["time"], kind="stable"); u = d.drop_duplicates(["side", "time"]); f = u.drop_duplicates(["side", "top_time"]); n = WEEKS if big else DAYS; o = linked(u)
    print(f"{name:46s} 入り {len(u):5d} 場面 {len(u.drop_duplicates(['side','opp'])):5d} つないだ場面 {o:5d} = {o / n:.2f}/{'週' if big else '日'} | 押しごとの最初 {len(f):5d} = {len(f) / n:.2f} | 無い週 {WEEKS - wk(u.time).nunique():3d}/{WEEKS} (最初だけでも {WEEKS - wk(f.time).nunique()})")
B2, B3 = ("reversal", "line_htf"), ("reversal", "line_htf", "cont_pull")
print("所有者の目標: 大は週1回(M202)、小は1日数回(M200)")
for lads, nm, big in ((("H4-M15",), "大 4h>15m だけ", 1), (("H4-M15", "H1-M15"), "大 2組", 1), (("H1-M5", "M15-M5"), "小 5分で入る2組", 0), (("H1-M5", "M15-M5", "M15-M1"), "小 1分も入れて3組", 0)):
    for m, mn in ((B2, "旗なし"), (B3, "旗あり")):
        b = [base(l, m) for l in lads]; line(f"{nm} [{mn}] 元だけ", b, big)
        for r in ("first", "first_k28"): line(f"{nm} [{mn}] 元+slant({r})", b + [sl(l, r) for l in lads], big); line(f"{nm} [{mn}] 元+slant({r})+tri(first)", b + [sl(l, r) for l in lads] + [tri(l) for l in lads], big)
