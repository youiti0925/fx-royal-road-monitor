"""round40: 回数の表。成績は計算しない。 python tab40.py -> tables.csv ほか"""
import json

import lib40 as B
from lib40 import np, pd


def groups(d, label=False):
    """別々の機会の数: 同じ向きで、4時間以内か、同じ押し(波の端の足)なら1つ。種類が違っても同じ。"""
    if not len(d):
        return np.zeros(0, int) if label else 0
    x = d.assign(when=pd.to_datetime(d.time), pos=range(len(d)))
    parent = list(range(len(d)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for _, g in x.groupby("side"):
        g = g.sort_values("when")
        p, w = g.pos.values, g.when.values
        for a in range(len(p) - 1):
            if w[a + 1] - w[a] <= np.timedelta64(4, "h"):
                parent[find(p[a + 1])] = find(p[a])
        for _, h in g.groupby("end_i"):
            q = h.pos.values
            for b in q[1:]:
                parent[find(b)] = find(q[0])
    root = np.array([find(i) for i in range(len(d))])
    return root if label else len(set(root))


def stats(d):
    n = len(B.WEEKS)
    if not len(d):
        return dict(入り=0, 別々の機会=0, 週に=0.0, 週1回に対して="0%", 週3回に対して="0%", 機会の無い週=n)
    root = groups(d, True)
    first = d.assign(root=root).sort_values("time").drop_duplicates("root")
    weeks = set(pd.to_datetime(first.time).dt.to_period("W-SUN"))
    k = len(first)
    mid = lambda c, r=1: round(float(d[c].median()), r)
    return {"入り": len(d), "別々の機会": k, "週に": round(k / n, 2), "週1回に対して": f"{100 * k / n:.0f}%", "週3回に対して": f"{100 * k / n / 3:.0f}%",
            "機会の無い週": sum(w not in weeks for w in B.WEEKS), "買い": int((first.side == "long").sum()), "売り": int((first.side == "short").sum()),
            "損切り_中央_銭": mid("stop_pips"), "利確_中央_銭": mid("dist"), "利確は1日の値幅の何日分_中央": mid("adrs"),
            "その波の速さで何日_中央": mid("days"), "何日_短い方1割": round(float(d.days.quantile(.1)), 1), "何日_長い方1割": round(float(d.days.quantile(.9)), 1),
            "費用が損切りの何%_中央": round(float((100 * d.spread / d.stop_pips).median()), 1), "費用が損切りの2割を超える入り": int((d.spread / d.stop_pips > .2).sum())}


def pick(d, types, target, part="main"):
    q = d[d.type.isin(types) & (d.target == target) & (d.part == part)]
    return q.assign(dist=q[f"dist_{target}"], adrs=q[f"adr_{target}"], days=q[f"days_{target}"])


T_ = {"far": "遠い線(波全体の端)", "near": "近い線(今の値段をはさむ波の端)"}
SETS = [("T0", ("T0",)), ("T1", ("T1",)), ("T2", ("T2",)), ("T3", ("T3",)), ("T4", ("T4",))]


def rows_of(d, pair):
    import gen40 as N
    out = []
    add = lambda name, q, tgt, note="": out.append(dict(通貨=pair, 入り方=name, 利確の線_AIの仮定=T_[tgt], **stats(q), メモ=note))
    for tgt in ("far", "near"):
        built = pick(d, ("T0",), tgt, "built")
        add("T0 今の作りのまま(38回目)", built, tgt)
        for k, ts in SETS:
            add(f"{k} {N.NAMES[k]}", pick(d, ts, tgt), tgt, "抜け1回・戻り1回まで" if k in ("T0", "T1", "T2") else "")
        for k in ("T5", "T6"):
            q = pick(d, (k,), tgt)
            add(f"{k} {N.NAMES[k]} 図・例のとおり", q, tgt, "所有者に聞く: 根拠の数の決まりでは1つだけの物を含む")
            add(f"{k} {N.NAMES[k]} 根拠2つ以上だけ", q[q.axis_n >= 2], tgt)
        whole = pick(d, ("T0", "T1", "T3"), tgt)
        t5 = pick(d, ("T5",), tgt)
        t6 = pick(d, ("T6",), tgt)
        add("合計1: 波全体の版(T0+T3)", pick(d, ("T0", "T3"), tgt), tgt, "目標は週1回(M202)")
        add("合計2: ＋昔の線の入り(T1+T5根拠2つ+T6根拠2つ)", pd.concat([whole, t5[t5.axis_n >= 2], t6[t6.axis_n >= 2]]), tgt)
        strict = pd.concat([pick(d, ("T0", "T1", "T2", "T3", "T4"), tgt), t5[t5.axis_n >= 2], t6[t6.axis_n >= 2]])
        add("合計3: ＋最後の波の入り(T2+T4)= 資料の決まりを守った全部", strict, tgt, "最後の波は「別に記録」(M168)")
        add("合計4: ＋図・例のとおりの入り(根拠1つを含む)", pd.concat([pick(d, ("T0", "T1", "T2", "T3", "T4"), tgt), t5, t6]), tgt, "所有者に聞く")
        poor = pick(d, ("T0", "T1", "T2"), tgt, "all")
        poor = poor[(poor.kind == "T") | (poor["shape"] == "tri_sym")]
        add("別の行: 形の線への戻りと、両側がせばまる三角", poor, tgt, "38回目の点検で絵が悪かった物。上の合計に入れていない")
    return out


def main():
    allrows = []
    for pair in B.PAIRS:
        f = B.SCR / f"table_{pair}.pkl"
        if not f.exists():
            print("無い", pair)
            continue
        d = pd.read_pickle(f)
        r = pd.DataFrame(rows_of(d, pair))
        if pair != "USDJPY":
            r["メモ"] = B.ASK_LABEL + ("。" + r["メモ"]).where(r["メモ"] != "", "")
            r = r[["通貨", "入り方", "利確の線_AIの仮定", "入り", "別々の機会", "週に", "週1回に対して", "週3回に対して", "機会の無い週", "メモ"]]
        else:
            r.to_csv(B.OUT / "table_usdjpy.csv", index=False, encoding="utf-8-sig")
            print(r.drop(columns=["メモ"]).to_string(index=False))
            d.to_csv(B.OUT / "entries_usdjpy.csv", index=False, encoding="utf-8-sig")
        allrows.append(r[["通貨", "入り方", "利確の線_AIの仮定", "入り", "別々の機会", "週に", "機会の無い週"]])
    a = pd.concat(allrows)
    s = a.pivot_table(index=["利確の線_AIの仮定", "入り方"], columns="通貨", values="別々の機会", sort=False).astype(int)
    s = s[[p for p in B.PAIRS if p in s]]
    s["5通貨の合計"] = s.sum(axis=1)
    s["週に"] = (s["5通貨の合計"] / len(B.WEEKS)).round(2)
    s["札"] = B.ASK_LABEL
    s.reset_index().to_csv(B.OUT / "five_pairs.csv", index=False, encoding="utf-8-sig")
    print(s.drop(columns="札").to_string())
    five = []
    for tgt in ("far", "near"):                              # 5通貨を足した週(同じ日に同じドルの向きで重なる物をまとめた数も)
        ds = {p: pd.read_pickle(B.SCR / f"table_{p}.pkl") for p in B.PAIRS}
        for name, types in (("合計1: 波全体の版(T0+T3)", ("T0", "T3")), ("合計3: 資料の決まりを守った全部", ("T0", "T1", "T2", "T3", "T4", "T5", "T6"))):
            firsts = []
            for p, d in ds.items():
                q = pick(d, types, tgt)
                q = q[~q.type.isin(["T5", "T6"]) | (q.axis_n >= 2)]
                f = q.assign(root=groups(q, True)).sort_values("time").drop_duplicates("root")
                usd = {"USDJPY": 1, "EURUSD": -1, "GBPUSD": -1, "AUDUSD": -1}.get(p, 0)
                firsts.append(f.assign(pair=p, dollar=[usd * (1 if s == "long" else -1) for s in f.side]))
            f = pd.concat(firsts)
            when = pd.to_datetime(f.time)
            weeks = when.dt.to_period("W-SUN")
            key = [f"{w}{a if a else p + s}" for w, a, p, s in zip(when.dt.date, f.dollar, f.pair, f.side)]
            per = weeks.value_counts().reindex(B.WEEKS, fill_value=0)
            five.append(dict(札=B.ASK_LABEL, 利確の線_AIの仮定=T_[tgt], 何=name, 別々の機会=len(f), 週に=round(len(f) / len(B.WEEKS), 2), 同じ日に同じドルの向きは1つ=len(set(key)),
                             その週平均=round(len(set(key)) / len(B.WEEKS), 2), 機会の無い週=int((per == 0).sum()), 週3回以上の週=int((per >= 3).sum()), 全部の週=len(B.WEEKS)))
    pd.DataFrame(five).to_csv(B.OUT / "five_pairs_weeks.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(five).drop(columns="札").to_string())
    c = [dict(通貨=p, 入り方=k, 段や落ちた決まり=a, 行=b) for p in B.PAIRS if (B.SCR / f"counts_{p}.json").exists()
         for k, v in json.load(open(B.SCR / f"counts_{p}.json")).items() for a, b in v.items()]
    pd.DataFrame(c).to_csv(B.OUT / "drops_by_rule.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
