"""実験。観測専用 / READY通知不可 / 売買未使用。手順DU: 斜めの線を「割れは 0.3 本分以上外で閉じて初めて」の形で探し、今の場面の表に無い抜けを、今の数える表と同じ作り方で行にする。
流れ(今の表と同じ): 斜めの線の抜け → scenes.follow(K28 の確かめ・戻って返した)→ 同じ時刻×向きで 1 行(items45.ranked)→ step_bj_e2.one → step_cv_build.stop_at(s6)→ step_cy_build.walls/nearest → 2 倍以上。
45 項目の ○× は付けない。勝ち負けは読まない(主/重ね の分けに step_bn_events.exit_time の時刻だけ使う。当たった側は返らない)。今の 9,585 行と数える表は書き換えない。
python -B step_du_build.py follow 控え A Z [秒] / stages 控え A Z / table 控え / check 控え [秒] / cut 控え [秒] / pics 控え"""
import collections
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
START0 = time.time()


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


SC = _load("du_scan", "step_dq2_scan.py"); S, read, np, pd, v6h = SC.S, SC.read, SC.np, SC.pd, SC.v6h
CY = _load("du_cy", "step_cy_build.py"); V = CY.V; E2 = _load("du_e2", "step_bj_e2.py"); B = E2.B
IT = _load("du_it", "items45.py"); BN = _load("du_bn", "step_bn_events.py")
TAB = HERE / "tables"; OK, NG, EPS = "○", "×", 1e-9
PER = ("halfyear", "2y_extra"); FIRST, LAST = "2022-02-11", "2024-01-31"
NS = lambda v: np.datetime64(v, "ns")
TT = lambda v: str(v).replace(" ", "T")[:16]
X = collections.namedtuple("X", "id time_utc side rep_line_id tf")
NOBA3 = dict(s6_ok="", s6_px="", t7_px="")


def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def lines_now():
    L = pd.concat([rd(f"scene_lines_{p}.csv") for p in PER], ignore_index=True)
    L["time_utc"] = L.time_utc.map(TT); return L


def items_keys():
    return {(TT(r.time_utc), r.side) for p in PER for r in rd(f"items45_{p}.csv.gz").itertuples()}


def scan_rows(folder, a, z):
    return [r for x in pd.date_range(a, z) for r in pickle.loads((Path(folder) / f"th_{str(x)[:10]}.pkl").read_bytes())]


def new_breaks(folder, a, z):
    L = lines_now(); old = {(r.time_utc, r.side) for r in L[L.type == "1"].itertuples()}
    return [r for r in scan_rows(folder, a, z) if (r[0], r[2]) not in old]


def load_all():
    return V.A.load()


def scene_rows(c, d, T):
    """時刻 T に抜けた斜めの線(scenes.slant_neck そのまま)を追った結果。"""
    n5 = d.n_at("M5", NS(T)); assert d.end["M5"][n5 - 1] == NS(T)
    out = []
    for e in S.slant_neck(d, NS(T), n5)[0]:
        if e["type"] != 1: continue
        e.update(T=T, i5=n5 - 1); a = S.follow(c, e)
        out.append(dict(time_utc=T, side=S.SIDE[e["sg"]], type="1", tf=e["tf"], name=e["name"], a_t=e["a_t"], a_px=str(round(e["a_px"], 3)), b_t=e["b_t"], b_px=str(round(e["b_px"], 3)),
                        line_px=str(round(e["line_px"], 3)), brk_no=int(e["no"]), line_id=f"DU|{e['tf']}|{e['a_t']}|{e['b_t']}|{S.SIDE[e['sg']]}", **{k: str(v) for k, v in a.items()}))
    return out


def follow(folder, a, z, budget):
    v6h.line_of_side = SC.line_of_side_th
    p = Path(folder) / "du_follow.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    want = collections.defaultdict(set)
    for r in new_breaks(folder, a, z): want[r[0]].add((r[1], r[2], r[3], r[4]))
    todo = [T for T in sorted(want) if T not in K]
    if not todo: print("残り 0"); return
    m1, c, d = load_all()
    for T in todo:
        if time.time() - START0 > budget: break
        got = [q for q in scene_rows(c, d, T) if (q["tf"], q["side"], q["a_t"], q["b_t"]) in want[T]]
        assert len(got) == len(want[T]), (T, len(got), want[T])
        K[T] = got
    p.write_bytes(pickle.dumps(K)); print("follow", len([T for T in want if T in K]), "/", len(want), flush=True)


def one_entry(d, m, m_cols, back_t, side, g):
    """同じ時刻×向きの線の行 g -> 1行(e2・損切り・利確・倍率)。今の表と同じ関数。"""
    T = NS(back_t); sg = 1 if side == "買い" else -1
    rep = IT.ranked(d, T, g, sg, IT.RANK)[0]
    x = X("DU", back_t, side, rep.line_id, rep.tf); G = {(back_t, side, rep.line_id): g[g.line_id == rep.line_id]}
    o = E2.one(d, m, x, G, dict(break_t=rep.time_utc), NOBA3)
    r = next(G[(back_t, side, rep.line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
    out = dict(back_t=back_t, side=side, rep=rep.line_id, tf=rep.tf, rep_type=rep.type, name=r.name, break_t=r.time_utc, a_t=r.a_t, a_px=r.a_px, b_t=r.b_t, b_px=r.b_px,
               line_px=r.line_px, brk_no=getattr(r, "brk_no", ""), e2_status=o["e2_status"], e2_t="", stage="e2で入らない")
    if o["e2_status"] not in E2.ENTER: return out
    Te = NS(o["e2_t"]); px = float(o["e2_px"])
    out.update(e2_t=o["e2_t"], e2_px=px, e2_spread_pips=o["e2_spread_pips"], e2_break_t=o["e2_break_t"], e2_bottom_px=o["e2_bottom_px"], e2_push_px=o["e2_push_px"])
    _s, stop, _sw, _p = V.stop_at(d, x, G, {x.id: NOBA3}, Te)
    if stop is None or sg * (px - stop) <= EPS: out["stage"] = "損切りが置けない"; return out
    tp, kind = CY.nearest(CY.walls(d, Te, sg, px), sg)
    risk, gain, rr = V.ratio(sg, px, stop, tp)
    out.update(stop=stop, tp=tp, tp_kind=kind, risk=risk, gain=gain, rr=rr, stage="2倍以上" if risk > 0 and rr >= 2 - 1e-9 else "2倍に足りない")
    return out


def frames(K, days_a, days_z):
    rows = [q for T in sorted(K) for q in K[T]]
    return pd.DataFrame(rows)


def build(folder, a, z, budget):
    """時刻×向きごとに e2〜倍率。控えに足していく。-> (followの行, 控え, 残り)"""
    K = pickle.loads((Path(folder) / "du_follow.pkl").read_bytes()); want = {r[0] for r in new_breaks(folder, a, z)}
    assert want <= set(K), ("follow が途中", len(want - set(K)))
    F = pd.DataFrame([q for T in sorted(want) for q in K[T]])
    q = F[(F.after_outcome == "戻って返した") & (F.after_back_t.str[:10] <= LAST)]
    have = items_keys(); groups = {(t, s): g for (t, s), g in q.groupby(["after_back_t", "side"], sort=True) if (t, s) not in have}
    p = Path(folder) / "du_entry.pkl"; E = pickle.loads(p.read_bytes()) if p.exists() else {}
    todo = [k for k in groups if k not in E]
    if todo:
        m1, c, d = load_all(); m = B.arrays(m1)
        for k in todo:
            if time.time() - START0 > budget: break
            E[k] = one_entry(d, m, None, k[0], k[1], groups[k])
        p.write_bytes(pickle.dumps(E))
    left = len([k for k in groups if k not in E])
    return F, {k: E[k] for k in groups if k in E}, left, sum((t, s) in have for (t, s), g in q.groupby(["after_back_t", "side"]))


def kumi(d, m, rows):
    """主の候補 / 重ね。今の主の行は動かさず、持っている間の新しい行は重ね。新しい物どうしも同じ向きで同じ決まり。"""
    cy = rd("step_cy_trades.csv.gz"); held = []
    def span(t, side, st, tp):
        sg = 1 if side == "買い" else -1; ke = int(np.searchsorted(m["t"], NS(t), "left"))
        return NS(t), BN.exit_time(m, sg, ke, float(st), float(tp))
    for r in cy[cy.数える組 == "主"].itertuples():
        held.append((r.向き, *span(r.入る時刻_utc, r.向き, r.損切り, r.利確)))
    new = []; out = {}; later = 0
    ev = {"M15": 4, "M5": 5}
    for i in sorted(rows, key=lambda i: (rows[i]["e2_t"], ev[rows[i]["tf"]], rows[i]["break_t"], i)):
        o = rows[i]; t = NS(o["e2_t"]); side = o["side"]
        old = any(s == side and a <= t and (b is None or b > t) for s, a, b in held)
        nw = any(s == side and a <= t and (b is None or b > t) for s, a, b in new)
        if old or nw: out[i] = ("重ね", "今の主" if old else "新しい物")
        else:
            a, b = span(o["e2_t"], side, o["stop"], o["tp"]); new.append((side, a, b)); out[i] = ("主の候補", "")
            later += any(s == side and a < x and (b is None or x < b) for s, x, _y in held)
    return out, later


def stages(folder, a, z, budget=1e9):
    v6h.line_of_side = SC.line_of_side_th
    F, E, left, dup = build(folder, a, z, budget)
    if left: print("build 残り", left); return
    n = lambda q: len({(t, s) for t, s in zip(q[0], q[1])})
    k28 = F[F.after_confirm_t != ""]; ret = F[(F.after_outcome == "戻って返した") & (F.after_back_t.str[:10] <= LAST)]
    print("見つかった抜け 行", len(F), "時刻×向き", n((F.time_utc, F.side)), "→ K28 行", len(k28), "時刻×向き", n((k28.time_utc, k28.side)),
          "→ 戻って返した 行", len(ret), "返した時刻×向き", n((ret.after_back_t, ret.side)), "(今の9,585行にある", dup, ")→ 新しい場面", len(E))
    st = collections.Counter(o["stage"] for o in E.values()); ent = len(E) - st["e2で入らない"]; ok = {f"{o['back_t']}{o['side']}": o for o in E.values() if o["stage"] == "2倍以上"}
    m1, c, d = load_all(); k, later = kumi(d, B.arrays(m1), ok)
    main = [i for i in ok if k[i][0] == "主の候補"]
    print("e2で入れる", ent, "→ 損切りが置ける", ent - st["損切りが置けない"], "→ 2倍以上", len(ok), "→ 主の候補", len(main), "重ね", collections.Counter(v[1] for v in k.values() if v[0] == "重ね"),
          "/ 主の候補のうち後から今の主が重なる", later)
    print("月ごとの主の候補", dict(sorted(collections.Counter(ok[i]["e2_t"][:7] for i in main).items())))


def results(folder, a, z):
    v6h.line_of_side = SC.line_of_side_th
    F, E, left, _dup = build(folder, a, z, 1e9); assert not left
    ok = {f"{o['back_t']}{o['side']}": o for o in E.values() if o["stage"] == "2倍以上"}
    return F, E, ok


def put(df, f, what):
    b = (f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順DU: {what}勝ち負けは計算していない。作り方 code/step_du_build.py、決め方 ../notes/step_du.md。\n" + df.to_csv(index=False)).encode()
    (TAB / f).write_bytes(gzip.compress(b, mtime=0))


def pokes(d, o):
    """線の足で、端 a から入る時までに閉じた足のうち、終値が線の外で 0.3 本分未満の足の番号。-> (番号, a, b, n, 線の値の関数)"""
    tf = o["tf"]; a, b = (S.pivot_i(d, tf, o[k]) for k in ("a_t", "b_t")); pa, pb = float(o["a_px"]), float(o["b_px"])
    val = lambda k: pa + (pb - pa) / (b - a) * (np.asarray(k) - a)
    sg = 1 if o["side"] == "買い" else -1; n = d.n_at(tf, NS(o["e2_t"])); brk = d.n_at(tf, NS(o["break_t"]) - np.timedelta64(5, "m")); off = d.off.get(tf, 0)
    kk = np.arange(a, brk); over = sg * (d.arr[tf][3][kk] - val(kk)); atr = d.X["atr"][tf][kk - off]
    return [int(k) for k in kk[(over > .001) & (over < SC.TH * atr)]], a, b, n, val


def table(folder):
    F, E, ok = results(folder, FIRST, LAST)
    m1, c, d = load_all(); m = B.arrays(m1); k, later = kumi(d, m, ok)
    CP = _load("du_bp", "step_bp_cards.py"); D = CP.Data.__new__(CP.Data); D.d, D.m = d, CP.B.arrays(m1); t = D.m["t"]
    D.holes = [(t[j], t[j + 1], CP.open_hours(t[j], t[j + 1]) / 24) for j in np.flatnonzero(np.diff(t) >= np.timedelta64(24, "h")) if CP.open_hours(t[j], t[j + 1]) >= 24]
    cols = rd("step_cy_trades.csv.gz").columns.tolist(); rows = []; ids = {}
    order = sorted(ok, key=lambda i: (ok[i]["e2_t"], ok[i]["side"], ok[i]["break_t"]))
    for n, i in enumerate(order, 1):
        o = ok[i]; du = f"DU{n:04d}"; ids[i] = du; sg = 1 if o["side"] == "買い" else -1; Te = NS(o["e2_t"]); px, st, tp = o["e2_px"], o["stop"], o["tp"]
        sp = float(o["e2_spread_pips"]); risk, gain, rr = o["risk"], o["gain"], o["rr"]; days = CP.hole_days(D, Te); j = int(np.searchsorted(m["t"], Te, "left"))
        spk = OK if gain > 0 and gain - sp >= 2 * (risk + sp) - 1e-9 else NG
        r = {c_: "" for c_ in cols}
        r.update(id=du, 形="e2", 向き=o["side"], 入る時刻_utc=o["e2_t"], 入る値段=px, 損切り=st, 利確=tp, スプレッド=o["e2_spread_pips"], 線の種類=o["name"],
                 足の穴_日=f"{days:.1f}" if days else "", 足の穴=OK if days else NG, 利確_pips=round(100 * sg * (tp - px), 1), 利確100pips超=OK if round(100 * sg * (tp - px), 1) > 100 else NG,
                 確かめに使った12行=NG, e2_status=o["e2_status"], t10_src=o["tp_kind"], late=(pd.Timestamp(o["e2_t"]) - pd.Timestamp(o["e2_break_t"])).total_seconds() / 60,
                 倍率=round(rr, 2), risk=risk, rr=float(np.round(rr, 2)), stop_inside=str(o["e2_bottom_px"] != "" and sg * (st - float(o["e2_bottom_px"])) > 1e-9),
                 stop_in_push=str(o["e2_push_px"] != "" and sg * (st - float(o["e2_push_px"])) > 1e-9), spread_rr=float(np.round((gain - sp) / (risk + sp), 3)), spread_K56=spk, K56_spread=spk,
                 CV="DU", CY="DU", 利確の種類=o["tp_kind"], held_main=NG if k[i][0] == "主の候補" else OK, 数える組=k[i][0],
                 stop_at_open=OK if sg * ((m["bo"] if sg > 0 else m["ao"])[j] - st) <= EPS else NG, 利確_またぎ回数24h=V.A.crossings(d, Te, float(tp)))
        rows.append({c_: r[c_] for c_ in cols})
    R = pd.DataFrame(rows, columns=cols); put(R, "step_du_trades.csv.gz", "今の数える表に無い場面の行(列名は step_cy_trades と同じ。45項目などは空)。")
    sc = []
    for key in sorted(E):
        o = E[key]; i = f"{o['back_t']}{o['side']}"
        sc.append(dict(id=ids.get(i, ""), **{c_: o.get(c_, "") for c_ in ("back_t", "side", "tf", "name", "break_t", "brk_no", "a_t", "a_px", "b_t", "b_px", "line_px", "stage", "e2_status", "e2_t", "e2_px", "stop", "tp", "rr")},
                       重ねの相手=k[i][1] if i in k else "", 浅い割れの足=len(pokes(d, o)[0]) if o["stage"] == "2倍以上" else ""))
    Sc = pd.DataFrame(sc); put(Sc, "step_du_scenes.csv.gz", "戻って返した所までの新しい場面の全部と、どの段まで進んだか。")
    main = Sc[(Sc.id != "") & Sc.id.isin(R.id[R.数える組 == "主の候補"])]
    print("表", len(R), R.数える組.value_counts().to_dict(), "新しい場面", len(Sc), "主の候補のうち浅い割れの足が無い", int((main.浅い割れの足.astype(int) == 0).sum()))


def same(a, b):
    try: return abs(float(a) - float(b)) < 1e-6
    except (ValueError, TypeError): return str(a) == str(b)


def check(folder, budget):
    """今の数える表の 50 行(元の線が斜め)に、直していない線の見方で同じ流れを当てる。"""
    cy = rd("step_cy_trades.csv.gz").set_index("id", drop=False); I_ = pd.concat([rd(f"items45_{p}.csv.gz") for p in PER]).set_index("id", drop=False)
    pool = sorted(i for i in cy.id[(cy.形 == "e2") & cy.数える組.isin(["主", "重ね"])] if I_.at[i, "rep_type"] == "1")
    pick = [str(i) for i in np.random.RandomState(20270113).choice(pool, 50, replace=False)]
    p = Path(folder) / "du_check.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    todo = [i for i in pick if i not in K]
    if todo:
        L = lines_now(); q = L[L.after_outcome == "戻って返した"]; m1, c, d = load_all(); m = B.arrays(m1)
        for i in todo:
            if time.time() - START0 > budget: break
            x = I_.loc[i]; t = TT(x.time_utc); g = q[(q.after_back_t == t) & (q.side == x.side)]; r = next(g[g.line_id == x.rep_line_id].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
            bad = []
            got = [z for z in scene_rows(c, d, r.time_utc) if (z["tf"], z["side"], z["a_t"], z["b_t"]) == (r.tf, r.side, r.a_t, r.b_t)]
            if len(got) != 1: bad.append(("抜けが出ない", len(got)))
            else: bad += [(k_, getattr(r, k_), got[0][k_]) for k_ in ("after_confirm_t", "after_touch_t", "after_back_t", "after_outcome", "name") if getattr(r, k_) != got[0][k_]]
            o = one_entry(d, m, None, t, x.side, g); y = cy.loc[i]
            if o["rep"] != x.rep_line_id: bad.append(("代表の線", x.rep_line_id, o["rep"]))
            for nm, a_, b_ in (("入る時刻", y.入る時刻_utc, o["e2_t"]), ("入る値段", y.入る値段, o.get("e2_px")), ("損切り", y.損切り, o.get("stop")), ("利確", y.利確, o.get("tp"))):
                if not same(a_, b_): bad.append((nm, a_, b_))
            if o["stage"] != "2倍以上": bad.append(("段", o["stage"]))
            K[i] = bad; p.write_bytes(pickle.dumps(K))
    print("今の場面の確かめ", len([i for i in pick if i in K]), "/ 50 違う行", sum(bool(K[i]) for i in pick if i in K), [(i, K[i]) for i in pick if K.get(i)][:6], "(引く元", len(pool), ")")


def cut(folder, budget):
    """DU の 30 行: 入る足より後の 1分足を消して(入る足は始値だけ)、抜け → 戻って返した → 入る・損切り・利確 を作り直す。"""
    v6h.line_of_side = SC.line_of_side_th
    R = rd("step_du_trades.csv.gz").set_index("id"); Sc = rd("step_du_scenes.csv.gz"); Sc = Sc[Sc.id != ""].set_index("id")
    pick = [str(i) for i in np.random.RandomState(20270114).choice(sorted(R.index), 30, replace=False)]
    p = Path(folder) / "du_cut.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    todo = [i for i in pick if i not in K]
    if todo:
        F = pickle.loads((Path(folder) / "du_follow.pkl").read_bytes()); m1, c, d = load_all()
        for i in todo:
            if time.time() - START0 > budget: break
            s, y = Sc.loc[i], R.loc[i]; last = pd.Timestamp(y.入る時刻_utc)
            m2 = m1[m1.t <= last].reset_index(drop=True).copy(); assert m2.t.iat[-1] == last
            for side_ in ("Bid", "Ask"):
                for k_ in ("High", "Low", "Close"): m2.loc[m2.index[-1], side_ + k_] = m2[side_ + "Open"].iat[-1]
            c2 = read.v5.C(m2, last); d2 = read.prep(c2); assert d2.end["M5"][-1] <= NS(y.入る時刻_utc)
            want = [q for T in F for q in F[T] if q["after_back_t"] == s.back_t and q["side"] == s.side and q["after_outcome"] == "戻って返した"]
            rows = []; bad = []
            for q in want:
                got = [z for z in scene_rows(c2, d2, q["time_utc"]) if z["line_id"] == q["line_id"]]
                if len(got) != 1 or any(got[0][k_] != q[k_] for k_ in ("after_back_t", "after_touch_t", "after_outcome")): bad.append(("抜け", q["time_utc"], len(got)))
                rows += got
            if not bad:
                o = one_entry(d2, B.arrays(m2), None, s.back_t, s.side, pd.DataFrame(rows))
                for nm, a_, b_ in (("入る時刻", y.入る時刻_utc, o["e2_t"]), ("入る値段", y.入る値段, o.get("e2_px")), ("損切り", y.損切り, o.get("stop")), ("利確", y.利確, o.get("tp"))):
                    if not same(a_, b_): bad.append((nm, a_, b_))
            K[i] = bad; p.write_bytes(pickle.dumps(K))
    print("後の足を消す試し", len([i for i in pick if i in K]), "/ 30 違う行", sum(bool(K[i]) for i in pick if i in K), [(i, K[i]) for i in pick if K.get(i)][:6])


def pics(folder):
    v6h.line_of_side = SC.line_of_side_th
    R = rd("step_du_trades.csv.gz").set_index("id"); Sc = rd("step_du_scenes.csv.gz"); Sc = Sc[Sc.id != ""].set_index("id")
    N = _load("du_n", "step_cz_bn.py"); P = _load("du_p", "step_cz_pics.py"); plt = P.plt; PG = N.PG; I = IT.I
    pool = sorted(i for i in R.index[R.数える組 == "主の候補"] if int(Sc.at[i, "浅い割れの足"]) > 0 and i not in N.banned())
    got = [str(i) for i in np.random.RandomState(20270115).choice(pool, 6, replace=False)]; print("引く元", len(pool), got)
    out = HERE.parents[1] / "docs/research/v7_scenes/step_du"; out.mkdir(parents=True, exist_ok=True)
    m1, c, d = load_all()
    for i in got:
        o = dict(Sc.loc[i]); y = R.loc[i]; tf = o["tf"]; sg = 1 if y.向き == "買い" else -1
        hit, a, b_, n, val = pokes(d, o); o_, h, l, cl = d.arr[tf]; lo0 = max(0, min(a - 10, n - 60))
        fig, ax = plt.subplots(figsize=(15, 7.5)); N.candles(ax, o_, h, l, cl, lo0, n, 600)
        kk = np.arange(a, n + 1); off = d.off.get(tf, 0); atr = d.X["atr"][tf][np.minimum(kk, n - 1) - off]
        ax.fill_between(kk - lo0, val(kk), val(kk) + sg * SC.TH * atr, color="#ffb74d", alpha=.25, lw=0, label="線の外 0.3 本分の帯(ここで閉じても抜けではない)")
        ax.plot(kk - lo0, val(kk), "-", color="#1565c0", lw=1.5, label=f"場面の線 {o['name']}")
        px = h if sg > 0 else l; dy = (h[lo0:n].max() - l[lo0:n].min()) * .03 * sg
        ax.plot([a - lo0, b_ - lo0], [px[a] + dy, px[b_] + dy], "o", mfc="none", mec="#000", ms=15, mew=1.8, ls="none", label="線の両端")
        ax.plot([k - lo0 for k in hit], [cl[k] for k in hit], "x", color="#000", ms=10, mew=2, ls="none", label=f"浅い割れの足(帯の中で閉じた){len(hit)} 本")
        E, st, tp = float(y.入る値段), float(y.損切り), float(y.利確)
        lo = min(l[lo0:n].min(), E, st); hi = max(h[lo0:n].max(), E, st); pad = (hi - lo) * .14; ax.set_ylim(lo - pad, hi + pad)
        for k, col, ls, nm in ((E, "#000", "-", "入る"), (st, "#d32f2f", "--", "損切り"), (tp, "#2e7d32", "--", "利確")):
            ax.axhline(k, color=col, ls=ls, lw=.9, label=f"{nm} {k:.3f}" + ("" if lo - pad <= k <= hi + pad else f"(枠の{'上' if k > hi else '下'})"))
        ax.plot([n - lo0], [E], "<", color="#000", ms=10, label="入る所")
        ax.set_xlim(-1, n - lo0 + 2); tk = list(range(0, n - lo0, max(1, (n - lo0) // 7)))
        ax.set_xticks(tk); ax.set_xticklabels([str(d.end[tf][lo0 + k])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
        ax.legend(loc="upper center", bbox_to_anchor=(.5, -.07), ncol=3, fontsize=9)
        ax.set_title(f"{I.TFJ[tf]}足(入る時までに閉じた足。時刻は足の終わり、UTC)。抜けた5分足 {o['break_t'][5:].replace('T', ' ')}、戻って返した {o['back_t'][5:].replace('T', ' ')}", loc="left", fontsize=11)
        fig.suptitle(f"実験・観測専用・入ってよいではない  DU 新しく見つかった場面  {i} {y.向き}  入る時刻 {y.入る時刻_utc.replace('T', ' ')}\n{PG.headline(sg, E, st, tp)}", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .94)); f = out / f"DU_{i}.png"; k = 2
        while f.exists(): f = out / f"DU_{i}_v{k}.png"; k += 1
        N.save(plt, fig, f)


if __name__ == "__main__":
    mode, folder = sys.argv[1], sys.argv[2]
    if mode == "follow": follow(folder, sys.argv[3], sys.argv[4], float(sys.argv[5]) if len(sys.argv) > 5 else 40)
    elif mode == "stages": stages(folder, sys.argv[3], sys.argv[4], float(sys.argv[5]) if len(sys.argv) > 5 else 40)
    elif mode == "table": table(folder)
    elif mode == "check": check(folder, float(sys.argv[3]) if len(sys.argv) > 3 else 45)
    elif mode == "cut": cut(folder, float(sys.argv[3]) if len(sys.argv) > 3 else 45)
    elif mode == "pics": pics(folder)
