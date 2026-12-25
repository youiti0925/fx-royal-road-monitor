"""数の表。勝ち負け・その後の値動きは計算しない。  python tab34.py"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import s34 as Q

Z, R = Q.Z, Q.R
MON = pd.period_range("2022-01", "2025-06", freq="M")
D = {n: pd.read_pickle(Q.SCR / f"rows_{n}.pkl") for n in ("S1", "S6", "S2", "S4")}

parts = []
for y in (2022, 2023, 2024, 2025):
    d = pd.read_csv(Z.REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidClose", "AskClose"])
    d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    parts.append(d[(d.t >= "2022-01-01") & (d.t < "2025-07-01")])
ask = pd.concat(parts).sort_values("t")
AT, SPR = ask.t.values, ((ask.AskClose - ask.BidClose) * 100).values


def spread(times):
    return SPR[np.searchsorted(AT, pd.to_datetime(times).values) - 1]


def pick(lads, key, kind, req=None, var=None):
    rows = []
    for n in lads:
        rows += Q.at_target(D[n]["var"][var] if var else D[n][key], kind)
    if req is not None:
        rows = [r for r in rows if Q.required(r, r["f"], **req)]
    return rows


def entries(lads, kind, req, wait, retest, var=None):
    return Q.select(D, lads, kind, req, wait, retest, var)


def stat(step, up, target, d):
    o = dict(step=step, upper=up, target=target, scenes=len(d))
    if not len(d):
        o.update(pullbacks=0, breaks=0, returns=0, per_month=0, per_year=0, zero_months=42, buy=0, sell=0,
                 stop_med=None, target_med=None, spread_over10pct=0)
        return o
    share = spread(d.time) / d.stop_pips.values
    o.update(pullbacks=len(set(zip(d.side, d.start_p, d.pull_end))), breaks=int((d.etype == "抜け").sum()),
             returns=int((d.etype == "戻り").sum()), per_month=round(len(d) / 42, 2), per_year=round(len(d) / 3.5, 1),
             zero_months=42 - pd.to_datetime(d.time).dt.to_period("M").nunique(), buy=int((d.side == "long").sum()),
             sell=int((d.side == "short").sum()), stop_med=round(float(d.stop_pips.median()), 1),
             target_med=round(float(d.target_pips.median()), 1), spread_over10pct=int((share > 0.1).sum()),
             spread_share_med_pct=round(100 * float(np.median(share)), 1), stop_under5=int((d.stop_pips < 5).sum()))
    return o


def table(lads):
    out = []
    for kind, tn in (("wave", "波の端"), ("swing", "手前の1時間足の山")):
        # 必須を掛ける前
        out.append(stat("前: 抜けだけ(32回目の形)", "逆でない", tn, entries(lads, kind, None, False, False)))
        out.append(stat("前: 戻りだけ", "逆でない", tn, Q.both(pick(lads, "ret", kind))))
        out.append(stat("前: 抜け+戻り", "逆でない", tn, entries(lads, kind, None, False, True)))
        for same, up in ((True, "4時間足も同じ向き"), (False, "逆でない")):
            h1, al = dict(h4same=same, lines="h1"), dict(h4same=same, lines="all")
            for wait, w in ((True, "次の足を待つ"), (False, "待たない")):
                out.append(stat(f"必須: 抜けだけ・線は1時間足 ({w})", up, tn, entries(lads, kind, h1, wait, False)))
                out.append(stat(f"必須: 4時間足・15分足の線も足す ({w})", up, tn, entries(lads, kind, al, wait, False)))
                out.append(stat(f"必須: 戻りを足す ({w})", up, tn, entries(lads, kind, h1, wait, True)))
                out.append(stat(f"必須: 全部(線+戻り+損切り済みは消す) ({w})", up, tn, entries(lads, kind, al, wait, True)))
    return pd.DataFrame(out)


if __name__ == "__main__":
    # ---- 1. 108 と点検役の読みの作り直し(round32 の行から)
    K = Z.Book(Q.Z.load()[0], Q.Z.load()[1])
    rows3 = K.rows(Z.BASE32, 3)
    main108 = Z.choose(rows3)
    old = pd.read_csv(Z.ROOT / "round32/scenes_MAIN.csv", encoding="utf-8-sig")
    assert len(main108) == len(old) == 108 and list(main108.time) == list(old.time) and np.allclose(main108.entry, old.entry)
    mine = entries(Q.MAIN, "wave", None, False, False)
    assert len(mine) == 108 and sorted(zip(mine.time, mine.side)) == sorted(zip(main108.time, main108.side)), len(mine)
    C = Q.Ctx(K)
    F = [C.fair(r) for r in rows3]
    nx = [C.next_bar(r) for r in rows3]
    NF = [C.fair(r) if r else None for r in nx]
    k50 = lambda f, same: f["line_all"] and f["pa_all"] and f["h1"] == 1 and (f["h4"] == 1 if same else f["h4"] != -1)
    k27 = lambda f, same: f["bu"] and (f["h4"] == 1 or not same)
    n = lambda rs: len(Z.choose(rs))
    rep = [("32回目の作り(108)", 108, 108)]
    for same, v in ((True, (55, 54, 20, 13)), (False, (96, 94, 31, 18))):
        up = "4時間足も同じ" if same else "逆でない"
        allf = lambda r, f: Q.required(dict(r, etype="抜け"), f, same)
        rep += [(f"K27だけ {up}", n([r for r, f in zip(rows3, F) if k27(f, same)]), v[0]),
                (f"K50だけ {up}", n([r for r, f in zip(rows3, F) if k50(f, same)]), v[1]),
                (f"必須全部・待たない {up}", n([r for r, f in zip(rows3, F) if allf(r, f)]), v[2]),
                (f"必須全部・待つ {up}", n([r for r, f in zip(nx, NF) if r and allf(r, f)]), v[3])]
    rep += [("K28だけ", n([r for r in nx if r]), 64), ("K30だけ(1・4時間足・15分足の線)", n([r for r, f in zip(rows3, F) if f["axes_all"] >= 2]), 74)]
    rep = pd.DataFrame(rep, columns=["what", "got", "checker"])
    rep.to_csv(Q.OUT / "reproduce.csv", index=False, encoding="utf-8-sig")
    print(rep.to_string(index=False))
    # K30: 線を探す足ごと
    k30 = pd.DataFrame([dict(lines=lab, scenes_K30only=n([r for r, f in zip(rows3, F) if f[f"axes_{k}"] >= 2]),
                             axis_c_rows=int(sum(f[f"axes_{k}"] - f["axis_a"] - f["axis_b"] for f in F)), rows=len(rows3))
                        for k, lab in (("h1", "1時間足だけ"), ("h14", "1時間足+4時間足"), ("h115", "1時間足+15分足"), ("all", "3つとも"))])
    k30.to_csv(Q.OUT / "k30_lines.csv", index=False, encoding="utf-8-sig")
    print(k30.to_string(index=False))
    # ---- 6. 段の表
    for name, lads in (("steps_main", Q.MAIN), ("steps_m1", ("S4",)), ("steps_m30m5", ("S2",))):
        t = table(lads)
        t.to_csv(Q.OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(name)
        print(t[["step", "upper", "target", "scenes", "pullbacks", "breaks", "returns", "per_month", "zero_months", "buy", "sell",
                 "stop_med", "target_med", "spread_over10pct"]].to_string(index=False))
    # 損切りが先に付いた戻り / 戻りの読みを変えた場合 / 理想の点
    sens = []
    for lads, ln in ((Q.MAIN, "主"), (("S4",), "1分足"), (("S2",), "30分+5分")):
        for same, up in ((True, "4時間足も同じ"), (False, "逆でない")):
            al = dict(h4same=same, lines="all")
            for var, lab in ((None, "元の読み"), ("t0.0_close", "線に触れた時だけ(幅0)"), ("t0.5_close", "幅ATR×0.5"),
                             ("t0.3_high", "返し=前の足の高値を超えて閉じる"), ("k27", "戻りにもK27を掛ける")):
                req = dict(al, k27_retest=var == "k27")
                v = None if var in (None, "k27") else var
                sens.append(dict(ladder=ln, upper=up, reading=lab, returns_required=len(Q.once(pick(lads, "ret", "wave", req, v))),
                                 returns_before=len(Q.once(pick(lads, "ret", "wave", None, v)))))
    s = pd.DataFrame(sens)
    s.to_csv(Q.OUT / "retest_readings.csv", index=False, encoding="utf-8-sig")
    print(s.to_string(index=False))
    for k, v in D.items():
        print(k, "break events", v["n_break_events"], "retest candidates", v["n_retest_events"], "dead", len(v["dead"]))
    # 場面の一覧
    for nm, lads in (("main", Q.MAIN), ("m1", ("S4",)), ("m30m5", ("S2",))):
        for same, up in ((True, "4hsame"), (False, "4hnotopp")):
            for kind in ("wave", "swing"):
                d = entries(lads, kind, dict(h4same=same, lines="all"), True, True)
                Q.table_out(d).to_csv(Q.OUT / f"scenes_{nm}_{up}_{kind}.csv", index=False, encoding="utf-8-sig")
    main = entries(Q.MAIN, "wave", dict(h4same=True, lines="all"), True, True)
    m = pd.DataFrame({k: pd.to_datetime(d.time).dt.to_period("M").value_counts().reindex(MON, fill_value=0) for k, d in (
        ("前の108", mine), ("必須全部_4h同じ", main), ("必須全部_逆でない", entries(Q.MAIN, "wave", dict(h4same=False, lines="all"), True, True)),
        ("1分足_4h同じ", entries(("S4",), "wave", dict(h4same=True, lines="all"), True, True)),
        ("30分5分_4h同じ", entries(("S2",), "wave", dict(h4same=True, lines="all"), True, True)))}, index=MON)
    m.to_csv(Q.OUT / "monthly.csv", encoding="utf-8-sig")
    # 戻り(必須の前)から無作為に15(種=34)
    pool = Q.both(pick(Q.MAIN, "ret", "wave"))
    pick15 = pool.iloc[np.sort(np.random.default_rng(34).choice(len(pool), 15, replace=False))]
    Q.table_out(pick15).to_csv(Q.OUT / "scenes_return_sample15.csv", index=False, encoding="utf-8-sig")
    print("return pool", len(pool))
    pd.DataFrame([dict(ladder=Q.NAMES[k], break_events=v["n_break_events"], return_candidates=v["n_retest_events"],
                       dead=len(v["dead"])) for k, v in D.items()]).to_csv(Q.OUT / "dead.csv", index=False, encoding="utf-8-sig")
