"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS8: 型の名前が出る所ごとに、元の線(足・上下の2本)を引き直し、
FS7 の新しい名前(そろった時→抜けた足、無ければ入る時。10%)を付ける。同じ id の同じ線には 1 回だけ計算した名前を付ける。
元の表は変えない。入る時刻までの足だけ。勝ち負けは読まない。  python -B step_fs8_names.py run(途中から続き) | table"""
import gzip
import pickle
import sys
import time
import step_fs7_flat as S7
C, S2, F7, np, pd, read = S7.C, S7.S2, S7.F7, S7.np, S7.pd, S7.read
A = F7.A
WD = C.WORK.parent / "fs8"
LINE = lambda n: str(n).split("(")[0].endswith(("ウェッジ", "三角", "フラッグ")) or str(n).startswith("両方平ら") or str(n).startswith("広がる")
PLACES = ["場面の型(K38_name)", "見る型(K33〜K39)", "逆の型", "K25 抜けの線(cx2b)", "K25 線の型・場の足(dn)", "K25 線の型・上の足(dn)"]


def key(tf, U, Dn):
    return (tf, int(U[0]), int(U[2]), int(Dn[0]), int(Dn[2]), round(float(U[3]), 7), round(float(Dn[3]), 7))


def setup():
    c, _R = S7.rows(); d = c["d"]
    atr = dict(d.X["atr"])
    for tf in ("H4", "H1"): atr[tf] = np.r_[np.full(d.off.get(tf, 0), np.nan), atr[tf]]
    d2 = read.D(d.arr, d.end, atr); d2.off = {"H4": 0, "H1": 0}
    tab = lambda n: C.tab(n).set_index("id")
    it = pd.concat([pd.read_csv(C.TAB / f"items45_{p}.csv.gz", comment="#", dtype=str, keep_default_na=False) for p in ("halfyear", "2y_extra")]).set_index("id")
    x = dict(K38=tab("step_dl2d_k38"), DN=tab("step_dn_cols"), CX=tab("step_cx2b_cols"), GY=tab("step_fb7_gyaku"), FS=tab("step_fs6_cols"), it=it,
             kinds=tab("step_bi2_table").k38_lines, BM=C.load("fs8bm3", "step_bm3_inputs.py"), run=pickle.loads((S7.WD / "run.pkl").read_bytes()))
    return c, d, d2, x


def refs(r, c, d, d2, x):
    """-> [(所, 前の名前, tf, U, Dn, 使うデータ)]。線が引き直せない所は U=None。"""
    i = r["id"]; T, s = C.when(r); out = []
    tf0 = c["TF"][i]; tf0 = tf0 if tf0 in ("M15", "M5") else "M15"
    D, bl, _cf = c["TRI"]
    def tri():
        y = bl.loc[i[:-3] if r["形"] == "c_cf" else i]; return y.tf, D.line(d, y, "upper"), D.line(d, y, "lower")
    def pats(want):
        for tf in (tf0, "M5" if tf0 == "M15" else "M15", "H1"):
            xd = d2 if tf == "H1" else d
            q = read.pattern(xd, T, tf)
            if q["name"] == want: return tf, q["U"], q["Dn"]
            if tf != "H1":
                n, u, l = C.pattern_lines(d, T, tf)
                if n == want: return tf, u["ln"], l["ln"]
        return None, None, None
    k = x["K38"]
    if i in k.index and k.at[i, "K38_kind"] in ("線の型", "三角の行"):
        old = k.at[i, "K38_name"]
        tf, U, Dn = tri() if r["形"] != "e2" else pats(old)
        out.append((PLACES[0], old, tf, U, Dn))
    why = x["FS"].K33_理由[i]
    if why.startswith("見る型="):
        old = why[4:].split("(")[0]
        if LINE(old):
            t = S2.line_type(d, r, c)
            if r["形"] == "e2":
                n, u, l = C.pattern_lines(d, T, tf0); tf, U, Dn = (tf0, u["ln"], l["ln"]) if n == old else pats(old)
            else: tf, U, Dn = tri()
            out.append((PLACES[1], old, tf, U, Dn))
    g = x["GY"].型の名前.get(i, "")
    for old in [v for v in g.split(" / ") if LINE(v)]:
        if r["形"] == "e2":
            p = A.one(d, dict(r, 向き="買い" if s < 0 else "売り"), tf0)      # 逆の向きの読み
            up, dn = (p["ln"], p["other_ln"]) if s < 0 else (p["other_ln"], p["ln"])
            tf, U, Dn = (p["tf"], up, dn) if p["pat"] == old else (None, None, None)
        else: tf, U, Dn = tri()
        out.append((PLACES[2], old, tf, U, Dn))
    cx = x["CX"]
    if i in cx.index and cx.at[i, "K25_shape"] not in ("", "なし"):
        old = cx.at[i, "K25_shape"]; v = x["it"].loc[i]; Ti = np.datetime64(v["time_utc"], "ns"); tf = v["tf"]
        L = read.slants(d, Ti, tf); read.add_pattern_lines(d, Ti, tf, L, read.pattern(d, Ti, tf))
        out.append((PLACES[3], old, tf, L["upper"][0]["ln"], L["lower"][0]["ln"]))
    dn_ = x["DN"]
    if i in dn_.index:
        for col, place in (("main", PLACES[4]), ("upper", PLACES[5])):
            old = dn_.at[i, f"K25_{col}_name"]
            if not LINE(old): continue
            tf = dn_.at[i, f"K25_{col}_tf"]; xd = d2 if tf == "H1" else d; q = read.pattern(xd, T, tf)
            assert q["name"] == old.split("(2本")[0], (i, tf, old, q["name"])
            out.append((place, old, tf, q["U"], q["Dn"]))
    return out


def name_of(r, c, d, d2, tf, U, Dn, old):
    """FS7 の決まり。入る向きの線の抜けた足(無ければ入る時)まで。"""
    T, s = C.when(r); xd = d2 if tf == "H1" else d
    t0 = int(max(U[0], Dn[0])); n = xd.n_at(tf, T); t1 = n
    ln = U if s > 0 else Dn
    e = read.state_of(xd, T, tf, ln, s, int(ln[2]) + read.WING[tf] + 1)
    if e["state"] in C.CLEAR + C.CAND and e["brk_t"]:
        t1 = int(xd.n_at(tf, read.prev5(xd, int(np.searchsorted(xd.end["M5"], np.datetime64(e["brk_t"], "ns"))))))
    H = float(read.v6h.at(U, t0) - read.v6h.at(Dn, t0)); mu, md = (float(v[3]) * (t1 - t0) for v in (U, Dn))
    if "フラッグ" in old: new = old.split("(")[0]
    elif not H > 0: new = "高さが出ない"
    else:
        a, b = (0 if abs(m) <= .1 * H + 1e-9 else 1 if m > 0 else -1 for m in (mu, md))
        new = {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇ウェッジ", (-1, -1): "下降ウェッジ",
               (0, 0): "両方平ら(三角でない)", (0, -1): "広がる(型でない)", (1, 0): "広がる(型でない)", (1, -1): "広がる(型でない)"}[(a, b)]
    return dict(新しい名前=new, t0=t0, t1=t1, n=n, H=H, mu=mu, md=md)


def run(budget=40):
    c, d, d2, x = setup(); t0 = time.time(); print("setup済", flush=True); p = WD / "run.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M = c["M"].to_dict("records")
    for r in M:
        i = r["id"]
        if i in done: continue
        rec = []; memo = {}
        o = x["run"].get(i)
        if o: memo[key(o["tf"], o["U"], o["Dn"])] = dict(新しい名前=o["新しい名前"], t0=o["t0"], t1=o["t1"], n=d.n_at(o["tf"], C.when(r)[0]), H=o["H"], mu=o["mu"], md=o["md"])
        for place, old, tf, U, Dn in refs(r, c, d, d2, x):
            if U is None: rec.append(dict(所=place, 前の名前=old)); continue
            k = key(tf, U, Dn)
            if k not in memo: memo[k] = name_of(r, c, d, d2, tf, U, Dn, old)
            v = memo[k]; xd = d2 if tf == "H1" else d
            end = lambda j: str(xd.end[tf][min(int(j), len(xd.end[tf]) - 1)])[:16]
            t1 = v["t1"] - 1 if v["t1"] >= v["n"] else v["t1"]
            rec.append(dict(所=place, 前の名前=old, 新しい名前=v["新しい名前"], 型の足=tf, そろった時=end(v["t0"]), 終わりの時=end(t1), key=k,
                            そろった時の幅pips=f"{100 * v['H']:.1f}", 上の動きの割合=f"{v['mu'] / v['H']:+.2f}" if v["H"] > 0 else "", 下の動きの割合=f"{v['md'] / v['H']:+.2f}" if v["H"] > 0 else ""))
        done[i] = rec
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(M), f"{time.time() - t0:.0f}秒")


def table():
    c = S2.ctx(); G = c["G"]; done = pickle.loads((WD / "run.pkl").read_bytes()); assert len(done) == len(c["M"])
    rec = [dict(id=i, 形=G.at[i, "形"], 組_合わせ=G.at[i, "組_合わせ"], **v) for i, z in done.items() for v in z]
    Z = pd.DataFrame(rec).fillna(""); Z["線の番号"] = ""
    for i, z in Z[Z.新しい名前 != ""].groupby("id"):
        seen = {}
        for j, k in z["key"].items(): Z.at[j, "線の番号"] = str(seen.setdefault(k, len(seen) + 1))
    Z = Z.drop(columns="key").rename(columns={"所": "型を見る項目"})
    (C.TAB / "step_fs8_names.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / 売買未使用。手順FS8(code/step_fs8_names.py)。線の番号=同じ id の中で同じ線は同じ番号。勝ち負けは無い。\n" + Z.to_csv(index=False)).encode(), mtime=0))
    ok = Z[Z.新しい名前 != ""]
    print("行", len(Z), "id", Z.id.nunique(), "線が引き直せない", int((Z.新しい名前 == "").sum()), Z[Z.新しい名前 == ""].型を見る項目.value_counts().to_dict())
    print("所ごと(行, 名前が変わる)", {p: (int((Z.型を見る項目 == p).sum()), int(((ok.型を見る項目 == p) & (ok.前の名前.str.split("(2本", regex=False).str[0] != ok.新しい名前)).sum())) for p in Z.型を見る項目.unique()})
    g = ok.assign(o=ok.前の名前.str.split("(2本", regex=False).str[0]).groupby(["id", "線の番号"])
    print("同じ線(2所以上)", int((g.size() > 1).sum()), "同じ線で新しい名前が違う", int((g.新しい名前.nunique() > 1).sum()), "同じ線で前の名前が違う", int((g.o.nunique() > 1).sum()))
    bi = ok.groupby("id"); multi = bi.線の番号.nunique() > 1
    diff = multi & (bi.新しい名前.nunique() > 1); od = ok.assign(o=ok.前の名前.str.split("(2本", regex=False).str[0]).groupby("id").o.nunique() > 1
    print("1つの id に線が2組以上", int(multi.sum()), "そのうち新しい名前が所で違う", int(diff.sum()), "(主", int(sum(G.at[i, "組_合わせ"] == "主" for i in diff[diff].index)), ") 前の名前で違っていた id", int(od.sum()))
    m = ok[ok.型を見る項目 == PLACES[1]].set_index("id").新しい名前
    for p in PLACES[:1] + PLACES[2:]:
        y = ok[ok.型を見る項目 == p].set_index("id").新しい名前; j = y.index.intersection(m.index)
        print("見る型 vs", p, "両方ある", len(j), "違う", int((y[j] != m[j]).sum()))


if __name__ == "__main__":
    {"run": run, "table": table}[sys.argv[1]]()
