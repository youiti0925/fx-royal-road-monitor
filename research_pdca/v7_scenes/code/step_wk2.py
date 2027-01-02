"""実験。観測専用 / READY通知不可 / 売買未使用。手順WK2(決め 76):片側の長いひげの足の受け入れる形を K40 の決まり 1 つにそろえる。
形 = ピンバー(ひげ ≧ 値幅A×0.5・実体の2倍以上・反対のひげの2倍以上)か、片側の長いひげ(ひげ > 実体・ひげ ≧ A×0.5・反対側は「実体より長くて A×0.5 以上」ではない)。
長短の比べは 0.0001 円の整数(決め 52)。当てる所:K24 のピンバー、K41 のひげの足、逆向きの足の逆のひげ、K42_戻りの後 の「逆の長いひげなし」。
K24 の「帯の外で閉じたひげの足」・大きい足・包み足・はらみ足は変えない。前の答え = step_wk1_cols。勝ち負けは読まない。入る時刻より後の足は使わない。
決め 85:どの形の足でも、終値がその時の線から入る向きと逆の側へ帯の幅より外にある足は、反転の足に数えない(次の足を見る)。当てる所:K24 と、K40 の足を使わない行の K41。K40 は変えない。
K41 が読む K40 の表の名前は step_ck_swap.GB。下書きで試す時は環境変数 WK2_GB に表の道を入れる。
python3 -B step_wk2.py part 秒 / table / check 秒 / blind / bars / osc / diff3   (表は scratch に書く)"""
import gzip, hashlib, importlib.util, os, pickle, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/bi_wk2"); W.mkdir(parents=True, exist_ok=True)


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


W1 = L("wk2_w1", "step_wk1.py"); F7, F = W1.F7, W1.F
np, pd, rd, ns, OK, NG, WAIT, EPS, px, wick = W1.np, W1.pd, W1.rd, W1.ns, W1.OK, W1.NG, W1.WAIT, W1.EPS, W1.px, W1.wick
SWAP = L("wk2_swap", "step_ck_swap.py")
GB = os.environ.get("WK2_GB") or str(H / "tables" / f"{SWAP.GB}.csv.gz")      # K40 の表(絶対の道)
GBNAME = Path(GB).name.split(".")[0]
TAG = "" if GB == str(H / "tables/step_gb4_cols.csv.gz") else "_" + hashlib.sha256(Path(GB).read_bytes()).hexdigest()[:8]
OUT = W / f"step_wk2_cols{TAG}_85.csv.gz"; PART = W / f"part{TAG}_85.pkl"; ALT = W / f"alt{TAG}_85.pkl"


def far(c, line, w, sg):
    """決め 85:終値が線から入る向きと逆の側へ、帯の幅より外。"""
    return sg * (float(c) - line) < -w - 1e-9


def shape(o, h, l, c, A, side):
    """side > 0 下ひげ / < 0 上ひげ。-> "pin" / "one" / None"""
    w, other, b, half = wick(o, h, l, c, side), wick(o, h, l, c, -side), abs(px(c) - px(o)), 0.5 * float(A) * 10000 - 1e-6
    if w >= half and w >= 2 * b and w >= 2 * other: return "pin"
    return "one" if w > b and w >= half and not (other > b and other >= half) else None


def signs_from(J, sg, line, w, start, n, tset):
    """step_fd_cols.signs_from の ピンバー("p")の行だけ決め 76 の形にする。2 倍に足りない物は "q"(片側の長いひげ)。"""
    b = J.b5; c, op, h, l = b["c"], b["o"], b["h"], b["l"]; near = l if sg > 0 else h; out = []
    for j in range(start, n):
        body = abs(c[j] - op[j]); wk = min(op[j], c[j]) - l[j] if sg > 0 else h[j] - max(op[j], c[j])
        if sg * (near[j] - line(j)) <= w + EPS and sg * (c[j] - line(j)) > w + EPS and wk > EPS and wk >= 0.5 * body - EPS: out.append((j, "a"))
        if j in tset:
            s = shape(op[j], h[j], l[j], c[j], J.atr[j], sg)
            if s: out.append((j, "p" if s == "pin" else "q"))
        k = J.candle(j)
        if k["engulf"] == sg: out.append((j, "b"))
        if k["colour"] == sg and k["body"] >= 2 - EPS: out.append((j, "c"))
    return [x for x in out if not far(c[x[0]], line(x[0]), w, sg)]          # 決め 85


def against(E, T, sg, floor):
    d = E["V"]; k = W1.I._last5(dict(R=dict(T=str(T)[:19]), d=d, sg=sg))
    j = d.n_at("M5", np.datetime64(T[:16], "ns")) - 1; o, h, l, c = (float(d.arr["M5"][q][j]) for q in range(4))
    A = k["atr_pips"] / 100; iw = wick(o, h, l, c, -sg); r = iw / (A * 10000); head = f"入る直前の 5 分足 {str(d.end['M5'][j])[:16]}(UTC):"
    if k["colour"] not in (sg, 0) and float(f"{k['body']:.2f}") >= 1.0: return "有", head + f"入る向きと逆の大きい足(実体 {k['body']:.2f} 本分)", r, iw / 100
    s = shape(o, h, l, c, A, -sg); size = f"{iw / 100:.1f} pips({r:.2f} 本分)"
    if s: return "有", head + ("逆向きのピンバー " if s == "pin" else "逆向きの片側の長いひげ ") + size, r, iw / 100
    if iw > abs(px(c) - px(o)):
        why = f"0.5 本分に足りない" if iw < 0.5 * A * 10000 - 1e-6 else "反対側のひげも長い"
        return "無し", head + f"逆向きのひげは実体より長いが {size} で、{why}", r, iw / 100
    return "無し", head + "逆の大きい足でも、逆向きの片側の長いひげでもない", r, iw / 100


def after_return(E, p, o_start):
    if not o_start: return WAIT
    d = E["V"]; s = int(np.searchsorted(d.end["M5"], ns(o_start))); n = d.n_at("M5", p["T"]); assert str(d.end["M5"][s])[:16] == o_start and s < n; sg = p["sg"]
    for j, k in zip(range(s, n), W1.I._m5(dict(d=d), s, n)):
        o, h, l, c = (float(d.arr["M5"][q][j]) for q in range(4))
        if k["colour"] == sg and k["body"] >= 1.0 - 1e-9 and not wick(o, h, l, c, -sg) > abs(px(c) - px(o)): return OK
    return NG


def env():
    E = W1.env()
    if "wk2" not in E:
        FD = E["FD"]; Base = type(E["bars"]); cd = E["bars"]
        E["old_signs"] = FD.signs_from; E["wk1"] = (W1.against, W1.after_return); FD.KIND["q"] = "片側の長いひげ"

        class B3(Base):
            rule = True
            scene = None          # 決め 85:K40 の足を使わない行の (線, 帯の幅)

            def shapes(self, tf, j, sg):
                if not self.rule: return super().shapes(tf, j, sg)
                raw, ratio = FD.Bars.shapes(self, tf, j, sg)
                df, atr = self.tf(tf); o, h, l, c = (float(df[q].iat[j]) for q in "ohlc")
                if self.scene:
                    line, w = self.scene; end = E["J"].b5["end"]; t = E["V"].end[tf][j]; k = int(np.searchsorted(end, t)); assert end[k] == t
                    if far(c, line(k), w, sg): return [], ratio
                s = shape(o, h, l, c, float(atr[j]), sg); side = "下" if sg > 0 else "上"
                head = [f"{side}ヒゲピンバー"] if s == "pin" else [f"片側の長い{side}ヒゲ"] if s else []
                self.seen.append((tf, j, wick(o, h, l, c, sg), wick(o, h, l, c, sg) / (float(atr[j]) * 10000)))
                return head + [x for x in raw if "ヒゲ" not in x], ratio
        cd.__class__ = B3; E["wk2"] = True
        E["src_wk1"] = E["src"]; E["src_new"] = F7.k40(GB)              # wk1 は step_wk1.py の F7.GB
    return E


def one(E, i, rule=True, check=True):  # K24 K41
    FD = E["FD"]; FD.signs_from = signs_from if rule else E["old_signs"]; E["bars"].rule = rule
    E["src"] = E["src_new"] if rule else E["src_wk1"]          # 決めを外す時は wk1 と同じ K40
    W1.against, W1.after_return = (against, after_return) if rule else E["wk1"]
    E["bars"].scene = None
    if rule and E["src"].at[i, "K40_side"] != OK:
        p = F7.core(E, i); E["bars"].scene = (p["line"], p["w"])
    o = W1.one(E, i, check=check)
    E["bars"].scene = None
    if rule and o["K24_時刻"] and ("ピンバー" in o["K24_足"] or "片側の長いひげ" in o["K24_足"]):          # 十字の印はどちらの名前でも同じ式(受け入れる形は 1 つ)
        b = E["J"].b5; j = int(np.searchsorted(b["end"], ns(o["K24_時刻"]))); op, h, l, c = (float(b[k][j]) for k in "ohlc")
        o["K24_cross"] = OK if min(min(op, c) - l, h - max(op, c)) > abs(c - op) + EPS else NG
    return o


def part(sec):
    E = env(); p = PART; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    old = rd("step_wk1_cols.csv.gz").set_index("id"); t = time.time()
    for i in E["X7"].index:
        if i in done: continue
        if time.time() - t > float(sec): break
        a = one(E, i); b = one(E, i, False)              # 決めを外すと wk1 の表と同じ
        bad = [k for k in old.columns if k in b and str(b[k] or "") != old.at[i, k]]
        a["_off"] = bad; done[i] = a
    p.write_bytes(pickle.dumps(done)); print("済", len(done), "/", len(E["X7"]), flush=True)


def table():
    done = pickle.loads(PART.read_bytes()); old = rd("step_wk1_cols.csv.gz"); assert len(done) == len(old) == 2892
    off = {i: v["_off"] for i, v in done.items() if v["_off"]}; print("決めを外した作り直しと wk1 の違い", len(off), list(off.items())[:6])
    X = old.copy().set_index("id")
    for c in ("K24", "K41", "逆向きの足", "K42_戻りの後"): X[c + "_前"] = X[c]
    for i in X.index:
        for c in ("K24", "K24_理由", "K24_足", "K24_時刻", "K24_cross", "K24_はらみ足だけで○", "K24_ひげで落とした足", "K41", "K41_理由", "K41_name", "K41_足の時刻", "逆向きの足", "逆向きの足_理由", "K42_戻りの後"):
            X.at[i, c] = done[i].get(c, "") or ""
    X["逆向きの足_新"] = X["逆向きの足"]; X = X.reset_index()
    line = L("wk2_marks", "step_marks.py").write_head(H / "tables", [("step_wk1_cols", list(old.columns[1:])), ("step_fr7_cols", ["戻りの始まり", "確かめた足", "抜けの始まり"] if "抜けの始まり" in rd("step_fr7_cols.csv.gz").columns else ["戻りの始まり", "確かめた足"])])
    gbc = ["K40_新", "K40_足の時刻", "K40_足の分足"]; line += f" {GBNAME}[{','.join(gbc)}]={L('wk2_marks2', 'step_marks.py').mark(GB, gbc)}"
    head = line + f" / K41 が読んだ K40 = {GBNAME}。実験・観測専用。勝ち負けは読んでいない。手順WK2(決め 76・85)。_前 = step_wk1_cols の答え。_下限なし の列は wk1 のまま。作り方 code/step_wk2.py\n"
    OUT.write_bytes(gzip.compress((head + X.fillna("").to_csv(index=False)).encode(), mtime=0)); print(len(X), "行", OUT)
    for name, q in (("全部", X), ("主", X[X.組 == "主"])):
        for c in ("K24", "K41", "逆向きの足", "K42_戻りの後"):
            ch = q[q[c] != q[c + "_前"]]
            print(name, len(q), c, "替わる", len(ch), pd.Series([f"{s} {a}→{b}" for s, a, b in zip(ch.向き, ch[c + "_前"], ch[c])], dtype=str).value_counts().to_dict())
        a = q[(q.K24 == OK) & q.K24_足.str.contains("帯の外で閉じたひげの足")]
        print(name, "K24 ○", int((q.K24 == OK).sum()), "うち返した足の名前に「帯の外で閉じたひげの足」", len(a), "前も今も○でこの名前", int((a.K24_前 == OK).sum()),
              "| ○のままで足・時刻が替わる", int(((q.K24 == OK) & (q.K24_前 == OK) & ((q.K24_時刻 != old.set_index("id").K24_時刻.reindex(q.id).values) | (q.K24_足 != old.set_index("id").K24_足.reindex(q.id).values))).sum()),
              "| K24_cross 替わる", int((q.K24_cross != old.set_index("id").K24_cross.reindex(q.id).values).sum()))


# ---- 別の書き方 ----
def kind(o, h, l, c, A, side):
    o, h, l, c = (round(float(v) * 10000) for v in (o, h, l, c)); top, bot = max(o, c), min(o, c); body = top - bot
    mine, yours = (bot - l, h - top) if side > 0 else (h - top, bot - l); need = float(A) * 5000
    long_ = lambda v: v > body and v + 1e-6 >= need
    if mine + 1e-6 >= need and mine >= body * 2 and mine >= yours * 2: return "pin"
    return "one" if long_(mine) and not long_(yours) else ""


def check(sec):
    E = env(); p = ALT; done = pickle.loads(p.read_bytes()) if p.exists() else {}; X = rd(str(OUT)).set_index("id"); J, d = E["J"], E["V"]
    E["src"] = E["src_new"]; b = J.b5; O, Hi, Lo, C, end = b["o"], b["h"], b["l"], b["c"], b["end"]; G = E["src"]; t = time.time()

    def feats(tf, j, sg):
        o, h, l, c = (d.arr[tf][q] for q in range(4)); A = float(E["bars"].tf(tf)[1][j]); body = abs(c[j] - o[j]); pbody = abs(c[j - 1] - o[j - 1]); col = int(c[j] > o[j]) - int(c[j] < o[j]); pcol = int(c[j - 1] > o[j - 1]) - int(c[j - 1] < o[j - 1])
        eng = col == sg and pcol == -sg and max(o[j], c[j]) >= max(o[j - 1], c[j - 1]) - 1e-9 and min(o[j], c[j]) <= min(o[j - 1], c[j - 1]) + 1e-9 and body > pbody and body >= .5 * A - 1e-9
        har = col == sg and h[j] <= max(o[j - 1], c[j - 1]) + 1e-9 and l[j] >= min(o[j - 1], c[j - 1]) - 1e-9
        return kind(o[j], h[j], l[j], c[j], A, sg), eng, har, col == sg and body >= 2 * A, col, body / A

    def one_(i):
        r = E["M"].loc[i]; sg = 1 if r["向き"] == "買い" else -1; T = ns(r["入る時刻_utc"][:16]); n = int((end <= T).sum()); x = X.loc[i]
        a = F7.one_alt(E, i); k24 = WAIT; hits = []; start = None; nd = int((d.end["M5"] <= T).sum()); sd = None
        if a["戻りの始まり"]:
            start = int(np.searchsorted(end, ns(a["戻りの始まり"]))); sd = int(np.searchsorted(d.end["M5"], ns(a["戻りの始まり"]))); line = F.line_for(E, i, sg); br = E["br"]; w = F7.F5.band(E["C"], "M5" if br.at[i, "線の種類"] == "水平" else br.at[i, "線の足"], T); k24 = NG
            for m in range(start, n):
                o, h, l, c, v, atr = O[m], Hi[m], Lo[m], C[m], line(m), float(J.atr[m]); tail = (min(o, c) - l) if sg > 0 else (h - max(o, c)); near = l if sg > 0 else h
                out = sg * (near - v) <= w + EPS and sg * (c - v) > w + EPS; K = J.candle(m)
                got = []
                if out and tail > EPS and tail >= .5 * abs(c - o) - EPS and round(tail * 10000) + 1e-6 >= .5 * atr * 10000: got.append("帯の外")
                if Lo[m] <= v + w + EPS and Hi[m] >= v - w - EPS and kind(o, h, l, c, atr, sg): got.append("ひげ")
                if K["engulf"] == sg or (K["colour"] == sg and K["body"] >= 2 - EPS) or (out and K["inside"] and K["colour"] == sg): got.append("ほか")
                if got and not sg * (c - v) < -w - 1e-9:
                    k24 = OK; hits.append(m)
                    cross = "" if "ひげ" not in got else OK if min(min(o, c) - l, h - max(o, c)) > abs(c - o) + EPS else NG
                    break
        g = G.loc[i]
        if g["K40_side"] == OK:
            tf = {"5分足": "M5", "15分足": "M15"}[g["足の分足"]]; js = [int(np.searchsorted(d.end[tf], ns(g["足の時刻"])))]
        elif k24 == OK: tf, js = "M5", range(sd, nd)
        else: tf, js = "M5", [nd - 1]
        if g["K40_side"] != OK:          # 決め 85(別の書き方):線の値を足の終わりの時刻の 5 分足で読む
            lf = F.line_for(E, i, sg); br = E["br"]; ww = F7.F5.band(E["C"], "M5" if br.at[i, "線の種類"] == "水平" else br.at[i, "線の足"], T)
            js = [j for j in js if not sg * (float(d.arr[tf][3][j]) - lf(int(np.flatnonzero(end == d.end[tf][j])[0]))) < -ww - 1e-9]
        k41 = OK if any(any(feats(tf, j, sg)[:4]) for j in js) else NG
        f = feats("M5", nd - 1, -sg); A = float(d.X["atr"]["M5"][nd - 1]); o, h, l, c = (d.arr["M5"][q][nd - 1] for q in range(4))
        ag = "有" if (f[4] == -sg and float(f"{abs(c - o) / A:.2f}") >= 1.0) or kind(o, h, l, c, A, -sg) else "無し"
        k42 = WAIT
        if a["戻りの始まり"]:
            k42 = NG
            for j in range(sd, nd):
                o, h, l, c = (round(float(d.arr["M5"][q][j]) * 10000) for q in range(4))
                if (c - o) * sg > 0 and abs(c - o) / 10000 >= float(d.X["atr"]["M5"][j]) * (1 - 1e-9) and not ((h - max(o, c)) if sg > 0 else (min(o, c) - l)) > abs(c - o): k42 = OK
        got = dict(K24=k24, K41=k41, 逆向きの足=ag, K42_戻りの後=k42)
        bad = [k for k, v in got.items() if v != x[k]]
        if k24 == OK and X.at[i, "K24_時刻"] != F.stamp(E, hits[0]): bad.append("K24_時刻")
        if k24 == OK and cross and X.at[i, "K24_cross"] != cross: bad.append("K24_cross")
        if k24 == OK and not cross and X.at[i, "K24_cross"] == OK: bad.append("K24_cross")
        return bad
    for i in E["X7"].index:
        if i in done: continue
        if time.time() - t > float(sec): break
        done[i] = one_(i)
    p.write_bytes(pickle.dumps(done))
    if len(done) < len(E["X7"]): print("済", len(done), "/", len(E["X7"])); return
    bad = {i: v for i, v in done.items() if v}; print("別の書き方と違う行", len(bad), list(bad.items())[:8])


def diff3():
    """K41・K24_cross が wk1 と、gb4 で作った wk2 から何行替わるか。"""
    X = rd(str(OUT)).set_index("id")
    for old, name in ((rd("step_wk1_cols.csv.gz"), "wk1"), (rd(str(W / "step_wk2_cols.csv.gz")), "wk2(gb4)")):
        O = old.set_index("id").loc[X.index]
        for c in ("K41", "K24_cross"):
            m = X[c] != O[c]
            for g, q in (("全部", m), ("主", m & (X.組 == "主"))):
                print(name, "比", c, g, int(q.sum()), pd.Series([f"{a or '空'}→{b or '空'}" for a, b in zip(O[c][q], X[c][q])], dtype=str).value_counts().to_dict())


def blind():
    E = env(); X = rd(str(OUT)).set_index("id"); J = E["J"]; d = E["C"]["d"]
    order = sorted(X.index[X.組 != "比べる"], key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    rows = [i for i in order if X.at[i, "形"] == "e2" and X.at[i, "組"] == "主"][:30] + [i for i in order if X.at[i, "形"] == "c_cf"][:10]
    for t in ("M5", "M15"): E["bars"].tf(t)

    def poison(T):
        undo = []

        def bad(a, e):
            n = min(len(a), len(e)); m = np.flatnonzero(np.asarray(e)[:n] > T); v = np.array(a, copy=True); v[m] = 500.0 + np.arange(len(m)) % 7; return v
        for tf in list(d.arr):
            q = d.arr[tf]; e = d.end[tf]; new = [bad(a, e) for a in q]; d.arr[tf] = type(q)(new) if isinstance(q, (tuple, list)) else np.array(new); undo.append((d.arr, tf, q))
        for B in {id(x): x for x in [J.b5, *J.B.values()]}.values():
            for c in "ohlc": undo.append((B, c, B[c])); B[c] = bad(B[c], B["end"])
        for t in ("M5", "M15"):
            df = E["bars"].tf(t)[0]
            for c in "ohlc": undo.append((df, c, df[c].values.copy())); df[c] = bad(df[c].values, d.end[t])
        return undo
    keys = ("K24", "K24_時刻", "K24_cross", "K41", "K41_足の時刻", "K41_name", "逆向きの足", "K42_戻りの後")

    def run(back):
        bad_, hit = [], 0
        for i in rows:
            undo = poison(ns(X.at[i, "入る時刻_utc"]) - np.timedelta64(back, "m"))
            try: got = one(E, i, check=False); df_ = [(i, k, X.at[i, k], got[k]) for k in keys if X.at[i, k] != str(got[k] or "")]
            except Exception as ex: df_ = [(i, type(ex).__name__)]
            finally:
                for box, k, v in reversed(undo): box[k] = v
            bad_ += df_; hit += bool(df_)
        return bad_, hit
    bad_, _ = run(0); _, hit = run(60)
    print("後の足を替えた", len(rows), "行 違い", len(bad_), bad_[:6], "| 1 時間前から替えると変わる行", hit)


def bars():
    """K40(step_gb2.is_rev36)の小数の比べと、0.0001 円の整数の比べで、ひげの形の受け入れが違う足の数(全部の 5 分足・15 分足)。"""
    E = env(); d = E["V"]; C = W1.I.CANDLE
    for tf in ("M5", "M15"):
        o, h, l, c = d.arr[tf][:4]; A = np.asarray(d.X["atr"][tf]); off = d.off.get(tf, 0); X = pd.DataFrame(dict(o=o, h=h, l=l, c=c, t=d.end[tf])); n = 0; tot = 0
        for j in range(1, len(o)):
            if j - off < 0 or j - off >= len(A) or not A[j - off] > 0: continue
            a = float(A[j - off]); k = C.candle(X, j, {j: a}); tot += 1
            for sg in (1, -1):
                w, ot = (k["lw"], k["uw"]) if sg > 0 else (k["uw"], k["lw"])
                f = k["pin"] == sg or (w > k["body"] and w >= .5 and not (ot > k["body"] and ot >= .5))
                n += f != bool(shape(o[j], h[j], l[j], c[j], a, sg))
        print(tf, "足", tot, "向き 2 つで受け入れが違う数", n)


def osc():
    """step_ck_facts_all の オシレーター・K45の状態 を、決め 68 の場面の足(step_fa4_k14 の K14_足)で出し直して照らす。"""
    T2 = L("wk2_it2", "step_it2.py"); sp = importlib.util.spec_from_file_location("mi", H.parent / "missing_items/code/items.py"); MI = importlib.util.module_from_spec(sp); sp.loader.exec_module(MI)
    m = T2.m1_bid(); B = {tf: T2.closes(m, k) for tf, k in (("M5", 5), ("M15", 15))}
    foot = rd("step_fa4_k14.csv.gz").set_index("id").K14_足; F_ = rd("step_ck_facts_all.csv.gz").set_index("id"); bad = []; n = 0
    for r in rd("step_dw7_main.csv.gz").to_dict("records"):
        i = r["id"]; sg = 1 if r["向き"] == "買い" else -1; c = B[foot[i]]; c = c[c.index <= pd.Timestamp(r["入る時刻_utc"])].iloc[-1000:]; x = pd.DataFrame(dict(o=c, h=c, l=c, c=c))
        k = MI.k45(x, sg); st = k["n"]["状態"]; v = k["n"]["オシレーターの軸"]; n += 1
        new = (OK if v else NG) if v is not None else "分からない(まだ)" if st in ("不明", "スクイーズ") else "分からない(決まらない)"
        old = F_.at[i, "オシレーター"]
        if old != new or F_.at[i, "K45の状態"] != f"状態={st}": bad.append((i, r["組_合わせ"], old, new, F_.at[i, "K45の状態"], st))
    print("照らした行", n, "違う行", len(bad), bad[:10])


if __name__ == "__main__":
    W1.rd  # noqa
    a = sys.argv[1:]; globals()[a[0]](*a[1:])
