"""実験。観測専用 / READY通知不可 / 売買未使用。
v6m: tri / retouch の利確1 = 入る値段より先で一番近い「主要な線」。(a) 1時間足の確定した山(売りは谷。左右2本、直近500本) (b) K10の壁
(1円キリ番・日足と週足の山谷・直近5日の高安) (c) 型そのものの端(型の線の端点と触れた点の最高値/最安値)。15分足の小さな山谷は候補にしない(near_m15 は記録)。
leg_ext(上の足の今の流れの伸び)は記録だけ。勝ち負け・出方は計算しない。
python -B v6m.py calc DIR SIZE  /  cut CSV OUT"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6l                                                  # noqa: E402
from v6l import v6k, v6j, v6i, v6h, v6, v5, v4, np, pd      # noqa: E402

v6b = v6i.v6b
LOOK, EPS = v6l.LOOK, v6l.EPS


def swings_ahead(c, T, e, sg, tf):
    """入る値段より先の、確定した山(谷)。-> [(返した向きの値段, 足の閉じた時刻)]"""
    up = sg > 0; n = c.n_at(tf, T); P = v6h.local(c, tf, up); px = c.arr[tf][1 if up else 2]
    P = P[(P >= n - LOOK) & (P <= n - 3)]
    return [(sg * float(px[j]), str(pd.Timestamp(c.ends[tf][j]))) for j in P if sg * float(px[j]) > sg * e + EPS]


def pattern_end(c, det, ptf, sg):
    """型の2本の線の端点と触れた点のうち、入る向きの一番外。"""
    pts = []
    for ln, col in ((det["U"], 1), (det["D"], 2)):
        for i in [ln[0], ln[2]] + list(ln[4]):
            pts.append((sg * float(c.arr[ptf][col][int(i)]), str(pd.Timestamp(c.ends[ptf][int(i)]))))
    return max(pts)


def target1(c, k, sg, det, ptf, size):
    T = c.d.end["M5"][k]; e = v4.entry_at(c, dict(sg=sg), k)[1]; ys = "山" if sg > 0 else "谷"
    cand = [(v, "a", f"1時間足の{ys}", "H1", t) for v, t in swings_ahead(c, T, e, sg, "H1")]
    cand += [(sg * float(p), "b", nm, "", "") for p, nm in c.swinglevels(T) if sg * float(p) > sg * e + EPS]
    yen = float(np.floor(e) + 1 if sg > 0 else np.ceil(e) - 1)
    cand.append((sg * yen, "b", "キリ番(1円)", "", ""))
    v, t = pattern_end(c, det, ptf, sg)
    if v > sg * e + EPS: cand.append((v, "c", "型の一番高い所" if sg > 0 else "型の一番低い所", ptf, t))
    val, kind, nm, tf, at_ = min(cand)
    m15 = swings_ahead(c, T, e, sg, "M15")
    out = dict(tp1=round(sg * val, 3), tp1_kind=kind, tp1_name=nm, tp1_src_tf=tf, tp1_src_end_utc=at_, tp1_pips=round(100 * (val - sg * e), 1),
               tp1_same="+".join(sorted({x[1] for x in cand if x[0] - val <= .001 + EPS})),
               near_m15=None if not m15 else round(100 * (min(m15)[0] - sg * e), 1))
    # 記録だけ: 上の足の今の流れがどれだけ伸びたか
    dtf = v6b.DTF[size]; n = c.n_at(dtf, T); d = int(v6b.dow_of(c, dtf)["state"][n - 1])
    g = c.flow(size, d, k) if d else "noleg"
    if isinstance(g, str): out.update(leg_tf=dtf, leg_dir=d, leg_pips=None, leg_ext=None, leg_from_end_pct=None)
    else:
        R = d * (g["F"] - g["S"]); A = float(c.X["atr"][dtf][n - 1])
        out.update(leg_tf=dtf, leg_dir=d, leg_pips=round(100 * R, 1), leg_ext=round(R / A, 2), leg_from_end_pct=round(100 * d * (g["F"] - e) / R, 1))
    return out


def calc(folder, size, budget=12.0):
    """1分以内で止め、続きは次の呼び出しで(1行ずつ候補を作り直す)。"""
    import time
    m1, c = v6.load_all()
    A = pd.read_csv(HERE / "tables/all_moments_k.csv", comment="#", dtype={"cid": str})
    A = A[A["size"] == size].to_dict("records")
    p = Path(folder) / f"tp_{size}.csv"
    rows = pd.read_csv(p, dtype={"cid": str}).to_dict("records") if p.exists() else []
    start = time.time()
    for q in A[len(rows):]:
        k, sg = int(q["k"]), int(q["sg"])
        fn = v6i.cand_tri if q["source"] == "tri" else v6i.cand_retouch
        x = next(x for x in fn(c, k, k + 1, size)[0] if x["sg"] == sg and v6j.cid_of(x) == q["cid"])
        t = target1(c, k, sg, x["det"], x["ptf"], size)
        rows.append(dict(cid=q["cid"], k=k, **t, opp1=v6l.opp_line(c, k, sg, v6.DTF[size], t["tp1"])))
        if time.time() - start > budget: break
    pd.DataFrame(rows).to_csv(p, index=False)
    print(size, len(rows), "/", len(A))


def cut(src, out):
    m1, c = v6.load_all()
    res = []
    for q in pd.read_csv(src, comment="#", dtype={"cid": str}).to_dict("records"):
        part = m1[m1.t <= pd.Timestamp(q["time_utc"])].reset_index(drop=True)
        c2 = v5.C(part, part.t.iloc[-1] + pd.Timedelta("1min"))
        k = len(c2.d.end["M5"]) - 1
        while c2.d.minute(c2.d.end["M5"][k]) >= len(c2.d.t): k -= 1
        fn = v6i.cand_tri if q["source"] == "tri" else v6i.cand_retouch
        hit = []
        for x in fn(c2, k, k + 1, q["size"])[0]:
            if x["sg"] == q["sg"] and v6j.cid_of(x) == q["cid"]:
                g = v6i.judge(c2, x); ex = v6j.extra(c2, x)
                hit.append(dict(g["row"], **ex, **v6k.bar_stop(c2, k, q["sg"], ex["stop_line"]), **target1(c2, k, q["sg"], x["det"], x["ptf"], q["size"])))
        same = lambda a: str(hit[0].get(a)) == str(q.get(a)) or (pd.isna(q.get(a)) and (hit[0].get(a) is None or pd.isna(hit[0].get(a))))
        diff = "出ない" if not hit else " ".join(a for a in ("entry", "stop_bar_price", "tp1", "tp1_kind", "tp1_name", "tp1_pips", "near_m15", "leg_ext", "leg_from_end_pct")
                                              if not same(a))
        res.append(dict(name=q["name"], time_utc=q["time_utc"], same=int(not diff), diff=diff))
        if diff: print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)
    print("cut", sum(r["same"] for r in res), "/", len(res))


if __name__ == "__main__":
    if sys.argv[1] == "calc": calc(sys.argv[2], sys.argv[3], *map(float, sys.argv[4:5]))
    elif sys.argv[1] == "cut": cut(sys.argv[2], sys.argv[3])
