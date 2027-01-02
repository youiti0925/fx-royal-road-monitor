"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。決まりは AI の仮定(所有者の資料にない)。
第 25 回:第 23 回の 39 回に「勢いがなければ一度降りて、戻ったら入り直す」を当てた区間の表。勝ち負け・pips は計算しない。
  python -B r25_legs.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r18_follow2y as r18                                                   # noqa: E402
from signals import TABLES, NOTE, indicators, np, pd                         # noqa: E402

H = pd.Timedelta(hours=1)
M = pd.Timedelta(minutes=1)
HEAD = ("# " + NOTE + " | mid=21-bar mean of closed 60-min Bid closes; rules use closed 60-min Bid bars starting at/after the leg start; buy shown, sell mirrored. "
        "life ends at first 1-min bar hitting s4 (buy Bid low / sell Ask high) or target_b (buy Bid high / sell Ask low), stop first, else entry+10 days. "
        "A: out when close<mid and <leg in price; back in when a later close>mid. B: as A, and close<lowest of previous 3 closes. "
        "C: out at the first bar ending >=4h after leg start whose close<leg in price (checked at every such bar); back in when a later close>ORIGINAL entry. "
        "in_price later legs: buy Ask close / sell Bid close. out_price rule/time: buy Bid close / sell Ask close. "
        "out_utc: rule=bar close; stop/target=start of the 1-min bar; time=end of last 1-min bar.")


def data():
    m1 = r18.read_long()                                                       # 2024-02-01 以降は読んだ直後に捨てる
    g = m1.groupby(m1.t.dt.floor("60min"), sort=True)
    b = pd.DataFrame(dict(o=g.bo.first(), h=g.bh.max(), l=g.bl.min(), c=g.bc.last())).rename_axis("t").reset_index()
    b["ac"] = g.ac.last().values
    b["mid"] = indicators(b)["sma"]
    return m1, b


def trades():
    z = pd.read_csv(TABLES / "r23_path.csv", comment="#")
    assert len(z) == 39
    z["t"] = pd.to_datetime(z.entry_utc)
    return z


def life(m1, q):
    """最初の損切り・利確、なければ 10 日。(時刻, 理由, 値段)"""
    sg = 1 if q.side == "buy" else -1
    T = m1.t.values
    i = int(np.searchsorted(T, np.datetime64(q.t)))
    end = int(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(days=10))))
    st = sg * ((m1.bl if sg > 0 else m1.ah).values[i:end] - q.s4) <= 0
    tg = sg * ((m1.bh if sg > 0 else m1.al).values[i:end] - q.target_b) >= 0
    hit = np.flatnonzero(st | tg)
    if len(hit):
        x = int(hit[0])
        why, price = ("stop", q.s4) if st[x] else ("target", q.target_b)
        return pd.Timestamp(T[i + x]), why, float(price)
    last = end - 1
    return pd.Timestamp(T[last]) + M, "time", float((m1.bc if sg > 0 else m1.ac).values[last])


def legs(b, q, rule, end):
    sg = 1 if q.side == "buy" else -1
    when, why, price = end
    c, mid, ac = b.c.values, b["mid"].values, b.ac.values
    closes = (b.t + H).values
    n = int(np.searchsorted(b.t.values, np.datetime64(q.t)))
    out, start, in_price = [], q.t, float(q.entry)
    while True:
        got = None
        while n < len(b) and closes[n] <= np.datetime64(when):
            below = sg * (c[n] - in_price) < 0
            if rule == "C":
                hit = closes[n] - np.datetime64(start) >= np.timedelta64(4, "h") and below
            else:
                hit = below and sg * (c[n] - mid[n]) < 0
                if rule == "B":
                    prev = c[n - 3:n]
                    hit = hit and sg * (c[n] - (prev.min() if sg > 0 else prev.max())) < 0
            if hit:
                got = n
                break
            n += 1
        if got is None:
            out.append((start, in_price, when, price, why))
            return out
        out.append((start, in_price, pd.Timestamp(closes[got]), float(c[got] if sg > 0 else ac[got]), "rule"))
        n = got + 1
        level = float(q.entry) if rule == "C" else None
        while n < len(b) and closes[n] <= np.datetime64(when):
            if sg * (c[n] - (level if rule == "C" else mid[n])) > 0:
                break
            n += 1
        if not (n < len(b) and closes[n] <= np.datetime64(when)):
            return out
        start, in_price = pd.Timestamp(closes[n]), float(ac[n] if sg > 0 else c[n])
        n += 1


def main():
    m1, b = data()
    rows = []
    for q in trades().itertuples():
        end = life(m1, q)
        for rule in "ABC":
            for no, (tin, pin, tout, pout, why) in enumerate(legs(b, q, rule, end), 1):
                rows.append(dict(picture=q.picture, rule=rule, leg_no=no, side=q.side, in_utc=tin, in_price=pin, out_utc=tout,
                                 out_price=pout, out_reason=why, life_end_utc=end[0], life_end_reason=end[1]))
    z = pd.DataFrame(rows)
    with open(TABLES / "r25_legs.csv", "w", encoding="utf-8") as f:
        f.write(HEAD + "\n")
        z.to_csv(f, index=False, float_format="%.6f")
    for rule, g in z.groupby("rule"):
        n = g.groupby("picture").size()
        print(rule, "legs", len(g), "trades", len(n), "multi", int((n > 1).sum()), "max", int(n.max()))
    print("life end", z.drop_duplicates("picture").life_end_reason.value_counts().to_dict(), "data last", m1.t.max())


if __name__ == "__main__":
    main()
