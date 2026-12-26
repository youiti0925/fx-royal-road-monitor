"""Thin adapter: feed our 1-minute BID data (as H1 + 15m bars) to the EARLIER APP (test_rr),
run its own pipeline unmodified, and save its own SVG charts.
Run: PYTHONDONTWRITEBYTECODE=1 python run_oldapp.py
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

OLD = Path("/home/user/youiti0925/test_rr")
ROOT = Path("/home/user/fx-royal-road-monitor")
sys.dont_write_bytecode = True
sys.path.insert(0, str(OLD))

from src.fx.backtest_engine import run_engine_backtest  # noqa: E402
from src.fx.visual_audit import (  # noqa: E402
    build_visual_audit_payload,
    render_visual_audit_mobile_single_file,
)

RAW = ROOT / "data" / "ohlc" / "fxcm_m1"
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
CHARTS = ROOT / "docs" / "research" / "oldapp_charts"

PAIRS = ["EURUSD", "USDJPY", "GBPUSD"]
# Fixed rule (not chosen by result): first Tuesday of every 7th month from 2022-03, 13:00 UTC.
MONTHS = ["2022-03", "2022-10", "2023-05", "2023-12", "2024-07", "2025-02", "2025-09", "2026-04"]
# Charts: 560 H1 bars. The app's renderer uses bar width max(2px, 1120px / n), so above 560 bars the newest
# candles fall off the right edge, and above 600 bars its trendline x coordinates no longer match the drawn bars.
CHART_BARS = 560
ALT_HISTORY_DAYS = 180  # the app's default backtest period for 1h; decision text only, for comparison


def moment(month: str) -> pd.Timestamp:
    first = pd.Timestamp(month + "-01")
    day = first + pd.Timedelta(days=(1 - first.weekday()) % 7)
    return (day + pd.Timedelta(hours=13)).tz_localize("UTC")


def load_m1(pair: str) -> pd.DataFrame:
    parts = []
    for f in sorted(RAW.glob(f"{pair}_m1_*.csv.gz")):
        d = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f", utc=True)
        parts.append(d)
    d = pd.concat(parts).dropna().sort_index()
    d = d[~d.index.duplicated()]
    d.columns = ["open", "high", "low", "close"]
    d["volume"] = 1
    return d


def resample(m1: pd.DataFrame, rule: str) -> pd.DataFrame:
    return m1.resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    ).dropna()


def engine(sym: str, h1: pd.DataFrame, m15: pd.DataFrame):
    # warmup = len-1: the app's engine evaluates exactly the last completed H1 bar.
    res = run_engine_backtest(
        h1, sym, interval="1h", warmup=len(h1) - 1,
        decision_profile="royal_road_decision_v2_integrated",
        integrated_mode="integrated_balanced",
        df_lower_tf=m15, lower_tf_interval="15m",
        compute_future_outcome=False, data_source="fxcm_m1_bid",
    )
    return res


def summarise(res) -> dict:
    """Collect the app's own verdict text from its own trace (nothing is recomputed here)."""
    trace = res.decision_traces[-1]
    d = trace.to_dict()
    v2 = trace.royal_road_decision_v2.to_dict()
    ig = v2.get("integrated_decision") or {}
    ax = {a["axis"]: a for a in ig.get("axes") or []}
    best = (v2.get("wave_shape_review") or {}).get("best_pattern") or {}
    ep = v2.get("entry_plan") or {}
    bq = v2.get("breakout_quality_gate") or {}
    htf = next((d[k] for k in d if "higher" in k and isinstance(d[k], dict)), {})
    return {
        "htf_trend": htf.get("trend"), "htf_rule": htf.get("source_interval"),
        "dow": ax.get("dow_structure", {}).get("reason_ja"),
        "pattern": [best.get("human_label"), best.get("kind"), best.get("scale"), best.get("status"), best.get("side_bias")],
        "wave_lines": [[x.get("id"), x.get("price")] for x in v2.get("wave_derived_lines") or []],
        "structural_lines": [[x.get("id"), x.get("role"), x.get("price")] for x in (v2.get("structural_lines") or {}).get("lines") or []],
        "sr_zones": len((v2.get("support_resistance_v2") or {}).get("selected_level_zones_top5") or []),
        "trendlines": len((v2.get("trendline_context") or {}).get("selected_trendlines_top3") or []),
        "entry_plan": {k: ep.get(k) for k in ("entry_status", "side", "entry_price", "stop_price", "target_price", "rr", "reason_ja", "what_to_wait_for_ja")},
        "bq": [bq.get("status"), bq.get("trend_alignment_status")],
        "action": ig.get("action") or v2.get("action"), "label": ig.get("label"),
        "side_bias": ig.get("side_bias"), "block_reasons": ig.get("block_reasons") or v2.get("block_reasons"),
        "explanation_ja": ig.get("explanation_ja"),
    }


def run_one(pair: str, m1: pd.DataFrame, t: pd.Timestamp) -> dict:
    past = m1[(m1.index < t) & (m1.index >= t - pd.Timedelta(days=ALT_HISTORY_DAYS))]
    h1_long = resample(past, "1h")
    m15_long = resample(past, "15min")
    h1 = h1_long.iloc[-CHART_BARS:]
    m15 = m15_long[m15_long.index >= h1.index[0]]
    sym = f"{pair}=X"
    res = engine(sym, h1, m15)
    cid = f"{pair}_{t.strftime('%Y%m%d_%H%M')}"
    html = OUT / f"{cid}.html"
    meta = render_visual_audit_mobile_single_file(
        traces=res.decision_traces, df_by_symbol={sym: h1},
        df_lower_by_symbol={sym: m15}, out_path=html, max_cases=1,
        title=f"test_rr visual audit — {pair} {t:%Y-%m-%d %H:%M} UTC",
    )
    trace = res.decision_traces[-1]
    payload = build_visual_audit_payload(trace=trace, df=h1)
    (OUT / f"{cid}.payload.json").write_text(json.dumps(payload, indent=1, default=str, ensure_ascii=False))
    v2 = trace.royal_road_decision_v2.to_dict()
    (OUT / f"{cid}.decision.json").write_text(json.dumps(v2, indent=1, default=str, ensure_ascii=False))
    text = html.read_text()
    svgs = re.findall(r"<svg\b.*?</svg>", text, flags=re.S)
    names = []
    for old in CHARTS.glob(f"{cid}_*"):
        old.unlink()
    for s in svgs:
        kind = "main" if "main-candle-chart" in s[:400] else "wave"
        name = f"{cid}_{kind}.svg"
        if name in names:
            continue
        (CHARTS / name).write_text("<?xml version='1.0' encoding='UTF-8'?>\n" + s)
        names.append(name)
    for n in names:
        w, hgt = re.search(r"viewBox=['\"]0 0 (\d+) (\d+)", (CHARTS / n).read_text()).groups()
        png = CHARTS / n.replace(".svg", ".png")
        subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=2", f"--window-size={w},{hgt}",
                        f"--screenshot={png}", f"file://{CHARTS / n}"], check=True, capture_output=True)
    return {"id": cid, "pair": pair, "t": str(t), "bars_h1": len(h1), "bars_long": len(h1_long),
            "last_close": float(h1.close.iloc[-1]), "svgs": names, "n_cases": meta["n_cases"],
            "verdict": summarise(res), "verdict_180d": summarise(engine(sym, h1_long, m15_long))}


def main() -> None:
    only = sys.argv[1:]
    rows = []
    for pair in PAIRS:
        m1 = load_m1(pair)
        for mo in MONTHS:
            t = moment(mo)
            if only and f"{pair}_{mo}" not in only:
                continue
            t0 = time.time()
            r = run_one(pair, m1, t)
            r["sec"] = round(time.time() - t0, 1)
            print(r["id"], r["sec"], r["svgs"], r["verdict"]["htf_trend"], r["verdict"]["action"], flush=True)
            rows.append(r)
    if not only:
        (OUT / "index.json").write_text(json.dumps(rows, indent=1, default=str))


if __name__ == "__main__":
    main()
