"""実験。観測専用 / 売買未使用。step_ix_bsbe の本物の場面(python3 -B step_ix_bsbe.py part 秒 / merge)。入る時までに決まる値段と、入り方に当たった所だけ。勝ち負けは計算しない。
場面 = 主の 1,693 + e0 の主の組(step_ef2_e0 の組_合わせが「主」。step_ei.table2 → step_ef.build が、線の場面の全部に e0 の時刻・損切り・利確・2倍以上・持っていたら入らない を当てた表)のうち主に無い物の全部:
 (ア) e2 が来なかった場面(step_bj_e2 の e2_status が「入らない(...)」)、(イ) e2 は来たが主に入っていない場面(直し 2 の 24。理由を列に書く)。どちらも主は「入らない = 0」。"""
import gzip
import io
import pickle
import sys
import time

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

M = sys.modules["ix_bsbe_main"]; B, L, TAB, WORK, ROOT = M.B, M.L, M.TAB, M.WORK, M.ROOT
NS, MIN, M5, PIP, EPS, END = M.NS, M.MIN, M.M5, M.PIP, M.EPS, M.END
picture_gate = M.picture_gate
PT = M._load("ix_bsbe_parts", "step_ix_bsbe_parts.py")
rd = lambda f: PT._read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
num = lambda v: None if v in ("", None) else float(v)
ENTER_NG = "入らない"


def load_real():
    p = WORK / "P.pkl"
    if p.exists(): return pickle.loads(p.read_bytes())
    cols = [s + f for s in ("Bid", "Ask") for f in ("Open", "High", "Low", "Close")]; parts = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime"] + cols, chunksize=50000, encoding="utf-8-sig"):
            t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < END).values
            x = ch.loc[keep, cols].copy(); x["t"] = t[keep].values; parts.append(x)
            if not keep.all(): break
    m = pd.concat(parts).sort_values("t").drop_duplicates("t").reset_index(drop=True)
    assert m.t.max() < END
    P = M.値段(m); P._v = {}
    WORK.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(P))
    return P


class 線:
    """場面の線の値段(5分足の番号 j の所)。斜めは線を延ばす。鏡の試しは A を入れると 2A−値。"""

    def __init__(self, q, A=None):
        self.q = {k: q[k] for k in ("kind", "ltf", "a_t", "a_px", "b_t", "b_px", "line_px")}; self.A = A; self.c = {}

    def __call__(self, P, j):
        if id(P) not in self.c: self.c[id(P)] = L.line_fns(P.B, self.q)[1]
        v = self.c[id(P)](j)
        return v if self.A is None else 2 * self.A - v


def 抜けの始まり(P, q, brk, T):
    """step_fr5_brk.start_of と同じ: 帯(線の足の ATR×0.25、水平は 5 分足。1 pip より小さくしない)より深く戻った最後の足の後で、最初に線の外で閉じた 5 分足の閉じた時刻。
    brk = 前の抜けた足(step_bn_events の brk_t)。-> 文字 か None。"""
    m = P.B["M5"]; e = m["end"]; c = m["c"]; sg = q["s"]; f = 線(q)
    j = int(np.searchsorted(e, NS(brk)))
    if j >= len(e) or e[j] != NS(brk): return None
    b = P.B[q["ltf"]]; ib = int(np.searchsorted(b["end"], NS(q["b_t"]), "left"))
    lo = int(np.searchsorted(e, b["end"][ib - 1], "right"))
    atf = "M5" if q["kind"] == "水平" else q["ltf"]
    z = P.B[atf]; k0 = int(np.searchsorted(z["end"], NS("2022-02-11T00:00"), "right"))
    h, l, cc = (z[x][k0:] for x in "hlc"); pc = np.r_[cc[:1], cc[:-1]]
    w = pd.Series(np.maximum(h, pc) - np.minimum(l, pc)).ewm(alpha=1 / 14, adjust=False).mean().values
    n = int(np.searchsorted(z["end"], NS(T), "right")) - 1 - k0
    wid = max(.25 * float(w[n]), .01)
    over = lambda k: sg * (float(c[k]) - f(P, k))
    k = j
    while k - 1 >= lo and not over(k - 1) < -wid - 1e-9: k -= 1
    s = next((x for x in range(k, j + 1) if over(x) > 1e-9), j)
    return str(e[s])[:16]


def ふだんの差(P, k):
    """step_bj_table.price_cols と同じ: 同じ時刻の前の日(40 日まで見て 20 個)の始値の差のまん中。"""
    Te = P.t[k]; day = np.timedelta64(1, "D"); v = []
    for back in range(1, 41):
        i = int(np.searchsorted(P.t, Te - back * day, "left"))
        if i < P.n and P.t[i] == Te - back * day: v.append(P.ao[i] - P.bo[i])
        if len(v) == 20: break
    return None if not v else round(100 * float(np.median(v)), 1)


def scene_rows():
    """-> (主の表の行 {id: 行}, 主の id の列, 足した id の列(e2 が来ない の後に e2 は来た), ef2_e0)"""
    main = rd("step_dw7_main.csv.gz"); main = main[main["組_合わせ"] == "主"]
    e2 = rd("step_bj_e2.csv.gz").set_index("id"); e0 = rd("step_ef2_e0.csv.gz").set_index("id", drop=False)
    ids = list(main.id)
    rest = e0[(e0["組_合わせ"] == "主") & ~e0.id.isin(ids)]
    no = rest.id.map(e2.e2_status).str.startswith(ENTER_NG)
    added = sorted(rest.id[no]) + sorted(rest.id[~no])
    assert len(ids) == 1693 and not set(ids) & set(added) and len(added) == len(set(added))
    assert (int(no.sum()), int((~no).sum())) == (460, 262), (int(no.sum()), int((~no).sum()))
    return {r["id"]: r for r in main.to_dict("records")}, ids, added, e0


def 入らない理由(i, ev, sg, table):
    """e2 は来たのに主に無い訳。主の表に行があればその組、無ければ主の損切り(s6r)と利確を e2 の時刻で出して 2 倍を見る(step_ei.table と同じ順)。勝ち負けは見ない。"""
    if i in table.index:
        g = table.at[i, "組_合わせ"]
        if g == "重ね": return "持っている間(同じ向きを持っている。主の表の組 = 重ね)"
        assert g.startswith("落ちた") and table.at[i, "2倍以上"] == "×", (i, g)
        return "2倍に届かない(主の表の組 = 落ちた)"
    T, E = ev["e2_t"][:16], float(ev["e2_px"]); st = PT.line_stop(i, T)
    if st is None or not sg * (E - st) > EPS: return "損切りが置けない(主の表に行が無い)"
    tp = PT.targets(T, sg, E)
    if tp is None or not sg * (tp - E) > EPS: return "利確が無い(主の表に行が無い)"
    if 二倍(sg, E, st, tp) != "○": return "2倍に届かない(主の表に行が無い)"
    return "2倍に届かない(主の表に行が無い。ここの 2022 年からの足では壁が足りず利確が作り直せない。主の作りは古い週足の壁も使う)"      # 損切りも利確もある行が無いのは 2 倍だけ(step_ei.table)


def materials(P):
    """場面の材料。-> {id: q}"""
    MAIN, ids, added, e0t = scene_rows()
    e2 = rd("step_bj_e2.csv.gz").set_index("id"); pre = rd("step_bj_pre.csv.gz").set_index("id"); bn = rd("step_bn_events.csv.gz").set_index("id")
    gb = rd("step_gb5_cols.csv.gz").set_index("id"); lt = rd("step_ix_l.csv.gz").set_index("id"); fr = rd("step_fr7_cols.csv.gz").set_index("id")
    bl = rd("step_bl_tri.csv.gz").set_index("id"); tc = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")
    I = pd.concat([rd(f"items45_{p}.csv.gz").assign(p=p) for p in ("halfyear", "2y_extra")]).set_index("id")
    S = pd.concat([pd.read_csv(TAB / (f"scene_lines_{p}.csv.gz" if (TAB / f"scene_lines_{p}.csv.gz").exists() else f"scene_lines_{p}.csv"), comment="#", dtype=str, keep_default_na=False).assign(p=p) for p in ("halfyear", "2y_extra")])
    S = S[S.after_outcome == "戻って返した"]; G = {k: v for k, v in S.groupby(["p", "after_back_t", "side", "line_id"], sort=False)}
    table = rd("step_dw7_main.csv.gz").set_index("id"); PT.parts()
    widths = [(r["入る時刻_utc"], abs(float(r["入る値段"]) - float(r["損切り"]))) for r in MAIN.values()]
    kinds = {"1": "斜め", "2": "首", "3": "首", "4": "水平", "5": "水平"}
    out = {}
    for i in ids + added:
        main = i in MAIN; r = MAIN.get(i)
        tri = main and r["形"] == "c_cf"
        s = 1 if (r["向き"] if main else e0t.at[i, "向き"]) == "買い" else -1
        q = dict(id=i, 主=main, 三角=tri, s=s, 形=r["形"] if main else "e2", e2の結果=e2.at[i, "e2_status"] if not tri else "三角")
        if tri:
            b = bl.loc[i.split("_")[0]]; side = tc.at[i.split("_")[0], "確かめ_向き"]; k = "upper" if side == "上" else "lower"
            x = fr.loc[i]
            q.update(kind="三角", name="三角の線", stf=b.tf, ltf=b.tf, a_t=b[f"{k}_a_t"], a_px=float(b[f"{k}_a_px"]), b_t=b[f"{k}_b_t"], b_px_線=float(b[f"{k}_b_px"]),
                     line_px=None, brk=x["抜けの始まり"] or None, 触=x["戻りの始まり"] or None, 底=None, 山=None)
            T = r["入る時刻_utc"]; q["e0"] = T; q["線値"] = num(lt.at[i, "線の値段_入る時"]); q["ふだん差"] = ふだんの差(P, P.k(T)); q["e0px"] = None
        else:
            p = pre.loc[i]; it = I.loc[i]
            sc = G[(it.p, p["time_utc"], p["side"], it.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").iloc[0]       # 主の e2(step_bj_table.scene)と同じ行
            kind = kinds[sc["type"]]; ev = e2.loc[i]
            q.update(kind=kind, name=sc["name"], stf=it.tf, ltf=sc.tf, a_t=sc.a_t, a_px=float(sc.a_px), b_t=sc.b_t, b_px_線=float(sc.b_px), line_px=float(sc.line_px),
                     触=sc.after_touch_t or None, e0=p["e0_t"], e0px=num(p["e0_px"]))
            if main:
                q.update(底=num(ev["e2_bottom_px"]), 山=num(ev["e2_peak_px"]), 線値=num(ev["e2_line_px"]), ふだん差=num(ev["e2_spread_usual_pips"]), brk=fr.at[i, "抜けの始まり"] or None)
            else:
                q.update(底=None, 山=None, 線値=None, ふだん差=None)
        q["線"] = 線(q | dict(b_px=q["b_px_線"]))
        if not main: q["brk"] = 抜けの始まり(P, q | dict(b_px=q["b_px_線"]), bn.at[i, "brk_t"][:16], q["e0"])
        if not main:
            came = not e2.at[i, "e2_status"].startswith(ENTER_NG)
            q.update(組="e2 は来たが主に入っていない" if came else "e2 が来ない", 理由=入らない理由(i, e2.loc[i], s, table) if came else "e2 が来ない",
                     e2時刻=e2.at[i, "e2_t"][:16] if came else "")
        if main:
            q.update(T=r["入る時刻_utc"], E=float(r["入る値段"]), stop=float(r["損切り"]), tp=float(r["利確"]))
            q["固定幅"] = M.固定幅_前まで(q["T"], widths)
            g = gb.loc[i]; q["波0"], q["波1"] = num(g["K31_波の始まりの値段"]), num(g["K31_波の終わりの値段"])
            if q["波0"] is not None: assert g["K31_波の終わりの時刻"] <= q["T"], (i, "波の終わりが入る時刻より後")
            v = lt.loc[i]
            q["L11"] = v["L11"]; q["節目"] = [float(w) for w in __import__("re").findall(r"[0-9]+\.[0-9]+", v["L11_近い物"])]; q["L6表"] = v["L6"]
            q["b_px"] = q["b_px_線"] if q["kind"] == "首" else None
            if q["kind"] == "首":
                b = P.B[q["ltf"]]; ja, jb = (int(np.searchsorted(b["end"], NS(q[n]), "left")) for n in ("a_t", "b_t"))
                top = q["name"].startswith(("三尊", "二つの山"))
                q["頭px"] = float(b["h"][ja:jb + 1].max() if top else b["l"][ja:jb + 1].min())
        else:
            q.update(T=None, E=None, stop=None, tp=None)
        q["印の損切り"] = float(e0t.at[i, "損切り"]) if (not tri and i in e0t.index) else q["stop"]
        q["e0表"] = None if tri or i not in e0t.index else (float(e0t.at[i, "入る値段"]), float(e0t.at[i, "損切り"]), float(e0t.at[i, "利確"]))
        out[i] = q
    # 主の e0 の値段は、週足の直しを入れた step_rc2_forms を使う
    rc = rd("step_rc2_forms.csv.gz"); rc = rc[(rc["形"] == "e0") & (rc["作れない理由"] == "")]
    for r in rc.itertuples():
        if r.id in out and out[r.id]["e0表"] is not None: out[r.id]["e0表"] = (float(r.入る値段), float(r.損切り), float(r.利確))
    return out


def get_Q(P):
    c = WORK / "Q.pkl"
    if c.exists():
        Q = pickle.loads(c.read_bytes())
    else:
        Q = materials(P)
        c.write_bytes(pickle.dumps({i: {k: v for k, v in q.items() if k != "線"} for i, q in Q.items()}))
    for q in Q.values(): q["線"] = 線(q | dict(b_px=q["b_px_線"]))
    return Q


def 値段を付ける(P, q, t, px, memo):
    """その形で t に px で入る時の (損切り, 利確, 出し方)。その時までの足だけ。主と同じ決まり(s6・t10)。"""
    ts = str(NS(t))[:16]
    if q["主"] and ts == q["T"] and abs(px - q["E"]) < 5e-4: return q["stop"], q["tp"], "表:主"
    if q["e0表"] is not None and ts == q["e0"] and abs(px - q["e0表"][0]) < 5e-4: return q["e0表"][1], q["e0表"][2], "表:e0"
    key = (q["id"], ts, round(px, 3))
    if key not in memo:
        sg = q["s"]
        if q["三角"]:                                                    # 主の後ろだけ: 目印の山谷を t までに越えていたら越えた先の端の 1pip 外
            a, z = P.k(q["T"]), P.k(ts); st = q["stop"]
            if z > a: st = round(sg * min(sg * st, float(P.view(sg)[1][a:z].min()) - PIP), 3)
        else:
            st = PT.line_stop(q["id"], ts)
        memo[key] = (st, PT.targets(ts, sg, round(px, 3)), "作り直し(2022年からの足)")
    return memo[key]


def 二倍(sg, e, st, tp):
    return "○" if picture_gate.check(sg, e, st, tp)[0] else "2倍に足りない"


def e_row(P, q, memo):
    """1 場面の E の全部の形。-> 行(dict)"""
    sg = q["s"]
    o = dict(id=q["id"], 形=q["形"], 向き="買い" if sg > 0 else "売り", 主の組="主" if q["主"] else q["組"], e2の結果=q["e2の結果"],
             主に入っていない理由="" if q["主"] else q["理由"], e2の時刻="" if q["主"] else q["e2時刻"],
             主_時刻=q["T"] or "", 主_値段="" if q["E"] is None else q["E"], 主_損切り="" if q["stop"] is None else q["stop"], 主_利確="" if q["tp"] is None else q["tp"],
             場面の時刻_e0=q["e0"], 抜けの始まり=q["brk"] or "", 線に触れた足=q["触"] or "")
    for name, r in M.E全部(P, q).items():
        st_ = r["状態"]; t = px = st = tp = how = ""; ratio = ""; 前 = ""; 印1 = 印2 = ""; mid = ""
        if st_ == "入る":
            t = str(r["t"])[:16]; px = r["値段"]; mid = "○" if r["途中"] else ""
            stop, target, how = 値段を付ける(P, q, r["t"], px, memo)
            印1, 印2 = M.印(P, q, r["t"])
            st = "" if stop is None else stop; tp = "" if target is None else target
            if stop is None or not sg * (px - stop) > EPS: st_ = "置けない"
            elif target is None or not sg * (target - px) > EPS: st_ = "利確が無い"
            else:
                ratio = 二倍(sg, px, stop, target)
                if ratio != "○": st_ = "見送り(2倍に足りない)"
            前 = "主は入らない" if not q["主"] else "前" if NS(t) < NS(q["T"]) else "同じ" if NS(t) == NS(q["T"]) else "後"
        o.update({f"{name}_状態": st_, f"{name}_時刻": t, f"{name}_値段": px, f"{name}_損切り": st, f"{name}_利確": tp, f"{name}_2倍": ratio, f"{name}_途中入り": mid,
                  f"{name}_主より": 前, f"{name}_出し方": how, f"{name}_印_損切り値に先": 印1, f"{name}_印_線の向こうで閉じた": 印2})
    # E6 の後ろの半分 = 主(e2)。来なかった場面は無い
    o["E6_後半"] = "主と同じ" if q["主"] and not q["三角"] else "無し"
    return o


def s_row(P, q):
    """主の場面の S・R の列。"""
    s = q["s"]; w0 = abs(q["E"] - q["stop"])
    o = dict(主の損切り幅pips=round(100 * w0, 1))
    for name, f in M.S_FORMS.items():
        r = f(P, q); o[name + "_状態"] = r["状態"]; o[name + "_損切り"] = "" if r["損切り"] is None else r["損切り"]
        use = r["状態"] == "使う"
        o[name + "_幅の差pips"] = round(100 * (abs(q["E"] - r["損切り"]) - w0), 1) if use else ""
        o[name + "_2倍"] = 二倍(s, q["E"], r["損切り"], q["tp"]) if use else ""
    h = M.S3(P, q, 頭=True); o["S3_頭の版_状態"] = h["状態"]; o["S3_頭の版_損切り"] = "" if h["損切り"] is None else h["損切り"]
    o["S3_頭の版_幅の差pips"] = round(100 * (abs(q["E"] - h["損切り"]) - w0), 1) if h["状態"] == "使う" else ""
    r = M.横ばい(P, q); o["S9_横ばい本数"] = "" if r is None else r[0]
    o["S5_保険の損切り"] = round(q["E"] - s * 2 * w0, 3); o["S5_幅の差pips"] = round(100 * w0, 1); o["S5_2倍"] = 二倍(s, q["E"], q["stop"], q["tp"])
    o["R1_状態"] = "本物では数えない(主の結果が要る)"
    d, e, st, tp = M.R2値(q); o.update(R2_向き="買い" if d > 0 else "売り", R2_入る値段=e, R2_損切り=st, R2_利確=tp)
    k = M.e2主(P, q) if q["形"] == "e2" else None
    o["確かめ_主のe2の作り直し"] = "" if q["形"] != "e2" else ("同じ" if k is not None and P.t[min(k, P.n - 1)] == NS(q["T"]) else "違う")
    o["確かめ_抜けの始まり"] = "" if q["三角"] else ("同じ" if 抜けの始まり(P, q | dict(b_px=q["b_px_線"]), q["brk_bn"], q["T"]) == q["brk"] else "違う")
    return o


def redo_s():
    """S の列だけを作り直す。"""
    P = load_real(); Q = get_Q(P); done = pickle.loads((WORK / "rows.pkl").read_bytes()); bn = rd("step_bn_events.csv.gz").set_index("id")
    for i, q in Q.items():
        if q["主"]:
            if not q["三角"]: q["brk_bn"] = bn.at[i, "brk_t"][:16]
            done[i]["s"] = s_row(P, q)
    (WORK / "rows.pkl").write_bytes(pickle.dumps(done)); print("S を作り直した")


def part(sec):
    t0 = time.time(); P = load_real(); Q = get_Q(P); PT.parts()
    p = WORK / "rows.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    bn = rd("step_bn_events.csv.gz").set_index("id")
    t1 = time.time(); memo = {}
    for i, q in Q.items():
        if i in done: continue
        if time.time() - t1 > sec: break
        o = dict(e=e_row(P, q, memo))
        if q["主"]:
            if not q["三角"]: q["brk_bn"] = bn.at[i, "brk_t"][:16]
            o["s"] = s_row(P, q)
        done[i] = o
    p.write_bytes(pickle.dumps(done)); print("済", len(done), "/", len(Q), f"読み込み {t1 - t0:.0f} 秒")


HEAD_S = ("# 実験。観測専用 / 売買未使用。IDEA_SPEC の BS(S1〜S9)と BE(E1〜E8・R1・R2)。主の 1,693 場面。勝ち負けは無い。作り方 code/step_ix_bsbe.py(直し 1 の 9・12〜15 の版)。"
          " S の値段は入る時までに決まる(利確は主)。E の損切り・利確はその形で入る時までの足で主と同じ決まり(列 _出し方)。幅の差は + が主より遠い。"
          " 直し 2 の 22・直し 3 の 30:E1・E2・E3・E4・E8 は e0 より後の合図。_e0 = e0 かそれより前の合図で e0 に入る形(中身は e0。判定しない)。_前2 = 直し 2 の前、_前3 = 直し 3 の前の答え。\n")
HEAD_A = ("# 実験。観測専用 / 売買未使用。E の形の比べ用。主の 1,693 場面 + e0 の主の組で主に無い場面(e2 が来ない 460・e2 は来たが主に入っていない 262)。e0 の主の組は全部 1 行ずつある。勝ち負けは無い。"
          " 主の組が「主」でない行は主では 入らない=0。足した場面は AI がまだ絵を見ていないので、主より前に入る形の勝ち負けは出さない(直し 1 の 14・直し 2 の 24)。"
          " 直し 2 の 22・直し 3 の 30:E1・E2・E3・E4・E8 は e0 より後の合図。_e0 = e0 かそれより前の合図で e0 に入る形(中身は e0。判定しない)。_前2 = 直し 2 の前、_前3 = 直し 3 の前の答え。"
          " _別 = 場面が分かる前の合図で入る(後知り)。_01 = 線に触れる幅 0.1×ATR。作り方 code/step_ix_bsbe.py。\n")


def 前3を残す(path, X):
    """今ある表と答えが違う列は、前の答えを `_前3` の名前で残す(直し 3)。もうある _前・_前2・_前3 は上書きしない。足した行は空。"""
    X = pd.read_csv(io.StringIO(X.to_csv(index=False)), dtype=str, keep_default_na=False)
    if not path.exists(): return X
    old = pd.read_csv(path, comment="#", dtype=str, keep_default_na=False)
    assert set(old.id) <= set(X.id), "前の表にある場面が無くなる"
    old = old.set_index("id"); both = X.id.isin(old.index).values; add = {}
    for c in old.columns:
        if c.endswith(("_前", "_前2", "_前3")): add[c] = X.id.map(old[c]).fillna("")
        elif c + "_前3" in old.columns: continue
        elif c not in X.columns or (X[c].values[both] != old[c].reindex(X.id[both]).values).any(): add[c + "_前3"] = X.id.map(old[c]).fillna("")
    return pd.concat([X, pd.DataFrame(add, index=X.index)], axis=1)


def write(path, head, X):
    X = 前3を残す(path, X)
    path.write_bytes(gzip.compress((head + X.to_csv(index=False, lineterminator="\n")).encode(), mtime=0))


def merge():
    P = load_real(); Q = get_Q(P); done = pickle.loads((WORK / "rows.pkl").read_bytes())
    assert len(done) == len(Q), (len(done), len(Q))
    ids = [i for i, q in Q.items() if q["主"]]
    A = pd.DataFrame([done[i]["e"] for i in Q])
    e0 = rd("step_ef2_e0.csv.gz"); want = set(e0.id[e0["組_合わせ"] == "主"])
    n = A.id.value_counts()
    assert not A.id.duplicated().any() and all(n.get(i, 0) == 1 for i in want), "e0 の主の組が 1 行ずつになっていない"
    print("e0 の主の組", len(want), "全部 1 行ずつある。足した表の主の組", A.主の組.value_counts().to_dict())
    print("主に入っていない理由", A[A.主の組 == "e2 は来たが主に入っていない"].主に入っていない理由.value_counts().to_dict())
    write(M.OUT_ALL, HEAD_A, A)
    X = pd.DataFrame([done[i]["s"] | {k: v for k, v in done[i]["e"].items() if k.startswith("E")} | dict(id=i, 形=done[i]["e"]["形"], 向き=done[i]["e"]["向き"], 入る時刻_utc=Q[i]["T"]) for i in ids])
    first = ["id", "形", "向き", "入る時刻_utc"]; X = X[first + [c for c in X.columns if c not in first]]
    write(M.OUT, HEAD_S, X)
    print("S9 の横ばい本数が step_ix_l の L6 と違う", sum(Q[r.id]["L6表"].isdigit() and str(r.S9_横ばい本数) != Q[r.id]["L6表"] for r in X.itertuples()))
    summary(A, X)


def summary(A, X):
    q = lambda v: " / ".join(f"{a:.1f}" for a in np.percentile(v, [0, 25, 50, 75, 100])) if len(v) else "-"
    for n in [f"S{i}" for i in (1, 2, 3, 4, 6, 7, 8, 9)]:
        d = pd.to_numeric(X[n + "_幅の差pips"], errors="coerce").dropna()
        print(n, X[n + "_状態"].value_counts().to_dict(), "2倍に足りない", int((X[n + "_2倍"] == "2倍に足りない").sum()), "幅の差", q(d.values))
    add = A.主の組 != "主"
    print("場面", len(A), "主", int((~add).sum()), "足した(主に無い e0 の主の組)", int(add.sum()), A[add].e2の結果.value_counts().to_dict())
    for n in [c[:-3] for c in A.columns if c.endswith("_状態")]:
        ok = A[n + "_状態"] == "入る"
        print(n, "主の場面", A[~add][n + "_状態"].value_counts().to_dict(), "| 足した場面", A[add][n + "_状態"].value_counts().to_dict(), "| 入る回の 主より", A[ok & ~add][n + "_主より"].value_counts().to_dict(),
              "印 損切り値に先", int((A[n + "_印_損切り値に先"][ok] == "○").sum()), "線の向こう", int((A[n + "_印_線の向こうで閉じた"][ok] == "○").sum()))
    print("主の e2 の作り直し", X["確かめ_主のe2の作り直し"].value_counts().to_dict(), "抜けの始まりの作り直し", X["確かめ_抜けの始まり"].value_counts().to_dict())
