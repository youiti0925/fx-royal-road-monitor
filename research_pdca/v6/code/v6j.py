"""実験。観測専用 / READY通知不可 / 売買未使用。
v6j: tri / retouch の損切りを2通り並べる(今までの山谷の外 = stop_swing、抜けた斜め線の内側へ戻ったら = stop_line)。記録の列 thin・leg_before を足す。
勝ち負け・出方は計算しない。v6i の判定は変えない。
python -B v6j.py calc DIR  /  cut CSV OUT"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v6i                                                  # noqa: E402
from v6i import v6, v6h, v5, np, pd, at                     # noqa: E402

v4 = v6h.v4
LINE_ATR, THIN, LEG_BARS, DAYS = .25, .5, 48, 5


def m5_start(c, ptf, i):
    """型の足 i の最初の5分足の番号。"""
    return int(i) if ptf == "M5" else v6h.m5_of_m15(c, int(i))


def days(c):
    def f():
        t = pd.DatetimeIndex(c.d.end["M5"]) - pd.Timedelta("5min")
        day = t.normalize(); n = pd.Series(day).value_counts()
        return day.values, (t.hour * 60 + t.minute).values, np.sort(n[n >= 100].index.values)     # 5分足100本以上の日を1営業日
    return c.m(("days_j",), f)


def extra(c, x):
    k, sg, ln, det, ptf = x["k"], x["sg"], x["ln"], x["det"], x["ptf"]
    got = v4.entry_at(c, dict(sg=sg), k)
    if got is None: return None
    _, e, spread = got
    L = float(at(ln, c.n_at(ptf, c.d.end["M5"][k])))                  # 入る足(次の5分足)の時の線の値段
    buf = max(spread + .01, LINE_ATR * float(c.d.a[k]))
    stop = L - sg * buf
    # thin
    day, tod, full = days(c)
    a = m5_start(c, ptf, det["first"]); rng = c.d.h - c.d.l
    prev = full[full < day[a]][-DAYS:]
    ref = rng[:a][np.isin(day[:a], prev) & np.isin(tod[:a], np.unique(tod[a:k + 1]))]
    med, base = float(np.median(rng[a:k + 1])), float(np.median(ref)) if len(ref) else np.nan
    # leg_before
    first = m5_start(c, ptf, min(det["U"][0], det["D"][0]))
    width = max(float(at(det["U"], det["first"]) - at(det["D"], det["first"])), 0)
    leg = sg * float(c.d.c[first - 1] - c.d.c[first - 1 - LEG_BARS]) if first > LEG_BARS else np.nan
    return dict(line_entry=round(L, 3), stop_line=round(stop, 3), stop_line_pips=round(100 * sg * (e - stop), 1), buf_pips=round(100 * buf, 1),
                entry_inside=int(sg * (e - L) < 0), entry_e=round(e, 3), thin="○" if base == base and med < THIN * base else "×",
                thin_ratio=None if not base > 0 else round(med / base, 2), leg_before=None if width <= 0 or leg != leg else round(leg / width, 2))


def cid_of(x):
    return f"{x['src']}{'' if x['size'] == 'BIG' else 's'}{x['ln'][0]}{'U' if x['sg'] > 0 else 'D'}"


def calc(folder):
    m1, c = v6.load_all()
    a, b = v6h.period(c)
    rows = []
    for size in ("BIG", "SMALL"):
        for x in v6i.candidates(c, a, b, size)[0]:
            q = extra(c, x)
            if q: rows.append(dict(cid=cid_of(x), k=x["k"], source=x["src"], size=size, sg=x["sg"], **q))
        print(size, len(rows), flush=True)
    pd.DataFrame(rows).to_csv(Path(folder) / "extra.csv", index=False)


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
            if x["sg"] == q["sg"] and cid_of(x) == q["cid"]:
                g = v6i.judge(c2, x); hit.append(dict(g["row"], stop_swing=g["row"]["stop"], **extra(c2, x)))
        diff = "出ない" if not hit else " ".join(a_ for a_ in ("entry", "stop_swing", "target", "stop_line", "stop_line_pips", "thin", "leg_before")
                                              if str(hit[0].get(a_)) != str(q.get(a_)) and not (pd.isna(q.get(a_)) and hit[0].get(a_) is None))
        res.append(dict(name=q["name"], time_utc=q["time_utc"], same=int(not diff), diff=diff))
        if diff: print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)
    print("cut", sum(r["same"] for r in res), "/", len(res))


if __name__ == "__main__":
    if sys.argv[1] == "calc": calc(sys.argv[2])
    elif sys.argv[1] == "cut": cut(sys.argv[2], sys.argv[3])
