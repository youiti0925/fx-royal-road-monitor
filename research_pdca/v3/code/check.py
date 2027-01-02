"""python -B check.py : re-test every entry against the raw minutes (no outcomes). F1, F2, F3, F4/K56, ask for buys / bid for sells."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v3                                                  # noqa: E402
from v3 import np, pd, JST, Z                              # noqa: E402

m1 = v3.v2.load()
a = pd.read_csv(HERE / "tables/orders.csv", comment="#")
a = a[a["drop"].isna()]
m = m1.set_index("t")
g = m.resample("5min").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
res = dict(entries=len(a), minute_price_ok=0, sign_bar_colour_ok=0, sign_touch_zone_ok=0, close_back_ok=0, entry_in_zone=0, stop_beyond_zone=0,
           target_beyond_entry=0, rr_ge_2=0)
for r in a.itertuples():
    sg = 1 if r.side == "buy" else -1
    t = pd.Timestamp(r.time_jst) - JST
    x = m.loc[t]
    res["minute_price_ok"] += abs((x.AskOpen if sg > 0 else x.BidOpen) - r.entry) < 6e-4
    b = g[g.index + pd.Timedelta("5min") <= t].iloc[-1]                 # the sign bar = last closed M5 bar
    res["sign_bar_colour_ok"] += sg * (b.BidClose - b.BidOpen) > 0
    ext = b.BidLow if sg > 0 else b.BidHigh
    res["sign_touch_zone_ok"] += abs(ext - r.line) <= Z + 6e-4
    res["close_back_ok"] += sg * (b.BidClose - r.line) > -6e-4
    res["entry_in_zone"] += abs(r.entry - r.line) <= Z + 6e-4
    res["stop_beyond_zone"] += sg * (r.line - sg * Z - r.stop) > 0
    res["target_beyond_entry"] += sg * (r.target1 - r.entry) > 0
    res["rr_ge_2"] += r.rr >= 2
print(res)
with open(HERE / "tables/rule_check.csv", "w", encoding="utf-8") as f:
    f.write(f"# {v3.BANNER}\n# 実験。結果なし。\n"); pd.DataFrame([res]).to_csv(f, index=False)
