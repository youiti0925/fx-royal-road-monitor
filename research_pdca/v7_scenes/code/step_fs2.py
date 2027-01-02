"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS2: K33・K34・K38・K39 が同じ 1 つの型を見るようにする。step_fs_cols は上書きしない。勝ち負けは読まない。
順番(設計の決め): (a) 首の線の場面は FS のまま (b) K33 を ○ にした型 (c) 入る向きの型で一番新しい物 (d) 一番新しい型。
python -B step_fs2.py run(途中から続き) | table | pics"""
import gzip
import pickle
import sys
import time
import step_fb_common as C
import step_fb_a as A
import step_fb2 as F
import step_fb5 as B5
import step_fs as S
np, pd, read = C.np, C.pd, C.read
OK, NG, NA, WAIT = C.OK, C.NG, C.NA, C.WAIT
DS, DR, D3 = S.DS, S.DR, S.D3
CC = C.load("f2cc", "step_cc_neck.py")
WD = C.WORK.parent / "fs2"
ITEMS = S.ITEMS
DOUBLE = ("二つの山", "二つの底")
UP_FLAG, DN_FLAG = "上昇フラッグ", "下降フラッグ"
_ctx = {}


def ctx():
    if not _ctx:
        d, _ = C.DN.load(); M = C.main_rows()
        _ctx.update(d=d, M=M, G=M.set_index("id", drop=False), TF=C.tfs(), TRI=F.tri_lines(), fwd={i: v["fwd"] for i, v in pickle.loads((C.WORK.parent / "fb7" / "run.pkl").read_bytes()).items()},
                    FS=C.tab("step_fs_cols").set_index("id"), K=C.tab("step_dl2d_k38").set_index("id"), D34=C.tab("step_dn3_k34").set_index("id"), D33=C.tab("step_dn3_k33").set_index("id"),
                    P39=B5.rows_pts(d), Q=pickle.loads((S.WD / "q.pkl").read_bytes()), K34cf=pickle.loads((C.WORK / "k34.pkl").read_bytes()), N=set())
        _ctx["N"] = set(_ctx["FS"].index[_ctx["FS"].首の線の場面 == OK])
    return _ctx


def tm(d, tf, i):
    return str(d.end[tf][int(i)])[:16]


def sig(t):
    """型の名札。線の型は行に 1 つなので名前と足、首・三つは山(底)の時刻まで。"""
    if not t: return ""
    if t["kind"] == "線": return f"線:{t['name']} {t['tf']}"
    return f"{t['kind']}:{t['name']} {t['tf']} " + "・".join(x[5:] for x in t["tops"])


def neck_type(d, r, tf, side, name_want=None):
    """side=+1 は買いの型(底)、-1 は売りの型(山)。"""
    T, s = C.when(r); q = read.necks(d, T, tf)["bottoms" if side > 0 else "tops"]
    if q["name"] == "なし": return None
    base = q["name"].split("(")[0]
    if name_want and base != name_want: return None
    pts, _n = DR.neck_points(d, dict(id=r["id"], tf=tf, neck=dict(name=base + "の首", a_t=q["a_t"], b_t=q["b_t"], a_px=q["a_px"], b_px=q["b_px"])), T)
    K = "H" if side < 0 else "L"
    return dict(kind="首", name=base, tf=tf, pts=pts, tops=[tm(d, tf, i) for i, _p, k in pts if k == K], last=tm(d, tf, pts[-1][0]), side=side, q=q, broke="(" in q["name"])


def tri_type(d, r, tf, side):
    T, _s = C.when(r); te = D3.CG.triple(d, T, tf, -side)
    if not te: return None
    base = te["name"].split("(")[0]; _o, h, l, _c = d.arr[tf]; hi, lo = (h, l) if side < 0 else (l, h); K, N = ("H", "L") if side < 0 else ("L", "H")
    pts = [(p, float(hi[p]), K) for p in te["pts"]]
    for u, v in zip(te["pts"], te["pts"][1:]):
        j = u + 1 + int(np.argmin((lo if side < 0 else -lo)[u + 1:v])); pts.append((j, float(lo[j]), N))
    pts.sort()
    return dict(kind="三つ", name=base, tf=tf, pts=pts, tops=list(te["pts_t"]), last=tm(d, tf, pts[-1][0]), side=side, te=te, broke="(" in te["name"])


def line_type(d, r, c):
    T, s = C.when(r)
    if r["形"] == "e2":
        tf = c["TF"][r["id"]]; tf = tf if tf in ("M15", "M5") else "M15"
        name, u, l = C.pattern_lines(d, T, tf)
        if u is None or not C.isline(name): return None
        U, Dn = u["ln"], l["ln"]; tri = None
    else:
        D, bl, _cf = c["TRI"]; y = bl.loc[r["id"][:-3] if r["形"] == "c_cf" else r["id"]]; tf = y.tf; name = y["name"]; tri = y.to_dict()
        U, Dn = D.line(d, y, "upper"), D.line(d, y, "lower")
        if not C.isline(name): return None
    # 三角の行の点は今の K39 と同じ取り方(step_dr_cols: 表の 2 端と間の触れ)
    pts = DR.line_points(d, tf, U, Dn) if tri is None else DR.pattern_points(d, dict(src="三角の行", tf=tf, scene_t=min(tri["c_entry_t"], r["入る時刻_utc"])[:16], tri=tri))[0]
    side = 1 if name == UP_FLAG else -1 if name == DN_FLAG else 0
    return dict(kind="線", name=name, tf=tf, pts=pts, tops=[tm(d, tf, i) for i, _p, _k in pts], last=tm(d, tf, pts[-1][0]), side=side, tri=tri, broke=False)


def shape(d, r, t):
    """その型の K38。-> (答え, 理由)"""
    T, s = C.when(r)
    if t["side"] and t["side"] != s: return NG, f"入る向きと逆の型({t['name']})"
    if t["kind"] == "首":
        if t["broke"]: return NG, f"崩れた型({t['q']['name']})"
        n = CC.neck_cols(d, T, t["tf"], t["q"]["name"]); bad = []
        if n["neck_is_extreme"] != OK: bad.append("一番外でない(左20本にもっと外がある)")
        if n["neck_head_out"] == NG: bad.append(f"頭が肩より{n['head_out_atr']}ATRしか出ていない")
        return (NG, "形の決まり: " + "・".join(bad)) if bad else (OK, "はっきりした形")
    if t["kind"] == "三つ":
        x = D3.triple(d, T, t["tf"], s); ex = x["tri_extreme"] == OK; deep = min(float(x["tri_d1_atr"]), float(x["tri_d2_atr"])) >= 1.5 - 1e-9
        if t["broke"]: return NG, "崩れた型"
        return (OK, "一番外で、間の振れが 2 か所とも 1.5ATR 以上") if ex and deep else (NG, "形の決まり: " + ("一番外でない " if not ex else "") + ("" if deep else f"間の振れ {x['tri_d1_atr']}・{x['tri_d2_atr']}ATR(1.5以上)"))
    rr = dict(id=r["id"], src="三角の行" if t["tri"] else "線の型", pattern_name=t["name"], name=t["name"], bin="なし", tf=t["tf"], tri=t["tri"], 入る時刻_utc=r["入る時刻_utc"])
    try:
        q = DS.loose(d, rr)
    except AssertionError:
        return NG, "線を作り直すと名前が合わない"
    if q is None: return NG, "2 本の線を作れない"
    if q["ok"]: return OK, f"2 本がそろった後に上 {q['up_n']} 点・下 {q['dn_n']} 点"
    why = f"2 本がそろった後の点が上 {q['up_n']}・下 {q['dn_n']}(両方 2 以上が要る)"
    if "フラッグ" in t["name"] and q["up_n"] >= 2 and q["dn_n"] >= 2:
        _a, _t, _e, pole, back = DS.flag_parts(d, t["tf"], q["shape"], t["name"], T); why = f"旗の柱の戻りが {100 * back / pole if pole else 999:.0f}%(100%まで)"
    return NG, "形の決まり: " + why


def seen_types(d, r, c, cand):
    """4 項目が今見ている型。-> {項目: 型 or None}"""
    i = r["id"]; T, s = C.when(r); fs = c["FS"].loc[i]; out = dict.fromkeys(ITEMS)
    scene = None
    if i in c["N"]:
        q = c["Q"][i]; K_ = "H" if ("山" in q["name"] or q["name"] == "三尊") else "L"
        scene = dict(kind="首", name=q["name"], tf=q["tf"], pts=q["pts"], tops=[t for t, _p in q["tops"]], last=tm(d, q["tf"], q["pts"][-1][0]), side=-1 if K_ == "H" else 1, broke=False)
    f = c["fwd"][i]
    if i in c["N"] and fs.K33_根拠 == "場面の型": out["K33"] = scene
    elif fs.K33_main in (OK, WAIT):
        for k, key in (("線", "線"), ("首", "首"), ("三つ", "三つ")):
            if k in f and f[k]["ans"] == fs.K33_main and cand.get(key): out["K33"] = cand[key]; break
    name = c["K"].K38_name.get(i, "").split("(")[0]; kind = c["K"].K38_kind.get(i, "")
    if i in c["N"] and fs.K38_根拠.startswith("場面"): out["K38"] = scene
    elif kind == "首の型":
        for tf in (c["TF"][i], "M5", "M15"):
            t = neck_type(d, r, tf, 1, name) or neck_type(d, r, tf, -1, name) if tf in ("M5", "M15") else None
            if t: out["K38"] = t; break
    elif name and C.isline(name): out["K38"] = cand["線"] if cand["線"] and cand["線"]["name"] == name else dict(kind="線", name=name, tf=c["TF"][i], pts=[], tops=[], last="", side=0, broke=False)
    if fs.K34_main in (OK, NG):
        if i in c["N"]: out["K34"] = scene
        else:
            x = None
            if i in c["D34"].index: y = c["D34"].loc[i]; x = (y.型, y.型の足, y.a_t, y.b_t)
            elif i in c["K34cf"] and c["K34cf"][i].get("a_t"): y = c["K34cf"][i]; x = ("二つの底" if s > 0 else "二つの山", y["tf"], y["a_t"], y["b_t"])
            elif name in DOUBLE:
                y = F.k34_points(d, D3, r, name, c["TF"][i])
                if y: x = (name, y["tf"], y["a_t"], y["b_t"])
            if x: out["K34"] = dict(kind="首", name=x[0], tf=x[1], pts=[], tops=[x[2], x[3]], last=x[3], side=1 if "底" in x[0] else -1, broke=False)
    if fs.K39_main in (OK, NG):
        if i in c["N"] and out["K38"] is scene: out["K39"] = scene
        elif i in c["P39"]:
            tf, pts = c["P39"][i]
            neck = len(pts) == (5 if ("三尊" in name or "三つ" in name) else 3) and name.split("(")[0] in CC.NECK
            if neck:
                K_ = "L" if ("底" in name or name == "逆三尊") else "H"
                out["K39"] = dict(kind="首", name=name, tf=tf, pts=pts, tops=[tm(d, tf, j) for j, _p, k in pts if k == K_], last="", side=0, broke=False)
            else:                                              # K39 が照らしているのは 2 本の線の点
                x = cand["線"]
                same_line = x and x["tf"] == tf and len({p_[0] for p_ in pts} & {p_[0] for p_ in x["pts"]}) >= 3
                out["K39"] = x if same_line else dict(kind="線", name=name if C.isline(name) else "別の2本の線", tf=tf, pts=pts, tops=[], last="", side=0, broke=False)
    return out, scene


def one(d, r, c):
    i = r["id"]; T, s = C.when(r); fs = c["FS"].loc[i]; f = c["fwd"][i]; tf = c["TF"][i]; tf = tf if tf in ("M5", "M15") else "M15"
    tf3 = c["D33"].足.get(i, tf)
    cand = {"線": line_type(d, r, c), "首": neck_type(d, r, tf, s), "三つ": tri_type(d, r, tf3, s), "首逆": neck_type(d, r, tf, -s), "三つ逆": tri_type(d, r, tf3, -s)}
    seen, scene = seen_types(d, r, c, cand)
    cur = {k: fs[f"{k}_main"] for k in ITEMS}
    out = dict(id=i, seen={k: sig(v) for k, v in seen.items()}, cur=cur, new=dict(cur), why={}, chosen="", rule="a", note38="")
    if cur["K33"] == OK and cur["K38"] == NG and seen["K33"]:
        t = seen["K33"]; a, w = shape(d, r, t)
        out["note38"] = f"K33 の型={sig(t)}。K38 の型={sig(seen['K38']) or '無し(' + c['K'].K38_kind.get(i, '') + ')'}。K33 の型に K38 の形の決まりを当てると {a}({w})"
    if i in c["N"]: return out
    t, rule = None, ""
    for k in ("線", "首", "三つ"):                                   # (b)
        if k in f and f[k]["ans"] == OK and cand[k]: t, rule = cand[k], "b"; break
    if t is None and cur["K33"] == OK: t, rule = seen["K33"], "b"
    if t is None:                                                 # (c)
        pool = [cand[k] for k in ("首", "三つ") if cand[k]] + ([cand["線"]] if cand["線"] and cand["線"]["side"] in (0, s) else [])
        if seen["K38"] and seen["K38"]["side"] in (0, s) and seen["K38"]["last"] and sig(seen["K38"]) not in [sig(x) for x in pool]: pool.append(seen["K38"])
        if pool: t, rule = max(pool, key=lambda x: x["last"]), "c"
    if t is None:                                                 # (d)
        pool = [cand[k] for k in ("首逆", "三つ逆", "線") if cand[k]]
        if pool: t, rule = max(pool, key=lambda x: x["last"]), "d"
    if t is None: out["rule"] = "型なし"; return out
    out.update(chosen=sig(t), rule=rule)
    same = {k: seen[k] is not None and sig(seen[k]) == sig(t) for k in ITEMS}
    if not same["K33"] and rule != "b":
        k = t["kind"]; v = f[k]["ans"] if k in f and not (t["side"] and t["side"] != s) and cand.get(k) is not None and sig(cand[k]) == sig(t) else NG
        out["new"]["K33"] = v; out["why"]["K33"] = f"同じ型({sig(t)})の首・線の抜けは {v}"
    ans38, w38 = (cur["K38"], "今の K38 が見た型と同じ") if same["K38"] else shape(d, r, t)
    out["new"]["K38"] = ans38; out["why"]["K38"] = f"K33 と同じ型({sig(t)}): {w38}"
    if t["side"] and t["side"] != s: out["new"]["K34"] = NA; out["why"]["K34"] = f"見る型 {sig(t)} は入る向きと逆なので対象外(逆の型を根拠にしない)"
    elif t["name"] not in DOUBLE: out["new"]["K34"] = NA; out["why"]["K34"] = f"見る型は {sig(t)}。二つの山・底でないので対象外"
    elif not same["K34"]:
        _o, h, l, _c = d.arr[t["tf"]]; A_ = float(d.X["atr"][t["tf"]][d.n_at(t["tf"], T) - 1 - d.off.get(t["tf"], 0)]); sg = 1 if "山" in t["name"] else -1
        tops = [p for _i, p, k in t["pts"] if k == ("H" if sg > 0 else "L")]; neck = [p for _i, p, k in t["pts"] if k != ("H" if sg > 0 else "L")][0]
        diff = abs(tops[0] - tops[-1]) / A_; depth = sg * ((min if sg > 0 else max)(tops) - neck) / A_
        out["new"]["K34"] = OK if diff <= .5 + 1e-9 and depth >= 1.5 - 1e-9 else NG; out["why"]["K34"] = f"同じ型({sig(t)}): 高さの差{diff:.2f}ATR・間{depth:.2f}ATR"
    else: out["why"]["K34"] = "今の K34 が見た型と同じ"
    if not (same["K39"] and ans38 == cur["K38"]):
        if ans38 == NG:
            if cur["K39"] in (OK, NG): out["new"]["K39"] = NG; out["why"]["K39"] = "同じ型の K38 が × なので ×"
        elif ans38 == OK and t["pts"]:
            n = d.n_at(t["tf"], T); new, _o, _sw, atr = B5.skel(DR, d, t["tf"], n, min(p[0] for p in t["pts"]), 2); hit = sum(B5.flags(new, t["pts"], atr))
            out["new"]["K39"] = OK if 4 * hit >= 3 * len(t["pts"]) else NG; out["why"]["K39"] = f"同じ型({sig(t)})の点を骨組みで照らした {hit}/{len(t['pts'])}"
    out["chosen_pts"] = (t["tf"], t["pts"], t["kind"], t["name"])
    return out


def run(budget=45):
    t0 = time.time(); c = ctx(); d = c["d"]; p = WD / "run.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in c["M"].to_dict("records"):
        if r["id"] in done: continue
        done[r["id"]] = one(d, r, c)
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(c["M"]), f"{time.time() - t0:.0f}秒")


def differ(seen):
    got = [(k, v) for k, v in seen.items() if v]
    return " ".join(f"{a}≠{b}" for n, (a, x) in enumerate(got) for b, y in got[n + 1:] if x != y)


def table():
    c = ctx(); done = pickle.loads((WD / "run.pkl").read_bytes()); M = c["M"]; G = c["G"]; FS = c["FS"].reset_index(); assert len(done) == 2892
    rows = []
    for i in M.id:
        o = done[i]
        rows.append(dict(id=i, 形=G.at[i, "形"], 組_合わせ=G.at[i, "組_合わせ"], 首の線の場面=c["FS"].首の線の場面[i], **{f"{k}_型": o["seen"][k] for k in ITEMS}, **{f"{k}_答え": o["cur"][k] for k in ITEMS},
                         違う組み合わせ=differ(o["seen"]), FS2の決め=o["rule"], FS2で見る型=o["chosen"], **{"K33○でK38×の理由": o["note38"]}))
    Z = pd.DataFrame(rows).fillna("")
    head = "# 実験。観測専用 / 売買未使用。手順FS2。4 項目が今(step_fs_cols)見ている型を並べた。型が空=その項目は型を見ていない(×・対象外)。勝ち負けは無い。code/step_fs2.py。\n"
    (C.TAB / "step_fs2_same.csv.gz").write_bytes(gzip.compress((head + Z.to_csv(index=False)).encode(), mtime=0))
    Y = FS.copy().set_index("id")
    for i in M.id:
        o = done[i]
        for k in ITEMS:
            if o["new"][k] != o["cur"][k]: Y.at[i, f"{k}_main"] = o["new"][k]; Y.at[i, f"{k}_理由"] = "FS2: " + o["why"][k]
        if o["note38"] and o["new"]["K38"] == NG: Y.at[i, "K38_理由"] = "FS2: " + o["note38"]
        if i not in c["N"] and o["chosen"]:
            if "K33_根拠" in Y: Y.at[i, "K33_根拠"] = o["chosen"] if o["new"]["K33"] == OK else ""
            Y.at[i, "K38_根拠"] = o["chosen"] if o["new"]["K38"] == OK else ""
    Y = Y.reset_index()[list(FS.columns)]
    for k in ITEMS:
        a, b = FS[f"{k}_main"], Y[f"{k}_main"]
        assert (a[FS.首の線の場面 == OK] == b[FS.首の線の場面 == OK]).all()
    (C.TAB / "step_fs3_cols.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / 売買未使用。手順FS2(code/step_fs2.py)。4 項目が同じ 1 つの型を見る版。勝ち負けは無い。\n" + Y.to_csv(index=False)).encode(), mtime=0))
    z = Z[Z.組_合わせ.isin(["主", "重ね"])]
    print("主+重ね", len(z), "型が違う行", int((z.違う組み合わせ != "").sum()), "主", int(((z.違う組み合わせ != "") & (z.組_合わせ == "主")).sum()))
    import collections
    C2 = collections.Counter(p for s in z.違う組み合わせ for p in s.split()); print("組み合わせ", dict(C2.most_common()))
    print("決め", z.FS2の決め.value_counts().to_dict())
    for k in ITEMS:
        a, b = FS.set_index("id")[f"{k}_main"], Y.set_index("id")[f"{k}_main"]
        for lab in ("主", "重ね"):
            m = (a != b) & (G["組_合わせ"].reindex(a.index) == lab); print(k, lab, int(m.sum()), (a[m] + "→" + b[m]).value_counts().to_dict())
    w = z[(z.K33_答え == OK) & (z.K38_答え == NG)]; yz = Y.set_index("id")
    print("K33○K38× 前", len(w), "主", int((w.組_合わせ == "主").sum()), "後", int(((yz.K33_main == OK) & (yz.K38_main == NG) & G["組_合わせ"].reindex(yz.index).isin(["主", "重ね"])).sum()))
    same = w[[x.split("型=")[1].split("。")[0] == x.split("K38 の型=")[1].split("。")[0] if x else False for x in w["K33○でK38×の理由"]]]
    import re
    print("同じ型で K33○K38×", len(same), collections.Counter(re.sub(r"[\d.]+", "n", x.split("当てると ")[1]) for x in same["K33○でK38×の理由"]).most_common(6))


def pics():
    import importlib.util
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    root = C.HERE.parents[1]; out = root / "docs/research/v7_scenes/step_fs"
    sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    c = ctx(); d, G = c["d"], c["G"]; done = pickle.loads((WD / "run.pkl").read_bytes())
    pool = [i for i in done if G.at[i, "組_合わせ"] == "主" and done[i]["new"] != done[i]["cur"] and done[i].get("chosen_pts") and done[i]["chosen_pts"][1]]
    rng = np.random.RandomState(1010); groups = {}
    for i in rng.permutation(pool): groups.setdefault(tuple(k for k in ITEMS if done[i]["new"][k] != done[i]["cur"][k]), []).append(str(i))
    order = sorted(groups.values(), key=len, reverse=True); ids = []
    while len(ids) < 6:
        for g in order:
            if g and len(ids) < 6: ids.append(g.pop())
    for page in (0, 1):
        fig = plt.figure(figsize=(14, 14), dpi=80)
        for k, i in enumerate(ids[3 * page:3 * page + 3]):
            r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[x]) for x in ("入る値段", "損切り", "利確")); o = done[i]; tf, pts, kind, name = o["chosen_pts"]
            n = d.n_at(tf, T); first = min(p[0] for p in pts); lo = max(0, min(first - 20, n - 70)); ax = fig.add_axes([.05, .685 - .32 * k, .84, .19])
            op, h, l, cl = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; N = n - lo; xs = np.arange(lo, n); assert ends[-1] <= T
            for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, cl)):
                col = "#e0524a" if cc >= oo else "#3b6fd1"
                ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
            ax.plot([p - lo for p, _v, _k in pts if p >= lo], [v for p, v, _k in pts if p >= lo], "o", mfc="none", mec="#222", ms=11, mew=1.6)
            if kind == "線":
                if r["形"] == "e2":
                    _n, u, w = C.pattern_lines(d, T, tf); lines = [u["ln"], w["ln"]]
                else:
                    D, bl, _cf = c["TRI"]; y = bl.loc[i[:-3] if r["形"] == "c_cf" else i]; lines = [D.line(d, y, "upper"), D.line(d, y, "lower")]
                for ln in lines: ax.plot(range(N), np.where(xs >= int(ln[0]), read.v6h.at(ln, xs), np.nan), color="#b26b00", lw=1.3)
            else:
                nk = [p for _i, p, kk in pts if kk != ("L" if ("底" in name or name == "逆三尊") else "H")]
                v = max(nk) if ("底" in name or name == "逆三尊") else min(nk); ax.axhline(v, color="#7b2fbf", lw=1.4); ax.text(0, v, f"首 {v:.3f}", color="#7b2fbf", fontsize=9, va="bottom")
            ys = list(l) + list(h) + [E]; pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
            for val, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
                if y0 <= val <= y1: ax.axhline(val, color=col, lw=.8, ls="--"); ax.text(N + 2, val, f"{label} {val:.3f}", color=col, va="bottom", fontsize=8)
                else: ax.text(N + 2, y1 if val > y1 else y0, f"{label} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=8)
            ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
            ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
            y = .685 - .32 * k
            fig.text(.01, y + .266, f"{i} {r['向き']}  見る型 {o['chosen']}(決め {o['rule']})  " + "  ".join(f"{x} {o['cur'][x]}→{o['new'][x]}" for x in ITEMS), fontsize=10)
            fig.text(.01, y + .249, "前に見ていた型: " + " / ".join(f"{x}={o['seen'][x] or '無し'}" for x in ITEMS), fontsize=8)
            fig.text(.01, y + .232, (o["why"].get("K38", "") + "  " + o["why"].get("K34", ""))[:150], fontsize=8)
            fig.text(.01, y + .215, gate.headline(s, E, sl, tp) + f"   入る時刻 {str(T)[5:16].replace('T', ' ')}UTC(先は描かない)", fontsize=9)
        fig.text(.01, .987, f"手順FS2 絵 {page + 4}  丸=見る型の点 紫=首 茶=型の線  実験・観測専用・入ってよいではない", fontsize=11)
        path = out / f"FS_0{page + 4}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", ids[3 * page:3 * page + 3], "候補", len(pool))


if __name__ == "__main__":
    {"run": run, "table": table, "pics": pics}[sys.argv[1]]()
