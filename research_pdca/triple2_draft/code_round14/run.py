"""round14 の数を数える。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run.py events L0 <版の鍵>   -> その版の行を作る(鍵は EVENTS)
        python run.py check L0             -> 全部 off の版が round13 の場面の表と同じか
        python run.py report               -> counts.csv, counts.md, scenes_<段>.csv(全部入り), scenes_<段>_<版>.csv
        python run.py cut L0 0 1 2         -> 場面の番号(0始まり)ごとに、1分足を判断の時で切って作り直し、同じ行か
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
NAME = {"L0": "4時間足の波→15分足(中くらい=1時間足)", "L1": "1時間足の波→5分足(中くらい=15分足)", "L3": "15分足の波→1分足(中くらい=5分足)"}
# 行を作る版: H1, H2A, H2B, H4, RE(H1 で数えなかった後の形の探し直し)
EVENTS = {"base": (False, False, False, False, False), "h1": (True, False, False, False, True), "h1strict": (True, False, False, False, False),
          "h2a": (False, True, False, False, False), "h2b": (False, False, True, False, False), "h2": (False, True, True, False, False),
          "h4": (False, False, False, True, False), "all": (True, True, True, True, True), "allstrict": (True, True, True, True, False),
          "noh1": (False, True, True, True, False)}
# 表の版: (行の版, H3, 名前)
VARIANTS = {"base": ("base", False, "13回目のまま"),
            "H1": ("h1", False, "+向きが変わってから(探し直しあり)"),
            "H1strict": ("h1strict", False, "(比べる用)+向きが変わってから(探し直しなし)"),
            "H2a": ("h2a", False, "+本物の肩・試し(左右5本・はっきり戻る)"),
            "H2b": ("h2b", False, "+左の試しが下げの端の3分の1"),
            "H2": ("h2", False, "+上の2つの両方"),
            "H3": ("base", True, "+損切りは右肩の外"),
            "H4": ("h4", False, "+週末をまたがない"),
            "noH1": ("noh1", True, "(比べる用)向きの条件だけ外した全部"),
            "allstrict": ("allstrict", True, "(比べる用)全部(探し直しなし)"),
            "all": ("all", True, "全部")}


def switch(key):
    h1, h2a, h2b, h4, again = EVENTS[key]
    F.SW.update(F1="close", F2="near", F4=True, G1=12, H1=h1, H2A=h2a, H2B=h2b, H4=h4, RE=again)


def path(name, key):
    return F.CACHE / f"ev_{name}_{key}.pkl"


def events(name, key):
    P = F.params()
    switch(key)
    rej = []
    ev = F.run(P, F.context(P, F.all_bars(P), name), F.LADDERS[name][1], 5, rejected=rej)[0]
    ev.to_pickle(path(name, key))
    pd.DataFrame(rej, columns=["side", "end_i", "i", "why"]).to_pickle(F.CACHE / f"rej_{name}_{key}.pkl")
    print(name, key, "rows", len(ev), "rejected by H1", len(rej))


def bad_wave(ev):
    """G2: 波の始まりと端が同じ波の足、または波の長さの半分より多くを1本が作った。"""
    return ev.same_bar | (ev.one_bar > 0.5)


def chosen(ev, h3):
    """round13 と同じ順(急な1本の波を外す → 帯 → 押しごとに型ごと最初の1回 → 利確が損切りの2倍以上)。H3 は損切りを入れ替える。"""
    ev = ev[~bad_wave(ev)].copy()
    ev["stop13"] = ev.stop
    if h3:
        ev["stop"] = ev.stop3
        ev["rr1"] = ((ev.g1 - ev.entry) / (ev.entry - ev.stop)).round(3)
        ev["rr2"] = ((ev.g2 - ev.entry) / (ev.entry - ev.stop)).round(3)
        ev["stop_pips"] = ((ev.entry - ev.stop).abs() * 100).round(1)
        assert (((ev.entry - ev.stop) > 0) == (ev.side == "long")).all()
    full = F.pick(ev, "Z3")
    d = full[full.rr1 >= 2].sort_values(["i", "side", "kind"]).reset_index(drop=True)
    d.insert(0, "scene", d.groupby(["side", "end_i"], sort=False).ngroup() + 1)
    d["target_pips"] = ((d.g1 - d.entry).abs() * 100).round(1)
    d["bars_from_extreme"] = d.i - d.low_i
    d["edge_only"] = d.retrace <= 0.382 + 0.1 * (0.786 - 0.382)          # H5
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
    d = chosen(pd.read_pickle(path(name, "base")), False)
    old = pd.read_csv(F.OUT.parent / "round13" / f"scenes_{name}.csv", encoding="utf-8-sig")
    new = pd.read_csv(__import__("io").StringIO(d.assign(ladder=name)[old.columns].to_csv(index=False)))
    pd.testing.assert_frame_equal(new, old, check_dtype=False)
    print(name, "base = round13 scenes:", len(old), "rows identical")


def firsts(d):
    return d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "end_i"])


def compare(base, d):
    b = {(r.side, r.end_i): r.time for r in firsts(base).itertuples()}
    n = {(r.side, r.end_i): r.time for r in firsts(d).itertuples()}
    return dict(same_time=sum(k in n and n[k] == v for k, v in b.items()),
                later=sum(k in n and n[k] > v for k, v in b.items()),
                earlier=sum(k in n and n[k] < v for k, v in b.items()),
                removed=sum(k not in n for k in b), new=sum(k not in b for k in n))


def report():
    rows, extra = [], []
    for name in LADDERS:
        base = chosen(pd.read_pickle(path(name, "base")), False)
        for v, (key, h3, label) in VARIANTS.items():
            d = chosen(pd.read_pickle(path(name, key)), h3)
            d.insert(1, "ladder", name)
            first = firsts(d)
            rows.append(dict(ladder=name, variant=v, label=label, **stat(d), **compare(base, d),
                             hs=int((first.form == "hs").sum()), double=int((first.form == "double").sum()),
                             edge_only=int(first.edge_only.sum())))
            d.to_csv(F.OUT / (f"scenes_{name}.csv" if v == "all" else f"scenes_{name}_{v}.csv"), index=False, encoding="utf-8-sig")
        # H1: 数えなかった抜けの理由(押しごと)
        rej = pd.read_pickle(F.CACHE / f"rej_{name}_h1.pkl")
        keys = set(zip(rej.side, rej.end_i))
        h1 = chosen(pd.read_pickle(path(name, "h1")), False)
        got = {(r.side, r.end_i) for r in h1.itertuples()}
        lost = {(r.side, r.end_i) for r in firsts(base).itertuples()} - got
        last = rej.sort_values("i").drop_duplicates(["side", "end_i"], keep="last")
        why = {(r.side, r.end_i): r.why for r in last.itertuples()}
        extra.append(dict(ladder=name, rejected_breaks=len(rej), rejected_pullbacks=len(keys), lost=len(lost),
                          lost_nohigh=sum(why.get(k) == "nohigh" for k in lost), lost_nohl=sum(why.get(k) == "nohl" for k in lost),
                          lost_nobreak=sum(why.get(k) == "nobreak" for k in lost)))
        # H3: 同じ場面の三尊で損切りがどう変わるか
        ev = pd.read_pickle(path(name, "base"))
        a, b = firsts(base), firsts(chosen(ev, True))
        am = a[a.form == "hs"]
        extra[-1].update(h3_hs_rows=len(am), h3_stop_old=float(am.stop_pips.median()),
                         h3_stop_new=float(((am.entry - am.stop3).abs() * 100).median()) if len(am) else np.nan,
                         h3_rr_old=float(am.rr1.median()), h3_rr_new=float(((am.g1 - am.entry) / (am.entry - am.stop3)).median()))
    t = pd.DataFrame(rows)
    t.to_csv(F.OUT / "counts.csv", index=False, encoding="utf-8-sig")
    x = pd.DataFrame(extra)
    x.to_csv(F.OUT / "counts_why.csv", index=False, encoding="utf-8-sig")
    md(t, x)
    print((F.OUT / "counts.md").read_text(encoding="utf-8"))


def md(t, x):
    L = ["# 14回目の数(勝ち負けは計算していない)", "",
         "ドル円、2022-01 から 2025-06(42か月)、買いも売りも。帯は 38.2〜78.6%、利確が損切りの2倍以上。所有者は未確認。",
         "場面 = 同じ押し・戻りを1つと数えたもの。右の5列は、13回目の場面(1回目の入り)がどうなったか。", "",
         "- 向きが変わってから(調べて決めた): 中くらいの足(左右3本)で、端より高い安値ができ、終値が、押しの最後の下げの中の一番新しい高値を超えている。売りは逆。",
         "- 本物の肩・試し(AIの案): 左右5本の谷とネック。隣の試しの間で普段の値幅の1.0倍以上戻る。",
         "- 左の試し(AIの案): 押しの最後の下げの、端から3分の1の値段の中。",
         "- 損切り(所有者の決定 Q6): 三尊は右肩の少し外、二番底は低い方の試しの少し外。「少し」= 入る足の普段の値幅の0.5倍(どの足かは未決)。",
         "- 週末: 最初の試しから入るまで週末をまたがない。週の始まりから12本以内は入らない。"]
    for name in LADDERS:
        d = t[t.ladder == name]
        L += ["", f"## {name} {NAME[name]}", "",
              "| 版 | 場面 | 入る回数(すぐ/戻り) | 月平均(場面) | 2022 | 2023 | 2024 | 2025(6月まで) | 買/売 | 三尊/二番 | 帯の端だけ | 損切りpips(中央) | 利確÷損切り(中央) | 同じ時刻 | 後の時刻 | 前の時刻 | 消える | 新しい |",
              "|" + "---|" * 18]
        for r in d.to_dict("records"):
            y = " | ".join(f"{r['scenes_' + y]}" for y in YEARS)
            L.append(f"| {r['label']} | {r['scenes']} | {r['entries']} ({r['A']}/{r['B']}) | {r['scenes_per_month']} | {y} | "
                     f"{r['buy_scenes']}/{r['sell_scenes']} | {r['hs']}/{r['double']} | {r['edge_only']} | {r['median_stop_pips']} | {r['median_target_over_stop']} | "
                     f"{r['same_time']} | {r['later']} | {r['earlier']} | {r['removed']} | {r['new']} |")
    L += ["", "## 向きの条件で消えた場面の理由(13回目の場面のうち。最後に数えなかった抜けの理由)", "",
          "| 段 | 数えなかった抜け | その押しの数 | 消えた場面 | うち 下げの中に高値が無い | 高い安値がまだ無い | 高値をまだ超えていない |", "|---|---|---|---|---|---|---|"]
    for r in x.to_dict("records"):
        L.append(f"| {r['ladder']} | {r['rejected_breaks']} | {r['rejected_pullbacks']} | {r['lost']} | {r['lost_nohigh']} | {r['lost_nohl']} | {r['lost_nobreak']} |")
    L += ["", "(消えた数と理由の合計が合わない分は、抜けは通ったが別の理由で場面にならなかった物、または抜け自体が無い物)", "",
          "## 損切りを右肩の外にした時(13回目の三尊の場面の1回目。同じ入りで比べる)", "",
          "| 段 | 三尊の場面 | 損切りpips(中央) 前→後 | 利確÷損切り(中央) 前→後 |", "|---|---|---|---|"]
    for r in x.to_dict("records"):
        L.append(f"| {r['ladder']} | {r['h3_hs_rows']} | {r['h3_stop_old']:.1f} → {r['h3_stop_new']:.1f} | {r['h3_rr_old']:.2f} → {r['h3_rr_new']:.2f} |")
    L += ["", "二番底の損切りは変わらない(低い方の試し = 一番安い所)。", "",
          "## AI の仮定(所有者は未確認)", "",
          "- 中くらいの足の終値は、判断の時までに閉じた最後の足の終値。下げの中に高値が無い時は通さない。",
          "- 下げの中に高値が無い時に戻りの高値を使う読みも試したが、場面の数は同じだった。",
          "- 探し直し: 数えなかった抜けより後の一番安い所を中心に、同じ形を新しく探す。二番底の損切りはその新しい形の下(端より浅い)。",
          "- 通らなかった抜けと同じネックは、後で抜けても数えない(13回目の「最初の抜けだけ」のまま)。",
          "- 三尊の「隣の試し」は 左肩-頭、頭-右肩。低い方は頭なので、この形では戻りの条件はほぼ効かない。",
          "- 下げの始まり = 中くらいの足の、端の前の一番新しい高値。無ければ大きい波の端。",
          "- 週末 = 足の間が24時間を超える所。",
          "- 帯の端だけ = 戻りが 38.2% から帯の幅の1割(約4%)以内。外さず印だけ。"]
    (F.OUT / "counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def cut(name, ks):
    """1分足を読む所で判断の時より前に切り、足を全部作り直して、同じ行になるか。"""
    P = F.params()
    F.all_bars(P)
    tf = F.LADDERS[name][1]
    evs = pd.read_pickle(path(name, "all"))
    full = chosen(evs, True)
    first = full.sort_values("i").drop_duplicates("scene").reset_index(drop=True)
    switch("all")
    real_read, real_c, real_f = pd.read_csv, common.CACHE, F.CACHE
    for k in ks:
        r = first.iloc[k]                          # k = 場面の番号(0始まり)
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
