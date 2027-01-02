"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride86 と同じ作り・同じ決まりで、短い箱(2 本・3 本)だけ。結果は画面に出さず、この表にも入れない。
  python -B research_pdca/v9_maride/code/dride87_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride86_scenes as s86  # noqa: E402

sc, s70, s80, c69 = s86.sc, s86.s70, s86.s80, s86.c69
PIP, H = sc.PIP, sc.H
LENGTHS = (2, 3)
ANOTE = """# SHORT BOX (2 or 3 bars) / 短い箱(2・3 本). experiment only / not traded / AI-assumed. Entry "a" trades, no outcome columns. Same build and rules as dride86.
# Removed: same side within 6h of one of the 152 seen scenes or the dride86 scenes; same side and same entry time for 2 and 3 bars = one row (the longer box is kept). state 見送り: stop width under 3 pips."""
BNOTE = """# SHORT BOX (2 or 3 bars) / 短い箱(2・3 本). experiment only / not traded / AI-assumed. Re-entries after a stopped out. Same code as dride85 (chain). No results. BUY Bid, SELL Ask.
# s0 = 12 bars including the entry bar (dride85). s0_alt / w0_alt = 12 bars without the entry bar (as entry a); columns only, no results use them."""


def a_trades():
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    fr, ext = s70.bars(m1, old)

    def keep(q):
        _, f4, h1 = ext[q["side"]]
        c = c69.cols(dict(q, state="ok"), f4, h1, None)
        return c["h4_side"] == 1 and c["h4_slope_pips"] > 0 and c["h1_side"] == 1 and c["h1_slope_pips"] > 0

    cand = sorted([r for L in LENGTHS for s in fr for r in s80.signals(s, m1, fr[s], L) if keep(r)], key=lambda r: (r["in_utc"], r["side"], -r["L"]))
    prev = pd.read_csv(sc.TAB / "dride86_a.csv", comment="#", parse_dates=["in_utc"])
    assert len(prev) == 2
    near = lambda t, r: bool(((t.side == r["side"]) & (abs(t.in_utc - r["in_utc"]) <= 6 * H)).any())
    old_ = s86.seen()
    far1 = [r for r in cand if not near(old_, r)]
    far = [r for r in far1 if not near(prev, r)]
    rows = {}
    for r in far:  # 長い箱が先に並ぶ
        k = (r["side"], r["in_utc"])
        if k in rows:
            rows[k]["box"] += f"+{r['L']}"
        else:
            rows[k] = dict(r, box=str(r["L"]))
    rows = list(rows.values())
    count = dict(candidates={L: sum(r["L"] == L for r in cand) for L in LENGTHS}, removed_152=len(cand) - len(far1), removed_dride86=len(far1) - len(far),
                 merged_same=len(far) - len(rows), scenes=len(rows), kept={L: sum(r["L"] == L for r in rows) for L in LENGTHS})
    assert len(rows) <= 150
    for i, q in enumerate(rows):
        sg = 1 if q["side"] == "BUY" else -1
        R = sg * (q["in_price"] - q["stop"])
        Rp = round(R / PIP, 1) + 0.0
        q.update(name=f"S{i + 1:03d}", R_pips=Rp, t2=round(q["in_price"] + sg * 2 * max(R, Rp * PIP), 5), state="置ける" if Rp >= 3 else "見送り")
    return rows, m1, old, count


s86.a_trades = a_trades


def build():
    b = s86.build()
    one = {s: sc.side_px(b["m1"], s) for s in ("BUY", "SELL")}
    f5 = {s: one[s].resample("5min").agg(sc.AGG).dropna() for s in one}
    for r in b["merged"]:
        if r["state"] == "戻らない":
            continue
        sg = 1 if r["side"] == "BUY" else -1
        f, t = f5[r["side"]], r["r_in_utc"]
        i = f.index.get_loc(t - sc.FIVE)
        last = b["m1"].iloc[b["m1"].index.searchsorted(t) - 1]
        spread = last.AskClose - last.BidClose
        w = f.iloc[i - 12:i]
        r["s0_alt"] = round(float((w.Low.min() if sg > 0 else w.High.max()) - sg * spread), 5)
        r["w0_alt_pips"] = round(float(sg * (r["r_in_price"] - r["s0_alt"]) / PIP), 1)
    return b


def pictures(b):
    p = s86.pictures(b)
    for i, r in enumerate(p):
        r["no"] = f"R{i + 1:03d}"
    return p


def main():
    b = build()
    a = pd.DataFrame(b["rows"])[["name", "side", "box", "signal_utc", "in_utc", "in_price", "stop", "R_pips", "t2", "state", "line", "box_top", "box_bot"]]
    cols = ["form", "name", "src", "side", "k", "state", "a_in_utc", "r_in_utc", "r_in_price", "s0", "w0_pips", "s0_alt", "w0_alt_pips", "stop_p5", "stop_p10", "R_p5", "R_p10",
            "t2_p5", "t2_p10", "past_a_in_pips", "body5_pips", "range12_pips", "swing1", "swing2"]
    d = pd.DataFrame(b["merged"]).reindex(columns=cols)
    key = [dict(no=f"B{i + 1:03d}", name=q["name"], k=0, form="a", state=q["state"]) for i, q in enumerate(b["rows"])]
    key += [{c: r[c] for c in ("no", "name", "k", "form", "state")} for r in pictures(b)]
    for name, note, data in (("dride87_a.csv", ANOTE, a), ("dride87_scenes.csv", BNOTE, d), ("dride87_key.csv", "# 短い箱(2・3 本). picture number <-> trade. time order. no results.", pd.DataFrame(key))):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            data.to_csv(fh, index=False)
    near = a.sort_values(["side", "in_utc"]).groupby("side").in_utc.diff() <= 60 * sc.M
    x = d[d.r_in_utc.notna()]
    print("count", b["count"], "| a", len(a), a.side.value_counts().to_dict(), "| 見送り a", int((a.state == "見送り").sum()), "| within 60 min of another", int(near.sum()))
    print("re-entry rows", len(d), "| 見送り40 rows", int((d.state == "見送り40").sum()), "| R pictures", len(pictures(b)), "| s0 != s0_alt", int(((x.s0 - x.s0_alt).abs() > 1e-6).sum()), "of", len(x))


if __name__ == "__main__":
    main()
