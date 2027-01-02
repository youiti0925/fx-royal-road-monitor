"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride82 の 89 回で、入り直しの合図は同じまま、損切りを「入る足までの直近 12 本の 5 分足の端(元の a と同じ決め方)」にする。損切りなら同じ合図でもう一度(合計 3 回まで)。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride83_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, EPS, M, H, FIVE = sc.PIP, sc.EPS, sc.M, sc.H, sc.FIVE
NOTE = """# experiment only / not traded. ALL RULES ARE AI-ASSUMED. Only information up to each entry. The 89 a-stop trades of dride82; same re-entry signal (first 5m close beyond a_in_price after the previous stop, within 24h of the a stop) and same price (close +/- spread).
# r_stop: low (SELL high) of the 12 completed 5m bars ending with the entry bar, minus (SELL plus) the spread (the original a method moved to the entry, as dride68 stop_C). r_t2 = 2R. state: 入り直し / 見送り (r_R < 3 pips) / 戻らない.
# k = 1, then 2 and 3 only if the previous k ended at its stop. wait_minutes: from the previous stop. old_*: dride82 (k=1). past_a_in_pips: r_in_price - a_in_price (+ = entry direction). range12_pips: high-low of those 12 bars. body5_pips: entry 5m close-open (+ = entry direction)."""
RESULT = """# 絵を見る前に開かない (do not open before the pictures are judged). experiment only / not traded / AI-assumed. No totals.
# from r_in_utc, 1m, stop first then target, 10 days (time), data_end if the data stops first. r_mfe_pips: furthest favourable before the exit (stop bar not counted; target = 2R). gap: a data hole over 72h between a_in_utc and the exit."""


def main():
    d = pd.read_csv(sc.TAB / "dride82_scenes.csv", comment="#", parse_dates=["a_in_utc", "a_stop_utc", "r_in_utc"])
    assert len(d) == 89
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    bars = {}
    for s in ("BUY", "SELL"):
        one = sc.side_px(m1, s)
        bars[s] = (one, one.resample("5min").agg(sc.AGG).dropna())
    holes = m1.index[1:][np.diff(m1.index.to_numpy()) > np.timedelta64(72, "h")]
    hole = lambda lo, hi: int(any(lo < h <= hi for h in holes))
    out, res, same = [], [], 0
    for q in d.sort_values(["a_in_utc", "side", "name"]).to_dict("records"):
        s, e = q["side"], float(q["a_in_price"])
        sg = 1 if s == "BUY" else -1
        one, f5 = bars[s]
        prev, limit = q["a_stop_utc"], q["a_stop_utc"] + 24 * H
        for k in (1, 2, 3):
            after = f5.iloc[f5.index.searchsorted(prev - FIVE, side="right"):]
            after = after[after.index + FIVE <= limit]
            cross = np.flatnonzero(sg * (after.Close.to_numpy() - e) > EPS)
            row = dict(name=q["name"], src=q["src"], side=s, k=k, state="戻らない", a_in_utc=q["a_in_utc"], wait_minutes="", r_in_utc="", r_in_price="", r_stop="", r_R_pips="", r_t2="",
                       old_r_stop=q["r_stop"] if k == 1 else "", old_r_R_pips=q["r_R_pips"] if k == 1 else "", past_a_in_pips="", range12_pips="", body5_pips="", prev_stop_utc=prev)
            r = dict(name=q["name"], src=q["src"], k=k, r_reason="", r_pips="", r_minutes="", r_mfe_pips="", gap="")
            out.append(row)
            res.append(r)
            if not len(cross):
                if k == 1:
                    assert q["state"] == "戻らない", q["name"]
                break
            j = f5.index.searchsorted(after.index[int(cross[0])])
            tin = f5.index[j] + FIVE
            last1 = one.index[one.index.searchsorted(tin) - 1]
            spread = float(m1.AskClose.at[last1] - m1.BidClose.at[last1])
            price = round(float(f5.Close.iat[j]) + sg * spread, 5)
            w = f5.iloc[j - 11:j + 1]
            stop = round((float(w.Low.min()) - spread) if sg > 0 else (float(w.High.max()) + spread), 5)
            Rp = round(sg * (price - stop) / PIP, 1) + 0.0
            t2 = round(price + 2 * (price - stop), 5)
            if k == 1:
                assert q["r_in_utc"] == tin and abs(float(q["r_in_price"]) - price) < 1e-4, q["name"]
                same += 1
            row.update(state="入り直し" if Rp >= 3 else "見送り", wait_minutes=int((tin - prev) / M), r_in_utc=tin, r_in_price=price, r_stop=stop, r_R_pips=Rp, r_t2=t2,
                       past_a_in_pips=round(sg * (price - e) / PIP, 1) + 0.0, range12_pips=round(float((w.High.max() - w.Low.min()) / PIP), 1),
                       body5_pips=round(float(sg * (f5.Close.iat[j] - f5.Open.iat[j]) / PIP), 1) + 0.0)
            if Rp < 3:
                break
            o = sc.outcome(dict(side=s, in_utc=tin, status="ok", in_price=price, stop=stop, target=t2), one)
            v = one.iloc[one.index.searchsorted(tin):one.index.searchsorted(o["out_utc"], side="right")]
            fav = sg * ((v.High if sg > 0 else v.Low).to_numpy() - price) / PIP
            if o["reason"] == "stop":
                fav = fav[:-1]
            elif o["reason"] == "target":
                fav = np.minimum(fav, sg * (t2 - price) / PIP)
            r.update(r_reason="time" if o["reason"] == "life_end" else o["reason"], r_pips=o["pips"], r_minutes=o["minutes"],
                     r_mfe_pips=round(max(float(fav.max()) if len(fav) else 0.0, 0.0), 1) + 0.0, gap=hole(q["a_in_utc"], o["out_utc"]))
            if o["reason"] != "stop":
                break
            prev = o["out_utc"] + M
    t = pd.DataFrame(out)
    for fname, note, df in (("dride83_scenes.csv", NOTE, t), ("dride83_result.csv", RESULT, pd.DataFrame(res))):
        with open(sc.TAB / fname, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            df.to_csv(fh, index=False)
    x = pd.read_csv(sc.TAB / "dride82_key.csv", comment="#")
    one_k = t[(t.k == 1) & (t.state != "戻らない")].merge(x[["no", "name", "src"]], on=["name", "src"], validate="one_to_one")
    later = t[(t.k > 1) & (t.state != "戻らない")].reset_index(drop=True)
    later = later.assign(no=[f"Y{i + 1:02d}" for i in range(len(later))])
    key = pd.concat([one_k, later])[["no", "name", "src", "k"]].sort_values("no")
    with open(sc.TAB / "dride83_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# picture number <-> name, src, k. X = k1 (same numbers as dride82), Y = k2/k3. No outcomes.\n")
        key.to_csv(fh, index=False)
    print("k1 same time/price as dride82:", same, "/", int((d.state != "戻らない").sum()))
    print("rows by k/state", t.groupby(["k", "state"]).size().to_dict())
    a = t[(t.k == 1) & (t.state != "戻らない")]
    print("k1 median R old", float(pd.to_numeric(a.old_r_R_pips).median()), "new", float(pd.to_numeric(a.r_R_pips).median()), "| new wider than old", int((pd.to_numeric(a.r_R_pips) > pd.to_numeric(a.old_r_R_pips) + .05).sum()))
    e = t[t.state != "戻らない"]
    sgn = np.where(e.side == "BUY", 1, -1)
    ain = d.set_index(["name", "src"]).a_in_price.loc[list(zip(e.name, e.src))].to_numpy()
    print("stop beyond a_in (entry side)", int((sgn * (pd.to_numeric(e.r_stop).to_numpy() - ain) > 0).sum()), "of", len(e),
          "| R>=40", pd.to_numeric(e.r_R_pips).ge(40).sum(), "| R max", float(pd.to_numeric(e.r_R_pips).max()), "| wait<=5", int(pd.to_numeric(e.wait_minutes).le(5).sum()), "| pictures X", len(one_k), "Y", len(later))


if __name__ == "__main__":
    main()
