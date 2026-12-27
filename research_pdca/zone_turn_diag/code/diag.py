"""実験・後から分けただけ。Description of the existing 42 ZT-hold trades; no new rule. python -B diag.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/zone_turn/code"))
from zt import ZTWorld, M, PIP                     # noqa: E402
from pb import state                               # noqa: E402
import numpy as np, pandas as pd
sys.path.insert(0, str(ROOT / "research_pdca/scene4/code"))
from core import load_bars                         # noqa: E402

JST = pd.Timedelta("9h")
NS = np.timedelta64(1, "h")


def main():
    W = ZTWorld(); h, m, t = W.B["H4"], W.B["M15"], W.t
    assert pd.Timestamp(t[-1]) < pd.Timestamp("2024-02-01")
    T = W.trades("ZT-hold")
    old = pd.read_csv(ROOT / "research_pdca/zone_turn/tables/trades_ZT-hold.csv")
    assert len(T) == len(old) == 42 and np.allclose([x["pips"] for x in T], old.pips.values)
    d = load_bars(("D",))["D"]
    dst = state(d)
    dP = []
    for P in M["reversal"](d, 2.0):
        dP.append((sum(x[0] == "H" for x in P), sum(x[0] == "L" for x in P)))
    st4 = state(h)
    conf = [bool(P) and P[-1][3] == j for j, P in enumerate(M["reversal"](h, 2.0))]

    rows = []
    for no, x in enumerate(T, 1):
        sg, i, z, s = x["side"], x["i"], x["sig"]["z"], x["sig"]
        k = int(np.searchsorted(d["end"], t[i], side="right")) - 1          # last CLOSED daily bar
        if k < 0 or dP[k][0] < 2 or dP[k][1] < 2: ds = "marks_not_yet"
        else: ds = {1: "up", -1: "down", 0: "none"}[int(dst[k])]
        pos = np.nan
        if k >= 59:
            lo, hi = d["l"][k-59:k+1].min(), d["h"][k-59:k+1].max()
            pos = (x["entry"] - lo) / (hi - lo)
        chg = {n: (int(np.sign(d["c"][k] - d["c"][k-n])) if k >= n else np.nan) for n in (20, 60)}
        j = int(np.searchsorted(h["end"], z["t0"])); assert h["end"][j] == z["t0"] and st4[j] == sg
        a = j
        while a > 0 and st4[a-1] == sg: a -= 1
        nsw = sum(conf[a:j+1])
        je = int(np.searchsorted(h["end"], t[i], side="right")) - 1
        c = h["c"][j]
        rows.append(dict(label="実験・後から分けただけ", no=no, side="buy" if sg > 0 else "sell",
            entry_jst=str(pd.Timestamp(t[i]) + JST)[:16], pips=round(x["pips"], 1), win=bool(x["pips"] > 0),
            daily_state=ds, daily_vs_trade={"up": "with" if sg > 0 else "against", "down": "against" if sg > 0 else "with"}.get(ds, ds),
            pos60=round(float(pos), 2) if np.isfinite(pos) else np.nan,
            chg20=chg[20], chg60=chg[60],
            chg20_vs_trade="too_early" if pd.isna(chg[20]) else "with" if chg[20] == sg else "against",
            chg60_vs_trade="too_early" if pd.isna(chg[60]) else "with" if chg[60] == sg else "against",
            h4_swings_in_state=nsw, h4_swings_bin="3+" if nsw >= 3 else str(nsw),
            h4_state_at_entry="same" if st4[je] == sg else "opposite" if st4[je] == -sg else "none",
            zone_height_atr=round(abs(z["edge"] - z["far"]) / z["A"], 2),
            inside_at_creation=bool(sg * (c - z["edge"]) <= 0),
            arrival_to_entry_h=round(float((t[i] - m["start"][z["arr"]]) / NS), 2)))
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "tables/trades_with_columns.csv", index=False)

    third = lambda v: "too_early" if pd.isna(v) else "low(<0.33)" if v < 1/3 else "mid" if v <= 2/3 else "high(>0.67)"
    r["pos60_third"] = r.pos60.map(third)
    r["pos60_by_side"] = r.side + " " + r.pos60_third
    r["zone_height_bin"] = pd.cut(r.zone_height_atr, [0, 2, 3, 99], labels=["<=2", "2-3", ">3"]).astype(str)
    r["wait_bin"] = pd.cut(r.arrival_to_entry_h, [0, 4, 24, 1e9], labels=["<=4h", "4-24h", ">24h"]).astype(str)
    S = []
    for col in ["side", "daily_state", "daily_vs_trade", "pos60_third", "pos60_by_side", "chg20_vs_trade", "chg60_vs_trade",
                "h4_swings_bin", "h4_state_at_entry", "zone_height_bin", "inside_at_creation", "wait_bin"]:
        for v, g in r.groupby(col, sort=True):
            y1 = g.entry_jst < "2023-02-01"
            S.append(dict(label="実験・後から分けただけ", column=col, value=v, count=len(g), wins=int(g.win.sum()), losses=int((~g.win).sum()),
                          pips=round(g.pips.sum()), yen=round(g.pips.sum() * 100), median_pips=round(g.pips.median()),
                          pips_without_best=round(g.pips.sum() - g.pips.max()), pips_y1=round(g.pips[y1].sum()), pips_y2=round(g.pips[~y1].sum())))
    S = pd.DataFrame(S); S.to_csv(OUT / "tables/splits.csv", index=False)
    print(S.drop(columns="label").to_string(index=False))
    print("medians height", r.zone_height_atr.median(), "wait_h", r.arrival_to_entry_h.median(), "swings", r.h4_swings_in_state.value_counts().to_dict())
    print(r[r.no.isin([1, 19, 20, 21])].T.to_string())

    # ---- big legs (hindsight marks A) ----
    for P in M["reversal"](h, 3.0): pass
    skipped = W.skipped

    def minute(q, typ):
        lo, hi = np.searchsorted(t, h["start"][q]), np.searchsorted(t, h["end"][q])
        return int(lo + (np.argmax(W.bh[lo:hi]) if typ == "H" else np.argmin(W.bl[lo:hi])))
    L = []
    for p, q in zip(P, P[1:]):
        sg = 1 if p[0] == "L" else -1
        A = h["a"][p[1]]
        if not np.isfinite(A) or abs(q[2] - p[2]) < 4 * A: continue
        i0, i1 = minute(p[1], p[0]), minute(q[1], q[0])
        over = [(n, x) for n, x in enumerate(T, 1) if x["side"] == sg and x["i"] < i1 and x["j"] > i0]
        seg = []
        for n, x in over:
            a, pa = (x["i"], x["entry"]) if x["i"] > i0 else (i0, p[2])
            b, pb_ = (x["j"], x["exit"]) if x["j"] < i1 else (i1, q[2])
            seg.append((a, b, pa, pb_, n, sg * (pb_ - pa) / PIP))
        union = []
        for a, b, pa, pb_, *_ in sorted(seg):
            if union and a <= union[-1][1]:
                if b > union[-1][1]: union[-1][1], union[-1][3] = b, pb_
            else: union.append([a, b, pa, pb_])
        got = sum(sg * (u[3] - u[2]) for u in union) / PIP
        t0, t1 = t[i0], t[i1]
        zs = [z for z in W.zones if z["side"] == sg and z["t0"] < t1 and (z["t1"] is None or z["t1"] > t0)]
        j0, j1 = p[1], q[1] + 1
        pct = {k: round(100 * float((st4[j0:j1] == v).mean())) for k, v in (("same", sg), ("opp", -sg), ("none", 0))}
        sk = pd.Series([x["why"] for x in skipped if x["side"] == sg and t0 <= x["t"] < t1], dtype=object).value_counts().to_dict()
        reached = [z for z in zs if z["arr"] is not None and m["start"][z["arr"]] < t1]
        if over: why = ""
        elif any(not z["entered"] for z in reached): why = "reached_no_m15_turn"
        elif reached: why = "zone_used_before_leg"
        elif zs: why = "zone_never_reached"
        elif pct["opp"] > 50: why = "state_opposite"
        else: why = "no_zone"
        L.append(dict(label="実験・後から分けただけ", leg=len(L) + 1, side="up" if sg > 0 else "down",
            start_jst=str(pd.Timestamp(t0) + JST)[:10], end_jst=str(pd.Timestamp(t1) + JST)[:10], from_price=p[2], to_price=q[2],
            pips=round(abs(q[2] - p[2]) / PIP), atr=round(abs(q[2] - p[2]) / A, 1),
            trades_open=" ".join(f"#{n}({v:+.0f})" for *_, n, v in seg), captured_pips=round(got), captured_sum_overlap=round(sum(s[5] for s in seg)),
            why_no_trade=why, zones_alive=len(zs), zones_reached=len(reached), h4_same_pct=pct["same"], h4_opp_pct=pct["opp"], h4_none_pct=pct["none"],
            skipped=";".join(f"{k}:{v}" for k, v in sk.items()), i0=i0, i1=i1))
    L = pd.DataFrame(L)
    L.drop(columns=["i0", "i1"]).to_csv(OUT / "tables/big_legs.csv", index=False)
    print(L.drop(columns=["label", "i0", "i1"]).to_string(index=False))
    opened = L[L.trades_open != ""]
    print("legs", len(L), "available", L.pips.sum(), "captured", L.captured_pips.sum(), "captured(overlap sum)", L.captured_sum_overlap.sum(),
          "| trade open", len(opened), "avail", opened.pips.sum(), "| captured>0", int((L.captured_pips > 0).sum()), "avail", L[L.captured_pips > 0].pips.sum(),
          "plus", L.captured_pips.clip(lower=0).sum(), "minus", L.captured_pips.clip(upper=0).sum())
    for s in ("up", "down"):
        g = L[L.side == s]; print(s, len(g), g.pips.sum(), g.captured_pips.sum())
    print(L[L.trades_open == ""].groupby("why_no_trade").pips.agg(["count", "sum"]))
    print("first mark", pd.Timestamp(h["start"][P[0][1]]), "last mark", pd.Timestamp(h["start"][P[-1][1]]), P[-1][0], P[-1][2], "last close", h["c"][-1])
    print("daily bars", len(d["c"]), "first state-capable", pd.Timestamp(d["end"][next(i for i, v in enumerate(dP) if v[0] >= 2 and v[1] >= 2)]), "60th", pd.Timestamp(d["end"][59]))
    return W, d, T, L


if __name__ == "__main__":
    main()
