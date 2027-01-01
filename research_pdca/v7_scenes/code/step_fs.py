"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS: 首の線の場面は「その首を作った型」で K33・K34・K38・K39 を読む。ほかの行は今の答えを写す。勝ち負けは読まない。
python -B step_fs.py table | other | cut | pics"""
import gzip
import pickle
import sys
import time
import step_fb_common as C
import step_fb2 as F
import step_fb5 as B5
np, pd, read = C.np, C.pd, C.read
OK, NG, NA, WAIT = C.OK, C.NG, C.NA, C.WAIT
WD = C.WORK.parent / "fs"
DS = C.load("fsds", "step_ds_cols.py"); DR = C.load("fbdr", "step_dr_cols.py"); DT = C.load("fsdt", "step_dt_k33.py"); D3 = C.load("fsd3", "step_dn3_build.py")
ITEMS = ("K33", "K34", "K38", "K39")


def current():
    """今の答え。-> id -> dict"""
    X = C.tab("step_fb2_cols").set_index("id"); K = C.tab("step_dl2d_k38").set_index("id"); Y = C.tab("step_fb5_k39").set_index("id"); Z = C.tab("step_fb6_k38").set_index("id")
    # K38 は主の列「K38」(逆の型・崩れた型は ×)。dl2d に無い新しい行は step_fb6_k38
    return {i: dict(K33=X.at[i, "K33_fb2"], K34=X.at[i, "K34_fb2"], K38=K.K38.get(i, Z.K38.get(i, "")), K39=Y.at[i, "K39_左右2本_山谷"],
                    理由33=X.at[i, "K33_理由_fb2"], 理由34=X.at[i, "K34_理由_fb2"], 理由39=Y.at[i, "理由"]) for i in X.index}


def neck_rows():
    return {r["id"]: r for r in DS.rows() if r.get("src") == "首の型"}


def tm(d, tf, i):
    return str(d.end[tf][i])[:16]


def scene(d, r):
    """場面の型の点と、形・首の抜け・崩れ。入る時刻までの足だけ。"""
    tf = r["tf"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); n = d.n_at(tf, T)
    pts, name = DR.neck_points(d, r, T)
    top = name in ("三尊の首", "二つの山の首"); sg = 1 if top else -1; kind = "H" if top else "L"
    tops = [(i, p) for i, p, k in pts if k == kind]; trough = [(i, p) for i, p, k in pts if k != kind]
    neck = (min if top else max)(p for _i, p in trough)
    _o, h, l, c = d.arr[tf]; x = h if top else -l; a, b = tops[0][0], tops[-1][0]; assert b < n and len(tops) in (2, 3)
    A = float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])
    j = tops[1][0] if len(tops) == 3 else (a if x[a] >= x[b] else b); mx = float(x[j])
    extreme = not (x[max(0, a - 20):b + 1] > mx + read.EPS).any()
    head = min(mx - x[a], mx - x[b]) / A if len(tops) == 3 else None
    shape = bool(extreme and (head is None or head >= .5 - read.EPS))
    after = sg * c[b + 1:n]; over = np.flatnonzero(after > mx + read.EPS)
    broke = tm(d, tf, b + 1 + int(over[0])) if len(over) else ""
    j28 = DT.judge(d, T, tf, dict(neck_px=neck, b_t=tm(d, tf, b)), top, tf)
    diff = abs(tops[0][1] - tops[-1][1]) / A; depth = sg * ((min if top else max)(p for _i, p in tops) - neck) / A
    return dict(name=name.replace("の首", ""), tf=tf, pts=pts, tops=[(tm(d, tf, i), p) for i, p in tops], neck=float(neck), atr=A, extreme=bool(extreme), head=head, shape=shape,
                broke=broke, broke1=bool((after > mx + read.TOUCH + read.EPS).any()), k28=j28["ans"], state=j28["state"], brk=j28["brk_t"], diff=float(diff), depth=float(depth), n=n)


def k39_on(d, q):
    n = q["n"]; pts = q["pts"]; new, _o, _s, atr = B5.skel(DR, d, q["tf"], n, min(p[0] for p in pts), 2)
    h = sum(B5.flags(new, pts, atr)); return (OK if 4 * h >= 3 * len(pts) else NG), f"{h}/{len(pts)}"


def describe(q):
    v = "底" if "底" in q["name"] or "逆" in q["name"] else "山"
    t = "・".join(f"{t_[5:].replace('T', ' ')} {p:.3f}" for t_, p in q["tops"])
    return (f"場面の型={q['name']}({q['tf']}足) {v} {t} 高さの差{q['diff']:.2f}ATR 間{q['depth']:.2f}ATR 首{q['neck']:.3f} "
            + (f"首を抜けた足{q['brk'][5:].replace('T', ' ')}({q['state']})" if q["brk"] else f"首は抜けていない({q['state']})"))


def one(d, r, cur):
    """首の線の行の新しい4項目。"""
    q = scene(d, r); v = "底" if "底" in q["name"] or "逆" in q["name"] else "山"; base = describe(q)
    bad = []
    if not q["extreme"]: bad.append(f"型の{v}より外が左の20本にある")
    if q["head"] is not None and q["head"] < .5 - read.EPS: bad.append(f"頭が肩より{q['head']:.2f}ATRしか出ていない(0.5以上)")
    if q["broke"]: bad.append(f"崩れた({q['broke'][5:].replace('T', ' ')} の終値が一番外の{v}を越えた)")
    ok38 = q["shape"] and not q["broke"]
    o = {}
    o["K38_main"] = OK if ok38 else cur["K38"]
    o["K38_根拠"] = ("場面の型" + ("(入る時刻の型も○)" if cur["K38"] == OK else "")) if ok38 else "入る時刻の型" if cur["K38"] == OK else ""
    o["K38_理由"] = base + ("。はっきりした形で崩れていない" if ok38 else "。場面の型は " + "・".join(bad) + f"。入る時刻の型の答え={cur['K38']}")
    ok33 = ok38 and q["k28"] == OK
    o["K33_main"] = OK if ok33 else cur["K33"]
    o["K33_根拠"] = "場面の型" if ok33 else "入る時刻の型" if cur["K33"] in (OK, WAIT) else ""
    o["K33_理由"] = base + ("。型が崩れず首を抜けて確かめた" if ok33 else "。場面の型では○にしない(" + "・".join(bad + ([] if q["k28"] == OK else ["首の抜けが確かめ前"])) + f")。今の答え={cur['K33']}: {cur['理由33']}")
    if len(q["tops"]) == 3: o["K34_main"] = NA; o["K34_理由"] = base + "。三尊・逆三尊は間の深さを見ない(対象外)"
    else:
        o["K34_main"] = OK if q["diff"] <= .5 + 1e-9 and q["depth"] >= 1.5 - 1e-9 else NG
        o["K34_理由"] = base + f"。高さの差0.5ATR以内={'○' if q['diff'] <= .5 + 1e-9 else '×'}、間1.5ATR以上={'○' if q['depth'] >= 1.5 - 1e-9 else '×'}"
    sk, hit = k39_on(d, q)
    if o["K38_根拠"].startswith("場面の型"): o["K39_main"] = sk; o["K39_理由"] = f"場面の型の点を左右2本の骨組みで照らした {hit}(4分の3以上で○)。" + base
    elif o["K38_main"] == OK: o["K39_main"] = cur["K39"]; o["K39_理由"] = f"入る時刻の型の点で照らした今の答え({cur['理由39']})"
    else:
        o["K39_main"] = NG; o["K39_理由"] = f"K38 が × なので ×(場面の型の点の合った数 {hit})"
    return o, q


def other_reason(i, cur, fwd, d, M, TF, D33, K, D34, W34):
    """首の線でない行の理由。中身の無い文だけ置き換える。"""
    r33, r34 = cur["理由33"], cur["理由34"]
    if cur["K33"] == OK and ("型が無い" in r33 or "今のまま" in r33 or not r33):
        q = fwd[i]; parts = []
        if q.get("首", {}).get("ans") == OK:
            T, s = C.when(M[i]); z = read.necks(d, T, TF[i])["bottoms" if s > 0 else "tops"]; n = q["首"]
            pt = f" {z['a_t'][5:].replace('T', ' ')} {z['a_px']:.3f}・{z['b_t'][5:].replace('T', ' ')} {z['b_px']:.3f} 首{z['neck_px']:.3f}" if z["name"] != "なし" else ""
            parts.append(f"首の型 {n['name']}({TF[i]}足){pt} 抜けた足{n['brk'][5:].replace('T', ' ')}")
        if q["三つ"]["ans"] == OK: parts.append(f"{q['三つ']['name']} {D33.tri_pts[i]} 首{D33.tri_neck[i]} 抜けた足{q['三つ']['brk'][5:].replace('T', ' ')}")
        if q["線"]["ans"] == OK: parts.append(f"{q['線']['name']}の線を抜けた {q['線']['brk'][5:].replace('T', ' ')}({q['線']['note']})")
        r33 = "入る向きに生きている型の抜け: " + " / ".join(parts) if parts else r33
    if "今のまま" in r34 or "今の表でも空" in r34:
        name = K.K38_name.get(i, "")
        if i in D34.index:
            x = D34.loc[i]; r34 = f"{x.型}({x.型の足}足) {x.a_t[5:].replace('T', ' ')} {x.a_px}・{x.b_t[5:].replace('T', ' ')} {x.b_px} 首{x.首} 間{x.depth_atr}ATR。前からの答え(高さの差0.5ATR以内などの記録 {W34.get(i, '無し')})"
        elif cur["K34"] == NA: r34 = f"二つの山・底の型でないので対象外(読んだ型={name or '無し'})"
        else: r34 = f"読んだ型={name or '無し'}。前からの答え {cur['K34']}(記録 {W34.get(i, '無し')})"
    return r33, r34


def context():
    d, _ = C.DN.load(); M = C.main_rows(); return d, M


def grp_of(G, ids):
    return G["組_合わせ"].reindex(ids).value_counts().to_dict()


def check_plan(Y):
    """首の線でない行は、4 項目が step_ck_plan3 の主の元の表(FS へ切り替える前)の列と 1 行も違わない。K38 は dl2d に無い行だけ step_fb6_k38。"""
    P = dict(K33=("step_fb2_cols", "K33_fb2"), K34=("step_fb2_cols", "K34_fb2"), K38=("step_dl2d_k38", "K38"), K39=("step_fb5_k39", "K39_左右2本_山谷"))    # plan3 が FS へ切り替わる前の元の表
    other = Y[Y.首の線の場面 != OK].set_index("id")
    for k in ITEMS:
        t, col = P[k]; src = C.tab(t).set_index("id")[col]
        if k == "K38": src = src.combine_first(C.tab("step_fb6_k38").set_index("id").K38)
        bad = other.index[other[f"{k}_main"] != src.reindex(other.index)]
        print("首でない行と元の表の違い", k, t, col, len(bad)); assert not len(bad), (k, list(bad[:5]))


def table():
    t0 = time.time(); d, M = context(); CUR = current(); N = neck_rows(); G = M.set_index("id", drop=False); TF = C.tfs()
    fwd = {i: v["fwd"] for i, v in pickle.loads((C.WORK.parent / "fb7" / "run.pkl").read_bytes()).items()}
    D33 = C.tab("step_dn3_k33").set_index("id"); K = C.tab("step_dl2d_k38").set_index("id"); D34 = C.tab("step_dn3_k34").set_index("id")
    W = C.tab("step_ck_reasons"); W34 = W[W["item"] == "K34"].set_index("id").numbers.to_dict()
    MR = G.to_dict("index"); out = []; Q = {}
    for i in M.id:
        c = CUR[i]
        if i in N:
            o, Q[i] = one(d, N[i], c); o = dict(id=i, 首の線の場面=OK, **o)
        else:
            r33, r34 = other_reason(i, c, fwd, d, MR, TF, D33, K, D34, W34)
            o = dict(id=i, 首の線の場面="", K33_main=c["K33"], K34_main=c["K34"], K38_main=c["K38"], K39_main=c["K39"], K33_根拠="", K38_根拠="", K33_理由=r33, K34_理由=r34,
                     K38_理由=f"今の答えのまま(種類={K.K38_kind.get(i, '')} 名前={K.K38_name.get(i, '') or '無し'})", K39_理由=c["理由39"])
        out.append(o)
    Y = pd.DataFrame(out).fillna("")
    cols = ["id", "首の線の場面"] + [f"{k}_main" for k in ITEMS] + ["K33_根拠", "K38_根拠"] + [f"{k}_理由" for k in ITEMS]
    Y = Y[cols]; assert len(Y) == 2892
    check_plan(Y)
    v = [i for i in N if Y.set_index("id").at[i, "K38_根拠"] == "入る時刻の型"]
    side = {i: K.K38_side.get(i, "") for i in v}
    print("首の行で「入る時刻の型」の K38 ○", len(v), grp_of(G, v), "型の向き/入る向き", pd.Series([f"{side[i]}/{G.at[i, '向き']}/{K.K38_name.get(i, '')}" for i in v]).value_counts().to_dict())
    head = "# 実験。観測専用 / 売買未使用。手順FS(code/step_fs.py)。首の線の場面は、その首を作った型で K33・K34・K38・K39 を読む。ほかは今の答えを写す。勝ち負けは無い。\n"
    (C.TAB / "step_fs_cols.csv.gz").write_bytes(gzip.compress((head + Y.to_csv(index=False)).encode(), mtime=0))
    WD.mkdir(parents=True, exist_ok=True); (WD / "q.pkl").write_bytes(pickle.dumps(Q))
    grp = G["組_合わせ"]; print("首の行", len(N), grp[list(N)].value_counts().to_dict())
    for k in ITEMS:
        old = pd.Series({i: CUR[i][k] for i in M.id}); new = Y.set_index("id")[f"{k}_main"]; ch = old != new
        for lab in ("主", "重ね"):
            m = ch & (grp[old.index] == lab); print(k, lab, int(m.sum()), (old[m] + "→" + new[m]).value_counts().to_dict(), "○の数", int(((old == OK) & (grp[old.index] == lab)).sum()), "→", int(((new == OK) & (grp[old.index] == lab)).sum()))
        bad = old.index[(old == OK) & (new != OK)]
        if len(bad): print("  ○が消えた全部", len(bad), list(bad[:8]))
    y = Y.set_index("id").loc["R1073"]; print("R1073", {k: y[f"{k}_main"] for k in ITEMS}, y.K38_理由)
    m = [i for i in Q if grp[i] == "主"]
    print("主の首の行: 形○", sum(Q[i]["shape"] for i in m), "崩れた", sum(bool(Q[i]["broke"]) for i in m), "(1pip超なら", sum(Q[i]["broke1"] for i in m), ") 首の抜け確かめ○", sum(Q[i]["k28"] == OK for i in m))
    b = sum(1 for i in m if len(Q[i]["tops"]) == 2 and Y.set_index("id").K34_main[i] == OK)
    print("主の K34○(場面の型)", b)
    print(f"{time.time() - t0:.0f}秒")


def state_other(d, T, tf, sg, b, neck):
    """K28 を別の書き方で: 型の足の終値と ATR で、首の外へ出た並びを順に見る。-> 抜けて確かめて生きているか。"""
    n = d.n_at(tf, T); c = d.arr[tf][3]; a = d.X["atr"][tf]; off = d.off.get(tf, 0); alive = False
    for i in range(b, n):
        v = sg * (c[i] - neck); w = .3 * a[i - off]
        if alive:
            if v <= -w + 1e-9: alive = False
        elif v > 0 and v >= w - 1e-9 and i + 1 < n and sg * (c[i + 1] - c[i]) > 1e-9: alive = True
    return alive


def other():
    """首の行ぜんぶを、neck_points・judge を使わずに作り直して照らす。"""
    t0 = time.time(); d, M = context(); N = neck_rows(); CUR = current(); CK = C.load("fsck", "step_fb2_check.py")
    Y = C.tab("step_fs_cols").set_index("id"); sl = pd.concat([pd.read_csv(C.TAB / f"scene_lines_{p}.csv", comment="#", dtype=str, keep_default_na=False) for p in ("halfyear", "2y_extra")])
    bad = {k: [] for k in ITEMS}
    for i, r in N.items():
        q = r["neck"]; tf = r["tf"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); n = int((d.end[tf] <= T).sum())
        top = q["name"] in ("三尊の首", "二つの山の首"); sg = 1 if top else -1; _o, h, l, c = d.arr[tf]
        v = [sg * float(z) for z in (h if top else l)]; w = [sg * float(z) for z in (l if top else h)]
        a, b = (int(np.flatnonzero(d.end[tf] == np.datetime64(q[key], "ns"))[0]) for key in ("a_t", "b_t"))
        tops = [a, b]
        if "三尊" in q["name"]:
            P = [p for p in read.pivots(d, tf)[0 if top else 1] if a < p < b]; tops = [a, sorted(P, key=lambda p: (-v[p], p))[0], b]
        neck = min(min(w[u + 1:z]) for u, z in zip(tops, tops[1:])); peak = max(v[k] for k in tops)
        A = float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])
        ext = tops[1] if len(tops) == 3 else max(tops, key=lambda k: v[k])
        shape = not any(v[k] > v[ext] + 1e-9 for k in range(max(0, a - 20), b + 1)) and (len(tops) == 2 or min(v[ext] - v[a], v[ext] - v[b]) >= .5 * A - 1e-9)
        broke = any(sg * c[k] > v[ext] + 1e-9 for k in range(b + 1, n)); ok38 = shape and not broke
        k38 = OK if ok38 else CUR[i]["K38"]
        k33 = OK if ok38 and state_other(d, T, tf, -sg, b, sg * neck) else CUR[i]["K33"]
        k34 = NA if len(tops) == 3 else OK if abs(v[a] - v[b]) <= .5 * A + 1e-9 and min(v[a], v[b]) - neck >= 1.5 * A - 1e-9 else NG
        pts = [(p, sg * v[p], "H" if top else "L") for p in tops]
        for u, z in zip(tops, tops[1:]):
            j = u + 1 + int(np.argmin(w[u + 1:z])); pts.append((j, sg * w[j], "L" if top else "H"))
        pts.sort()
        if ok38:
            zz, atr = B5.skel_other(d, tf, n, pts[0][0], 2, CK.swings2); k39 = OK if 4 * sum(B5.flags(zz, pts, atr)) >= 3 * len(pts) else NG
        else: k39 = CUR[i]["K39"] if k38 == OK else NG
        for k, val in zip(ITEMS, (k33, k34, k38, k39)):
            if Y.at[i, f"{k}_main"] != val: bad[k].append((i, Y.at[i, f"{k}_main"], val))
    print("別の書き方 首の行", len(N), "違い", {k: len(v) for k, v in bad.items()}, {k: v[:4] for k, v in bad.items() if v}, f"{time.time() - t0:.0f}秒")


def cut():
    t0 = time.time(); d, M = context(); N = neck_rows(); CUR = current(); m1, _c = DT.K.AU.S.load(DT.K.AU.CACHE)
    S = [str(v) for v in np.random.RandomState(808).choice(sorted(N), 30, replace=False)]; p = WD / "cut.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    for i in S:
        if i in got: continue
        r = N[i]; t = pd.Timestamp(r["入る時刻_utc"][:16]); d2 = read.prep(read.v5.C(m1[m1.t < t].reset_index(drop=True), t))
        a, _ = one(d, r, CUR[i]); b, _ = one(d2, r, CUR[i]); got[i] = a != b
        if time.time() - t0 > 45: break
    p.write_bytes(pickle.dumps(got)); print("後を消した行", len(got), "/ 30 違い", sum(got.values()), [i for i, v in got.items() if v])


def pics():
    import importlib.util
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    root = C.HERE.parents[1]; out = root / "docs/research/v7_scenes/step_fs"; out.mkdir(parents=True, exist_ok=True)
    sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    d, M = context(); G = M.set_index("id", drop=False); N = neck_rows(); CUR = current(); Y = C.tab("step_fs_cols").set_index("id"); Q = pickle.loads((WD / "q.pkl").read_bytes())
    m = [i for i in sorted(N) if G.at[i, "組_合わせ"] == "主"]
    up = [i for i in m if any(CUR[i][k] == NG and Y.at[i, f"{k}_main"] == OK for k in ITEMS)]; no = [i for i in m if Y.at[i, "K33_main"] == NG]
    rng = np.random.RandomState(909)
    for page, (title, pool) in enumerate((("× → ○ になった", up), ("首の線なのに K33 が × のまま", no)), 1):
        ids = [str(v) for v in rng.choice(pool, 3, replace=False)]
        fig = plt.figure(figsize=(14, 14), dpi=80)
        for k, i in enumerate(ids):
            r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確")); q = Q[i]; tf = q["tf"]; n = q["n"]
            first = min(p[0] for p in q["pts"]); lo = max(0, min(first - 25, n - 70)); ax = fig.add_axes([.05, .685 - .32 * k, .84, .19])
            op, h, l, c = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; K = n - lo; assert ends[-1] <= T
            for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, c)):
                col = "#e0524a" if cc >= oo else "#3b6fd1"
                ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
            ax.plot([p[0] - lo for p in q["pts"]], [p[1] for p in q["pts"]], "o-", color="#222", mfc="none", ms=10, lw=.9, mew=1.6)
            ax.axhline(q["neck"], color="#7b2fbf", lw=1.4); ax.text(0, q["neck"], f"首 {q['neck']:.3f}", color="#7b2fbf", fontsize=9, va="bottom")
            if q["brk"]:
                i5 = F.ix(d, "M5", q["brk"]); b = d.n_at(tf, read.prev5(d, i5)) - lo
                if 0 <= b <= K: ax.plot([b], [d.arr["M5"][3][i5]], "D", mfc="none", mec="black", ms=11, mew=1.8)
            if q["broke"]:
                b = F.ix(d, tf, q["broke"]) - lo; ax.plot([b], [c[b]], "x", color="#c62828", ms=13, mew=2.5)
            sc = N[i]["scene_t"][:16]
            jb = d.n_at(tf, np.datetime64(sc, "ns")) - 1 - lo
            if 0 <= jb < K: ax.plot([jb], [c[jb]], "^" if s > 0 else "v", color="#0a7d2c", ms=12)
            ys = list(l) + list(h) + [E]; pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
            for val, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
                if y0 <= val <= y1: ax.axhline(val, color=col, lw=.8, ls="--"); ax.text(K + 2, val, f"{label} {val:.3f}", color=col, va="bottom", fontsize=8)
                else: ax.text(K + 2, y1 if val > y1 else y0, f"{label} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=8)
            ax.set_ylim(y0, y1); ax.set_xlim(-1, K * 1.18 + 3)
            ticks = sorted({int(v) for v in np.linspace(0, K - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
            y = .685 - .32 * k
            fig.text(.01, y + .266, f"{i} {r['向き']}  " + "  ".join(f"{kk} {CUR[i][kk]}→{Y.at[i, kk + '_main']}" for kk in ITEMS), fontsize=11)
            fig.text(.01, y + .249, Y.at[i, "K38_理由"].split("。")[0], fontsize=9)
            fig.text(.01, y + .232, ("。".join(Y.at[i, "K38_理由"].split("。")[1:]))[:130], fontsize=9)
            fig.text(.01, y + .215, gate.headline(s, E, sl, tp) + f"   入る時刻 {str(T)[5:16].replace('T', ' ')}UTC(先は描かない)", fontsize=9)
        fig.text(.01, .987, f"手順FS {page}: {title}  黒丸=場面の型の点 紫=首 黒ひし形=首を抜けた足 緑三角=戻って返した足 赤×=崩れた足  実験・観測専用・入ってよいではない", fontsize=11)
        path = out / f"FS_0{page}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", ids, "候補", len(pool))


if __name__ == "__main__":
    {"table": table, "other": other, "cut": cut, "pics": pics}[sys.argv[1]]()
