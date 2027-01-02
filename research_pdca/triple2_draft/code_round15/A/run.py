"""round15 A の数を数える(code_round14/run.py の写し)。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run.py events L0 <版の鍵>  / check L0 / report / cut L0 <場面の番号(0始まり)>
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F
import common

SCRATCH = "/tmp/claude-0/s/297670254253/scratchpad"
MONTHS = 42
YEARS = ("2022", "2023", "2024", "2025")
LADDERS = ("L0", "L1", "L3")
NAME = {"L0": "4時間足の波→15分足で入る(中くらい=1時間足)", "L1": "1時間足の波→5分足(中くらい=15分足)", "L3": "15分足の波→1分足(中くらい=5分足)"}
# 行を作る版: (R1, R2, R3, H2B=左の試しは端の3分の1)。H1・H2A・H4・RE は使わない。
EVENTS = {"off": (False, False, False, False), "base": (False, False, False, True), "r1": (True, False, False, True),
          "r2": (False, True, False, True), "r3": (False, False, True, True), "all": (True, True, True, True)}
# 表の版: (行の版, 損切りは右肩の外か, 名前)
VARIANTS = {"base": ("base", True, "元の形"), "R1": ("r1", True, "R1 右肩の深さだけ"), "R2": ("r2", True, "R2 大きい抜けは戻りを待つだけ"),
            "R3": ("r3", True, "R3 週の始まり6時間だけ"), "all": ("all", True, "3つ全部")}


def switch(key):
    r1, r2, r3, h2b = EVENTS[key]
    F.SW.update(F1="close", F2="near", F4=True, G1=12, H1=False, H2A=False, H2B=h2b, H4=False, RE=False, R1=r1, R2=r2, R3=r3)


def path(name, key):
    return F.CACHE / f"ev_{name}_{key}.pkl"


def events(name, key):
    P = F.params()
    switch(key)
    rej = []
    ev = F.run(P, F.context(P, F.all_bars(P), name), F.LADDERS[name][1], 5, rejected=rej)[0]
    ev.to_pickle(path(name, key))
    pd.DataFrame(rej, columns=["side", "end_i", "i", "why"]).to_pickle(F.CACHE / f"rej_{name}_{key}.pkl")
    print(name, key, "rows", len(ev), "rejected", len(rej))


def bad_wave(ev):
    return ev.same_bar | (ev.one_bar > 0.5)


def chosen(ev, h3):
    """round13/14 と同じ順(急な1本の波を外す → 帯 → 押しごとに型ごと最初の1回 → 利確が損切りの2倍以上)。"""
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
    d["edge_only"] = d.retrace <= 0.382 + 0.1 * (0.786 - 0.382)
    return d


def check(name):
    """全部 off = round13 の場面の表と同じ行か。"""
    d = chosen(pd.read_pickle(path(name, "off")), False)
    old = pd.read_csv(F.OUT.parent / "round13" / f"scenes_{name}.csv", encoding="utf-8-sig")
    new = pd.read_csv(__import__("io").StringIO(d.assign(ladder=name)[old.columns].to_csv(index=False)))
    pd.testing.assert_frame_equal(new, old, check_dtype=False)
    print(name, "off = round13 scenes:", len(old), "rows identical")


def firsts(d):
    return d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "end_i"])


def stat(d):
    pb = firsts(d)
    r = dict(scenes=len(pb), entries=len(d), A=int((d.kind == "A").sum()), B=int((d.kind == "B").sum()),
             first_A=int((pb.kind == "A").sum()), first_B=int((pb.kind == "B").sum()))
    for y in YEARS:
        r["scenes_" + y] = int((pb.time.str[:4] == y).sum())
        r["entries_" + y] = int((d.time.str[:4] == y).sum())
    r.update(buy=int((pb.side == "long").sum()), sell=int((pb.side == "short").sum()),
             hs=int((pb.form == "hs").sum()), double=int((pb.form == "double").sum()), edge_only=int(pb.edge_only.sum()),
             mid_turned=int(pb.mid_turned.sum()), median_stop_pips=round(float(d.stop_pips.median()), 1),
             median_target_over_stop=round(float(d.rr1.median()), 2))
    return r


def compare(base, d):
    b = {(r.side, r.end_i): r.time for r in firsts(base).itertuples()}
    n = {(r.side, r.end_i): r.time for r in firsts(d).itertuples()}
    return dict(same_time=sum(k in n and n[k] == v for k, v in b.items()), later=sum(k in n and n[k] > v for k, v in b.items()),
                earlier=sum(k in n and n[k] < v for k, v in b.items()), removed=sum(k not in n for k in b), new=sum(k not in b for k in n))


def assert_rules(v, d):
    """絞った版の表が、決まりを本当に守っているか。"""
    a = d[d.kind == "A"]
    if v in ("R1", "all"):
        assert (d.right_gap_frac >= 1 / 3 - 1e-3).all(), v
    if v in ("R2", "all"):
        assert (a.brkbar_atr <= 2 + 1e-3).all() and (a.beyond_atr <= 1 + 1e-3).all(), v
    if v in ("R3", "all"):
        assert not (d.brk_hours_after_open <= 6).any(), v


def report():
    rows, why = [], []
    for name in LADDERS:
        base = chosen(pd.read_pickle(path(name, "base")), True)
        for v, (key, h3, label) in VARIANTS.items():
            d = chosen(pd.read_pickle(path(name, key)), h3)
            assert_rules(v, d)
            d.insert(1, "ladder", name)
            rows.append(dict(ladder=name, variant=v, label=label, **stat(d), **compare(base, d)))
            d.to_csv(F.OUT / (f"A_scenes_{name}.csv" if v == "all" else f"A_scenes_{name}_{v}.csv"), index=False, encoding="utf-8-sig")
        # 元の形の中で、各決まりに当たる物(1回目の入り)
        f = firsts(base)
        a = f[f.kind == "A"]
        why.append(dict(ladder=name, base_first=len(f), base_first_A=len(a),
                        r1_hit=int((f.right_gap_frac < 1 / 3).sum()),
                        r2_bar=int((a.brkbar_atr > 2).sum()), r2_far=int((a.beyond_atr > 1).sum()),
                        r2_either=int(((a.brkbar_atr > 2) | (a.beyond_atr > 1)).sum()),
                        r3_hit=int((f.brk_hours_after_open <= 6).sum()),
                        all_B_far=int(((lambda x: (x.kind == "B") & (x.beyond_atr > 1))(chosen(pd.read_pickle(path(name, "all")), True))).sum())))
    t, w = pd.DataFrame(rows), pd.DataFrame(why)
    t.to_csv(F.OUT / "A_counts.csv", index=False, encoding="utf-8-sig")
    md(t, w)
    print((F.OUT / "A_counts.md").read_text(encoding="utf-8"))


def md(t, w):
    L = ["# 15回目 A の数(勝ち負けは計算していない)", "",
         "ドル円、2022-01 から 2025-06(42か月)、買いも売りも。所有者は未確認。場面 = 同じ押し・戻りを1つと数えたもの。",
         "元の形 = 13回目(2回の試し・三尊、12〜136本)+ 損切りは右肩の少し外 + 左の試しは最後の下げの端の3分の1 + 帯の端の印。中くらいの足の向きは条件にしない(印だけ)。"]
    for name in LADDERS:
        d = t[t.ladder == name]
        L += ["", f"## {name} {NAME[name]}", "",
              "| 版 | 場面 | 2022 | 2023 | 2024 | 2025(6月まで) | 入る回数(すぐ/戻り) | 1回目が すぐ/戻り | 買/売 | 三尊/二番 | 帯の端 | 向きが変わった後 | 損切りpips(中央) | 利確÷損切り(中央) |",
              "|" + "---|" * 14]
        for r in d.to_dict("records"):
            y = " | ".join(str(r["scenes_" + y]) for y in YEARS)
            L.append(f"| {r['label']} | {r['scenes']} | {y} | {r['entries']} ({r['A']}/{r['B']}) | {r['first_A']}/{r['first_B']} | {r['buy']}/{r['sell']} | "
                     f"{r['hs']}/{r['double']} | {r['edge_only']} | {r['mid_turned']} | {r['median_stop_pips']} | {r['median_target_over_stop']} |")
        L += ["", "元の形の場面(1回目の入り)がどうなったか", "", "| 版 | 同じ時刻 | 後の時刻 | 前の時刻 | 消える | 新しい |", "|---|---|---|---|---|---|"]
        for r in d[d.variant != "base"].to_dict("records"):
            L.append(f"| {r['label']} | {r['same_time']} | {r['later']} | {r['earlier']} | {r['removed']} | {r['new']} |")
    L += ["", "## 元の形の1回目の入りのうち、各決まりに当たる数", "",
          "| 段 | 場面 | R1 こぶ | すぐの入り | R2 足が大きい | R2 ネックから遠い | R2 どちらか | R3 週の始まり6時間 | 3つ全部の版で、戻りの入りがネックからATR×1より先 |",
          "|" + "---|" * 9]
    for r in w.to_dict("records"):
        L.append(f"| {r['ladder']} | {r['base_first']} | {r['r1_hit']} | {r['base_first_A']} | {r['r2_bar']} | {r['r2_far']} | {r['r2_either']} | {r['r3_hit']} | {r['all_B_far']} |")
    L += ["", "## AI の読み・仮定(所有者は未確認)", "",
          "- R1〜R3 の数字(3分の1、ATR×2、ATR×1、6時間)は今回の指示の数字。資料の根拠は無い。",
          "- R1: 右肩(二番底なら2回目)の深さ = ネックからその安値まで。高さ = ネックから一番安い所まで。満たさない足では形にしない。",
          "- R2: ATR は抜けた足の1本前の値。大きさ・遠さは「抜けてすぐ」の入りだけに使う。戻りの入りには使わない。",
          "- R2: 戻りの決まりは13回目のまま(抜けた足の終値より先へ一度離れてから戻る、24本以内)。大きく抜けた後は戻りが成り立ちにくい。",
          "- R3: 週の始まり = 足の間が24時間を超えた後の最初の足(祝日の休みも含む)。抜けた足が閉じる時刻が始まりから6時間以内なら、その抜けは無いものとする。",
          "- 最後の下げの始まり = 中くらいの足の、端の前の一番新しい高値(無ければ大きい波の端)。向きの条件には使わない。"]
    (F.OUT / "A_counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def cut(name, k):
    """1分足を読む所で判断の時より前に切り、足を全部作り直して、同じ行・同じ場面になるか。"""
    P = F.params()
    F.all_bars(P)
    tf = F.LADDERS[name][1]
    evs = pd.read_pickle(path(name, "all"))
    full = chosen(evs, True)
    r = firsts(full).reset_index(drop=True).iloc[k]
    until = pd.Timestamp(r.time)
    switch("all")
    real_read, real_c, real_f = pd.read_csv, common.CACHE, F.CACHE

    def read(*a, **kw):
        df = real_read(*a, **kw)
        t = pd.to_datetime(df.iloc[:, 0], format="%m/%d/%Y %H:%M:%S.%f")
        return df[t < until]

    with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
        pd.read_csv, common.CACHE, F.CACHE = read, Path(tmp), Path(tmp)
        try:
            b2 = F.all_bars(P)
            assert b2["M1"].t.max() < until and b2[tf].end.iloc[-1] == until
            ev2 = F.run(P, F.context(P, b2, name), tf, 5)[0]
            d2 = chosen(ev2, True)
        finally:
            pd.read_csv, common.CACHE, F.CACHE = real_read, real_c, real_f
    line = dict(ladder=name, scene_index=k, time=r.time, side=r.side, kind=r.kind, m1_bars=len(b2["M1"]), rows=len(ev2),
                same_rows=evs[evs.i <= r.i].reset_index(drop=True).equals(ev2), scenes=len(d2),
                same_scenes=full[full.i <= r.i].reset_index(drop=True).equals(d2))
    print(line, flush=True)
    pd.DataFrame([line]).to_csv(Path(SCRATCH) / f"r15A_cut_{name}_{k}.csv", index=False)


if __name__ == "__main__":
    a = sys.argv[1:]
    F.OUT.mkdir(parents=True, exist_ok=True)
    if a[0] == "events":
        for key in a[2:]:
            events(a[1], key)
    elif a[0] == "check":
        check(a[1])
    elif a[0] == "report":
        report()
    elif a[0] == "cut":
        cut(a[1], int(a[2]))
