"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR8 の表(決め 87):K43 の戻りの深さ
=(抜けた後の一番先。抜けの始まりから入る直前の戻りの始まりの前まで)−(入る直前の戻りの始まりから返した足までの一番深い所)÷ 場面の足の普段の値幅。
返した足・回数 1〜2 回・0.3〜1.0 本分・まだ は step_fr6/fr7 と同じ。比べる列:1 回目の戻り(step_fr7_cols の答え)と、前の戻りの後から。勝ち負けは読まない。入る時刻より後の足は使わない。
python3 -B step_fr8_cols.py part 秒 / table / check 秒 / blind / mirror   (途中の物は scratch に置く)"""
import gzip, hashlib, importlib.util, pickle, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/bi_fr8c"); W.mkdir(parents=True, exist_ok=True)


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F7 = L("fr8c_f7", "step_fr7_cols.py"); F = F7.F
np, pd, rd, ns, F5, OK, NG, WAIT, EPS = F7.np, F7.pd, F7.rd, F7.ns, F7.F5, F7.OK, F7.NG, F7.WAIT, F7.EPS
TAB = H / "tables/step_fr8_cols.csv.gz"
NEW = ("K43_1回目の戻り", "K43_1回目の深さ", "K43_前の戻りの後から", "K43_前の戻りの後からの深さ")


def measure(E, p, which):  # K43
    """which = "main"(決め 87:抜けた後の一番先から入る直前の戻りまで)/ "first"(1 回目の戻り)/ "prev"(前の戻りの後から)。戻りが無ければ None。"""
    if not p["runs"]: return None
    b = E["J"].b5; c, h, l, end = b["c"], b["h"], b["l"], b["end"]; sg, brk, n, runs = p["sg"], p["brk"], p["n"], p["runs"]; d = E["C"]["d"]
    far, near = (h, l) if sg > 0 else (l, h)
    t0 = p["q"][0] if which == "first" else runs[-1][0]
    frm = runs[-2][1] if which == "prev" and len(runs) > 1 else brk
    back = next((j for j in range(t0 + 1, n) if sg * c[j] > sg * far[j - 1] + EPS), n - 1)
    peak = frm + int(np.argmax(sg * far[frm:t0])); deep = t0 + int(np.argmin(sg * near[t0:back + 1])); tf = F.scene_tf(E, p["r"]["id"])
    atr = float(F5.read.atr_i(d, tf, d.n_at(tf, end[back]) - 1 - d.off.get(tf, 0))); depth = round(float(sg * (far[peak] - near[deep])) / atr, 2)
    ans = OK if 1 <= len(runs) <= 2 and 0.3 - EPS <= depth <= 1.0 + EPS else NG
    return dict(ans=ans, depth=depth, peak=peak, peak_px=float(far[peak]), deep=deep, deep_px=float(near[deep]), back=back, t0=t0, atr=atr, tf=tf)


def row(E, i):
    p = F7.core(E, i); m = {k: measure(E, p, k) for k in ("main", "first", "prev")}
    o = dict(回数=len(p["runs"]))
    for k, v in m.items(): o[k] = (v["ans"], str(v["depth"])) if v else (WAIT, "")
    o["from"] = F.jt(E, p["runs"][-1][0]) if p["runs"] else ""
    return o


def part(sec):
    E = F7.env(); p = W / "part.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    t = time.time()
    for i in E["M"].index:
        if i in done: continue
        if time.time() - t > float(sec): break
        done[i] = row(E, i)
    p.write_bytes(pickle.dumps(done)); print("済", len(done), "/", len(E["M"]))


def table():
    done = pickle.loads((W / "part.pkl").read_bytes()); old = rd("step_fr7_cols.csv.gz").fillna(""); X = old.copy(); assert len(done) == len(X)
    for c in NEW: X[c] = ""
    for n, x in old.iterrows():
        o = done[x.id]; k = o["回数"]
        assert int(x.K43_回数) == k and x.K43_深さ == o["first"][1] and x.K43 == o["first"][0], (x.id, x.K43, x.K43_深さ, o)          # 今の表 = 前の測り方
        for c, v in zip(NEW, (x.K43, x.K43_深さ, *o["prev"])): X.at[n, c] = v
        if k <= 1: assert o["main"] == o["first"] == o["prev"], (x.id, o); continue          # 0〜1 回は文も替えない
        ans, depth = o["main"]
        X.at[n, "K43"], X.at[n, "K43_深さ"] = ans, depth
        X.at[n, "K43_理由"] = f"線の帯へ戻った回数 {k} 回(1〜2 回)・抜けた後の一番先から入る直前の戻り({o['from']} 日本時間から)で返すまでの深さ {depth} 本分(場面の足の普段の幅の 0.3〜1.0) → {ans}"
    same = [c for c in old.columns if c not in ("K43", "K43_理由", "K43_深さ")]
    assert (X[same].values == old[same].values).all() and list(X.columns) == list(old.columns) + list(NEW)
    line = L("fr8c_marks", "step_marks.py").write_head(H / "tables", [("step_gb2_cols", F.GB2_COLS), ("step_gb5_cols", ["K40_新", "K40_足の時刻", "K40_足の分足"]), ("step_fr7_cols", list(old.columns))])
    head = "# 実験・観測専用。勝ち負けは読んでいない。手順FR8(決め 87):K43 の深さは抜けた後の一番先から入る直前の戻りで返すまで。K43・K43_理由・K43_深さ だけ step_fr7_cols から替えた。K43_1回目の… = 前の答え、K43_前の戻りの後から… = 比べる列。作り方 code/step_fr8_cols.py\n"
    TAB.write_bytes(gzip.compress((line + "\n" + head + X.to_csv(index=False)).encode(), mtime=0))
    main = rd("step_dw7_main.csv.gz").set_index("id")["組_合わせ"].reindex(X.id).values
    print(len(X), "行 指紋", hashlib.sha256(TAB.read_bytes()).hexdigest()[:16])
    for name, q in (("主", main == "主"), ("主以外", main != "主")):
        ch = (X.K43 != old.K43) & q
        print(name, "K43 替わる", int(ch.sum()), pd.Series([f"{a}→{b}" for a, b in zip(old.K43[ch], X.K43[ch])], dtype=str).value_counts().to_dict(),
              "| 深さ替わる", int(((X.K43_深さ != old.K43_深さ) & q).sum()), "| 2 回以上の行", int((q & (X.K43_回数.astype(int) > 1)).sum()),
              "| 前の戻りの後から版と違う", int(((X.K43 != X["K43_前の戻りの後から"]) & q).sum()))


def text_only(E, i):
    """決め 87 と決め 64 の文だけから書いた別の作り方。足を 1 本ずつ読む。線の値と帯の幅だけ借りる。-> (答え, 深さ, 回数)"""
    J, br = E["J"], E["br"]; b = J.b5; end = b["end"]; r = E["M"].loc[i]; s = 1 if r["向き"] == "買い" else -1
    T = ns(r["入る時刻_utc"][:16]); line = F.line_for(E, i, s); w = F5.band(E["C"], "M5" if br.at[i, "線の種類"] == "水平" else br.at[i, "線の足"], T)
    j0 = int(np.searchsorted(end, ns(br.at[i, "抜けの始まり"])))
    # 買いにそろえた値段(売りは符号を替える)
    top = lambda j: float(b["h"][j]) if s > 0 else -float(b["l"][j])
    bot = lambda j: float(b["l"][j]) if s > 0 else -float(b["h"][j])
    cl = lambda j: s * float(b["c"][j]); ln = lambda j: s * line(j)
    armed = False; confirmed = None; away = False; groups = []; prev_touch = False; j = j0
    while j < len(end) and end[j] <= T:
        if confirmed is None:
            if armed and cl(j) - cl(j - 1) > EPS: confirmed = j
            armed = confirmed is None and cl(j) - ln(j) >= 0.3 * float(b["w"][j]) - EPS
        touch = confirmed is not None and away and j > confirmed and bot(j) <= ln(j) + w + EPS and top(j) >= ln(j) - w - EPS
        if touch:
            if prev_touch: groups[-1][1] = j
            else: groups.append([j, j])
        prev_touch = touch
        if confirmed is not None and cl(j) - ln(j) > w + EPS: away = True          # この後の足から戻りを数える
        j += 1
    if not groups: return WAIT, "", 0
    start = groups[-1][0]
    high = max(top(m) for m in range(j0, start)); low = bot(start); m = start
    while m + 1 < j:
        m += 1; low = min(low, bot(m))
        if cl(m) > top(m - 1) + EPS: break
    d = E["C"]["d"]; tf = F.scene_tf(E, i)
    atr = float(F5.read.atr_i(d, tf, d.n_at(tf, end[m]) - 1 - d.off.get(tf, 0))); depth = round((high - low) / atr, 2)
    return (OK if len(groups) <= 2 and 0.3 - EPS <= depth <= 1.0 + EPS else NG), str(depth), len(groups)


def check(sec):
    E = F7.env(); p = W / "alt.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    t = time.time()
    for i in E["M"].index:
        if i in done: continue
        if time.time() - t > float(sec): break
        done[i] = text_only(E, i)
    p.write_bytes(pickle.dumps(done))
    if len(done) < len(E["M"]): print("済", len(done), "/", len(E["M"])); return
    X = rd(TAB.name).fillna("").set_index("id")
    bad = [(i, X.at[i, "K43"], X.at[i, "K43_深さ"], v) for i, v in done.items() if (X.at[i, "K43"], X.at[i, "K43_深さ"], int(X.at[i, "K43_回数"])) != v]
    print("文だけから作り直して違う行", len(bad), "/", len(done), bad[:8])


def sample(E, sell=False, k=40):
    X = rd(TAB.name).fillna("")
    q = X[(X.K43_回数.astype(int) > 1) & ((X.向き == "売り") if sell else True)]
    return sorted(q.id, key=lambda i: hashlib.sha256(("fr8c|" + i).encode()).hexdigest())[:k]


def blind():
    E = F7.env(); J, d = E["J"], E["C"]["d"]; rows = sample(E)

    def run(back):
        bad, hit = [], 0
        for i in rows:
            T = ns(E["M"].at[i, "入る時刻_utc"][:16]) - np.timedelta64(back, "m"); want = row(E, i); undo = []

            def spoil(a, e):
                n = min(len(a), len(e)); m = np.flatnonzero(np.asarray(e)[:n] > T); v = np.array(a, copy=True); v[m] = 500.0 + np.arange(len(m)) % 7; return v
            for tf in list(d.arr):
                q = d.arr[tf]; new = [spoil(a, d.end[tf]) for a in q]; d.arr[tf] = type(q)(new) if isinstance(q, (tuple, list)) else np.array(new); undo.append((d.arr, tf, q))
            for c in "ohlc": undo.append((J.b5, c, J.b5[c])); J.b5[c] = spoil(J.b5[c], J.b5["end"])
            try: got = row(E, i); diff = [] if got == want else [(i, want["main"], got["main"])]
            except Exception as ex: diff = [(i, type(ex).__name__)]
            finally:
                for box, key, v in reversed(undo): box[key] = v
            bad += diff; hit += bool(diff)
        return bad, hit
    bad, _ = run(0); _, hit = run(60)
    print("後の足をでたらめに替えた", len(rows), "行 違い", len(bad), bad[:5], "| 1 時間前から替えると変わる行", hit)


def mirror():
    """売りの行の値段を逆さ(-値段)にして買いにする。答え・深さ・回数が同じになるか。"""
    E = F7.env(); J = E["J"]; rows = sample(E, sell=True); real = F.line_for; bad = []
    for i in rows:
        want = row(E, i); b = dict(J.b5)
        J.b5.update(o=-b["o"], h=-b["l"], l=-b["h"], c=-b["c"]); E["M"].at[i, "向き"] = "買い"

        def flipped(EE, ii, sg):
            f = real(EE, ii, -sg); return lambda j: -f(j)
        F.line_for = flipped
        try: got = row(E, i)
        finally:
            J.b5.update(b); E["M"].at[i, "向き"] = "売り"; F.line_for = real
        if got != want: bad.append((i, want, got))
    print("売りの鏡", len(rows), "行 違い", len(bad), bad[:3])


if __name__ == "__main__":
    a = sys.argv[1:]; globals()[a[0]](*a[1:])
