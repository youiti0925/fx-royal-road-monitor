"""実験。観測専用 / READY通知不可 / 売買未使用。三角の主=「確かめてから」の形の 45 項目を、入る時刻で付ける。勝ち負けは計算しない。
三角の行を作った関数(step_bn_items → step_bn_items2 → step_bn3_own → step_bm2_inputs → step_bm3 の式 → step_ck_tri)を読み込み、入力(時刻・向き・値段)だけ差し替える。元のファイルは書き換えない。
組 cf=確かめ後で2倍以上の89行 / now=今の106行(同じ作り方で作り直して比べる)。_cut=入る時刻より後の足を消して作り直す30行。
python -B step_cx2_trirows.py 段(s1..s7) 組 / assemble"""
import gzip
import importlib.util
import io
import os
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/trirows")
OK, NG, NA = "○", "×", "対象外"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
REAL = pd.read_csv
rd = lambda f: REAL(TAB / f, comment="#", dtype=str, keep_default_na=False)
OVR = {}                                                          # 表の名前 -> 差し替える中身


def _read_csv(p, *a, **k):
    n = Path(str(p)).name if isinstance(p, (str, Path)) else ""
    return OVR[n].copy() if n in OVR else REAL(p, *a, **k)


pd.read_csv = _read_csv


def strs(rows):
    """表に書いて読み直したのと同じ形(全部文字)。"""
    return REAL(io.StringIO(pd.DataFrame(rows).to_csv(index=False)), dtype=str, keep_default_na=False)


def base_set(s): return s.split("_")[0]


def ids_of(s):
    ys = pickle.loads((WORK / f"y_{base_set(s)}.pkl").read_bytes()); ids = list(ys.id)
    if s.endswith("_cut"): ids = [ids[int((j + .5) * len(ids) / 30)] for j in range(30)]
    return ids, ys.set_index("id", drop=False)


def save(stage, s, o): (WORK / f"{stage}_{s}.pkl").write_bytes(pickle.dumps(o))


def load(stage, s):
    p = WORK / f"{stage}_{s}.pkl"; return pickle.loads(p.read_bytes()) if p.exists() else {}


def run_rows(stage, s, f):
    ids, Y = ids_of(s); done = load(stage, s); t0 = time.time()
    for i in ids:
        if i in done: continue
        done[i] = f(i, Y.loc[i].to_dict()); save(stage, s, done)
    print(stage, s, len(done), f"{time.time() - t0:.0f}秒", flush=True)


def gof(order, i): return order[int(i[2:]) - 1][1]


def cutd(read, m1, y):
    T = pd.Timestamp(y["c_break_t"]); m2 = m1[m1.t < T].reset_index(drop=True); c2 = read.v5.C(m2, T); return m2, c2, read.prep(c2)


def make_y():
    """y_cf = step_bl_tri の列を確かめ後の時刻・向き・値段に差し替えた物。y_now = 今の106行そのまま。"""
    D = _load("trdb", "step_db_tri.py"); L, NS, at, ts, read = D.L, D.NS, D.at, D.ts, D.CY.read
    m1, c, d = D.A.load(); m = L.arrays(m1); B = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
    R = rd("step_cx2_tri_confirmed.csv.gz"); Z = R[R.確かめ_2倍以上 == OK]; rows = []
    for r in Z.to_dict("records"):
        y = B.loc[r["id"]].to_dict(); sg = 1 if r["確かめ_向き"] == "上" else -1; ln = D.line(d, B.loc[r["id"]], "upper" if sg > 0 else "lower")
        Tm = NS(r["次の足_終わり"]); Te = NS(r["確かめ_入る時刻"]); E = float(r["確かめ_入る値段"]); j = d.n_at("M5", Tm) - 1
        lp = float(at(ln, d.n_at(y["tf"], read.prev5(d, j))))
        q = L.trade(d, Te, sg, E, lp, ln, y["tf"]); assert str(q["stop_px"]) == r["確かめ_損切り"] or abs(q["stop_px"] - float(r["確かめ_損切り"])) < 1e-6, r["id"]
        y.update({f"c_{k}": v for k, v in q.items()})
        close = float(d.arr["M5"][3][j])
        y.update(c_side=r["確かめ_向き"], c_break_t=ts(Tm), c_entry_t=ts(Te), c_line_px=round(lp, 3), c_break_close=round(close, 3), c_break_from_line_pips=round(100 * sg * (close - lp), 1),
                 c_status="抜けた", c_after_apex=NG, pre_broken=NG, c_break_key_first=r["id"])
        rows.append(y)
    WORK.mkdir(parents=True, exist_ok=True)
    save("y", "cf", strs(rows))
    cy = rd("step_cy_trades.csv.gz"); save("y", "now", B.loc[list(cy.id[cy.形 == "c"])].reset_index(drop=True))
    print("cf", len(rows), "now", int((cy.形 == "c").sum()))


def s1(s):
    E = _load("trbn", "step_bn_items.py"); m1, c, d = E.A.load(); new = E.news(); order = E.tris(d)

    def f(i, y):
        m2, c2, d2 = cutd(E.read, m1, y) if s.endswith("_cut") else (m1, c, d)
        g = gof(order, i); o = E.one(d2, c2, y, g, new)
        Tm = np.datetime64(y["c_break_t"], "ns"); sg = 1 if y["c_side"] == "上" else -1; e = E.line_entry(d2, Tm, g, sg)[0]
        o["K42_out"] = ""
        if e["brk_t"]:                                          # K42 を「線の外へ出た足」から数えた答え(主は変えない)
            xl = dict(R=E.read.read_data(d2, Tm), d=d2, tf=y["tf"], sg=sg, given=(e, "型の線"), flat=None)
            o["K42_out"] = E.BI.k42_since(xl, e["brk_t"])["k42_from_break_1atr"]
        return o
    run_rows("s1", s, f)


def s2(s):
    T2 = _load("trbn2", "step_bn_items2.py"); N1 = T2.N1; m1, c, d = T2.A.load(); order = N1.tris(d); o1 = load("s1", s)
    nm = rd("step_bn_names.csv.gz").set_index("id"); X = strs([o1[i] for i in ids_of(s)[0]]).set_index("id", drop=False)

    def f(i, y):
        m2, c2, d2 = cutd(T2.read, m1, y) if s.endswith("_cut") else (m1, c, d)
        return T2.tri(d2, c2, y, gof(order, i), X.loc[i].to_dict(), nm.loc[i])
    run_rows("s2", s, f)


def s3(s):
    B3 = _load("trbn3", "step_bn3_own.py"); m1, c, d = B3.A.load(); order = B3.N1.tris(d); o1, o2 = load("s1", s), load("s2", s); ids = ids_of(s)[0]
    X = strs([o1[i] for i in ids]).set_index("id", drop=False); Y2 = strs([o2[i] for i in ids]).set_index("id", drop=False)

    def f(i, y):
        m2, c2, d2 = cutd(B3.read, m1, y) if s.endswith("_cut") else (m1, c, d)
        return B3.one(d2, m2, y, gof(order, i), Y2.loc[i].to_dict(), X.loc[i].to_dict(), confirm=False)
    run_rows("s3", s, f)


def s4(s):
    """step_bm2_inputs.tri_part をそのまま走らせる(切る時は、その関数の cut の道)。"""
    S = _load("trbm2", "step_bm2_inputs.py"); ids, Y = ids_of(s); base = base_set(s); o1 = load("s1", base)
    OVR["step_bn_items.csv.gz"] = strs(list(o1.values()))
    real = S._load

    def patched(name, path):
        m = real(name, path)
        if name == "bm2items2": m.N1.tri_rows = lambda: Y.loc[ids].reset_index(drop=True)
        return m
    S._load = patched
    folder = WORK / f"bm2_{base}"; folder.mkdir(exist_ok=True)
    if s.endswith("_cut"): S.tri_part(folder, 0, 1, cut=True)
    else:
        for i in (0, 1): S.tri_part(folder, i, 2)


def s5(s):
    IN_ = _load("trbm3in", "step_bm3_inputs.py"); M3 = _load("trbm3", "step_bm3_build.py"); m1, c = IN_.BU.S.load(IN_.BI.CACHE); d = IN_.read.prep(c)
    N1 = _load("trbn5", "step_bn_items.py"); order = N1.tris(d); H1, H4, mins = IN_.load()
    o1, o2, o3 = load("s1", s), load("s2", s), load("s3", s); X = {}
    for f_ in (WORK / f"bm2_{base_set(s)}").glob("tri_*of2.pkl"): X.update(pickle.loads(f_.read_bytes()))
    ids = ids_of(s)[0]
    S1 = strs([o1[i] for i in ids]).set_index("id"); S2 = strs([o2[i] for i in ids]).set_index("id"); items = list(pd.read_csv(TAB / "step_bm_map.csv", dtype=str).item)
    BD = _load("trbd", "step_bd_table.py")

    def f(i, y):
        d2, h1, h4 = d, H1, H4
        if s.endswith("_cut"):
            _m, _c, d2 = cutd(IN_.read, m1, y); h1, h4, _mm = IN_.load(np.datetime64(y["c_break_t"], "ns"))
        x = X[i]; q = x["run1"]; a1 = S1.loc[i]; a2 = S2.loc[i]; o = {k: a2[k] for k in items}
        sg = 1 if y["c_side"] == "上" else -1; T = np.datetime64(y["c_break_t"], "ns")
        # ---- step_bm2_build.triangles の差し替え ----
        bc = int(q["k30B_n"]) - (q["k31B_reach50"] == OK); got = x["K40_harami"] == OK
        o.update(K06=x["K06_fix_after_rise_only"], K14=x["k14_scene_held_fix"], K20=x["k20_no_loss_true"], K22=x["k22_slant_near_2"], K25=o3[i]["K25_own"], K33=o3[i]["K33_own"],
                 K31=x["k31C_in_zone_fix"], K30=OK if bc + (x["k31C_reach50_fix"] == OK) >= 2 else NG, K40=x["K40_harami"],
                 K41=(OK if x["K40_harami_candle_name"] else NG) if got else x["K41_now5"])
        name41 = x["K40_harami_candle_name"] if got else x["k41_name"]
        # ---- step_bm3_k29 の三角の式 ----
        k29 = NG
        if o["K31"] == OK and o["K36"] == OK:
            now = BD.now_px(d2, T); a1h = BD.atr(d2, "H1", T); s_, e_ = float(x["k31C_start_px"]), float(x["k31C_end_px"]); lo, hi = sorted((e_ + .5 * (s_ - e_), e_ + .618 * (s_ - e_)))
            clo, chi = map(float, re.search(r"帯 \S+ ([\d.]+)〜([\d.]+)", a2.K36_why).groups())
            near = lambda a, b: 100 * max(a - now, now - b, 0) <= a1h + 1e-9
            t = a2.K29_why; n = int(re.search(r"根拠 (\d) 個", t)[1])
            k29 = OK if near(lo, hi) and near(clo, chi) and n - ("K31=○" in t) - 1 >= 1 else NG
        # ---- step_bm3_inputs.tri_row と step_bm3_build.triangles ----
        t_ = IN_.tri_row(d2, order, h1, h4, y, None)
        oldwhy = a1.K33_why; nk = None
        if M3.neck_ok(oldwhy): nk = IN_.neck_clear(d2, dict(id=i, time_utc=y["c_break_t"], side="買い" if sg > 0 else "売り", tf=a1.tf))
        _bc, c30 = M3.k30_new(q["k30B_n"], q["k31B_reach50"], oldwhy, nk, t_["pb"], x["k31C_reach50_fix"])
        stop_ok = y["c_stop_ok"] == "置ける"
        o.update(K29=k29, K25=t_["k25"], K38=M3.yn(M3.isline(t_["name"])), K22=OK, K30=M3.yn(c30 >= 2), K45=M3.convert("k45", q["k45_state_verdict"]), K52=OK if stop_ok and y["c_t10_px"] != "" else "置けない")
        b = a2.to_dict()
        o.update(K22_by="三角の線", pattern_name=t_["name"], stop_inside_recent=t_["stop"]["flag"], stop_recent_ext=t_["stop"]["ext"], K54_swing_px=t_["swing_px"] if stop_ok else "",
                 K06_text=M3.k06_text(o["K06"], "買い" if sg > 0 else "売り", t_["fall"], t_["rise"], ""), K17_text=M3.k17_text(o["K17"], b.get("K17_why", "")), K33_name_only=o["K33"],
                 K43_returned=o["K43"], K53_second=o["K53"], K29_bm2=a2.K29, K38_name_prev=y["name"])
        return dict(o=o, tf=a1.tf, K41_name=name41, pb=t_["pb"])
    run_rows("s5", s, f)


def rows_frame(s):
    """ck_tri と表に渡す行(三角の行の値段・損切り・利確と、s5 の答え)。"""
    ids, Y = ids_of(s); o5 = load("s5", s); cy = rd("step_cy_trades.csv.gz").set_index("id", drop=False)
    conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); G = _load("trpg", "../../../scripts/picture_gate.py"); rows = []
    for i in ids:
        if base_set(s) == "now":
            r = {k: cy.at[i, k] for k in ("向き", "入る時刻_utc", "入る値段", "損切り", "利確", "倍率")}
        else:
            c_ = conf.loc[i]; r = dict(向き="買い" if c_.確かめ_向き == "上" else "売り", 入る時刻_utc=c_.確かめ_入る時刻, 入る値段=c_.確かめ_入る値段, 損切り=c_.確かめ_損切り, 利確=c_.確かめ_利確, 倍率=c_.確かめ_倍率)
        sg = 1 if r["向き"] == "買い" else -1
        o = dict(o5[i]["o"]); o["K56"] = OK if G.check(sg, float(r["入る値段"]), float(r["損切り"]), float(r["利確"]))[0] else NG      # step_ck_merge の三角の行と同じ
        o["K52"] = o["K54"] = o["K57"] = OK
        rows.append(dict(id=i, 形="c", **r, **o))
    return strs(rows)


def s6(s):
    """step_ck_tri を読み込み、K09・K47〜K50 を入る時刻で付ける。K33_tri・K36_kept は s7 の表。"""
    R = rows_frame(s); ids = list(R.id); o7 = load("s7", s)
    R["K42"] = [o7[i]["K42"] for i in ids]                        # K47〜K50 の式にも主の K42 を渡す
    os.environ["CK_ROWS"] = "trirows_in.csv"; OVR["trirows_in.csv"] = R.assign(形="x")          # 読み込む時の繰り返しは 0 行にする
    OVR["step_cx2_k33tri.csv.gz"] = strs([dict(id=i, K33_tri=o7[i]["K33"]) for i in ids]); OVR["step_cx2_k36.csv.gz"] = strs([dict(id=i, K36_kept=o7[i]["K36"]) for i in ids])
    OVR["step_bn_items.csv.gz"] = strs(list(load("s1", s).values())); OVR["step_bn_items2.csv.gz"] = strs(list(load("s2", s).values()))
    dump = WORK / f"ck_{s}"; dump.mkdir(exist_ok=True); sys.argv = [sys.argv[0], str(dump)]
    T3 = _load("trck", "step_ck_tri.py"); o5 = load("s5", s)
    T3.tfm = pd.Series({i: o5[i]["tf"] for i in ids}); R = R.set_index("id", drop=False); T3.rows = R
    full_d = T3.d; m1 = T3.C["d"] and None if False else None
    A = _load("trau", "step_au_table.py")
    m1, _c = A.S.load(A.CACHE); Y = ids_of(s)[1]

    def f(i, y):
        T3.d = full_d
        if s.endswith("_cut"): T3.d = cutd(T3.B.read, m1, y)[2]
        T3.C["d"] = T3.d
        r = R.loc[i].to_dict(); new, why = T3.run(i, r, OK, o7[i]["K33"], o7[i]["K36"])
        return new
    run_rows("s6", s, f)


def s7(s):
    """K33_tri(step_cx2_k33tri の段)・K36_kept(step_cx2_k36)・K05 発表後版・K41 の向き・K02/K03(step_cx2b の式)・K25(step_cx2b.k25)。"""
    K36 = _load("trk36", "step_cx2_k36.py"); K33 = _load("trk33", "step_cx2_k33tri.py"); B = _load("trckb", "step_ck_build.py"); CZ = _load("trcz", "step_cz_cols.py")
    CX = _load("trcx", "step_cx2b.py"); ids, Y = ids_of(s); R = rows_frame(s).set_index("id", drop=False); o1 = load("s1", s); o5 = load("s5", s)
    A = _load("trau7", "step_au_table.py"); m1, c = A.S.load(A.CACHE); d = B.read.prep(c); NEWS = B.N1.news()
    # step_cx2b.news と同じ差し替え(FOMC 会見の時刻)
    r2 = NEWS[0].copy()
    for t in rd("step_cx2a_fomc_times.csv").itertuples():
        mm = r2.title.astype(str).str.contains("FOMC press conference") & (r2.date_local == t.date_local) & r2.start.isna()
        utc = lambda hm: pd.Timestamp(f"{t.date_local} {hm}").tz_localize(t.tz).tz_convert("UTC").tz_localize(None)
        r2.loc[mm, "start"], r2.loc[mm, "stop"], r2.loc[mm, "time_local"] = utc(t.time_local), utc(t.time_end_local), t.time_local
    new2 = (r2, *NEWS[1:]); conf = r2[(r2.org == "FED") & (r2.kind == "press_conference") & r2.title.astype(str).str.contains("FOMC") & r2.start.notna()]
    H = pd.Timedelta("60min"); CX.WORK = WORK / f"cx2b_{s}"; CX.rd_orig = CX.rd
    fr = R.assign(K25=[o5[i]["o"]["K25"] for i in R.id]).reset_index(drop=True)
    CX.rd = lambda f: fr.copy() if f == "step_cy_trades.csv.gz" else Y.loc[ids].reset_index(drop=True) if f == "step_bl_tri.csv.gz" else CX.rd_orig(f)
    while not CX.k25(): pass
    k25 = pickle.loads((CX.WORK / "k25.pkl").read_bytes())

    K24 = rd("step_cz_k24_tri.csv.gz"); K24 = K24[K24.組 == ("確かめ後" if base_set(s) == "cf" else "今の形")]
    brk_t = K24.assign(id=K24.id.str.replace("_cf", "", regex=False)).set_index("id"); brk_t = brk_t.brk_t.where(brk_t.brk_t != "", brk_t.抜けた足_終わり)      # 今の抜けが始まった足(終わりの時刻)。今の形は抜けた足

    o2 = load("s2", s)                                            # K28 の外へ出た足(前の足の終値が線の中・その足の終値が線の外)

    def f(i, y):
        d2 = cutd(B.read, m1, y)[2] if s.endswith("_cut") else d
        r = R.loc[i]; out_t = re.search(r"外へ出た足(\d{4}-\d\d-\d\dT\d\d:\d\d)", o2[i]["K28_why"])[1]; Ts = r["入る時刻_utc"][:16]; T = np.datetime64(Ts, "ns"); sg = 1 if r.向き == "買い" else -1; o = o5[i]["o"]; b = o1[i]
        ans, step = K33.k28_step(str(b["K28_why"]))
        k33 = OK if b["K33"] == OK else ans
        k02 = o["K02"]
        if k02 == "分からない": k02 = B.N1.k02_k05(Ts, r.向き, float(r["入る値段"]), new2)["K02_2y"]
        T_ = pd.Timestamp(Ts); hit = any(q.start - H <= T_ <= q.stop + H for q in conf.itertuples())
        # K42 の主: 今の抜けが始まった足から入る時刻まで(線の行と同じ step_bi_table.k42_since)
        xl = dict(d=d2, sg=sg, R=dict(T=Ts + ":00"))
        k42 = B.BI.k42_since(xl, out_t); n5 = d2.n_at("M5", T); bars = B.I._m5(xl, d2.n_at("M5", np.datetime64(out_t, "ns")) - 1, n5)
        body = max([k["body"] for k in bars if k["colour"] == sg], default=0.0)
        k42_bn = B.BI.k42_since(xl, brk_t[i])["k42_from_break_1atr"]          # 比べる列: BN の brk_t から
        return dict(K42=k42["k42_from_break_1atr"], K42_body=round(float(body), 3), brk_t=brk_t[i], out_t=out_t, K42_brk_t=k42_bn, K33=k33, K33_step=step, K36=K36.table_word(K36.kept(d2, T, sg)["kept"]), K02=k02, K03=NG if hit else o["K03"], K25=k25.get(i, {}).get("K25_fix", o["K25"]),
                    K05=B.N1.k02_k05(T, r.向き, float(r["入る値段"]), NEWS)["K05_announced"], K41=CZ.judge(o["K41"], CZ.side_of(o5[i]["K41_name"], sg, B.I.NAME_SIDE)))
    run_rows("s7", s, f)


def k44(s):
    """K44 = 指標を外しても同じ三角が見つかるか。三角の見つかり方の話なので今の抜けの足(step_bl_tri)で見る。397行に無い行だけ step_bn_items2.run_k44 を呼ぶ。"""
    have = rd("step_bn_items2.csv.gz").set_index("id").K44.to_dict(); ids = ids_of("cf")[0]; need = [i for i in ids if i not in have]
    T2 = _load("trk44", "step_bn_items2.py"); B = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
    T2.N1.tri_rows = lambda: B.loc[need].reset_index(drop=True); T2.WORK = WORK; T2.run_k44()
    got = pickle.loads((WORK / "k44.pkl").read_bytes()); have.update({i: got[i][0] for i in need})
    save("k44", "cf", {i: have[i] for i in ids})


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "y": make_y()
    else: globals()[mode](sys.argv[2])
