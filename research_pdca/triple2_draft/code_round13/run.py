"""round13 の数を数える。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run.py events L0 <版の鍵>   -> その版の行を作る(鍵は EVENTS。1つが1分くらい)
        python run.py check L0            -> ref(G なし・②は端だけ)が round12 の全部入りの行と同じか
        python run.py report              -> counts.csv, counts.md, scenes_<段>.csv(全部入り), scenes_<段>_<版>.csv
        python run.py cut L0 0 1 2 3      -> 1分足を判断の時で切って足から作り直し、同じ行か
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F
import common

MONTHS = 42
YEARS = ("2022", "2023", "2024", "2025")
LADDERS = ("L0", "L1", "L3")
NAME = {"L0": "4時間足の波→15分足", "L1": "1時間足の波→5分足", "L3": "15分足の波→1分足"}
# 行を作る版: (F2/G3, G1)。F1="close" と F4 はいつも on。
EVENTS = {"ref": (True, False), "base": (False, False), "g3": ("near", False),
          "g1_8": (False, 8), "g1_12": (False, 12), "g1_24": (False, 24),
          "g1_8g3": ("near", 8), "g1_12g3": ("near", 12), "g1_24g3": ("near", 24)}
# 表の版: (行の版, G2, 名前)
VARIANTS = {"base": ("base", False, "土台(①戻りは離れてから+④。急な1本の見送りは切る)"),
            "G1": ("g1_12", False, "土台+止まって進む形(12本以上)"),
            "G1_8": ("g1_8", False, "土台+止まって進む形(8本以上)"),
            "G1_24": ("g1_24", False, "土台+止まって進む形(24本以上)"),
            "G2": ("base", True, "土台+急な1本の波は使わない"),
            "G3": ("g3", False, "土台+波の始まりを広く探す"),
            "all": ("g1_12g3", True, "全部(12本以上)"),
            "all_8": ("g1_8g3", True, "全部(8本以上)"),
            "all_24": ("g1_24g3", True, "全部(24本以上)")}


def switch(key):
    f2, g1 = EVENTS[key]
    F.SW.update(F1="close", F2=f2, F4=True, G1=g1)


def path(name, key):
    return F.CACHE / f"ev_{name}_{key}.pkl"


def events(name, key):
    P = F.params()
    switch(key)
    ev = F.run(P, F.context(P, F.all_bars(P), name), F.LADDERS[name][1], 5)[0]
    ev.to_pickle(path(name, key))
    print(name, key, "rows", len(ev))


def bad_wave(ev):
    """G2: 波の始まりと端が同じ波の足、または波の長さの半分より多くを1本が作った。"""
    return ev.same_bar | (ev.one_bar > 0.5)


def chosen(ev, g2):
    """round12 と同じ順(帯 38.2〜78.6% → 押しごとに型ごと最初の1回 → 利確が損切りの2倍以上)。G2 は最初の1回を選ぶ前。"""
    if g2:
        ev = ev[~bad_wave(ev)]
    full = F.pick(ev, "Z3")
    d = full[full.rr1 >= 2].sort_values(["i", "side", "kind"]).reset_index(drop=True)
    d.insert(0, "scene", d.groupby(["side", "end_i"], sort=False).ngroup() + 1)
    d["target_pips"] = ((d.g1 - d.entry).abs() * 100).round(1)
    d["bars_from_extreme"] = d.i - d.low_i
    return d


def stat(d):
    pb = d.drop_duplicates("scene")
    r = dict(scenes=len(pb), entries=len(d), A=int((d.kind == "A").sum()), B=int((d.kind == "B").sum()),
             scenes_per_month=round(len(pb) / MONTHS, 2), entries_per_month=round(len(d) / MONTHS, 2))
    for y in YEARS:
        r["scenes_" + y] = int((pb.time.str[:4] == y).sum())
        r["entries_" + y] = int((d.time.str[:4] == y).sum())
    r["buy_scenes"], r["sell_scenes"] = int((pb.side == "long").sum()), int((pb.side == "short").sum())
    r["buy_entries"], r["sell_entries"] = int((d.side == "long").sum()), int((d.side == "short").sum())
    med = lambda s, n: round(float(s.median()), n) if len(s) else None
    r["median_stop_pips"] = med(d.stop_pips, 1)
    r["median_target_over_stop"] = med(d.rr1, 2)
    r["median_bars_extreme_to_entry"] = med(d.i - d.low_i, 0)
    return r


def check(name):
    P = F.params()
    ev = pd.read_pickle(path(name, "ref"))
    old = pd.read_pickle(F.CACHE.parent / "round12_cache" / f"events_{name}.pkl")["all"]
    pd.testing.assert_frame_equal(ev[old.columns], old)
    print(name, "ref = round12 all (before the spike skip): all", len(old), "rows identical")


def report():
    rows, extra = [], []
    for name in LADDERS:
        r12 = pd.read_csv(F.OUT.parent / "round12" / f"scenes_{name}.csv", encoding="utf-8-sig")
        rows.append(dict(ladder=name, variant="round12", label="12回目のまま(急な1本の見送りあり)", **stat(r12)))
        for v, (key, g2, label) in VARIANTS.items():
            ev = pd.read_pickle(path(name, key))
            d = chosen(ev, g2)
            d.insert(1, "ladder", name)
            rows.append(dict(ladder=name, variant=v, label=label, **stat(d)))
            d.to_csv(F.OUT / (f"scenes_{name}.csv" if v == "all" else f"scenes_{name}_{v}.csv"), index=False, encoding="utf-8-sig")
            if v in ("base", "all"):
                first = d.sort_values("i").drop_duplicates("scene")
                extra.append(dict(ladder=name, variant=v, entries=len(d), one_bar_wave=int(bad_wave(d).sum()),
                                  extreme_bar_3atr=int((d.low_range_atr >= 3).sum()),
                                  double=int((first.form == "double").sum()), hs=int((first.form == "hs").sum()),
                                  start_near_edge=int(d.start_near_edge.sum()), widened=int((d.window > 250).sum()),
                                  median_span=float(d.span[d.span >= 0].median()) if (d.span >= 0).any() else None,
                                  within10=int((first.i - first.low_i <= 10).sum()), first_entries=len(first)))
    t = pd.DataFrame(rows)
    t.to_csv(F.OUT / "counts.csv", index=False, encoding="utf-8-sig")
    x = pd.DataFrame(extra)
    print(x.to_string(index=False))
    eye = eye_match()
    md(t, x, eye)
    print((F.OUT / "counts.md").read_text(encoding="utf-8"))


def eye_match():
    """12回目の点検で目で見た35場面が、今回の全部入りに残っているか(同じ向き・同じ波の端の足)。形だけの比べ。"""
    e = pd.read_csv(F.OUT.parent / "round12" / "eye_check.csv", encoding="utf-8-sig")
    p = pd.read_csv(F.OUT.parent / "round12" / "pictures.csv", encoding="utf-8-sig")
    out = []
    for r in e.itertuples():
        s = pd.read_csv(F.OUT.parent / "round12" / f"scenes_{r.ladder}.csv", encoding="utf-8-sig")
        q = p[(p.ladder == r.ladder) & (p.number == r.picture_number)].iloc[0]
        old = s[(s.time == q.decision_utc) & (s.kind == q.entry_type)].iloc[0]
        d = pd.read_csv(F.OUT / f"scenes_{r.ladder}.csv", encoding="utf-8-sig")
        m = d[(d.side == old.side) & (d.end_i == old.end_i)].sort_values("i")
        out.append(dict(ladder=r.ladder, round12_number=r.picture_number, verdict=r.verdict, kept=bool(len(m)),
                        round12_time=old.time, round13_time=m.time.iloc[0] if len(m) else "", same_entry=bool(len(m) and m.time.iloc[0] == old.time)))
    out = pd.DataFrame(out)
    out.to_csv(F.OUT / "eye_match.csv", index=False, encoding="utf-8-sig")
    return out


def md(t, x, eye):
    L = ["# 13回目の数(勝ち負けは計算していない)", "",
         "ドル円、2022-01 から 2025-06(42か月)、買いも売りも。帯は 38.2〜78.6%、利確が損切りの2倍以上。所有者は未確認。",
         "場面 = 同じ押し・戻りを1つと数えたもの。入る回数 = 抜けてすぐ(A)と戻ってから(B)。", "",
         "- 止まって進む形(調べて決めた。元: 先生の図。入る足で 12〜136 本、まん中 約48本): 押しの端を2回以上試し(左右3本の谷が6本以上離れる。二番底か三尊の形)、2つの間の一番高い山(ネック)を普段の値幅の0.3倍超えて閉じた最初の足。最初の谷から抜けまで12〜136本。",
         "- 急な1本の波は使わない(AIの案): 始まりと端が同じ波の足、または波の長さの半分より多くを1本が作った物。押しの端の急な足は、別には見送らない。",
         "- 波の始まりを広く探す(作り手が決めた): 始まりが探す範囲の左端から10本以内なら 500・1000・2000 本へ。"]
    for name in LADDERS:
        d = t[t.ladder == name]
        L += ["", f"## {name} {NAME[name]}", "",
              "| 版 | 場面 | 入る回数(A/B) | 月平均(場面/回) | 2022(場面/回) | 2023 | 2024 | 2025(6月まで) | 買/売(場面) | 買/売(回) | 損切り幅pips(中央) | 利確÷損切り(中央) | 端から入るまで何本(中央) |",
              "|" + "---|" * 13]
        for r in d.to_dict("records"):
            y = " | ".join(f"{r['scenes_' + y]}/{r['entries_' + y]}" for y in YEARS)
            L.append(f"| {r['label']} | {r['scenes']} | {r['entries']} ({r['A']}/{r['B']}) | {r['scenes_per_month']}/{r['entries_per_month']} | {y} | "
                     f"{r['buy_scenes']}/{r['sell_scenes']} | {r['buy_entries']}/{r['sell_entries']} | {r['median_stop_pips']} | "
                     f"{r['median_target_over_stop']} | {r['median_bars_extreme_to_entry']:.0f} |")
    L += ["", "## 中身の数(入る回数の中で)", "",
          "| 段 | 版 | 入る回数 | 急な1本の波 | 押しの端の足が普段の3倍以上 | 二番底(場面) | 三尊の形(場面) | 始まりが左端10本以内 | 窓を広げた | 最初の谷から抜けまで(中央) | 1回目が端から10本以内 |",
          "|" + "---|" * 11]
    for r in x.to_dict("records"):
        L.append(f"| {r['ladder']} | {'全部' if r['variant'] == 'all' else '土台'} | {r['entries']} | {r['one_bar_wave']} | {r['extreme_bar_3atr']} | {r['double']} | {r['hs']} | "
                 f"{r['start_near_edge']} | {r['widened']} | {'-' if pd.isna(r['median_span']) else int(r['median_span'])} | {r['within10']}/{r['first_entries']} |")
    L += ["", "## 12回目で目で見た35場面は、残ったか(全部入り。同じ向き・同じ波の端)", "",
          "| 12回目の判定 | 場面 | 残った | うち同じ時刻の入り |", "|---|---|---|---|"]
    for v in ("まとも", "あやしい", "おかしい"):
        e = eye[eye.verdict == v]
        L.append(f"| {v} | {len(e)} | {int(e.kept.sum())} | {int(e.same_entry.sum())} |")
    L += ["", "## AI の仮定(所有者は未確認)", "",
          "- 二番底の「0.5倍以内」は一番安い足からの差。3回以上なら最初と最後の谷を使う。",
          "- 三尊の形は、一番安い足の直前の谷と、後の一番新しい谷。肩の高さの上限は決めていない(指示に無い)。",
          "- 「1本が作った長さ」は、その波の足の高値〜安値のうち波の中に入る部分。",
          "- ネックを先に抜けていた場合(12本より早い抜けを含む)は、後の足では入らない。",
          "- 戻ってから(B)の離れる幅・24本・2回まで、は12回目のまま。",
          "- 損切りは一番安い足の先 ATR×0.5 のまま(三尊でも頭の先。所有者の決定 Q6 の「右肩の少し外」とは違う。未直し)。"]
    L += ["", "## 三尊の形の肩の高さ(全部入り。場面の1回目)", "",
          "肩が、一番安い所よりネックに近い(高さがネックまでの半分超)物は、「2回試した」と言いにくい。指示に上限が無いので、外していない。", "",
          "| 段 | 三尊の形の場面 | 肩の片方が半分超 | うち3分の2超 |", "|---|---|---|---|"]
    bars = F.all_bars(F.params())
    for name in LADDERS:
        d = pd.read_csv(F.OUT / f"scenes_{name}.csv", encoding="utf-8-sig").sort_values("i").drop_duplicates("scene")
        T = bars[F.LADDERS[name][1]]
        fr = []
        for r in d[d.form == "hs"].itertuples():
            x = T.l if r.side == "long" else T.h
            fr.append(max(abs(x.iloc[int(i)] - r.low) for i in (r.test1_i, r.low2_i)) / abs(r.neck - r.low))
        L.append(f"| {name} | {len(fr)} | {sum(v > 0.5 for v in fr)} | {sum(v > 2 / 3 for v in fr)} |")
    (F.OUT / "counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def cut(name, ks):
    """1分足を読む所で判断の時より前に切り、足を全部作り直して、同じ行になるか。"""
    P = F.params()
    F.all_bars(P)
    tf = F.LADDERS[name][1]
    evs = pd.read_pickle(path(name, "g1_12g3"))
    full = chosen(evs, True)
    first = full.sort_values("i").drop_duplicates("scene").reset_index(drop=True)
    switch("g1_12g3")
    real_read, real_c, real_f = pd.read_csv, common.CACHE, F.CACHE
    for k in ks:
        r = first.iloc[int((k + .5) * len(first) / 4)]
        until = pd.Timestamp(r.time)

        def read(*a, **kw):
            df = real_read(*a, **kw)
            t = pd.to_datetime(df.iloc[:, 0], format="%m/%d/%Y %H:%M:%S.%f")
            return df[t < until]

        with tempfile.TemporaryDirectory(dir="/tmp/claude-0/s/297670254253/scratchpad") as tmp:
            pd.read_csv, common.CACHE, F.CACHE = read, Path(tmp), Path(tmp)
            try:
                b2 = F.all_bars(P)
                assert b2["M1"].t.max() < until and b2[tf].end.iloc[-1] == until
                ev2 = F.run(P, F.context(P, b2, name), tf, 5)[0]
                d2 = chosen(ev2, True)
            finally:
                pd.read_csv, common.CACHE, F.CACHE = real_read, real_c, real_f
        same_rows = evs[evs.i <= r.i].reset_index(drop=True).equals(ev2)
        same_scenes = full[full.i <= r.i].reset_index(drop=True).equals(d2)
        line = dict(ladder=name, time=r.time, side=r.side, kind=r.kind, m1_bars=len(b2["M1"]), rows=len(ev2),
                    same_rows=same_rows, scenes=len(d2), same_scenes=same_scenes)
        print(line, flush=True)
        pd.DataFrame([line]).to_csv(F.OUT / f"cut_{name}_{k}.csv", index=False)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "events":
        events(a[1], a[2])
    elif a[0] == "check":
        check(a[1])
    elif a[0] == "report":
        report()
    elif a[0] == "cut":
        cut(a[1], [int(x) for x in a[2:]])
