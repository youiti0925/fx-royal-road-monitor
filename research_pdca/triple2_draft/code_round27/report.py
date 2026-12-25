"""round27 の表。勝ち負けは計算しない。run_big/small/msa を全部の通貨で流した後に:  python report.py"""
import json
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import pair as PR
import run_conds as RC

S, LABEL, PAIRS, JA = PR.SCRATCH, PR.LABEL, PR.PAIRS, PR.JA
D = PR.REPO / "research_pdca"
OUT = D / "triple2_draft/round27"
MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
WEEKS = pd.date_range("2022-01-03", "2025-06-23", freq="7D")
METHODS = [("big", "大きい波(16回目)"), ("msa", "周期・MSA(3回目、本体)"), ("msa50", "周期・MSA(1時間足のダウなし)"), ("small", "細かい版(25回目)")]
SC = {"USDJPY": 100, "EURJPY": 100}


def load(m, p, tag=""):
    with open(S / f"{'msa' if m == 'msa50' else m}_{p}{tag}.pkl", "rb") as fh:
        return pickle.load(fh)


def msa_frame(rows):
    d = pd.DataFrame(rows)
    if len(d):
        d["utc"] = [str(x.tz_localize(None)) for x in d.utc]
    return d


def unify(method, p, res):
    """どの手法も同じ列へ: method pair side time(判断の時 UTC) entry stop target stop_pips target_pips rr pull"""
    sc = SC.get(p, 10000)
    if method == "big":
        d = res["base"]
        d = d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "end_i"])
        u = dict(side=d.side, time=d.time, entry=d.entry, stop=d.stop, target=d.g1, pull=d.end_i.astype(str))
    elif method == "small":
        d = res["base"]
        u = dict(side=d.side, time=d.time, entry=d.entry, stop=d.stop, target=d.target, pull=pd.Series(res["keys"], index=d.index))
    else:
        d = msa_frame(res["base" if method == "msa" else "base50"])
        u = dict(side=np.where(d.side == 1, "long", "short"), time=d.utc, entry=d.entry, stop=d.stop, target=d.target, pull=d.top_i.astype(str))
    u = pd.DataFrame(u).reset_index(drop=True)
    u.insert(0, "method", method)
    u.insert(1, "pair", p)
    u["stop_pips"] = ((u.entry - u.stop).abs() * sc).round(1)
    u["target_pips"] = ((u.target - u.entry).abs() * sc).round(1)
    u["rr"] = ((u.target - u.entry) / (u.entry - u.stop)).round(3)
    return u


def stats(d):
    n = len(d)
    t = d.time.astype(str)
    med = lambda c, k: round(float(d[c].median()), k) if n else None
    mon = t.str[:7].value_counts()
    r = dict(scenes=n, per_month=round(n / 42, 2), per_year=round(n / 3.5, 1))
    for y in ("2022", "2023", "2024", "2025"):
        r["y" + y] = int(t.str.startswith(y).sum())
    r.update(buys=int((d.side == "long").sum()), sells=int((d.side == "short").sum()),
             stop_pips_median=med("stop_pips", 1), target_pips_median=med("target_pips", 1), target_over_stop_median=med("rr", 2),
             stop_under10=int((d.stop_pips < 10).sum()), stop_under10_share=round(float((d.stop_pips < 10).mean()), 2) if n else None,
             zero_months=sum(1 for x in MONTHS if not mon.get(x, 0)))
    wk = (pd.to_datetime(t) - pd.to_timedelta(pd.to_datetime(t).dt.weekday, unit="D")).dt.normalize()
    c = wk.value_counts()
    r["zero_weeks_of_182"] = sum(1 for w in WEEKS if not c.get(w, 0))
    return r


def once_pull(d):
    """同じ手法の中で、同じ通貨・同じ向き・同じ押しは最初の1回。"""
    return d.sort_values(["time", "pair", "side"]).drop_duplicates(["method", "pair", "side", "pull"])


def dedupe(d, hours=4):
    """同じ通貨・同じ向きで、前に残した物から4時間以内は1つ(早い方)。"""
    order = {m: i for i, (m, _) in enumerate(METHODS)}
    d = once_pull(d).assign(t=lambda x: pd.to_datetime(x.time), o=lambda x: x.method.map(order)).sort_values(["t", "o", "pair", "side"])
    last, keep, ids, merged = {}, [], [], {}
    for r in d.itertuples():
        k = (r.pair, r.side)
        ok = k not in last or r.t - last[k][0] > pd.Timedelta(hours=hours)
        keep.append(ok)
        if ok:
            last[k] = (r.t, len(ids))
            ids.append(k)
            merged[len(ids) - 1] = [r.method]
        else:
            merged[last[k][1]].append(r.method)
    out = d[keep].drop(columns="o").reset_index(drop=True)
    out["methods"] = ["+".join(sorted(set(merged[i]))) for i in range(len(out))]
    return out


def cur(pair, side):
    s = 1 if side == "long" else -1
    return {(pair[:3], s), (pair[3:], -s)}


def coincide(d, hours=4):
    """別の通貨の組どうしで、4時間以内に同じ通貨を同じ向き。戻り値: 組の数, 入っている場面, つながりを1つにした数。"""
    recs = list(d.itertuples())
    root = list(range(len(recs)))

    def find(x):
        while root[x] != x:
            x = root[x]
        return x
    n, inv, by = 0, set(), {}
    for i, a in enumerate(recs):
        for j in range(i + 1, len(recs)):
            b = recs[j]
            if b.t - a.t > pd.Timedelta(hours=hours):
                break
            same = cur(a.pair, a.side) & cur(b.pair, b.side)
            if a.pair != b.pair and same:
                n += 1
                inv |= {i, j}
                (c, s), = same
                by[(c, s)] = by.get((c, s), 0) + 1
                root[find(i)] = find(j)
    return n, len(inv), len({find(i) for i in range(len(recs))}), by


def md(head, rows):
    return "\n".join(["| " + " | ".join(str(h) for h in head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join("—" if x is None else str(x) for x in r) + " |" for r in rows])


def save(d, name):
    d = d.copy()
    d.insert(0, LABEL, "")
    d.to_csv(OUT / name, index=False, encoding="utf-8-sig")


def reproduce():
    lines = []
    # 大きい波
    a = load("big", "USDJPY")["base"].reset_index(drop=True)
    tmp = S / "repro_big.csv"
    a.to_csv(tmp, index=False, encoding="utf-8-sig")
    x, y = pd.read_csv(tmp, encoding="utf-8-sig"), pd.read_csv(D / "triple2_draft/round16/scenes_L0.csv", encoding="utf-8-sig")
    pd.testing.assert_frame_equal(x, y, check_exact=True)
    same = tmp.read_bytes() == (D / "triple2_draft/round16/scenes_L0.csv").read_bytes()
    lines.append(f"大きい波: round16/scenes_L0.csv と {len(y)}行×{y.shape[1]}列が全部一致(ファイルのバイトも{'同じ' if same else '違う'})")
    # MSA
    res = load("msa", "USDJPY")
    t = msa_frame(res["base"])
    t["decided_jst"] = [str(pd.Timestamp(v).tz_localize("UTC").tz_convert("Asia/Tokyo")) for v in t.utc]
    y = pd.read_csv(D / "cycle_research/msa_build3/scenes.csv", encoding="utf-8-sig")
    assert len(t) == len(y) == 22
    for c in ("top_i", "low_i", "peak_i", "i", "side", "h1_dow", "h4_ok", "prog", "above_swing"):
        assert (t[c].values == y[c].values).all(), c
    for c in ("entry", "stop", "target", "level", "sd", "td"):
        assert np.abs(t[c].values - y[c].values).max() < 6e-5, c
    assert (t.time.astype(str).values == y.time.values).all() and (t.decided_jst.values == y.decided_jst.values).all()
    j = json.loads((D / "cycle_research/msa_build3/counts.json").read_text())
    row = j["table"][1]
    f = msa_frame(res["base50"])
    years = [int(sum(pd.Timestamp(v).year == yr for v in f.time)) for yr in (2022, 2023, 2024, 2025)]
    assert len(f) == row[1] and years == row[7:11], (len(f), years, row)
    assert res["shapes"] == j["shape"]
    lines.append(f"MSA: msa_build3/scenes.csv の22場面と一致(足の番号・値段・時刻)。ダウなし版は {len(f)} 場面で、元の表と年ごとの数も一致")
    # 細かい版
    a = load("small", "USDJPY")["base"]
    tmp = S / "repro_small.csv"
    a.to_csv(tmp, index=False, encoding="utf-8-sig")
    x, y = pd.read_csv(tmp, encoding="utf-8-sig"), pd.read_csv(D / "triple2_draft/round25/scenes_BASE25.csv", encoding="utf-8-sig")
    pd.testing.assert_frame_equal(x, y, check_exact=True)
    same = tmp.read_bytes() == (D / "triple2_draft/round25/scenes_BASE25.csv").read_bytes()
    lines.append(f"細かい版: round25/scenes_BASE25.csv と {len(y)}行×{y.shape[1]}列が全部一致(ファイルのバイトも{'同じ' if same else '違う'})")
    return lines


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    repro = reproduce()
    U = {(m, p): unify(m, p, load(m, p)) for m, _ in METHODS for p in PAIRS}
    for (m, p), u in U.items():
        save(u, f"scenes_{m}_{p}.csv")
    cat = lambda ms, ps: pd.concat([U[m, p] for m in ms for p in ps if len(U[m, p])] or [U[ms[0], ps[0]]]).reset_index(drop=True)
    per = []
    for m, name in METHODS:
        for p in PAIRS + ("ALL",):
            d = cat([m], PAIRS if p == "ALL" else [p])
            per.append(dict(method=m, method_ja=name, pair=p, **stats(d), scenes_one_per_pullback=len(once_pull(d))))
    per = pd.DataFrame(per)
    save(per, "per_pair.csv")

    combos, comb_rows, comb_md = [("A", "3手法(MSA本体)", ["big", "msa", "small"]), ("B", "3手法(MSAはダウなし)", ["big", "msa50", "small"])], [], []
    for key, name, ms in combos:
        for p in PAIRS + ("ALL",):
            ps = PAIRS if p == "ALL" else [p]
            raw = cat(ms, ps)
            d = dedupe(raw)
            st = stats(d)
            row = dict(set=key, set_ja=name, pair=p, before_dedupe=len(raw), **st,
                       in_two_or_more_methods=int(d.methods.str.contains("+", regex=False).sum()))
            if p == "ALL":
                n, inv, groups, by = coincide(d)
                row.update(cross_pair_couples=n, scenes_in_cross_pair=inv, scenes_if_cross_pair_merged=groups)
                save(d.drop(columns="t"), f"scenes_combined_{key}.csv")
                comb_md.append((key, name, by, d))
            comb_rows.append(row)
    comb = pd.DataFrame(comb_rows)
    save(comb, "combined.csv")

    loss = []
    for m in ("big", "msa", "msa50", "small"):
        conds = RC.BIG if m == "big" else RC.SMALL if m == "small" else RC.MSA
        res = {p: load(m, p) for p in PAIRS}
        for key, name, src, _ in conds:
            suf = "|50" if m == "msa50" else ""
            if m == "msa50" and key == "h1_dow":
                continue
            base = {p: len(U[m, p]) for p in PAIRS}
            wo = {p: len(res[p][key + suf]) for p in PAIRS}
            loss.append(dict(method=m, condition=key, condition_ja=name, label=src,
                             USDJPY_base=base["USDJPY"], USDJPY_without=wo["USDJPY"], USDJPY_removed=wo["USDJPY"] - base["USDJPY"],
                             ALL_base=sum(base.values()), ALL_without=sum(wo.values()), ALL_removed=sum(wo.values()) - sum(base.values()),
                             **{f"{p}_removed": wo[p] - base[p] for p in PAIRS[1:]}))
    loss = pd.DataFrame(loss)
    loss["_o"] = loss.method.map({"big": 0, "msa": 1, "msa50": 2, "small": 3})
    loss = loss.sort_values(["_o", "ALL_removed", "USDJPY_removed"], ascending=[True, False, False], kind="stable").drop(columns="_o")
    save(loss, "loss_table.csv")

    # ---- counts.md
    L = [f"**{LABEL}**", "", "# 27回目: 場面の数だけ(3つの手法 × 5通貨)。勝ち負けは計算していない", "",
         "観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません", "",
         "2022-01 から 2025-06(42か月)。決まりは元の回のまま(大きい波=16回目の4時間足の組、MSA=3回目、細かい版=25回目のBASE25)。",
         "ドル円以外は「もし見てよいなら」の数。どの計算も判断の足まで。", "", "## ドル円で元の表と同じになるか", ""] + [f"- {x}" for x in repro]
    cols = [("場面", "scenes"), ("月", "per_month"), ("年", "per_year"), ("2022", "y2022"), ("2023", "y2023"), ("2024", "y2024"), ("25前半", "y2025"),
            ("買", "buys"), ("売", "sells"), ("損切pips", "stop_pips_median"), ("利確pips", "target_pips_median"), ("利/損", "target_over_stop_median"),
            ("損10未満の割合", "stop_under10_share"), ("0の月", "zero_months")]
    jp = lambda p: "5通貨" if p == "ALL" else JA[p]
    for m, name in METHODS:
        L += ["", f"## {name}", "", md(["通貨"] + [a for a, _ in cols],
              [[jp(r["pair"])] + [r[k] for _, k in cols] for r in per[per.method == m].to_dict("records")])]
    ccols = [("重ねる前", "before_dedupe"), ("重複を除いた場面", "scenes"), ("月", "per_month"), ("年", "per_year"), ("2手法以上が同じ", "in_two_or_more_methods"),
             ("0の月(42中)", "zero_months"), ("0の週(182中)", "zero_weeks_of_182"), ("買", "buys"), ("売", "sells"),
             ("損切pips", "stop_pips_median"), ("利確pips", "target_pips_median"), ("損10未満の割合", "stop_under10_share")]
    L += ["", "## 全部合わせて重複を除く", "",
          "同じ手法の同じ押しは1回。同じ通貨・同じ向きで4時間以内は1つ(早い方を残す)。"]
    for key, name, by, d in comb_md:
        r = comb[(comb.set == key) & (comb.pair == "ALL")].iloc[0]
        L += ["", f"### {key}: {name}", "", md(["通貨"] + [a for a, _ in ccols],
              [[jp(x["pair"])] + [x[k] for _, k in ccols] for x in comb[comb.set == key].to_dict("records")]), "",
              f"- 別の通貨の組で、4時間以内に同じ通貨を同じ向き: {int(r.cross_pair_couples)}組。入っている場面 {int(r.scenes_in_cross_pair)}/{int(r.scenes)}。"
              f"つながった物を1つに数えると {int(r.scenes_if_cross_pair_merged)}(月 {r.scenes_if_cross_pair_merged / 42:.2f})。参考で、外していない。",
              "- 内訳: " + "、".join(f"{c}{'買い' if s > 0 else '売り'} {n}" for (c, s), n in sorted(by.items(), key=lambda x: -x[1]))]
        m = d.time.str[:7].value_counts()
        L += ["", md(["年"] + [f"{i}月" for i in range(1, 13)],
                     [[y] + [int(m.get(f"{y}-{i:02d}", 0)) if f"{y}-{i:02d}" in MONTHS else "" for i in range(1, 13)] for y in range(2022, 2026)])]
    L += ["", "## 条件を1つだけ外すと何場面増えるか(=その条件が落としている数)", "",
          "数は各手法の場面の数え方のまま(通貨をまたぐ重複は除いていない)。マイナス = 外すと減る(早い方の入りに入れ替わるなど)。"]
    for m, name in METHODS:
        x = loss[loss.method == m]
        L += ["", f"### {name}(今: ドル円 {int(x.USDJPY_base.iloc[0])}、5通貨 {int(x.ALL_base.iloc[0])})", "",
              md(["条件", "印", "ドル円 外すと", "ドル円 増減", "5通貨 外すと", "5通貨 増減"] + [JA[p] for p in PAIRS[1:]],
                 [[r["condition_ja"], r["label"], r["USDJPY_without"], f"{r['USDJPY_removed']:+d}", r["ALL_without"], f"{r['ALL_removed']:+d}"]
                  + [f"{r[p + '_removed']:+d}" for p in PAIRS[1:]] for r in x.to_dict("records")])]
    tail = Path(__file__).with_name("counts_tail.md")
    (OUT / "counts.md").write_text("\n".join(L) + "\n" + (tail.read_text(encoding="utf-8") if tail.exists() else ""), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
