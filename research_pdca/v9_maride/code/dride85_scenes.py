"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride83 の入り直しを土台に、損切りを元の端より 5 / 10 pips 遠く(幅は 8 pips 以上)、元の幅 40 pips 以上は見送り。
入り直しの表には結果を入れない。
  python -B research_pdca/v9_maride/code/dride85_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
from dride84_after import swings  # noqa: E402

PIP, M, H, EPS = sc.PIP, sc.M, sc.H, sc.EPS
FORMS = {"p5": 5, "p10": 10}
NOTE = """# experiment only / not traded / AI-assumed. One row per re-entry (or per "did not come back"). No results here. BUY Bid, SELL Ask.
# s0 = 12 completed 5m bars' extreme ending with the entry bar -/+ spread (as dride83). w0 >= 40 pips = skipped (counts as one of 3 tries; next try only after a 5m close back beyond a_in_price on the other side). stop_pX = X pips beyond s0, width at least 8 pips; t2 = 2x width.
# form both = p5 and p10 enter at the same bar with the same k. A later row of a chain exists only because the earlier try ended in a stop or was skipped."""


def load():
    a = pd.read_csv(sc.TAB / "dride82_scenes.csv", comment="#", parse_dates=["a_in_utc", "a_stop_utc", "signal_utc"])
    assert len(a) == 89
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    bars = {}
    for side in ("BUY", "SELL"):
        one = sc.side_px(m1, side)
        bars[side] = (one, one.resample("5min").agg(sc.AGG).dropna())
    return a, m1, bars


def signal(f5, sg, level, after, limit, need_back):
    """after より後に終わる 5 分足で、level を入る向きへ越えて終わる最初の足。need_back なら先に向こう側の終値が要る。"""
    back = not need_back
    for i in range(f5.index.searchsorted(after - sc.FIVE, side="right"), len(f5)):
        if f5.index[i] + sc.FIVE > limit:
            return None
        d = sg * (f5.Close.iat[i] - level)
        if back and d > EPS:
            return i
        if d < -EPS:
            back = True
    return None


def chain(q, extra, m1, bars):
    """1 場面 1 形の入り直し。-> (入り直しの行, 結果の行)"""
    one, f5 = bars[q.side]
    sg = 1 if q.side == "BUY" else -1
    after, limit, need_back = q.a_stop_utc, q.a_stop_utc + 24 * H, False
    rows, results = [], []
    for k in (1, 2, 3):
        base = dict(name=q["name"], src=q.src, side=q.side, k=k, a_in_utc=q.a_in_utc)
        i = signal(f5, sg, q.a_in_price, after, limit, need_back)
        if i is None:
            rows.append(dict(base, state="戻らない"))
            break
        t = f5.index[i] + sc.FIVE
        last = m1.iloc[m1.index.searchsorted(t) - 1]
        spread = last.AskClose - last.BidClose
        price = round(float(f5.Close.iat[i] + sg * spread), 5)
        twelve = f5.iloc[i - 11:i + 1]
        s0 = round(float((twelve.Low.min() if sg > 0 else twelve.High.max()) - sg * spread), 5)
        w0 = sg * (price - s0) / PIP
        width = max(w0 + extra, 8.0)
        stop = round(price - sg * width * PIP, 5)
        t2 = round(price + 2 * sg * width * PIP, 5)
        sw = swings(f5, t, sg, price)
        skip = w0 >= 40 - 1e-6
        rows.append(dict(base, state="見送り40" if skip else "入り直し", r_in_utc=t, r_in_price=price, s0=s0, w0_pips=round(w0, 1), stop=stop,
                         R=round(width, 1), t2=t2, past_a_in_pips=round(sg * (price - q.a_in_price) / PIP, 1) + 0.0,
                         body5_pips=round(sg * (f5.Close.iat[i] - f5.Open.iat[i]) / PIP, 1) + 0.0,
                         range12_pips=round(float(twelve.High.max() - twelve.Low.min()) / PIP, 1),
                         swing1=sw[0] if sw else None, swing2=sw[1] if len(sw) > 1 else None))
        if skip:
            after, need_back = t, True
            continue
        o = sc.outcome(dict(side=q.side, in_utc=t, status="ok", in_price=price, stop=stop, target=t2), one)
        end = o["out_utc"] + M
        held = one.iloc[one.index.searchsorted(t):one.index.searchsorted(end)]
        gap = int((held.index.to_series().diff() > pd.Timedelta("72h")).any())
        results.append(dict(name=q["name"], src=q.src, k=k, r_reason="time" if o["reason"] == "life_end" else o["reason"], r_pips=o["pips"],
                            r_minutes=o["minutes"], r_mfe_pips=round(o["mfe_over_R"] * width, 1), gap=gap, stop_utc=end))
        if o["reason"] != "stop":
            break
        after, need_back = end, False
    return rows, results


def build():
    a, m1, bars = load()
    merged, results, prior = {}, [], {}
    for _, q in a.iterrows():
        for form, extra in FORMS.items():
            rows, res = chain(q, extra, m1, bars)
            results += [dict(form=form, **r) for r in res]
            prior[(q["name"], q.src, form)] = (rows, {r["k"]: r["stop_utc"] for r in res})
            for r in rows:
                key = (r["name"], r["src"], r["k"], r["state"], r.get("r_in_utc"))
                if key not in merged:
                    merged[key] = dict(form=form, **{c: r[c] for c in r if c not in ("stop", "R", "t2")})
                else:
                    merged[key]["form"] = "both"
                for c in ("stop", "R", "t2"):
                    merged[key][f"{c}_{form}"] = r.get(c)
    return a, m1, bars, list(merged.values()), results, prior


def main():
    merged = build()[3]
    cols = ["form", "name", "src", "side", "k", "state", "a_in_utc", "r_in_utc", "r_in_price", "s0", "w0_pips", "stop_p5", "stop_p10", "R_p5", "R_p10",
            "t2_p5", "t2_p10", "past_a_in_pips", "body5_pips", "range12_pips", "swing1", "swing2"]
    d = pd.DataFrame(merged).reindex(columns=cols)
    with open(sc.TAB / "dride85_scenes.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        d.to_csv(fh, index=False)
    print("rows", len(d), d.groupby(["form", "state"]).size().to_dict())
    for f in FORMS:
        x = d[d.form.isin([f, "both"])]
        print(f, {k: v for k, v in x.groupby(["k", "state"]).size().to_dict().items()})


if __name__ == "__main__":
    main()
