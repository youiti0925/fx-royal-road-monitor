"""round25 の数の表。勝ち負けは計算しない。
python report25.py trend     T1 の候補の比べ(trend_tests.csv, trend_scenes.csv)
python report25.py counts    variants.csv, monthly.csv, scenes_BASE25.csv, counts.md(python entry25.py run の後)"""
import pickle
import sys

sys.dont_write_bytecode = True
import entry25 as G
import pandas as pd

MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
TESTS = [("a", "(a) 4時間足のダウ(直近2つの山も谷も切り上げ)"), ("a2", "(a+) a に加えて直近の谷を終値で割っていない"),
         ("b3", "(b3) 3日前より日足ATR×1以上進んだ"), ("b5", "(b5) 5日前より日足ATR×1以上進んだ"),
         ("c", "(c) 1時間足の20本・75本平均が順番どおりで両方同じ向き"), ("d3", "(d3) a と b3 の両方"), ("d5", "(d5) a と b5 の両方")]
CHOSEN = "b3"                      # report25 trend の数で選んだ(counts.md に理由)
T2 = "wait"                        # 15分足の向き直りを待って入る(counts.md に理由)
BASE = dict(f1=True, f2="k3", f3=0.5, t2=T2, t1=CHOSEN)
ALL23 = dict(f1=True, f2="k3", f3=0.4, f4a=True, f4b=True)
NO4 = dict(f1=True, f2="k3", f3=0.4)
# 点検役の判定(round24/eye_check_checker.csv、ドル円の分だけ)
RANGE = {"r23": [4, 11], "r22": [3, 19, 31, 35]}
GOOD = {"r23": [2, 3, 5, 6, 7, 9, 10, 14, 15, 16], "r22": [11]}
MSA_NOTREND = [2, 3, 4, 5, 6, 9]
NAMED_DAYS = ("2022-04-20", "2022-04-29", "2023-09-28")


def table(head, rows):
    return "\n".join(["| " + " | ".join(str(h) for h in head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def load():
    with open(G.cache_file(), "rb") as fh:
        return pickle.load(fh)


def judged():
    """点検役が見た場面(ドル円)の時刻と向き。"""
    H = G.B.HERE.parent
    p23 = pd.read_csv(H / "round23/pictures.csv", encoding="utf-8-sig")
    p22 = pd.read_csv(H / "round22/pictures.csv", encoding="utf-8-sig")
    msa = pd.read_csv(H.parent / "cycle_research/msa_build2/scenes_A_all.csv")
    out = []
    for group, ids in (("range", RANGE), ("good", GOOD)):
        for n in ids["r23"]:
            r = p23[p23.number == n].iloc[0]
            out.append(dict(group=group, scene=f"r23_{n:03d}", utc=r.decision_utc, side="long" if r.side == "買い" else "short"))
        for n in ids["r22"]:
            r = p22[p22.big_picture == f"pictures/C3_S1_{n:03d}_big.webp"].iloc[0]
            out.append(dict(group=group, scene=f"r22_C3_S1_{n:03d}", utc=r.decision_utc, side="long" if r.side == "買い" else "short"))
    for n in MSA_NOTREND:
        r = msa.iloc[(n - 1) * (len(msa) // 12)]
        out.append(dict(group="msa_notrend", scene=f"msa_A{n:02d}", utc=r.utc[:19], side="long" if r.side == 1 else "short"))
    return out


def trend():
    c = load()
    P = G.F.params()
    bars = G.F.all_bars(P)
    T = G.Trend(P, bars)
    none = G.scenes(c)
    no4 = G.scenes(c, **NO4)
    no4b = G.scenes(c, **dict(NO4, f4a=True))
    all23 = G.scenes(c, **ALL23)
    assert (len(none), len(all23), len(no4)) == (63, 16, 34), (len(none), len(all23), len(no4))     # round23 の表と同じ
    k = set(zip(all23.time, all23.side))
    named = no4b[[(t, s) not in k and t[:10] in NAMED_DAYS for t, s in zip(no4b.time, no4b.side)]]
    assert len(named) == 5, named[["time", "side"]]   # 04-20 は3つある(点検の文は「2つ」でどれか不明)ので、その日の全部を見る
    rows = judged() + [dict(group="named", scene=f"named {r.time[:16]}", utc=r.time, side=r.side) for r in named.itertuples()]
    s = pd.DataFrame([dict(x, **T.at(x["utc"], x["side"])) for x in rows])
    s.to_csv(G.OUT / "trend_scenes.csv", index=False, encoding="utf-8-sig")
    out = []
    n = lambda g: int((s.group == g).sum())
    for key, name in TESTS:
        kept = lambda g: int(s[s.group == g][key].sum())
        out.append(dict(test=key, name=name,
                        kept_of_63=int(none["t_" + key].sum()), kept_of_34=int(no4["t_" + key].sum()),
                        named_kept=f"{kept('named')}/{n('named')}", range_dropped=f"{n('range') - kept('range')}/{n('range')}",
                        good_kept=f"{kept('good')}/{n('good')}", msa_notrend_dropped=f"{n('msa_notrend') - kept('msa_notrend')}/{n('msa_notrend')}",
                        named_share=kept("named") / n("named"), range_share=1 - kept("range") / n("range"),
                        good_share=kept("good") / n("good")))
    o = pd.DataFrame(out)
    o["sum_named_range"] = (o.named_share + o.range_share).round(2)
    o["sum_named_range_good"] = (o.named_share + o.range_share + o.good_share).round(2)
    o.to_csv(G.OUT / "trend_tests.csv", index=False, encoding="utf-8-sig")
    print(o.drop(columns=["name"]).to_string())
    print(s[["group", "scene", "side"] + [k for k, _ in TESTS]].to_string())


def stats(d):
    n = len(d)
    m = d.time.str[:7].value_counts() if n else pd.Series(dtype=int)
    out = dict(scenes=n, per_month=round(n / 42, 2), per_year=round(n / 3.5, 1))
    for y, k in (("2022", "y2022"), ("2023", "y2023"), ("2024", "y2024"), ("2025", "y2025_half")):
        out[k] = int(d.time.str.startswith(y).sum()) if n else 0
    out.update(zero_months=sum(1 for x in MONTHS if not m.get(x, 0)),
               buys=int((d.side == "long").sum()) if n else 0, sells=int((d.side == "short").sum()) if n else 0)
    for k, col, dg in (("stop_median", "stop_pips", 1), ("target_median", "target_pips", 1), ("rr_median", "rr", 2),
                       ("minutes_median", "minutes", 0)):
        out[k] = round(float(d[col].median()), dg) if n else None
    out.update(stop_lt10=int((d.stop_pips < 10).sum()) if n else 0, target_gt100=int((d.target_pips > 100).sum()) if n else 0)
    return out


def variants():
    v = [("22回目のまま(足切りなし)", {}), ("足切りなし + T2 その足で見る", dict(t2="strict")), ("足切りなし + T2 待つ", dict(t2="wait")),
         ("23回目の全部", ALL23), ("土台: F1+F2+F3 40%(流れの追加なし)", NO4),
         ("土台 F3 50%", dict(NO4, f3=0.5)), ("土台 F3 なし", dict(NO4, f3="off")),
         ("土台 40% + T2 その足で見る", dict(NO4, t2="strict")), ("土台 40% + T2 待つ", dict(NO4, t2="wait")),
         ("土台 50% + T2 その足で見る", dict(NO4, f3=0.5, t2="strict")), ("土台 50% + T2 待つ", dict(NO4, f3=0.5, t2="wait"))]
    for key, _ in TESTS:
        v += [(f"T1({key}) 40%", dict(NO4, t1=key)), (f"T1({key}) 40% + T2 待つ", dict(NO4, t1=key, t2="wait")),
              (f"T1({key}) 50% + T2 その足で見る", dict(NO4, f3=0.5, t1=key, t2="strict")),
              (f"T1({key}) 50% + T2 待つ", dict(NO4, f3=0.5, t1=key, t2="wait")),
              (f"T1({key}) F3なし + T2 待つ", dict(NO4, f3="off", t1=key, t2="wait"))]
    return v


def counts():
    c = load()
    var, mon = [], []
    for name, flags in variants():
        d = G.scenes(c, **flags)
        var.append(dict(filters=name, **stats(d)))
        m = d.time.str[:7].value_counts() if len(d) else pd.Series(dtype=int)
        mon += [dict(filters=name, month=k, scenes=int(m.get(k, 0))) for k in MONTHS]
    var = pd.DataFrame(var)
    G.OUT.mkdir(parents=True, exist_ok=True)
    var.to_csv(G.OUT / "variants.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(mon).to_csv(G.OUT / "monthly.csv", index=False, encoding="utf-8-sig")
    base = G.scenes(c, **BASE)
    base.insert(0, "number", range(1, len(base) + 1))
    base.to_csv(G.OUT / "scenes_BASE25.csv", index=False, encoding="utf-8-sig")
    tr = pd.read_csv(G.OUT / "trend_tests.csv", encoding="utf-8-sig")
    fmt = lambda v: "—" if pd.isna(v) else (int(v) if float(v) == int(v) else v)
    cols = [("数", "scenes"), ("月", "per_month"), ("年", "per_year"), ("2022", "y2022"), ("2023", "y2023"), ("2024", "y2024"),
            ("25前半", "y2025_half"), ("0の月", "zero_months"), ("買", "buys"), ("売", "sells"), ("損切", "stop_median"),
            ("利確", "target_median"), ("利/損", "rr_median"), ("底から分", "minutes_median"), ("損10未満", "stop_lt10"),
            ("利100超", "target_gt100")]
    rows = lambda names: [[n] + [fmt(var[var.filters == n].iloc[0][k]) for _, k in cols] for n in names]
    head = ["組"] + [a for a, _ in cols]
    m = base.time.str[:7].value_counts()
    head_md = (G.B.HERE / "counts25_head.md").read_text(encoding="utf-8")
    out = [head_md, "## T1 流れの見方の候補(時刻と向きだけで判定。判定に使った場面は点検役が見たドル円の場面)", "",
           table(["候補", "足切りなし63のうち残る", "23回目の土台34のうち残る", "名指しの日の強い流れ5のうち残る", "横ばい・若い6のうち落ちる",
                  "まとも11のうち残る", "MSAの流れ無し6のうち落ちる", "名指し+横ばい(2が満点)"],
                 [[r["name"], r.kept_of_63, r.kept_of_34, r.named_kept, r.range_dropped, r.good_kept, r.msa_notrend_dropped, r.sum_named_range]
                  for _, r in tr.iterrows()]), "",
           "## 足切りごとの数(S1+S6、C3+C2。損切・利確は pips の真ん中の値)", "", table(head, rows([n for n, _ in variants()])), "",
           f"## BASE25 = F1 + F2(3本) + F3(50%) + T1({CHOSEN}) + T2(待つ)", "",
           table(head, [["BASE25"] + [fmt(stats(base)[k]) for _, k in cols]]), "", "月ごと", "",
           table(["年"] + [f"{i}月" for i in range(1, 13)],
                 [[y] + [int(m.get(f"{y}-{i:02d}", 0)) if f"{y}-{i:02d}" in MONTHS else "" for i in range(1, 13)]
                  for y in (2022, 2023, 2024, 2025)]), "",
           "0の月: " + "、".join(x for x in MONTHS if not m.get(x, 0)), "",
           "内訳: " + "、".join(f"{a} {b} {n}" for (a, b), n in base.groupby(["ladder", "form"]).size().items()), ""]
    tail = G.B.HERE / "counts25_tail.md"
    (G.OUT / "counts.md").write_text("\n".join(out) + "\n" + (tail.read_text(encoding="utf-8") if tail.exists() else ""), encoding="utf-8")
    print(var[["filters", "scenes", "per_month", "zero_months", "stop_median", "target_median", "rr_median", "minutes_median"]].to_string())


if __name__ == "__main__":
    {"trend": trend, "counts": counts}[sys.argv[1]]()
