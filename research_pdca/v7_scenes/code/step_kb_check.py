"""実験。観測専用 / 売買未使用。手順KB の確かめ。勝ち負けは作らない。
python3 -B step_kb_check.py oracle        形ごと 30 場面を、生の 1 分足からの別の書き方で照らす(1 分足の合図は step_bj_e2.brute)
python3 -B step_kb_check.py cut 日時      その時刻より後の値段をでたらめに壊して全部作り直し、前の行が同じか
python3 -B step_kb_check.py mirror        上下を裏返した値段(Bid↔Ask)で作り直し、買いと売りが入れ替わるだけか(古い足は両方とも使わない)"""
import importlib.util
import pickle
import shutil
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; CODE = HERE / "code"; TAB = HERE / "tables"; ROOT = HERE.parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/kb")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def table():
    import pandas as pd
    return pd.read_csv(TAB / "step_kb_scenes.csv.gz", comment="#", dtype=str, keep_default_na=False)


def oracle():
    import numpy as np, pandas as pd
    KB = _load("kbo_build", "step_kb_build.py"); E2 = _load("kbo_e2", "step_bj_e2.py")
    m1, _c, d = KB.A.load(); mj = KB.J.arrays(m1); raw = m1.set_index("t")
    X = table()

    def bars(rule, dur):
        b = raw.resample(rule, label="left", closed="left").agg({"BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
        b.index = b.index + pd.Timedelta(dur); return b                                  # 索引 = 閉じた時刻
    B = {"M5": bars("5min", "5min"), "M15": bars("15min", "15min"), "H1": bars("1h", "1h")}
    H4_end = pd.DatetimeIndex(d.end["H4"])                                             # 4 時間足の区切りだけは元の足の時刻を使う
    five = B["M5"]; fe = five.index

    def count(tf, a, z):                                                                # a より後、z までに閉じた tf の足の数
        idx = H4_end if tf == "H4" else B[tf].index
        return int(idx.searchsorted(z, "right") - idx.searchsorted(a, "right"))

    def fn(r, j):
        if r.線の種類 != "1": return float(r.線の値段)
        a, b = pd.Timestamp(r.点1_時刻), pd.Timestamp(r.点2_時刻); va, vb = float(r.点1_値段), float(r.点2_値段)
        prev = fe[j - 1]
        # その時に出来かけの線の足の番号で読む(閉じた本数 = 一番新しい閉じた足の番号 + 1)
        return va + (vb - va) / count(r.線の足, a, b) * ((count(r.線の足, a, prev) if prev >= a else -count(r.線の足, prev, a)) + 1)

    rng = np.random.RandomState(41); total = 0
    for f in KB.FORMS:
        g = X[X.形 == f]; picks = g.iloc[rng.choice(len(g), 30, replace=False)]; bad = []; old_tp = 0
        for r in picks.itertuples():
            sg = 1 if r.向き == "買い" else -1; T = pd.Timestamp(r.入る時刻_utc); E, st, tp = float(r.入る値段), float(r.損切り), float(r.利確)
            sig = pd.Timestamp(r.合図の時刻_utc); why = []
            if abs(raw.loc[T, "AskOpen" if sg > 0 else "BidOpen"] - E) > 6e-4: why.append("入る値段")
            lsg = -sg if f == "F1" else sg                                              # 抜けの向き
            if f in ("F1", "F3", "F4"):
                j0 = fe.get_loc(pd.Timestamp(r.抜けた時刻_utc or r.合図の時刻_utc))
                if not lsg * (five.BidClose.iloc[j0] - fn(r, j0)) > 0: why.append("抜けた足が線の外でない")
                if r.線の種類 == "1" and r.線の足 != "H4" and abs(fn(r, j0) - float(r.線の値段)) > 2e-3: why.append(f"線の値段 {fn(r, j0):.4f}/{r.線の値段}")
            if f == "F1":
                j = next((j for j in range(j0 + 1, j0 + 49) if lsg * (five.BidClose.iloc[j] - fn(r, j)) < -1e-9), None)
                if j is None or fe[j] != sig: why.append("内側へ戻った足")
            if f in ("F1", "F2"):
                s = KB.scene_of(d, f, dict(sg=sg, sig=r.合図の時刻_utc, brk=r.抜けた時刻_utc, touch=r.触れた足_utc, 線=dict(type=r.線の種類, tf=r.線の足, a_t=r.点1_時刻, a_px=r.点1_値段, b_t=r.点2_時刻, b_px=r.点2_値段, line_px=r.線の値段)))
                k0 = int(np.searchsorted(mj["t"], np.datetime64(sig, "ns"), "left"))
                got = E2.brute(d, mj, s, k0) if hasattr(E2, "brute") else None
                at = k0 if got[0] == "e0 の前にそろっていた" else got[1] + 1 if got[0] == "入る" else None
                if at is None or pd.Timestamp(mj["t"][at]) != T: why.append(f"1分足の合図(別の書き方 {got[0]})")
            else:
                if raw.index[raw.index.searchsorted(sig)] != T: why.append("抜けた次の足の始まりでない")
            if f == "F2":
                L = float(r.線の値段); t = fe.get_loc(pd.Timestamp(r.触れた足_utc)); z = fe.searchsorted(sig, "right")
                near = five.BidLow if sg > 0 else five.BidHigh
                if not (sg * (near.iloc[t] - L) <= .03 + 1e-9 and (sg * (five.BidClose.iloc[t:z] - L) >= -.03 - 1e-9).all() and fe[z - 1] <= sig): why.append("触れて抜けていない")
            if f == "F4":
                a = fe.get_loc(pd.Timestamp(r.もみ合いの始め_utc)); c = five.BidClose.iloc[a:j0]
                edge = (five.BidHigh if sg > 0 else five.BidLow).iloc[a:j0]; edge = edge.max() if sg > 0 else edge.min()
                gap = [sg * (fn(r, k) - five.BidClose.iloc[k]) for k in range(a, j0)]
                atr = float(d.X["atr"]["M5"][int(d.end["M5"].searchsorted(np.datetime64(r.合図の時刻_utc, "ns"))) - 1 - d.off.get("M5", 0)])
                if not (len(c) >= 6 and c.max() - c.min() <= 2 * atr + 1e-9 and min(gap) >= -1e-9 and max(gap) <= 2 * atr + 1e-9 and sg * (five.BidClose.iloc[j0] - edge) > 0): why.append("もみ合い")
            # 損切り:閉じた 5 分足の、左右 2 本の山谷で線の損切り側にある一番新しい物。越えていたら越えた端。1 pip 外
            n = fe.searchsorted(T, "right"); ext = (five.BidLow if sg > 0 else five.BidHigh).values * sg
            ssg = sg
            p = next((p for p in range(n - 3, 2, -1) if ext[p] <= ext[p - 2:p + 3].min() and ssg * (fn(r, p) - sg * ext[p]) > 1e-9), None)
            if p is None: why.append("山谷が無い")
            else:
                x = raw[(raw.index >= fe[p] - pd.Timedelta("5min")) & (raw.index < T)]["BidLow" if sg > 0 else "BidHigh"]
                base = sg * min(ext[p], (x * sg).min())
                if abs(base - sg * .01 - st) > 6e-4: why.append(f"損切り {base - sg * .01:.3f}/{st:.3f}")
            risk, gain = round(100 * sg * (E - st), 1), round(100 * sg * (tp - E), 1)
            if not (risk > 0 and gain >= 2 * risk - 1e-9 and abs(gain / risk - float(r.倍率)) < .006): why.append("2倍")
            if abs(tp - round(tp)) > 1e-9:
                col = "BidHigh" if sg > 0 else "BidLow"
                hit = any((abs(B[k][B[k].index <= T][col] - tp) < 6e-4).any() for k in ("M15", "H1")) or (abs(raw[raw.index < T][col] - tp) < 6e-4).any()
                if not hit: old_tp += 1
            if why: bad.append((r.id, why))
        total += len(bad)
        print(f, "別の書き方で 30 場面、違い", len(bad), bad[:6], "/ 利確の値が 2022 年からの足の高値安値に無い(古い山谷)", old_tp)
    print("違い", total)


def destroy(cut_t):
    """切る所の前 70 日の線の行だけで、元の値段と、切る所より後を壊した値段の両方を通して比べる。"""
    import numpy as np, pandas as pd
    KB = _load("kbc_build", "step_kb_build.py")
    m1, c, d = KB.A.load(); T = pd.Timestamp(cut_t)
    m2 = m1.copy(); after = m2.t >= T; rng = np.random.RandomState(7); n = int(after.sum())
    base = 150 + np.round(np.cumsum(rng.normal(0, .03, n)), 3)
    for s, add in (("Bid", 0), ("Ask", .01)):
        m2.loc[after, s + "Open"] = base + add; m2.loc[after, s + "Close"] = base + add + .005
        m2.loc[after, s + "High"] = base + add + .05; m2.loc[after, s + "Low"] = base + add - .05
    c2 = KB.read.v5.C(m2, m2.t.iloc[-1] + pd.Timedelta("1min")); d2 = KB.read.prep(c2)
    real = KB.lines
    lo, lim = str(T - pd.Timedelta("70D"))[:10], str(T).replace(" ", "T")[:16]
    L = real(); sep = "T" if "T" in L.time_utc.iat[0] else " "
    L = L[(L.time_utc >= lo) & (L.time_utc < lim.replace("T", sep))]
    got = []
    for name, data in (("a", (m1, c, d)), ("b", (m2, c2, d2))):
        KB.A.load = lambda data=data: data; KB.lines = lambda: L
        KB.WORK = WORK / ("cut" + name + str(T)[:10]); shutil.rmtree(KB.WORK, ignore_errors=True); KB.WORK.mkdir(parents=True)
        run(KB)
        x = pd.read_csv(KB.WORK / "out.csv.gz", comment="#", dtype=str, keep_default_na=False)
        got.append(x[x.入る時刻_utc.str.replace("T", " ") < str(T)[:16]].drop(columns="id").sort_values(["形", "入る時刻_utc", "向き", "線の番号"]).reset_index(drop=True))
    a, b = got
    sa, sb = set(a.astype(str).apply(tuple, axis=1)), set(b.astype(str).apply(tuple, axis=1))
    print("切る所", T, "より前の行: 元", len(a), "壊した方", len(b), "違い", len(sa ^ sb), "/ 形ごと", a.形.value_counts().sort_index().to_dict())


def run(KB):
    """KB の作りを最初から通して KB.WORK/out.csv.gz に出す。"""
    KB.cand(); G = KB.grouped(); (KB.WORK / "grouped.pkl").write_bytes(pickle.dumps(G)); KB.price_run(1e9, 0, 1)
    KB.table(KB.WORK / "out.csv.gz")


def mirror(months=("2022-06-01", "2022-09-01")):
    """裏返し: 値段 p → 2A − p(Bid と Ask は入れ替え、高値と安値も)。線の点・線の値段も 2A − p、抜けの向きは反対。A = 130(1 円のキリ番はキリ番のまま)。"""
    import numpy as np, pandas as pd
    P = _load("kbm_parts", "step_ix_bsbe_parts.py")              # 古い足(2021 年より前)を使わない読み
    KB = _load("kbm_build", "step_kb_build.py")
    A2 = 260.0
    m1 = P.m1_all()
    m1 = m1.copy()
    for k in ("Open", "High", "Low", "Close"): m1["Ask" + k] = m1["Bid" + k]      # 売値と買値の差があると裏返しは完全には重ならないので、差を 0 にして比べる
    m2 = m1.copy()
    for a, b in (("Open", "Open"), ("Close", "Close"), ("High", "Low"), ("Low", "High")):
        m2["Bid" + a] = np.round(A2 - m1["Ask" + b], 3); m2["Ask" + a] = np.round(A2 - m1["Bid" + b], 3)
    real = KB.lines; L = real(); L = L[(L.time_utc >= months[0]) & (L.time_utc < months[1])]
    M = L.copy()
    for k in ("a_px", "b_px", "line_px", "close"): M[k] = [str(round(A2 - float(v), 6)) if v != "" else v for v in L[k]]
    M["side"] = L.side.map({"買い": "売り", "売り": "買い"})
    got = {}
    for name, mm, LL in (("元", m1, L), ("裏", m2, M)):
        c = KB.read.v5.C(mm, mm.t.iloc[-1] + pd.Timedelta("1min")); d = KB.read.prep(c)
        if name == "元": d1 = d
        else:       # 週足・日足と 2022-02 より前の 4 時間足・1 時間足は別のファイルから足されるので、そこも裏返した物に差し替える
            for tf in ("W", "D", "H4", "H1"):
                o, h, l, cl = d1.arr[tf]; d.arr[tf] = (A2 - o, A2 - l, A2 - h, A2 - cl); d.end[tf] = d1.end[tf]
        KB.A.load = lambda mm=mm, c=c, d=d: (mm, c, d); KB.lines = lambda LL=LL: LL
        KB.WORK = WORK / ("mirror" + name); shutil.rmtree(KB.WORK, ignore_errors=True); KB.WORK.mkdir(parents=True)
        run(KB)
        got[name] = pd.read_csv(KB.WORK / "out.csv.gz", comment="#", dtype=str, keep_default_na=False)
    a, b = got["元"], got["裏"]
    key = lambda x, flip: {(r.形, r.合図の時刻_utc, r.向き if not flip else {"買い": "売り", "売り": "買い"}[r.向き]): r for r in x.itertuples()}
    ka, kb = key(a, False), key(b, True); both = set(ka) & set(kb)
    diff = [k for k in both if ka[k].入る時刻_utc != kb[k].入る時刻_utc or any(abs(float(getattr(ka[k], n)) - (A2 - float(getattr(kb[k], n)))) > 2e-3 for n in ("入る値段", "損切り", "利確"))]
    for f in KB.FORMS:
        n = sum(k[0] == f for k in ka); m = sum(k[0] == f for k in kb)
        print(f, "元", n, "裏", m, "両方", sum(k[0] == f for k in both), "両方のうち時刻・値段が違う", sum(k[0] == f for k in diff))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["oracle"]: oracle()
    elif a[:1] == ["cut"]: destroy(a[1])
    elif a == ["mirror"]: mirror()
    else: print(__doc__)
