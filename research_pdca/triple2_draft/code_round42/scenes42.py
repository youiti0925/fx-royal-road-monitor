"""1: 点検役の答えがある場面(28〜38回目)と、所有者が ○ と答えた形を1行ずつ。判断の足までの値だけ。"""
import lib42 as Z
from lib42 import np, pd, View, geometry, two_necks
import glob

R = Z.ROOT
rd = lambda f: pd.read_csv(R / f, encoding="utf-8-sig")
SIDE = {"売り": "short", "買い": "long", "short": "short", "long": "long"}
TF = {"L0": "M15", "S1": "M5", "S2": "M5", "S6": "M15", "S3": "M1", "S4": "M1", "S5": "M15"}
V3 = {}


def view(b, tf, side, k=3):
    key = (tf, side, k)
    if key not in V3:
        V3[key] = View(b, tf, 1 if side == "long" else -1, k)
    return V3[key]


def verdicts():
    """作った本人とは別の点検役の答え(28〜38回目)。40回目は作った本人だけなので印を付ける。"""
    out = []
    add = lambda rnd, grp, side, time, form, v, why, who="別の点検役", tf="", ver="": out.append(dict(round=rnd, group=grp, side=SIDE[side], time=str(pd.Timestamp(time)), form_word=form, verdict=v, reason=why, judge=who, tf_hint=tf, line_verdict=ver))
    for r in rd("round28/eye_check_checker.csv").to_dict("records"):
        add(28, r["組"] + "_" + r["版"], r["向き"], r["判断の時UTC"], r["形"], r["b入る所"], f'{r["aの理由"]} / {r["bの理由"]}', ver=r["a線と形"], tf="M15" if r["版"] == "big" else "")
    for r in rd("round31/eye_check_checker.csv").to_dict("records"):
        add(31, r["組"], r["向き"], r["判断の時UTC"], r["形"], r["答え"], r["理由"], tf="M15")
    for r in rd("round32/eye_check_checker.csv").to_dict("records"):
        add(32, f'{r["pass"]}_{r["group"]}', r["side"], r["decision_time_utc"], r["form"], r["verdict"], r["reason"])
    for r in rd("round33/eye_check_checker.csv").to_dict("records"):
        add(33, "", r["side"], r["time_utc"], "", r["判定"], r["理由"], tf="M15")
    for n in (34, 36):
        for r in rd(f"round{n}/eye_check_checker.csv").to_dict("records"):
            add(n, r["group"], r["side"], r["decision_utc"] if n == 34 else r["time"], r["form"], r["verdict"], r["reason"], tf="M1" if "1分足" in r["group"] else TF.get(r.get("ladder"), ""))
    for r in rd("round38/eye_check_checker.csv").to_dict("records"):
        add(38, r["版"], r["向き"], r["判断の時(UTC)"], r["形"], r["判定"], r["理由"], ver=r["人もその形を引く"], tf="M15" if r["版"].startswith("15") else "M5")
    e, p = rd("round40/eye_check.csv"), rd("round40/pictures.csv")
    for r in e.to_dict("records"):
        q = p[p.no == r["番号"]].iloc[0]
        add(40, r["入り方"], q["side"], r["判断の時"], q["form"], r["判定"], r["理由"], who="作った本人だけ", tf="M5")
    return pd.DataFrame(out)


def store():
    """場面の点の位置がある表を全部集める。"""
    need = ["side", "time", "form", "shape", "kind", "test1_i", "anchor_i", "low2_i", "right_i", "neck_i", "brk_i", "break_i", "s", "b", "c1", "c2", "s_i", "b_i", "c1_i", "c2_i", "low_i", "low3_i", "a1", "i", "tf", "ladder"]
    out = []
    files = [f"round{n}/{x.split('/')[-1]}" for n in (28, 31, 32, 33, 34, 36, 25, 16) for x in sorted(glob.glob(str(R / f"round{n}/*.csv"))) if any(w in x.split("/")[-1] for w in ("scenes", "existing", "entries", "events_pts3"))]
    for f in files + ["round40/pictures.csv"]:
        d = rd(f)
        if not {"side", "time", "i"} <= set(d):
            continue
        d = d[[c for c in need if c in d]].copy()
        if "tf" not in d:
            d["tf"] = d.ladder.map(TF) if "ladder" in d else "M5"
        d["tf"] = d.tf.fillna("M15")
        out.append(d.assign(src=f))
    for ver, tf in (("15分足(前)", "M15"), ("5分足(今)", "M5")):
        f = Z.SCR / f"r38_{tf}.pkl"
        d = pd.read_pickle(f)
        out.append(d[[c for c in need if c in d]].assign(tf=tf, src="38回目を作り直した表"))
    return pd.concat(out, ignore_index=True)


def points(V, r):
    """場面の行から 点(谷)・首・抜けた足。"""
    g = lambda k: int(r[k]) if k in r and r[k] == r[k] and r[k] not in (None, "") else -1
    i = g("i")
    if str(r.get("form")) in ("hs", "double") and g("test1_i") >= 0:
        p, q, A, nb = g("test1_i"), g("low2_i"), g("anchor_i"), g("neck_i")
        if A < 0:
            A = g("low_i")
        if r["form"] == "hs":
            n1, n2 = two_necks(V, p, A, q)
            return "三尊", [p, A, q], [x for x in (n1, n2) if x >= 0] or [nb], g("brk_i"), i, (n1 >= 0) + (n2 >= 0)
        return "二番底・天井", [p, q], [nb], g("brk_i"), i, 1
    if str(r.get("form")) == "C3":
        A, a1, q = g("low_i"), g("a1"), g("low3_i")
        if min(A, a1, q) < 0 or q <= A:
            return None
        b = g("break_i")
        return "小さい波C3", [A, q], [a1], b if b >= 0 else i, i, 1
    if str(r.get("form")) == "C2":
        A, a1, b = g("low_i"), g("a1"), g("break_i")
        return ("小さい波C2(谷1つ)", None, [a1], b if b >= 0 else i, i, 1) if min(A, a1) >= 0 else None
    s, b, c1, c2 = (g(k) if g(k) >= 0 else g(k + "_i") for k in ("s", "b", "c1", "c2"))
    if min(s, b, c1, c2) >= 0:
        k = g("brk_i") if g("brk_i") >= 0 else (g("break_i") if g("break_i") >= 0 else i)
        return "旗・三角・くさび", (s, b, c1, c2), None, k, i, 0
    return None


def line_shape(V, q, brk, i):
    s, b, c1, c2 = q
    U = lambda x: V.h[s] + (V.h[b] - V.h[s]) / (b - s) * (x - s)
    D = lambda x: V.l[c1] + (V.l[c2] - V.l[c1]) / (c2 - c1) * (x - c1)
    j = int(np.searchsorted(V.h4end, V.end[i], side="right")) - 1
    A = s + int(np.argmin(V.l[s:brk + 1]))
    size = V.h[s:brk + 1].max() - V.l[A]
    w = brk - s
    before = V.h[max(0, s - w):s + 1]
    return dict(tf=V.tf, size_銭=round(100 * size, 1), size_atr=size / V.a[i], size_atr4=size / V.h4atr[j], bars_first_to_break=w,
                hours_first_to_break=(V.end[brk] - V.end[s]) / np.timedelta64(1, "h"), lead_over_size=(before.max() - V.l[A]) / size,
                decision_above_neck_atr=(V.c[i] - U(i)) / V.a[i], bars_break_to_decision=i - brk, width_start_atr=(U(s) - D(s)) / V.a[i])


def place(big, b, side, time):
    """判断の時の、4時間足の大きい波の中の場所(big_wave/code の波)。"""
    X = big[1 if side == "long" else -1]
    t = int(np.searchsorted(b["E"].end.values, np.datetime64(pd.Timestamp(time)), side="right")) - 1
    w = X.wave(t)
    if w is None:
        return dict(big_wave="無い")
    low = X.l[w.e5 + 1:t + 1].min()
    return dict(big_wave="有る", wave_deepest=(w.end - low) / (w.end - w.start), wave_now=(w.end - X.c[t]) / (w.end - w.start), wave_hours_since_end=(b["E"].end.values[t] - b["E"].end.values[w.e5]) / np.timedelta64(1, "h"))


def main():
    P, b = Z.bars()
    ctx = Z.F.context(P, b)
    ix = Z.F.build_index(b, ctx[1])
    big = {s: Z.F._Side(P, b, ctx, ix, s) for s in (1, -1)}
    rows = []
    o = pd.read_csv(Z.OUT / "owner24_points.csv")
    m5 = pd.read_pickle(Z.SCR / "m5_round2.pkl")
    assert len(m5) == len(b["M5"]) and np.allclose(m5.l.values, b["M5"].l.values)
    for r in o.itertuples():
        V = view(b, "M5", r.side)
        pts, necks = [int(x) for x in r.pts.split(";")], [int(x) for x in str(r.necks).split(";")]
        assert str(pd.Timestamp(V.end[r.brk])) == r.time
        fam = {"hs": "三尊", "double": "二番底・天井", "triple": "3回"}[r.form]
        rows.append(dict(group="所有者○24(M169・M170)", round=2, side=r.side, time=r.time, family=fam, verdict="所有者○", judge="所有者", number=r.number, neck_points=len(necks),
                         **geometry(V, pts, necks, r.brk, r.brk), **place(big, b, r.side, r.time)))
    S = store()
    S["time"] = S.time.map(lambda x: str(pd.Timestamp(x)))
    L0 = rd("round16/scenes_L0.csv")
    pg = rd("round16/pictures.csv")
    pg = pg[(pg.ladder == "L0") & (pg.page == "index")].sort_values("number")
    J = verdicts()
    own = pd.DataFrame([dict(round=16, group="所有者「間違ってはない」11(M186)", side=SIDE[r.side], time=str(pd.Timestamp(r.decision_utc)), form_word=r.form, verdict="所有者 控えめな○", reason="", judge="所有者", tf_hint="M15", number=r.number) for r in pg.itertuples()])
    miss = 0
    for v in pd.concat([own, J], ignore_index=True).to_dict("records"):
        m = S[(S.side == v["side"]) & (S.time == v["time"])]
        if v["tf_hint"]:
            m = m[m.tf == v["tf_hint"]]
        fw = str(v["form_word"])
        want = {"hs": "hs", "double": "double", "三尊・逆三尊": "hs", "二番天井・二番底": "double", "C2": "C2", "C3": "C3"}.get(fw)
        if want:
            m = m[m.form == want]
        elif fw in ("SH", "旗", "三角", "平らな三角", "くさび", "flag", "wedge", "tri_sym", "tri_flat"):
            m = m[~m.form.isin(["hs", "double", "C2", "C3"])]
        got = None
        for r in m.to_dict("records"):
            V = view(b, r["tf"], v["side"])
            assert str(pd.Timestamp(V.end[int(r["i"])])) == v["time"], (v, r["src"])
            x = points(V, r)
            if x:
                got = (V, x, r)
                break
        base = {k: v.get(k) for k in ("group", "round", "side", "time", "verdict", "line_verdict", "judge", "reason", "form_word", "number")}
        if got is None:
            miss += 1
            rows.append(dict(base, family="点の位置が無い" if len(m) == 0 else "点が足りない", **place(big, b, v["side"], v["time"])))
            continue
        V, (fam, pts, necks, brk, i, nn), r = got
        if fam == "旗・三角・くさび":
            g = dict(line_shape(V, pts, brk, i), shape=r.get("shape"))
        elif fam.startswith("小さい波C2"):
            A, a1 = int(r["low_i"]), necks[0]
            g = dict(tf=V.tf, size_銭=round(100 * (V.h[a1] - V.l[A]), 1), size_atr=(V.h[a1] - V.l[A]) / V.a[i], size_atr4=(V.h[a1] - V.l[A]) / V.h4atr[int(np.searchsorted(V.h4end, V.end[i], side="right")) - 1],
                     bars_first_to_break=brk - a1, bars_break_to_decision=i - brk)
        else:
            g = dict(geometry(V, pts, necks, brk, i), kind=r.get("kind"))
        rows.append(dict(base, family=fam, neck_points=nn, src=r["src"], **g, **place(big, b, v["side"], v["time"])))
    d = pd.DataFrame(rows)
    f = d.select_dtypes("float").columns
    d[f] = d[f].round(3)
    d.insert(0, "row", range(1, len(d) + 1))
    d.to_csv(Z.OUT / "all_scenes.csv", index=False, encoding="utf-8-sig")
    print(len(d), "点なし", miss)
    print(d.groupby(["round", "family"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
