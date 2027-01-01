"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB2(step_fb_cols は変えない)。勝ち負けは読まない。○×は止める条件ではない。
1: 2本の線が交わった後の抜けは K33・軸B に数えない(旗は別)。2: 反対側を先に抜けていた列。3: K39 の骨組みを左右2本・間2本にした比べる列。K34 の空の行を埋める。
python -B step_fb2.py k39(途中で止まっても続きから) | table"""
import gzip
import pickle
import sys
import time
from types import SimpleNamespace
import step_fb_common as C
import step_fb_b as B
np, pd, read = C.np, C.pd, C.read
OK, NG, NA, WAIT, CLEAR, CAND = C.OK, C.NG, C.NA, C.WAIT, C.CLEAR, C.CAND
NEW = ["R0625", "R2444", "X5027", "R2410"]
BROKEN5 = ["R0588", "R0936", "X2099", "X5334", "X5891"]
AFTER = "三角が終わった後の抜け"
WD = C.WORK.parent / "fb2"


def base():
    return pd.read_csv(C.TAB / "step_fb_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)


def got(n, folder=C.WORK):
    return pickle.loads((folder / f"{n}.pkl").read_bytes())


def ix(d, tf, t):
    return int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))


def crossed(d, tf, up, dn, i5):
    """5分足 i5 を読む時(state_of と同じ線の添字)に、上の線が下の線の下か同じ。"""
    m = d.n_at(tf, read.prev5(d, i5))
    return bool(read.v6h.at(up, m) <= read.v6h.at(dn, m))


def opposite_first(d, tf, up, dn, s, own5):
    """反対側の線(s の逆)を K28 の決まり(0.3×5分ATR 以上外+次の足がさらに外)で、own5 より前に抜けていたか。-> 決まった足の時刻 or "" """
    ln, sg = (dn if s > 0 else up), -s
    born = int(ln[2]) + read.WING[tf] + 1; z0 = d.n_at("M5", d.end[tf][born - 1]); c = d.arr["M5"][3]; a5 = d.X["atr"]["M5"]
    for i in range(z0, own5 - 1):
        dist = sg * (c[i] - read.v6h.at(ln, d.n_at(tf, read.prev5(d, i))))
        if dist > 0 and dist >= read.BREAK_ATR * a5[i] - read.EPS and sg * (c[i + 1] - c[i]) > read.EPS and not crossed(d, tf, up, dn, i + 1):
            return str(d.end["M5"][i + 1])[:16]
    return ""


def tri_lines():
    """三角の行(c・c_cf)の2本と、入る向きの抜けの足。-> id -> (元の id, 足)"""
    D = C.load("fb2db", "step_db_tri.py")
    bl = pd.read_csv(C.TAB / "step_bl_tri.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
    cf = pd.read_csv(C.TAB / "step_cx2_tri_confirmed.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    return D, bl, cf


def tri_one(d, D, bl, cf, r):
    i, shape = r["id"], r["形"]; i0 = i[:-3] if shape == "c_cf" else i; y = bl.loc[i0]; tf = y.tf; s = 1 if r["向き"] == "買い" else -1
    up, dn = D.line(d, y, "upper"), D.line(d, y, "lower")
    if shape == "c_cf": t = cf.at[i0, "届いた足_終わり"]
    else: t = y.c_break_t if D.SIDE.get(y.c_side) == s else ""
    o = dict(tf=tf, brk_t=t[:16], name=y["name"], up=up, dn=dn, after=False, opp=None)
    if not t: return o
    j = ix(d, tf if shape == "c" else "M5", t)
    own5 = int(np.searchsorted(d.end["M5"], d.end[tf][j - 1], "right")) if shape == "c" else j
    m = j if shape == "c" else d.n_at(tf, read.prev5(d, j))
    o["after"] = "フラッグ" not in y["name"] and bool(read.v6h.at(up, m) <= read.v6h.at(dn, m))
    o["opp"] = opposite_first(d, tf, up, dn, s, own5)
    return o


# ---------------- K39 ----------------
def skel(DR, d, tf, n, first, k):
    """step_dr_cols.skeleton と同じ。左右の本数と間の最少の本数だけ k。"""
    s = max(0, first - 20); _, h, l, c = (v[s:n] for v in d.arr[tf])
    pr = DR.old_port.Prep(SimpleNamespace(h=np.asarray(h, float), l=np.asarray(l, float), c=np.asarray(c, float)), lb=k)
    atr = float(pr.tr[-14:].mean())
    return [(s + i, float(p), kind) for i, p, kind in DR.old_port.zigzag(DR.old_port.swings(pr, 0, n - s, lb=k), atr, gap=k)], atr


def hits(zz, atr, pts):
    return sum(any(kind == kk and abs(i - j) <= 2 and abs(p - pp) <= .25 * atr + 1e-9 for j, pp, kk in zz) for i, p, kind in pts)


def parse(d, tf, text):
    out = []
    for q in text.split(" "):
        t, kind, price, _h = q.rsplit(":", 3); out.append((ix(d, tf, t), float(price), kind))
    return out


def run_k39(budget=45):
    """K39 が ○× の行ぜんぶ: 今の型の点を作り、左右3本(今の答えの合った数の確かめ)と2本の合った数。"""
    t0 = time.time(); DR = C.load("fbdr", "step_dr_cols.py"); DS = C.load("fb2ds", "step_ds_cols.py"); d, d2 = C.DN.load(); M = C.main_rows().set_index("id", drop=False)
    X = base().set_index("id"); R = C.tab("step_dr_cols").set_index("id"); S = C.tab("step_ds_cols").set_index("id")
    p = WD / "k39.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    want = [i for i in X.index if X.at[i, "K39_fb"] in (OK, NG) and i not in done]
    rows = None
    for i in want:
        r = M.loc[i].to_dict(); T, _s = C.when(r)
        if X.at[i, "K39_点"]: tf, text, now = X.at[i, "K39_型の足"], X.at[i, "K39_点"], X.at[i, "K39_合った点"]; src = "手順FB"
        elif i in R.index and R.at[i, "K39_points"]: tf, text, now = R.at[i, "K39_tf"], R.at[i, "K39_points"], R.at[i, "K39_zz_match"]; src = "手順DR"
        else: tf = text = ""; now = S.K39_zz_match.get(i, ""); src = "手順DS"
        pts = None
        if text: pts = parse(d, tf, text)
        if not text or (i in S.index and src == "手順DR" and S.at[i, "K39_zz_match"] != now):
            if rows is None: rows = {q["id"]: q for q in DS.rows()}
            q = rows[i]; tf = q["tf"]; pts, _nm = DR.pattern_points(d2 if tf == "H1" else d, q); now = S.K39_zz_match.get(i, ""); src = "手順DS"
        if not pts: done[i] = dict(src=src, why="型の点が作れない")
        else:
            n = d.n_at(tf, T); first = min(q[0] for q in pts)
            done[i] = dict(src=src, tf=tf, now=now, h3=hits(*skel(DR, d, tf, n, first, 3), pts), h2=hits(*skel(DR, d, tf, n, first, 2), pts), n=len(pts), pts=pts)
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done))
    print("K39 の点", len(done), "/", int(X.K39_fb.isin([OK, NG]).sum()), f"{time.time() - t0:.0f}秒")


# ---------------- 表 ----------------
def k34_points(d, D3, r, name, tf):
    """K38 が使った二つの山・底の点。-> dict か None"""
    T, _s = C.when(r); top = name == "二つの山"; q = D3.double(d, T, tf, name)
    if q is None: return None
    _o, h, l, c = d.arr[tf]; a, b = q["a"], q["b"]
    j = a + 1 + int(np.argmin(l[a + 1:b]) if top else np.argmax(h[a + 1:b]))
    O = d.arr[tf][0]; f = max if top else min; g = min if top else max
    near = g(f(O[i], c[i]) for i in (a, b)); far = c[a + 1:b].min() if top else c[a + 1:b].max()
    diff = abs(q["a_px"] - q["b_px"]) / q["atr"]; body = float(near - far if top else far - near) / q["atr"]
    return dict(tf=tf, diff=diff, depth=q["depth_atr"], body=body, a_t=q["a_t"], a_px=q["a_px"], b_t=q["b_t"], b_px=q["b_px"], v_t=str(d.end[tf][j])[:16], v_px=q["neck_px"])


def build():
    d, d2 = C.DN.load(); X = base().set_index("id", drop=False); M = C.main_rows().set_index("id", drop=False); TF = C.tfs()
    a = got("a"); k39 = got("k39", WD); E = C.tab("step_ea_axes").set_index("id"); K38 = C.tab("step_dl2d_k38").set_index("id")
    D3 = C.load("fbd3", "step_dn3_build.py"); D, bl, cf = tri_lines(); DRm = C.load("fbdr", "step_dr_cols.py")
    AX = got("axes", WD / "add4"); CKA = got("ckA", WD / "add4"); N38 = got("k38", WD / "add4"); N23 = got("k23my", WD / "add4")
    out = []; tri_after = []; five = {}
    for i in X.index:
        x, r = X.loc[i], M.loc[i].to_dict(); shape = x["形"]; T, s = C.when(r); E_ = float(r["入る値段"])
        o = dict(id=i, K33_fb2=x.K33_m162, K33_理由_fb2=x.K33_理由, ax_pat_fb2=x.ax_pat_m162, K29_fb2=x.K29_m162, K30_fb2=x.K30_m162, axis_n_fb2=x.axis_n_m162, 軸B_理由_fb2=x.軸B_理由,
                 K33_反対側を先に抜けていた=NA, 反対側の理由="三角・ウェッジ・旗の線の型が無い", 反対側を抜けた足="",
                 K39_左右2本=x.K39_fb, K39_左右2本_合った点="", K34_fb2=x.K34_fb, K34_理由_fb2=x.K34_理由, K34_深さATR_fb2=x.K34_深さATR, K38_fb2=x.K38, K38_型の名前_fb2=x.K38_型の名前, K39_fb2=x.K39_fb, K23_fb2=x.K23_fb)
        # 1・2
        after = False; own = None
        if shape == "e2":
            p = a.get(i)
            if p and p["state"]:
                if p["state"] in CLEAR + CAND and p["brk_t"]:
                    up, dn = (p["ln"], p["other_ln"]) if s > 0 else (p["other_ln"], p["ln"]); own5 = ix(d, "M5", p["brk_t"])
                    after = "フラッグ" not in p["pat"] and crossed(d, p["tf"], up, dn, own5)
                    own = (p["tf"], up, dn, own5, after)
                else: o["反対側の理由"] = f"入る向きの線を抜けていない(状態={p['state']})"
        else:
            z = tri_one(d, D, bl, cf, r)
            if z["after"]: tri_after.append(i)
            if z["brk_t"]:
                o.update(K33_反対側を先に抜けていた=NA if z["after"] else OK if z["opp"] else NG, 反対側の理由=f"入る向きの抜けは{AFTER}" if z["after"] else "", 反対側を抜けた足="" if z["after"] else z["opp"])
            else: o["反対側の理由"] = "入る向きと三角の抜けの向きが違う"
        if own:
            tf, up, dn, own5, after = own
            if after: o.update(反対側の理由=f"入る向きの抜けは{AFTER}")
            else:
                w = opposite_first(d, tf, up, dn, s, own5); o.update(K33_反対側を先に抜けていた=OK if w else NG, 反対側の理由="", 反対側を抜けた足=w)
        if after:
            old = x.K33 if x.K33 == OK or x.K33 == x.K33_m162 else x.K33 or NG
            if x.K33_m162 != x.K33: o.update(K33_fb2=old, K33_理由_fb2=f"{AFTER}は数えない(抜けた足 {a[i]['brk_t']})。答えは首の型・三つの山・底の {old}")
            if i in E.index:
                e = E.loc[i]; ax = x.ax_pat; n = sum(v == OK for v in (e.ax_fib, ax, e.ax_flip))
                o.update(ax_pat_fb2=ax, K29_fb2=OK if n == 3 else NG, K30_fb2=OK if n >= 2 else NG, axis_n_fb2=str(n))
                if x.ax_pat_m162 != ax: o["軸B_理由_fb2"] = f"{AFTER}は軸Bに数えない"
        # 増えた4行
        if i in NEW:
            y = AX["step_dn3_k33"].set_index("id").loc[i]; q = AX["step_dn3_axes"].set_index("id").loc[i]
            o.update(K33_fb2=y.K33_all, K33_理由_fb2=f"増えた行を材料から作成: 首の型={y.K33_main}、三つの山・底={y.K33_tri3}、三角の線の型は無い", ax_pat_fb2=q.ax_pat, K29_fb2=q.K29, K30_fb2=q.K30, axis_n_fb2=q.axis_n, 軸B_理由_fb2="増えた行を材料から作成(step_ea_axes・step_dn3_build の式)")
            g = AX["step_dn3_k34"]; g = g.set_index("id") if len(g) else g
            if i in g.index: o.update(K34_fb2=g.at[i, "K34_mid15"], K34_理由_fb2=f"{g.at[i, '型']} 間の振れ {g.at[i, 'depth_atr']}ATR", K34_深さATR_fb2=g.at[i, "depth_atr"])
            else:
                now = CKA[i]["K34"]; assert now == NA, (i, now); o.update(K34_fb2=NA, K34_理由_fb2="二つの山・底の型でない(間の深さは見ない)")
            k = N38[i]; name = str(k["K38_name"]).split("(")[0]; o.update(K38_fb2=k["K38"], K38_型の名前_fb2=name, K39_fb2=k["K39"])
            if k["K39"] == NA and k["K38"] == OK:
                o["K39_fb2"] = B.k39(d, d2, r, dict(K38_name=k["K38_name"], K38_kind=k["K38_kind"]), TF[i], DRm)["K39_fb"]
            o["K39_左右2本"] = o["K39_fb2"]; o["K23_fb2"] = N23[i]["K23_entry"]
        # 3
        if i in k39 and "h2" in k39[i]:
            v = k39[i]; ok38 = K38.K38.get(i, "") == OK
            if ok38 or x.K39_fb == OK: o["K39_左右2本"] = OK if 4 * v["h2"] >= 3 * v["n"] else NG
            o["K39_左右2本_合った点"] = f"{v['h2']}/{v['n']}"
        elif i in k39: o["K39_左右2本"] = x.K39_fb
        # K34 の空の5行
        if i in BROKEN5:
            name = K38.K38_name[i].split("(")[0]; q = k34_points(d, D3, r, name, TF[i]) if name in ("二つの山", "二つの底") else None
            if q is None: o.update(K34_fb2=NA, K34_理由_fb2="型の点が無い")
            else:
                ans = OK if q["diff"] <= .5 + 1e-9 and q["depth"] >= 1.5 - 1e-9 and q["body"] >= .5 else NG
                two = OK if q["diff"] <= .5 + 1e-9 and q["depth"] >= 1.5 - 1e-9 else NG
                five[i] = dict(q, ans=ans, two=two, name=K38.K38_name[i])
                o.update(K34_fb2=ans, K34_深さATR_fb2=round(q["depth"], 3), K34_理由_fb2=f"K38 が使った{K38.K38_name[i]}({q['tf']}足)の点: 山の差{q['diff']:.2f}ATR(0.5以内)・間の実体{q['body']:.2f}ATR(0.5以上)・間の振れ{q['depth']:.2f}ATR(1.5以上)")
        out.append(o)
    return pd.DataFrame(out).fillna(""), tri_after, five


def table():
    Y, tri_after, five = build(); X = base(); assert list(Y.id) == list(X.id) and len(Y) == 2892
    head = "# 実験。観測専用 / 売買未使用。手順FB2。id と step_fb_cols から変える列だけ(列名の末尾 _fb2 が今の案)。止める条件ではない。勝ち負けは無い。作り方 code/step_fb2.py。\n"
    (C.TAB / "step_fb2_cols.csv.gz").write_bytes(gzip.compress((head + Y.to_csv(index=False)).encode(), mtime=0))
    (WD / "tri.pkl").write_bytes(pickle.dumps((tri_after, five)))
    m = (X["組_合わせ"] == "主").values
    for old, new in (("K33_m162", "K33_fb2"), ("ax_pat_m162", "ax_pat_fb2"), ("K29_m162", "K29_fb2"), ("K30_m162", "K30_fb2"), ("axis_n_m162", "axis_n_fb2"), ("K34_fb", "K34_fb2"), ("K39_fb", "K39_左右2本"), ("K39_fb", "K39_fb2"), ("K23_fb", "K23_fb2"), ("K38", "K38_fb2")):
        c = X[old] != Y[new]; print(new, "変わる 全部", int(c.sum()), "主", int((c.values & m).sum()), (X[old][c].replace("", "空") + "→" + Y[new][c]).value_counts().to_dict())
    c = (X.K33_m162 != Y.K33_fb2) & ~X.id.isin(NEW); print("戻った主", sorted(Y.id[c.values & m]), "主以外", sorted(Y.id[c.values & ~m]))
    for lab, z in (("全部", Y), ("主", Y[m])): print("反対側", lab, z.K33_反対側を先に抜けていた.value_counts().to_dict())
    print("空", {k: Y.id[Y[k] == ""].tolist()[:8] for k in ("K33_fb2", "K29_fb2", "K34_fb2", "K39_fb2", "K39_左右2本", "K23_fb2", "K38_fb2") if (Y[k] == "").any()})
    P = C.tab("step_dw6_main").set_index("id"); names = X.set_index("id")
    t = X[["id", "形", "K33", "組_合わせ"]]; K = C.tab("step_ck_facts")
    k25 = C.tab("step_fa_cols").set_index("id").K25_new; k28s = C.tab("step_ck_items").set_index("id").K28; k28c = C.tab("step_cx2_trirows5").set_index("id").K28
    print("三角の行で抜けの足が交わった後", len(tri_after), [(i, names.at[i, "組_合わせ"][:1], "K33=" + names.at[i, "K33"], "K25=" + k25.get(i, ""), "K28=" + (k28c if names.at[i, "形"] == "c_cf" else k28s).get(i, "")) for i in tri_after])
    for i, q in five.items(): print("K34", i, q["name"], q["tf"], f"1:{q['a_t']} {q['a_px']:.3f} 谷(首){q['v_t']} {q['v_px']:.3f} 2:{q['b_t']} {q['b_px']:.3f} 差{q['diff']:.2f} 実体{q['body']:.2f} 振れ{q['depth']:.2f} -> {q['ans']}(2条件だけ {q['two']})")
    ratio(Y, X)


def ratio(Y, X):
    k = C.tab("step_dl2d_k38").set_index("id"); kind = X.id.map(k.K38_kind).fillna("") + ":" + X.K38_型の名前
    k39 = got("k39", WD); bad = [i for i, v in k39.items() if "h3" in v and v["now"] and f"{v['h3']}/{v['n']}" != v["now"]]
    print("左右3本で今の合った数が再現しない行", len(bad), bad[:6], "点が作れない", sum("h3" not in v for v in k39.values()))
    sel = (X.K39_fb.isin([OK, NG]) & ((X.id.map(k.K38) == OK) | (X.K39_fb == OK))).values
    for lab, mask in (("K38○の行(全部)", sel), ("K38○の行(主)", sel & (X["組_合わせ"] == "主").values)):
        t = pd.DataFrame(dict(kind=kind[mask].values, a=(X.K39_fb[mask] == OK).values, b=(Y["K39_左右2本"][mask] == OK).values))
        g = t.groupby("kind").agg(n=("a", "size"), a=("a", "sum"), b=("b", "sum"))
        print(lab, len(t), "○ 3本", int(t.a.sum()), "2本", int(t.b.sum()), {i: f"{r.a}/{r.n}→{r.b}/{r.n}" for i, r in g.iterrows()})


if __name__ == "__main__":
    {"k39": run_k39, "table": table}[sys.argv[1]]()
