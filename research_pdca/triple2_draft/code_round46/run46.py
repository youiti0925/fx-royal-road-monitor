"""数の表、20枚のくじの変化、C(戻りの入りの時間と離れた距離)。 python run46.py"""
from lib46 import *

P, bars = L.Z.load()
assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
raw = {n: raw_marked(bars, n) for n in LAD}
# 入れる直し = Bc(首が終値で一度抜けていた線は使わない)。A と Bひげ は所有者の○の形が消えるので切(owner46.py)。下は参考
VERS = {"0 直す前(44回目)": {}, "1 入れる直し Bc": dict(B="drop", col="b_close"), "参考 Bc(根拠から外すだけ)": dict(B="demote", col="b_close"),
        "参考 A(切)": dict(A=True), "参考 Bひげ(切)": dict(B="drop"), "参考 A+Bひげ(切)": dict(A=True, B="drop")}
res = {k: {n: S.run(apply_fix(raw[n], **v)) for n in LAD} for k, v in VERS.items()}

ORDER = LAD                                   # pick45 の LAD と同じ順
def pool(per):
    d = pd.concat([per[n] for n in ORDER if len(per[n])], ignore_index=True)
    return TAB["spaced_rows"](d, 1)

rows = []
for k, per in res.items():
    for n in LAD:
        rows.append(dict(version=k, pair=NAME[n], **TAB["stats"](per[n], False)))
    x = pd.concat([per[n] for n in LAD], ignore_index=True)
    rows.append(dict(version=k, pair="7組まとめ", **TAB["stats"](x, True)))
c = pd.DataFrame(rows)
c.to_csv(OUT / "counts_fixes.csv", index=False, encoding="utf-8-sig")
print(c[c.pair == "7組まとめ"][["version", "scenes", "opp39", "apart4h", "apart1h", "apart1h_per_day", "buy", "sell", "brk", "ret", "hs"]].to_string(index=False))
print(c.pivot(index="pair", columns="version", values="scenes")[list(VERS)].to_string())
print(c.pivot(index="pair", columns="version", values="apart1h")[list(VERS)].to_string())

print("\n## 印の数(全候補の行 / 直す前の場面)")
for n in LAD:
    d, b = raw[n], res["0 直す前(44回目)"][n]
    print(NAME[n], "行", len(d), "bad_a", int(d.bad_a.sum()), "unshape", int(d.unshape.sum()), "bad_b", int(d.bad_b.sum()),
          "| 場面", len(b), "bad_a", int(b.bad_a.sum()), "bad_b", int(b.bad_b.sum()), "bad_b&axis_b", int((b.bad_b & b.axis_b).sum()))
base = pool(res["0 直す前(44回目)"])
assert len(base) == 333, len(base)
b = base[base.bad_b]
print("333回の内 A", int(base.bad_a.sum()), "/ 三尊", int((base.form == "HS").sum()), " B", len(b), "/ 二番底形(C2,C3)", int(base.form.isin(["C2", "C3"]).sum()),
      " うち根拠Bに数えていた", int(b.axis_b.sum()), " 終値で首+0.3ATR超", int(base.b_close.sum()), " 終値で首超", int(b.b_closeany.sum()),
      " ひげ/超え幅ATR 中央値", b.b_excess_atr.median(), "最大", b.b_excess_atr.max())

print("\n## 20枚")
picks = pd.read_csv(ROOT / "round45/picks.csv", encoding="utf-8-sig")
NR = {v: k for k, v in NAME.items()}
cards = []
for p in picks.itertuples():
    n = NR[p.ladder]
    o = dict(no=p.no, pair=p.ladder, side=p.side, etype=p.etype, form=p.form, decision_utc=p.decision_utc)
    z = res["0 直す前(44回目)"][n]
    r0 = z[(z.time == p.decision_utc) & (z.side == p.side)].iloc[0]
    o.update(bad_a=bool(r0.bad_a), bad_b=bool(r0.bad_b), b_close=bool(r0.b_close), b_excess_atr=r0.b_excess_atr)
    for k in list(VERS)[1:]:
        y = res[k][n]
        q = y[(y.time == p.decision_utc) & (y.side == p.side)]
        if not len(q):
            s = "消える"
        else:
            q = q.iloc[0]
            diff = []
            if q.form != r0.form or q.etype != r0.etype:
                diff.append(f"{q.form}{q.etype}に変わる")
            if bool(q.axis_b) != bool(r0.axis_b) or len(q.pattern_points) != len(r0.pattern_points):
                diff.append("二番底の根拠と印が無くなる")
            pl = pool(res[k])
            same = pl[(pl.time == p.decision_utc) & (pl.side == p.side)]
            if not len(same):
                diff.append("1時間あけの一覧から外れる")
            elif same.ladder.iloc[0] != n:      # 同じ時刻の行が2組にあり、並べ替えの順でどちらが残るかが変わる
                diff.append("一覧では同じ時刻の別の組の行になる")
            s = "・".join(diff) or "同じ"
        o[k] = s
    cards.append(o)
cards = pd.DataFrame(cards)
cards.to_csv(OUT / "cards20.csv", index=False, encoding="utf-8-sig")
new = pool(res["1 入れる直し Bc"])
new.to_csv(OUT / "pool_after.csv", index=False, encoding="utf-8-sig", columns=["ladder", "side", "etype", "form", "time", "entry", "stop"])
k = lambda d: set(zip(d.side, d.time))          # 同じ時刻の行が別の組に移っただけの物は数えない(tie46.py)
print("一覧 前", len(base), "後", len(new), "消えた", len(k(base) - k(new)), "増えた", len(k(new) - k(base)))
print(cards[(cards[list(VERS)[1:]] != "同じ").any(axis=1)].to_string(index=False))

print("\n## C 戻りの入り(直す前の333回)")
def dist(pl):
    out = []
    for r in pl[pl.etype == "戻り"].to_dict("records"):
        sg = 1 if r["side"] == "long" else -1
        D = side(bars, r["ladder"], sg)
        j = int(np.searchsorted(D["end"], np.datetime64(pd.Timestamp(r["brk_time"]))))
        assert D["end"][j] == np.datetime64(pd.Timestamp(r["brk_time"])) and j <= r["i"]
        peak = D["h"][j:r["i"] + 1].max()
        go = peak - D["c"][j]
        height = D["h"][int(r["pattern_points"][1][2])]  # 印の上の点
        lows = min(sg * p[1] for p in r["pattern_points"])
        tops = max(sg * p[1] for p in r["pattern_points"])
        room = sg * r["wave_end"] - D["c"][j]
        out.append(dict(pair=NAME[r["ladder"]], side=r["side"], form=r["form"], decision_utc=r["time"], break_utc=r["brk_time"],
                        hours=round((pd.Timestamp(r["time"]) - pd.Timestamp(r["brk_time"])).total_seconds() / 3600, 2), bars=int(r["i"] - j),
                        away_pips=round(float(go * 100), 1), away_atr=round(float(go / D["a"][j]), 2),
                        away_over_shape=round(float(go / (tops - lows)), 2) if tops > lows else np.nan,
                        away_over_road=round(float(go / room), 2) if room > 0 else np.nan,
                        ret_no=r["ret_no"], depth_atr=r["depth_atr"]))
    return pd.DataFrame(out)

x = dist(base)
x.to_csv(OUT / "return_distance.csv", index=False, encoding="utf-8-sig")
qs = [0, .25, .5, .75, .9, .95, 1]
cols = ["hours", "bars", "away_pips", "away_atr", "away_over_shape", "away_over_road", "ret_no", "depth_atr"]
print("戻りの入り", len(x))
print(x[cols].quantile(qs).round(2).to_string())
print("時間の区分", pd.cut(x.hours, [-1, .5, 1, 2, 4, 8, 12, 24, 1e9], labels=["<=0.5h", "0.5-1", "1-2", "2-4", "4-8", "8-12", "12-24", ">24"]).value_counts(sort=False).to_dict())
print("足の本数>24本", int((x.bars > 24).sum()), " 戻り回数>2", int((x.ret_no > 2).sum()), " 深さ0.3未満", int((x.depth_atr < 0.3).sum()), " 深さ1.0超", int((x.depth_atr > 1.0).sum()))
g = x.groupby("pair")[["hours", "away_pips", "away_atr"]].agg(["count", "median", "max"])
print(g.round(2).to_string())
for p in picks[picks.no.isin([3, 4, 12])].itertuples():
    print("card", p.no, x[(x.decision_utc == p.decision_utc) & (x.side == p.side)].to_dict("records"))
