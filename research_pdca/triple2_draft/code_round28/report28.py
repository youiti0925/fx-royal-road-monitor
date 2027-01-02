"""round28 の数。big28.py と small28.py の後に python report28.py。成績は計算しない(csv を読むだけ)。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

import shapes28 as S

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "round28"
MSA = HERE.parent.parent / "cycle_research/msa_build3/scenes.csv"
MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
H1, H4 = pd.Timedelta("1h"), pd.Timedelta("4h")


def read(n):
    return pd.read_csv(OUT / n, encoding="utf-8-sig")


def near(t, side, others, gap):
    """others の中の、同じ向きで gap 以内の物。"""
    return others[(others.side == side) & ((pd.to_datetime(others.time) - pd.Timestamp(t)).abs() <= gap)]


def once_within(d, gap):
    last, keep = {}, []
    for r in d.sort_values("time").itertuples():
        t = pd.Timestamp(r.time)
        if r.side not in last or t - last[r.side] > gap:
            keep.append(r.Index)
            last[r.side] = t
    return d.loc[keep]


def shape_scenes(version, suffix=""):
    """形で入る場面(押しごとに一番早い1回)と、今までの場面との重なりの印。"""
    ev = read(f"{version}_events{suffix}.csv")
    ex = read(f"{version}_existing.csv")
    ok = ev[ev.status == "ok"].copy()
    key = ["side", "end_i"] if version == "big" else ["side", "start_p", "key_end"]
    ok["_o"] = ok.ladder.map({"L0": 0, "S1": 0, "S6": 1})
    ok = ok.sort_values(["time", "_o"]).drop_duplicates(key).drop(columns="_o").reset_index(drop=True)
    exk = {}
    for r in ex.itertuples():
        k = tuple(getattr(r, x) for x in key)
        exk[k] = min(exk.get(k, r.time), r.time)
    same, how, early = [], [], []
    for r in ok.itertuples():
        k = tuple(getattr(r, x) for x in key)
        n = near(r.time, r.side, ex, H1) if version == "small" else ex.iloc[:0]
        first = exk.get(k) or (n.time.min() if len(n) else None)
        same.append(first is not None)
        how.append("同じ押し" if k in exk else "1時間以内" if len(n) else "")
        early.append("" if first is None else "形が先" if r.time < first else "同じ足" if r.time == first else "今までが先")
    ok["overlap"], ok["overlap_how"], ok["order"] = same, how, early
    added = ok[~ok.overlap]
    if version == "small":
        added = once_within(added, H1)
    ok["added"] = ok.index.isin(added.index)
    return ok, ex


def per_month(d):
    m = d.time.astype(str).str[:7].value_counts()
    return [int(m.get(x, 0)) for x in MONTHS]


def stat(name, d):
    out = dict(set=name, scenes=len(d), per_month=round(len(d) / 42, 2), per_year=round(len(d) / 3.5, 1),
               zero_months=per_month(d).count(0))
    for y in ("2022", "2023", "2024", "2025"):
        out["y" + y] = int(d.time.astype(str).str.startswith(y).sum())
    out["buy"], out["sell"] = int((d.side == "long").sum()), int((d.side == "short").sum())
    for k, col in (("stop_med", "stop_pips"), ("target_med", "target_pips"), ("rr_med", "rr")):
        out[k] = round(float(d[col].median()), 2) if len(d) and col in d else None
    return out


def msa():
    m = pd.read_csv(MSA, encoding="utf-8-sig")
    return pd.DataFrame(dict(time=m.utc.astype(str).str[:19], side=m.side.map({1: "long", -1: "short"})))


def main():
    rows, monthly, shapes, funnel = [], {}, [], []
    res = {}
    for v in ("big", "small"):
        ok, ex = shape_scenes(v)
        res[v] = ok, ex
        add = ok[ok.added]
        ok.to_csv(OUT / f"{v}_shape_scenes.csv", index=False, encoding="utf-8-sig")
        base_ex = ex.assign(rr=ex.rr1) if v == "big" else ex
        both = pd.concat([base_ex, add])
        for name, d in ((f"{v}: 今まで", base_ex), (f"{v}: 形で入る(全部)", ok), (f"{v}: 足した分", add), (f"{v}: 合計", both)):
            rows.append(stat(name, d))
            monthly[name] = per_month(d)
        for kind in S.NAMES:
            k = ok[ok["shape"] == kind]
            shapes.append(dict(version=v, shape=kind, all=len(k), added=int(k.added.sum()), overlap=int(k.overlap.sum()),
                               added_stop_med=round(float(k[k.added].stop_pips.median()), 1) if k.added.any() else None,
                               added_target_med=round(float(k[k.added].target_pips.median()), 1) if k.added.any() else None))
        for label in ("max500", "pts3"):
            o2, _ = shape_scenes(v, "_" + label)
            rows.append(stat(f"{v}: 比べ {label} の足した分", o2[o2.added]))
    # 全部の手法(大きい波・小さい版・MSA)。同じ向き4時間以内は1回(25回目のまとめと同じ数え方)
    cols = ["time", "side"]
    old = pd.concat([res["big"][1][cols], res["small"][1][cols], msa()], ignore_index=True)
    old1 = once_within(old, H4)
    assert len(old1) == 47, len(old1)
    adds = pd.concat([res[v][0][res[v][0].added][cols] for v in ("big", "small")], ignore_index=True)
    fresh = once_within(adds, H4)
    fresh = fresh[[not len(near(r.time, r.side, old, H4)) for r in fresh.itertuples()]]
    allm = pd.concat([old1[cols], fresh])
    for name, d in (("全部: 今まで", old1), ("全部: 形で増えた分", fresh), ("全部: 合計", allm)):
        rows.append(stat(name, d))
        monthly[name] = per_month(d)
    pd.DataFrame(rows).to_csv(OUT / "counts.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(monthly, index=MONTHS).rename_axis("month").to_csv(OUT / "monthly.csv", encoding="utf-8-sig")
    pd.DataFrame(shapes).to_csv(OUT / "shapes.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string())
    print(pd.DataFrame(shapes).to_string())
    for v in ("big", "small"):
        ok = res[v][0]
        print(v, "overlap", ok[ok.overlap].groupby(["overlap_how", "order"]).size().to_dict(), "not added non-overlap", int((~ok.overlap & ~ok.added).sum()))
        f = read(f"{v}_funnel.csv")
        f = f[f.alt.isna()]
        if v == "small":
            f = f.groupby(["side", "start_p", "key_end"]).stage.max().reset_index()
        levels = range(1, 8) if v == "big" else range(0, 8)
        for s in levels:
            funnel.append(dict(version=v, stage=s, reached=int((f.stage >= s).sum())))
        ev = read(f"{v}_events.csv")
        print(v, "status rows", ev.status.value_counts().to_dict())
    pd.DataFrame(funnel).to_csv(OUT / "funnel.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(funnel).pivot(index="stage", columns="version", values="reached"))


if __name__ == "__main__":
    main()
