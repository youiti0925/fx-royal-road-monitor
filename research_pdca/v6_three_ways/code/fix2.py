"""実験。観測専用 / READY通知不可 / 売買未使用。
○×の直し2回目(不具合 D03 D04 D10 D11 D13 D14 D18 D19 D20 D21)。入り方・損切り・利確・線の引き方は変えない。入るのを止めない。勝ち負けは計算しない。
python -B fix2.py collect DIR [budget]  /  apply DIR  /  k38 DIR"""
import sys, time, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import fix                                                   # noqa: E402  (v6i.judge の控えを取る)
from fix import three, v6o, v6, v6i, v6h, v4, np, pd         # noqa: E402
import v6b                                                   # noqa: E402

O, X, U = "○", "×", "？"
WAYS = ("e1", "e2", "e3")
NEAR, BROKE, EPS = v6.TURN_NEAR, v6.TURN_BROKE, 1e-9         # 「線の所」= 5pips。割れ直し = 10pips(今までと同じ幅)


def pull(c, sg, k):
    """押し安値(戻り高値)= 前の山を超えた一番新しい山と、その前の山の「間」の一番安い所。両端の山の足は除く。"""
    lo, hi, cl, _ = v6i.mir(c.d, sg); W = v6i.v6g.WING
    T, _b = v6i.v6g.swings(c, sg)
    T = T[(T + W <= k) & (T >= k - fix.LOOK)]
    for i in range(len(T) - 1, 0, -1):
        p, t = int(T[i - 1]), int(T[i])
        if hi[t] > hi[p] + EPS and t - p >= 2:
            j = p + 1 + int(np.argmin(lo[p + 1:t])); level = float(lo[j])
            return (X if (cl[t + 1:k + 1] < level - EPS).any() else O), round(float(sg * level), 3), j, p, t
    return "無し", None, None, None, None


def role_line(c, size, sg, k, e):
    """役割が変わった水平の線(v6 の横の線)のうち、入る値段から一番近い物。判断の足 k までで分かる物だけ。-> dict / None"""
    cl = v6i.mir(c.d, sg)[2]; best = None
    for ftf in v6.FLIP_TFS[size]:
        for fl in v6.flips(c, ftf, sg):
            if fl["brk"] < 0 or fl["brk"] >= k: continue              # 抜けの次の足まで閉じている
            L = sg * fl["line"]; dist = abs(sg * e - L)
            if best is not None and dist >= best["dist"]: continue
            if (cl[fl["brk"]:k + 1] < L - BROKE - EPS).any(): continue  # 割れ直した線は終わり
            det = v6.flip_detail(c, fl)
            if not det["k36"]: continue
            best = dict(dist=dist, line=fl["line"], tf=ftf, role=det["role"], marks=det["role_marks"], brk=int(fl["brk"]), q=fl["q"])
    return best


def crossings(c, x, k):
    """抜けた斜めの線を、5分足の終値が行き来した回数(線の始まり〜判断の足。線の上下3pips超で数える)。"""
    a = x["ln"][0] if x["ptf"] == "M5" else v6h.m5_of_m15(c, x["ln"][0])
    n = np.array([c.n_at(x["ptf"], c.d.end["M5"][i - 1]) for i in range(a, k + 1)])
    d = c.d.c[a:k + 1] - v6h.at(x["ln"], n)
    side = np.where(d > v6.Z, 1, np.where(d < -v6.Z, -1, 0)); side = side[side != 0]
    return int((np.diff(side) != 0).sum())


def wave(c, size, sg, k):
    """K15 の波(波の足のダウの向き)。売買と逆の向きでも、その向きの波を返す。"""
    tf = v4.DTF[size]; n = c.n_at(tf, c.d.end["M5"][k]); D = v6b.dow_of(c, tf)
    st = int(D["state"][n - 1])
    if st == 0: return dict(dir=0, why="波の足の向きが決まらない")
    g = c.flow(size, st, k)
    if isinstance(g, str): return dict(dir=st, why=g)
    org = g["leg"]["s"]; start = (c.X[tf].t - v6.JST).values
    a = int(np.searchsorted(c.d.end["M5"], start[org], "right"))
    return dict(dir=st, why="", tf=tf, org=int(org), e=int(g["leg"]["e"]), S=float(g["S"]), F=float(g["F"]), fbar=int(g["fbar"]),
                age_m5=int(k - a), age_tf=int(n - 1 - org), pips=round(100 * abs(g["F"] - g["S"]), 1))


def collect(folder, budget=30.0):
    m1, c = v6.load_all()
    a, end = v6h.period(c); endm = c.d.minute(c.d.end["M5"][end - 1])
    p = Path(folder) / "cap2.pkl"
    S = pickle.loads(p.read_bytes()) if p.exists() else {}
    start = time.time(); R = fix.rows()
    for q in R:
        if q["id"] in S: continue
        x = fix.the_break(c, q); sg = x["sg"]
        fix.CAP.clear()
        r, _ = three.one_break(c, x, end, endm)
        caps = iter(fix.CAP)
        ln = x["ln"]; last = max([ln[0], ln[2]] + list(ln[4]))
        rec = dict(k0=int(x["k"]), name=x["name"], untouched=int(c.n_at(x["ptf"], c.d.end["M5"][x["k"] - 1]) - last), why=r["e1"].get("ans_why", ""))
        for w in WAYS:
            e = r[w]
            if e["why"]: continue
            assert abs(e["entry"] - q[f"{w}_entry"]) < 1e-6 and abs(e["stop"] - q[f"{w}_stop"]) < 1e-6 and abs(e["tp1"] - q[f"{w}_tp1"]) < 1e-6, (q["id"], w)
            g = next(caps) if (not e["ans_why"] or e["ans_why"] == "判定が出ない") else None
            k = int(np.searchsorted(c.d.end["M5"], c.d.t[e["km"]], "right")) - 1
            d = dict(k=k, pull=pull(c, sg, k), role=role_line(c, x["size"], sg, k, e["entry"]), cross=crossings(c, x, k), wave=wave(c, x["size"], sg, k))
            if g is not None: d.update(A=bool(g["s"]["A"]), nowave=bool(g["s"]["nowave"]), band=g["s"]["band"])
            rec[w] = d
        if "e3" in rec:                                          # D14 返しで越えた幅
            b, _, _ = v6o.confirm(c, x, end); f = v6o.follow(c, x, b, endm); H, L_, C = v6o.m1_mir(c, sg)
            rec["over"] = round(100 * float(C[f["trig"]] - H[f["hi"]]), 1); rec["touch_km"] = int(f["touch"])
        S[q["id"]] = rec
        p.write_bytes(pickle.dumps(S))
        if time.time() - start > budget: break
    print("collect", len(S), "/", len(R), flush=True)


def apply(folder):
    S = pickle.loads((Path(folder) / "cap2.pkl").read_bytes())
    r1 = Path(folder) / "r1.csv"
    if not r1.exists(): r1.write_bytes((HERE / "tables/breaks_fixed.csv").read_bytes())
    B = pd.read_csv(r1, comment="#"); N = B.copy()
    mk = lambda q: O if q else X
    add = {}
    put = lambda i, col, v: add.setdefault(col, {}).__setitem__(i, v)
    for i, q in N.iterrows():
        r = S[q["id"]]
        put(i, "untouched_bars", r["untouched"])
        if "over" in r: put(i, "e3_over_pips", r["over"])
        for w in WAYS:
            if w not in r: continue
            d = r[w]; pl = d["pull"]; ro = d["role"]; wv = d["wave"]
            put(i, f"{w}_K23_m5_cross", d["cross"])
            put(i, f"{w}_wave_dir", {1: "上", -1: "下", 0: "なし"}[wv["dir"]])
            if "S" in wv:
                put(i, f"{w}_wave_start", round(wv["S"], 3)); put(i, f"{w}_wave_end", round(wv["F"], 3))
                put(i, f"{w}_wave_age_m5", wv["age_m5"]); put(i, f"{w}_wave_age_tf", wv["age_tf"]); put(i, f"{w}_wave_pips", wv["pips"])
            put(i, f"{w}_K14_level", pl[1]); put(i, f"{w}_K14_pull", pl[0])
            if "A" not in d: continue                             # 判定を作れない回は ？ のまま
            if str(q[f"{w}_K14_why"]).startswith("波が無い"): N.loc[i, f"{w}_ans_K14"] = pl[0]
            N.loc[i, f"{w}_ans_K47"] = O                          # 8項目は全部記録している(味方・反対・不明)
            A, Bx, C = d["A"], True, bool(ro and ro["dist"] <= NEAR + EPS)   # B = 三角・くさび・旗の抜け
            put(i, f"{w}_axis_A", mk(A)); put(i, f"{w}_axis_B", mk(Bx)); put(i, f"{w}_axis_C", mk(C)); put(i, f"{w}_axis_n", int(A) + int(Bx) + int(C))
            put(i, f"{w}_K36_line", None if ro is None else ro["line"]); put(i, f"{w}_K36_dist_pips", None if ro is None else round(100 * ro["dist"], 1))
            put(i, f"{w}_K36_tf", None if ro is None else ro["tf"])
            N.loc[i, f"{w}_ans_K36"] = mk(C); N.loc[i, f"{w}_ans_K33"] = O
            N.loc[i, f"{w}_ans_K30"] = mk(int(A) + int(Bx) + int(C) >= 2); N.loc[i, f"{w}_ans_K29"] = mk(A and Bx and C)
            N.loc[i, f"{w}_ans_K43"] = mk(w == "e3"); N.loc[i, f"{w}_ans_K24"] = mk(w == "e3")
    N = pd.concat([N.drop(columns=[c_ for c_ in add if c_ in N]), pd.DataFrame({k: pd.Series(v) for k, v in add.items()}, index=N.index)], axis=1)
    tally = __import__("tally_c").tally
    tally.save(HERE / "tables/breaks_fixed.csv", N.to_dict("records"))
    items = sorted({c_.split("_ans_")[1] for c_ in N if "_ans_K" in c_}, key=lambda s: int(s[1:]))
    out = []
    for k in items:
        row = dict(item=k)
        for w in WAYS:
            has = N[f"{w}_why"].isna()
            for how, T in (("前", B), ("後", N)):
                v = T.loc[has, f"{w}_ans_{k}"].fillna(U).astype(str)
                other = v[~v.isin([O, X, U])].value_counts()
                row[f"{w}_{how}"] = f"{(v == O).sum()}/{(v == X).sum()}/{(v == U).sum()}" + "".join(f"/{a}{b}" for a, b in other.items())
            v = N.loc[has, f"{w}_ans_{k}"].fillna(U).astype(str).value_counts()
            row[f"{w}_同じ答え%"] = round(100 * v.iloc[0] / has.sum(), 1); row[f"{w}_一番多い"] = v.index[0]
        out.append(row)
    tally.save(HERE / "tables/items45_counts.csv", out)
    D = pd.DataFrame(out)
    print(len(D), "items")
    print(D[["item", "e1_前", "e1_後", "e2_後", "e3_後", "e1_同じ答え%", "e2_同じ答え%", "e3_同じ答え%"]].to_string(index=False))
    for w in WAYS:
        h = N[N[f"{w}_why"].isna()]
        print(w, len(h), "波", h[f"{w}_wave_dir"].value_counts().to_dict(), "始点500本以上", int((h[f"{w}_wave_age_m5"] >= 500).sum()),
              "中央5分足", h[f"{w}_wave_age_m5"].median(), "波の足の本数中央", h[f"{w}_wave_age_tf"].median(), "幅中央", h[f"{w}_wave_pips"].median(), "1000pips超", int((h[f"{w}_wave_pips"] >= 1000).sum()))
        print(w, "K36線あり", int((h[f"{w}_axis_C"] == O).sum()), "A", int((h[f"{w}_axis_A"] == O).sum()), "軸", h[f"{w}_axis_n"].value_counts().sort_index().to_dict(),
              "行き来", h[f"{w}_K23_m5_cross"].describe().round(1).to_dict(), "3回以上", int((h[f"{w}_K23_m5_cross"] >= 3).sum()))
        wavy = h[~h[f"{w}_K14_why"].astype(str).str.startswith("波が無い") & h[f"{w}_axis_n"].notna()]
        print(w, "波ありK14と5分足の押し安値が違う", int(((wavy[f"{w}_ans_K14"] == O) != (wavy[f"{w}_K14_pull"] == O)).sum()), "/", len(wavy))
    u = N["untouched_bars"]; print("触れてから 中央", u.median(), "50超", int((u > 50).sum()), "最大", u.max())
    if "e3_over_pips" in N: print("返しの越え幅", N.e3_over_pips.describe().round(2).to_dict())
    print("判定なし", [(a, r["why"]) for a, r in S.items() if r["why"]])


def k38(folder):
    """v6g の × の例(G005 2022-10-20 20:55 日本時間)を今の型の決まりで判定し直す。"""
    m1, c = v6.load_all(); T = np.datetime64("2022-10-20T11:55:00")
    for tf in ("M5", "M15"):
        n = c.n_at(tf, T)
        for alive in (True, False):
            name, det = v6h.pattern_at(c, tf, n, alive)
            print(tf, "割れていない線だけ" if alive else "抜けた後も可", name, "" if det is None else (det["P"], det["V"], n))
        hits = []
        for m in range(n - 36, n + 1):
            name, det = v6h.pattern_at(c, tf, m)
            if det is not None: hits.append((n - m, name))
        print(tf, "直前36本で型があった足(何本前, 名前)", hits[:8], len(hits))


if __name__ == "__main__":
    if sys.argv[1] == "collect": collect(sys.argv[2], *map(float, sys.argv[3:4]))
    elif sys.argv[1] == "apply": apply(sys.argv[2])
    elif sys.argv[1] == "k38": k38(sys.argv[2])
