"""実験。観測専用 / READY通知不可 / 売買未使用。
v6n: tri だけ直す。CORE K28「実体の終値で線から ATR×0.3 以上抜け、次の足も同じ向きに続いた時だけ抜けたと数える」を型の線の「抜けた」にする。
抜けの足 b = 線の外で閉じ続ける間(終値が内側へ戻るまで)で、最初に 0.3×ATR14(5分足)以上外で閉じた足。次の足 b+1 の終値が入る向きに進んだら合図、b+2 の始値で入る。
損切りは bar(線の内側と抜けの足の外の遠い方)。利確1は v6m のまま。勝ち負け・出方は計算しない。
python -B v6n.py calc DIR SIZE [budget]  /  cut DIR"""
import sys, time, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6m                                                  # noqa: E402
from v6m import v6l, v6k, v6j, v6i, v6h, v6, v5, v4, np, pd  # noqa: E402

ATR_X = 0.3
LAST = {}                                                   # 絵のために、直前の候補と判定を残す
CUT = ("entry", "stop_bar_price", "tp1", "tp1_kind", "tp1_pips", "chase", "result_stops")


def confirm(c, x, end):
    """-> (抜けの足 b or None, 理由, 後の足なら足りたか)"""
    k0, sg, ln, ptf = x["k"], x["sg"], x["ln"], x["ptf"]; cl = c.d.c
    d = lambda i: sg * (cl[i] - v6h.at(ln, c.n_at(ptf, c.d.end["M5"][i - 1])))
    strong = lambda i: d(i) >= ATR_X * c.d.a[i] - 1e-9
    i = k0
    while i < end and d(i) > 0:
        if strong(i):
            if i + 1 >= end: return None, "期間の終わり", 0
            if sg * (cl[i + 1] - cl[i]) > 1e-9: return i, "", 0
            later, j = 0, i + 1
            while j + 1 < end and d(j) > 0 and not later:
                later = int(strong(j) and sg * (cl[j + 1] - cl[j]) > 1e-9); j += 1
            return None, "次の足が続かない", later
        i += 1
    return None, "0.3に届かず線の内側へ戻った", 0


def one(c, x, b):
    """抜けの足 b が決まった候補を、今までと同じ判定に通す。-> (row or None, 理由)"""
    sg, ptf, size = x["sg"], x["ptf"], x["size"]; k = b + 1
    n = c.n_at(ptf, c.d.end["M5"][k - 1])
    lo = v6i.mir(c.d, sg)[0]; L = sg * v6h.at(x["ln"], n)
    first = x["det"]["first"]
    B = v6i.v6g.swings(c, sg)[1]
    B = B[(B >= (first if ptf == "M5" else v6h.m5_of_m15(c, first))) & (B + v6i.v6g.WING <= k)]
    B = [int(j) for j in B if lo[j] < L]
    if not B: return None, "線の内側に確定した5分足の山谷がない"
    y = dict(x, src="tri", k=int(k), n=int(n), j=B[-1], L=float(sg * L))
    if v4.entry_at(c, dict(sg=sg), k) is None: return None, "次の足がない"
    g = v6i.judge(c, y)
    if g is None: return None, "判定が出ない"
    LAST.update(y=y, g=g)
    ex = v6j.extra(c, y); _, e, spread = v4.entry_at(c, dict(sg=sg), k)
    base = float(lo[b]) - spread - v6k.BAR_PAD                     # 抜けの足の外
    stop = min(sg * ex["stop_line"], base)
    row = dict(g["row"], **ex)
    row.update(cid=v6j.cid_of(y), k=int(k), k0=int(x["k"]), break_bar=int(b), ans_K28="○", K28=1,
               stop_swing=g["row"]["stop"], stop_swing_pips=g["row"]["stop_pips"], stop_bar_price=round(sg * stop, 3),
               stop_bar_pips=round(100 * (sg * e - stop), 1), bar_from=("線" if sg * ex["stop_line"] < base else "足"),
               signal_extreme=round(sg * float(lo[b]), 3), atr_pips=round(100 * float(c.d.a[k]), 2), spread_pips=round(100 * spread, 1),
               side="買い" if sg > 0 else "売り", break_utc=str(pd.Timestamp(c.d.end["M5"][b])),
               break_over_atr=round(float(sg * (c.d.c[b] - v6h.at(x["ln"], c.n_at(ptf, c.d.end["M5"][b - 1]))) / c.d.a[b]), 2))
    row["stop"], row["stop_pips"] = row["stop_bar_price"], row["stop_bar_pips"]
    t = v6m.target1(c, k, sg, y["det"], ptf, size)
    row.update(t, opp1=v6l.opp_line(c, k, sg, v6.DTF[size], t["tp1"]))
    return row, ""


def calc(folder, size, budget=25.0):
    m1, c = v6.load_all()
    a, end = v6h.period(c)
    p = Path(folder) / f"n_{size}.pkl"
    S = pickle.loads(p.read_bytes()) if p.exists() else dict(next=a, rows=[], lost=[])
    start = time.time()
    while S["next"] < end and time.time() - start < budget:
        hi = min(S["next"] + 500, end)
        for x in v6i.breaks(c, S["next"], hi, v6i.PTF[size]):
            x = dict(x, size=size)
            key = dict(size=size, sg=x["sg"], k0=x["k"], cid=v6j.cid_of(dict(x, src="tri")))
            b, why, later = confirm(c, x, end)
            row = None
            if b is not None: row, why = one(c, x, b)
            if row is None: S["lost"].append(dict(key, why=why, later=later))
            else: S["rows"].append(row)
        S["next"] = hi
    p.write_bytes(pickle.dumps(S))
    print(size, S["next"] - a, "/", end - a, "rows", len(S["rows"]), "lost", len(S["lost"]), flush=True)


def cut(folder, budget=40.0):
    """入った tri の回を、合図の足までで切ったデータから作り直して比べる(入る足より後を読んでいないか)。"""
    m1, c = v6.load_all()
    E = pd.read_csv(HERE / "tables/entries_n_new.csv", comment="#", dtype={"cid": str})
    E = E[E.source == "tri"].to_dict("records")
    p = Path(folder) / "cut.csv"
    res = pd.read_csv(p).to_dict("records") if p.exists() else []
    start = time.time()
    for q in E[len(res):]:
        part = m1[m1.t <= pd.Timestamp(q["time_utc"])].reset_index(drop=True)
        c2 = v5.C(part, part.t.iloc[-1] + pd.Timedelta("1min"))
        k = len(c2.d.end["M5"]) - 1
        while c2.d.minute(c2.d.end["M5"][k]) >= len(c2.d.t): k -= 1
        diff = "出ない"
        for x in v6i.breaks(c2, int(q["k0"]), int(q["k0"]) + 1, v6i.PTF[q["size"]]):
            x = dict(x, size=q["size"])
            if x["sg"] != q["sg"] or v6j.cid_of(dict(x, src="tri")) != q["cid"]: continue
            b, why, _ = confirm(c2, x, k + 1)
            if b != q["break_bar"] or b + 1 != k: diff = "抜けの足が違う"; continue
            row, why = one(c2, x, b)
            if row is None: diff = why; continue
            diff = " ".join(a for a in ("entry", "stop_bar_price", "tp1", "tp1_kind", "tp1_pips", "chase") if str(row[a]) != str(q[a]))
        res.append(dict(cid=q["cid"], time_utc=q["time_utc"], same=int(not diff), diff=diff))
        if diff: print(res[-1], flush=True)
        pd.DataFrame(res).to_csv(p, index=False)
        if time.time() - start > budget: break
    print("cut", sum(r["same"] for r in res), "/", len(res), "of", len(E))


if __name__ == "__main__":
    if sys.argv[1] == "calc": calc(sys.argv[2], sys.argv[3], *map(float, sys.argv[4:5]))
    elif sys.argv[1] == "cut": cut(sys.argv[2])
