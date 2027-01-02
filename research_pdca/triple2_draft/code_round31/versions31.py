"""round31: 版ごとの場面を選んで数える。build31.py の後に python versions31.py。成績は計算しない。"""
import pickle

import lib31 as B
from lib31 import F, R, np, pd
import build31 as Bd
import record as Rc
import switches as Sw
import lines as L

Rc.ROUND_STEP = 10.0                       # K10 点検の読み: キリ番は10円ごと
OUT, CAND = B.OUT, Bd.CAND
MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
ORD = {"A": 0, "B": 1, "S": 2}
HOLES = [("2023-06-30", "2023-07-10"), ("2024-08-23", "2024-09-02"), ("2024-12-13", "2025-01-13"), ("2025-06-20", "2025-06-28")]
REQUIRED = ("K03", "K05", "K06", "K09", "K10", "K25", "K27", "K28", "K30", "K40", "K49", "K50")
RULE_NAME = {"K03": "指標の前後60分は入らない", "K05": "158〜162円では買わない", "K06": "急な値動きの最中は入らない",
             "K09": "上の足の戻り帯に来てから", "K10": "すぐ先に大きな線・10円の区切りがあれば入らない", "K25": "線が狭まる中では入らない",
             "K27": "抜けてすぐは、ためがある時だけ", "K28": "抜けた次の足も続いた時だけ(抜けてすぐ)", "K30": "根拠が2つ以上",
             "K40": "帯の中で反転の足", "K49": "5つの見方のうち3つ以上", "K50": "6つの質問", "SELL4H": "売りは4時間足も下向きの時だけ"}


def load_book():
    P, bars = B.load()
    Bd.switch("base")
    return Rc.Book(P, bars)


def cands(*names):
    d = pd.concat([pd.read_pickle(CAND / f"{n}.pkl") for n in names], ignore_index=True)
    return d


class Ctx:
    def __init__(self, book):
        self.book, self.cache = book, {}

    def dead(self, r):
        """損切りを取る足より後、判断の足までに、損切りの値段に触れたか(K53)。"""
        m15 = self.book.bars["M15"]
        sb = int(r.right_i) if r.form == "hs" else int(r.low_i if r.kind == "S" else r.anchor_i)
        i = int(r.i)
        if sb >= i:                                                    # 形の一番安い足が判断の足そのもの(後の足は無い)
            assert r.kind == "S"
            return False
        if r.side == "long":
            return bool(m15.l.values[sb + 1:i + 1].min() <= r.stop3 + 1e-9)
        return bool(m15.h.values[sb + 1:i + 1].max() >= r.stop3 - 1e-9)

    def x(self, r):
        key = (r.kind, r.side, r.i, r.end_i, r.brk_i, r.entry, r.stop3, r.neck)
        if key not in self.cache:
            book, sign = self.book, 1 if r.side == "long" else -1
            T = np.datetime64(pd.Timestamp(r.time))
            x = Rc.one(book, r)
            fall = False
            for tf, n in (("H4", 6), ("D", 3)):                        # K06 点検の読み: 大きい足の急落
                v = book.view(sign, tf, T).iloc[-(n + 1):]
                rng = (v.h.values[1:] - v.l.values[1:]) >= Rc.CRISIS * v.atr.values[:-1]
                fall |= bool((rng & (v.c.values[1:] < v.o.values[1:])).any())
            conv = x["converging"]
            for tf in ("H1", "M15"):                                   # K25 点検の読み: 1時間足・15分足でも見る
                v = book.view(sign, tf, T).iloc[-300:].reset_index(drop=True)
                conv |= Rc.inside_converging(v, L.slanted(v), sign * r.entry)
            strong = any(h["strong"] for h in x["horizontal"].values())
            x.update(big_fall=fall, conv_all=conv, drawable=bool(x["lines"]["support"]["final"] is not None or x["flips"] or strong))
            self.cache[key] = x
        return self.cache[key]


def passes(rule, r, x):
    candle = x["eight"]["ローソク足"] == 1
    if rule == "K03":
        return not (x["calendar"]["covered"] and x["calendar"]["near"])
    if rule == "K05":
        return not x["band"]
    if rule == "K06":
        return not (x["crisis"] or x["big_fall"])
    if rule == "K09":
        return x["in_zone"]
    if rule == "K10":
        return x["wall_dist"] > Rc.WALL
    if rule == "K25":
        return not x["conv_all"]
    if rule == "K27":
        return r.kind == "B" or x["buildup"]
    if rule == "K30":
        return int(r.retrace >= Rc.ZONE_AXIS[0]) + 1 + int(x["axis_c"]) >= Sw.AXES_MIN     # 50%以上に届いた
    if rule == "K40":
        return x["reversal"] is not None
    if rule == "K49":
        return int(x["eight"]["ダウ"] == 1) + int(x["line_below"]) + int(x["ind"]["ma"] == 1) + int(x["ind"]["osc"] == 1) + int(candle) >= 3
    if rule == "K50":
        return x["dirs"]["H4"] in ("up", "down") and x["drawable"] and candle
    if rule == "SELL4H":                                               # 売りの別の読み: 4時間足の向きにそろえる(K08・K15・K50の3番)
        return r.side == "long" or x["favour"]["H4"] == 1
    raise KeyError(rule)


def score(r, x):
    """望ましい・理想と書かれた決まりは点にするだけ(外さない)。"""
    got = {"K29 3つそろう": x["axis_count"] == 3, "K31 50〜61.8%": x["axis_a"], "K42 大きい確認の足": x["confirm"],
           "K48 反対なし": -1 not in x["eight"].values()}
    if r.kind == "B":
        got["K43 戻りの深さ"] = 0.3 <= x["retest_depth_atr"] <= 1.0
    return sum(got.values()), len(got), "・".join(k for k, v in got.items() if v)


def choose(ctx, d, rules=(), gap=False, onebar=False, dead=True, zone=None):
    if "K28" in rules:                                                 # 次の足の確かめは抜けてすぐ(と形の抜け)だけ
        brk = d[d.kind != "B"].reset_index(drop=True)
        moved = Sw.next_bar(ctx.book, brk)
        d = pd.concat([d[d.kind == "B"], moved], ignore_index=True)
        d = d.astype({k: int for k in ("i", "brk_i", "end_i", "low_i")})
    lo, hi = zone or F.ZONES["Z3"]
    m = ~d.daily_bad.astype(bool) & (d.retrace >= lo) & (d.retrace <= hi) & ~d.same_bar.astype(bool)
    if gap:
        m &= ~d.gap_bad.astype(bool)
    if onebar:
        m &= d.one_bar <= F.V.num("W12", r"波の ([\d.]+)")
    d = d[m]
    if dead and len(d):
        d = d[[not ctx.dead(r) for r in d.itertuples()]]
    for rule in [k for k in rules if k != "K28"]:
        if len(d):
            d = d[[passes(rule, r, ctx.x(r)) for r in d.itertuples()]]
    d = d.assign(o=d.kind.map(ORD)).sort_values(["i", "side", "o"]).drop_duplicates(["side", "end_i", "kind"])
    d = d.drop_duplicates(["i", "side"]).drop(columns="o")
    d = d.assign(stop=d.stop3)
    d["rr"] = ((d.g1 - d.entry) / (d.entry - d.stop)).round(3)
    d = d[d.rr >= F.V.num("X02", r"([\d.]+) 倍")].reset_index(drop=True)
    d["stop_pips"] = ((d.entry - d.stop).abs() * 100).round(1)
    d["target_pips"] = ((d.g1 - d.entry).abs() * 100).round(1)
    return d


def scenes(d):
    return d.sort_values(["i", "side"]).drop_duplicates(["side", "end_i"])


def keys(d):
    return set(zip(d.side, d.end_i))


def stat(name, d):
    f = scenes(d)
    mon = f.time.astype(str).str[:7].value_counts()
    r = dict(version=name, scenes=len(f), entries=len(d), per_month=round(len(f) / 42, 2), per_year=round(len(f) / 3.5, 1),
             zero_months=sum(1 for m in MONTHS if m not in mon), buy=int((f.side == "long").sum()), sell=int((f.side == "short").sum()),
             stop_med=round(float(f.stop_pips.median()), 1) if len(f) else "", target_med=round(float(f.target_pips.median()), 1) if len(f) else "")
    r.update({f"y{y}": int((f.time.astype(str).str[:4] == y).sum()) for y in ("2022", "2023", "2024", "2025")})
    r.update({f"kind_{k}": int((d.kind == k).sum()) for k in "ABS"})
    return r


def holes_of(book, r):
    """大きい波の始まり(または形の始まり)から判断の足までに、値段の穴がかかるか。"""
    start = book.bars["H4"].t.iloc[int(r.wave_start_h4)]
    end = pd.Timestamp(r.time)
    shape_start = book.bars["M15"].t.iloc[int(r.s if r.kind == "S" else r.test1_i)]
    hit = lambda a: [f"{x}〜" for x, y in HOLES if a < pd.Timestamp(y) and end > pd.Timestamp(x)]
    return " ".join(hit(start)), " ".join(hit(shape_start))


def versions(ctx):
    """戻り値: {名前: 行}。"""
    pres0, pres = cands("present_nofix"), cands("present")
    base0, base = cands("base_nofix"), cands("base")
    s3, s2 = cands("s3"), cands("s2")
    join = lambda a, b: pd.concat([a, b], ignore_index=True)
    B3, B2 = join(base, s3), join(base, s2)
    V = {}
    V["今の版(11)"] = choose(ctx, pres0, gap=True, onebar=True, dead=False)
    V["今の版+直し"] = choose(ctx, pres, gap=True, onebar=True)
    V["BASE31(直し前)"] = choose(ctx, base0, dead=False)
    V["BASE31"] = choose(ctx, base)
    V["BASE31+形(3点)"] = choose(ctx, B3)
    V["BASE31+形(2点)"] = choose(ctx, B2)
    for label, d in (("BASE31", base), ("BASE31+形(3点)", B3), ("BASE31+形(2点)", B2)):
        V[label + "+必須(売りも買いと同じ)"] = choose(ctx, d, REQUIRED)
        V[label + "+必須(売りは4時間足に合わせる)"] = choose(ctx, d, REQUIRED + ("SELL4H",))
    return V, dict(pres=pres, base=base, B3=B3, B2=B2, base0=base0, s3=s3, s2=s2)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    book = load_book()
    ctx = Ctx(book)
    V, C = versions(ctx)
    ref = pd.read_csv(B.SNAP / "research_pdca/triple2_draft/round16/scenes_L0.csv", encoding="utf-8-sig")
    p = V["今の版(11)"]
    assert len(p) == len(ref) == 14 and list(p.time) == list(ref.time) and np.allclose(p.entry, ref.entry) and np.allclose(p.stop, ref.stop3)
    print("present version reproduced: 11 scenes 14 entries")

    stats = pd.DataFrame([stat(k, v) for k, v in V.items()])
    stats.to_csv(OUT / "counts.csv", index=False, encoding="utf-8-sig")
    print(stats.to_string(index=False), flush=True)
    month = pd.DataFrame({k: scenes(v).time.astype(str).str[:7].value_counts().reindex(MONTHS, fill_value=0) for k, v in V.items()})
    month.to_csv(OUT / "monthly.csv", encoding="utf-8-sig")
    for k, v in V.items():
        v.to_pickle(B.SCR / f"ver_{list(V).index(k)}.pkl")

    # 必須の決まり1つずつの損失
    rows = []
    for label, d, plain in (("BASE31", C["base"], "BASE31"), ("BASE31+形(3点)", C["B3"], "BASE31+形(3点)"), ("BASE31+形(2点)", C["B2"], "BASE31+形(2点)")):
        start = V[plain]
        for reading, extra in (("売りも同じ", ()), ("売りは4時間足", ("SELL4H",))):
            allr = REQUIRED + extra
            full = choose(ctx, d, allr)
            for k in allr:
                one = choose(ctx, d, (k,))
                out = choose(ctx, d, tuple(z for z in allr if z != k))
                rows.append(dict(base=label, sell=reading, rule=k, name=RULE_NAME[k], scenes_before=len(scenes(start)), entries_before=len(start),
                                 scenes_alone=len(scenes(one)), entries_alone=len(one), lost_scenes=len(keys(start) - keys(one)),
                                 new_scenes=len(keys(one) - keys(start)), all_scenes=len(scenes(full)),
                                 all_without_this=len(scenes(out)), entries_without_this=len(out)))
    loss = pd.DataFrame(rows).drop_duplicates(["base", "sell", "rule"])
    loss.to_csv(OUT / "loss_per_rule.csv", index=False, encoding="utf-8-sig")
    print(loss[loss.base == "BASE31+形(3点)"].drop(columns=["name", "base"]).to_string(index=False), flush=True)

    # AI の絞り1つだけを BASE31 に戻す / 残した AI の決めも外す
    rows = []
    b = V["BASE31"]
    for name, kw, src in (("27本待つ(W1)", {}, "f_w1"), ("戻りはネックの近く(W2)", {}, "f_w2"), ("右肩の離れ(R1)", {}, "f_r1"),
                          ("大きい抜け・遠い抜けは追わない(R2)", {}, "f_r2"), ("週の始まりの抜け(R3)", {}, "f_r3"),
                          ("左の谷の場所(H2B)", {}, "f_h2b"), ("週末・穴の隣の形を捨てる(C03)", dict(gap=True), "base"),
                          ("急な1本の波を捨てる(W12)", dict(onebar=True), "base"), ("(残した物を外す)戻り待ち24本(E07)", {}, "x_wait"),
                          ("(残した物を外す)戻りの帯 38.2〜78.6%(Z01)", dict(zone=(0.0, 1.0)), "base")):
        d = choose(ctx, cands(src), **kw)
        rows.append(dict(item=name, scenes=len(scenes(d)), entries=len(d), lost=len(keys(b) - keys(d)), gained=len(keys(d) - keys(b))))
    pd.DataFrame(rows).to_csv(OUT / "ai_filters.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string(index=False), flush=True)

    # 直し(損切りに触れた形)
    rows = []
    for name, d, kw in (("今の版", C["pres"], dict(gap=True, onebar=True)), ("BASE31", C["base"], {})):
        src = cands("present_nofix" if name == "今の版" else "base_nofix")
        a, b2 = choose(ctx, src, dead=False, **kw), choose(ctx, d, **kw)
        for r in a.itertuples():
            if ctx.dead(r):
                rep = b2[(b2.side == r.side) & (b2.end_i == r.end_i)]
                rows.append(dict(version=name, side=r.side, kind=r.kind, time=r.time, stop=r.stop,
                                 after="場面ごと消える" if rep.empty else "別の入り " + " / ".join(rep.kind + " " + rep.time)))
    pd.DataFrame(rows, columns=["version", "side", "kind", "time", "stop", "after"]).to_csv(OUT / "dead_fix.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string(index=False))
    for n in ("s3", "s2"):
        print(n, "shape rows", len(C[n]), "rows touching own stop:", sum(ctx.dead(r) for r in C[n].itertuples()))

    # 場面10(2025-03-28 12:45)と指標の決まり
    p10 = V["今の版+直し"]
    r10 = p10[p10.time.astype(str).str.startswith("2025-03-28 12:45")]
    assert len(r10) == 1
    s_, e_ = r10.side.iloc[0], r10.end_i.iloc[0]
    rows = []
    for name, d, rules, kw in (("今の版(直し)", C["pres"], (), dict(gap=True, onebar=True)), ("今の版+K03", C["pres"], ("K03",), dict(gap=True, onebar=True)),
                               ("BASE31+形(3点)", C["B3"], (), {}), ("BASE31+形(3点)+K03", C["B3"], ("K03",), {}),
                               ("BASE31+形(3点)+必須", C["B3"], REQUIRED, {})):
        o = choose(ctx, d, rules, **kw)
        o = o[(o.side == s_) & (o.end_i == e_)]
        rows.append(dict(version=name, side=s_, entries=" / ".join(f"{r.kind} {r.time} {r.entry}" for r in o.itertuples()) or "無し(場面ごと消える)"))
    pd.DataFrame(rows).to_csv(OUT / "k03_scene10.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string(index=False))
    print(ctx.x(next(r10.itertuples()))["calendar"])

    # 場面の表(点・穴)
    for tag, key in (("req", "BASE31+形(3点)+必須(売りも買いと同じ)"), ("shapes", "BASE31+形(3点)"), ("req4h", "BASE31+形(3点)+必須(売りは4時間足に合わせる)")):
        d = V[key].sort_values(["time", "side"]).reset_index(drop=True)
        sc = {k: n + 1 for n, k in enumerate(dict.fromkeys(zip(d.side, d.end_i)))}
        d.insert(0, "scene", [sc[(r.side, r.end_i)] for r in d.itertuples()])
        extra = []
        for r in d.itertuples():
            a, b2, names = score(r, ctx.x(r))
            h1, h2 = holes_of(book, r)
            extra.append(dict(score=a, score_of=b2, score_items=names, hole_wave=h1, hole_shape=h2,
                              in_present=(r.side, r.end_i) in keys(V["今の版(11)"])))
        d = pd.concat([d, pd.DataFrame(extra)], axis=1)
        d.to_csv(OUT / f"scenes_{tag}.csv", index=False, encoding="utf-8-sig")
        print(tag, len(d), "rows", d.scene.max() if len(d) else 0, "scenes; hole-spanning scenes", d[(d.hole_wave != "") | (d.hole_shape != "")].scene.nunique())
