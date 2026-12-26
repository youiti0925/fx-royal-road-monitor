"""数の表と、後で絵にするための入りの一覧。  python tab44.py  (成績は計算しない)"""
import json, sys
sys.dont_write_bytecode = True
import lib44 as M
assert M.CUR == "USDJPY" and not M.CUT
from lib44 import G, L, np, pd
import tab41 as T
from sel44 import load, version, select, run

LAD = M.LADDERS
NAME = {n: G.PAIRS[n] for n in LAD}
NAME.update({"ALL": "7組まとめ", "SIX": "6組まとめ(1h->15mを除く。41回目と同じ組)", "DOC": "資料の名指し(1h->5m,15m)"})
GROUPS = {"ALL": LAD, "SIX": G.MAIN6, "DOC": ["S1", "S6"]}
per = T.per
DAYLIST = sorted(d for d, c in per.items() if c >= 600)
DAYS = len(DAYLIST)


def spaced_rows(d, hours, key="side"):
    keep = []
    for _, g in d.groupby(key):
        g = g.sort_values("time")
        last = None
        for i, t in zip(g.index, pd.to_datetime(g.time)):
            if last is None or t - last > pd.Timedelta(hours=hours):
                keep.append(i)
                last = t
    return d.loc[keep].sort_values("time")


def chain_rows(d, hours=4):
    """39回目の「別々の機会」(同じ向きで、波の端の時刻が同じか4時間以内はつないで1つ)。各まとまりの最初の行。"""
    x = d.sort_values("time").reset_index(drop=True)
    t = pd.to_datetime(x.time).values
    pull = pd.to_datetime(x.wave_end_time).dt.floor("1h").astype(str).values
    start = x.start_p.values if x.ladder.nunique() == 1 else np.zeros(len(x))
    par = list(range(len(x)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    order = np.lexsort((t, x.side.values))
    for a, b in zip(order[:-1], order[1:]):
        if x.side[a] == x.side[b] and t[b] - t[a] <= np.timedelta64(hours, "h"):
            par[find(a)] = find(b)
    first = {}
    for i, k in enumerate(zip(x.side, start, pull)):
        if k in first:
            par[find(i)] = find(first[k])
        else:
            first[k] = i
    roots = [find(i) for i in range(len(x))]
    return x[~pd.Series(roots).duplicated().values]


def med(x, n=1):
    return round(float(np.median(x)), n) if len(x) else np.nan


def stats(d, combined):
    keys = ["scenes", "opp39", "apart4h", "apart1h"]
    if not len(d):
        return dict({k: 0 for k in keys}, **{k + "_per_day": 0.0 for k in keys})
    d = d.reset_index(drop=True)
    sets = dict(scenes=d, opp39=chain_rows(d), apart4h=spaced_rows(d, 4), apart1h=spaced_rows(d, 1))
    o = {k: len(v) for k, v in sets.items()}
    o.update({k + "_per_day": round(len(v) / DAYS, 3) for k, v in sets.items()})
    for k in ("opp39", "apart4h", "apart1h"):
        c = pd.Series(pd.to_datetime(sets[k].time).dt.date).value_counts()
        v = np.array([c.get(day, 0) for day in DAYLIST])
        o[f"{k}_days0_pct"] = round(float((v == 0).mean() * 100), 1)
        o[f"{k}_days2plus_pct"] = round(float((v >= 2).mean() * 100), 1)
    b = sets["apart1h"] if combined else d              # まとめの内訳は「1時間あけ」の入りで見る
    o.update(n_for_detail=len(b), buy=int((b.side == "long").sum()), sell=int((b.side == "short").sum()),
             brk=int((b.etype == "抜け").sum()), ret=int((b.etype == "戻り").sum()), hs=int((b.form == "HS").sum()),
             stop_pips_med=med(b.stop_pips), target_pips_med=med(b.target_pips), rr_med=med(b.rr_w, 2),
             spread_pct_of_stop_med=med(b.spread_pips / b.stop_pips * 100), days_to_target_guide_med=med(b.pace_days, 2))
    return o


def table(label, per_lad, groups=("ALL", "SIX", "DOC")):
    rows = [dict(version=label, pair=NAME[n], **stats(per_lad[n], False)) for n in LAD]
    for g in groups:
        x = [per_lad[n] for n in GROUPS[g] if len(per_lad[n])]
        rows.append(dict(version=label, pair=NAME[g], **stats(pd.concat(x, ignore_index=True) if x else pd.DataFrame(), True)))
    return rows


raw = {n: load("USDJPY", n, "whole") for n in LAD}
rawleg = {n: load("USDJPY", n, "leg") for n in LAD}

VERS = {"0 今の作り": dict(h4="dir_h4_hl", hs=False),
        "1 直し1(4時間足をM166の式)": dict(hs=False),
        "参考 直し2だけ(三尊)": dict(h4="dir_h4_hl"),
        "2 直し1+2(主の表)": dict(),
        "別行 週足・日足も同じ式(AIの仮定)": dict(wd=True)}
res = {k: {n: run(raw[n], **v) for n in LAD} for k, v in VERS.items()}
for n in ["S1", "S6", "S4", "S2", "S3"]:                  # 検算: 今の作り = 39回目の場面
    old = pd.read_csv(M.ROOT / f"round39/scenes_{n}_z38.csv", encoding="utf-8-sig")
    new = res["0 今の作り"][n]
    a, b = sorted(zip(new.time, new.side)), sorted(zip(old.time, old.side))
    print("39回目と比べる", n, len(a), len(b), "同じ" if a == b else f"違う +{len(set(a) - set(b))} -{len(set(b) - set(a))}")

fix = pd.DataFrame([r for k in VERS for r in table(k, res[k])])
fix.to_csv(M.OUT / "counts_fixes.csv", index=False, encoding="utf-8-sig")

SEP = {"別表A 最後の脚の波(M168)": {n: run(rawleg[n], leg=True) for n in LAD},
       "別表B 向きを波の1つ上の足で見る(AIの仮定)": {n: run(raw[n], h4="dir_a1_push") for n in LAD},
       "別表C 帯を78.6%まで(AIの仮定・候補)": {n: run(raw[n], off=("depth", "pat", "k40_zone")) for n in LAD}}
sep = pd.DataFrame([r for k in SEP for r in table(k, SEP[k])])
sep.to_csv(M.OUT / "counts_separate.csv", index=False, encoding="utf-8-sig")

cols = ["pair", "scenes", "opp39_per_day", "apart4h_per_day", "apart1h_per_day", "apart1h_days0_pct", "apart1h_days2plus_pct"]
for d in (fix, sep):
    for k, g in d.groupby("version", sort=False):
        print("\n##", k)
        print(g[["pair", "scenes", "opp39", "apart4h", "apart1h", "opp39_per_day", "apart4h_per_day", "apart1h_per_day"]].to_string(index=False))
        print(g[["pair", "apart4h_days0_pct", "apart4h_days2plus_pct", "apart1h_days0_pct", "apart1h_days2plus_pct"]].to_string(index=False))
        print(g[["pair", "buy", "sell", "brk", "ret", "hs", "stop_pips_med", "target_pips_med", "rr_med", "spread_pct_of_stop_med", "days_to_target_guide_med"]].to_string(index=False))

# 直し2の中身
print("\n直し2の中身")
for n in LAD:
    d0 = run(raw[n], h4="dir_h4_push", hs=False)
    d2 = res["2 直し1+2(主の表)"][n]
    k = lambda d: set(zip(d.time, d.side)) if len(d) else set()
    x = raw[n]
    y = version(x, True)
    pre = T.passed(y, (), "dir_h4_push") if len(y) else y
    print(NAME[n], "前", len(d0), "後", len(d2), "消えた", len(k(d0) - k(d2)), "増えた", len(k(d2) - k(d0)),
          "後の三尊", int((d2.form == "HS").sum()) if len(d2) else 0, "三尊の形なので使わない場面", int(d0.hs_shaped.sum()) if len(d0) else 0,
          "決まりを通る三尊の行", int((pre.form == "HS").sum()) if len(pre) else 0)

# ---- 5通貨
five, allrows = [], []
for cur in M.CURS:
    lads = {n: run(load(cur, n, "whole")) for n in LAD}
    x = pd.concat([lads[n] for n in LAD if len(lads[n])], ignore_index=True)
    x["currency"] = cur
    allrows.append(x)
    lab = "" if cur == "USDJPY" else M.LABEL
    for n in LAD:
        five.append(dict(currency=M.JA[cur], note=lab, pair=NAME[n], **stats(lads[n], False)))
    five.append(dict(currency=M.JA[cur], note=lab, pair="7組まとめ", **stats(x, True)))
    old = {n: run(load(cur, n, "whole"), h4="dir_h4_hl", hs=False) for n in LAD}
    y = pd.concat([old[n] for n in LAD if len(old[n])], ignore_index=True)
    five.append(dict(currency=M.JA[cur], note=lab, pair="参考: 直す前の作り 7組まとめ", **stats(y, True)))
A = pd.concat(allrows, ignore_index=True)
sg = np.where(A.side == "long", 1, -1)
A["usd"] = [f"円の組{s:+d}" if c == "EURJPY" else f"ドル{s * (1 if c == 'USDJPY' else -1):+d}" for c, s in zip(A.currency, sg)]
for hours in (1, 4):
    for lab, key in ((f"ドル円だけでない5通貨: 重なりを消さない(通貨ごとに{hours}時間あけた数の足し算)", None),
                     (f"5通貨: 同じドルの向きは{hours}時間以内を1つ", "usd")):
        if key is None:
            v = pd.concat([spaced_rows(g.reset_index(drop=True), hours) for _, g in A.groupby("currency")])
        else:
            v = spaced_rows(A, hours, key="usd")
        c = pd.Series(pd.to_datetime(v.time).dt.date).value_counts()
        z = np.array([c.get(day, 0) for day in DAYLIST])
        five.append(dict(currency="5通貨", note=M.LABEL, pair=lab, **{f"apart{hours}h": len(v), f"apart{hours}h_per_day": round(len(v) / DAYS, 3),
                    f"apart{hours}h_days0_pct": round(float((z == 0).mean() * 100), 1), f"apart{hours}h_days2plus_pct": round(float((z >= 2).mean() * 100), 1)}))
five = pd.DataFrame(five)
five.to_csv(M.OUT / "five_pairs.csv", index=False, encoding="utf-8-sig")
print("\n## 5通貨(主の表)  日数", DAYS)
print(five[["currency", "pair", "scenes", "opp39", "apart4h", "apart1h", "apart4h_per_day", "apart1h_per_day", "apart1h_days0_pct", "apart1h_days2plus_pct"]].to_string(index=False))
print(five[five.pair == "7組まとめ"][["currency", "buy", "sell", "brk", "ret", "hs", "stop_pips_med", "target_pips_med", "rr_med", "spread_pct_of_stop_med", "days_to_target_guide_med"]].to_string(index=False))


# ---- 後で絵にするための一覧
def entries(d, cur, tbl):
    if not len(d):
        return []
    k = M.SCALE if cur == M.CUR else (1 if cur.endswith("JPY") else 100)
    dec = 3 if k == 1 else 5
    px = lambda v: round(float(v) / k, dec)
    out = []
    for r in d.to_dict("records"):
        pts = [[t, px(p)] for t, p, _ in r["pattern_points"]]
        out.append(dict(currency=cur, note="" if cur == "USDJPY" else M.LABEL, table=tbl, ladder=NAME[r["ladder"]], side=r["side"], etype=r["etype"],
                        form=r["form"], decision_utc=r["time"], break_bar_time=r.get("brk_time"),
                        wave_start_time=r["wave_start_time"], wave_start=px(r["wave_start"]), wave_end_time=r["wave_end_time"], wave_end=px(r["wave_end"]),
                        pattern_points=json.dumps(pts), neck1_time=r["neck1"][0], neck1=px(r["neck1"][1]), neck2_time=r["neck2"][0], neck2=px(r["neck2"][1]),
                        entry=px(r["entry"]), stop=px(r["stop"]), stop_point_time=r["stop_point_time"], target=px(r["wave_end"]),
                        stop_pips=r["stop_pips"], target_pips=r["target_pips"], rr=round(float(r["rr_w"]), 2), spread_pips=round(float(r["spread_pips"]), 2),
                        days_to_target_guide=round(float(r["pace_days"]), 2)))
    return out


main = [e for x, c in zip(allrows, M.CURS) for e in entries(x, c, "主")]
pd.DataFrame(main).sort_values(["currency", "decision_utc"]).to_csv(M.OUT / "entries_main.csv", index=False, encoding="utf-8-sig")
s = [e for k, v in SEP.items() for n in LAD for e in entries(v[n], "USDJPY", k)]
pd.DataFrame(s).to_csv(M.OUT / "entries_separate.csv", index=False, encoding="utf-8-sig")
print("entries", len(main), len(s))
