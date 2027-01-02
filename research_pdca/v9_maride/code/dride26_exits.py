"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride24 の「conf・最大 3 回」の 1 回ずつに、簡単な降り方 5 つの出口を並べた表を書く。合計・平均・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride26_exits.py"""
import glob
import numpy as np
import pandas as pd

R = "/home/user/fx-royal-road-monitor/"
V = R + "research_pdca/v9_maride/tables/"
RULES = ("base", "be1", "tr1", "ma5", "ma60")
HEAD = ("# AI-assumed, experiment only. Scenes: first row per `row` among N in (8,12), stop_pips_C>=30. Attempts as "
        "dride24_reveal sim(q,'conf',3): attempt 1 at late_price e; after a stop, at a 5m close (minute %5==4) beyond e and "
        "short of target, enter at that close on the next 1m bar (max 3). stop = e - sg*0.5*stop_pips_C/100; life end = "
        "time_utc+10d; data before 2024-02-01. BUY Bid, SELL Ask. R = |in_price-stop_price|. Each attempt is evaluated "
        "alone under every rule (attempt list and entries come from base). base: stop/target/life_end(last close). be1: "
        "after 1R favourable, stop = in_price. tr1: after 1R favourable, stop = best price -1R, never loosened. ma5/ma60: "
        "after 1R favourable, exit at the close of the first completed clock-aligned 5m/60m bar closing on the losing side "
        "of its 20-bar SMA (bar included). Stop moves act from the next 1m bar; within a 1m bar: stop, then target, then "
        "MA close. Fills at stop/target level or bar close. mf_pips = best favourable move before the base exit (exit bar "
        "excluded on a stop; = target distance on a target; all bars on life_end). Times UTC, 1m bar open.\n")


def load():
    m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
    m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    return m1[m1.t < "2024-02-01"].sort_values("t").reset_index(drop=True)


def scenes():
    d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")])
    d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2)].copy()
    d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1)
    d["t"] = pd.to_datetime(d.late_utc)
    f8 = d[d.N.isin([8, 12])].sort_values(["row", "N"]).groupby("row").head(1)
    return f8[f8.stop_pips_C >= 30]


class Data:
    def __init__(self):
        m1 = load()
        self.m1 = m1
        self.T = m1.t.values
        self.MIN = m1.t.dt.minute.values
        self.px = {1: tuple(m1[c].values for c in ("BidHigh", "BidLow", "BidClose")),
                   -1: tuple(m1[c].values for c in ("AskHigh", "AskLow", "AskClose"))}
        # MA の出口:足の最後の 1 分の位置 -> (その足の終値, 20 本平均)
        self.ma = {}
        for sg, col in ((1, "BidClose"), (-1, "AskClose")):
            for name, rule in (("ma5", "5min"), ("ma60", "60min")):
                g = pd.DataFrame({"c": m1[col].values, "i": np.arange(len(m1))}).groupby(m1.t.dt.floor(rule).values).last()
                g["s"] = g.c.rolling(20).mean()
                self.ma[sg, name] = {int(r.i): (r.c, r.s) for r in g.itertuples()}


def attempts(D, q, K=3):
    """dride24_reveal.sim(q, "conf", 3) の写し。1 回ごとに入った位置と値段を残す。"""
    sg, e, sp = q.sg, q.late_price, .5 * q.stop_pips_C / 100
    stop = e - sg * sp
    tgt = e + sg * q.target_pips_C / 100
    i0 = np.searchsorted(D.T, np.datetime64(q.t))
    i1 = np.searchsorted(D.T, np.datetime64(pd.Timestamp(q.time_utc) + pd.Timedelta(days=10)))
    hi, lo, cl = D.px[sg]
    out = [(i0, e)]
    inpos, arm = True, False
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]
        fav = hi[i] if sg > 0 else lo[i]
        if not inpos:
            if arm:
                arm, inpos = False, True
                out.append((i, c5))
            else:
                if D.MIN[i] % 5 == 4 and i > istop:
                    c5 = cl[i]
                    far = (c5 - e) * sg
                    if far > 0 and (c5 - tgt) * sg < 0:
                        arm = True
                continue
        if (worst - stop) * sg <= 0:
            inpos, istop = False, i
            if len(out) >= K:
                break
            continue
        if (fav - tgt) * sg >= 0:
            break
    return stop, tgt, i1, out


def leave(D, sg, i, i1, ent, stop, tgt, rule):
    """-> (出口の 1 分足の位置, 値段, 理由)"""
    hi, lo, cl = D.px[sg]
    r = abs(ent - stop)
    cur, why, on, best = stop, "stop", False, ent
    ma = D.ma.get((sg, rule))
    for j in range(i, i1):
        worst = lo[j] if sg > 0 else hi[j]
        fav = hi[j] if sg > 0 else lo[j]
        if (worst - cur) * sg <= 0:
            return j, cur, why
        if (fav - tgt) * sg >= 0:
            return j, tgt, "target"
        if (fav - best) * sg > 0:
            best = fav
        on = on or (best - ent) * sg >= r - 1e-9
        if on:
            if rule == "be1" and why == "stop":
                cur, why = ent, "be"
            elif rule == "tr1":
                new = best - sg * r
                if (new - cur) * sg > 0:
                    cur, why = new, "trail"
            elif ma is not None and j in ma:
                c, s = ma[j]
                if (c - s) * sg < 0:
                    return j, c, rule
    return i1 - 1, cl[i1 - 1], "life_end"


def best_fav(D, sg, i, ent, out):
    j, price, why = out
    hi, lo, _ = D.px[sg]
    a = (hi if sg > 0 else lo)[i:j + (why == "life_end")]
    move, k = 0.0, i
    if len(a):
        v = (a - ent) * sg
        if v.max() > 0:
            move, k = float(v.max()), i + int(v.argmax())
    if why == "target" and (price - ent) * sg > move:
        move, k = (price - ent) * sg, j
    return round(move * 100, 1), pd.Timestamp(D.T[k])


def main():
    D = Data()
    s = scenes()
    assert len(s) == 61, len(s)
    rows = []
    for q in s.itertuples():
        stop, tgt, i1, tries = attempts(D, q)
        for n, (i, ent) in enumerate(tries, 1):
            x = dict(row=q.row, N=q.N, side=q.side, attempt=n, in_utc=pd.Timestamp(D.T[i]), in_price=round(float(ent), 4),
                     stop_price=round(float(stop), 4), target_price=round(float(tgt), 4),
                     R_pips=round(float(abs(ent - stop)) * 100, 2))
            res = {rule: leave(D, q.sg, i, i1, ent, stop, tgt, rule) for rule in RULES}
            for rule, (j, price, why) in res.items():
                x[f"out_utc_{rule}"] = pd.Timestamp(D.T[j])
                x[f"out_price_{rule}"] = round(float(price), 4)
                x[f"reason_{rule}"] = why
            x["mf_pips"], x["mf_utc"] = best_fav(D, q.sg, i, ent, res["base"])
            rows.append(x)
    with open(V + "dride26_exits.csv", "w", encoding="utf-8") as fh:
        fh.write(HEAD)
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("scenes", len(s), "attempts", len(rows))


if __name__ == "__main__":
    main()
