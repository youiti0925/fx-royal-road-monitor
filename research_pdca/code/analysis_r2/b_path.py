"""Round 2 (b): path analysis (MAE/MFE, speed, exits) on the current rule sets, TRAIN only."""
from common2 import *
mkt = train_market(); ctx = Context(mkt)
def prof(tr, name):
    print(f"\n=== {name}: n={len(tr)} meanR={tr.R.mean():+.3f} win%={(tr.R>0).mean()*100:.1f} exits={tr.exit_reason.value_counts().to_dict()}")
    st = tr[tr.exit_reason == "stop"]; wn = tr[tr.R > 0]
    print("stopped trades: MFE (R) before the stop  quantiles 25/50/75/90:", st.post_mfe_R.quantile([.25, .5, .75, .9]).round(2).tolist(),
          "| share that had reached +0.5R / +1R first:", round((st.post_mfe_R >= .5).mean(), 2), round((st.post_mfe_R >= 1).mean(), 2))
    print("stopped trades: minutes to the stop quantiles 25/50/75:", st.post_min_in_trade.quantile([.25, .5, .75]).tolist())
    print("winners: MAE (R) quantiles 50/75/90:", wn.post_mae_R.quantile([.5, .75, .9]).round(2).tolist(), "| minutes in trade 25/50/75:", wn.post_min_in_trade.quantile([.25, .5, .75]).tolist())
    # after-stop: did the stopped trades 'turn' afterwards?  price at stop -> would the ORIGINAL target have been hit before the deadline with a 1.5x / 2x wider stop
    for mult in (1.5, 2.0, 3.0):
        hit = 0
        for t in st.itertuples(index=False):
            risk = t.side * (t.entry - t.stop)
            k, px, why = mkt.run(int(t.i_entry), int(t.side), t.entry - t.side * mult * risk, t.target, t.deadline)
            hit += why == "target"
        print(f"   stopped trades whose target would have been reached with a {mult}x wider stop: {hit}/{len(st)} = {hit/len(st):.2f}")
    # state of the trade after N minutes (open profit in R at the exit-side open) vs final result of trades still open
    print("speed: open profit after N minutes (trades still open then) -> final R of the ORIGINAL rule")
    rows = []
    for N in (15, 30, 60, 120, 240):
        st_ = []
        for t in tr.itertuples(index=False):
            i = int(t.i_entry); j = int(np.searchsorted(mkt.ts, mkt.ts[i] + np.timedelta64(N, "m")))
            if j > t.i_exit or j >= len(mkt.ts): continue
            px = mkt.bo[j] if t.side > 0 else mkt.ao[j]
            st_.append((t.side * (px - t.entry) / PIP / t.risk_pips, t.R, t.entry_time.year))
        a = pd.DataFrame(st_, columns=["open", "final", "year"])
        for lab, m in (("open < -0.5R", a.open < -.5), ("-0.5..-0.25", (a.open >= -.5) & (a.open < -.25)), ("-0.25..0", (a.open >= -.25) & (a.open < 0)), ("0..0.25", (a.open >= 0) & (a.open < .25)), ("0.25..0.5", (a.open >= .25) & (a.open < .5)), (">= 0.5R", a.open >= .5)):
            g = a[m]
            if len(g): rows.append({"N": N, "state": lab, "n": len(g), "win%": (g.final > 0).mean() * 100, "finalR": g.final.mean(), "open_now": g.open.mean(),
                                    "edge_of_holding": (g.final - g.open).mean(), "hold22": (g.final - g.open)[g.year == 2022].mean(), "hold23": (g.final - g.open)[g.year == 2023].mean()})
    show(rows)

sw = current(mkt, ctx, "SWEEP"); prof(sw, "SWEEP + R1-S1")
rows = [apply(mkt, sw, "as is")[0]]
for k in (0.75, 1.0, 1.5, 2.0):
    rows.append(apply(mkt, sw, f"target = nearer of midpoint and {k}R", per=lambda t, k=k: dict(target=t.entry + t.side * min(abs(t.target - t.entry), k * t.risk_pips * PIP)))[0])
for k in (1.0, 1.5):
    rows.append(apply(mkt, sw, f"target fixed {k}R", per=lambda t, k=k: dict(target=t.entry + t.side * k * t.risk_pips * PIP))[0])
for be in (0.5, 0.75, 1.0):
    rows.append(apply(mkt, sw, f"stop to entry after +{be}R", be_at=be)[0])
for N, x in ((30, 0), (60, 0), (120, 0), (240, 0), (60, -0.5), (120, -0.5), (240, -0.25), (120, 0.25), (240, 0.25)):
    rows.append(apply(mkt, sw, f"leave at minute {N} if open profit < {x}R", time_stop=(N, x))[0])
for hh in (17, 20, 21):
    rows.append(apply(mkt, sw, f"exit at {hh}:00 UTC same day", per=lambda t, hh=hh: dict(deadline=max(t.entry_time.normalize() + hh * H, t.entry_time + pd.Timedelta(minutes=1))))[0])
for h_ in (4, 8, 12):
    rows.append(apply(mkt, sw, f"timeout {h_}h", per=lambda t, h_=h_: dict(deadline=t.entry_time + h_ * H))[0])
rows.append(apply(mkt, sw, "target min(mid,1R) + exit 21:00", per=lambda t: dict(target=t.entry + t.side * min(abs(t.target - t.entry), t.risk_pips * PIP), deadline=max(t.entry_time.normalize() + 21 * H, t.entry_time + pd.Timedelta(minutes=1))))[0])
print("\nSWEEP exit variants (TRAIN, cost 0.3)"); show(rows)

ob = current(mkt, ctx, "ORB"); prof(ob, "ORB + R1-O2")
rows = [apply(mkt, ob, "as is")[0]]
for k in (0.5, 0.75, 1.25, 1.5, 2.0):
    rows.append(apply(mkt, ob, f"target {k}R", per=lambda t, k=k: dict(target=t.entry + t.side * k * t.risk_pips * PIP))[0])
for be in (0.5, 0.75):
    rows.append(apply(mkt, ob, f"stop to entry after +{be}R", be_at=be)[0])
for N, x in ((30, 0), (60, 0), (120, 0), (60, -0.5), (120, -0.5), (120, 0.25), (180, 0)):
    rows.append(apply(mkt, ob, f"leave at minute {N} if open profit < {x}R", time_stop=(N, x))[0])
for hh in (13, 14, 15, 18, 20):
    rows.append(apply(mkt, ob, f"exit at {hh}:00 UTC", per=lambda t, hh=hh: dict(deadline=t.entry_time.normalize() + hh * H))[0])
print("\nORB exit variants (TRAIN, cost 0.3)"); show(rows)
