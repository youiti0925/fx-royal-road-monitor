from judge import *
f = (T.G1_both == "with").astype(int) + (T.G2 == "with") + (T.G3_broke == "yes") + (T.G3_room == "room") + (T.G4_line == "supports") + (T.G5 == "with") + (T.G8 == "clear")
print("G9 column equals the sum of the seven flags:", (f == T.G9).all(), len(T))
e = pd.read_csv(ROOT/"owner_inputs/history_events_long.csv")
e["ts"] = pd.to_datetime(e.ts_utc, utc=True).dt.tz_localize(None)
def ev(r):
    if r.signal_close < pd.Timestamp("2024-03-01"): return "unknown"
    x = e[e.currency.isin([r.pair[:3], r.pair[3:]])].ts
    return "yes" if ((x > r.signal_close) & (x <= r.signal_close + pd.Timedelta(hours=4))).any() else "no"
mine = T.apply(ev, axis=1)
print("G8_event own:", (mine == T.G8_event).sum(), "/", len(T))
print("G8 composite consistent:", ((T.G8 == "blocked") == ((T.G8_round == "blocked") | (T.G8_event == "yes"))).all())
print("G1_both consistent:", ((T.G1_both == "with") == ((T.G1_h4 == "with") & (T.G1_d1 == "with"))).all())
# confluence table for the audited pairs using the judge's own G1/G3/G5/G2 values
for p in ("AUDUSD", "USDJPY", "EURUSD"):
    try: A = pd.read_csv(f"audit_{p}.csv", parse_dates=["signal_close"])
    except FileNotFoundError: continue
    o = T[(T.pair == p) & (T.rule == "original")].merge(A, on="signal_close", suffixes=("", "_j"))
    g9 = (o.G1_both_j == "with").astype(int) + (o.G2_j == "with") + (o.G3_broke_j == "yes") + (o.G3_room_j == "room") + (o.G4_line == "supports") + (o.G5_j == "with") + ((o.G8_round_j == "clear") & (o.G8_event != "yes"))
    print(p, "own G9 == operator G9:", (g9 == o.G9).sum(), "/", len(o))
    o["g9j"] = g9
    for per in ("TRAIN", "TEST", "LATE"):
        x = o[o.period == per]
        print("  ", per, " | ".join(f"{lab}: {len(y)} {100*y.win.mean():.0f}% {y.R.mean():+.3f}" if len(y) else f"{lab}: 0" for lab, y in ((lab, x[x.g9j.between(lo, hi)]) for lab, lo, hi in (("0-1", 0, 1), ("2", 2, 2), ("3", 3, 3), ("4", 4, 4), ("5+", 5, 9)))))
