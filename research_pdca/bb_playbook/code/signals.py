"""実験。観測専用 / READY通知不可 / 売買未使用。
ボリンジャーバンド戦術プレイブック(別ルート)の合図。勝ち負け・出方・pips の結果は計算しない。
2 回目の直し(FIX_HISTORY.md の 2)。決め事は ITEMS.csv(P01-P19)と ASSUMPTIONS.csv(B01-B30)。  python -B signals.py"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parent.parent
DATA = REPO / "data" / "ohlc" / "fxcm_m1"
TABLES = HERE / "tables"
NOTE = "実験。観測専用 / READY通知不可 / 売買未使用"
WARM, START, END = pd.Timestamp("2022-08-01"), pd.Timestamp("2022-09-01"), pd.Timestamp("2023-03-01")
JST, M5, H1 = pd.Timedelta(hours=9), pd.Timedelta(minutes=5), pd.Timedelta(hours=1)
PIP = 0.01
REGIME_JA = {"squeeze": "スクイーズ", "up": "上向きエクスパンション", "down": "下向きエクスパンション", "neither": "どちらでもない"}
FLIP = {"squeeze": "squeeze", "neither": "neither", "up": "down", "down": "up"}


def load():
    parts = []
    for y in (2022, 2023):
        d = pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz")
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= WARM) & (d.t < END)])
    d = pd.concat(parts).sort_values("t").reset_index(drop=True)
    d = d.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskOpen="ao"))[["t", "o", "h", "l", "c", "ao"]]
    assert not d.t.duplicated().any() and d.t.max() < END
    return d


def bars(m1, rule):
    g = m1.groupby(m1.t.dt.floor(rule), sort=True)
    return pd.DataFrame(dict(o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last(), ao=g.ao.first())).rename_axis("t").reset_index()


def indicators(b):
    c = b.c.values
    n = len(c)
    sma, sd, width_pct, slope = (np.full(n, np.nan) for _ in range(4))
    w = sliding_window_view(c, 21)
    sma[20:], sd[20:] = w.mean(axis=1), w.std(axis=1)                      # 母標準偏差
    ww = sliding_window_view(sd, 100)
    width_pct[99:] = (ww <= ww[:, -1:]).mean(axis=1) * 100
    width_pct[:119] = np.nan                                               # 100 本とも幅がある所から
    slope[21:] = (sma[21:] - sma[:-21]) / sd[21:]
    ema = pd.Series(c).ewm(span=5, adjust=False).mean().values
    hc = (b.o.values + b.h.values + b.l.values + c) / 4
    ho = np.empty(n)
    ho[0] = (b.o.values[0] + c[0]) / 2
    for i in range(1, n):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    x = dict(sma=sma, sd=sd, ema=ema, width_pct=width_pct, slope=slope, ha_o=ho, ha_c=hc,
             u2=sma + 2 * sd, l2=sma - 2 * sd, u3=sma + 3 * sd, l3=sma - 3 * sd)
    wider = np.zeros(n, bool)
    wider[5:] = sd[5:] > sd[:-5]
    exp_up = wider & (slope >= 0.3)                                        # B05
    exp_down = wider & (slope <= -0.3)
    for name, line in (("flat_u2", x["u2"]), ("flat_l2", x["l2"]), ("flat_mid", sma)):     # B26
        v = np.full(n, np.nan)
        lw = sliding_window_view(line, 21)
        v[20:] = lw.max(axis=1) - lw.min(axis=1)
        x[name] = v / (4 * sd)
    flat_ok = (x["flat_u2"] <= 0.25) & (x["flat_l2"] <= 0.25) & (x["flat_mid"] <= 0.25)
    above, below = np.zeros(n, bool), np.zeros(n, bool)
    above[20:] = sliding_window_view(c > sma + sd, 21).any(axis=1)
    below[20:] = sliding_window_view(c < sma - sd, 21).any(axis=1)
    reg = np.full(n, "neither", dtype=object)
    reg[exp_up] = "up"
    reg[exp_down] = "down"
    reg[flat_ok] = "squeeze"                                               # B27
    x.update(regime=reg, flat_ok=flat_ok, exp_up=exp_up, exp_down=exp_down, both_sides=above & below)
    return x


def detect_side(b, x, sg):
    """買いの決まり。売り(sg=-1)は値段の符号を反転して同じ決まりで見る。足 i は i までの値だけを使う。"""
    lo = b.l.values if sg > 0 else -b.h.values
    c = sg * b.c.values
    m, s, e = sg * x["sma"], x["sd"], sg * x["ema"]
    lo2, lo3 = m - 2 * s, m - 3 * s
    hc, ho = sg * x["ha_c"], sg * x["ha_o"]
    blue = hc > ho
    flip = np.r_[False, blue[1:] & ~blue[:-1]]
    flat_ok, trend = x["flat_ok"], x["exp_up"] if sg > 0 else x["exp_down"]
    cross = np.r_[False, (e[1:] > m[1:]) & (e[:-1] <= m[:-1])]
    how = lambda i: "both" if flip[i] and cross[i] else "heikin_flip" if flip[i] else "ema_cross"
    out = []
    t1 = t2 = armed = None
    for i in range(130, len(c)):
        # 戦術①(B06 B14)
        touch = lo[i] <= lo2[i]
        if t1 and i - t1["low_i"] > 21:
            t1 = None
        if t1 is None and touch:
            t1 = dict(touch_i=i, low=lo[i], low_i=i)
        elif t1 and lo[i] < t1["low"]:
            t1.update(low=lo[i], low_i=i)
        if t1 and (flip[i] or cross[i]) and i > t1["low_i"]:
            if flat_ok[i]:
                out.append(dict(tactic="T1", k=i, touch_i=t1["touch_i"], low_i=t1["low_i"], swing=t1["low"],
                                dip_i=-1, bounce_i=-1, cross_i=-1, dip_swing=np.nan, trigger=how(i)))
            t1 = None
        # 戦術②(B07 B15-B19)
        near3 = lo[i] <= lo3[i] + 0.2 * s[i]
        if t2 and i - t2["dip_i"] > 42:
            t2 = None
        if t2 and lo[i] <= t2["dip"]:
            if near3 or t2["stage"] == "dip":
                t2 = dict(stage="dip", dip=lo[i], dip_i=i, first_i=t2["first_i"])
            else:
                t2 = None
        elif t2 is None and near3 and trend[i - 1]:
            t2 = dict(stage="dip", dip=lo[i], dip_i=i, first_i=i)
        elif t2 and t2["stage"] == "dip":
            if blue[i] and c[i] > lo2[i]:
                t2.update(stage="bounced", bounce_i=i, low2=np.inf, low2_i=-1, touch2_i=-1)
        elif t2:
            if lo[i] < t2["low2"]:
                t2.update(low2=lo[i], low2_i=i)
            if lo[i] <= lo2[i] + 0.2 * s[i]:
                t2["touch2_i"] = i
            if (flip[i] or cross[i]) and t2["touch2_i"] >= 0 and i > t2["low2_i"]:
                out.append(dict(tactic="T2", k=i, touch_i=t2["touch2_i"], low_i=t2["low2_i"], swing=t2["low2"],
                                dip_i=t2["dip_i"], bounce_i=t2["bounce_i"], cross_i=-1, dip_swing=t2["dip"], trigger=how(i)))
                t2 = None
        # 戦術③(B20 B21)
        if c[i] <= m[i]:
            armed = None
        elif c[i - 1] <= m[i - 1]:
            armed = i
        if armed is not None and e[i] > m[i] and e[i - 1] <= m[i - 1]:
            j = i - 9 + int(np.argmin(lo[i - 9:i + 1]))
            out.append(dict(tactic="T3", k=i, touch_i=-1, low_i=j, swing=lo[j], dip_i=-1, bounce_i=-1, cross_i=armed, dip_swing=np.nan, trigger="ema_cross"))
            armed = None
    for r in out:
        r.update(sg=sg, side="buy" if sg > 0 else "sell", swing=sg * r["swing"], dip_swing=sg * r["dip_swing"])
    return out


def context(m1):
    """合図と、合図の足が閉じた時点で分かる列(入る値段より前)。"""
    b, h = bars(m1, "5min"), bars(m1, "1h")
    x, y = indicators(b), indicators(h)
    rows = []
    h_close = (h.t + H1).values
    for r in sorted(detect_side(b, x, 1) + detect_side(b, x, -1), key=lambda r: (r["k"], r["tactic"], r["side"])):
        k, sg = r["k"], r["sg"]
        t = b.t.iat[k]
        if t + M5 < START:
            continue
        j = int(np.searchsorted(h_close, np.datetime64(t + M5), side="right")) - 1
        hs = y["slope"][j]
        hdir = "up" if hs > 0.1 else "down" if hs < -0.1 else "flat"
        reg = x["regime"][k]
        against = "down" if sg > 0 else "up"
        alive = bool(sg * x["slope"][k] > 0)
        if r["tactic"] == "T3":
            step2 = reg not in ("squeeze", against)
        elif r["tactic"] == "T1":
            step2 = bool(x["flat_ok"][k])
        else:
            step2 = alive                                                  # 急落の前の拡散は場所の条件で確認済み(B28)
        p04 = step2
        rows.append(dict(r, signal_utc=t, signal_jst=t + JST, slope=x["slope"][k], regime=reg,
                         flat_u2=x["flat_u2"][k], flat_l2=x["flat_l2"][k], flat_mid=x["flat_mid"][k], flat_ok=mark(x["flat_ok"][k]),
                         both_sides=mark(x["both_sides"][k]), expanding=mark(x["exp_up"][k] or x["exp_down"][k]),
                         trend_alive=mark(alive), band_width_pips=4 * x["sd"][k] / PIP,
                         sma21=x["sma"][k], sd=x["sd"][k], upper2=x["u2"][k], lower2=x["l2"][k], ema5=x["ema"][k], close=b.c.iat[k],
                         h1_bar_utc=h.t.iat[j], h1_slope=hs, h1_dir=hdir, h1_pos_sigma=(b.c.iat[k] - y["sma"][j]) / y["sd"][j],
                         B11_ok=mark(hdir != against), P04_ok=mark(p04), step1=mark(hdir != against), step2=mark(step2), step4="○"))
    return b, h, x, y, rows


def mark(v):
    return "○" if v else "×"


def events():
    e = pd.read_csv(REPO / "research_pdca" / "events" / "events.csv", usecols=["ts_utc", "type", "unscheduled"])
    e["ts"] = pd.to_datetime(e.ts_utc)
    return e[(e.unscheduled == 0) & (e.ts >= START - pd.Timedelta(days=1)) & (e.ts < END + pd.Timedelta(days=1))]


def attach(b, rows):
    """入る値段(次の 5 分足の始値 B08)、損切り、利確までの距離。"""
    ev = events()
    out = []
    for r in rows:
        k, sg = r["k"], r["sg"]
        if k + 1 >= len(b):
            continue
        t = b.t.iat[k + 1]
        entry = b.ao.iat[k + 1] if sg > 0 else b.o.iat[k + 1]
        spread = b.ao.iat[k + 1] - b.o.iat[k + 1]
        stop = r["swing"] - sg * (PIP + spread)
        risk = sg * (entry - stop) / PIP
        band = r["upper2"] if sg > 0 else r["lower2"]
        dc, d2 = sg * (r["sma21"] - entry) / PIP, sg * (band - entry) / PIP
        rc, r2 = dc / risk if risk > 0 else np.nan, d2 / risk if risk > 0 else np.nan
        ok3 = rc >= 2 or r2 >= 2
        base = r["step1"] == "○" and r["step2"] == "○"
        near = ev[(ev.ts - t).abs() <= pd.Timedelta(minutes=60)]
        out.append(dict(r, entry_utc=t, entry_jst=t + JST, entry_gap_min=int((t - b.t.iat[k]) / pd.Timedelta(minutes=1)) - 5,
                        entry=entry, spread_pips=spread / PIP, stop=stop, stop_pips=risk,
                        stop_pips_dip_low=sg * (entry - (r["dip_swing"] - sg * (PIP + spread))) / PIP,
                        target_center=r["sma21"], target_2sigma=band, center_pips=dc, band2_pips=d2, rr_center=rc, rr_2sigma=r2,
                        P17_center=mark(rc >= 2), P17_2sigma=mark(r2 >= 2), step3=mark(ok3),
                        all_steps=mark(base and ok3), all_steps_center=mark(base and rc >= 2),
                        stop_far=mark(risk > 2 * r["sd"] / PIP), release_60m=mark(len(near)), release_types=" ".join(near.type)))
    s = pd.DataFrame(out)
    s.insert(0, "id", [f"{t}-{i:04d}" for i, t in enumerate(s.tactic)])
    return s


COLS = """id tactic side signal_utc signal_jst entry_utc entry_jst entry_gap_min entry spread_pips stop stop_pips stop_pips_dip_low swing
target_center center_pips rr_center P17_center target_2sigma band2_pips rr_2sigma P17_2sigma regime slope flat_u2 flat_l2 flat_mid flat_ok both_sides expanding trend_alive band_width_pips stop_far sma21 sd ema5 close
h1_bar_utc h1_slope h1_dir h1_pos_sigma B11_ok P04_ok trigger step1 step2 step3 step4 all_steps all_steps_center release_60m release_types
k touch_i low_i dip_i bounce_i cross_i""".split()


def write(df, name):
    TABLES.mkdir(parents=True, exist_ok=True)
    with open(TABLES / name, "w", encoding="utf-8") as f:
        f.write(f"# {NOTE}\n")
        df.to_csv(f, index=False, float_format="%.5g" if name != "signals.csv" else "%.6f")


def frequency(b, s):
    bb = b[(b.t >= START) & (b.t < END)]
    days = bb.t.dt.date.value_counts()
    days = sorted(days[days >= 144].index)
    weeks = bb.t.dt.to_period("W-SAT").value_counts()
    weeks = sorted(weeks[weeks >= 288].index)
    freq, dist = [], []
    for tac in ("T1", "T2", "all"):
        for side in ("buy", "sell", "both"):
            for al in ("○", "×", "any"):
                z = s
                if tac != "all":
                    z = z[z.tactic == tac]
                if side != "both":
                    z = z[z.side == side]
                if al != "any":
                    z = z[z.all_steps == al]
                wk = z.signal_utc.dt.to_period("W-SAT").value_counts().reindex(weeks, fill_value=0)
                dy = z.signal_utc.dt.date.value_counts().reindex(days, fill_value=0)
                freq.append(dict(tactic=tac, side=side, all_steps=al, signals=len(z), weeks=len(weeks), per_week=len(z) / len(weeks),
                                 week_median=wk.median(), week_p10=wk.quantile(.1), week_p90=wk.quantile(.9),
                                 days=len(days), per_day=len(z) / len(days), day_median=dy.median(), day_p90=dy.quantile(.9)))
                for col in ("stop_pips", "band_width_pips", "center_pips", "band2_pips", "rr_center", "rr_2sigma", "spread_pips"):
                    q = z[col].quantile([.1, .5, .9])
                    dist.append(dict(tactic=tac, side=side, all_steps=al, value=col, n=len(z), p10=q[.1], median=q[.5], p90=q[.9]))
    out = pd.concat([pd.DataFrame(freq).assign(table="frequency"), pd.DataFrame(dist).assign(table="distribution")])
    return out[["table"] + [c for c in out.columns if c != "table"]]


def cut_check(m1, s, n=30, seed=1):
    pick = np.random.RandomState(seed).choice(len(s), min(n, len(s)), replace=False)
    rs = np.random.RandomState(seed + 1)                                   # 無作為 30 に ① を 10 回足す
    extra = [rs.choice(np.flatnonzero((s.tactic == t).values), 10, replace=False) for t in ("T1",)]
    pick = np.unique(np.concatenate([pick] + extra))
    out = []
    for j in sorted(pick):
        r = s.iloc[j]
        part = m1[m1.t < r.signal_utc + M5]                                # 合図の足が閉じた時点まで
        b, _, _, _, rows = context(part)
        got = [g for g in rows if g["signal_utc"] == r.signal_utc and g["tactic"] == r.tactic and g["side"] == r.side]
        keys = ["k", "touch_i", "low_i", "dip_i", "bounce_i", "cross_i", "swing", "trigger", "flat_u2", "flat_l2", "flat_mid", "flat_ok", "both_sides", "trend_alive", "slope", "regime", "sma21", "sd", "ema5",
                "h1_bar_utc", "h1_slope", "h1_pos_sigma", "step1", "step2", "P04_ok"]
        diff = ["missing"] if not got else [c for c in keys if (got[0][c] != r[c] if isinstance(r[c], (str, pd.Timestamp))
                                                               else not np.isclose(got[0][c], r[c]))]
        out.append(dict(id=r.id, signal_utc=r.signal_utc, m5_bars_in_cut=len(b), same=int(not diff), diff=" ".join(diff)))
    return pd.DataFrame(out)


def main():
    m1 = load()
    b, h, x, y, rows = context(m1)
    a = attach(b, rows)
    s = a[a.tactic != "T3"].reset_index(drop=True)
    write(s[COLS], "signals_2.csv")
    write(a[a.tactic == "T3"][COLS], "t3_standalone.csv")
    fr = frequency(b, s)
    write(fr, "frequency_2.csv")
    cc = cut_check(m1, s)
    write(cc, "cut_check_2.csv")
    pd.set_option("display.width", 250)
    print("cut", cc.same.sum(), "/", len(cc), cc.id.str[:2].value_counts().to_dict(), "T3 standalone", (a.tactic == "T3").sum())
    print(s.groupby(["tactic", "side", "all_steps"]).size().unstack(fill_value=0).to_string())
    print("center all_steps", s.groupby("tactic").all_steps_center.apply(lambda v: (v == "○").sum()).to_dict())
    for col in ("regime", "trigger", "step1", "step2", "step3", "flat_ok", "both_sides", "expanding", "trend_alive", "stop_far", "release_60m", "P17_center", "P17_2sigma"):
        print(col, s.groupby("tactic")[col].value_counts().unstack(0).to_string())
    ok = s[s.all_steps == "○"]
    for col in ("trigger", "flat_ok", "both_sides", "stop_far", "regime"):
        print("OK", col, ok.groupby("tactic")[col].value_counts().to_dict())
    m = (b.t >= START) & (b.t < END)
    print("bars", int(m.sum()), pd.Series(x["regime"][m]).value_counts().to_dict(), "flat&expanding", int((x["flat_ok"] & (x["exp_up"] | x["exp_down"]))[m].sum()),
          "flat&both", int((x["flat_ok"] & x["both_sides"])[m].sum()), {n: int((x[n][m] <= .25).sum()) for n in ("flat_u2", "flat_l2", "flat_mid")})
    f = fr[fr.table == "frequency"]
    print(f[f.all_steps != "×"][["tactic", "side", "all_steps", "signals", "per_week", "week_median", "week_p10", "week_p90", "per_day", "day_median", "day_p90"]].round(2).to_string(index=False))
    q = fr[(fr.table == "distribution") & (fr.side == "both") & (fr.all_steps != "×")]
    print(q[["tactic", "all_steps", "value", "n", "p10", "median", "p90"]].round(2).to_string(index=False))
    old = pd.read_csv(TABLES / "signals.csv", comment="#", parse_dates=["signal_utc"])
    old = old[old.tactic != "T3"]
    mg = old.merge(s, on=["tactic", "side", "signal_utc"], suffixes=("_1", "_2"))
    print("round1 T1/T2", len(old), "same bar remaining", mg.tactic.value_counts().to_dict(),
          "r1 ok", (old.all_steps == "○").sum(), "r1 ok remaining as signal", (mg.all_steps_1 == "○").sum(),
          "ok in both", ((mg.all_steps_1 == "○") & (mg.all_steps_2 == "○")).sum())


if __name__ == "__main__":
    main()
