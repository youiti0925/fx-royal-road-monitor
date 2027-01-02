"""実験。観測専用 / 売買未使用。決め21(K06)・決め22(K01)の別の係の計算と照らし。step_tr_k06k01.py は開かずに書いた。勝ち負けは読まない。
python -B step_tr_k06k01_check.py join W / two W / over W / bars W / calc W / cmp W / cut W   (W = 下書き置き場。表は書かない)
今の主の答え = step_ck_join3 の設定(step_ck_plan3.csv)を関数でつないだ物(何も書かない)。"""
import collections
import importlib.util
import pickle
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
TAB, CODE = H / "tables", H / "code"
import numpy as np
import pandas as pd

OK, NG, UNK = "○", "×", "分からない"
END = "2024-02-01"
ONEH = np.timedelta64(1, "h")


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m


def rd(n):
    return pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)


def pk(W, n, v=None):
    if v is None: return pickle.loads((W / n).read_bytes())
    (W / n).write_bytes(pickle.dumps(v))


def join(W):
    J = load("chk_j", CODE / "step_ck_join3.py"); P = J.plan(TAB); bad, cache, ids, got = [], {}, {}, {}
    for p in (x for x in P if x["種類"] == "行"): ids[p["形"]] = list(J.pick(TAB, p, [], bad, "元", cache).index)
    P = J.newer(TAB, P, ids, bad, None)
    for p in (x for x in P if x["種類"] in ("答え", "値")):
        k, sh = p["項目"], p["形"]
        if sh not in ids: continue
        need = ids[sh]; u = J.pick(TAB, p, need, bad, "元", cache)
        if u is None or p["列"] not in u: bad.append(f"無い {k}/{sh}"); continue
        v = u.loc[need, p["列"]].tolist()
        if p["上書きの表"]:
            o = J.pick(TAB, p, need, bad, "上書き", cache); R = J.rules_of(p["上書きの規則"])
            v = [R.get(a, {}).get(b, a) for a, b in zip(v, o.loc[need, p["上書きの列"]])]
        got.setdefault(k, {}).update(zip(need, v))
    print("1段目 問題", bad); pk(W, "stage1.pkl", (P, ids, got))


def two(W):
    J = load("chk_j", CODE / "step_ck_join3.py"); P, ids, got = pk(W, "stage1.pkl"); bad = []
    Q = [p for p in P if p["種類"] == "二段" and (p["項目"] in J.EARLY or p["項目"].startswith("K47") or p["項目"] == "K48")]
    out = J.second(TAB, Q, ids, got, bad); print("2段目 問題", bad); pk(W, "two.pkl", (ids, got, out))


def over(W, only="K40,K36,K42"):
    """step_ck_join3 が他の作業で書き換え中で次の元の表を当てられない時の代わり: 8項目が読む次の元(K40・K36 = step_gb2_cols、K42 = step_fr5_brk)だけを自分で重ねて 2段目を作り直す。"""
    ids, got, _ = pk(W, "two.pkl"); P = pk(W, "stage1.pkl")[0]; J = load("chk_j", CODE / "step_ck_join3.py")
    for name, k, new, prev in (("step_gb2_cols", "K40", "K40_新", "K40_前"), ("step_gb2_cols", "K36", "K36_新", "K36_前"), ("step_fr5_brk", "K42", "K42_main", "前の_K42_main")):
        if k not in only.split(","): continue
        t = rd(name + ".csv.gz").set_index("id")
        d = sum(got[k].get(i) not in (t.at[i, prev], t.at[i, new]) for i in t.index)
        print(name, k, "表の前が今と違う", d, "重ねて変わる", sum(got[k][i] != t.at[i, new] for i in t.index))
        got[k] = dict(got[k], **t[new].to_dict())
    Q = [p for p in P if p["種類"] == "二段" and (p["項目"] in J.EARLY or p["項目"].startswith("K47") or p["項目"] == "K48")]
    bad = []; out = J.second(TAB, Q, ids, got, bad); print("2段目 問題", bad); pk(W, "two.pkl", (ids, got, out))


def base():
    M = rd("step_dw7_main.csv.gz"); assert len(M) == 2892 and M.id.is_unique and M["入る時刻_utc"].max() < END
    return M[["id", "形", "向き", "入る時刻_utc", "組_合わせ"]].to_dict("records")


def bars(W):
    """分けて途中を保存する: 年ごとの分足 → まとめ → 1時間足 → 4時間足。1回の命令でできる所まで。"""
    import time
    t0 = time.time(); BR = load("chk_br", CODE / "step_br_check.py"); D = BR.DATA
    files = [D / f"fxcm_m1_old/USDJPY_m1_{y}.csv.gz" for y in (2019, 2020, 2021)] + [D / f"fxcm_m1/USDJPY_m1_{y}.csv.gz" for y in (2022, 2023, 2024)] + [D / "fxcm_m1_gapfill/USDJPY_2023_week27.csv.gz"]
    assert all(f.exists() for f in files)
    for f in files:                                   # step_br_check.minutes と同じ読み方を 1 ファイルずつ
        out = W / ("raw_" + f.name.split(".")[0] + ".pkl")
        if out.exists(): continue
        if time.time() - t0 > 20: print("続きあり"); return
        X = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        X["t"] = pd.to_datetime(X.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        pk(W, out.name, X[X.t < END][["t", "BidOpen", "BidHigh", "BidLow", "BidClose"]])
    if not (W / "min.pkl").exists():
        X = pd.concat([pk(W, "raw_" + f.name.split(".")[0] + ".pkl") for f in files])
        m = X.drop_duplicates("t").sort_values("t").rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))
        assert m.t.max() < pd.Timestamp(END)
        pk(W, "min.pkl", (m.t.values, m[["o", "h", "l", "c"]].values))
        if time.time() - t0 > 15: print("続きあり"); return
    mt, mv = pk(W, "min.pkl"); m = pd.DataFrame(mv, columns=list("ohlc")); m.insert(0, "t", mt)
    for tf in ("H1", "H4"):
        if (W / f"{tf}.pkl").exists(): continue
        if time.time() - t0 > 15: print("続きあり"); return
        B = BR.bars(m, tf)
        if tf == "H4": B["w"] = BR.wilder(B)
        pk(W, f"{tf}.pkl", B)
    pk(W, "bars.pkl", (pk(W, "H1.pkl"), pk(W, "H4.pkl"))); print("足ができた")


def state_of(o, h, l, c, A):
    """step_fa_cols.k06_state と同じ付け方(3本分・同じ1本は足の色)。-> 印, 下げ, 上げ, 上げた後の急落か"""
    df = np.maximum.accumulate(h) - l; ri = h - np.minimum.accumulate(l)
    fall, rise = float(df.max()), float(ri.max()); jf, jr = int(df.argmax()), int(ri.argmax())
    st = "なし" if max(fall, rise) < 3 * A else "急落" if fall >= rise else "急騰"
    if st != "なし" and jf == jr == int(h[:jf + 1].argmax()) == int(l[:jr + 1].argmin()): st = "急落" if c[jf] < o[jf] else "急騰"
    return st, fall / A, rise / A, st == "急騰" and fall >= 3 * A and jf > jr


def k06(H1, H4, mt, mv, T, sg, kind="24本"):
    """kind: 24本(決め21) / 時計(今の主)。mt・mv = 1分足(始まりの時刻)。T より前に始まった分だけ使う。"""
    n = int(np.searchsorted(H1["end"], T, "right"))
    cols = [H1[k] for k in "ohlc"]
    if kind == "時計":
        last = H1["end"][n - 1]; a = int(np.searchsorted(H1["end"], last - np.timedelta64(24, "h"), "right"))
        o, h, l, c = (x[a:n] for x in cols); t_atr = last - np.timedelta64(24, "h"); part = 0
    else:
        hour = T.astype("datetime64[h]").astype("datetime64[ns]")
        i, j = np.searchsorted(mt, hour, "left"), np.searchsorted(mt, T, "left"); part = int(j - i)
        a = n - (23 if part else 24); o, h, l, c = (x[a:n] for x in cols)
        if part:
            q = mv[i:j]
            o, h, l, c = np.append(o, q[0, 0]), np.append(h, q[:, 1].max()), np.append(l, q[:, 2].min()), np.append(c, q[-1, 3])
        assert len(o) == 24
        t_atr = H1["end"][a - 1]
    A = float(H4["w"][int(np.searchsorted(H4["end"], t_atr, "right")) - 1])
    st, fa, ri, after = state_of(o, h, l, c, A)
    ans = NG if st == "急落" or (sg > 0 and after) else OK
    return dict(a=ans, st=st, fall=round(fa, 2), rise=round(ri, 2), atr=round(100 * A, 1), closed=n - a, part=part, start=str(H1["end"][a] - ONEH)[:16])


def daily(T=None, have=None):
    """日ごとの表。T を渡すと、その時に分からない行を消す(後の情報を消した作り直し)。"""
    if have: CK, D = have
    else: CK = load("chk_checks", H.parent / "v7_checks/code/checks.py"); D = CK.load_daily()
    if T is not None:
        day = CK.ny_date(pd.Timestamp(T))
        D = dict(us10=D["us10"][D["us10"].index < day], jp10=D["jp10"][D["jp10"].index < day], spx=D["spx"][D["spx"].index < day],
                 fed=D["fed"][D["fed"].datetime_utc < T], boj=D["boj"][D["boj"].datetime_utc < T], cur=D["cur"][D["cur"].date < day])
    return CK, D


def sign(x): return int(np.sign(round(float(x), 6)))


def k01(CK, D, T, sg, old=False):
    """4材料を自分で作る。old=True は通貨の強さを UTC の日付で切る(今の主)。"""
    T = pd.Timestamp(T); day = CK.ny_date(T); used = {}; v = {}
    u = D["us10"][D["us10"].index < day]; jp = D["jp10"][D["jp10"].index < day]
    v["金利"] = None
    if len(u) > 20 and len(jp):
        j0 = D["jp10"][D["jp10"].index <= u.index[-21]]
        if len(j0):
            v["金利"] = sign((u.iat[-1] - jp.iat[-1]) - (u.iat[-21] - j0.iat[-1])); used["米10年"] = u.index[-1]; used["日10年"] = jp.index[-1]
    f, b = (D[k][D[k].datetime_utc < T].sort_values("datetime_utc") for k in ("fed", "boj"))
    v["中銀"] = None
    if len(f) and len(b):
        bb = b.iloc[-1].label
        v["中銀"] = sign(np.sign(f.iloc[-1].change_bp) + (-1 if bb == "tightening_step" else 1 if bb == "easing_kept" else 0))
        used["FRB"] = f.iloc[-1].datetime_utc; used["日銀"] = b.iloc[-1].datetime_utc
    c = D["cur"]
    c = c[c.usable_from <= T.normalize()] if old else c[c.date < day]
    c = c.sort_values("date").iloc[-20:]; v["通貨の強さ"] = None; last = None
    if len(c) == 20:
        v["通貨の強さ"] = sign(c.strength_USD.sum() - c.strength_JPY.sum()); last = c.date.iloc[-1]; used["通貨"] = last
    s = D["spx"][D["spx"].index < day]; v["リスク"] = None
    if len(s) > 20: v["リスク"] = sign(s.iat[-1] / s.iat[-21] - 1); used["SP500"] = s.index[-1]
    side = {k: "集めていない" if x is None else "どちらでもない" if x == 0 else "味方" if x == sg else "逆" for k, x in v.items()}
    fr, fo = sum(x == "味方" for x in side.values()), sum(x == "逆" for x in side.values())
    return dict(a=OK if fr > fo else NG, friend=fr, foe=fo, side=side, funda=OK if fr > fo else NG if fr < fo else UNK,
                cur=side["通貨の強さ"], last="" if last is None else str(last)[:10], day=str(day)[:10], used=used)


def calc(W):
    import time
    t0 = time.time(); R = pk(W, "calc.pkl") if (W / "calc.pkl").exists() else {}
    todo = [r for r in base() if r["id"] not in R]
    if todo:
        mt, mv = pk(W, "min.pkl"); mt = mt.astype("datetime64[ns]"); H1, H4 = pk(W, "bars.pkl"); CK, D = daily(); print("読み込み", round(time.time() - t0)); t0 = time.time()
        for r in todo:
            if time.time() - t0 > 30: break
            i = r["id"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1
            new, old = k01(CK, D, T, sg), k01(CK, D, T, sg, old=True)
            x, y = k06(H1, H4, mt, mv, T, sg), k06(H1, H4, mt, mv, T, sg, "時計")
            R[i] = dict(r=r, T=T, sg=sg, k06=x, k06_old=y, k01=new, k01_old=old)
        pk(W, "calc.pkl", R)
        if len(R) < 2892: print("計算", len(R)); return
    CK, _ = daily()
    # 先の日の情報が入らない事(日付の一覧)
    for name in ("米10年", "日10年", "SP500", "通貨", "FRB", "日銀"):
        bad = n = gap = 0; g = []
        for q in R.values():
            u = q["k01"]["used"].get(name)
            if u is None: continue
            day = pd.Timestamp(q["k01"]["day"]); n += 1
            if name in ("FRB", "日銀"): bad += not u < pd.Timestamp(q["T"]); gap += CK.ny_date(u) >= day
            else: bad += not u < day; g.append((day - u).days)
        print(name, "使った行", n, "入る時より後(NY日以後)", bad, f"日の差 {min(g)}〜{max(g)}" if g else f"同じNY日で入る前の発表 {gap}")


def cmp(W):
    R = pk(W, "calc.pkl"); ids, got, out = pk(W, "two.pkl"); C = load("chk_s2", CODE / "step_ck_stage2.py")
    X = rd("step_tr_k06k01.csv.gz").set_index("id"); assert len(X) == 2892 and set(X.index) == set(R)
    shape = {i: s for s, v in ids.items() for i in v}
    bad = collections.defaultdict(list); ch = collections.defaultdict(list)
    for i, q in R.items():
        t = X.loc[i]; x, y, n, o = q["k06"], q["k06_old"], q["k01"], q["k01_old"]
        row = {c: v.get(i, "") for c, v in got.items()}
        # 今の主を自分の作りで作り直せるか
        cur = dict(K06=(y["a"], got["K06"][i]), K01=(o["a"], got["K01"][i]), 味方=(o["friend"], int(got["K01_味方の数"][i])), 逆=(o["foe"], int(got["K01_逆の数"][i])),
                   K47_ファンダ=(C.k47c6(row)[0], got["K47_ファンダ"][i]) if "K47_ファンダ" in got else (C.k47c6(row)[0], out["K47_ファンダ", shape[i]][i][0]))
        for k, (a, b) in cur.items():
            if a != b: bad["今の主 " + k].append((i, a, b))
        new = dict(row, K01=n["a"], K01_味方の数=str(n["friend"]), K01_逆の数=str(n["foe"]))
        f = dict(K47=(C.k47(row), C.k47(new)), K48=(C.k48(row), C.k48(new)), ファンダ=(C.k47c6(row), C.k47c6(new)),
                 yes=(C.k47_yes(row), C.k47_yes(new)), no=(C.k47_no(row), C.k47_no(new)), unk=(C.k47_unknown(row), C.k47_unknown(new)))
        first = lambda v: str(v[0]) if isinstance(v, tuple) else str(v)
        mine = {"K06_新": x["a"], "K06_前": y["a"], "K06_印": x["st"], "K06_下げATR": x["fall"], "K06_上げATR": x["rise"], "K06_ATRpips": x["atr"],
                "K06_閉じた本数": x["closed"], "K06_作りかけの分": x["part"], "K06_窓の始まり": x["start"], "K06_前_印": y["st"], "K06_前_下げATR": y["fall"], "K06_前_上げATR": y["rise"],
                "K01_新": n["a"], "K01_前": o["a"], "K01_味方の数": n["friend"], "K01_逆の数": n["foe"], "K01_味方の数_前": o["friend"], "K01_逆の数_前": o["foe"],
                "K01_通貨の強さ": n["cur"], "K01_通貨の強さ_前": o["cur"], "K01_NY日": n["day"], "K01_通貨の最後の日": n["last"], "K01_通貨の最後の日_前": o["last"],
                "K47_ファンダ_新": first(f["ファンダ"][1]), "K47_ファンダ_前": first(f["ファンダ"][0]), "K47_新": first(f["K47"][1]), "K47_前": first(f["K47"][0]),
                "K48_新": first(f["K48"][1]), "K48_前": first(f["K48"][0]), "K47_賛成の数_新": first(f["yes"][1]), "K47_賛成の数_前": first(f["yes"][0]),
                "K47_反対の数_新": first(f["no"][1]), "K47_反対の数_前": first(f["no"][0]), "K47_分からない数_新": first(f["unk"][1]), "K47_分からない数_前": first(f["unk"][0])}
        for c, v in mine.items():
            s = t[c]
            try: same = abs(float(s) - float(v)) < 1e-6
            except ValueError: same = s.replace("T", " ") == str(v).replace("T", " ")
            if not same: bad[c].append((i, "自分", v, "相手", s))
        for c, pair in (("K47_理由", f["K47"]), ("K48_理由", f["K48"]), ("K47_ファンダ_理由", f["ファンダ"])):
            if t[c] != pair[1][1]: bad[c].append((i, "自分", pair[1][1][:80], "相手", t[c][:80]))
        # 理由の文の数字
        if f"下げ{x['fall']:.2f}本分・上げ{x['rise']:.2f}本分" not in t["K06_理由"]: bad["K06_理由の数"].append((i, x["fall"], x["rise"], t["K06_理由"][:60]))
        word = lambda s: s if s == "集めていない" else s
        if "三角の抜けの行" not in t["K01_理由"]:
            seg = re.split(r" / (?=中銀の姿勢:|通貨の強さ:|リスクの向き:)", t["K01_理由"].split("。集めていない: ")[0])
            for k, jp in (("金利", "金利"), ("中銀", "中銀の姿勢"), ("通貨の強さ", "通貨の強さ"), ("リスク", "リスクの向き")):
                hit = [p for p in seg if re.search(jp + ": ", p)]
                if n["side"][k] != "集めていない" and not (hit and f"入る向きに{n['side'][k]}" in hit[-1]): bad["K01_理由の向き " + k].append((i, n["side"][k], hit[-1:]))
        elif f"通貨の強さ: " in t["K01_理由"] and f"入る向きに{n['cur']}" not in t["K01_理由"].split("通貨の強さ: ")[-1]: bad["K01_理由の向き 三角の行の通貨"].append((i, n["cur"]))
        g = q["r"]["組_合わせ"]
        for k, a, b in (("K06", got["K06"][i], x["a"]), ("K01", got["K01"][i], n["a"]), ("K47_ファンダ", first(f["ファンダ"][0]), first(f["ファンダ"][1])),
                        ("K47", first(f["K47"][0]), first(f["K47"][1])), ("K48", first(f["K48"][0]), first(f["K48"][1])),
                        ("K47の数", [first(f[k][0]) for k in ("yes", "no", "unk")], [first(f[k][1]) for k in ("yes", "no", "unk")])):
            if a != b: ch[k].append((i, str(a), str(b), g))
    print("照らして違う:", {k: len(v) for k, v in bad.items()} or "0")
    for k, v in bad.items(): print(" ", k, v[:5])
    for k, v in ch.items():
        print("変わる", k, len(v), "主", sum(z[3] == "主" for z in v), dict(collections.Counter(z[1] + "→" + z[2] for z in v)) if k != "K47の数" else "")
    pk(W, "cmp.pkl", (dict(bad), dict(ch)))
    p = [q["k06"] for q in R.values()]; print("作りかけ無し", sum(z["part"] == 0 for z in p))


def cut(W):
    """入る時刻以後の分足(1時間足・4時間足は作り直す)と日の値を消して作り直す。60 行 = 変わる行を混ぜる。"""
    BR = load("chk_br", CODE / "step_br_check.py"); mt, mv = pk(W, "min.pkl"); mt = mt.astype("datetime64[ns]"); R = pk(W, "calc.pkl")
    m = pd.DataFrame(mv, columns=list("ohlc")); m.insert(0, "t", mt)
    chg = sorted(k for k, q in R.items() if q["k06"]["a"] != q["k06_old"]["a"] or q["k01"]["friend"] != q["k01_old"]["friend"] or q["k01"]["foe"] != q["k01_old"]["foe"])
    rs = np.random.RandomState(2122)
    pick = list(rs.choice(chg, 30, replace=False)) + list(rs.choice(sorted(set(R) - set(chg)), 30, replace=False))
    CK, D = daily(); G = pk(W, "cut.pkl") if (W / "cut.pkl").exists() else {}
    import time
    t0 = time.time()
    for k in pick:
        if k in G: continue
        if time.time() - t0 > 25: break
        q = R[k]; T, sg = q["T"], q["sg"]; m2 = m[(m.t < T) & (m.t >= pd.Timestamp(T) - pd.Timedelta(days=300))]      # 4時間足の普段の値幅は 300日で全部の足と同じになる
        H1, H4 = BR.bars(m2, "H1"), BR.bars(m2, "H4"); H4["w"] = BR.wilder(H4)
        x = k06(H1, H4, m2.t.values, m2[list("ohlc")].values, T, sg)
        _, D2 = daily(T, (CK, D)); y = k01(CK, D2, T, sg)
        G[k] = x != q["k06"] or any(y[c] != q["k01"][c] for c in ("a", "friend", "foe", "funda", "last")); pk(W, "cut.pkl", G)
    print("後を消して作り直し", len(G), "違う", sum(G.values()), "(うち答えが変わる行", len(set(G) & set(chg)), ")")


if __name__ == "__main__":
    cmd, W = sys.argv[1], Path(sys.argv[2]); W.mkdir(parents=True, exist_ok=True)
    if cmd == "over": over(W, *sys.argv[3:])
    else: dict(join=join, two=two, bars=bars, calc=calc, cmp=cmp, cut=cut)[cmd](W)
