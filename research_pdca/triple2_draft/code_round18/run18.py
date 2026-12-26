"""使い方: python run18.py events <段> <S> <new|lit>  /  python run18.py report。勝ち負けは計算しない。"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import legwave as W
F = W.F

MONTHS = 42
YEARS = ("2022", "2023", "2024", "2025")
ORDER = ("S1", "S2", "S3", "S4", "B0")
NAME = {"S1": "S1 波=1時間足、入る=5分足(上=4時間足)", "S2": "S2 波=30分足、入る=5分足(上=4時間足)",
        "S3": "S3 波=15分足、入る=1分足(上=1時間足)", "S4": "S4 波=1時間足、入る=1分足(上=4時間足)",
        "B0": "B0 波=4時間足、入る=15分足(上=日足。参考)"}


def path(name, S, reading):
    return F.CACHE / f"leg_{name}_{S}_{reading}.pkl"


def events(name, S, reading):
    P = F.params()
    if reading == "w0":                  # 調べるためだけ: 端から27本待つ決まりを外す
        W.W1 = 0
    ev, stages = W.run(P, F.all_bars(P), name, S, "new" if reading == "w0" else reading)
    with open(path(name, S, reading), "wb") as f:
        pickle.dump((ev, stages), f)
    print(name, S, reading, "rows", len(ev), "scenes", len(W.firsts(W.chosen(ev))), flush=True)


def load(name, S=5, reading="new"):
    with open(path(name, S, reading), "rb") as f:
        return pickle.load(f)


def stat(name, S, reading, zone, x3=False):
    ev, stages = load(name, S, reading)
    d = W.chosen(ev, zone, x3)
    f = W.firsts(d)
    n = {s + ("_n" if s == "zone" else ""): sum(1 for k in stages if k[0] == zone and k[1] == s) for s in W.STAGES[:5]}
    lo, hi = W.ZONES[zone]
    cand = ev[ev.tall & ev.trend & ~ev.gap_bad & (ev.retrace >= lo) & (ev.retrace <= hi)]
    med = lambda x: round(float(x.median()), 2) if len(x) else np.nan
    r = dict(ladder=name, S=S, reading=reading, zone=zone, x3=int(x3), **n,
             entry_legs=len(cand.drop_duplicates(["side", "start_p"])), scenes=len(f), entries=len(d),
             per_month=round(len(f) / MONTHS, 2), buy=int((f.side == "long").sum()), sell=int((f.side == "short").sum()),
             stop_pips=med(f.stop_pips), target_pips=med(f.target_pips), target_over_stop=med(f.rr1), hours=med(f.hours),
             under10=round(float((f.stop_pips < 10).mean()), 2) if len(f) else np.nan)
    for y in YEARS:
        r["y" + y] = int(f.time.str[:4].eq(y).sum())
    return r


def report():
    rows = []
    for name in ORDER:
        for S, reading in ((5, "new"), (3, "new"), (8, "new"), (5, "lit")):
            rows.append(stat(name, S, reading, "base"))
            if S == 5 and reading == "new":
                rows.append(stat(name, S, reading, "wide"))
                rows.append(stat(name, S, reading, "base", True))
    t = pd.DataFrame(rows)
    t.to_csv(F.OUT_18 / "counts.csv", index=False, encoding="utf-8-sig")
    base = t[(t.S == 5) & (t.reading == "new") & (t.zone == "base") & (t.x3 == 0)].set_index("ladder")
    months = []
    for name in ORDER:
        ev, _ = load(name)
        d = W.chosen(ev)
        d.insert(1, "ladder", name)
        d.to_csv(F.OUT_18 / f"scenes_{name}.csv", index=False, encoding="utf-8-sig")
        f = W.firsts(d)
        allm = pd.period_range("2022-01", "2025-06", freq="M")
        v = f.time.str[:7].value_counts()
        cnt = [int(v.get(str(m), 0)) for m in allm]
        months.append((name, cnt))
    L = ["# 18回目の数(勝ち負けは計算していない)", "",
         "ドル円、2022-01 から 2025-06(42か月)。所有者は未確認。波 = 今の流れの一番新しい1本の足。場面 = 同じ脚(同じ始まり)は1つ。",
         "基本 = 山谷の左右5本、帯 38.2〜61.8%。", "",
         "## ふるいの順の数(脚の数)", "",
         "| 組 | 脚 | 高さがATR×3以上 | 流れも合う | 帯に来た | 形ができた | 入りの決まりを満たした脚 | 利確が損切りの2倍以上(場面) |", "|" + "---|" * 8]
    for name in ORDER:
        r = base.loc[name]
        L.append(f"| {NAME[name]} | {r['legs']} | {r['tall']} | {r['trend']} | {r['zone_n']} | {r['shape']} | {r['entry_legs']} | {r['scenes']} |")
    L += ["", "## 場面の数と中身(基本)", "",
          "| 組 | 場面 | 入る回数 | 月あたり | 2022 | 2023 | 2024 | 2025(6月まで) | 買い/売り | 損切りpips(中央) | 利確pips(中央) | 利確÷損切り(中央) | 端から入るまで(時間、中央) | 損切り10pips未満の割合 |",
          "|" + "---|" * 14]
    for name in ORDER:
        r = base.loc[name]
        L.append(f"| {name} | {r['scenes']} | {r['entries']} | {r['per_month']} | {r['y2022']} | {r['y2023']} | {r['y2024']} | {r['y2025']} | "
                 f"{r['buy']}/{r['sell']} | {r['stop_pips']} | {r['target_pips']} | {r['target_over_stop']} | {r['hours']} | {r['under10']} |")
    L += ["", "## 切り替えた時の場面の数(参考)", "",
          "| 組 | 左右3本 | 左右5本(基本) | 左右8本 | 帯を78.6%まで(5本) | 中くらいの足が1回切り上げた物だけ(5本) | 指示の文どおりの読み(5本) |", "|" + "---|" * 7]
    g = lambda n, S, rd, z, x: int(t[(t.ladder == n) & (t.S == S) & (t.reading == rd) & (t.zone == z) & (t.x3 == x)].scenes.iloc[0])
    for n in ORDER:
        L.append(f"| {n} | {g(n,3,'new','base',0)} | {g(n,5,'new','base',0)} | {g(n,8,'new','base',0)} | {g(n,5,'new','wide',0)} | "
                 f"{g(n,5,'new','base',1)} | {g(n,5,'lit','base',0)} |")
    L += ["", "## 月ごとの場面の数(基本)", "", "| 組 | 年 | " + " | ".join(f"{m}月" for m in range(1, 13)) + " | 0の月(42中) |", "|" + "---|" * 15]
    for name, cnt in months:
        for k, y in enumerate(YEARS):
            row = cnt[12 * k:12 * k + 12]
            L.append(f"| {name} | {y} | " + " | ".join(str(x) for x in row) + " | — " * (12 - len(row)) + f"| {sum(c == 0 for c in cnt) if k == 0 else ''} |")
    L += ["", "## AIの仮定・読み(資料に根拠の無い物。所有者は未確認)", "",
          "- 山谷の左右の本数 S=5、脚の高さ ATR×3、帯 38.2〜61.8%、上の足の決め方、利確=脚の端。指示(設計者の案)どおり。",
          "- 脚の始まりの読み: 押しの底が後から谷に確定しても、前の高値を越えるまでは脚を替えない。指示の文どおりに読むと(確定した瞬間に脚が替わる)、数は上の表の右端。",
          "- 脚が終わる「終値」は入る足の終値で見る。脚の端は入る足で追う。",
          "- 入る形は round16 の決まり(待ち27本など)。17回目の X1〜X4(古い波の直し)は入れていない。",
          "- 押し・戻りの端の前後に3時間超のすきま(週末など)の足がある形は使わない(round17 と同じ)。"]
    L += ["", "## 場面が減る所と、気になる点(基本。足は判断の時まで)", "",
          "| 組 | 入りの決まりを満たした脚 | その最初の入りの 利確÷損切り(中央) | 1.5倍以上の脚 | 2倍以上の脚(場面) | 27本待たない場合の場面 | 入る前に損切りの値を一度越えていた場面 |", "|" + "---|" * 7]
    for n in ORDER:
        ev, _ = load(n)
        c = ev[ev.tall & ev.trend & ~ev.gap_bad & (ev.retrace >= .382) & (ev.retrace <= .618)].sort_values(["i", "side", "kind"])
        c = c.drop_duplicates(["side", "start_p", "end_i", "kind"])
        legs = lambda x: len(x.drop_duplicates(["side", "start_p"]))
        f = W.firsts(W.chosen(ev))
        e = F.all_bars(F.params())[W.LADDERS[n][1]]
        hit = 0
        for r in f.itertuples():
            seg = e.iloc[int(r.low2_i) + 1:int(r.i) + 1]
            hit += bool(seg.l.min() <= r.stop if r.side == "long" else seg.h.max() >= r.stop)
        W.W1 = 0
        w0 = len(W.firsts(W.chosen(load(n, 5, "w0")[0]))) if path(n, 5, "w0").exists() else "-"
        W.W1 = 27
        L.append(f"| {n} | {legs(c)} | {c.drop_duplicates(['side', 'start_p']).rr1.median():.2f} | {legs(c[c.rr1 >= 1.5])} | {len(f)} | {w0} | {hit} |")
    (F.OUT_18 / "counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


F.OUT_18 = W.OUT
if __name__ == "__main__":
    a = sys.argv[1:]
    F.OUT_18.mkdir(parents=True, exist_ok=True)
    if a[0] == "events":
        events(a[1], int(a[2]), a[3])
    else:
        report()
