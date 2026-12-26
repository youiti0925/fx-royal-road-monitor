"""round33: 絵に描く入り(主の版が 0 件なので、段 1〜3d と所有者の線の版に出た入りを全部)と、その記録。
手前の4時間足の山と谷、スプレッド、待った本数、値段の穴、どの決まりで落ちるか。成績は計算しない。"""
import lib33 as B
from lib33 import F, pd, np
import rules33 as Q
import steps33 as St

OUT = B.OUT
NEW_RULES = [("上の足と同じ向きでない(抜けのしるし)", ("K27_H4",)), ("線が4つのふるいを通らない", ("K30_23", "K50_23")),
             ("反対のサインがある(迷うなら入らない)", ("K48",)), ("上の足と下の足の向きがそろわない", ("K50_Q3",)),
             ("指標を除くと3つそろわない", ("K49N_23",))]


def spread_table():
    """判断の時の直前の1分足の 買値と売値の差(pips)。2022〜2025 のファイルだけ、読む時に日付で切る。"""
    out = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(B.REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidClose", "AskClose"])
        d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        out.append(d[(d.t >= "2022-01-01") & (d.t < "2025-07-01")][["t", "BidClose", "AskClose"]])
    return pd.concat(out).sort_values("t").reset_index(drop=True)


def data_holes(m1):
    """週末(約48時間)より長い切れ目。"""
    t = m1.t
    gap = t.diff()
    return [(t.iloc[i - 1], t.iloc[i]) for i in np.nonzero(gap.values > np.timedelta64(56, "h"))[0]]


if __name__ == "__main__":
    ctx = Q.Ctx(Q.load_book())
    book = ctx.book
    F.ZONES["Z3"] = B.ZONE_WIDE
    parts = []
    for n in ("1", "3a", "3b", "3c", "3d"):
        d = pd.read_csv(OUT / f"step_{n}.csv", encoding="utf-8-sig")
        d["line_rows"] = "3点"
        parts.append(d)
    own = Q.choose(ctx, St.cfg(Q.OLD, ("end", "o_end")))
    own.to_csv(OUT / "owner_line.csv", index=False, encoding="utf-8-sig")
    three = parts[0]
    ident = lambda r: (r.side, r.time, r.kind, int(r.s) if r.kind == "S" else -1)
    k3 = {ident(r) for r in three.itertuples()}
    ko = {ident(r) for r in own.itertuples()}
    d = pd.concat(parts + [own.assign(line_rows="所有者")], ignore_index=True)
    d["_id"] = [ident(r) for r in d.itertuples()]
    d = d.drop_duplicates("_id").sort_values(["time", "side"]).reset_index(drop=True)
    sc = {k: n + 1 for n, k in enumerate(dict.fromkeys(zip(d.side, d.end_i)))}
    d.insert(0, "scene", [sc[(r.side, r.end_i)] for r in d.itertuples()])
    d.insert(1, "entry_no", range(1, len(d) + 1))
    tables = {n: {ident(r) for r in pd.read_csv(OUT / f"step_{n}.csv", encoding="utf-8-sig").itertuples()} for n in ("1", "3a", "3b", "3c", "3d")}
    sp = spread_table()
    st = sp.t.values
    holes = data_holes(book.bars["M1"])
    extra = []
    for r in d.itertuples():
        T = pd.Timestamp(r.time)
        q = int(np.searchsorted(st, np.datetime64(T))) - 1
        spread = float(sp.AskClose.iat[q] - sp.BidClose.iat[q]) * 100
        start = book.bars["H4"].t.iloc[int(r.wave_start_h4)]
        shape_start = book.bars["M15"].t.iloc[int(r.s if r.kind == "S" else r.test1_i)]
        hit = lambda a: " ".join(f"{x:%Y-%m-%d}〜{y:%m-%d}" for x, y in holes if a < y and T > x)
        near_h, near_l = Q.near_levels(book, r)
        if r.kind == "B":                                  # 手前の山は finder の記録と同じになるはず
            mine = near_h if r.side == "long" else near_l
            assert abs((mine if mine is not None else r.wave_end) - r.g2) < 0.0015, (r.time, mine, r.g2)
        x = ctx.x(r)
        fails = [name for name, rules in NEW_RULES if not all(Q.passes(k, r, x) for k in rules)]
        i = (r.side, r.time, r.kind, int(r.s) if r.kind == "S" else -1)
        extra.append(dict(near_high=near_h, near_low=near_l, spread_pips=round(spread, 2),
                          spread_pct_of_stop=round(100 * spread / r.stop_pips, 1),
                          wait_bars=int(r.i - r.low_i), hole_wave=hit(start), hole_shape=hit(shape_start),
                          fails="・".join(fails), in_main=not fails,
                          in_3pt=i in k3, in_owner=i in ko, steps=" ".join(n for n, k in tables.items() if i in k),
                          ret_over2=bool(r.kind == "B" and r.returns > 2),
                          score_info=f"戻り{int(r.returns)}回" if r.kind == "B" else ""))
    d = d.drop(columns=["_id", "near_high", "near_low"]).reset_index(drop=True)
    d = pd.concat([d, pd.DataFrame(extra)], axis=1)
    d.to_csv(OUT / "entries.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([dict(from_utc=a, to_utc=b) for a, b in holes]).to_csv(OUT / "data_holes.csv", index=False, encoding="utf-8-sig")
    print(d[["scene", "entry_no", "kind", "side", "time", "stop_pips", "target_pips", "near_high", "near_low", "spread_pips", "spread_pct_of_stop", "wait_bars", "in_3pt", "in_owner", "steps", "returns"]].to_string(index=False))
    print(d[["entry_no", "fails", "hole_wave", "hole_shape"]].to_string(index=False))
    print("holes", holes)
