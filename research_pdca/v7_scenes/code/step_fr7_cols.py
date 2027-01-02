"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR7(決め 64):「線から離れた」を、確かめた足(含む)から後で終値が帯の外(入る側)にある事にする。
戻りは、その離れた足より後(かつ確かめた足より後)に帯へ触れた足。離れた足が無ければ K24・K43 は まだ。ほかは step_fr6_cols と同じ式。
元の表 step_fr6_cols とコードは変えない。勝ち負けは読まない。入る時刻より後の足は使わない。

ほかの係が使う口: last_return(行) -> dict(抜けの始まり, 確かめた足, 戻りの始まり, 戻りの終わり, 戻りの回数, 帯の幅_pips)。
python3 -B step_fr7_cols.py part 秒 / table / k41 [K40の表] / check 秒 / diff
K41 は K40 を読む。K41 = 引数の K40 の表(既定 step_gb4_cols)、K41_gb2 = fr6 と同じ step_gb2_cols(戻りの変更だけの差)。"""
import gzip, importlib.util, pickle, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/fr7"); W.mkdir(parents=True, exist_ok=True)


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F = L("fr7_f6", "step_fr6_cols.py")
np, pd, rd, ns, F5 = F.np, F.pd, F.rd, F.ns, F.F5
OK, NG, WAIT, EPS = F.OK, F.NG, F.WAIT, F.EPS
TAB = H / "tables/step_fr7_cols.csv.gz"; GB = "step_gb4_cols.csv.gz"
NOLEFT = "確かめた足から後に、帯の外で閉じた足が無い(離れていない)"
RET = ("戻りの始まり", "戻りの終わり", "戻りの回数")
K24C = ("K24_cross", "K24", "K24_理由", "K24_足", "K24_時刻", "K24_はらみ足だけで○")
K43C = ("K43", "K43_理由", "K43_回数", "K43_深さ", "K43_戻って触れた足")
K41C = ("K41", "K41_理由", "K41_足の時刻", "K41_name")


def core(E, i):
    J, br = E["J"], E["br"]; r = E["M"].loc[i]; b = J.b5; c, h, l, end, A = b["c"], b["h"], b["l"], b["end"], b["w"]
    sg = 1 if r["向き"] == "買い" else -1; T = ns(r["入る時刻_utc"][:16]); n = int((end <= T).sum()); line = F.line_for(E, i, sg)
    start_t = br.at[i, "抜けの始まり"]; brk = int(np.searchsorted(end, ns(start_t))); assert str(end[brk])[:16] == start_t and brk < n, (i, start_t)
    atf = br.at[i, "線の足"] if br.at[i, "線の種類"] != "水平" else "M5"; w = F5.band(E["C"], atf, T)
    out = lambda j: sg * (float(c[j]) - line(j)); dec = reach = None
    for j in range(brk, n):
        if out(j) >= 0.3 * float(A[j]) - EPS:
            reach = j
            if j + 1 < n and sg * (c[j + 1] - c[j]) > EPS: dec = j; break
    ok = dec is not None; strong = dec; dec = dec + 1 if ok else reach if reach is not None else n - 1
    touch = [j for j in range(brk + 1, n) if l[j] <= line(j) + w + EPS and h[j] >= line(j) - w - EPS]
    left = next((j for j in range(dec, n) if out(j) > w + EPS), None) if ok else None          # 決め 64
    q = [] if left is None else [j for j in touch if j > dec and j > left]
    runs = []
    for j in q:
        if runs and j == runs[-1][1] + 1: runs[-1][1] = j
        else: runs.append([j, j])
    return dict(r=r, sg=sg, T=T, n=n, line=line, brk=brk, w=w, dec=dec, strong=strong, ok=ok, touch=touch, left=left, q=q, runs=runs)


F.core = core
# 決め 67: 場面の足は 1 つ。場面を見つけた時の表(items45)の tf 列(三角は三角の足)。K43 の深さの ATR に使う。
# step_dl2_detail の 足_場 は古い線の行の足(step_dl2_build.py:116 → :84)で、X3092・X5320 の 2 行だけ items45 の tf と違う。
# 後で足した 4 行(items45 の同じ番号が別の場面)は前のまま(step_bi_table.setup)。
ADDED = ("R0625", "R2410", "R2444", "X5027")
_scene_tf = F.scene_tf


def scene_tf(E, i):
    if E["M"].at[i, "形"] == "e2" and i not in ADDED: return E["C"]["it"].at[i, "tf"]
    return _scene_tf(E, i)


F.scene_tf = scene_tf


def env():
    E = F.env()
    if "dl" not in E: E["dl"] = rd("step_dl2_detail.csv.gz").set_index("id")
    return E


def k40(name):
    x = rd(name).set_index("id"); x = x.rename(columns={"K40_新": "K40_side", "K40_足の時刻": "足の時刻", "K40_足の分足": "足の分足"})
    assert {"K40_side", "足の時刻", "足の分足"} <= set(x.columns), name
    return x[["K40_side", "足の時刻", "足の分足"]]


def returns(E, i):
    p = core(E, i); a = F.k24(E, p); k = F.k43(E, p)
    if p["ok"] and p["left"] is None:
        a["K24_理由"] = a["K24_理由"].split("(日本時間)。")[0] + "(日本時間)。" + NOLEFT + " → まだ"
        k["K43_理由"] = NOLEFT + " → まだ"
    o = dict(戻りの始まり=F.stamp(E, p["runs"][-1][0]) if p["runs"] else "", 戻りの終わり=F.stamp(E, p["runs"][-1][1]) if p["runs"] else "", 戻りの回数=str(len(p["runs"])),
             離れた足=F.stamp(E, p["left"]) if p["left"] is not None else "", K43_戻って触れた足=";".join(f"{F.stamp(E, s)}〜{F.stamp(E, t)}" for s, t in p["runs"]) or "無し")
    o.update({c: a.get(c, "") for c in K24C}); o.update({c: k.get(c, o.get(c, "")) for c in K43C})
    return p, a, o


def part(sec):
    E = env(); p = W / "part.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for i in E["M"].index:
        if i in done: continue
        if time.time() - T0 > sec: break
        done[i] = returns(E, i)[2]
    p.write_bytes(pickle.dumps(done)); print("済", len(done), "/", len(E["M"]))


def put(X, head, gb):
    line = L("fr7_marks", "step_marks.py").write_head(H / "tables", [("step_gb2_cols", F.GB2_COLS), (gb.split(".")[0], ["K40_新", "K40_足の時刻", "K40_足の分足"])])
    TAB.write_bytes(gzip.compress((line + "\n" + head + X.fillna("").to_csv(index=False)).encode(), mtime=0)); print(len(X), "行 |", line)


def head_text(gb):
    return f"# 実験・観測専用。勝ち負けは読んでいない。手順FR7(決め 64)。_fr6 = 直す前(step_fr6_cols)の答え。K41 は {gb} の K40 を読んだ(決め 65・66 の版)。K41_gb2 = 同じ戻りで step_gb2_cols の K40 を読んだ物。K20・K28 は fr6 と同じ。\n"


def k41_cols(E, src, i, x):
    E["k40"] = src
    return F.k41_cols(E, 1 if x["向き"] == "買い" else -1, x["入る時刻_utc"], i, x["K24"], x["戻りの始まり"])


def table(gb=GB):
    done = pickle.loads((W / "part.pkl").read_bytes()); X = rd("step_fr6_cols.csv.gz"); assert len(done) == len(X) == 2892
    for c in ("K24", "K43", "K41", "戻りの始まり", "戻りの回数"): X[c + "_fr6"] = X[c]
    X["離れた足"] = ""
    for n, i in enumerate(X.id):
        for k, v in done[i].items(): X.at[n, k] = v
    TAB.write_bytes(gzip.compress(X.to_csv(index=False).encode(), mtime=0)); k41(gb)


def k41(gb=GB):
    """K41 の列だけを出し直す。戻りは表の値を使う。"""
    E = env(); X = rd(TAB.name); g2 = k40("step_gb2_cols.csv.gz"); g4 = k40(gb)
    if "K41_gb2" not in X.columns: X["K41_gb2"] = ""
    for n, x in X.iterrows():
        i = x["id"]
        for k, v in k41_cols(E, g4, i, x).items(): X.at[n, k] = v
        X.at[n, "K41_gb2"] = k41_cols(E, g2, i, x)["K41"]
        w = [v for v in x["変わった決め"].split() if not v.endswith(":64")]
        w += [f"{c}:64" for c, new in (("K24", x["K24"]), ("K43", x["K43"]), ("K41", X.at[n, "K41_gb2"])) if new != x[c + "_fr6"]]
        X.at[n, "変わった決め"] = " ".join(w)
    put(X, head_text(gb), gb); diff()


def diff():
    X = rd(TAB.name); old = rd("step_fr6_cols.csv.gz")
    assert (X.id.values == old.id.values).all() and (X.K20.values == old.K20.values).all() and (X.K28.values == old.K28.values).all() and (X.確かめた足.values == old.確かめた足.values).all(), "K20・K28・確かめた足が変わった"
    for it, col in (("K24", "K24"), ("K43", "K43"), ("K28", "K28"), ("K41", "K41_gb2"), ("K41", "K41")):
        q = X[X[col] != old[it]]
        print(col, "変わる", len(q), "主", int((q.組 == "主").sum()), "重ね", int((q.組 == "重ね").sum()), pd.Series([f"{a}→{b}" for a, b in zip(old[it][q.index], q[col])], dtype=str).value_counts().to_dict())
    print("戻りの始まりが変わる", int((X.戻りの始まり != old.戻りの始まり).sum()), "回数が変わる", int((X.戻りの回数 != old.戻りの回数).sum()))
    Y = X.set_index("id"); O = old.set_index("id")
    for i in "R0101 R2173 X1966 X2673 X0097 X3407".split():
        print(i, Y.at[i, "組"], "K24", O.at[i, "K24"], "→", Y.at[i, "K24"], "K43", O.at[i, "K43"], "→", Y.at[i, "K43"], "K41", O.at[i, "K41"], "→", Y.at[i, "K41_gb2"], "/仮", Y.at[i, "K41"], "戻り", O.at[i, "戻りの始まり"][5:], "→", Y.at[i, "戻りの始まり"][5:] or "無し")


def last_return(row, table=True):
    i = row["id"] if hasattr(row, "__getitem__") and not isinstance(row, str) else row
    if table and TAB.exists():
        x = rd(TAB.name).set_index("id").loc[i]
        return {k: x[k] for k in ("抜けの始まり", "確かめた足", *RET, "帯の幅_pips")}
    E = env(); p = core(E, i); o = returns(E, i)[2]
    return dict(抜けの始まり=F.stamp(E, p["brk"]), 確かめた足=F.stamp(E, p["dec"]) if p["ok"] else "", **{k: o[k] for k in RET}, 帯の幅_pips=f"{100 * p['w']:.1f}")


def one_alt(E, i):
    """別の書き方: 足を 1 本ずつ順に読む(状態を持って進む)。線の値と帯の幅だけを借り、型の式もここで書く。"""
    J = E["J"]; b = J.b5; O, Hi, Lo, C, end, A = b["o"], b["h"], b["l"], b["c"], b["end"], b["w"]; r = E["M"].loc[i]; s = 1.0 if r["向き"] == "買い" else -1.0
    line = F.line_for(E, i, int(s)); br = E["br"]; T = ns(r["入る時刻_utc"][:16]); w = F5.band(E["C"], "M5" if br.at[i, "線の種類"] == "水平" else br.at[i, "線の足"], T)
    j = int(np.searchsorted(end, ns(br.at[i, "抜けの始まり"]))); start = j; strong = False; conf = None; left = False; runs = []; inside = False; touched = []
    while j < len(end) and end[j] <= T:
        gap = s * (C[j] - line(j))
        if conf is None:
            if strong and s * (C[j] - C[j - 1]) > EPS: conf = j
            strong = conf is None and gap >= 0.3 * A[j] - EPS
        t = False
        if left and j > conf and j > start and Lo[j] <= line(j) + w + EPS and Hi[j] >= line(j) - w - EPS:
            t = True; touched.append(j)
            if inside: runs[-1].append(j)
            else: runs.append([j])
        inside = t
        if conf is not None and not left and gap > w + EPS: left = True          # この足より後の足から戻りを数える
        j += 1
    n = j; ans = WAIT; dep = None
    if runs:
        ans = NG; ts = set(touched)
        for m in range(runs[-1][0], n):
            o, h, l, c, po, pc, atr = O[m], Hi[m], Lo[m], C[m], O[m - 1], C[m - 1], J.atr[m]; v = line(m)
            body = abs(c - o); wick = (min(o, c) - l) if s > 0 else (h - max(o, c)); other = (h - max(o, c)) if s > 0 else (min(o, c) - l)
            out = s * ((l if s > 0 else h) - v) <= w + EPS and s * (c - v) > w + EPS; col = s * (c - o) > EPS
            wk = out and wick > EPS and wick >= 0.5 * body - EPS
            pin = m in ts and wick > body + EPS and wick > other + EPS
            har = out and col and h <= max(po, pc) + EPS and l >= min(po, pc) - EPS
            K = J.candle(m)
            if wk or pin or har or K["engulf"] == s or (K["colour"] == s and K["body"] >= 2 - EPS): ans = OK; break
    k = len(runs); k43 = WAIT
    if runs:
        t0 = runs[0][0]; far = Hi if s > 0 else -Lo; near = Lo if s > 0 else -Hi; bk = n - 1
        for m in range(t0 + 1, n):
            if s * C[m] > far[m - 1] + EPS: bk = m; break
        top = max(far[m] for m in range(start, t0)); bot = min(near[m] for m in range(t0, bk + 1)); d = E["C"]["d"]; tf = F.scene_tf(E, i)
        atr = float(F5.read.atr_i(d, tf, d.n_at(tf, end[bk]) - 1 - d.off.get(tf, 0))); dep = round(float(top - bot) / atr, 2)
        k43 = OK if k <= 2 and 0.3 - EPS <= dep <= 1.0 + EPS else NG
    st = lambda q: str(end[q])[:16]
    return dict(確かめた足=st(conf) if conf is not None else "", 戻りの始まり=st(runs[-1][0]) if runs else "", 戻りの回数=str(k), K24=ans, K43=k43, K43_深さ="" if dep is None else str(dep))


def check(sec):
    E = env(); p = W / "alt.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for i in E["M"].index:
        if i in done: continue
        if time.time() - T0 > sec: break
        done[i] = one_alt(E, i)
    p.write_bytes(pickle.dumps(done))
    if len(done) < len(E["M"]): print("済", len(done), "/", len(E["M"])); return
    X = rd(TAB.name).set_index("id"); bad = {k: [i for i, v in done.items() if v[k] != X.at[i, k]] for k in next(iter(done.values()))}
    print("別の書き方", len(done), "行の違い", {k: (len(v), v[:6]) for k, v in bad.items()})


def c41(gb=GB):
    """K41 の別の書き方(step_fd_check.alt_k41)。全行。K40 は gb、戻りと K24 は表の値。"""
    assert L("fr7_marks", "step_marks.py").check(TAB, H / "tables") == [], "表の印が今の元の表と違う"
    E = env(); X = rd(TAB.name).set_index("id"); CK = L("fr7_chk", "step_fd_check.py"); d = E["C"]["d"]; G = k40(gb); atrs = {t: E["bars"].tf(t)[1] for t in ("M5", "M15")}; bad = []
    for i, x in X.iterrows():
        g = G.loc[i]; v = CK.alt_k41(d, atrs, 1 if x.向き == "買い" else -1, x.入る時刻_utc, g["K40_side"], g["足の時刻"], g["足の分足"], x.K24, x.戻りの始まり)
        if v[0] != x.K41: bad.append((i, x.K41, v[0]))
    print("K41 別の書き方", len(X), "行 違い", len(bad), bad[:8])


def blind(gb=GB):
    """40 行(主の線 30・確かめる三角 10、id の sha256 順): 入る時刻より後の足の値をでたらめに替えて K24・K43・戻り・K41 を作り直す。"""
    import hashlib
    E = env(); X = rd(TAB.name).set_index("id"); J = E["J"]; d = E["C"]["d"]; src = k40(gb)
    order = sorted(X.index[X.組 != "比べる"], key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    rows = [i for i in order if X.at[i, "形"] == "e2" and X.at[i, "組"] == "主"][:30] + [i for i in order if X.at[i, "形"] == "c_cf"][:10]
    for t in ("M5", "M15"): E["bars"].tf(t)

    def poison(T):
        undo = []; tot = 0

        def bad(a, e):
            n = min(len(a), len(e)); m = np.flatnonzero(np.asarray(e)[:n] > T); v = np.array(a, copy=True); v[m] = 500.0 + np.arange(len(m)) % 7; return v, len(m)
        for tf in list(d.arr):
            q = d.arr[tf]; e = d.end[tf]; new = [bad(a, e) for a in q]; tot += sum(n for _, n in new)
            d.arr[tf] = type(q)(v for v, _ in new) if isinstance(q, (tuple, list)) else np.array([v for v, _ in new]); undo.append((d.arr, tf, q))
        for B in {id(x): x for x in [J.b5, *J.B.values()]}.values():
            for c in "ohlc": undo.append((B, c, B[c])); B[c], n = bad(B[c], B["end"]); tot += n
        for t in ("M5", "M15"):
            df = E["bars"].tf(t)[0]
            for c in "ohlc": undo.append((df, c, df[c].values.copy())); v, n = bad(df[c].values, d.end[t]); df[c] = v; tot += n
        return undo, tot

    def answers(i):
        o = returns(E, i)[2]; x = dict(X.loc[i]); x.update(K24=o["K24"], 戻りの始まり=o["戻りの始まり"])
        return dict(K24=o["K24"], K43=o["K43"], 戻りの始まり=o["戻りの始まり"], 戻りの回数=o["戻りの回数"], K41=k41_cols(E, src, i, x)["K41"])

    def run(back):
        bad, hit, changed = [], 0, 0
        for i in rows:
            undo, tot = poison(ns(X.at[i, "入る時刻_utc"]) - np.timedelta64(back, "m")); changed += tot > 0
            try: got = answers(i); diff_ = [(i, k, X.at[i, k], v) for k, v in got.items() if X.at[i, k] != v]
            except Exception as ex: diff_ = [(i, type(ex).__name__)]
            finally:
                for box, k, v in reversed(undo): box[k] = v
            bad += diff_; hit += bool(diff_)
        return bad, hit, changed
    bad, _, changed = run(0); _, hit, _ = run(60)
    print("後の足を替えた行", changed, "/", len(rows), "違い", len(bad), bad[:6], "| 確かめ: 1 時間前から替えると変わる行", hit)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "part": part(float(a[1]))
    elif a[0] == "check": check(float(a[1]))
    elif a[0] in ("table", "k41", "c41", "blind"): globals()[a[0]](*a[1:])
    else: diff()
