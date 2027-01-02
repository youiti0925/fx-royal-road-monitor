"""実験。観測専用 / READY通知不可 / 売買未使用。
v6_three_ways: v6o の型の線の抜け(131回)ごとに、入り方3つの「入る時刻・値段・損切り・利確1」と、入る時点の○×？を表にする。
入った後の値動き・勝ち負けは読まない(計算しない)。 python -B three.py calc DIR SIZE [budget]  /  table DIR"""
import sys, time, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "v6" / "code"))
import v6o                                                   # noqa: E402
from v6o import v6, v6i, v6h, v6j, v6k, v6l, v6m, v4, np, pd  # noqa: E402

PAD = v6k.BAR_PAD                                             # 0.5 pip
ITEMS = None


def entry(c, x, k, km, low_px, src, extra):
    """k=入る時までに閉じた最後の5分足、km=入る1分足の番号、low_px=損切りの元(返した向き)。-> dict"""
    sg, ptf, size, d = x["sg"], x["ptf"], x["size"], c.d
    if km >= len(d.t): return dict(why="次の足がない")
    ask, bid = float(d.m["AskOpen"][km]), float(d.m["BidOpen"][km])
    e, spread = (ask if sg > 0 else bid), max(ask - bid, .004)
    n = c.n_at(ptf, d.end["M5"][k]); L = sg * v6h.at(x["ln"], n)
    stop = low_px - spread - PAD
    lo = v6i.mir(d, sg)[0]
    B = v6i.v6g.swings(c, sg)[1]
    first = x["det"]["first"]
    B = B[(B >= (first if ptf == "M5" else v6h.m5_of_m15(c, first))) & (B + v6i.v6g.WING <= k)]
    B = [int(j) for j in B if lo[j] < L]
    y = dict(x, src=src, k=int(k), n=int(n), nk=int(n), L=float(sg * L), j=extra.get("j", B[-1] if B else None), b0=extra.get("b0", x["k"]))
    with v6o.entry_as(km, e, spread):
        t = v6m.target1(c, k, sg, x["det"], ptf, size)
        opp = v6l.opp_line(c, k, sg, v6.DTF[size], t["tp1"])
        g = None if y["j"] is None else v6i.judge(c, y)
    risk, gain = sg * e - stop, sg * t["tp1"] - sg * e
    out = dict(why="", time_utc=str(pd.Timestamp(d.t[km]))[:19], time_jst=str(pd.Timestamp(d.t[km]) + v6.JST)[:16], km=int(km), entry=round(e, 3),
               stop=round(sg * stop, 3), stop_pips=round(100 * risk, 1), tp1=t["tp1"], tp1_kind=t["tp1_kind"], tp1_name=t["tp1_name"], tp1_pips=round(100 * gain, 1),
               rr=round(gain / risk, 2) if risk > 0 else None, spread_pips=round(100 * spread, 1), line=round(float(sg * L), 3), line_dist_pips=round(100 * (sg * e - L), 1))
    ans = {} if g is None else {a: v for a, v in g["row"].items() if str(a).startswith("ans_")}
    out["ans_why"] = "" if ans else ("線の内側に確定した5分足の山谷がなく、判定を作れない" if y["j"] is None else "判定が出ない")
    chase = bool(abs(sg * e - L) <= .05 + 1e-9); k56 = bool(risk > 0 and gain / risk >= 2.0 - 1e-9)
    mk = lambda q: "○" if q else "×"
    if ans: ans.update(ans_K22=mk(not opp), ans_K56=mk(k56), ans_K57="○", ans_K28="？" if extra.get("first") else "○")
    out.update({f"stopcond_{a}": (ans.get(f"ans_{a}", "？")) for a in ("K03", "K05", "K06")}, stopcond_5pips=mk(chase), stopcond_K56=mk(k56))
    out.update(ans)
    return out


def one_break(c, x, end, endm):
    sg, d = x["sg"], c.d; k0 = int(x["k"]); lo = v6i.mir(d, sg)[0]; E5 = d.end["M5"]
    r = dict(size=x["size"], sg=sg, k0=k0, line_a=int(x["ln"][0]), other_a=int((x["det"]["D"] if sg > 0 else x["det"]["U"])[0]), pattern=x["name"],
             break_time_jst=str(pd.Timestamp(E5[k0]) + v6.JST)[:16], break_time_utc=str(pd.Timestamp(E5[k0]))[:19])
    r["e1"] = entry(c, x, k0, d.minute(E5[k0]), float(lo[k0]), "tri", dict(first=True)) if d.minute(E5[k0]) < endm else dict(why="期間の終わり")
    b, why, last = v6o.confirm(c, x, end)
    r["confirm_bar"] = None if b is None else int(b)
    if b is None:
        r["e2"] = dict(why="K28 の確認なし: " + why); r["e3"] = dict(why="K28 の確認なし: " + why)
        return r, last
    km2 = d.minute(E5[b + 1])
    r["e2"] = entry(c, x, b + 1, km2, float(lo[b]), "tri", {}) if km2 < endm else dict(why="期間の終わり")
    f = v6o.follow(c, x, b, endm)
    r["touched"] = f.get("touch") is not None or not f["why"]
    if f["why"]: r["e3"] = dict(why=f["why"])
    else:
        km = f["trig"] + 1; k = int(np.searchsorted(E5, d.t[km], "right")) - 1
        low = float(v6o.m1_mir(c, sg)[1][f["low"]]); jl = min(int(np.searchsorted(E5, d.t[f["low"]], "right")), k)
        r["e3"] = entry(c, x, k, km, low, "retouch", dict(j=jl, b0=int(b)))
    return r, f["last"]


def calc(folder, size, budget=15.0):
    m1, c = v6.load_all()
    a, end = v6h.period(c); endm = c.d.minute(c.d.end["M5"][end - 1])
    p = Path(folder) / f"t_{size}.pkl"
    S = pickle.loads(p.read_bytes()) if p.exists() else dict(next=a, recs=[], busy={})
    start = time.time()
    while S["next"] < end and time.time() - start < budget:
        hi = min(S["next"] + 100, end)
        for x in v6i.breaks(c, S["next"], hi, v6i.PTF[size]):
            x = dict(x, size=size); key = (x["sg"], x["ln"][0])
            if x["k"] <= S["busy"].get(key, -1): continue    # v6o と同じ数え方
            r, last = one_break(c, x, end, endm)
            S["busy"][key] = last; S["recs"].append(r)
        S["next"] = hi
    p.write_bytes(pickle.dumps(S))
    print(size, S["next"] - a, "/", end - a, "recs", len(S["recs"]), flush=True)


def table(folder):
    sys.path.insert(0, str(HERE.parent / "v6" / "code"))
    import tally_c
    recs = [r for s in ("BIG", "SMALL") for r in pickle.loads((Path(folder) / f"t_{s}.pkl").read_bytes())["recs"]]
    recs.sort(key=lambda r: (r["k0"], r["size"], -r["sg"]))
    items = sorted({a for r in recs for w in ("e1", "e2", "e3") for a in r[w] if a.startswith("ans_K")})
    cols = ["why", "time_utc", "time_jst", "entry", "stop", "stop_pips", "tp1", "tp1_kind", "tp1_name", "tp1_pips", "rr", "spread_pips", "line", "line_dist_pips",
            "stopcond_5pips", "stopcond_K03", "stopcond_K05", "stopcond_K06", "stopcond_K56", "ans_why"] + items
    out = []
    for i, r in enumerate(recs):
        q = dict(id=f"B{i + 1:03d}", size=r["size"], side="買い" if r["sg"] > 0 else "売り", sg=r["sg"], pattern=r["pattern"], break_time_utc=r["break_time_utc"],
                 break_time_jst=r["break_time_jst"], k0=r["k0"], line_a=r["line_a"], other_a=r["other_a"])
        for w in ("e1", "e2", "e3"):
            has = not r[w]["why"]
            for a in cols:
                v = r[w].get(a)
                if has and a.startswith("ans_K") and v is None: v = "？"
                q[f"{w}_{a}"] = v
        out.append(q)
    tally_c.tally.save(HERE / "tables/breaks.csv", out)
    D = pd.DataFrame(out)
    print(len(D), D["size"].value_counts().to_dict(), "items", len(items))
    print("確認", sum(r["confirm_bar"] is not None for r in recs), "戻り", sum(bool(r.get("touched")) for r in recs),
          "入る", {w: int((D[f"{w}_why"] == "").sum()) for w in ("e1", "e2", "e3")})
    for w in ("e1", "e2", "e3"):
        h = D[D[f"{w}_why"] == ""]
        print(w, "判定なし", int((h[f"{w}_ans_why"] != "").sum()), "損切り<=0", int((h[f"{w}_stop_pips"] <= 0).sum()), "利確<=0", int((h[f"{w}_tp1_pips"] <= 0).sum()))
    # v6o の表と同じか(入り方3)
    O = pd.read_csv(HERE.parent / "v6/tables/all_moments_o.csv", comment="#")
    key = lambda a, b, c_, d_, f: set(zip(a, b, c_.round(3), d_.round(3), f.round(3)))
    h = D[D.e3_why == ""]
    x = key(h["size"], h.e3_time_utc, h.e3_entry.astype(float), h.e3_stop.astype(float), h.e3_tp1.astype(float))
    y = key(O["size"], O.time_utc, O.entry, O.stop, O.tp1)
    print("v6o の返し", len(y), "一致", len(x & y), "この表だけ", len(x - y), "v6o だけ", len(y - x))


if __name__ == "__main__":
    if sys.argv[1] == "calc": calc(sys.argv[2], sys.argv[3], *map(float, sys.argv[4:5]))
    elif sys.argv[1] == "table": table(sys.argv[2])
