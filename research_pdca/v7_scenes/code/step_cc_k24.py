"""実験。観測専用 / READY通知不可 / 売買未使用。手順CC(1): 今の主の K24 の列(step_bb6_rows の k24_reject3_wick05)をコードどおりに別に作り直して照らす。
作り手の関数は呼ばない(読んで写した決まりは notes/step_cc.md)。勝ち負けは計算しない。python -B step_cc_k24.py run / cut i n"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7ccv", HERE / "code/step_bv_check.py")
V = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(V)          # 自分の足作りと入力の読み方だけを借りる
np, pd, TAB, OK, NG, mk, rd = V.np, V.pd, V.TAB, V.OK, V.NG, V.mk, V.read_csv
WAIT, EPS, START = "まだ", 1e-9, np.datetime64("2022-02-11T00:00", "ns")     # ATR はこの時刻からの足で計算(作り手の足の始まり)


def bars(m):
    B = V.all_bars(m)
    for tf, b in B.items():
        k = int(np.searchsorted(b["end"], START, "right"))
        h, l, c = b["h"][k:], b["l"][k:], b["c"][k:]; pc = np.r_[c[:1], c[:-1]]
        tr = np.maximum(h, pc) - np.minimum(l, pc)
        b["w"] = np.r_[np.full(k, np.nan), pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values]      # Wilder
    return B


def inputs():
    """行と、その行の抜け(場面の表の「戻って返した」の1行)。"""
    ids = rd(TAB / "step_bm_items.csv.gz", usecols=["id", "period", "time_utc", "side"])
    rows, L = [], []
    for p, suf in (("halfyear", "halfyear"), ("2y_extra", "2y_extra")):
        s = rd(TAB / f"scene_lines_{suf}.csv", usecols=["time_utc", "side", "type", "tf", "name", "line_id", "a_t", "a_px", "b_t", "b_px", "line_px", "after_back_t", "after_outcome"])
        s = s[s.type.isin(list("1234"))].copy()
        s["lk"] = [f"水平|{r.tf}|{'山' if 'の山' in r.name else '谷'}|{r.a_t}" if r.type == "4" else
                   f"首|{r.tf}|{'山の首' if r.side == '売り' else '底の首'}|{r.a_t}|{r.b_t}" if r.type in ("2", "3") else
                   f"斜め|{r.tf}|{'上' if r.side == '買い' else '下'}|{r.a_t}|{r.b_t}" for r in s.itertuples(index=False)]
        a = rd(TAB / f"items45_{p}.csv.gz", usecols=["id", "rep_line_id"])
        q = ids[ids.period == p].merge(a, on="id").merge(s[s.after_outcome == "戻って返した"], left_on=["time_utc", "side", "rep_line_id"], right_on=["after_back_t", "side", "line_id"],
                                                          how="left", suffixes=("", "_brk"), validate="one_to_one")
        assert q.lk.notna().all(); rows.append(q); L.append(s)
    R = pd.concat(rows, ignore_index=True); L = pd.concat(L, ignore_index=True)
    ev = L.drop_duplicates(["lk", "side", "time_utc"]).sort_values(["time_utc", "side", "lk"])      # 同じ線・向き・抜けた時刻は1つ
    ev = {(r.lk, r.side, r.time_utc): r._asdict() for r in ev.itertuples(index=False)}
    return [dict(id=r.id, time=r.time_utc, ev=ev[(r.lk, r.side, r.time_utc_brk)]) for r in R.itertuples(index=False)]


def one(B, r, band=None):
    """-> K24 の列。band: 帯だけを別の足の ATR で測る時の足(原因を分けるため)。コードは None = 水平は5分足、斜め・首は線の足。"""
    y = r["ev"]; T = np.datetime64(r["time"], "ns"); sg = 1 if y["side"] == "買い" else -1; typ = y["type"]
    b5 = B["M5"]; o, h, l, c, end, a5 = (b5[k] for k in ("o", "h", "l", "c", "end", "w")); n5 = V.n_at(b5, T)
    if typ == "4":
        tf = "M5"; level = float(y["line_px"]); z0 = V.n_at(b5, np.datetime64(y["time_utc"], "ns")) - 1      # 抜けた5分足から読む
        line = lambda j: level; atf = "M5"
    else:
        tf = atf = y["tf"]; b = B[tf]
        flat = typ in ("2", "3")
        ln = V.Line(b, y["a_t"], y["line_px"] if flat else y["a_px"], y["b_t"], y["line_px"] if flat else y["b_px"])
        born = ln.ib + V_WING[tf] + 1; z0 = V.n_at(b5, b["end"][born - 1])
        cache = {}

        def line(j, ln=ln, b=b):
            if j not in cache:
                prev = end[j - 1] if j > 0 else end[0] - np.timedelta64(5, "m")
                cache[j] = float(ln.at(V.n_at(b, prev)))
            return cache[j]
    atr = lambda t: float(B[atf]["w"][V.n_at(B[atf], t) - 1])
    # ---- 抜けの状態(5分足を順に読む) ----
    dist = lambda j: sg * (c[j] - line(j)); near = l if sg > 0 else h; far = h if sg > 0 else l
    st = None; i = z0
    while i < n5:
        if not dist(i) > 0: i += 1; continue
        brk = i; conf = None; reach = None; wait = False
        while i < n5 and dist(i) > 0:
            if dist(i) >= 0.3 * a5[i] - EPS:
                reach = i
                if i + 1 >= n5: wait = True
                elif sg * (c[i + 1] - c[i]) > EPS: conf = i + 1; break
            i += 1
        dec = reach if reach is not None else i - 1
        if conf is None:
            if wait: st = dict(state="次の足待ち", brk=brk, dec=dec); break
            if i >= n5: st = dict(state="終値で抜けた", brk=brk, dec=dec); break
            st = dict(state="抜け失敗", brk=brk, dec=dec); continue
        res, touch_r, back_r, failed = "はっきり抜けた", None, None, False
        for i in range(conf + 1, n5):
            if dist(i) <= -0.3 * a5[i] + EPS: failed = True; break
            if touch_r is None:
                if sg * (near[i] - line(i)) <= 0.01 + EPS: touch_r, res = i, "抜けた後に線へ戻った"
            elif back_r is None and sg * c[i] > sg * far[i - 1] + EPS: back_r, res = i, "戻って返した"
        if not failed: st = dict(state=res, brk=brk, dec=dec, touch_r=touch_r); break
        st = dict(state="抜け失敗", brk=brk, dec=dec)
    assert st is not None, r["id"]
    # ---- 返した足の取り直し(入る色・帯の外) ----
    back = None
    if st.get("touch_r") is not None:
        st["state"] = "抜けた後に線へ戻った"
        for j in range(st["touch_r"] + 1, n5):
            if sg * (c[j] - far[j - 1]) > EPS and sg * (c[j] - o[j]) > EPS and sg * (c[j] - line(j)) > 0.25 * atr(end[j]) + EPS: back = j; st["state"] = "戻って返した"; break
    out = dict(id=r["id"], state=st["state"], band_tf=atf, K24=WAIT, touch_t="", first_t="", last_t="", back_t="" if back is None else str(end[back])[:16], band_pips="", brk_t=str(end[st["brk"]])[:16])
    if back is None: return out
    # ---- 戻り(帯の外に出た後、確かめた足より後で帯に届く足)と、ひげの足 ----
    w = 0.25 * (atr(T) if band is None else float(B[band]["w"][V.n_at(B[band], T) - 1])); out["band_pips"] = round(100 * w, 2)
    kc = st["dec"] + 1; left = None; touch = None
    for j in range(st["brk"], n5):
        if left is None:
            if dist(j) > w + EPS: left = j
        elif j > kc and sg * (near[j] - line(j)) <= w + EPS: touch = j; break
    if touch is None: return out
    hits = []
    for j in range(touch, back + 1):
        wick = sg * ((min(o[j], c[j]) if sg > 0 else max(o[j], c[j])) - near[j]); body = abs(c[j] - o[j])
        if sg * (near[j] - line(j)) <= w + EPS and sg * (c[j] - line(j)) > w + EPS and wick > EPS and wick >= 0.5 * body - EPS: hits.append(j)
    stamp = lambda j: str(end[j])[:16]
    out.update(K24=mk(bool(hits)), touch_t=stamp(touch), first_t=stamp(hits[0]) if hits else "", last_t=stamp(hits[-1]) if hits else "")
    return out


V_WING = dict(W=5, D=5, H4=5, H1=5, M15=2, M5=2)


def current():
    return rd(TAB / "step_bb6_rows.csv.gz", usecols=["id", "k24_reject3_wick05", "k24_reject3_wick05_first_t", "k24_reject3_wick05_last_t"]).set_index("id")


def run():
    B = bars(V.minutes()); R = inputs(); X = pd.DataFrame([one(B, r) for r in R]); assert len(X) == 9585
    cur = current().loc[X.id]
    for a, b in (("K24", "k24_reject3_wick05"), ("first_t", "k24_reject3_wick05_first_t"), ("last_t", "k24_reject3_wick05_last_t")):
        X["cur_" + a] = cur[b].values
        d = X[X[a] != X["cur_" + a]]; print(a, "違う行", len(d), d.id.tolist()[:12])
    print("状態", X.state.value_counts().to_dict())
    V.save("step_cc_k24_rebuild.csv.gz", X)
    t = rd(TAB / "step_bm2_items.csv.gz", usecols=["id", "K24"]).set_index("id").loc[X.id]
    print("bm2 の K24 と bb6 の列の違い", int((t.K24.values != X.cur_K24.values).sum()))
    # ---- BV の未確認 573 行の原因 ----
    D = rd(TAB / "step_bv_diff.csv.gz"); u = D[(D["item"] == "K24") & (D["table"] == "bm2(今の列)") & (D.cls == "未確認")]
    byid = {r["id"]: r for r in R}; Xi = X.set_index("id"); out = []
    for i in u.id:
        again15 = one(B, byid[i], band=byid[i]["ev"]["tf"])          # 帯だけを線の足で測った場合
        typ = byid[i]["ev"]["type"]; prev = u.set_index("id").why[i].split("作り直すと ")[1].split(" ")[0]
        if typ == "4" and byid[i]["ev"]["tf"] != "M5" and again15["K24"] != Xi.K24[i]: cause = "水平の線の帯は5分足のATR(私は線の足で作り直した)"
        else: cause = "私の前の作り直しの手順の違い(ATRの式の始まり・抜けと確かめの足・線の値の取り方)"
        out.append(dict(id=i, line_type=typ, line_tf=byid[i]["ev"]["tf"], bv_rebuild=prev, current=Xi.cur_K24[i], exact=Xi.K24[i], cause=cause))
    U = pd.DataFrame(out); V.save("step_cc_k24_unsure.csv.gz", U)
    print("未確認だった行", len(U)); print(U.groupby(["cause", "line_type"]).size().to_string())
    ro = D[(D["item"] == "K24") & (D["table"] == "royal") & (D.cls == "未確認")]; print("royal 未確認", len(ro))


def cut(i, n):
    m = V.minutes(); B = bars(m); R = inputs(); bad = []
    pick = [R[j] for j in np.sort(np.random.RandomState(20270118).choice(len(R), 200, replace=False))][i::n]
    for r in pick:
        T = pd.Timestamp(r["time"]); old = [pd.Timestamp(r["ev"][k]) for k in ("a_t",) if r["ev"][k]]
        m2 = m[(m.t < T) & (m.t > min([T - pd.Timedelta(days=90)] + [t - pd.Timedelta(days=30) for t in old]))]      # 線の起点と ATR に要る分だけ残す
        if one(B, r) != one(bars(m2), r): bad.append(r["id"])
    print("分け", i, "確かめた", len(pick), "違う行", len(bad), bad[:5])


if __name__ == "__main__":
    run() if sys.argv[1] == "run" else cut(int(sys.argv[2]), int(sys.argv[3]))
