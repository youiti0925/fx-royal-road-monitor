"""実験。観測専用 / READY通知不可 / 売買未使用。手順DC: K57_fix・K52_fix・K17_start の列。勝ち負けは計算しない。行は減らさない。今の列は残す。
python -B step_dc_cols.py part I N / merge / cut / pics"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dc_cols")
OK, NG, NONE = "○", "×", "型が無い"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Y = _load("dccy", HERE / "code/step_cy_build.py"); B5 = _load("dcbc5", HERE / "code/step_bc5_table.py")
V, A, A3, AV, ST, read = Y.V, Y.A, Y.A3, Y.AV, Y.ST, Y.read
np, pd, rd, NS = Y.np, Y.pd, Y.rd, Y.NS
SMALL = "1時間足の小さい山谷"


def rows():
    X = rd("step_cy_trades.csv.gz"); X = X[X["数える組"] != "落ちた(数えない)"].copy()
    tf = {}
    for n in ("halfyear", "2y_extra"):
        t = rd(f"items45_{n}.csv.gz"); tf.update(zip(t.id, t.tf))
    sw = dict(zip(*[rd("step_cv_stops.csv.gz")[c] for c in ("id", "swing_t")]))
    st = dict(zip(*[rd("step_cv_stops.csv.gz")[c] for c in ("id", "stop_s6")]))
    B = rd("step_bl_tri.csv.gz").set_index("id")
    out = []
    for r in X.to_dict("records"):
        i, tri = r["id"], r["形"] == "c"
        q = dict(id=i, form=r["形"], sg=1 if r["向き"] == "買い" else -1, T=r["入る時刻_utc"], E=float(r["入る値段"]), stop=float(r["損切り"]), tp=float(r["利確"]),
                 kind=r["利確の種類"], K17=r["K17"], K17_text=r["K17_text"], tf=tf.get(i, ""))
        if tri:
            b = B.loc[i]; q.update(swing_t=b.c_stop_swing_t, line_px=float(b.c_line_px), height=float(b.height_pips), pattern=b["name"])
        else:
            assert abs(float(st[i]) - q["stop"]) < 1e-6, i
            q.update(swing_t=sw[i])
        out.append(q)
    return out


def wall_times(d, T, sg, tp, kind):
    """利確の値段と同じ壁を作り直して、確定した時刻(右側の足が閉じた時刻)を集める。-> {種類: 一番早い時刻}"""
    got = {}
    def put(src, t):
        if src not in got or t < got[src]: got[src] = t
    for tf, src in (("H1", "1時間足の山谷"), ("H4", "4時間足の山谷"), ("D", "日足の山谷"), ("H1", SMALL)):
        n = d.n_at(tf, T)
        if src == SMALL:
            P = A3.V.V6H.local(d, tf, sg > 0); P = P[(P >= max(n - 500, 0)) & (P <= n - 3)]; wing = 2
        else:
            wing = read.WING[tf]; P = np.array(sorted(read.pivots(d, tf)[0 if sg > 0 else 1]), int); P = P[(P <= n - 1 - wing)]
            if tf == "H4": P = P[P >= AV.start_of(d, tf, n)]
        P = np.asarray(P, int)
        for p in P[np.abs(np.round(d.arr[tf][1 if sg > 0 else 2][P], 3) - tp) < 6e-4]: put(src, d.end[tf][p + wing])
    for tf, name, k, last in (("D", "日足の山谷", 5, 800), ("W", "週足の山谷", 2, 200)):
        n = d.n_at(tf, T); a = max(0, n - last); o, h, l, c = (v[a:n] for v in d.arr[tf])
        for p, i in read.upper.pivots_k(pd.DataFrame(dict(o=o, h=h, l=l, c=c)), k):
            if abs(round(float(p), 3) - tp) < 6e-4: put(name, d.end[tf][a + i + k])
    if "1円のキリ番" in kind: put("1円のキリ番", T)
    return got


def one(d, q):
    T = np.datetime64(q["T"], "ns"); sg, E, tp = q["sg"], q["E"], q["tp"]
    kinds = q["kind"].split("・")
    o = dict(id=q["id"], 形=q["form"], K57_fix=OK if any(k != SMALL for k in kinds) else NG, 利確の壁の種類=q["kind"])
    # K23 の 4 条件(利確の値段・1時間足で数える = AI の仮)
    c5, info = B5.count5(d, T, "H1", tp, None, sg, "H1")
    s4 = B5.I.score4(d, T, "H1", tp); m = B5.N.measure(d, T, "H1", tp, sg, None); ball, _ = B5.T3.breaks_all(d, "H1", tp, m["C"])
    g = info[("1", "k05")][0]
    four = [bool(s4["f"][0]), len(g) >= 3, bool(s4["f"][2]), bool(ball < 3)]
    assert sum(four) == c5["n_1_k05"]
    o.update(K23_上で引ける=OK if four[0] else NG, K23_止め3回以上=OK if four[1] else NG, K23_キリ番=OK if four[2] else NG, K23_抜け3回未満=OK if four[3] else NG, K23_何個=sum(four), 止めの回数=len(g))
    # 値幅測定
    mm, how, height = None, NONE, ""
    if q["form"] == "c":
        base = q["line_px"]; height = q["height"]; mm, how = base + sg * height / 100, f"三角({q['pattern']})の一番広い縦幅を線の抜けた所に足す(AIの仮)"
    elif q["tf"]:
        nk = read.necks(d, T, q["tf"])["bottoms" if sg > 0 else "tops"]
        if nk["name"] != "なし" and nk.get("kind") == "成立" and nk.get("state") != "抜け失敗":
            ext = min(nk["a_px"], nk["b_px"]) if sg > 0 else max(nk["a_px"], nk["b_px"])
            if "三尊" not in nk["name"]: ext = (min if sg > 0 else max)(nk["a_px"], nk["b_px"])
            else: ext = head_of(d, T, q["tf"], sg, nk)
            height = round(100 * sg * (nk["neck_px"] - ext), 1); mm, how = nk["neck_px"] + sg * height / 100, f"首の型({nk['name']}・{q['tf']})の高さを首に足す"
    o.update(値幅測定の値段="" if mm is None else round(mm, 3), 値幅の高さ_pips=height, 値幅の作り方=how)
    o["利確と値幅測定"] = NONE if mm is None else "値幅測定は入る値段を過ぎている" if sg * (mm - E) <= 5e-4 else "同じ" if abs(tp - mm) < 5e-3 else "手前" if sg * (tp - mm) < 0 else "先"
    # K52
    end5 = d.end["M5"]; p = int(np.searchsorted(end5, np.datetime64(q["swing_t"], "ns"), "left")); assert end5[p] == np.datetime64(q["swing_t"], "ns"), q["id"]
    stop_t = end5[p + 2] if p + 2 < len(end5) else None
    got = wall_times(d, T, sg, tp, q["kind"])
    miss = [k for k in kinds if k not in got]
    tp_t = min(got.values()) if got else None
    s = lambda t: "" if t is None else str(t)[:16]
    ok = stop_t is not None and tp_t is not None and stop_t <= T and tp_t <= T
    o.update(K52_fix=OK if ok else NG, 損切りの山谷が確定した時刻=s(stop_t), 利確の壁が確定した時刻=s(tp_t), 壁の時刻が出ない種類="・".join(miss),
             K52_理由="両方とも入る時刻までに確定。後で動かさないかは数えるプログラムで見る" if ok else "入る時刻より後か、時刻が出ない。後で動かさないかは数えるプログラムで見る")
    # K17(始まり側だけ)
    k, why = q["K17"], q["K17_text"]
    o["K17"] = k
    o["K17_start"] = k if k != OK else NG if "終わりの側" in why or "一番外=×" in why else OK
    return o


def head_of(d, T, tf, sg, nk):
    """三尊・逆三尊の頭 = 両肩の間の一番外。"""
    t = d.end[tf]; a = int(np.searchsorted(t, np.datetime64(nk["a_t"], "ns"))); b = int(np.searchsorted(t, np.datetime64(nk["b_t"], "ns")))
    return float(d.arr[tf][2][a:b + 1].min()) if sg > 0 else float(d.arr[tf][1][a:b + 1].max())


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); cmd = sys.argv[1]
    if cmd == "part":
        i, n = int(sys.argv[2]), int(sys.argv[3]); p = WORK / f"p{i}of{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
        R = rows(); d = A.load()[2]
        for k, q in enumerate(R[i::n]):
            if q["id"] in done: continue
            done[q["id"]] = one(d, q)
            if len(done) % 50 == 0: p.write_bytes(pickle.dumps(done)); print(len(done), flush=True)
        p.write_bytes(pickle.dumps(done)); print("終わり", len(done))
    elif cmd == "merge":
        done = {}
        for p in WORK.glob("p*of*.pkl"): done.update(pickle.loads(p.read_bytes()))
        R = rows(); X = pd.DataFrame([done[q["id"]] for q in R])
        X.to_csv(HERE / "tables/step_dc_cols.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
        for f, z in X.groupby("形"):
            print(f, len(z))
            for c in ("K57_fix", "K23_何個", "利確と値幅測定", "K52_fix", "K17", "K17_start"): print("  ", c, z[c].value_counts().to_dict())
        print("K52 ×", X.id[X.K52_fix == NG].tolist()[:50], "時刻が出ない種類がある行", int((X.壁の時刻が出ない種類 != "").sum()), X.壁の時刻が出ない種類.value_counts().to_dict())
    elif cmd == "cut":
        R = rows(); d = A.load()[2]; X = pd.read_csv(HERE / "tables/step_dc_cols.csv.gz", dtype=str, keep_default_na=False).set_index("id"); bad = []
        for j in sorted(np.random.default_rng(20270101).choice(len(R), 60, replace=False)):
            q = R[j]; T = np.datetime64(q["T"], "ns"); dc = V.cut_d(d, T); assert all(dc.end[tf][-1] <= T for tf in dc.end)
            try: o = one(dc, q)
            except (AssertionError, IndexError) as e: bad.append((q["id"], "止まった", str(e))); continue
            diff = [k for k, v in o.items() if k != "id" and str(v) != X.at[q["id"], k]]
            if diff: bad.append((q["id"], diff))
        print("後の足を消した 60 行で違い", len(bad), bad[:8])
