"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS4: 見る型は FS2 のまま、まだ/× の使い分けを首・三つ・線で 1 つにそろえ、理由の文を見る型の数字から作り直す。
fs3 は変えない。入る時刻までの足だけ。勝ち負けは読まない。  python -B step_fs4.py run(途中から続き) | table | check | pics"""
import collections
import gzip
import pickle
import re
import sys
import time
import step_fs2 as S2
import step_fb7 as F7
C, S, np, pd, read = S2.C, S2.S, S2.np, S2.pd, S2.read
OK, NG, NA, WAIT, CLEAR, CAND = C.OK, C.NG, C.NA, C.WAIT, C.CLEAR, C.CAND
DT, D3, CC, DS, DR, B5 = F7.DT, S2.D3, S2.CC, S2.DS, S2.DR, S2.B5
WD = C.WORK.parent / "fs4"
ITEMS = S2.ITEMS
FB2 = C.load("fs4f2", "step_fb2.py")
NAMES = re.compile("逆三尊|三尊|二つの山|二つの底|三つの山|三つの底|上昇三角|下降三角|対称三角|上昇ウェッジ|下降ウェッジ|上昇フラッグ|下降フラッグ")


def hm(t): return str(t)[5:16].replace("T", " ")


def label(d, t):
    """理由の頭: 見る型の名前・足・点の時刻と値段。"""
    low = "底" in t["name"] or t["name"] == "逆三尊"; K = "L" if low else "H"
    if t["kind"] == "線": pts = [(i, p) for i, p, _k in t["pts"]]; what = "線の点"
    else: pts = [(i, p) for i, p, k in t["pts"] if k == K]; what = "底" if low else "山"
    return f"見る型={t['name']}({t['tf']}足) {what} " + "・".join(f"{hm(S2.tm(d, t['tf'], i))} {p:.3f}" for i, p in pts)


def word(state):
    return OK if state in CLEAR else WAIT if state in CAND or state == "抜けていない" else NG


def brk_txt(state, brk):
    if state == "抜けていない": return "まだ抜けていない"
    if state in CAND: return f"{hm(brk)} に抜けたが確かめ前({state})"
    if state in CLEAR: return f"{hm(brk)} に抜けて確かめ済み({state})"
    return f"抜け失敗({hm(brk)} に抜けた後、中へ戻って閉じた)"


def state3(d, r, t):  # K33
    """K33: 首・三つ・線に同じ決まり。-> (答え, 文, 抜けの読みに使った物 or None)"""
    T, s = C.when(r)
    if t["side"] and t["side"] != s: return NG, "入る向きと逆の型", None
    if t["broke"]: return NG, "崩れた型(首を抜けた後に山(底)を超えた)", None
    tf = t["tf"]
    if t["kind"] == "線":
        o = F7.line(d, r, s, tf); st, brk = o["note"], o["brk"]
        assert o["name"] == t["name"], (r["id"], o["name"], t["name"])
        if o["after"]: return NG, f"三角が終わった後の抜け({hm(brk)}。2本が交わった後)", None
        if r["形"] == "e2":
            _n, u, l = C.pattern_lines(d, T, tf); up, dn = u["ln"], l["ln"]
        else:
            D, bl, _cf = F7.TRI["v"]; y = bl.loc[r["id"][:-3] if r["形"] == "c_cf" else r["id"]]; up, dn = D.line(d, y, "upper"), D.line(d, y, "lower")
        ln = up if s > 0 else dn; key = ("線", tf, ln)
        if st == "抜けていない" and "フラッグ" not in t["name"] and FB2.crossed(d, tf, up, dn, d.n_at("M5", T) - 1):
            return NG, "抜けないまま 2 本の線が交わった(三角が終わった)", key
        return word(st), f"入る向きの線(今の値段 {float(read.v6h.at(ln, d.n_at(tf, T))):.3f}): {brk_txt(st, brk)}", key
    top = t["side"] < 0
    if t["kind"] == "三つ":
        x = D3.triple(d, T, tf, s); bad = [] if x["tri_extreme"] == OK else ["一番外でない"]
        if not min(float(x["tri_d1_atr"]), float(x["tri_d2_atr"])) >= 1.5 - 1e-9: bad.append(f"間の振れ {x['tri_d1_atr']}・{x['tri_d2_atr']}ATR(1.5以上が要る)")
        neck, b_t = t["te"]["neck_px"], t["te"]["pts_t"][2]
    elif t.get("scene"):
        q = t["scene"]; bad = []
        if not q["extreme"]: bad.append("型より外が左の20本にある")
        if q["head"] is not None and q["head"] < .5 - read.EPS: bad.append(f"頭が肩より{q['head']:.2f}ATRしか出ていない(0.5以上)")
        if q["broke"]: return NG, f"崩れた型({hm(q['broke'])} の終値が一番外を越えた)", None
        neck, b_t = q["neck"], q["tops"][-1][0]
    else:                                                        # 形は抜けを見る前に(三つ・首の線の場面と同じ順)
        neck, b_t = t["q"]["neck_px"], t["q"]["b_t"]; n = CC.neck_cols(d, T, tf, t["q"]["name"]); bad = []
        if n["neck_is_extreme"] != OK: bad.append("一番外でない(左20本にもっと外がある)")
        if n["neck_head_out"] == NG: bad.append(f"頭が肩より{n['head_out_atr']}ATRしか出ていない")
    if bad: return NG, "形がはっきりしない: " + "・".join(bad), None
    j = DT.judge(d, T, tf, dict(neck_px=neck, b_t=b_t), top, tf); st = j["state"]; ans = word(st)
    extra = f"(決めた足の終値は首の外 {j['atr']}ATR)" if st in CLEAR + CAND and j["atr"] != "" else ""
    return ans, f"首 {neck:.3f}: {brk_txt(st, j['brk_t'])}{extra}", ("首", tf, neck, b_t, top)


def k38(d, r, t):  # K38
    if t.get("scene"):
        q = t["scene"]; _T, s = C.when(r)
        if t["side"] != s: return NG, "入る向きと逆の型"
        bad = []
        if not q["extreme"]: bad.append("型より外が左の20本にある")
        if q["head"] is not None and q["head"] < .5 - read.EPS: bad.append(f"頭が肩より{q['head']:.2f}ATRしか出ていない(0.5以上)")
        if q["broke"]: bad.append(f"崩れた({hm(q['broke'])})")
        return (NG, "形の決まり: " + "・".join(bad)) if bad else (OK, "左20本でも一番外" + (f"・頭が肩より {q['head']:.2f}ATR" if q["head"] is not None else "") + "・崩れていない")
    a, w = S2.shape(d, r, t)
    w = re.sub(r"入る向きと逆の型\(.*\)$", "入る向きと逆の型", w); w = re.sub(r"崩れた型\(.*\)$", "崩れた型", w)
    if a == OK and t["kind"] == "首":
        n = CC.neck_cols(d, C.when(r)[0], t["tf"], t["q"]["name"]); w = f"左20本でも一番外(頭の出 {n['head_out_atr'] or '—'}ATR)・崩れていない"
    return a, w


def pick(d, r, c, old):
    """見る型。線の場面でない行は FS2 で選んだ型。首の線の場面は (a)。"""
    i = r["id"]; T, s = C.when(r); tf = c["TF"][i]; tf = tf if tf in ("M5", "M15") else "M15"; tf3 = c["D33"].足.get(i, tf)
    cand = {"線": S2.line_type(d, r, c), "首": S2.neck_type(d, r, tf, s), "三つ": S2.tri_type(d, r, tf3, s), "首逆": S2.neck_type(d, r, tf, -s), "三つ逆": S2.tri_type(d, r, tf3, -s)}
    if i in c["N"]:
        q = c["Q"][i]; low = "底" in q["name"] or q["name"] == "逆三尊"
        scene = dict(kind="首", name=q["name"], tf=q["tf"], pts=q["pts"], side=1 if low else -1, broke=False, scene=q, tops=[t for t, _p in q["tops"]])
        if state3(d, r, scene)[0] == OK: return scene, "a"
        for k in ("線", "首", "三つ"):
            t = cand[k]
            if t and not (k != "線" and t["name"] == scene["name"] and t["tf"] == scene["tf"]) and state3(d, r, t)[0] == OK: return t, "a○"
        return scene, "a"
    if not old["chosen"]: return None, "型なし"
    seen, _sc = S2.seen_types(d, r, c, cand)
    for t in [cand["線"], cand["首"], cand["三つ"], cand["首逆"], cand["三つ逆"], seen["K38"], seen["K33"]]:
        if t and S2.sig(t) == old["chosen"] and t["pts"]: return t, old["rule"]
    raise AssertionError((i, old["chosen"]))


def one(d, r, c, old, cur):
    t, rule = pick(d, r, c, old)
    if t is None:
        why = "見る型が無い(三角・ウェッジ・旗の線も、首の型も、三つの山・底も無い)"
        return dict(new=dict(K33=NG, K34=NA, K38=NG, K39=NA), why={k: why for k in ITEMS}, t="", name="", rule=rule, key=None, kind="")
    _T, s = C.when(r); new, why = {}, {}; head = label(d, t)
    new["K33"], w, key = state3(d, r, t); why["K33"] = f"{head}。{w}"
    a38, w38 = k38(d, r, t); new["K38"] = a38; why["K38"] = f"{head}。{w38}"
    if t["side"] and t["side"] != s: new["K34"] = NA; why["K34"] = f"{head}。入る向きと逆の型なので対象外"
    elif t["name"] not in S2.DOUBLE: new["K34"] = NA; why["K34"] = f"{head}。首が2点の型ではないので対象外"
    else:
        if t.get("scene"): diff, depth = t["scene"]["diff"], t["scene"]["depth"]
        else:
            A_ = float(d.X["atr"][t["tf"]][d.n_at(t["tf"], _T) - 1 - d.off.get(t["tf"], 0)]); sg = 1 if "山" in t["name"] else -1
            tops = [p for _i, p, k in t["pts"] if k == ("H" if sg > 0 else "L")]; neck = [p for _i, p, k in t["pts"] if k != ("H" if sg > 0 else "L")][0]
            diff = abs(tops[0] - tops[-1]) / A_; depth = sg * ((min if sg > 0 else max)(tops) - neck) / A_
        calc = OK if diff <= .5 + 1e-9 and depth >= 1.5 - 1e-9 else NG
        txt = f"{head}。高さの差 {diff:.2f}ATR(0.5以内)・間の深さ {depth:.2f}ATR(1.5以上)"
        old = cur["K34"] if rule != "a○" else NA
        new["K34"] = old if old in (OK, NG) else calc                  # 同じ型の今の答えは変えない(前からの条件を落とさない)
        m = re.search(r"k34_mid_body_atr': '(-?[\d.]+)'", cur["K34理由"]); body = m[1] if m else ""
        if body and rule != "a○": txt += f"・間の足の実体が首の内側へ {body}ATR(前からの条件 0.5以上)"
        if new["K34"] != calc:
            txt += "。前からの条件(間の足の実体)で ×" if new["K34"] == NG and body and float(body) < .5 else "。前の表の答えのまま(数字との食い違いの理由は未確認)"
        why["K34"] = txt
    if a38 == NG:
        new["K39"] = NG if cur["K39"] in (OK, NG) else NA; why["K39"] = f"{head}。K38={NG} なので{'×' if new['K39'] == NG else '照らさない(対象外)'}"
    else:
        n = d.n_at(t["tf"], _T); pts = t["pts"]; sk = B5.skel(DR, d, t["tf"], n, min(p[0] for p in pts), 2); hit = sum(B5.flags(sk[0], pts, sk[3]))  # K39
        new["K39"] = OK if 4 * hit >= 3 * len(pts) else NG; why["K39"] = f"{head}。K38={OK}。型の点を左右2本の骨組みで照らした {hit}/{len(pts)}(4分の3以上で○)"
    return dict(new=new, why=why, t=S2.sig(t), name=t["name"], rule=rule, key=key, kind=t["kind"])


def inputs():
    c = S2.ctx(); F7.TRI["v"] = c["TRI"]
    old = pickle.loads((S2.WD / "run.pkl").read_bytes()); Y = C.tab("step_fs3_cols").set_index("id")
    return c, old, Y


def run(budget=45):
    t0 = time.time(); c, old, Y = inputs(); d = c["d"]; p = WD / "run.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in c["M"].to_dict("records"):
        i = r["id"]
        if i in done: continue
        done[i] = one(d, r, c, old[i], dict({k: Y.at[i, f"{k}_main"] for k in ITEMS}, K34理由=Y.at[i, "K34_理由"]))
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(c["M"]), f"{time.time() - t0:.0f}秒")


def table():
    done = pickle.loads((WD / "run.pkl").read_bytes()); Y = C.tab("step_fs3_cols"); assert len(done) == 2892
    Z = Y.copy()
    for k in ITEMS:
        Z[f"{k}_main"] = [done[i]["new"][k] for i in Z.id]; Z[f"{k}_理由"] = [done[i]["why"][k] for i in Z.id]
    Z["K33_根拠"] = [done[i]["t"] if done[i]["new"]["K33"] == OK else "" for i in Z.id]
    Z["K38_根拠"] = [done[i]["t"] if done[i]["new"]["K38"] == OK else "" for i in Z.id]
    P = C.tab("step_fs4_cols").set_index("id"); Z["K33_前"] = list(P["K33_前" if "K33_前" in P else "K33_main"].reindex(Z.id))
    G0 = S2.ctx()["G"]["組_合わせ"].reindex(Z.id).to_numpy(); a, b = Z["K33_前"], Z.K33_main
    for g in ("主", "重ね", "全部"):
        m = (a != b) & ((G0 == g) if g != "全部" else True); print("形を先に見た直し K33", g, int(m.sum()), (a[m] + "→" + b[m]).value_counts().to_dict())
    P = P.reindex(Z.id)
    print("前の fs4 からの違い", {c: int((P[c].to_numpy() != Z[c].to_numpy()).sum()) for c in ("K33_main", "K34_main", "K38_main", "K39_main")})
    (C.TAB / "step_fs4_cols.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / 売買未使用。手順FS4(code/step_fs4.py)。まだ/× をそろえ、理由を見る型の数字から作り直した版。勝ち負けは無い。\n" + Z.to_csv(index=False)).encode(), mtime=0))
    bad_name = sum(any(x != done[r.id]["name"] for k in ITEMS for x in NAMES.findall(getattr(r, f"{k}_理由"))) for r in Z.itertuples() if done[r.id]["name"])
    bad39 = sum((m := re.search("K38=(.)", r.K39_理由)) is not None and m[1] != r.K38_main for r in Z.itertuples())
    print("点検 型の名前違い", bad_name, "K39の文のK38違い", bad39)
    G = S2.ctx()["G"]; lab = G["組_合わせ"].reindex(Y.id).to_numpy()
    for k in ITEMS:
        a, b = Y[f"{k}_main"], Z[f"{k}_main"]
        for g in ("主", "重ね", "全部"):
            m = (a != b) & ((lab == g) if g != "全部" else True); print(k, g, int(m.sum()), (a[m] + "→" + b[m]).value_counts().to_dict())
    print("首の線の場面の変わった行", {k: int(((Y[f"{k}_main"] != Z[f"{k}_main"]) & (Y.首の線の場面 == OK)).sum()) for k in ITEMS})
    print("K33 値", Z.K33_main.value_counts().to_dict(), "決め", collections.Counter(o["rule"] for o in done.values()))
    z = [o["why"]["K33"] for o in done.values() if "三角が終わった" in o["why"]["K33"]]
    print("交わりで×", collections.Counter("後の抜け" if "後の抜け" in w else "抜けないまま" for w in z))


def brute(d, r, key, s):
    """state_of を使わない別の書き方。-> 答え"""
    T, _ = C.when(r); br = read.BREAK_ATR; eps = read.EPS
    if key[0] == "線":
        _k, tf, ln = key; c = d.arr["M5"][3]; atr = d.X["atr"]["M5"]
        bars = range(d.n_at("M5", d.end[tf][int(ln[2]) + read.WING[tf]]), d.n_at("M5", T)); sg = s
        level = lambda i: float(read.v6h.at(ln, d.n_at(tf, read.prev5(d, i))))
        a5 = lambda i: atr[i]
    else:
        _k, tf, neck, b_t, top = key; sg = -1 if top else 1; c = d.arr[tf][3]; off = d.off.get(tf, 0); x = d.X["atr"][tf]
        bars = range(int(np.searchsorted(d.end[tf], np.datetime64(b_t, "ns"))), d.n_at(tf, T))
        level = lambda i: neck; a5 = lambda i: x[i - off]
    st = "none"
    for i in bars:
        w = sg * (c[i] - level(i))
        if st == "ok":
            if w <= -br * a5(i) + eps: st = "fail"
        elif st in ("out", "reach"):
            if w <= 0: st = "fail"
            elif st == "reach" and sg * (c[i] - c[i - 1]) > eps: st = "ok"
            else: st = "reach" if w >= br * a5(i) - eps else "out"
        elif w > 0: st = "reach" if w >= br * a5(i) - eps else "out"
    return dict(none=WAIT, out=WAIT, reach=WAIT, ok=OK, fail=NG)[st]


def check():
    c, _old, _Y = inputs(); d = c["d"]; done = pickle.loads((WD / "run.pkl").read_bytes()); G = c["G"]; n = 0; bad = []
    for i, o in done.items():
        if not o["key"] or "交わった" in o["why"]["K33"] or "形がはっきりしない" in o["why"]["K33"]: continue
        r = G.loc[i].to_dict(); n += 1; v = brute(d, r, o["key"], C.when(r)[1])
        if v != o["new"]["K33"]: bad.append((i, o["kind"], o["new"]["K33"], v))
    print("K33 別の書き方(抜けの読み)", n, "行中 違い", len(bad), collections.Counter((b[1], b[2], b[3]) for b in bad), bad[:5])




def pics():
    import importlib.util
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    root = C.HERE.parents[1]
    sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    c, old, Y = inputs(); d, G = c["d"], c["G"]; done = pickle.loads((WD / "run.pkl").read_bytes()); rng = np.random.RandomState(1011)
    main = [str(i) for i in rng.permutation([i for i in done if G.at[i, "組_合わせ"] == "主" and i not in c["N"]])]
    def take(a, b, kind, txt, n): return [i for i in main if Y.at[i, "K33_main"] == a and done[i]["new"]["K33"] == b and done[i]["kind"] == kind and txt in done[i]["why"]["K33"]][:n]
    ids = take(NG, WAIT, "線", "まだ抜けていない", 2) + take(WAIT, NG, "首", "抜け失敗", 1) + take(NG, WAIT, "首", "確かめ前", 1)
    fig = plt.figure(figsize=(14, 16), dpi=80)
    for k, i in enumerate(ids):
        r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[x]) for x in ("入る値段", "損切り", "利確")); o = done[i]; t, _rule = pick(d, r, c, old[i])
        tf, pts = t["tf"], t["pts"]; n = d.n_at(tf, T); lo = max(0, min(min(p[0] for p in pts) - 20, n - 70)); bottom = .745 - .24 * k
        ax = fig.add_axes([.05, bottom, .84, .15]); op, h, l, cl = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; N = n - lo; xs = np.arange(lo, n); assert ends[-1] <= T
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, cl)):
            col = "#e0524a" if cc >= oo else "#3b6fd1"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        ax.plot([p - lo for p, _v, _k in pts if p >= lo], [v for p, v, _k in pts if p >= lo], "o", mfc="none", mec="#222", ms=11, mew=1.6)
        if t["kind"] == "線":
            _n, u, w = C.pattern_lines(d, T, tf) if r["形"] == "e2" else (None, None, None)
            if u is not None: lines = [u["ln"], w["ln"]]
            else:
                D, bl, _cf = F7.TRI["v"]; y = bl.loc[i[:-3] if r["形"] == "c_cf" else i]; lines = [D.line(d, y, "upper"), D.line(d, y, "lower")]
            for ln in lines: ax.plot(range(N), np.where(xs >= int(ln[0]), read.v6h.at(ln, xs), np.nan), color="#b26b00", lw=1.3)
        else:
            v = o["key"][2]; ax.axhline(v, color="#7b2fbf", lw=1.4); ax.text(0, v, f"首 {v:.3f}", color="#7b2fbf", fontsize=9, va="bottom")
        ys = list(l) + list(h) + [E]; pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
        for val, label_, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= val <= y1: ax.axhline(val, color=col, lw=.8, ls="--"); ax.text(N + 2, val, f"{label_} {val:.3f}", color=col, va="bottom", fontsize=8)
            else: ax.text(N + 2, y1 if val > y1 else y0, f"{label_} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=8)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
        ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
        top = bottom + .15
        fig.text(.01, top + .052, f"{i} {r['向き']}  K33 {Y.at[i, 'K33_main']}→{o['new']['K33']}  K34 {o['new']['K34']}・K38 {o['new']['K38']}・K39 {o['new']['K39']}", fontsize=11)
        head, tail = o["why"]["K33"].split("。", 1)
        fig.text(.01, top + .037, head, fontsize=8); fig.text(.01, top + .023, tail, fontsize=9)
        fig.text(.01, top + .008, gate.headline(s, E, sl, tp) + f"   入る時刻 {str(T)[5:16].replace('T', ' ')}UTC(先は描かない)", fontsize=9)
    fig.text(.01, .99, "手順FS4 絵 6  丸=見る型の点 紫=首 茶=型の線  実験・観測専用・入ってよいではない", fontsize=11)
    path = root / "docs/research/v7_scenes/step_fs/FS_06.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB", ids)


if __name__ == "__main__":
    {"run": run, "table": table, "check": check, "pics": pics}[sys.argv[1]]()
