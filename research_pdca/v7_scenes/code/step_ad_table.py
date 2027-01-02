"""実験。観測専用 / READY通知不可 / 売買未使用。手順AD(D51): K23 の数え方 48 通りを列で並べる。K23 の答えの列は変えない。止める条件は足さない。勝ち負けは計算しない。
python -B step_ad_table.py DIR 何本目 本数 秒 / python -B step_ad_table.py DIR join"""
import gzip
import importlib.util
import itertools
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


CT = _load("v7stepadct", HERE / "code/step_ac_table.py")
AT, S, read, np, pd, END, CACHE, W6, clus = CT.AT, CT.S, CT.read, CT.np, CT.pd, CT.END, CT.CACHE, CT.W6, CT.clus
PERH = {"M15": 4, "H1": 1, "H4": .25}                                       # 1時間の本数
A = {"w0": None, "w1h": 1, "w2h": 2, "w6h": 6}                               # 抜けのまとめ幅(時間)
B = ["fs", "ft"]                                                             # 数え始め: 最初の止め / 最初の触れ
C = ["pnone", "pv5", "pshort"]                                               # 通り抜けの決まり
D = ["dkeep", "ddrop"]                                                       # 抜けの近くの止め
COMBOS = list(itertools.product(A, B, C, D))
col = lambda k: "k23_ad_" + "_".join(k)
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AD(D51)の列(記録だけ。K23 の答えの列は変えていない。止める条件は足していない。勝ち負けは計算していない)。数え方は全部 AI の仮の決め方。\n"
        "# 列名 k23_ad_<a>_<b>_<c>_<d>_(stops|breaks|nok)。止めも抜けも今の抜けの前だけ。固まりは鎖にしない。止めのまとめ幅はいつも6時間。時間は足の本数に直す(M15 1時間=4本。H4 の1時間・2時間は0本=まとめない。6時間は v5 と同じ M15 24本・H1 6本・H4 2本)。\n"
        "# a=抜けのまとめ幅 w0(なし)/w1h/w2h/w6h。b=抜けの数え始め fs(その形の最初の止め。無ければ範囲の頭)/ft(最初の触れ。通り抜けも含む。無ければ範囲の頭)。\n"
        "# c=通り抜け pnone(なし)/pv5(触れた足から6時間後までの帯の外の最後の終値が来た側の時だけ止め)/pshort(触れた足から4本ぶん=1時間の中に反対側の帯の外の終値がある物だけ通り抜け)。\n"
        "# d=dkeep(数える)/ddrop(今の抜け以外の抜けの足の前後1時間以内の止めは数えない)。nok=c1・止め3回以上・c3・抜け3回未満の○の数。\n")


def variants(d, T, tf, px, sg, line_t):
    """-> {組: (止めの数, 抜けの数)}"""
    X = AT.count(d, T, tf, px, sg, line_t); to = X["to"]; a = X["a"]; cl = d.arr[tf][3]; per = PERH[tf]
    off = d.off.get(tf, 0); n = d.n_at(tf, T); o, h, l, c = (v[off:n] for v in d.arr[tf])
    got, passes = read.v5.touch_events(o, h, l, c, d.X["atr"][tf][:n - off], px, a - off, n - off)
    before = [(i, s) for i, s in X["touches"] if i < to]
    first_touch = min([i for i, _ in X["touches"]] + [off + i for i in passes], default=None)

    def flips(lo, hi):
        x = cl[lo:hi] if hi > lo else cl[0:0]; side = np.where(x > px + read.Z, 1, np.where(x < px - read.Z, -1, 0)); at = np.flatnonzero(side != 0); s = side[at]
        return [lo + int(at[k]) for k in range(1, len(s)) if s[k] != s[k - 1]]
    allfl = flips(a, to)

    def keep(rule, i, s):
        if rule == "pnone": return True
        if rule == "pv5":
            x = cl[i:min(i + W6[tf] + 1, to)] - px; x = x[np.abs(x) > read.Z]; return bool(len(x)) and np.sign(x[-1]) == s
        x = cl[i:min(i + max(int(per), 1), to)] - px; return not bool((s * x < -read.Z).any())
    near = int(per)                                                          # 1時間の本数(H4 は 0 = 同じ足)
    st = {}
    for c_, d_ in itertools.product(C, D):
        q = [i for i, s in before if keep(c_, i, s)]
        if d_ == "ddrop": q = [i for i in q if not any(abs(i - j) <= near for j in allfl)]
        st[c_, d_] = q
    out = {}
    for k in COMBOS:
        a_, b_, c_, d_ = k; q = st[c_, d_]
        first = (q[0] if q else None) if b_ == "fs" else first_touch
        frm = a if first is None else first - 1
        fl = flips(frm, to); w = 0 if A[a_] is None else W6[tf] if A[a_] == 6 else int(A[a_] * per)
        out[k] = ((clus(q, W6[tf]) or [0])[-1], (clus(fl, w) or [0])[-1])
    return out


def nok(c1, c3, s, b):
    return sum([c1 == "○", s >= 3, c3 == "○", b < 3])


if __name__ == "__main__":
    folder = Path(sys.argv[1]); parts = folder / "parts"; parts.mkdir(parents=True, exist_ok=True)
    SS = CT.sets()
    if sys.argv[2] != "join":
        k, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
        p = parts / f"p{k}.pkl"; Kd = pickle.loads(p.read_bytes()) if p.exists() else {}
        rows = {name: list(R.itertuples()) for name, R, _T in SS}; lt = {name: T for name, _R, T in SS}
        todo = [(name, i) for name, R, _T in SS for i, tf in enumerate(R.k23_tf) if tf != ""][k::n]
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, i in todo:
            if (name, i) in Kd: continue
            if time.time() - start > budget: break
            r = rows[name][i]; t = lt[name][i]
            Kd[(name, i)] = variants(d, np.datetime64(r.time_utc, "ns"), r.k23_tf, float(r.k23_px), 1 if r.side == "買い" else -1, None if t is None else np.datetime64(t, "ns"))
        p.write_bytes(pickle.dumps(Kd)); print("part", k, sum(t in Kd for t in todo), "/", len(todo), flush=True)
    else:
        Kd = {}
        for p in parts.glob("p*.pkl"): Kd.update(pickle.loads(p.read_bytes()))
        counts = {k: dict(a=k[0], b=k[1], c=k[2], d=k[3]) for k in COMBOS}; full = {}
        for name, _R, _T in SS:
            p = HERE / f"tables/step_ac_{name}.csv"; p = p if name == "131" else Path(str(p) + ".gz")
            R = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); full[name] = R.set_index("id", drop=False)
            cols = {c: list(R[c]) for c in ("id", "time_utc", "side", "k23_tf", "k23_px", "k23_c1", "k23_c3")}
            for k in COMBOS:
                s, b, m = [], [], []
                for i, tf in enumerate(R.k23_tf):
                    if tf == "": s.append(""); b.append(""); m.append(""); continue
                    x, y = Kd[(name, i)][k]; s.append(x); b.append(y); m.append(nok(cols["k23_c1"][i], cols["k23_c3"][i], x, y))
                cols[col(k) + "_stops"], cols[col(k) + "_breaks"], cols[col(k) + "_nok"] = s, b, m
                counts[k][f"{name}_4ok"] = sum(v == 4 for v in m); counts[k][f"{name}_rows"] = sum(v != "" for v in m)
            # v5 と v5b が再現できること
            for key, k in (("v5", ("w6h", "fs", "pv5", "dkeep")), ("v5b", ("w6h", "fs", "pnone", "dkeep"))):
                for what, new in (("stops", "stops"), ("breaks", "breaks"), ("n_ok", "nok")):
                    assert [str(v) for v in cols[f"{col(k)}_{new}"]] == list(R[f"k23_{what}_{key}"]), (name, key, what)
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。K23 の線は一番近い山谷(場面の線ではない)。\n" if name == "131" else "") + HEAD + pd.DataFrame(cols).drop(columns=["k23_c1", "k23_c3"]).to_csv(index=False)
            if name == "131": (HERE / "tables/step_ad_131.csv").write_text(text)
            else: (HERE / f"tables/step_ad_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
        C_ = pd.DataFrame(list(counts.values())); C_.to_csv(HERE / "tables/step_ad_counts.csv", index=False)
        KEY = pd.read_csv(HERE / "tables/step_ac_key.csv", dtype=str, keep_default_na=False); rows = []
        idx = {name: {i: j for j, i in enumerate(full[name].id)} for name in full}
        for m in KEY.itertuples():
            r = full[m.source].loc[m.id]; j = idx[m.source][m.id]
            for k in COMBOS:
                s, b = Kd[(m.source, j)][k]; v = nok(r.k23_c1, r.k23_c3, s, b)
                rows.append(dict(name=m.name, id=m.id, source=m.source, tf=r.k23_tf, a=k[0], b=k[1], c=k[2], d=k[3], stops=s, breaks=b, c1=r.k23_c1, c2=AT.yn(s >= 3), c3=r.k23_c3, c4=AT.yn(b < 3), n_ok=v, k23=AT.yn(v == 4)))
        AC = pd.DataFrame(rows); AC.to_csv(HERE / "tables/step_ad_ac24.csv", index=False)
        for c_ in ("halfyear_4ok", "2y_extra_4ok", "131_4ok"):
            lo, hi = C_.loc[C_[c_].idxmin()], C_.loc[C_[c_].idxmax()]
            print(c_, "行", int(C_[c_.replace("4ok", "rows")].iloc[0]), "最少", int(lo[c_]), tuple(lo[["a", "b", "c", "d"]]), "最多", int(hi[c_]), tuple(hi[["a", "b", "c", "d"]]))
        T_ = C_.assign(t=C_.halfyear_4ok + C_["2y_extra_4ok"])
        for f in "abcd": print(f, "4つ○(半年+追加)の平均", T_.groupby(f).t.mean().round(0).to_dict())
        print("AC24場面で答えが48通り全部同じ場面", int((AC.groupby("name").k23.nunique() == 1).sum()), " 組ごとの○の数の幅", AC.groupby(["a", "b", "c", "d"]).k23.apply(lambda x: (x == "○").sum()).agg(["min", "max"]).to_dict())
        print("同じ結果になる組(AC24の止め・抜け)の種類", AC.groupby(["a", "b", "c", "d"]).apply(lambda g: tuple(zip(g.stops, g.breaks)), include_groups=False).nunique())
