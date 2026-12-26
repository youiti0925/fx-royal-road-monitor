"""3つの手法を合わせた別々の機会(ドル円、回数だけ)。"""
import sys
sys.dont_write_bytecode = True
import pandas as pd
import m5 as M

R = M.C.ROOT / "research_pdca/triple2_draft"
sc = pd.read_csv(M.OUT / "scenes.csv", encoding="utf-8-sig")


def csv(path, src):
    d = pd.read_csv(path, encoding="utf-8-sig", usecols=["side", "time"])
    t = pd.to_datetime(d.time)
    assert t.min() >= pd.Timestamp("2022-01-01") and t.max() < pd.Timestamp("2025-07-01")
    return [(1 if s == "long" else -1, x, src) for s, x in zip(d.side, t)]


big = csv(R / "round43/entries_sell_as_buy.csv", "big")
small = csv(R / "round46/pool_after.csv", "small")
msa = lambda *names: [(1 if r.side == "long" else -1, pd.Timestamp(r.time), "msa") for r in sc[sc.version.isin(names)].itertuples()]
out = []
for name, m in (("MSAなし", []), ("MSA 残した版31", msa("残した版31")), ("MSA 直した版", msa("直した版")),
                ("MSA 直した版+戻り", msa("直した版", "戻り")), ("MSA AIの絞りなし", msa("AI絞りなし"))):
    for h in (4, 1):
        g = M.opps(big + small + m, h)
        cnt = lambda f: sum(f(x[3]) for x in g)
        weeks = pd.Series([x[1].to_period("W") for x in g]).value_counts()
        allw = pd.period_range("2022-01-03", "2025-06-29", freq="W")
        out.append(dict(msa_version=name, gap_hours=h, big_rows=len(big), small_rows=len(small), msa_rows=len(m), combined=len(g),
                        per_week=round(len(g) / M.WEEKS, 2), per_month=round(len(g) / M.NMON, 2),
                        weeks_zero=int(sum(w not in weeks.index for w in allw)), weeks=len(allw),
                        with_big=cnt(lambda s: "big" in s), with_small=cnt(lambda s: "small" in s), with_msa=cnt(lambda s: "msa" in s),
                        only_msa=cnt(lambda s: s == {"msa"}), msa_and_other=cnt(lambda s: "msa" in s and len(s) > 1),
                        big_and_small=cnt(lambda s: {"big", "small"} <= s), buy=sum(x[0] == 1 for x in g), sell=sum(x[0] == -1 for x in g)))
t = pd.DataFrame(out)
t.to_csv(M.OUT / "overlap.csv", index=False, encoding="utf-8-sig")
print(t.to_string(index=False))
for src, x in (("big", big), ("small", small)):
    print(src, len(x), "4h", len(M.opps(x, 4)), "1h", len(M.opps(x, 1)))
