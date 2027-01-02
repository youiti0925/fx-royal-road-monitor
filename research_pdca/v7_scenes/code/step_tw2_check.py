"""実験。観測専用 / READY通知不可 / 売買未使用。手順TW の別の係の計算(MOMENTUM_EXIT_PLAN.md の「両側に仕掛ける形」の文だけから書いた)。
本物の値動きは読まない。本物の表で数える入口はここには作らない(試験用の作り物だけ)。
plans の列: id・線の足(M5/M15)・計画の時刻・{up,down}_計画_{線,損切り,利確,2倍以上}・交わるまでの本数(計画の足から交点までの線の足の数。空=交わらない)。
m1 の列: t(足の始まり)・{Bid,Ask}{Open,High,Low,Close}。
読み(文に無い所。仮):
 A 交点まで = 計画の足から数えて j 本目の線の足で j <= 交点までの本数(ちょうど交点の足は入れる)。交点が48本より先でも交点まで。
   本数が空か負(交点が過去=先では交わらない)は 48 本。
 B 本数は 1 分足がある枠だけを数える。消えた時刻 = 最後の線の足の終わり。当たった行は当たった時刻(反対側が消えた時刻)。分からないはその分。
 C 「当たった側だけ2倍以上」= 2倍の側の注文だけを置く(足りない側が先に当たっても消えない)。列 片_。
 D 足の途中で当たった足は始値を見ない。損切りに触れたら損切りの値段、そうでなく利確に触れたら利確。"""
import numpy as np
import pandas as pd

EPS = 1e-7
OK, NG = "○", "×"
UNKNOWN, NONE = "分からない", "当たらず"
TFM = {"M5": 5, "M15": 15}
MAXBARS = 48


def _arr(m1):
    a = {k: m1[k].to_numpy(float) for k in m1.columns if k != "t"}
    a["t"] = m1["t"].to_numpy().astype("datetime64[ns]")
    return a


def _first_hit(a, r, sides):
    """-> (当たった側, 足の番号 か None, 消えた時刻 か NaT)"""
    tfm = TFM[r["線の足"]]
    x = r.get("交わるまでの本数", "")
    nmax = MAXBARS if x is None or str(x) in ("", "nan") or float(x) < 0 else int(np.floor(float(x) + 1e-9))
    P = np.datetime64(r["計画の時刻"], "ns")
    i = int(np.searchsorted(a["t"], P, "left"))
    used, last = 0, None
    while i < len(a["t"]):
        slot = int(a["t"][i].astype("datetime64[m]").astype(np.int64)) // tfm
        if slot != last:
            used, last = used + 1, slot
            if used > nmax:
                break
        up = "up" in sides and a["AskHigh"][i] >= float(r["up_計画_線"]) - EPS
        dn = "down" in sides and a["BidLow"][i] <= float(r["down_計画_線"]) + EPS
        if up and dn:
            return UNKNOWN, i, a["t"][i]
        if up or dn:
            return ("up" if up else "down"), i, a["t"][i]
        i += 1
    # 消えた時刻: nmax 本目の枠の終わり(データがそこまで無ければ空)
    nat = np.datetime64("NaT", "ns")
    if nmax <= 0:
        return NONE, None, P
    if used > nmax:
        # last は nmax+1 本目の枠。1つ前の枠の終わり
        k = i - 1
        s = int(a["t"][k].astype("datetime64[m]").astype(np.int64)) // tfm if k >= 0 else None
        return NONE, None, np.datetime64((s + 1) * tfm, "m").astype("datetime64[ns]")
    if used == nmax and len(a["t"]):
        end = np.datetime64((last + 1) * tfm, "m").astype("datetime64[ns]")
        if a["t"][-1] + np.timedelta64(1, "m") >= end:
            return NONE, None, end
    return NONE, None, nat


def _fill(a, r, side, i):
    E = float(r[f"{side}_計画_線"])
    if side == "up":
        o = a["AskOpen"][i]
        return (float(o), True) if o >= E - EPS else (E, False)
    o = a["BidOpen"][i]
    return (float(o), True) if o <= E + EPS else (E, False)


_GATED = False          # 本物の入口(この道具には無い)が門を通した後だけ True


def _guard(ids):
    """門を通した入口から呼ばれた時か、作り物(id が SYN で始まる)の時だけ集計できる。"""
    if _GATED: return
    bad = [str(i) for i in ids if not str(i).startswith("SYN")]
    if bad: raise SystemExit(f"数えない: 門を通っていないのに本物の id {bad[:3]}")


def place(plans, m1):
    _guard(plans["id"])
    a = _arr(m1)
    out = []
    for r in plans.to_dict("records"):
        if r.get("抜ける前の計画として使える", OK) != OK:
            continue
        two = {s: r[f"{s}_計画_2倍以上"] == OK for s in ("up", "down")}
        o = {"id": r["id"]}
        for pre, sides in (("", ("up", "down")), ("片_", tuple(s for s in ("up", "down") if two[s]))):
            if sides:
                side, i, gone = _first_hit(a, r, sides)
            else:
                side, i, gone = "置かない", None, np.datetime64("NaT", "ns")
            o.update({pre + "当たった側": side, pre + "当たった時刻": pd.NaT, pre + "入った値段": np.nan, pre + "始値で入った": "",
                      pre + "損切り": np.nan, pre + "利確": np.nan, pre + "消えた時刻": pd.Timestamp(gone)})
            if side == UNKNOWN:
                o[pre + "当たった時刻"] = pd.Timestamp(a["t"][i])
            if side in ("up", "down"):
                px, at_open = _fill(a, r, side, i)
                o.update({pre + "当たった時刻": pd.Timestamp(a["t"][i]), pre + "入った値段": px, pre + "始値で入った": OK if at_open else NG,
                          pre + "損切り": float(r[f"{side}_計画_損切り"]), pre + "利確": float(r[f"{side}_計画_利確"])})
        hit = o["当たった側"] in ("up", "down")
        o["組_全部"] = OK
        o["組_両側2倍"] = OK if two["up"] and two["down"] else NG
        o["組_当たった側2倍"] = OK if o["片_当たった側"] in ("up", "down") else NG
        o["参考_当たった側が2倍"] = OK if hit and two[o["当たった側"]] else NG
        out.append(o)
    return pd.DataFrame(out)


def _exit(a, side, i, at_open, stop, tp):
    sg = 1 if side == "up" else -1
    p = "Bid" if sg > 0 else "Ask"
    O, H, L = a[p + "Open"], a[p + "High"], a[p + "Low"]
    for k in range(i, len(O)):
        adverse, favor = (L[k], H[k]) if sg > 0 else (H[k], L[k])
        if (k > i or at_open) and sg * (O[k] - stop) <= EPS:
            return k, float(O[k]), "損切り"
        if sg * (adverse - stop) <= EPS:
            return k, float(stop), "損切り"
        if sg * (favor - tp) >= -EPS:
            return k, float(tp), "利確"
    return None, np.nan, "まだ"


def outcome(placed, m1):
    _guard(placed["id"])
    a = _arr(m1)
    out = []
    for r in placed.to_dict("records"):
        o = {"id": r["id"]}
        for pre in ("", "片_"):
            o.update({pre + "出た時刻": pd.NaT, pre + "出た値段": np.nan, pre + "理由": ""})
            side = r[pre + "当たった側"]
            if side not in ("up", "down"):
                continue
            i = int(np.searchsorted(a["t"], np.datetime64(r[pre + "当たった時刻"], "ns"), "left"))
            k, px, why = _exit(a, side, i, r[pre + "始値で入った"] == OK, r[pre + "損切り"], r[pre + "利確"])
            o.update({pre + "理由": why, pre + "出た値段": px})
            if k is not None:
                o[pre + "出た時刻"] = pd.Timestamp(a["t"][k])
        out.append(o)
    return pd.DataFrame(out)


# ---------------- 試し(作り物の足だけ)と、step_tw_both.py との突き合わせ(上を書き終えた後に足した) ----------------

def synth(seed, minutes=2500, weekend=True):
    """値段は 1 pip 刻み(ちょうど届く場面が多く出る)。金曜の夜から始め、週末の穴・欠けた分・Bid と Ask の差(0〜3 pips)。"""
    rs = np.random.RandomState(seed)
    t = pd.date_range("2022-03-04 12:00" if weekend else "2022-03-08 00:00", periods=minutes + 2 * 1440, freq="1min")
    wd, h = t.dayofweek.values, t.hour.values
    t = t[~((wd == 5) | ((wd == 4) & (h >= 22)) | ((wd == 6) & (h < 22)))][:minutes]
    t = t[rs.rand(len(t)) > .05]
    n = len(t)
    jump = np.where(np.r_[False, np.diff(t.values) > np.timedelta64(1, "h")], rs.randint(-40, 41, n), 0)
    wide = np.where(rs.rand(n) < .02, 8, 1)
    body = rs.randint(-3, 4, n) * wide
    c = 11500 + np.cumsum(jump + body)
    o = c - body
    hi = np.maximum(o, c) + rs.randint(0, 4, n) * wide
    lo = np.minimum(o, c) - rs.randint(0, 4, n) * wide
    sp = rs.randint(0, 4, n)
    m = {"t": t}
    for k, v in (("Open", o), ("High", hi), ("Low", lo), ("Close", c)):
        m["Bid" + k] = np.round(v / 100, 2)
        m["Ask" + k] = np.round((v + sp) / 100, 2)
    return pd.DataFrame(m)


def synth_plans(m1, seed, n):
    rs = np.random.RandomState(seed)
    rows = []
    for j in range(n):
        tf = ("M5", "M15")[rs.randint(2)]
        k = rs.randint(10, len(m1) - 10)
        if j % 10 == 0:                                   # 週末の直前に置く
            fri = m1.index[m1.t < pd.Timestamp("2022-03-04 22:00")]
            if len(fri) > 40: k = int(fri[-rs.randint(1, 40)])
        P = m1.t.iloc[k].floor(f"{TFM[tf]}min")
        mid = int(round(m1.BidClose.iloc[max(m1.t.searchsorted(P) - 1, 0)] * 100))
        r = {"id": f"SYN{seed}_{j:03d}", "元": "三角", "線の足": tf, "計画の時刻": str(P)[:16].replace(" ", "T"), "抜ける前の計画として使える": OK if j % 23 else NG,
             "交わるまでの本数": [np.nan, -1.0, 0.0, 0.4, 1.0, 2.0, 2.5, 3.0, 7.3, 12.0, 30.6, 60.0, 90.5][rs.randint(13)]}
        for p, s in (("up", 1), ("down", -1)):
            E = mid + s * rs.randint(1, 20); st = E - s * rs.randint(1, 15); tp = E + s * rs.randint(1, 45)
            r.update({f"{p}_計画_線": f"{E / 100:.3f}", f"{p}_計画_損切り": f"{st / 100:.3f}", f"{p}_計画_利確": f"{tp / 100:.3f}",
                      f"{p}_計画_2倍以上": OK if s * (tp - E) >= 2 * s * (E - st) else NG})
        rows.append(r)
    return pd.DataFrame(rows)


def _s(v):
    if v is None or (isinstance(v, str) and v == "") or (not isinstance(v, str) and pd.isna(v)): return ""
    if isinstance(v, str): return v.replace(" ", "T")[:16] if len(v) >= 16 and v[:2] == "20" else v
    if isinstance(v, (pd.Timestamp, np.datetime64)): return str(pd.Timestamp(v)).replace(" ", "T")[:16]
    return f"{float(v):.3f}"


def _rows(mp, mo, theirs):
    """両方の 1 行を同じ形にそろえる。"""
    out = []
    for a, b in zip(mp.to_dict("records"), mo.to_dict("records")):
        r = {**a, **b}
        d = {}
        for pre in ("", "片_"):
            side = r[pre + "当たった側"]
            for k in ("当たった側", "当たった時刻", "入った値段", "損切り", "利確", "出た時刻", "出た値段", "理由"):
                d[pre + k] = _s(r[pre + k])
            d[pre + "消えた時刻"] = _s(r[pre + "消えた時刻"]) if side in (NONE, UNKNOWN) else ""
            d[pre + "始値で入った"] = OK if r[pre + "始値で入った"] == OK else ""
        hit = r["当たった側"] in ("up", "down")
        d["組_全部(当たり)"] = OK if hit else ""
        d["組_両側2倍(当たり)"] = OK if hit and r["組_両側2倍"] == OK else ""
        d["組_2倍の側だけ"] = OK if r["組_2倍の側だけ" if theirs else "組_当たった側2倍"] == OK else ""
        d["参考"] = OK if r["参考_当たった側が2倍"] == OK else ""
        out.append((r["id"], d))
    return out


def _theirs():
    import importlib.util
    import sys
    from pathlib import Path
    sys.dont_write_bytecode = True
    sp = importlib.util.spec_from_file_location("tw_theirs", Path(__file__).resolve().parent / "step_tw_both.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


def compare(seeds=range(40), n=25):
    T = _theirs()
    count, diffs, seen = 0, [], {}
    for seed in seeds:
        m1 = synth(seed, minutes=400 if seed % 5 == 4 else 2500, weekend=seed % 4 != 3)
        plans = synth_plans(m1, seed, n)
        p1 = place(plans, m1); o1 = outcome(p1, m1)
        p2 = T.place(plans, m1); o2 = T.outcome(p2, m1)
        assert list(p1.id) == list(p2.id)
        for (i, a), (_, b) in zip(_rows(p1, o1, False), _rows(p2, o2, True)):
            count += 1
            d = {k: (a[k], b[k]) for k in a if a[k] != b[k]}
            if d:
                q = plans.set_index("id").loc[i]
                diffs.append((i, seed, q["線の足"], q["計画の時刻"], q["交わるまでの本数"], d))
            for k, v in (("分からない", a["当たった側"] == UNKNOWN), ("当たらず", a["当たった側"] == NONE), ("始値で入った", a["始値で入った"] == OK),
                         ("入った足で出た", a["出た時刻"] != "" and a["出た時刻"] == a["当たった時刻"]), ("まだ", a["理由"] == "まだ")):
                seen[k] = seen.get(k, 0) + int(v)
        # 入った後、同じ 1 分で損切りと利確の両方に届いた数
        a_ = _arr(m1)
        for r in o1.merge(p1, on="id").to_dict("records"):
            if r["理由"] == "損切り":
                k = int(np.searchsorted(a_["t"], np.datetime64(r["出た時刻"], "ns")))
                both = a_["BidHigh"][k] >= r["利確"] - EPS if r["当たった側"] == "up" else a_["AskLow"][k] <= r["利確"] + EPS
                seen["同じ分に両方"] = seen.get("同じ分に両方", 0) + int(both)
    print("比べた場面", count, "違う行", len(diffs), "作り物の中の数", seen)
    ints = [x for x in diffs if not pd.isna(x[4]) and float(x[4]) == int(float(x[4]))]
    print("違う行のうち、本数が整数", len(ints), "整数でない", len(diffs) - len(ints))
    for x in diffs[:6]: print(" ", x)
    for x in [x for x in diffs if x not in ints][:10]: print("  整数でない:", x)
    return diffs


def future(seeds=range(6)):
    """時刻 T より後の足を消す・変える。T より前に決まった事が変わらないか(両方のプログラム)。"""
    T_ = _theirs(); bad = {"私": 0, "相手": 0}; checks = 0
    for seed in seeds:
        m1 = synth(seed); plans = synth_plans(m1, seed, 25)
        base = {"私": (lambda m: (place(plans, m), m), outcome), "相手": (lambda m: (T_.place(plans, m), m), T_.outcome)}
        rs = np.random.RandomState(seed + 99)
        for k in rs.randint(100, len(m1) - 100, 5):
            cut = m1.t.iloc[k]; alt = m1.copy(); w = alt.t >= cut
            alt.loc[w, alt.columns[1:]] = alt.loc[w, alt.columns[1:]] + np.round(rs.randint(-50, 51) / 100, 2)
            for name, (pl, oc) in base.items():
                A = oc(pl(m1)[0], m1).to_dict("records"); PA = pl(m1)[0].to_dict("records")
                for m2 in (m1[m1.t < cut], alt):
                    PB = pl(m2)[0]; B = oc(PB, m2).to_dict("records"); PB = PB.to_dict("records")
                    for x, ox, y, oy in zip(PA, A, PB, B):
                        checks += 1
                        for pre in ("", "片_"):
                            def before(v): return _s(v) != "" and _s(v) < _s(cut)
                            if before(x[pre + "当たった時刻"]) or before(y[pre + "当たった時刻"]):
                                bad[name] += any(_s(x[pre + c]) != _s(y[pre + c]) for c in ("当たった側", "当たった時刻", "入った値段", "損切り", "利確"))
                            if x[pre + "当たった側"] == NONE and _s(x[pre + "消えた時刻"]) and _s(x[pre + "消えた時刻"]) <= _s(cut):
                                bad[name] += (y[pre + "当たった側"], _s(y[pre + "消えた時刻"])) != (NONE, _s(x[pre + "消えた時刻"]))
                            if before(ox[pre + "出た時刻"]) or before(oy[pre + "出た時刻"]):
                                bad[name] += any(_s(ox[pre + c]) != _s(oy[pre + c]) for c in ("出た時刻", "出た値段", "理由"))
    print("後の足を消す・変える: 調べた行", checks, "前の判断の違い", bad)


def guardcheck():
    real = pd.DataFrame({"id": ["BL0001"]})
    for f in (lambda: place(real, None), lambda: outcome(real, None)):
        try: f()
        except SystemExit as e: assert "門を通っていない" in str(e)
        else: raise AssertionError("本物の id が通った")
    print("門なしの本物の id: 止まった")


def plancheck():
    """本物の計画の表の、抜ける前の列だけを読み、値段の側がおかしい行を数える。"""
    from pathlib import Path
    use = ["id", "抜ける前の計画として使える"] + [f"{p}_計画_{k}" for p in ("up", "down") for k in ("線", "損切り", "利確")]
    X = pd.read_csv(Path(__file__).resolve().parents[1] / "tables/step_rc4_both.csv.gz", comment="#", usecols=use, dtype=str, keep_default_na=False)
    Z = X[X["抜ける前の計画として使える"] == OK]
    bad = []
    for p, sg in (("up", 1), ("down", -1)):
        E, s, t = (pd.to_numeric(Z[f"{p}_計画_{k}"], errors="coerce") for k in ("線", "損切り", "利確"))
        bad += [(i, p, "損切り") for i in Z.id[~(sg * (E - s) > EPS)]] + [(i, p, "利確") for i in Z.id[~(sg * (t - E) > EPS)]]
    print("使える行", len(Z), "値段の側がおかしい", len(bad), bad)


if __name__ == "__main__":
    guardcheck(); plancheck(); compare(); future()
