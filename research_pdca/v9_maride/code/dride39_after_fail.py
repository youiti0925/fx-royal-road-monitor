"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride35 の抜けの入りが損切りに掛かった後、値段がどう動いたかを「反対向き」から測る表。1 回の失敗 1 行。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride39_after_fail.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride33_horizon import END, TAB, load  # noqa: E402

M = pd.Timedelta("1min")
EPS = 1e-9
SPANS = (30, 60, 120, 240, 480)
# 失敗した時刻までに分かる列だけ(絵のスクリプトもこれを使う)
COLS = ["row", "N", "side", "attempt", "entry_utc", "entry_price", "stop_price", "stop_pips", "out_utc", "out_price", "reason"]
NOTE = ("# experiment only / not traded / AI-assumed (観測専用). lines = dride37_path.csv rows with reason=stop, distinct by "
        "side+entry_utc+stop_price. fail_utc = out_utc (label of the 1m bar that hit the stop), fail_price = stop_price. "
        "opp_side = opposite side (SELL uses Ask, BUY uses Bid), pips in opp direction, favourable positive, no cost. "
        "range_far = opp_side price extreme (highest Ask high for failed BUY / lowest Bid low for failed SELL) of bars "
        "entry_utc..fail_utc inclusive; opp_stop = range_far +/- 1.0 pip. walk = bars with fail_utc < label <= fail_utc+T min "
        "(the fail bar itself is not walked); minutes = label - fail_utc. opp_stop touch: level fill, checked first within a "
        "bar; t_opp_1R/2R only if before that touch, within 480 min. opp_fav_T>=0, opp_adv_T<=0 are raw (not cut at opp_stop). "
        "Data <2024-02-01: windows reaching it use what exists.")


def failed():
    d = pd.read_csv(TAB / "dride37_path.csv", comment="#", usecols=COLS, parse_dates=["entry_utc", "out_utc"])
    d = d[d.reason == "stop"].sort_values(["entry_utc", "row"], kind="stable")
    return d.drop_duplicates(["side", "entry_utc", "stop_price"]).reset_index(drop=True)


def levels(q, m1):
    """-> (反対向きの sg, 値段の種類, 失敗までの一番先, 反対向きの損切り, その幅 pips)。fail_utc より後は見ない。"""
    sg = -1 if q.side == "BUY" else 1
    s = "Bid" if sg > 0 else "Ask"
    b = m1.loc[q.entry_utc:q.out_utc]
    assert len(b), ("no bar", q.row, q.N)
    far = b.AskHigh.max() if sg < 0 else b.BidLow.min()
    stop = round(far - sg * .01, 5)
    pips = round(100 * sg * (q.stop_price - stop), 1)
    assert pips > 0, ("opp_stop side", q.row, q.N, q.stop_price, stop)
    return sg, s, round(far, 5), stop, pips


def main():
    m1 = load()
    out = []
    for q in failed().itertuples(index=False):
        sg, s, far, stop, risk = levels(q, m1)
        e = q.stop_price
        r = dict(row=q.row, N=q.N, side=q.side, attempt=q.attempt, entry_utc=q.entry_utc, fail_utc=q.out_utc,
                 fail_price=e, opp_side="BUY" if sg > 0 else "SELL", range_far=far, opp_stop=stop, opp_stop_pips=risk,
                 minutes_entry_to_fail=int((q.out_utc - q.entry_utc) / M))
        b = m1[(m1.index > q.out_utc) & (m1.index <= q.out_utc + max(SPANS) * M)]
        fav = 100 * sg * (b[s + ("High" if sg > 0 else "Low")] - e)
        adv = 100 * sg * (b[s + ("Low" if sg > 0 else "High")] - e)
        close = 100 * sg * (b[s + "Close"] - e)
        for t in SPANS:
            w = b.index <= q.out_utc + t * M
            has = w.any()
            r[f"opp_fav_{t}"] = round(max(fav[w].max(), 0), 1) + 0.0 if has else None
            r[f"opp_adv_{t}"] = round(min(adv[w].min(), 0), 1) + 0.0 if has else None
            r[f"opp_close_{t}"] = round(close[w].iloc[-1], 1) + 0.0 if has else None
        hit = b.index[adv <= -risk + 1e-6]
        first = hit[0] if len(hit) else None
        r["t_opp_stop_min"] = int((first - q.out_utc) / M) if first is not None else None
        for k in (1, 2):
            got = b.index[fav >= k * risk - 1e-6]
            ok = len(got) and (first is None or got[0] < first)
            r[f"t_opp_{k}R_min"] = int((got[0] - q.out_utc) / M) if ok else None
        out.append(r)
    d = pd.DataFrame(out)
    for c in ("t_opp_stop_min", "t_opp_1R_min", "t_opp_2R_min"):
        d[c] = d[c].astype("Int64")
    with open(TAB / "dride39_after_fail.csv", "w", encoding="utf-8") as f:
        f.write(NOTE + "\n")
        d.to_csv(f, index=False)
    print("lines", len(d), "no-bar 30m windows", int(d.opp_close_30.isna().sum()),
          "480m windows reaching data end", int((d.fail_utc + 480 * M >= END).sum()))


if __name__ == "__main__":
    main()
