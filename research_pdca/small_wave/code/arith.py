"""成績の計算(小さい波・大きい波で同じ物を使う。big_wave/code/arith.py は写し。test_arith.py が同じかを確かめる)。
ファイルも値段も読まない。渡された配列だけで計算する。本物の値段で呼ぶのは report.py だけで、門を通ってから。

1回の損益 r は「判断の時に決めた損切り幅」を1とした数(費用込み)。
■ 損益がゼロになる勝率: 負けた回の平均の損 L と勝った回の平均の得 W から L÷(L+W)。
  こう決めると「勝率 > ゼロになる勝率」と「損益の合計 > 0」がいつも同じ意味になる。1回ごとの比の平均は使わない。"""
import hashlib
import math
from pathlib import Path

import numpy as np
import pandas as pd

PIP = 0.01                                          # ドル円の 1pips(円)

# 既定の値。小さい波は ASSUMPTIONS.csv の B の行が同じ値か report.py が確かめる
DEFAULTS = dict(z=1.96, boot=20000, trim=0.05, fake_lo=1.0, fake_hi=3.0, fake_bars=96, brk=0.3, away=0.3, touch=0.3, back=0.3, step=15, days=30)
MIN = np.timedelta64(1, "m")
CHUNKS = (512, 4096, 32768, 262144, 1 << 40)


# ---------------------------------------------------------------- 1回の結果
def _ny_day(t):
    """ニューヨーク17時で変わる日の番号(夏時間は 3月第2日曜〜11月第1日曜とみなす)。"""
    d = np.datetime64(t, "m")
    y = d.astype("datetime64[Y]")
    mar, nov = y.astype("datetime64[M]") + 2, y.astype("datetime64[M]") + 10
    sunday = lambda m, n: (np.busday_offset(m.astype("datetime64[D]"), n, roll="forward", weekmask="Sun"))
    summer = sunday(mar, 1) <= d.astype("datetime64[D]") < sunday(nov, 0)
    return (d + np.timedelta64(3 if summer else 2, "h")).astype("datetime64[D]")


def settle(q, sign, decided, entry, stop, goal, extra=0.0, count_nights=True):  # K52 値段は判断の時の物だけ
    """1回の入り。q は1分足 dict(t, bo,bh,bl,bc, ao,ah,al,ac)。sign は 買い+1 / 売り-1。entry は判断の足の終値(bid)。
    ・入る値段: 判断の時より後の最初の1分足の始値(買いは売値 ask、売りは買値 bid)。週末をまたいだら、飛んだ後の値段で入る。
    ・その始値がもう損切りか利確の先なら、入らない(none)。
    ・出る: 買いは bid、売りは ask。始値が損切りの先なら始値で負け。始値が利確の先なら利確の値段で勝ち。
      1分足の中で両方に届いたら負け。
    ・期間の終わりまで届かなければ、最後の値段で閉じたとして数える(open。数は別に出す)。
    ・勝ち負けは、どちらに届いたかではなく、費用込みの損益の正負で決める。"""
    out = dict(hit="none", win=None, r=math.nan, r_gross=math.nan, t_in=None, t_out=None, wait_min=math.nan, nights=0, fill=math.nan, spread=math.nan)
    decided = np.datetime64(decided)
    i = int(np.searchsorted(q["t"], decided, side="left"))
    n = len(q["t"])
    if i >= n:
        return out
    long = sign > 0
    o, h, l, c = (q[k] for k in (("bo", "bh", "bl", "bc") if long else ("ao", "ah", "al", "ac")))
    out["wait_min"] = float((q["t"][i] - decided) / MIN)
    fill = float(q["ao"][i] if long else q["bo"][i])
    out["spread"] = float(q["ao"][i] - q["bo"][i])
    if sign * (o[i] - stop) <= 0 or sign * (goal - fill) <= 0:
        return out
    risk = abs(entry - stop)
    at, hit = n - 1, "open"
    a = i
    for size in CHUNKS:
        b = min(n, a + size)
        bad = l[a:b] <= stop if long else h[a:b] >= stop
        good = h[a:b] >= goal if long else l[a:b] <= goal
        any_ = bad | good
        if any_.any():
            k = int(np.argmax(any_))
            at = a + k
            if sign * (o[at] - goal) >= 0:
                hit = "goal"
            else:
                hit = "stop" if bad[k] else "goal"
            break
        a = b
        if a >= n:
            break
    if hit == "stop":
        price = min(o[at], stop) if long else max(o[at], stop)
    else:
        price = goal if hit == "goal" else c[at]
    gross = float(sign * (price - fill) / risk)
    net = gross - extra / risk
    out.update(hit=hit, r=net, r_gross=gross, win=net > 0, t_in=q["t"][i], t_out=q["t"][at], fill=fill,
               nights=int((_ny_day(q["t"][at]) - _ny_day(q["t"][i])) / np.timedelta64(1, "D")) if count_nights else 0)
    return out


def one_at_a_time(t_in, t_out, hit):
    """持っている間は次を入らない数え方(時刻順)。出た1分足と同じ1分の始値では、まだ持っている。入らなかった回(none)は数えず、場所も取らない。"""
    keep, busy = [], None
    for a, b, k in zip(t_in, t_out, hit):
        ok = k != "none" and (busy is None or a > busy)
        keep.append(bool(ok))
        if ok:
            busy = b
    return np.array(keep, bool)


# ---------------------------------------------------------------- まとめ
def wave_ids(rows):
    """同じ波のかたまりの番号。同じ向きで、波の始まりか端の値段が同じ入りをつなぐ(足の組が違っても)。rows は sign, wave_start, wave_end を持つ dict の列。"""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x
    for r in rows:
        a, b = (r["sign"], "start", round(r["wave_start"], 5)), (r["sign"], "end", round(r["wave_end"], 5))
        parent[find(a)] = find(b)
    seen = {}
    return np.array([seen.setdefault(find((r["sign"], "end", round(r["wave_end"], 5))), len(seen)) for r in rows], int)


def breakeven(r):
    """この勝ちの平均と負けの平均で、損益の合計がゼロになる勝率。勝ちか負けが1回も無ければ None(計算できない)。"""
    r = np.asarray(r, float)
    win, lose = r[r > 0], -r[r <= 0]
    if not len(win) or not len(lose):
        return None
    return float(lose.mean() / (lose.mean() + win.mean()))


def _sums(x, group):
    g = np.unique(np.asarray(group), return_inverse=True)[1]
    return np.bincount(g, weights=x), np.bincount(g).astype(float)


def wilson_waves(win, group, z=DEFAULTS["z"]):
    """勝率の幅。同じ波の入りは一緒に勝ち負けするので、波ごとのばらつきから「本当の回数」を出してウィルソンの幅に使う。戻り値: (下, 上, 本当の回数)。"""
    win = np.asarray(win, float)
    s, m = _sums(win, group)
    n, G = m.sum(), len(m)
    if G < 2:
        return 0.0, 1.0, float(min(n, 1))
    p = win.mean()
    if p in (0.0, 1.0):
        eff = float(G)
    else:
        var = G / (G - 1) * ((s - p * m) ** 2).sum() / n ** 2
        eff = min(n, p * (1 - p) / var) if var > 0 else n
    mid = (p + z * z / (2 * eff)) / (1 + z * z / eff)
    half = z * math.sqrt(p * (1 - p) / eff + z * z / (4 * eff * eff)) / (1 + z * z / eff)
    return max(0.0, mid - half), min(1.0, mid + half), eff


def mean_waves(x, group, rng, tail=0.025, boot=DEFAULTS["boot"], floor=0.25):
    """平均の幅と「平均は0以下」の確率。波をまるごと引き直す(引き直しごとに、ずれ÷誤差を計算する方法)。
    引き直しで負け(勝ち)が1つも出ないと誤差が0に近づき、ずれ÷誤差が無限になる。誤差は元の floor 倍より小さくしない
    (0.25 は作り物で、間違って「プラス」と言う割合が線を超えない事を見て決めた。0.5 以上は超える)。
    戻り値: dict(mean, lo, hi, p)。tail は片側。波が2つより少ないか、ばらつきが無ければ幅は無限大で p=1。"""
    x = np.asarray(x, float)
    s, m = _sums(x, group)
    G, mean = len(m), float(x.mean()) if len(x) else math.nan
    none = dict(mean=mean, lo=-math.inf, hi=math.inf, p=1.0)
    if G < 2:
        return none
    f = math.sqrt(G / (G - 1))
    se = f * math.sqrt(((s - mean * m) ** 2).sum()) / m.sum()
    if not se > 1e-12:
        return none
    t = np.empty(boot)
    for a in range(0, boot, 2000):
        k = rng.integers(G, size=(min(2000, boot - a), G))
        S, M = s[k], m[k]
        mu = S.sum(1) / M.sum(1)
        e = f * np.sqrt(((S - mu[:, None] * M) ** 2).sum(1)) / M.sum(1)
        t[a:a + len(k)] = (mu - mean) / np.maximum(e, floor * se)
    hi_t, lo_t = (float(np.quantile(t, q, method=k)) for q, k in ((1 - tail, "higher"), (tail, "lower")))
    return dict(mean=mean, lo=mean - hi_t * se, hi=mean - lo_t * se, p=float((1 + (t >= mean / se).sum()) / (boot + 1)))


def mean_safe(x, waves, weeks, rng, tail=0.025, boot=DEFAULTS["boot"]):
    """波で引き直した幅と、暦の週で引き直した幅の、広い方(下は低い方、上は高い方、p は大きい方)。"""
    a, b = mean_waves(x, waves, rng, tail, boot), mean_waves(x, weeks, rng, tail, boot)
    return dict(mean=a["mean"], lo=min(a["lo"], b["lo"]), hi=max(a["hi"], b["hi"]), p=max(a["p"], b["p"]))


def week_of(times):
    """月曜始まりの週の番号。"""
    d = np.asarray(times, "datetime64[D]").astype(int)
    return (d + 3) // 7


def summary(r, hit, waves, weeks, rng, tail=0.025, boot=DEFAULTS["boot"], trim=DEFAULTS["trim"]):
    """入った回だけの表1行ぶん。r は費用込みの損益÷損切り幅。"""
    r = np.asarray(r, float)
    n = len(r)
    if not n:
        return dict(n=0, waves=0)
    order = np.sort(r)
    k = int(math.floor(trim * n))
    lo, hi, eff = wilson_waves(r > 0, waves)
    m = mean_safe(r, waves, weeks, rng, tail, boot)
    without = lambda j: float(order[:-j].mean()) if n > j else math.nan
    return dict(n=n, waves=len(set(waves)), eff=eff, wins=int((r > 0).sum()), losses=int((r <= 0).sum()), open=int((np.asarray(hit) == "open").sum()),
                win_rate=float((r > 0).mean()), win_lo=lo, win_hi=hi, breakeven=breakeven(r),
                avg_win=float(r[r > 0].mean()) if (r > 0).any() else math.nan, avg_loss=float(-r[r <= 0].mean()) if (r <= 0).any() else math.nan,
                total=float(r.sum()), mean=m["mean"], lo=m["lo"], hi=m["hi"], p=m["p"], median=float(np.median(r)),
                trimmed=float(order[k:n - k].mean()), without1=without(1), without5=without(5))


def swap_breakeven_pips(r, nights, risk_pips):
    """持ち越しの金利は成績に入れていない。1晩あたり何pips払うと損益の合計がゼロになるか(合計がマイナスか、泊まりが無ければ None)。"""
    r, nights, risk = (np.asarray(v, float) for v in (r, nights, risk_pips))
    per = (nights / risk).sum()
    return float(r.sum() / per) if per > 0 and r.sum() > 0 else None


def holm(p):
    """何個も同時に見る補正(ホルム)。補正した p。"""
    p = np.asarray(p, float)
    order = np.argsort(p, kind="stable")
    out, worst = np.empty(len(p)), 0.0
    for rank, i in enumerate(order):
        worst = max(worst, min(1.0, (len(p) - rank) * p[i]))
        out[i] = worst
    return out


# ---------------------------------------------------------------- 比べる相手
class Random:
    """偶然の入り。波のかたまりをまるごと、本物の後 days 日の中の別の時へ動かす(かたまりの中の時間の間・向き・損切り幅・利確幅は本物と同じ)。
    でたらめな値動きで平均が0になるように、先を知る所を2つ無くした(noise_test.py で見つけた):
    ・前へは動かさない。向きは本物の時までの値動きで決まるので、前へ動かすと「これから上がると知って買う」事になる。
    ・「入れてよい足」を先に全部集めて選ばない。くじで時を決め、そこから最初の入れてよい足で入る。集めてから選ぶと、
      向きがすぐ変わった時(=負けた時)ほど直前の足が選ばれ、偶然の側が損をする。
    allowed は {+1: 入れてよい1分足, -1: ...}(その足の始まりまでに分かる事だけ)。最初の入りと同じ「分」の足だけ(5分足・15分足の区切りを合わせるため)。
    2つ目からの入りは、本物と同じだけ後の足。その時に入れてよい足でなければ、入らない。"""

    def __init__(self, q, rows, waves, allowed, step=DEFAULTS["step"], days=DEFAULTS["days"]):
        self.q, self.rows, self.allowed = q, rows, allowed
        t = q["t"]
        minute = (t.astype("datetime64[m]").astype(np.int64)) % step
        pos = np.array([int(np.searchsorted(t, np.datetime64(r["time"]))) for r in rows], int)
        self.jobs = []
        for w in np.unique(waves):
            ids = np.nonzero(waves == w)[0]
            ids = ids[np.argsort(pos[ids], kind="stable")]
            first = pos[ids[0]]
            start = pos[ids].max() + 1
            if start >= len(t):
                continue
            x = np.arange(start, int(np.searchsorted(t, t[first] + np.timedelta64(int(2 * days), "D"))))
            x = x[minute[x] == minute[first]]
            until = int(np.searchsorted(x, np.searchsorted(t, t[first] + np.timedelta64(int(days), "D"))))
            free = np.nonzero(allowed[rows[ids[0]]["sign"]][x])[0]
            if not until or not len(free):
                continue
            k = np.searchsorted(free, np.arange(until))                 # くじの足から最初の「入れてよい足」
            self.jobs.append((ids, pos[ids] - first, np.where(k < len(free), x[free[np.minimum(k, len(free) - 1)]], -1)))

    def draw(self, rng):
        """入りの列(本物と同じ順)。場所が無かった回は None。"""
        out = [None] * len(self.rows)
        for ids, off, places in self.jobs:
            a = int(places[rng.integers(len(places))])
            if a < 0:
                continue
            for i, d in zip(ids, off):
                r, k = self.rows[i], a + int(d)
                if k >= len(self.q["t"]) or not self.allowed[r["sign"]][k]:
                    continue
                price = float(self.q["bc"][k - 1])
                out[i] = dict(r, time=self.q["t"][k], entry=price, stop=price - (r["entry"] - r["stop"]), goal=price + (r["goal"] - r["entry"]), level=price - (r["entry"] - r.get("level", r["entry"])))
        return out


def fake_line_bar(rng, x, sign, level, i, way, p=DEFAULTS):
    """にせの線で入る足の番号。無ければ None。
    足 i の終わりに線を引き、それより後の足だけで探す。その時までに分かっている事だけで入る。
    線は本物の線から ATR×(fake_lo〜fake_hi) 上か下。引くのは1回だけ(抜けない線を捨てて引き直すと、先を知って選ぶ事になる)。
    way="抜け": 線の向こう側から終値で ATR×brk 抜けた最初の足 → 次の足も続いたら、その終わり。
    way="戻り": さらに、線から離れて、線の近くへ戻り、入る向きの色で反発した足の終わり。決まりは本物と同じ数字。
    x は dict(o,h,l,c,atr)(元の向き)。"""
    line = sign * level + rng.choice((-1, 1)) * rng.uniform(p["fake_lo"], p["fake_hi"]) * x["atr"][i]
    a, b = i + 1, min(len(x["c"]), i + 1 + int(p["fake_bars"]))
    if a >= b:
        return None
    s = slice(i, b)
    o, c, atr = sign * x["o"][s], sign * x["c"][s], x["atr"][s]
    h, l = (x["h"][s], x["l"][s]) if sign > 0 else (-x["l"][s], -x["h"][s])
    over = c > line + p["brk"] * atr
    cross = np.nonzero(over[1:] & ~over[:-1])[0] + 1
    if not len(cross):
        return None
    t = int(cross[0])
    if way == "抜け":
        n = t + 1
        return i + n if n < len(c) and c[n] > c[t] and c[n] > o[n] else None
    left = near = False
    for u in range(t + 1, len(c)):
        if c[u] < line - p["back"] * atr[u]:
            return None
        if l[u] > line + p["away"] * atr[u]:
            left = True
        elif left and l[u] <= line + p["touch"] * atr[u]:
            near = True
        if near and c[u] > line and c[u] > o[u] and c[u] > c[u - 1]:
            return i + u
    return None


def fake_trade(rng, x, r, i, p=DEFAULTS):
    """にせの線の入り1件(向き・損切り幅・利確幅は本物と同じ)。x は入る足の dict(o,h,l,c,atr,end)。"""
    k = fake_line_bar(rng, x, r["sign"], r["level"], i, r["way"], p)
    if k is None:
        return None
    price = float(x["c"][k])
    return dict(r, time=x["end"][k], entry=price, stop=price - (r["entry"] - r["stop"]), goal=price + (r["goal"] - r["entry"]))


def gap_values(real, total, filled):
    """本物の平均 −(相手の損益の合計 ÷ 相手が入った数)を、1回ずつの値に分けた物(平均がちょうどその差になる)と、相手の平均。
    total・filled は、入りごとの、相手の損益の合計と入った数。入りごとに相手の平均を取ってはいけない:
    相手が何回入れるかは後の値動きで変わるので、入れた回が少ない(=負けやすい)月を重く数えてしまう。"""
    control = total.sum() / filled.sum()
    return real - (total - control * filled) * len(real) / filled.sum() - control, control


def against(real, sets, waves, weeks, rng, tail=0.025, boot=DEFAULTS["boot"]):
    """本物と比べる相手の差。real: 本物の r(1回ずつ)。sets: 引いた組 × 回 の r(無い回は nan)。
    波(と週)をまるごと引き直して差の幅を出す。rank は、本物の平均以上だった組の割合(1を足した数え方。参考)。"""
    real, sets = np.asarray(real, float), np.asarray(sets, float)
    have = np.isfinite(real)
    sets = sets[:, have]
    ok = np.isfinite(sets)
    if have.sum() < 2 or not ok.any():
        return dict(n=0, mean=math.nan, control=math.nan, lo=-math.inf, hi=math.inf, p=1.0, rank=1.0, control_win=math.nan, control_even=None)
    each, control = gap_values(real[have], np.where(ok, sets, 0).sum(0), ok.sum(0).astype(float))
    out = mean_safe(each, np.asarray(waves)[have], np.asarray(weeks)[have], rng, tail, boot)
    by_set = np.array([x[k].mean() for x, k in zip(sets, ok) if k.any()])
    return dict(out, n=int(round(ok.sum() / len(sets))), control=float(control), control_even=breakeven(sets[ok]), control_win=float((sets[ok] > 0).mean()),
                rank=float((1 + (by_set >= real[have].mean()).sum()) / (len(by_set) + 1)))


# ---------------------------------------------------------------- 入りの表 → 結果の表(どちらの調査も同じ物を使う)
CONTROLS = ("偶然の入り", "偶然の入り(4時間足の向きも同じ)", "にせの線")


def settle_all(q, rows, nights=False):
    """1回ずつの結果(上乗せの費用は 0。上乗せは cost_r で引く)。None の行は入り無し。"""
    blank = dict(hit="none", r_gross=np.nan, t_in=np.datetime64("NaT"), t_out=np.datetime64("NaT"), nights=0, wait_min=np.nan, spread=np.nan)
    out = []
    for r in rows:
        x = blank if r is None else settle(q, r["sign"], r["time"], r["entry"], r["stop"], r["goal"], count_nights=nights)
        out.append({k: (blank[k] if x[k] is None else x[k]) for k in blank})
    t = pd.DataFrame(out, columns=list(blank))
    t["risk"] = [np.nan if r is None else abs(r["entry"] - r["stop"]) for r in rows]
    return t


def cost_r(t, pips):
    return t.r_gross.values - pips * PIP / t.risk.values


def free_only(t):
    """「持っている間は次を入らない」で残る回。"""
    order = np.argsort(t.t_in.values, kind="stable")
    keep = np.zeros(len(t), bool)
    keep[order] = one_at_a_time(t.t_in.values[order], t.t_out.values[order], t.hit.values[order])
    return keep


def controls(rng, market, rows, waves, draws, p=DEFAULTS):
    """比べる相手3種類を draws 組引いて、全部、本物と同じ settle で数える(入る値段も費用も同じ決まり)。
    にせの線: 偶然の入り(4時間足の向きも同じ)の場所で、本物の線と同じ近さから ATR×1〜3 ずらした線を引き、その後に本物と同じ決まりで抜けたら入る。
    本物の入りのすぐ後では探さない。すぐ後だと、本物が当てた動きに にせの線も乗ってしまい、力があっても差が出ない(作り物で確かめた)。
    しかも「後で線を抜けた回」だけを比べる事になり、本物の側が先の値段で選ばれてしまう。
    戻り値: {名前: [組ごとの結果の表]}。"""
    q = market.q
    first = Random(q, rows, waves, market.calm, p["step"], p["days"])
    second = Random(q, rows, waves, market.same_way, p["step"], p["days"])
    out = {k: [] for k in CONTROLS}

    def fake(r):
        if r is None:
            return None
        x = market.entry_bars(r["ladder"])
        f = fake_trade(rng, x, r, int(np.searchsorted(x["end"], r["time"])), p)
        return None if f is None or market.near_release(f["time"]) else f

    for _ in range(draws):
        out[CONTROLS[0]].append(settle_all(q, first.draw(rng)))
        out[CONTROLS[1]].append(settle_all(q, second.draw(rng)))
        out[CONTROLS[2]].append(settle_all(q, [fake(r) for r in second.draw(rng)]))
    return out


def cell(rng, market, rows, draws, costs=(0, 1), p=DEFAULTS, tail=0.025):
    """表の1行ぶん: 費用2通り × 数え方2通り(全部 / 持っている間は次を入らない)。比べる相手も同じ費用・同じ数え方。"""
    boot = p["boot"]
    if not rows:
        return None
    waves = wave_ids(rows)
    weeks = week_of([r["time"] for r in rows])
    real = settle_all(market.q, rows, nights=True)
    sets = controls(rng, market, rows, waves, draws, p)
    took = (real.hit != "none").values
    free = free_only(real)
    out = dict(real=real, waves=waves, weeks=weeks, absent=float(np.mean([(t.hit == "none").mean() for t in sets[CONTROLS[1]]])), skipped=int((~took).sum()), tables={})
    masks = {k: [free_only(t) for t in got] for k, got in sets.items()}
    for pips in costs:
        r = cost_r(real, pips)
        for mode, keep in (("全部", took), ("持っている間は次を入らない", free)):
            if not keep.any():
                continue
            s = summary(r[keep], real.hit.values[keep], waves[keep], weeks[keep], rng, tail, boot, p["trim"])
            s["compare"] = {}
            for k, got in sets.items():
                m = np.array([np.where(masks[k][n] if mode != "全部" else (t.hit != "none").values, cost_r(t, pips), np.nan) for n, t in enumerate(got)])
                c = against(np.where(keep, r, np.nan), m, waves, weeks, rng, tail, boot)
                cost = np.concatenate([(t.spread / t.risk).values for t in got])
                s["compare"][k] = dict(c, cost=float(np.nanmedian(cost)) if np.isfinite(cost).any() else np.nan)
            s["cost"] = float(np.nanmedian((real.spread / real.risk).values[keep]))
            out["tables"][pips, mode] = s
    nights = real.nights.values[took]
    out["nights"] = nights
    out["swap"] = swap_breakeven_pips(cost_r(real, 0)[took], nights, real.risk.values[took] / PIP)
    return out


def pct(x):
    return "計算できない" if x is None or not np.isfinite(x) else f"{100 * x:.1f}%"


def num(x):
    return "決まらない" if not np.isfinite(x) else f"{x:+.2f}"


def line(label, s):  # K65
    """1行。勝率の横に必ず、損益の合計がゼロになる勝率(この行の勝ちの平均と負けの平均から)。"""
    return (f"{label}: {s['n']}回(別々の波 {s['waves']}) 勝ち {s['wins']} 負け {s['losses']}(うち期間の終わりで閉じた {s['open']})"
            f" 勝率 {pct(s['win_rate'])}(95%の幅 {pct(s['win_lo'])}〜{pct(s['win_hi'])}) 損益がゼロになる勝率 {pct(s['breakeven'])}"
            f" | 1回の損益(損切り幅=1) 平均 {num(s['mean'])}(幅 {num(s['lo'])}〜{num(s['hi'])}) 合計 {num(s['total'])}"
            f" 真ん中 {num(s['median'])} 端を外した平均 {num(s['trimmed'])} 一番の勝ち1回を除く {num(s['without1'])} 5回を除く {num(s['without5'])}")


def compare_lines(s):  # K65
    """比べる相手。相手の勝率は、幅(損切り・利確)が本物と同じ回どうしの物。"""
    out = []
    for k, c in s["compare"].items():
        rank = f" 本物以上だった組 {100 * c['rank']:.1f}%" if k != CONTROLS[2] else ""
        out.append(f"    {k}: 1組に平均 {c['n']}回 勝率 {pct(c['control_win'])} 損益がゼロになる勝率 {pct(c['control_even'])} 平均 {num(c['control'])} / 本物との差 {num(c['mean'])}(幅 {num(c['lo'])}〜{num(c['hi'])}){rank}"
                   f" 売値と買値の差÷損切り幅の真ん中 本物 {s['cost']:.3f} 相手 {c['cost']:.3f}")
    return out


def show(label, c):
    """表の1行ぶんを言葉にする(どちらの調査も同じ書き方)。"""
    if not c:
        return [f"### {label}: 入りなし"]
    out = [f"### {label}"]
    for (pips, mode), s in c["tables"].items():
        out.append(line(f"{mode}(費用: 記録の差{'だけ' if not pips else f'+{pips:g}pips'})", s))
        out += compare_lines(s)
    n = c["nights"]
    out.append(f"  入る前に始値が損切りか利確の先だった(入らない) {c['skipped']}回。偶然の入り(4時間足の向きも同じ)で、入れる場所が無かった割合 {pct(c['absent'])}")
    out.append(f"  持ち越しの金利は入れていない(記録が無い)。泊まった晩 真ん中 {np.median(n) if len(n) else 0:g} 一番長い {n.max() if len(n) else 0}。"
               + (f"1晩あたり {c['swap']:.2f}pips 払うと合計がゼロになる" if c["swap"] is not None else "合計がプラスでないので、何pipsでゼロになるかは出さない"))
    return out


# ---------------------------------------------------------------- 登録と予定表の確かめ
def letters(digest):
    """sha256 を a〜p の文字だけで書く(0=a, 1=b, … f=p)。門が PREREG.md の中の数字を決まりの数字と読むので、数字を使わない。"""
    return "".join(chr(97 + int(x, 16)) for x in digest)


def fingerprints(study):
    """{ファイル名: 指紋}。code/ の全部の .py と ASSUMPTIONS.csv と予定表。"""
    study = Path(study)
    files = sorted((study / "code").glob("*.py")) + [study / "ASSUMPTIONS.csv", study / "data/calendar.csv"]
    return {f.relative_to(study).as_posix(): letters(hashlib.sha256(f.read_bytes()).hexdigest()) for f in files}


def check_fingerprints(study, text):
    """登録した PREREG.md の「指紋 名前 文字」の行と、今のファイルが違えば止まる。足りない・増えたファイルでも止まる。"""
    want = {}
    for line in text.splitlines():
        w = line.replace("`", "").split()
        if len(w) >= 4 and w[0] == "-" and w[1] == "指紋":
            want[w[2]] = w[3]
    now = fingerprints(study)
    bad = [f"{k}: {'登録に無い' if k not in want else '今は無い' if k not in now else '中身が違う'}" for k in sorted(set(want) | set(now)) if want.get(k) != now.get(k)]
    if bad:
        raise SystemExit("登録した時と違うので止める: " + " / ".join(bad))


def check_calendar(events, kinds, start, end, cover, max_gap):
    """指標の表が期間をおおっているか。おおっていなければ止まる(空の表を「指標なし=安全」と数えないため)。
    events: [(種類, 時刻)]。cover: 表を集めた期間(始め, 終わりの前)。max_gap: {種類: 続いて無くてよい日数}。"""
    start, end, a, b = (np.datetime64(x, "D") for x in (start, end, *cover))
    problems = []
    if start < a or end > b:
        problems.append(f"表は {a} から {b} の前まで。調べる期間は {start} から {end} の前まで")
    for k in kinds:
        d = np.unique(np.array([np.datetime64(t, "D") for name, t in events if name == k], "datetime64[D]"))
        d = d[(d >= start) & (d < end)]
        points = np.r_[np.datetime64(start), d, np.datetime64(end)].astype("datetime64[D]")
        gap = int(np.diff(points).astype(int).max())
        if gap > max_gap[k]:
            at = points[int(np.argmax(np.diff(points).astype(int)))]
            problems.append(f"{k}: {at} の後 {gap}日 1つも無い(あってよいのは {max_gap[k]}日まで)")
    if problems:
        raise SystemExit("指標の表が期間をおおっていないので止める: " + " / ".join(problems))
