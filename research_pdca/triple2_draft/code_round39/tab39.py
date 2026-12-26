"""数の表(成績は計算しない。判断の足より後は読まない)。  python tab39.py
主の版 = 形の端も帯の中 + 利確は、その版が使う波の端(所有者 M162 の B。絵で波の高値に描いた線)。
別の表 = 利確を一番近い1時間足の山(谷)にした版。2倍の決まりはどちらも同じ。"""
import sys
sys.dont_write_bytecode = True
from types import SimpleNamespace
import numpy as np
import pandas as pd
import lib39
L = lib39.L
import tab36 as T

OUT, SCR = lib39.OUT, lib39.SCR
BANDS = {"z38": (0.382, 0.618), "z50": (0.50, 0.618)}
PAIRS = [("1時間足の波→5分足", ("S1",), True), ("1時間足の波→15分足", ("S6",), True), ("1時間足の波→1分足", ("S4",), False),
         ("30分足の波→5分足", ("S2",), False), ("15分足の波→1分足", ("S3",), False)]        # 3つ目: 資料がその組を名指ししているか
MERGED = ("5分と15分をまとめて選ぶ(36回目と同じ)", ("S1", "S6"), True)
EXT = {"ext": "広げる", "noext": "広げない(250本まで)"}
TARGET = {"wave": "波の端", "swing": "一番近い1時間足の山(谷)"}
P, BARS = L.Z.load()
CTX = L.Ctx(SimpleNamespace(bars=BARS, P=P))


def load(ext, lads):
    return {n: pd.read_pickle(SCR / f"rows_{ext}_{n}.pkl") for n in lads}


def pattern_frac(r):
    """形の端(損切りの元の足の安値。売りは高値)が、波の端から何割戻った所か。"""
    b = BARS[L.B.LADDERS[r["ladder"]][1]]
    px = float((b.l if r["side"] == "long" else b.h).values[r["ref_i"]])
    return (r["wave_end"] - px) / (r["wave_end"] - r["wave_start"]), px


def same_price(r, band):
    """(線が形と同じ値段, 帯・形・線の3つが同じ値段)。線は天井が床に変わった線(1時間・4時間・15分足)。
    形との重なりは今の決まり(形の端−ATR×0.5 〜 抜ける線+ATR×0.5。0.5はAIの仮定)。帯はその表の帯(幅は足さない)。記録だけ。"""
    s = 1 if r["side"] == "long" else -1
    b = BARS[L.B.LADDERS[r["ladder"]][1]]
    ext = (b.l if s > 0 else b.h).values
    a = b.atr.values[r["i"]]
    lo = min(s * ext[r["low_i"]], s * ext[r["ref_i"]])
    pa, pb = lo - 0.5 * a, s * r["level"] + 0.5 * a
    end, H = s * r["wave_end"], abs(r["wave_end"] - r["wave_start"])
    x, y = BANDS[band]
    za, zb = end - y * H, end - x * H
    T_ = np.datetime64(pd.Timestamp(r["time"]))
    two = three = False
    for tf in ("H1", "H4", "M15"):
        for zlo, zhi in CTX.flips_of(s, tf, T_)["flip"]:
            if zlo <= pb and zhi >= pa:
                two = True
                if max(zlo, pa, za) <= min(zhi, pb, zb):
                    three = True
    return two, three


def scenes(ext, lads, band="z38", target="wave", inzone=True):
    """inzone=False: 形の端を帯に求めない(36回目の作り)。target: wave=波の端 / swing=一番近い1時間足の山(谷)。"""
    data = load(ext, lads)
    rows = L.pick(data, lads, target, "z38", dict(same4=True, wave="whole", h1="none", confirm=False), True, "ret")
    out = []
    for r in rows:
        f, px = pattern_frac(r)
        if inzone and not BANDS[band][0] - 1e-9 <= f <= BANDS[band][1] + 1e-9:
            continue
        out.append(dict(r, pattern_px=round(px, 3), pattern_frac=round(float(f), 4)))
    d = L.select(out, True)
    if not len(d):
        return d
    f = list(d.f)
    d = L.Q.table_out(d)
    d["flip_same_price"] = [bool(x["axes_all"] - int(x["axis_a"]) - int(x["axis_b"])) for x in f]
    two, three = zip(*[same_price(r, band) for r in d.to_dict("records")])
    assert list(two) == list(d.flip_same_price), "線の重なりの数え直しが合わない"
    d["three_same_price"] = three
    d["target_is"] = TARGET[target]
    d["spread_pips"] = np.round(np.asarray(L.spread(d.time), float), 2)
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
             flip_line=int(d.flip_same_price.sum()), three_same_price=int(d.three_same_price.sum()), holes=int(d.data_hole.sum()))
    return o


def merged_count(parts):
    """組をまたいで二重に数えない機会の数。組ごとの数え方と同じ: 同じ向きで、同じ押し(波の端の時刻が1時間単位で同じ)か4時間以内ならつなげて1つ。"""
    parts = [p for p in parts if len(p)]
    if not parts:
        return dict(scenes_total=0, independent=0, indep_per_month=0.0, zero_months=42)
    d = pd.concat(parts, ignore_index=True)
    x = d[["time", "side"]].copy()
    x["start_p"] = 0                                             # 波の足の番号は組が違うと比べられない
    x["pull_end"] = pd.to_datetime(d.wave_end_time).dt.floor("1h").astype(str)
    n = L.independent(x)
    return dict(scenes_total=len(d), independent=n, indep_per_month=round(n / 42, 2),
                zero_months=42 - pd.to_datetime(d.time).dt.to_period("M").nunique())


def key(lads):
    return "+".join(lads)


if __name__ == "__main__":
    rep = []
    for lads, name, n in ((("S1", "S6"), "scenes_main_m5_4hsame", 42), (("S4",), "scenes_main_m1_4hsame", 57)):
        d = scenes("ext", lads, inzone=False)
        old = pd.read_csv(L.ROOT / f"round36/{name}.csv", encoding="utf-8-sig")
        rep.append(dict(what=name, expected=n, got=len(d), same_rows=len(d) == len(old) and list(d.time) == list(old.time)
                        and bool(np.allclose(d.entry, old.entry)), independent=L.independent(d)))
    pd.DataFrame(rep).to_csv(OUT / "reproduce.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rep).to_string(index=False))

    tables, sells, comb, size, edge, store = {"wave": [], "swing": []}, [], [], [], [], {}
    for target in ("wave", "swing"):
        for ext in ("ext", "noext"):
            for band in BANDS:
                for pname, lads, named in PAIRS + [MERGED]:
                    d = scenes(ext, lads, band, target)
                    store[(target, ext, band, pname)] = d
                    head = dict(pair=pname, named_in_material=named, extension=EXT[ext], band=band, target=TARGET[target])
                    tables[target].append(dict(head, **stat(d)))
                    sells.append(dict(head, **stat(d[d.side == "short"] if len(d) else d)))
                    if target == "wave":
                        d.to_csv(OUT / (f"scenes_{key(lads)}_{band}.csv" if ext == "noext" else f"scenes_ext_{key(lads)}_{band}.csv"),
                                 index=False, encoding="utf-8-sig")
                    elif ext == "noext":
                        d.to_csv(OUT / f"scenes_swing_{key(lads)}_{band}.csv", index=False, encoding="utf-8-sig")
                for label, sel in (("5組全部", PAIRS), ("資料が名指しする組だけ", [p for p in PAIRS if p[2]])):
                    parts = [store[(target, ext, band, p[0])] for p in sel]
                    comb.append(dict(set=label, extension=EXT[ext], band=band, target=TARGET[target], **merged_count(parts)))
                print(target, ext, band, flush=True)
    pd.DataFrame(tables["wave"]).to_csv(OUT / "steps.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(tables["swing"]).to_csv(OUT / "table_nearest_h1_swing.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(sells).to_csv(OUT / "sells.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(comb).to_csv(OUT / "combined.csv", index=False, encoding="utf-8-sig")
    cols = ["pair", "extension", "band", "scenes", "independent", "indep_per_month", "zero_months", "buy", "sell", "breaks", "returns",
            "wave_med_yen", "stop_med", "target_med", "spread_of_stop_med_pct", "flip_line", "three_same_price"]
    for t in ("wave", "swing"):
        print(t)
        print(pd.DataFrame(tables[t])[cols].to_string(index=False))
    print(pd.DataFrame(comb).to_string(index=False))
    s = pd.DataFrame(sells)
    print(s[(s.target == TARGET["wave"])][["pair", "extension", "band", "independent"]].to_string(index=False))

    # 形の端が帯の外へどれだけ(帯を求めない時)、波の大きさ、始まりが250本の端にある波、介入の1本のひげ
    PIPS = [0, 5, 10, 20, 40, 80, 1e9]
    PCT = [0, 2, 5, 10, 20, 100]
    out_rows, spike_rows, spike_cnt = [], [], []
    m1 = BARS["M1"]
    day = m1[(m1.t >= "2024-04-29") & (m1.t < "2024-04-30")]
    spike = float(day.h.max())
    print("spike", spike, day.t[day.h.idxmax()])
    for pname, lads, named in PAIRS + [MERGED]:
        for ext in ("ext", "noext"):
            d = scenes(ext, lads, "z38", "wave", inzone=False)
            for band, (lo, hi) in BANDS.items():
                pct = np.clip(np.maximum(lo - d.pattern_frac, d.pattern_frac - hi), 0, None) * 100
                pips = pct / 100 * d.wave_height_yen * 100
                o = dict(pair=pname, extension=EXT[ext], band=band, scenes=len(d), inside=int((pct <= 1e-6).sum()),
                         deeper_side=int((d.pattern_frac > hi + 1e-9).sum()))
                for a, b in zip(PIPS[:-1], PIPS[1:]):
                    o[f"out_{a}-{'' if b > 1e8 else b}pips"] = int(((pct > 1e-6) & (pips > a) & (pips <= b)).sum())
                for a, b in zip(PCT[:-1], PCT[1:]):
                    o[f"out_{a}-{b}pct_of_wave"] = int(((pct > max(a, 1e-6)) & (pct <= b)).sum())
                out_rows.append(o)
            versions = [(f"形の帯を問わない・{EXT[ext]}", d)]
            versions += [(f"波の端・{EXT[ext]}・{band}", store[("wave", ext, band, pname)]) for band in BANDS]
            for vname, v in versions:
                st, en = (v.wave_start - spike).abs() < 0.006, (v.wave_end - spike).abs() < 0.006
                spike_cnt.append(dict(pair=pname, version=vname, scenes=len(v), spike_as_start=int(st.sum()), spike_as_end=int(en.sum())))
                for r in v[st | en].itertuples():
                    spike_rows.append(dict(pair=pname, version=vname, number=r.number, decision_utc=r.time, side=r.side, ladder=r.ladder,
                                           wave_start=r.wave_start, wave_end=r.wave_end))
            v = store[("wave", ext, "z38", pname)]
            o = dict(pair=pname, extension=EXT[ext], scenes=len(v))
            for col, nm in (("wave_height_yen", "yen"), ("wave_hours", "hours")):
                for q, qn in ((0, "min"), (.25, "q25"), (.5, "med"), (.75, "q75"), (1, "max")):
                    o[f"{nm}_{qn}"] = round(float(v[col].quantile(q)), 2) if len(v) else None
            size.append(o)
            n = 0
            for r in v.itertuples():
                ends = BARS[L.B.LADDERS[r.ladder][0]].t.values
                i0 = np.searchsorted(ends, np.datetime64(r.wave_start_time), side="right") - 1
                e = np.searchsorted(ends, np.datetime64(r.wave_end_time), side="right") - 1
                n += (e - i0) >= L.LOOK - 10
            outside_frac = (v.wave_end - v.entry) / (v.wave_end - v.wave_start)
            edge.append(dict(pair=pname, extension=EXT[ext], scenes=len(v), start_at_window_edge=int(n),
                             current_price_outside_38_62=int(((outside_frac < 0.382) | (outside_frac > 0.618)).sum()),
                             stop_6pips_or_less=int((v.stop_pips <= 6).sum())))
    for name, rows in (("outside_zone", out_rows), ("wave_size", size), ("window_edge", edge), ("spike_counts", spike_cnt)):
        pd.DataFrame(rows).to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(spike_rows, columns=["pair", "version", "number", "decision_utc", "side", "ladder", "wave_start", "wave_end"]).to_csv(
        OUT / "spike_scenes.csv", index=False, encoding="utf-8-sig")
    for name, rows in (("window_edge", edge), ("spike_counts", spike_cnt), ("wave_size", size)):
        print(pd.DataFrame(rows).to_string(index=False))
