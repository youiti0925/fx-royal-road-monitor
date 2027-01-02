"""Compare with reference lists. Result columns are never loaded."""
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[2]
T = R / "repro_blind2" / "tables"
fr = {"H1>M15": "1h", "H4>M15": "4h"}

def cmp(name, ref):
    me = pd.read_csv(T / f"trades_{name}.csv", parse_dates=["signal_time", "touch_end", "visit_end"])
    me["s"] = me.side.map({"buy": 1, "sell": -1})
    m = me.merge(ref, left_on=["signal_time", "s"], right_on=["time", "side_r"], how="outer", indicator=True, suffixes=("", "_ref"))
    both = m[m._merge == "both"]
    print(name, "ref", len(ref), "mine", len(me), "matched", len(both), "missing", (m._merge == "right_only").sum(),
          "extra", (m._merge == "left_only").sum(), "frame same", (both.frame == both.frame_ref).sum())
    return both

for name, f in (("P1", "y1"), ("P2", "y2")):
    z = pd.read_csv(R / f"zone_year2/tables/trades_{f}.csv", usecols=["row", "exit", "cost", "time", "ladder", "side"], parse_dates=["time"])
    z = z[z.row == "E2 push s786"][["time", "side", "ladder"]].drop_duplicates()
    cmp(name, pd.DataFrame(dict(time=z.time, side_r=z.side, frame_ref=z.ladder.map(fr))))

c = pd.read_csv(R / "confirm_2024/tables/trades.csv", parse_dates=["time", "start", "end"],
                usecols=["row", "reading", "lad", "s", "time", "start", "end", "close", "stop", "target", "wstart", "wtop", "entry"])
c = c[c.row == "main"]
for delay, key in ((1, "main reading"), (0, "reference")):
    x = c[c.reading.str.startswith(key)]
    ref = x.rename(columns={"s": "side_r", "stop": "stop_ref", "target": "target_ref", "entry": "entry_ref"}).assign(frame_ref=x.lad.map(fr))
    b = cmp("P3", ref)
    for a, r in (("stop", "stop_ref"), ("target", "target_ref"), (f"entry_d{delay}", "entry_ref"),
                 ("wave_start", "wstart"), ("wave_end", "wtop"), ("signal_close", "close")):
        print(f"  d{delay} {a}: identical {((b[a]-b[r]).abs() < 1e-9).sum()}/{len(b)}, max diff {(b[a]-b[r]).abs().max():.2e}")
    print("  touch_end", (b.touch_end == b.start).sum(), "visit_end", (b.visit_end == b.end).sum())

# rounding check: reference file has 3 decimals
me = pd.read_csv(T / "trades_P3.csv", parse_dates=["signal_time"])
x = c[c.reading.str.startswith("main reading")]
x = pd.read_csv(R / "confirm_2024/tables/trades.csv", usecols=["row", "reading", "time", "close", "stop", "target", "stop_pips", "target_pips"], parse_dates=["time"])
x = x[(x.row == "main") & x.reading.str.startswith("main reading")]
b = me.merge(x, left_on="signal_time", right_on="time", suffixes=("", "_ref"))
for k in ("stop", "target"):
    print(k, "equal after round(3):", ((b[k].round(3) - b[k + "_ref"]).abs() < 1e-9).sum(), "/", len(b))
    print(k, "_pips max diff (from unrounded):", ((abs(b[k] - b.signal_close) / 0.01) - b[k + "_pips"]).abs().max())
