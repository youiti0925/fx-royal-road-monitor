"""実験。観測専用 / READY通知不可 / 売買未使用。手順GB7 = 手順GB6 に 決め98(帯のまとめ=step_ap_table.zones を、近い2つのまとまりから順に1つにする。まとまりの一番上と
一番下の先端の差は、その足の値幅の0.5倍まで。同じ近さは新しい山谷が入る組)と 決め99(4時間足の保つ向き v6f.held_h4 が呼ぶ dow.direction で、山と谷が同じ足の時は
陽線なら谷→山・陰線なら山→谷・同じなら数えない)を足す。日足の役割の帯も zones を呼ぶので同じ。共通の古い部品は書き換えず、この中で差し替える。勝ち負けは読まない。
型: both=98+99(本の表) / only98 / only99 / off=2つとも外す(gb6 と全列同じになる事を見る)。
使い方(v7_scenes で): row|view 型(off か only99) 秒 / k36|role|k36all 型(off か only98) 秒 / k08 型 / cols 型 13|16 / assemble 型 / write / k31d / cut 始め 終わり / check 秒 / mirror 始め 終わり / mirsum"""
import ast, gzip, hashlib, importlib.machinery, importlib.util, inspect, pickle, shutil, sys, time, types
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
ON = dict(on98=False, on99=False); TIES = [0]
_EXEC = importlib.machinery.SourceFileLoader.exec_module


# K36 K29 K30(この下の関数がこの項目を決める所か部品)
def zones98(m):
    """step_ap_table.zones の替わり。帯の端・最低幅・見る本数・最初の山谷の足の決まりは元のまま。まとめる順だけが違う。"""
    orig = m.zones

    def zones(d, T, tf, look):
        if not ON["on98"]: return orig(d, T, tf, look)
        np, read = m.np, m.read
        n = d.n_at(tf, T); o, h, l, c = d.arr[tf]; a = max(0, n - look); Tp, Lp = read.pivots(d, tf); P = []
        for q in Tp:
            if a <= q and q + read.WING[tf] <= n - 1: P.append((float(h[q]), float(max(o[q], c[q])), float(h[q]), q))
        for q in Lp:
            if a <= q and q + read.WING[tf] <= n - 1: P.append((float(l[q]), float(l[q]), float(min(o[q], c[q])), q))
        P.sort(); w = .5 * float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])
        G = [(t, t, lo, hi, [q]) for t, lo, hi, q in P]                     # (一番下の先端, 一番上の先端, 帯の下, 帯の上, 足)
        def key(i):
            x, y = G[i], G[i + 1]; new = sorted((max(x[4]), max(y[4])), reverse=True)
            return (round(y[1] - x[0], 6), -new[0], -new[1])
        while len(G) > 1:
            K = [(key(i), i) for i in range(len(G) - 1) if G[i + 1][1] - G[i][0] <= w + m.EPS]
            if not K: break
            best = min(K)
            if sum(k == best[0] for k, _i in K) > 1: TIES[0] += 1
            i = best[1]; x, y = G[i], G[i + 1]
            G[i:i + 2] = [(x[0], y[1], min(x[2], y[2]), max(x[3], y[3]), x[4] + y[4])]
        out = []
        for _a, _b, lo, hi, qs in G:
            if hi - lo < m.Z: mid = (lo + hi) / 2; lo, hi = mid - m.Z / 2, mid + m.Z / 2
            out.append((lo, hi, min(qs)))
        return out, a
    return zones


def _hook(self, module):
    _EXEC(self, module)
    if str(getattr(module, "__file__", "")).endswith("v7_scenes/code/step_ap_table.py"): module.zones = zones98(module)


importlib.machinery.SourceFileLoader.exec_module = _hook


def _load(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


g = _load("gb7g6", "step_gb6.py")
np, pd, read = g.np, g.pd, g.read
ROOT = Path("/tmp/claude-0/s/297670254253/scratchpad/bd_gb7"); G6 = g.ROOT
VARS = dict(both=(1, 1), only98=(1, 0), only99=(0, 1), off=(0, 0))          # (98, 99)
N98, N99 = {0: "off", 1: "only98"}, {0: "off", 1: "only99"}
g.ROOT = ROOT; g.VARS = {v: (1, 1, 1) for v in VARS}                        # 決め92・93・97 は入れたまま
OK, NG, NA, WAIT = "○", "×", "対象外", "まだ"

# ---------------- 決め99 ----------------
v6f = read.v6f; DOW = v6f.c6.dow
_src = inspect.getsource(DOW.direction)
_old = "        for kind, S, p in ((1, T, h), (-1, L, -l)):\n"
assert _src.count(_old) == 1
_src = _src.replace(_old, "        sides = ((1, T, h), (-1, L, -l))\n        if j in T and j in L: sides = sides[::-1] if c[j] > o[j] else sides if c[j] < o[j] else ()\n        for kind, S, p in sides:\n")
_src = _src.replace("h, l, c = x.h.values, x.l.values, x.c.values", "o, h, l, c = x.o.values, x.h.values, x.l.values, x.c.values")
_ns = dict(DOW.__dict__); exec(_src, _ns); DIR99 = _ns["direction"]
HELD0 = read.h4_held


# K08 K31 K12(この下の関数がこの項目を決める所か部品)
def h4_held(d):
    if not ON["on99"]: return HELD0(d)
    def f():
        def frame(tf):
            o, h, l, c = d.arr[tf]; return pd.DataFrame(dict(o=o, h=h, l=l, c=c))
        x, dd = frame("H4"), frame("D"); old = v6f.c6.dow
        v6f.c6.dow = types.SimpleNamespace(**dict(DOW.__dict__, direction=DIR99))
        try: s = v6f.held_h4(x, d.end["H4"], dd, d.end["D"])
        finally: v6f.c6.dow = old
        raw, org = read.flow_series(d, "H4"); G = np.full(len(s), -1); cur = -1
        if g.ORIG_FLOW is not read.flow_series: raw, org = g.ORIG_FLOW(d, "H4")
        for i in range(len(s)):
            if i == 0 or s[i] != s[i - 1]: cur = org[i] if raw[i] == s[i] else -1
            G[i] = cur
        return s, G
    return d.m(("v7held99",), f)


read.h4_held = h4_held


# K29 K30(この下の関数がこの項目を決める所か部品)
def use(var):
    ON["on98"], ON["on99"] = map(bool, VARS[var])
    return g.use(var)


_USE = g.use


# K09 K40(この下の関数がこの項目を決める所か部品)
def pull(var):
    ON["on98"], ON["on99"] = map(bool, VARS[var]); S = _USE(var); a, b = VARS[var]; C8, C9 = ROOT / N98[a], ROOT / N99[b]
    todo = [(C9, "W/row.pkl"), (C9, "view.pkl"), (G6 / "only92", "line73.pkl")] + [(C8, f) for f in ("W/k36_4_both.pkl", "W/roled4_both.pkl", "W/roled4_13_both.pkl", "roled.pkl", "k36all.pkl")]
    for src, f in todo:
        if src != S: shutil.copy(src / f, S / f)
    return S


g.pull = pull


def row(var, sec): use(var); g.row(var, sec)
def view(var, sec): use(var); g.view(var, sec)
def k36(var, sec): use(var); g.k36(var, sec)
def role(var, sec): use(var); g.role(var, sec)
def k36all(var, sec): use(var); g.k36all(var, sec)
def cols(var, n): g.cols(var, n)


def assemble(var): g.assemble(var); print("zones の同じ近さ・同じ新しさの組", TIES[0])


def rows(): return g.G5.rd0("step_dw7_main.csv.gz").to_dict("records")


def TSG(r): return np.datetime64(r["入る時刻_utc"][:16], "ns"), (1 if r["向き"] == "買い" else -1)


# K08(この下の関数がこの項目を決める所か部品)
def k08_one(BH, d, r):
    T, sg = TSG(r); o = BH.bar_cols(d, T, sg)
    why = "・".join(f"{n}={o[f'k08_{k}_flow']}(形{o[f'k08_{k}_shape']})" for n, k in (("週", "w"), ("日足", "d"), ("4時間足", "h4"), ("1時間足", "h1")))
    return o["K08_strict_fs"], f"{r['向き']}: {why}"


def k08(var):
    """98 は K08 に関係しない。型 off / only99。"""
    use(var); BH = _load("gb7bh_" + var, "step_bh_table.py"); d = g.gb4(g.use(var)).G.data()
    got = {r["id"]: k08_one(BH, d, r) for r in rows()}
    (ROOT / var / "k08.pkl").write_bytes(pickle.dumps(got)); print("k08", var, len(got), f"{time.time() - T0:.0f}秒")


ANS = g.ANS + ["K08_新"]
G6NOTE = " / 手順GB7 = gb6 に決め98(帯は近い山谷の先端から順にまとめる)・決め99(4時間足の保つ向きで、同じ足の山と谷は足の色の順)。K08_新・K08_理由 は足から作り直した K08(K08_決め99なし が前の作り)。code/step_gb7.py="


def frame(p): return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


def write():
    base = frame(TAB / "step_gb6_cols.csv.gz").set_index("id", drop=False)
    V = {v: pickle.loads((ROOT / v / "asm.pkl").read_bytes()) for v in VARS}; old = pickle.loads((G6 / "both/asm.pkl").read_bytes())
    diff_off = {c: int((V["off"][c] != old[c]).sum()) for c in old.columns if not V["off"][c].equals(old[c])}
    assert list(V["off"].columns) == list(old.columns) and not diff_off, diff_off
    print("2つとも切ると gb6(組み立て直後)と全列同じ")
    K = {v: pickle.loads((ROOT / v / "k08.pkl").read_bytes()) for v in ("off", "only99")}
    for v in V: V[v] = V[v].assign(K08_新=[K[N99[VARS[v][1]]][i][0] for i in V[v].index])
    X = base.copy(); full = V["both"]
    for c in old.columns:
        ch = full[c] != V["off"][c]
        X.loc[ch, c] = full.loc[ch, c]
    X["K08_新"] = [K["only99"][i][0] for i in X.index]; X["K08_理由"] = [K["only99"][i][1] for i in X.index]; X["K08_決め99なし"] = [K["off"][i][0] for i in X.index]
    V["off"] = V["off"]
    who = lambda i, c: "・".join(t for t, v in (("98", "only98"), ("99", "only99")) if V[v].at[i, c] != V["off"].at[i, c]) or "98と99の両方で"
    diff = []
    for c in ANS:
        item = c[:-2] if c.endswith("_新") else c
        for i in X.index[full[c] != V["off"][c]]:
            diff.append((i, item, V["off"].at[i, c], full.at[i, c], who(i, c)))
            if item + "_決め" in X.columns: X.at[i, item + "_決め"] = (X.at[i, item + "_決め"] + "・" + who(i, c)).strip("・")
    head = gzip.decompress((TAB / "step_gb6_cols.csv.gz").read_bytes()).decode().split("\n", 1)[0]
    head += G6NOTE + hashlib.sha256((H / "code/step_gb7.py").read_bytes()).hexdigest()[:12]
    X = X.reset_index(drop=True).fillna(""); q = TAB / "step_gb7_cols.csv.gz"; q.write_bytes(gzip.compress((head + "\n" + X.to_csv(index=False)).encode(), mtime=0))
    assert frame(q).equals(X) and len(X) == 2892 and g.G5.M.check(q, TAB) == []
    D = pd.DataFrame(diff, columns=["id", "項目", "前", "後", "どの決めで変わったか"]); D.to_csv(TAB / "step_gb7_diff.csv", index=False)
    print(q.name, len(X), "行", len(X.columns), "列", hashlib.sha256(q.read_bytes()).hexdigest()[:16], "| 違い", len(D), "行")
    meta = base[["組", "向き"]]
    for it, z in D.groupby("項目"):
        t = meta.loc[z.id].assign(d=z.どの決めで変わったか.values, a=(z.前 + "→" + z.後).values if it != "K36_もみ合いの帯との重なり" else "")
        m = t[t.組 == "主"]
        print(it, "全部", len(t), "主", len(m), "買", int((m.向き == "買い").sum()), "売", int((m.向き == "売り").sum()), "重ね", int((t.組 == "重ね").sum()), "| 主の決め", m.d.value_counts().to_dict(), "|", m.a.value_counts().head(4).to_dict() if it != "K36_もみ合いの帯との重なり" else "")
    bands = [c for c in X.columns if c.endswith(("帯の下", "帯の上", "帯の下端", "帯の上端", "帯_下", "帯_上"))]
    b = base.reset_index(drop=True); print("帯の上下端が変わる行(主)", {c: int(((X[c] != b[c]) & (X.組 == "主")).sum()) for c in bands if (X[c] != b[c]).any()})


def k31d():
    """K31 の内訳を gb7 の波で。作り方は code/step_gb6_k31d.py の one(同じ関数を読み込んで使う)。"""
    use("both"); gk = _load("gb7gk", "step_gb_k31.py"); d = gk.data()
    src = (H / "code/step_gb6_k31d.py").read_text(); tree = ast.parse(src)
    COLS = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "COLS"))
    ns = dict(np=np, OK=OK, NG=NG, NA=NA, COLS=COLS); exec(ast.get_source_segment(src, next(n for n in tree.body if getattr(n, "name", "") == "one")), ns)
    prev = frame(TAB / "step_gb6_k31d.csv.gz").set_index("id"); out = []
    for r in rows():
        o = ns["one"](gk, d, r); out.append(dict(id=r["id"], **{c: o[c] for c in COLS}, **{"前の_" + c: prev.at[r["id"], c] for c in COLS}))
    X = pd.DataFrame(out); q = TAB / "step_gb7_k31d.csv.gz"
    head = "# 実験・観測専用。勝ち負けは読んでいない。K31 の内訳を手順GB7 の波(決め99)で作り直した物。前の_ = step_gb6_k31d。作り方 code/step_gb7.py k31d"
    q.write_bytes(gzip.compress((head + "\n" + X.to_csv(index=False)).encode(), mtime=0))
    A = frame(TAB / "step_gb7_cols.csv.gz").set_index("id").loc[X.id]; X = X.set_index("id")
    pairs = (("K31_始点", "K31_波の始まりの値段"), ("K31_端の値段", "K31_波の終わりの値段"), ("K31_帯下", "K31_帯の下端"), ("K31_帯上", "K31_帯の上端"))
    have = A.K31_帯の下端 != ""; bad = [i for i in X.index[have.values] for c, k in pairs if abs(float(X.at[i, c] or "nan") - float(A.at[i, k])) > 5e-4]
    na = A.K31_新 == NA
    print("k31d", len(X), "行", hashlib.sha256(q.read_bytes()).hexdigest()[:16], "gb7 の波と違う", len(bad), "対象外なのに端か深さ", int((na & ((X.K31_端 != "") | (X.K31_深さ_入る時刻 != ""))).sum()),
          "変わる行", int(sum(any(X.at[i, c] != X.at[i, "前の_" + c] for c in COLS) for i in X.index)))


def cut(n0, n1):
    use("both"); g.T0 = time.time(); g.cut(n0, n1)


# ---------------- (d) 別の書き方 ----------------
def check(sec):
    """step_gb6_check(K36 の部品を呼ばない書き直し)の帯のまとめを、決め98 をここと別の書き方(全部の組を見る)にして 2,892 行を照らす。"""
    C = _load("gb7ck", "step_gb6_check.py")
    class B7(C.Bars):
        def zones(s, tf, n, look, atr):
            a = max(0, n - look); P = []; O, Hh, L, Cc = s.O[tf], s.H[tf], s.L[tf], s.C[tf]
            for q in s.PIV[tf][0]:
                if a <= q <= n - 6: P.append(([float(Hh[q])], float(max(O[q], Cc[q])), float(Hh[q]), [q]))
            for q in s.PIV[tf][1]:
                if a <= q <= n - 6: P.append(([float(L[q])], float(L[q]), float(min(O[q], Cc[q])), [q]))
            G = {k: v for k, v in enumerate(P)}
            def cand(i, j):
                tips = G[i][0] + G[j][0]; span = max(tips) - min(tips)
                if span > atr * .5 + 1e-9: return None
                ni, nj = max(G[i][3]), max(G[j][3])
                return (round(span, 6), -max(ni, nj), -min(ni, nj), min(tips), i, j)
            import heapq
            order = sorted(G, key=lambda k: G[k][0][0]); near = []
            for x, i in enumerate(order):
                for j in order[x + 1:]:
                    c = cand(i, j)
                    if c is None: break
                    heapq.heappush(near, c)
            nxt = len(G)
            while near:
                c = heapq.heappop(near); i, j = c[4], c[5]
                if i not in G or j not in G: continue
                u, v = G.pop(i), G.pop(j); G[nxt] = (u[0] + v[0], min(u[1], v[1]), max(u[2], v[2]), u[3] + v[3])
                for k in list(G):
                    if k != nxt:
                        c2 = cand(min(k, nxt), max(k, nxt))
                        if c2: heapq.heappush(near, c2)
                nxt += 1
            out = []
            for tips, lo, hi, qs in sorted(G.values(), key=lambda v: min(v[0])):
                if hi - lo < C.Z: m = (lo + hi) / 2; lo, hi = m - C.Z / 2, m + C.Z / 2
                out.append((float(lo), float(hi)))
            return out, a
    p = ROOT / "check.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    B = B7(C.A_.load()[2])
    for r in C.rows():
        if r["id"] in got: continue
        if time.time() - T0 > float(sec): break
        got[r["id"]] = B.row(r)
    p.write_bytes(pickle.dumps(got)); print("照らし", len(got), "/ 2892", flush=True)
    if len(got) == 2892:
        K = pickle.loads((ROOT / "only98/W/k36_4_both.pkl").read_bytes())
        for name, f in (("答え", lambda i: got[i]["K36_turn"] != K[i]["K36_turn"]), ("○の帯", lambda i: got[i]["ok"] != sorted(map(tuple, K[i]["ok"]))),
                        ("遠いだけの帯", lambda i: got[i]["far"] != sorted(map(tuple, K[i].get("far", [])))), ("候補の本数", lambda i: got[i]["n_band"] != K[i]["n_band"])):
            bad = [i for i in got if f(i)]; print("K36", name, "違い", len(bad), bad[:6])


# ---------------- (b) 上下を裏返す ----------------
def flip_data(d):
    o = {tf: tuple(np.round(300 - np.asarray(v, float), 3) for v in (a[0], a[2], a[1], a[3])) for tf, a in d.arr.items()}
    e = read.D(o, d.end, d.X["atr"]); e.off = d.off
    for k, v in d.__dict__.items():
        if k not in ("arr", "end", "X", "memo", "off"): setattr(e, k, v)
    return e


def scenes():
    res = set((H / "draft_count/FINAL20B.md").read_text().split()) if (H / "draft_count/FINAL20B.md").exists() else set()
    D = frame(TAB / "step_gb7_diff.csv"); M = [r for r in rows() if r["組_合わせ"] == "主" and not any(r["id"] in t for t in res)]
    order = sorted((r["id"] for r in M), key=lambda i: hashlib.sha256(("m" + i).encode()).hexdigest()); ch = set(D.id)
    a = [i for i in order if i in ch][:60]; return a + [i for i in order if i not in ch][:120 - len(a)]


def parts(m, RD, KA, BH, FG, G4, d, r, starts):
    """1 場面の K36・K31・K09・K40・K29・K30・K08 と帯の上下端(表を通さず、step_gb2.out と同じ式の部品で)。"""
    T, sg = TSG(r); px = float(r["入る値段"]); i = r["id"]
    m.main_rows = lambda: [r]; m.W = ROOT / "mir_w"; shutil.rmtree(m.W, ignore_errors=True); m.W.mkdir(parents=True); m.T0 = time.time(); m.G.data = lambda: d
    m.row(999); o = pickle.loads((m.W / "row.pkl").read_bytes())[i]
    k = KA.one(d, r["入る時刻_utc"][:16], r["向き"], px); role = RD.roles(d, T, sg)["v16"]
    word, _why = k08_one(BH, d, r); flow = {"上": 1, "下": -1, "様子見": 0}[BH.bar_cols(d, T, sg)["k08_h4_flow"]]
    h4 = o["h4"] if not (flow == -sg and o["h4"]["ans"] != NA) else dict(use=False, ans=NA, lo=None, hi=None)
    L = m.lines4(d, T); LD = m.linesD(d, T)
    alive = sorted({round(v, 3) for v, s, q in L if not m.broken(d, T, "H4", v, s, q)}); aliveD = {round(v, 3) for v, s, q in LD if not m.broken(d, T, "D", v, s, q)}
    ok4 = k["ok"] + k.get("far", [])
    roles4 = [x for x in (m.hits_role(o, sg, dict(K36_turn=OK, band_tf=t, band_lo=l, band_hi=h)) for t, l, h in ok4) if x]
    hit4 = [v for v in alive if m.reach(o, sg, v)]
    once = [v for v, s, q in L if m.once(d, T, sg, v, s, q) and m.reach(o, sg, round(v, 3))] + [v for v, s, q in LD if m.once(d, T, sg, v, s, q, "D") and m.reach(o, sg, round(v, 3))]
    newD = [v for n, v in o["old_hit"] if n == m.LD and v in aliveD]; hitR = [x for x in role if RD.reach_band(o, sg, x["lo"], x["hi"])]
    k09 = OK if (h4["ans"] == OK or o["d"]["ans"] == OK or hit4 or roles4 or newD or hitR or once) else NG
    once_l = sorted({(round(v, 3), tf) for tf, ls in (("H4", L), ("D", LD)) for v, s, q in ls if m.once(d, T, sg, v, s, q, tf)})
    Z = []
    if o["h4"]["use"] and h4["ans"] != NA: Z.append((o["h4"]["lo"], o["h4"]["hi"], m.B4, None))
    if o["d"]["use"]: Z.append((o["d"]["lo"], o["d"]["hi"], m.BDAY, None))
    Z += [(v - .03, v + .03, m.L4, v) for v in alive] + [(l - .03, h + .03, "役割が変わった4時間足の線", None) for t, l, h in ok4 if t == "H4"]
    Z += [(v - .03, v + .03, "日足の山谷", v) for v in o["daily"] if v in aliveD] + [(v - .03, v + .03, m.L4 if tf == "H4" else "日足の山谷", v) for v, tf in once_l]
    Z += [(x["lo"], x["hi"], "日足の役割が変わった帯", None) for x in role]
    pb = m.pull_bars(d, r, starts.get(i), FG.I)
    ev = next((c.cell_contents for c in (m.k40_eval.__closure__ or ()) if getattr(c.cell_contents, "__name__", "") == "k40_eval"), m.k40_eval)   # 手順GB4 の足の控え(足の時刻だけが鍵)を通さない: 裏返した世界に元の足が混ざる
    k40 = WAIT if pb is None or not starts.get(i) else ev(d, r, [(e, tf, G4.exact_bar(x, d, tf)) for e, tf, x in pb], Z, FG.I, kind36=True)["ans"]
    fib = h4["ans"] == OK and o.get("_A") is not None and h4.get("dist", 1e9) <= o["_A"] + 1e-9
    return dict(k36=k["K36_turn"], n=k["n_band"], ok=sorted(k["ok"]), far=sorted(k.get("far", [])), top=(k["band_tf"], k["band_lo"], k["band_hi"]),
                role=sorted((round(x["lo"], 3), round(x["hi"], 3)) for x in role), k31=h4["ans"], band=None if h4["lo"] is None else (round(h4["lo"], 3), round(h4["hi"], 3)),
                k08=word, k09=k09, k40=k40, dist=h4.get("dist"))


def mirror(n0, n1):
    use("both"); m = g.gb4(g.use("both")); RD = _load("gb7rd", "step_gb4_roleD.py"); N = m._load("gb7ea", "step_ea_k36.py"); m.k36_wrap(N); KA = m.K36All(N)
    BH = _load("gb7mbh", "step_bh_table.py"); FG = m._load("gb7fg", "step_fg_k40.py"); G4 = g.G5.G4; starts = m.k24_starts()[0]
    EA = g.G5.rd0("step_ea_axes.csv.gz").set_index("id"); S12 = g.G5.rd0("step_fs12_cols.csv.gz").set_index("id")
    d0 = m.G.data(); d1 = flip_data(d0); M = {r["id"]: r for r in rows()}
    p = ROOT / "mirror.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    P = lambda v: "" if v in ("", None) else str(round(300 - float(v), 3))
    for i in scenes()[int(n0):int(n1)]:
        if i in got: continue
        if time.time() - T0 > 50: break
        r = M[i]; r2 = dict(r, 向き="売り" if r["向き"] == "買い" else "買い", 入る値段=P(r["入る値段"]), 損切り=P(r.get("損切り", "")), 利確=P(r.get("利確", "")))
        A = float(EA.at[i, "atr_h1_pips"]) if i in EA.index and EA.at[i, "atr_h1_pips"] else None
        pat = S12.at[i, "K33_main"] == OK and S12.at[i, "軸_型の近さ"] == OK; res = []
        for d, rr in ((d0, r), (d1, r2)):
            x = parts(m, RD, KA, BH, FG, G4, d, rr, starts)
            fib = x["k31"] == OK and A is not None and x["dist"] is not None and float(x["dist"]) <= A + 1e-9
            px = float(rr["入る値段"]); tf, lo, hi = x["top"]
            flip = x["k36"] == OK and A is not None and lo != "" and round(100 * max(float(lo) - px, px - float(hi), 0.0), 1) <= A + 1e-9
            n = [fib, pat, flip].count(True); x.update(k30=OK if n >= 2 else NG, k29=OK if n == 3 else NG); res.append(x)
        got[i] = res
    p.write_bytes(pickle.dumps(got)); print("鏡", len(got), "/", len(scenes()), flush=True)


def mirsum():
    got = pickle.loads((ROOT / "mirror.pkl").read_bytes()); X = frame(TAB / "step_gb7_cols.csv.gz").set_index("id")
    fl = lambda b: None if b is None else (round(300 - b[1], 3), round(300 - b[0], 3))
    fz = lambda L: sorted((t, *fl((l, h))) for t, l, h in L)
    near = lambda a, b: (a is None and b is None) or (a is not None and b is not None and all(abs(float(p) - float(q)) < 2e-3 for p, q in zip(a, b)))
    bad = {}
    for i, (a, b) in got.items():
        c = [k for k in ("k36", "n", "k31", "k08", "k09", "k40", "k29", "k30") if a[k] != b[k]]
        for k in ("ok", "far"):
            u, v = fz(a[k]), b[k]
            if not (len(u) == len(v) and all(p[0] == q[0] and near(p[1:], q[1:]) for p, q in zip(u, sorted(v)))): c.append(k)
        if not (len(a["role"]) == len(b["role"]) and all(near(p, q) for p, q in zip(sorted(map(fl, a["role"])), b["role"]))): c.append("role")
        if not near(fl(a["band"]), b["band"]): c.append("band31")
        t = (a["top"][1], a["top"][2]); u = (b["top"][1], b["top"][2])
        if not near(None if t[0] == "" else fl((float(t[0]), float(t[1]))), None if u[0] == "" else (float(u[0]), float(u[1]))): c.append("band36")
        for k in c: bad.setdefault(k, []).append(i)
    print("鏡", len(got), "場面。違い", {k: (len(v), v[:3]) for k, v in bad.items()} or 0)
    col = dict(k36="K36_新", k31="K31_新", k08="K08_新", k09="K09_新", k40="K40_新", k29="K29_新", k30="K30_新")
    print("表を通さない計算と gb7 の表(元の向き)の違い", {c: sum(a[k] != X.at[i, c] for i, (a, _b) in got.items()) for k, c in col.items()})


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
