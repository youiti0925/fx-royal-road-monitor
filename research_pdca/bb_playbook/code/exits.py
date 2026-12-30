"""実験。観測専用 / READY通知不可 / 売買未使用。
出方の決まり(B32-B35)。1 回ずつ返すだけで、合計・勝ち数・平均は作らない。
C=センターライン、W=反対側の 2σ。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from signals import DATA, WARM, END, PIP, np, pd   # noqa: E402

EXTRA = 0.5                    # 追加の費用(pips)
WIDEN = 1.5                    # P08 の急拡大(B34)
GAP = np.timedelta64(60, "m")
MIN1 = np.timedelta64(1, "m")


def load_m1():
    cols = dict(BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc", AskOpen="ao", AskHigh="ah", AskLow="al", AskClose="ac")
    parts = []
    for y in (2022, 2023):
        d = pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz")
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= WARM) & (d.t < END)])
    d = pd.concat(parts).sort_values("t").reset_index(drop=True).rename(columns=cols)
    return {n: d[n].values for n in ["t", *cols.values()]}


def simulate(m1, m5, side, tactic, k, entry_utc, entry, stop, variant):
    """m1: 1分足の配列の dict。m5: 5分足の t, sma, u2, l2, sd。k: 合図の足の番号。
    返す値:出た時刻・値段・理由・その時の利確の線・pips(費用を足す/足さない)。"""
    sg = 1 if side == "buy" else -1
    line = m5["sma"] if variant == "C" else m5["u2" if sg > 0 else "l2"]
    p = "b" if sg > 0 else "a"                                   # 買いはビッドで閉じる、売りはアスク
    o, c = m1[p + "o"], m1[p + "c"]
    worst, best = (m1["bl"], m1["bh"]) if sg > 0 else (m1["ah"], m1["al"])
    t = m1["t"]
    first = int(np.searchsorted(t, np.datetime64(entry_utc)))
    for i in range(first, len(t)):
        j = int(np.searchsorted(m5["t"], t[i], side="right")) - 1
        target = line[j - 1]                                     # 1 つ前に閉じた 5 分足の値

        def done(price, reason, when=t[i]):
            pips = sg * (price - entry) / PIP
            return dict(variant=variant, exit_utc=pd.Timestamp(when), exit=float(price), reason=reason, line=float(target),
                        pips=pips - EXTRA, pips_no_extra=pips)

        if sg * (o[i] - stop) <= 0:
            return done(o[i], "stop_gap")
        if tactic == "T1" and j - 1 >= k + 1 and t[i - 1] < m5["t"][j] and m5["sd"][j - 1] > WIDEN * m5["sd"][k]:
            return done(o[i], "expansion")
        if sg * (o[i] - target) >= 0:
            return done(o[i], "target_at_entry" if i == first else "target_open")
        if sg * (worst[i] - stop) <= 0:
            return done(stop, "stop")
        if sg * (best[i] - target) >= 0:
            return done(target, "target")
        if i + 1 == len(t):
            return done(c[i], "data_end", t[i] + MIN1)
        if t[i + 1] - t[i] >= GAP:
            return done(c[i], "before_gap", t[i] + MIN1)
    raise ValueError("入る時刻より後の足がない")
