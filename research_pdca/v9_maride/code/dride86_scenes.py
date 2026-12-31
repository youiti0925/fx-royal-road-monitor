"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりも数字も全部 AI の仮の決め方。
dride85 の形を数字を変えずに、見ていない場面で確かめる。a は dride72 / dride80 と同じ作りで箱の長さだけ 10 本・16 本。
結果は画面に出さず、この表にも入れない。
  python -B research_pdca/v9_maride/code/dride86_scenes.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride69_cols as c69  # noqa: E402
import dride70_scenes as s70  # noqa: E402
import dride80_scenes as s80  # noqa: E402
import dride85_scenes as s85  # noqa: E402

PIP, M, H = sc.PIP, sc.M, sc.H
LENGTHS = (10, 16)  # dride72 = 6、dride80 = 4・8・12 本
ANOTE = """# experiment only / not traded / AI-assumed. Entry "a" trades, no outcome columns. Same build as dride72/dride80 (daily SMA20 slope, box <= 1.0 ATR14(4h), 60m close beyond box, next 5m close, stop = last 12 5m bars, 24h spacing per side and length,
# 4h and 60m side/slope in the breakout direction); box length 10 / 16 only. Removed: same side within 6h of one of the 152 seen scenes; same side and same entry time = one row (shorter box kept). state 見送り: stop width under 3 pips."""
BNOTE = """# experiment only / not traded / AI-assumed. Re-entries after a stopped out. Same code as dride85 (chain). No results. src = box length of the a entry. BUY Bid, SELL Ask."""


def seen():
    a = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["in_utc"])
    b = pd.read_csv(sc.TAB / "dride80_scenes.csv", comment="#", parse_dates=["in_utc"])
    assert len(a) == 77 and len(b) == 75
    return pd.concat([a[["side", "in_utc"]], b[["side", "in_utc"]]])


def a_trades():
    """-> (a の行, 1 分足 main, old, 数え)"""
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    fr, ext = s70.bars(m1, old)

    def keep(q):
        _, f4, h1 = ext[q["side"]]
        c = c69.cols(dict(q, state="ok"), f4, h1, None)
        return c["h4_side"] == 1 and c["h4_slope_pips"] > 0 and c["h1_side"] == 1 and c["h1_slope_pips"] > 0

    base = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["in_utc"])
    six = {(r["side"], r["in_utc"]): r for s in fr for r in s80.signals(s, m1, fr[s], 6) if keep(r)}
    for q in base.to_dict("records"):  # 照合: 長さ 6 で 77 場面が同じ値段で出る
        r = six[(q["side"], q["in_utc"])]
        assert abs(r["in_price"] - q["in_price"]) < 1e-4 and abs(r["stop"] - q["stop"]) < 1e-4
    cand = sorted([r for L in LENGTHS for s in fr for r in s80.signals(s, m1, fr[s], L) if keep(r)], key=lambda r: (r["in_utc"], r["side"], r["L"]))
    old_ = seen()
    far = [r for r in cand if not ((old_.side == r["side"]) & (abs(old_.in_utc - r["in_utc"]) <= 6 * H)).any()]
    rows = {}
    for r in far:
        k = (r["side"], r["in_utc"])
        if k in rows:
            rows[k]["box"] += f"+{r['L']}"
        else:
            rows[k] = dict(r, box=str(r["L"]))
    rows = list(rows.values())
    count = dict(candidates=len(cand), removed_seen=len(cand) - len(far), merged_same=len(far) - len(rows), before_cap=len(rows))
    if len(rows) > 150:
        rows = [rows[i] for i in np.round(np.linspace(0, len(rows) - 1, 150)).astype(int)]
    for i, q in enumerate(rows):
        sg = 1 if q["side"] == "BUY" else -1
        R = sg * (q["in_price"] - q["stop"])
        Rp = round(R / PIP, 1) + 0.0
        q.update(name=f"N{i + 1:03d}", R_pips=Rp, t2=round(q["in_price"] + sg * 2 * max(R, Rp * PIP), 5), state="置ける" if Rp >= 3 else "見送り")
    return rows, m1, old, count


def build():
    rows, m1, old, count = a_trades()
    bars = {}
    for side in ("BUY", "SELL"):
        one = sc.side_px(m1, side)
        bars[side] = (one, one.resample("5min").agg(sc.AGG).dropna())
    a_res, stopped = [], []
    for q in rows:
        if q["state"] != "置ける":
            continue
        one = bars[q["side"]][0]
        o = sc.outcome(dict(side=q["side"], in_utc=q["in_utc"], status="ok", in_price=q["in_price"], stop=q["stop"], target=q["t2"]), one)
        end = o["out_utc"] + M
        held = one.iloc[one.index.searchsorted(q["in_utc"]):one.index.searchsorted(end)]
        width = (1 if q["side"] == "BUY" else -1) * (q["in_price"] - q["stop"]) / PIP
        a_res.append(dict(form="a", name=q["name"], src=q["L"], k=0, r_reason="time" if o["reason"] == "life_end" else o["reason"], r_pips=o["pips"], r_minutes=o["minutes"],
                          r_mfe_pips=round(o["mfe_over_R"] * width, 1), gap=int((held.index.to_series().diff() > pd.Timedelta("72h")).any())))
        if o["reason"] == "stop":
            stopped.append(pd.Series(dict(name=q["name"], src=q["L"], side=q["side"], a_in_utc=q["in_utc"], a_in_price=q["in_price"], a_stop=q["stop"], a_stop_utc=end)))
    merged, results, prior = {}, [], {}
    for q in stopped:
        for form, extra in s85.FORMS.items():
            r_rows, res = s85.chain(q, extra, m1, bars)
            results += [dict(form=form, **r) for r in res]
            prior[(q["name"], q.src, form)] = (r_rows, {r["k"]: r["stop_utc"] for r in res})
            for r in r_rows:
                key = (r["name"], r["src"], r["k"], r["state"], r.get("r_in_utc"))
                if key not in merged:
                    merged[key] = dict(form=form, **{c: r[c] for c in r if c not in ("stop", "R", "t2")})
                else:
                    merged[key]["form"] = "both"
                for c in ("stop", "R", "t2"):
                    merged[key][f"{c}_{form}"] = r.get(c)
    return dict(rows=rows, m1=m1, old=old, count=count, stopped={q["name"]: q for q in stopped}, merged=list(merged.values()), results=a_res + results, prior=prior)


def pictures(b):
    """入り直しの絵の順(時刻順)。"""
    p = [dict(r) for r in b["merged"] if r["state"] != "戻らない"]
    p.sort(key=lambda r: (r["r_in_utc"], r["name"], r["k"], r["form"]))
    for i, r in enumerate(p):
        r["no"] = f"Q{i + 1:03d}"
        for c in ("stop_p5", "stop_p10", "t2_p5", "t2_p10", "swing1", "swing2"):
            r.setdefault(c, None)
    return p


def main():
    b = build()
    a = pd.DataFrame(b["rows"])[["name", "side", "box", "signal_utc", "in_utc", "in_price", "stop", "R_pips", "t2", "state", "line", "box_top", "box_bot"]]
    cols = ["form", "name", "src", "side", "k", "state", "a_in_utc", "r_in_utc", "r_in_price", "s0", "w0_pips", "stop_p5", "stop_p10", "R_p5", "R_p10",
            "t2_p5", "t2_p10", "past_a_in_pips", "body5_pips", "range12_pips", "swing1", "swing2"]
    d = pd.DataFrame(b["merged"]).reindex(columns=cols)
    key = [dict(no=f"A{i + 1:03d}", name=q["name"], k=0, form="a", state=q["state"]) for i, q in enumerate(b["rows"])]
    key += [{c: r[c] for c in ("no", "name", "k", "form", "state")} for r in pictures(b)]
    for name, note, data in (("dride86_a.csv", ANOTE, a), ("dride86_scenes.csv", BNOTE, d), ("dride86_key.csv", "# picture number <-> trade. time order. no results.", pd.DataFrame(key))):
        with open(sc.TAB / name, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            data.to_csv(fh, index=False)
    near = a.sort_values(["side", "in_utc"]).groupby("side").in_utc.diff() <= 60 * M
    print("count", b["count"], "| a scenes", len(a), a.side.value_counts().to_dict(), "| box", a.box.value_counts().to_dict(), "| 見送り a", int((a.state == "見送り").sum()), "| within 60 min of another", int(near.sum()))
    print("re-entry rows", len(d), "| 見送り40 rows", int((d.state == "見送り40").sum()), "| Q pictures", len(pictures(b)))


if __name__ == "__main__":
    main()
