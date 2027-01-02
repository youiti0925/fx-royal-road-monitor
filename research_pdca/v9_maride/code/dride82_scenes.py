"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
a が損切りで終わった回(dride72 の 77 と dride80 の 75)の「入り直し」(1 回だけ)。場面の表と結果の表を分ける。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride82_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M, H, FIVE = sc.PIP, sc.EPS, sc.M, sc.H, sc.FIVE
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. Rows = every trade whose a ended at the stop (dride72 77, dride80 75). Only information up to the re-entry. BUY Bid, SELL Ask.
# a_stop_utc = END of the 1m bar that hit the stop. Re-entry: first 5m bar ending after a_stop_utc (within 24 clock hours) that closes beyond a_in_price in the entry direction; r_in_utc = its end.
# r_close = that close; r_in_price = r_close plus (SELL minus) the spread of the last 1m (same convention as the original entry). r_stop = furthest adverse price from the a stop bar to the entry bar - 1 pip; r_t2 = 2R.
# state: 入り直し / 見送り (r_R < 3 pips) / 戻らない. deepest_pips: beyond a_stop before re-entry. to_a_t2_pips: from r_in_price to the original a_t2 (+ = still ahead). gap_to_entry: a data hole over 72h between a_in_utc and r_in_utc."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# from r_in_utc, 1m, stop first then target, 10 days (time), data_end if the data stops first. r_mfe_pips: furthest favourable before the exit (stop bar not counted; target = 2R). gap: a data hole over 72h between a_in_utc and the exit."""


def rows():
    a = pd.read_csv(sc.TAB / "dride72_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    a = a.merge(pd.read_csv(sc.TAB / "dride77_key.csv", comment="#", parse_dates=["in_utc"]), on=["side", "in_utc"], validate="one_to_one")
    a = a.merge(pd.read_csv(sc.TAB / "dride79_result.csv", comment="#", parse_dates=["in_utc"])[["side", "in_utc", "a_reason", "a_pips", "a_minutes"]], on=["side", "in_utc"], validate="one_to_one")
    a["line"] = np.where(a.side == "BUY", a.box_top, a.box_bot)
    a["src"] = 72
    b = pd.read_csv(sc.TAB / "dride80_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    b = b.merge(pd.read_csv(sc.TAB / "dride80_result.csv", comment="#", parse_dates=["in_utc"])[["name", "side", "in_utc", "a_reason", "a_pips", "a_minutes"]], on=["name", "side", "in_utc"], validate="one_to_one")
    b["src"] = 80
    assert len(a) == 77 and len(b) == 75
    cols = ["name", "src", "side", "signal_utc", "in_utc", "in_price", "stop", "t2", "R_pips", "line", "box_top", "box_bot", "a_reason", "a_pips", "a_minutes"]
    x = pd.concat([a[cols], b[cols]])
    return x[x.a_reason == "stop"].sort_values(["in_utc", "side", "name"]).reset_index(drop=True)


def main():
    x = rows()
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    bars = {}
    for s in ("BUY", "SELL"):
        one = sc.side_px(m1, s)
        bars[s] = (one, one.resample("5min").agg(sc.AGG).dropna())
    holes = m1.index[1:][np.diff(m1.index.to_numpy()) > np.timedelta64(72, "h")]
    hole = lambda lo, hi: int(any(lo < h <= hi for h in holes))  # 穴の後の最初の足が区間の中
    out, res, off = [], [], []
    for q in x.to_dict("records"):
        s, t, e, st = q["side"], q["in_utc"], float(q["in_price"]), float(q["stop"])
        sg = 1 if s == "BUY" else -1
        one, f5 = bars[s]
        w = one.iloc[one.index.searchsorted(t):]
        hit = np.flatnonzero(sg * ((w.Low if sg > 0 else w.High).to_numpy() - st) <= EPS)
        bar = w.index[int(hit[0])]
        stop_end = bar + M
        pips = sg * (st - e) / PIP
        if abs(pips - float(q["a_pips"])) > .02 or int((stop_end - t) / M) != int(q["a_minutes"]):
            off.append(q["name"])
        after = f5.iloc[f5.index.searchsorted(stop_end - FIVE, side="right"):]
        after = after[after.index + FIVE <= stop_end + 24 * H]
        cross = np.flatnonzero(sg * (after.Close.to_numpy() - e) > EPS)
        row = dict(name=q["name"], src=q["src"], side=s, state="戻らない", a_in_utc=t, a_in_price=e, a_stop=st, a_R_pips=q["R_pips"], a_stop_utc=stop_end,
                   a_pips=q["a_pips"], past_line_pips=round(sg * (e - q["line"]) / PIP, 1) + 0.0, line=q["line"], box_top=q["box_top"], box_bot=q["box_bot"], signal_utc=q["signal_utc"],
                   wait_minutes="", deepest_pips="", r_in_utc="", r_close="", r_in_price="", r_stop="", r_R_pips="", r_t2="", a_t2=q["t2"], to_a_t2_pips="", gap_to_entry=0)
        r = dict(name=q["name"], src=q["src"], side=s, r_in_utc="", state="戻らない", r_reason="", r_pips="", r_minutes="", r_mfe_pips="", gap=hole(t, stop_end + 24 * H))
        if len(cross):
            start = after.index[int(cross[0])]
            tin = start + FIVE
            close = float(after.Close.iat[int(cross[0])])
            last1 = one.index[one.index.searchsorted(tin) - 1]
            price = round(close + sg * float(m1.AskClose.at[last1] - m1.BidClose.at[last1]), 5)
            span = one.iloc[one.index.searchsorted(bar):one.index.searchsorted(tin)]
            worst = float(span.Low.min() if sg > 0 else span.High.max())
            rstop = round(worst - sg * PIP, 5)
            R = sg * (price - rstop)
            Rp = round(R / PIP, 1) + 0.0
            t2 = round(price + 2 * (price - rstop), 5)
            state = "入り直し" if Rp >= 3 else "見送り"
            row.update(state=state, wait_minutes=int((tin - stop_end) / M), deepest_pips=round(max(sg * (st - worst) / PIP, 0.0), 1) + 0.0, r_in_utc=tin, r_close=close,
                       r_in_price=price, r_stop=rstop, r_R_pips=Rp, r_t2=t2, to_a_t2_pips=round(sg * (q["t2"] - price) / PIP, 1) + 0.0, gap_to_entry=hole(t, tin))
            r.update(r_in_utc=tin, state=state, gap=hole(t, tin))
            if state == "入り直し":
                o = sc.outcome(dict(side=s, in_utc=tin, status="ok", in_price=price, stop=rstop, target=t2), one)
                v = one.iloc[one.index.searchsorted(tin):one.index.searchsorted(o["out_utc"], side="right")]
                fav = sg * ((v.High if sg > 0 else v.Low).to_numpy() - price) / PIP
                if o["reason"] == "stop":
                    fav = fav[:-1]
                elif o["reason"] == "target":
                    fav = np.minimum(fav, sg * (t2 - price) / PIP)
                r.update(r_reason="time" if o["reason"] == "life_end" else o["reason"], r_pips=o["pips"], r_minutes=o["minutes"],
                         r_mfe_pips=round(max(float(fav.max()) if len(fav) else 0.0, 0.0), 1) + 0.0, gap=hole(t, o["out_utc"]))
        out.append(row)
        res.append(r)
    d = pd.DataFrame(out)
    for fname, note, df in (("dride82_scenes.csv", NOTE, d), ("dride82_result.csv", RESULT, pd.DataFrame(res))):
        with open(sc.TAB / fname, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            df.to_csv(fh, index=False)
    k = d[d.state != "戻らない"].reset_index(drop=True)
    with open(sc.TAB / "dride82_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# X number (a_in_utc order, rows with a re-entry point) <-> name. No outcomes.\n")
        k.assign(no=[f"X{i + 1:02d}" for i in range(len(k))])[["no", "name", "src", "side", "a_in_utc"]].to_csv(fh, index=False)
    print("a stop rows", len(d), "from72", int((d.src == 72).sum()), "from80", int((d.src == 80).sum()), "|", d.state.value_counts().to_dict(), "| a recompute mismatches", off)
    print("holes >72h start", [str(h.date()) for h in holes], "| gap_to_entry rows", d.name[d.gap_to_entry == 1].tolist())


if __name__ == "__main__":
    main()
