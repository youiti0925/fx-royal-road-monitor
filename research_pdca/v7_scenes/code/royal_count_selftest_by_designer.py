"""実験。観測専用。royal_count.py の試験。本物の値動き・本物の表・本物の結果は読まない(作り物の SYN の id だけ)。
最初に、本物の門ではこの調査が止まる事を確かめる。その後の試験だけ、門を「作り物しか数えない」印付きの物に置き換える。"""
import importlib.util
import sys
import tempfile
import types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import study_gate as real
try: real.require(HERE.parent / "oudo1"); STOPPED = False      # 数える前の書類の置き場。所有者の OK が出た後は、ここは止まらない(下の papers の試しは続く)
except SystemExit: STOPPED = True
import numpy as np, pandas as pd


def load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


S = load("rcS", "step_ec_synth.py"); BN = load("rcBN", "step_bn_events.py"); C = S.C
fake = types.ModuleType("study_gate"); fake.require = lambda *_: None; fake.SYNTHETIC_ONLY = True; sys.modules["study_gate"] = fake
R = load("rc", "royal_count.py"); E2 = load("rcE2", "step_ed_engine.py"); REP = load("rcREP", "step_ed_report.py")


def stops(fn, word):
    try: fn()
    except (SystemExit, ValueError) as e: assert word in str(e), (word, str(e)[:200]); return 1
    raise AssertionError("止まらなかった: " + word)


def world(seed, n):
    df = C.synthetic(seed); S.use(S.V1); G, b0, _ = C.both(df); q = np.random.RandomState(seed); rows, hold = [], []
    m = dict(t=G.t, bl=G.p["BidLow"], bh=G.p["BidHigh"], ah=G.p["AskHigh"], al=G.p["AskLow"]); k = np.sort(q.choice(np.arange(3000, len(G.t) - 3000), n, replace=False)); k[1::9] = k[::9][:len(k[1::9])]   # 同じ分に 2 つ
    for a, k0 in enumerate(k):
        s = int(q.choice([1, -1])); px = float(G.side(s)[3][k0]); w = q.uniform(.04, .2); tri = q.rand() < .25; i = f"SYN{a:04d}" + ("_cf" if tri else "")
        rows.append({"id": i, "形": "c_cf" if tri else "e2", "向き": "買い" if s > 0 else "売り", "入る時刻_utc": str(G.t[k0])[:16], "入る値段": f"{px:.3f}", "損切り": f"{px - s * w:.3f}", "利確": f"{px + s * w * q.uniform(2.05, 3):.3f}", "brk": str(G.t[k0 - 5])[:16], "tf": str(q.choice(["H1", "M15", "M5"]))})
    M = pd.DataFrame(rows)

    def group(z):
        U = pd.DataFrame(dict(id=z.id, side=z["向き"], t=z["入る時刻_utc"], brk_t=z.brk, tf_rank=z.tf.map(BN.TFRANK), line_key=z.id, e2_px=z["入る値段"], stop=z["損切り"], tp=z["利確"], e2_t="", src="行", e2_status="入る")).reset_index(drop=True)
        return dict(zip(U.id, np.where(BN.holding(m, U).held_same_side == "×", "主", "重ね")))
    g, t3 = group(M), group(M[M["形"] == "c_cf"]); M["組_合わせ"] = M.id.map(g); M["組_三角だけ"] = [t3.get(i, "") for i in M.id]
    T = pd.DataFrame({"id": M.id, **{f"K{c:02d}": q.choice(["○", "×", "まだ"], n, p=[.45, .45, .1]) for c in (1, 3, 5, 6, 8, 59)}})
    mk = pd.DataFrame({"id": M.id, "形": M["形"], "根拠の数": "0", **{c: "" for c in REP.MARKS}}); order = {i: (BN.TFRANK[a], b) for i, a, b in zip(M.id, M.tf, M.brk)}
    REP.START, REP.MID = pd.Timestamp("2022-02-11"), pd.Timestamp("2023-02-01")
    small = lambda *a, **k: REP.report(*a, boot=200, draws=5, **k)
    return G, E2.Bars(df), M, T, mk, order, small


def fresh():
    """手で作った 1 分足:谷 100.00 の後に 99.90 まで下げて戻り、100.10 で買う。谷の外(99.99)の損切りは止まり、99.89 なら通る。入る足の後の 99.50 は見ない。売りは上下を逆にした物。"""
    t = pd.date_range("2022-03-01 00:00", periods=60, freq="min"); lo = np.full(60, 100.20); lo[10], lo[30], lo[50] = 100.00, 99.90, 99.50; n = 0
    up = pd.DataFrame(dict(t=t, BidLow=lo, BidHigh=lo + .05, AskHigh=lo + .06)); dn = pd.DataFrame(dict(t=t, BidHigh=200 - lo, BidLow=200 - lo - .05, AskHigh=200 - lo + .01))
    row = lambda side, px, st, at="00:43": pd.DataFrame([{"id": "SYN", "向き": side, "入る時刻_utc": f"2022-03-01T{at}", "入る値段": px, "損切り": st}])
    for a, side, px, old, new in ((up, "買い", "100.100", "99.990", "99.890"), (dn, "売り", "99.900", "100.010", "100.110")):
        n += stops(lambda: R.fresh_stop(row(side, px, old), a), "もう越えている"); R.fresh_stop(row(side, px, new), a); R.fresh_stop(row(side, px, old, "00:25"), a)      # まだ越えていない時は前のまま通る
        n += stops(lambda: R.fresh_stop(row(side, px, "99.700"), a), "もう越えている") + 2
    R.fresh_stop(row("買い", "100.100", "99.890", "00:33"), up)                  # 一番端が、入る時刻を含む 5 分足の中にある時
    return n + 1


def proved():
    """照らした記録。記録が無い表・照らした後に替わった表で止まり、一番新しい指紋と同じなら通る。"""
    with tempfile.TemporaryDirectory() as d:
        t, b = Path(d) / "t.csv", Path(d) / "b.csv"; t.write_text("id\nA\n", encoding="utf-8"); k = R.verified_tables.sha(t.read_bytes())
        b.write_text("table,sha,when_utc,what\n", encoding="utf-8"); n = stops(lambda: R.verified([t], b), "照らした記録が無い")
        b.write_text(f"table,sha,when_utc,what\n{t},{k},x,y\n", encoding="utf-8"); R.verified([t], b)
        b.write_text(f"table,sha,when_utc,what\n{t},{k},x,y\n{t},{'0' * 16},x,y\n", encoding="utf-8"); n += stops(lambda: R.verified([t], b), "中身が替わった")
    R.verified([R.MAIN, R.TAB / R.MARKS2]); return n + 2


def same_k23():
    """4 条件の数の表が 45 項目の表と違えば止まる(答えが違う・場面が足りない)。読む表の名前は、傾きを出す道具と同じ。"""
    T = pd.DataFrame({"id": ["A", "B"], "K23": ["○", "×"]}); R.same_k23(T, T.iloc[::-1])
    n = stops(lambda: R.same_k23(T, T.assign(K23=["○", "対象外"])), "45 項目の表と違う 1 行") + stops(lambda: R.same_k23(T, T.iloc[:1]), "場面が、45 項目の表と違う")
    assert R.K23_TABLE.name == R._load("rc_rep_k23", "step_ed_report.py").K23_TABLE; return n + 2


def told():
    """報告の頭(K63 K64 K67〜K69)。決まりの紙に 2 行が無い・弱い所が 10 個でない時は止まる。所有者の OK が無い置き場では、本物の門で止まる。"""
    with tempfile.TemporaryDirectory() as d:
        old, R.STUDY = R.STUDY, Path(d); sg, R.study_gate = R.study_gate, real
        try:
            n = stops(R.papers, "FAIL"); p = R.STUDY / "PREREG.md"; p.write_text("- 前の回で分かった負けの原因:あ\n", encoding="utf-8"); n += stops(R.before, "2 行が無い")
            p.write_text("- 前の回で分かった負けの原因:あ\n- 今回それを直すために変える所:い\n", encoding="utf-8"); assert [x[-1] for x in R.before()] == ["あ", "い"]
            z = R.head(["A", "B_cf", "C"], pd.DataFrame({"id": ["A", "B_cf", "C"], "組": ["主", "主", "重ね"]})); assert z["決まりの指紋"] == R.sha(p) and "見つけた場面 3(うち三角 1)" in z["回数"] and z["回数"].endswith("主 2")
            w = R.weak(); assert len(w["弱い所"]) == 10 and len(w["確かめた物"]) == 5 and w["確かめていない物"]; assert "60 分" in z["印だけで止めない条件"] and "楽天の値段ではない" in z["値段の元"]; return n + 5
        finally: R.STUDY, R.study_gate = old, sg


def main():
    n = told() + proved() + same_k23() + fresh(); print("本物の置き場の門で止まるか", STOPPED)
    h = pd.DataFrame([dict(id=a, 向き=b, 入る時刻=c, 出た時刻=d) for a, b, c, d in (("A", "買い", "10:00", "10:30"), ("B", "買い", "10:30", "11:00"), ("C", "買い", "10:31", ""), ("D", "売り", "10:30", "12:00"), ("E", "買い", "23:00", "23:01"))])
    assert R.hold(h, dict.fromkeys("ABCDE", 0)) == ["A", "D", "C"]       # 出た分と同じ分は、まだ持っている。終わっていない回の後は入らない
    for seed in (20270201, 20270202):
        G, B, M, T, mk, order, rep = world(seed, 160); X, out = R.count(T, M, mk, order, G, B, E2, rep, {i: "yes" if a % 3 else "no" for a, i in enumerate(M.id)}); ids = list(M.id[M["組_合わせ"] == "主"])
        # 手で 1 分ずつ歩いた答えと比べる
        for r in M.to_dict("records"):
            s = 1 if r["向き"] == "買い" else -1; o, bad, good, _ = G.side(s); k = int(np.searchsorted(G.t, np.datetime64(r["入る時刻_utc"], "ns"))); st, tp = float(r["損切り"]), float(r["利確"])
            while k < len(G.t) and not (s * (bad[k] - st) <= 1e-6 or s * (good[k] - tp) >= -1e-6): k += 1
            z = X.loc[r["id"]]; want = "まだ" if k == len(G.t) else "損切り" if s * (bad[k] - st) <= 1e-6 else "利確"; assert z["理由"] == want, r["id"]
            if want == "利確": assert float(z["出た値段"]) == tp and (z["利確が窓で飛んだ"] == "○") == (s * (o[k] - tp) > 1e-6)
            if want == "損切り": assert abs(float(z["出た値段"]) - (min(st, o[k]) if s > 0 else max(st, o[k]))) < 6e-4
            n += 1
        a = out["主"]["混ぜた"]["全体"]; assert a["回数"] == len(ids); y, z = (out[k]["混ぜた"]["全体"]["回数"] for k in ("絵を見て 入る とした回(主のうち)", "絵を見て 入らない とした回(主のうち)")); assert y + z == len(ids)
        assert out["三角だけの主"]["三角"]["全体"]["回数"] == (M["組_三角だけ"] == "主").sum()
        over = next(v for k, v in out.items() if k.startswith("重ね")); w = int(((M["組_合わせ"] == "重ね") & M["形"].isin(["e2", "c_cf"])).sum()); assert w > 0 and over["混ぜた"]["全体"]["回数"] == w == len(X) - len(ids); n += 1
        five = tuple(M.id[20:25]); less = M[~M.id.isin(five)].reset_index(drop=True); v = R.plus_line(less, M, five, {k: w for k, w in order.items() if k not in five}, G, B, E2, REP)
        same = X[X.id.isin(R.hold(X, order | {i: (9, "") for i in five}))]; assert v["合計"] == REP.one_line(same) and v["合計"]["回数"] == len(same) and set(v["そのうち入る回"]) == set(same.id) & set(five); n += 1
        n += stops(lambda: R.plus_line(less, M, five[:4], order, G, B, E2, REP), "足す場面が決めた物と違う"); bad = M.copy(); bad.loc[0, "損切り"] = "1.000"; n += stops(lambda: R.plus_line(less, bad, five, order, G, B, E2, REP), "前からある行が違う")
        one = M.copy(); j = M.index[M["組_合わせ"] == "重ね"][0]; one.loc[j, "組_合わせ"] = "主"; n += stops(lambda: R.count(T, one, mk, order, G, B, E2, rep), "主の組が表と違う")
        one = M.copy(); one["id"] = one.id.str.replace("SYN", "R", regex=False); n += stops(lambda: R.trades(one, G, B, E2), "作り物の場面しか")
        one = M.copy(); one.loc[3, "入る値段"] = f"{float(one.loc[3, '入る値段']) + .002:.3f}"; n += stops(lambda: R.count(T, one, mk, order, G, B, E2, rep), "始値と違う")
        one = M.copy(); one.loc[3, "利確"] = f"{float(one.loc[3, '入る値段']) + (1 if one.loc[3, '向き'] == '買い' else -1) * .01:.3f}"; n += stops(lambda: R.count(T, one, mk, order, G, B, E2, rep), "2 倍に足りない")
        old = G.sim; G.sim = lambda s, k0, st, tp: (lambda v: (v[0], v[1], v[2] and v[2] + .001, v[3]))(old(s, k0, st, tp)); n += stops(lambda: R.count(T, M, mk, order, G, B, E2, rep), "2 つの道具の答えが違う"); G.sim = old
    print("合った所", n, "作り物の主", len(ids))


if __name__ == "__main__":
    main()
