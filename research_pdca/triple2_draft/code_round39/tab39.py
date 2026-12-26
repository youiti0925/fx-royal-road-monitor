"""数の表(成績は計算しない。判断の足より後は読まない)。  python tab39.py
段: 0 作り直し(36回目) → 1 形の端も帯の中 → 2 利確=直近の主要な線 → 3 始まりを250本より広げない → 4 足の組ごと。"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import lib39
L = lib39.L
import tab36 as T

OUT, SCR = lib39.OUT, lib39.SCR
BANDS = {"z38": (0.382, 0.618), "z50": (0.50, 0.618)}
PAIRS = [("5分と15分(36回目と同じまとめ方)", ("S1", "S6")), ("1時間足の波→5分足", ("S1",)), ("1時間足の波→15分足", ("S6",)),
         ("1時間足の波→1分足", ("S4",)), ("30分足の波→5分足", ("S2",)), ("15分足の波→1分足", ("S3",))]
P, BARS = L.Z.load()


def load(ext, lads):
    return {n: pd.read_pickle(SCR / f"rows_{ext}_{n}.pkl") for n in lads}


def pattern_frac(r):
    """形の端(損切りの元の足の安値。売りは高値)が、波の端から何割戻った所か。"""
    b = BARS[L.B.LADDERS[r["ladder"]][1]]
    px = float((b.l if r["side"] == "long" else b.h).values[r["ref_i"]])
    return (r["wave_end"] - px) / (r["wave_end"] - r["wave_start"]), px


def scenes(ext, lads, band=None, target="wave"):
    """band=None: 36回目のまま。"z38"/"z50": 形の端もその帯の中。target: wave=波の端 / swing=直近の主要な線。"""
    data = load(ext, lads)
    rows = L.pick(data, lads, target, "z38", dict(same4=True, wave="whole", h1="none", confirm=False), True, "ret")
    out = []
    for r in rows:
        f, px = pattern_frac(r)
        if band and not BANDS[band][0] - 1e-9 <= f <= BANDS[band][1] + 1e-9:
            continue
        out.append(dict(r, pattern_px=round(px, 3), pattern_frac=round(float(f), 4)))
    d = L.select(out, True)
    if not len(d):
        return d
    f = list(d.f)
    d = L.Q.table_out(d)
    d["flip_same_price"] = [bool(x["axes_all"] - int(x["axis_a"]) - int(x["axis_b"])) for x in f]
    d["spread_pips"] = np.round(np.asarray(L.spread(d.time), float), 2)
    d["wave_end_target"] = d.wave_end
    d["wave_end_target_pips"] = np.round((d.wave_end - d.entry).abs() * 100, 1)
    d["wave_height_yen"] = np.round((d.wave_end - d.wave_start).abs(), 3)
    hrs, t0, t1 = [], [], []
    for r in d.itertuples():
        b = BARS[L.B.LADDERS[r.ladder][1]]
        t0.append(b.t.iloc[r.start_i])
        t1.append(b.t.iloc[r.end_i])
        hrs.append(round((b.t.iloc[r.end_i] - b.t.iloc[r.start_i]).total_seconds() / 3600, 1))
    d["wave_start_time"], d["wave_end_time"], d["wave_hours"] = t0, t1, hrs
    return d


def stat(d):
    o = dict(scenes=len(d), independent=L.independent(d) if len(d) else 0)
    o["per_month"] = round(len(d) / 42, 2)
    o["indep_per_month"] = round(o["independent"] / 42, 2)
    if not len(d):
        return dict(o, zero_months=42, buy=0, sell=0, breaks=0, returns=0)
    o.update(zero_months=42 - pd.to_datetime(d.time).dt.to_period("M").nunique(),
             buy=int((d.side == "long").sum()), sell=int((d.side == "short").sum()),
             breaks=int((d.etype == "抜け").sum()), returns=int((d.etype == "戻り").sum()),
             wave_med_yen=round(float(d.wave_height_yen.median()), 2), stop_med=round(float(d.stop_pips.median()), 1),
             target_med=round(float(d.target_pips.median()), 1), spread_med=round(float(d.spread_pips.median()), 2),
             spread_of_stop_med_pct=round(float((d.spread_pips / d.stop_pips).median() * 100), 1),
             three_of_three=int((d.flip_same_price & (d["axes"] == 3)).sum()), flip_line=int(d.flip_same_price.sum()),
             holes=int(d.data_hole.sum()))
    return o


if __name__ == "__main__":
    # 1. 作り直し
    rep = []
    for lads, name, n in ((("S1", "S6"), "scenes_main_m5_4hsame", 42), (("S4",), "scenes_main_m1_4hsame", 57)):
        d = scenes("ext", lads)
        old = pd.read_csv(L.ROOT / f"round36/{name}.csv", encoding="utf-8-sig")
        rep.append(dict(what=name, expected=n, got=len(d), same_rows=len(d) == len(old) and list(d.time) == list(old.time)
                        and bool(np.allclose(d.entry, old.entry)), independent=L.independent(d)))
    pd.DataFrame(rep).to_csv(OUT / "reproduce.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rep).to_string(index=False))

    # 2〜4. 段ごと
    steps = [("0 36回目のまま", "ext", None, "wave"),
             ("1 形の端も帯38.2〜61.8", "ext", "z38", "wave"), ("1厳 形の端も帯50〜61.8", "ext", "z50", "wave"),
             ("2 +利確=直近の主要な線", "ext", "z38", "swing"), ("2厳 +利確=直近の主要な線", "ext", "z50", "swing"),
             ("3 +始まりは250本まで", "noext", "z38", "swing"), ("3厳 +始まりは250本まで", "noext", "z50", "swing")]
    rows = []
    for pname, lads in PAIRS:
        for sname, ext, band, tg in steps:
            if ext == "ext" and lads[0] in ("S2", "S3"):
                continue          # 下の段は36回目に無いので、3 から
            d = scenes(ext, lads, band, tg)
            rows.append(dict(pair=pname, step=sname, **stat(d)))
            if ext == "noext" and len(lads) == 1 or (ext == "noext" and lads == ("S1", "S6")):
                key = "+".join(lads) + "_" + band
                d.to_csv(OUT / f"scenes_{key}.csv", index=False, encoding="utf-8-sig")
        print(pname, flush=True)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "steps.csv", index=False, encoding="utf-8-sig")
    print(t.to_string(index=False))

    # 売りだけ
    rows = []
    for pname, lads in PAIRS:
        for band in ("z38", "z50"):
            d = scenes("noext", lads, band, "swing")
            rows.append(dict(pair=pname, band=band, **stat(d[d.side == "short"] if len(d) else d)))
    pd.DataFrame(rows).to_csv(OUT / "sells.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows)[["pair", "band", "scenes", "independent", "indep_per_month", "zero_months"]].to_string(index=False))

    # 形の端が帯の外へどれだけ(36回目の作りのまま と 250本まで)
    PIPS = [0, 5, 10, 20, 40, 80, 1e9]
    PCT = [0, 2, 5, 10, 20, 100]
    rows = []
    for pname, lads in PAIRS:
        for src in ("ext", "noext"):
            if src == "ext" and lads[0] in ("S2", "S3"):
                continue
            d = scenes(src, lads, None, "wave")
            for band, (lo, hi) in BANDS.items():
                pct = np.clip(np.maximum(lo - d.pattern_frac, d.pattern_frac - hi), 0, None) * 100
                pips = pct / 100 * d.wave_height_yen * 100
                o = dict(pair=pname, source="36回目のまま" if src == "ext" else "250本まで", band=band, scenes=len(d),
                         inside=int((pct <= 1e-6).sum()), deeper_side=int((d.pattern_frac > hi + 1e-9).sum()))
                for a, b in zip(PIPS[:-1], PIPS[1:]):
                    o[f"out_{a}-{'' if b > 1e8 else b}pips"] = int(((pct > 1e-6) & (pips > a) & (pips <= b)).sum())
                for a, b in zip(PCT[:-1], PCT[1:]):
                    o[f"out_{a}-{b}pct_of_wave"] = int(((pct > max(a, 1e-6)) & (pct <= b)).sum())
                rows.append(o)
    z = pd.DataFrame(rows)
    z.to_csv(OUT / "outside_zone.csv", index=False, encoding="utf-8-sig")
    print(z.to_string(index=False))

    # 波の大きさ
    rows = []
    for pname, lads in PAIRS:
        for src in ("ext", "noext"):
            if src == "ext" and lads[0] in ("S2", "S3"):
                continue
            d = scenes(src, lads, "z38", "swing")
            o = dict(pair=pname, source="36回目のまま" if src == "ext" else "250本まで", scenes=len(d))
            for col, nm in (("wave_height_yen", "yen"), ("wave_hours", "hours")):
                for q, qn in ((0, "min"), (.25, "q25"), (.5, "med"), (.75, "q75"), (1, "max")):
                    o[f"{nm}_{qn}"] = round(float(d[col].quantile(q)), 2) if len(d) else None
            rows.append(o)
    w = pd.DataFrame(rows)
    w.to_csv(OUT / "wave_size.csv", index=False, encoding="utf-8-sig")
    print(w.to_string(index=False))

    # 2024-04-29 の1本のひげ
    m1 = BARS["M1"]
    day = m1[(m1.t >= "2024-04-29") & (m1.t < "2024-04-30")]
    spike = float(day.h.max())
    print("spike", spike, day.t[day.h.idxmax()])
    rows, cnt = [], []
    for pname, lads in PAIRS:
        for src, band, tg, sname in (("ext", None, "wave", "36回目のまま"), ("noext", "z38", "swing", "よい版38.2〜61.8"), ("noext", "z50", "swing", "よい版50〜61.8")):
            if src == "ext" and lads[0] in ("S2", "S3"):
                continue
            d = scenes(src, lads, band, tg)
            if not len(d):
                continue
            st, en = (d.wave_start - spike).abs() < 0.006, (d.wave_end - spike).abs() < 0.006
            cnt.append(dict(pair=pname, version=sname, scenes=len(d), spike_as_start=int(st.sum()), spike_as_end=int(en.sum())))
            for r in d[st | en].itertuples():
                rows.append(dict(pair=pname, version=sname, number=r.number, decision_utc=r.time, side=r.side, ladder=r.ladder,
                                 wave_start=r.wave_start, wave_end=r.wave_end))
    pd.DataFrame(cnt).to_csv(OUT / "spike_counts.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(rows).to_csv(OUT / "spike_scenes.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(cnt).to_string(index=False))

    # 始まりが「探す250本」の端に貼り付いている波(端から10本以内)
    rows = []
    for pname, lads in PAIRS:
        d = scenes("noext", lads, "z38", "swing")
        n = 0
        for r in d.itertuples():
            wt, et = L.B.LADDERS[r.ladder][0], L.B.LADDERS[r.ladder][1]
            ends = BARS[wt].t.values
            i0 = np.searchsorted(ends, np.datetime64(r.wave_start_time), side="right") - 1
            e = np.searchsorted(ends, np.datetime64(r.wave_end_time), side="right") - 1
            n += (e - i0) >= L.LOOK - 10
        rows.append(dict(pair=pname, scenes=len(d), start_at_window_edge=int(n)))
    pd.DataFrame(rows).to_csv(OUT / "window_edge.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string(index=False))
