"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 28 回:r21/r22 の流れと同じ回の決まりのまま、足の長さを全部 1/4 にした「細かい版」。入る分より前の足だけで表を作る。勝ち負け・pips の結果は計算しない。
  scale=1 に戻すと r22 の入る時刻と一致するかも確かめる(r22 からは row, side, entry_utc の 3 列だけ読む)。
  python -B r28_entries.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r21_follow_daily as r21                                              # noqa: E402
import r26_micro as micro                                                   # noqa: E402
from signals import TABLES, JST, PIP, indicators, np, pd                    # noqa: E402

r17, r18, picture_gate, yn = r21.r17, r21.r18, r21.picture_gate, r21.yn
MIN = pd.Timedelta(minutes=1)
SCALE = 4
NOTE = [
    "# experiment only / no trading. r21/r22 with-trend entry rule with every bar length divided by 4; AI-assumed rules; no outcomes.",
    "# scaled: exec bar 60m->15m; upper bar 1day->6h (cut 22/04/10/16 UTC; Sat/Sun stub goes into Monday's first bar); "
    "entry time = signal bar start +60m->+15m; pullback cut at time gap 12h->3h; "
    "pre-entry move 240m->60m, from_extreme/pos_in_range/range 240m->60m, move 60m->15m.",
    "# unchanged: bar counts (sma 21 / ema 5 / heikin ashi / daily sma 20 / ATR 14 / n=5 / target b 23 closed + forming / s4 2 closed + forming / "
    "30-bar search / start at bar 130), ratios a=0.7 c=0.2, 2 pips stop buffer, 2x rule, data period 2022-02-11..2024-01-31.",
    "# could not scale / not used: 22:00 UTC day cut is a clock anchor (kept); 2021 warm-up file not read (only 2022-2024); "
    "r21's 4h (->1h) and weekly slope columns do not decide entries and are not output; holidays/weekend stay calendar-fixed.",
]


def prepare(m1, s):
    """r21.prepare の写し。変えたのは足の長さだけ(60 分 -> 60/s 分、1 日 -> 24/s 時間)。"""
    ex, up = f"{60 // s}min", f"{24 // s}h"
    new = m1.rename(columns=dict(bo="o", bh="h", bl="l", bc="c"))
    g = new.groupby(new.t.dt.floor(ex), sort=True)
    b = pd.DataFrame(dict(o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last())).rename_axis("t").reset_index()
    ask = pd.DataFrame(dict(ah=g.ah.max(), ac=g.ac.last())).reset_index(drop=True)
    x = indicators(b)

    def key_of(t):                                                            # s=1 なら r21.day_key と同じ
        k = (t + r21.SHIFT).dt.floor(up)
        wd = k.dt.dayofweek
        monday = k.dt.floor("D") + pd.to_timedelta(np.where(wd == 5, 2, 1), unit="D")
        return k.where(wd < 5, monday)

    d = r21.group(new, key_of(new.t)).iloc[1:].reset_index(drop=True)
    y = indicators(d)
    key = key_of(b.t)
    keep = key.values >= d.t.values[0]                                        # 捨てた最初の足の分は線なし
    jd = np.searchsorted(d.t.values, key.values)
    assert (d.t.values[jd[keep]] == key.values[keep]).all()
    j = jd - 1
    v = {n: np.full(len(b), np.nan) for n in ("sma", "sd", "u2", "l2")}
    ok = j >= 19
    w = np.c_[np.lib.stride_tricks.sliding_window_view(d.c.values, 20)[j[ok] - 19], b.c.values[ok]]
    v["sma"][ok], v["sd"][ok] = w.mean(axis=1), w.std(axis=1)
    for n, m in (("u2", 2), ("l2", -2)):
        v[n] = v["sma"] + m * v["sd"]
    a_, c_, n_ = r17.r14.params()
    atr = r17.r14.measures(d, y)["atr"][j]
    now = {}
    for n in (5, 10):
        for name, line, cur in (("c", y["sma"], v["sma"]), ("u", y["u2"], v["u2"]), ("l", y["l2"], v["l2"])):
            now[f"{name}{n}"] = (cur - line[j + 1 - n]) / atr
    env = r17.r14.classify(now, a_, c_, n_)
    return b, ask, x, d, j, env


def entries(m1, s):
    """r21.table の合図・入る値・利確 b・s1、r22.table の s4。流れと同じ回だけ返す。"""
    b, ask, x, d, j, env = prepare(m1, s)
    step = pd.Timedelta(minutes=60 // s)
    ah = ask.ah.values
    # 切れ目 12h/s:r17.pullbacks の「60 分」に合うよう時刻を s/12 に縮めて渡す
    b2 = b.assign(t=b.t.iat[0] + (b.t - b.t.iat[0]) * s / 12)
    rows = []
    for sg, side in ((1, "buy"), (-1, "sell")):
        for start, low_i, k, how in r17.pullbacks(sg, b2, x):
            done = b.t.iat[k] + step
            if done < r18.LONG_START or done >= r18.LONG_END:
                continue
            jj = int(j[k])
            entry = ask.ac.iat[k] if sg > 0 else b.c.iat[k]
            edge = b.l.iat[low_i] if sg > 0 else ah[start:k + 1].max()
            s1 = edge - sg * r21.BUF
            if round(sg * (entry - s1) / PIP, 1) <= 0:
                continue
            first = max(0, k - 30)
            part = np.flatnonzero(j[first:k + 1] == jj) + first
            assert part[-1] == k and j[part[0] - 1] != jj and jj >= 22
            if sg > 0:
                recent = max(d.h.values[jj - 22:jj + 1].max(), b.h.values[part].max())
                e4 = min(d.l.values[jj - 1:jj + 1].min(), b.l.values[part].min())
            else:
                recent = min(d.l.values[jj - 22:jj + 1].min(), b.l.values[part].min())
                # 上の足のアスク高値 = その足に入る執行足のアスク高値の最大
                a_, z_ = np.searchsorted(j, jj - 2), np.searchsorted(j, jj)
                e4 = max(ah[a_:z_].max(), ah[part].max())
            rows.append(dict(side=side, sg=sg, signal_utc=b.t.iat[k], entry_utc=done, entry=entry,
                             target_b=recent, s1=round(float(s1), 6), s4=round(float(e4 - sg * r21.BUF), 6),
                             with_trend=env[k] == ("up" if sg > 0 else "down")))
    out = pd.DataFrame(rows).sort_values(["signal_utc", "side"]).reset_index(drop=True)
    out.insert(0, "row", np.arange(1, len(out) + 1))
    return out[out.with_trend].reset_index(drop=True)


def before(m1, q):
    """入る分より前の 1 分足だけ(r27 の定義の時間を 1/4)。"""
    sg, T = q.sg, q.entry_utc
    b = m1.iloc[:m1.index.searchsorted(T)]
    b = b[b.index >= T - pd.Timedelta(days=4)]
    move = lambda n: round(sg * (b.bc.iat[-1] - b.bc[b.index <= T - (n + 1) * MIN].iat[-1]) / PIP, 1)
    w = b[b.index >= T - 60 * MIN]
    hi, lo = w.bh.max(), w.bl.min()
    pos = (q.entry - lo) / (hi - lo) if sg > 0 else (hi - q.entry) / (hi - lo)
    return dict(move_60m=move(60), from_extreme_60m=round(sg * (q.entry - (lo if sg > 0 else hi)) / PIP, 1),
                pos_in_range_60m=round(float(np.clip(pos, 0, 1)), 3), move_15m=move(15),
                range_60m=round((hi - lo) / PIP, 1), hour_jst=(T + JST).hour,
                spread_pips=round((b.ac.iat[-1] - b.bc.iat[-1]) / PIP, 1))


def main():
    m1 = r18.read_long()
    assert m1.t.max() < pd.Timestamp("2024-02-01")

    old = pd.read_csv(TABLES / "r22_check_by_designer.csv", usecols=["row", "side", "entry_utc"], comment="#", parse_dates=["entry_utc"])
    one = entries(m1, 1)
    both = old.merge(one[["row", "side", "entry_utc"]], on=["side", "entry_utc"], suffixes=("", "_new"))
    print(f"scale=1: matched {len(both)} / {len(old)} | rows produced {len(one)} | same row number {int((both.row == both.row_new).sum())}")

    e = entries(m1, SCALE)
    idx = m1.set_index("t")
    out = []
    for q in e.itertuples():
        rec = dict(row=q.row, side=q.side, entry_utc=q.entry_utc, entry=q.entry, target_b=q.target_b)
        for n in ("s1", "s4"):
            stop = getattr(q, n)
            ok, risk, _, rr = picture_gate.check(q.sg, q.entry, stop, q.target_b)
            rec.update({n: stop, f"pips_{n}": risk, f"rr_b_{n}": rr, f"ok2x_b_{n}": yn(ok)})
        cols = "row side entry_utc entry target_b s1 pips_s1 s4 pips_s4 rr_b_s1 ok2x_b_s1 rr_b_s4 ok2x_b_s4".split()
        out.append(dict({c: rec[c] for c in cols}, **before(idx, q)))
    out = pd.DataFrame(out)
    with open(TABLES / "r28_entries.csv", "w", encoding="utf-8") as f:
        f.write("\n".join(NOTE) + "\n")
        out.to_csv(f, index=False, float_format="%.6f")

    half = out.entry_utc.dt.year.astype(str) + "H" + ((out.entry_utc.dt.month > 6) + 1).astype(str)
    print("rows", len(out), out.side.value_counts().to_dict())
    print("per half", half.value_counts().sort_index().to_dict())
    print("ok2x s1", int((out.ok2x_b_s1 == "○").sum()), "s4", int((out.ok2x_b_s4 == "○").sum()))
    print("median pips s1", out.pips_s1.median(), "s4", out.pips_s4.median(), "| min", out.pips_s1.min(), out.pips_s4.min(),
          "| max", out.pips_s1.max(), out.pips_s4.max())
    print("median spread", out.spread_pips.median(), "max", out.spread_pips.max(), "| pips_s4<=0:", int((out.pips_s4 <= 0).sum()),
          "| target behind:", int(((out.rr_b_s1 <= 0)).sum()), "| nan", int(out.isna().sum().sum()),
          "| hour_jst 5-7:", int(out.hour_jst.isin([5, 6, 7]).sum()))


if __name__ == "__main__":
    main()
