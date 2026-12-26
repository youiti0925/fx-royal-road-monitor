"""round10(細かい版)の数を数える。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run.py bars        -> 足を作ってキャッシュする
        python run.py ladder L0   -> round10/events_L0.pkl と段の数(L0 は round9 と同じかを確かめる)
        python run.py report      -> counts.csv, counts.md, scenes_<段>.csv
        python run.py cut L1      -> 判断の足でデータを切っても同じ行になるかの確かめ
"""
import json
import sys
import time

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F

MONTHS = 42                                   # 2022-01 から 2025-06
YEARS = ("2022", "2023", "2024", "2025")
SPIKE = 2.0                                   # 波の端のひげ(round9 と同じ)
ZKEY = {"Z3": "38.2〜78.6%", "Z1": "50〜61.8%"}
NAME = {"M1": "1分足", "M5": "5分足", "M15": "15分足", "M30": "30分足", "H1": "1時間足", "H4": "4時間足", "D": "日足"}


def spikes(ctx, tf, d):
    """波の端がある波の足のひげが、その前の足の ATR の何倍か。判断の足までの値だけ(round9 と同じ)。"""
    bars = ctx[0]
    T, H = bars[tf], bars["H4"]
    hend, tend, tstart = H.end.values, T.end.values, T.t.values
    o_, h_, l_, c_, a_ = (H[x].values for x in ("o", "h", "l", "c", "atr"))
    out = []
    for r in d.itertuples():
        t, e = int(r.i), int(r.wave_end_h4)
        closed = int(np.searchsorted(hend, tend[t], side="right"))
        if e < closed:
            o, h, l, c = o_[e], h_[e], l_[e], c_[e]
        else:                                     # できかけの足
            assert e == closed
            s = int(np.searchsorted(tstart, hend[closed - 1]))
            part = T.iloc[s:t + 1]
            o, h, l, c = part.o.iloc[0], part.h.max(), part.l.min(), part.c.iloc[-1]
        wick = h - max(o, c) if r.side == "long" else min(o, c) - l
        out.append(round(float(wick / a_[e - 1]), 3))
    d = d.reset_index(drop=True).copy()
    d["spike_wick_atr"] = out
    d["spike"] = d.spike_wick_atr > SPIKE
    return d


def pullbacks(d):
    return d.drop_duplicates(["side", "end_i"])


def chosen(ev, zone):
    """場面(入る数の行)と、2倍未満を捨てた後。round9 の base_set と同じ順。"""
    full = F.pick(ev, zone)
    return full, full[full.rr1 >= 2].reset_index(drop=True)  # K56


def ladder(name):
    t0 = time.time()
    P = F.params()
    bars = F.all_bars(P)
    ctx = F.context(P, bars, name)
    tf = F.LADDERS[name][1]
    necked = set()
    ev, waves, pulls = F.run(P, ctx, tf, 5, necked)
    F.OUT.mkdir(parents=True, exist_ok=True)
    pd.to_pickle((ev, waves, pulls), F.CACHE / f"events_{name}.pkl")
    for z in ZKEY:
        full, base = chosen(ev, z)
        print(name, z, "waves", len(waves), "zone", sum(z in v for v in pulls.values()), "turned", len(pullbacks(full)),
              "after2x", len(pullbacks(base)), "entries", len(base), dict(base.kind.value_counts()))
    if name == "L0":
        old = pd.read_csv(F.OUT.parent / "round9/scenes.csv", encoding="utf-8-sig")
        base = chosen(ev, "Z3")[1]
        cols = ["side", "kind", "time", "entry", "stop", "g1", "rr1", "stop_pips", "hours", "neck", "low"]
        x = base[cols].reset_index(drop=True)
        y = old[cols].reset_index(drop=True)
        pd.testing.assert_frame_equal(x, y, check_dtype=False)
        assert (len(pullbacks(base)), len(base)) == (19, 33)
        print("L0 = round9: 19 scenes / 33 entries, all rows identical")
    print("seconds", round(time.time() - t0, 1))


def med(s, nd=2):
    return round(float(s.median()), nd) if len(s) else None


def stat(ev, waves, pulls, z):
    full, d = chosen(ev, z)
    pb = pullbacks(d)          # 場面 = 同じ押し・戻り。値は1つ目の入り
    n = len(pb)
    r = dict(waves=len(waves), in_zone=sum(z in v for v in pulls.values()), turned=len(pullbacks(full)), scenes=n,
             entries=len(d), A=int((d.kind == "A").sum()), B=int((d.kind == "B").sum()),
             scenes_per_month=round(n / MONTHS, 2), entries_per_month=round(len(d) / MONTHS, 2))
    for y in YEARS:
        r["scenes_" + y] = int((pb.time.str[:4] == y).sum())
        r["entries_" + y] = int((d.time.str[:4] == y).sum())
    r["buy_scenes"], r["sell_scenes"] = int((pb.side == "long").sum()), int((pb.side == "short").sum())
    r["buy_entries"], r["sell_entries"] = int((d.side == "long").sum()), int((d.side == "short").sum())
    target = (d.g1 - d.entry).abs() * 100
    r["median_hours"] = med(d.hours)
    r["median_stop_pips"] = med(d.stop_pips, 1)
    r["stop_under5_pct"] = round(100 * float((pb.stop_pips < 5).mean()), 1) if n else None
    r["stop_under10_pct"] = round(100 * float((pb.stop_pips < 10).mean()), 1) if n else None
    r["median_target_pips"] = med(target, 1)
    r["median_target_over_stop"] = med(d.rr1)
    r["spread03_pct_of_stop"] = round(100 * 0.3 / r["median_stop_pips"], 1) if n else None
    return r


def report():
    P = F.params()
    bars = F.all_bars(P)
    rows = []
    for name, (wave, entry, upper, _) in F.LADDERS.items():
        ev, waves, pulls = pd.read_pickle(F.CACHE / f"events_{name}.pkl")
        ctx = F.context(P, bars, name)
        for z in ZKEY:
            rows.append(dict(ladder=name, wave_tf=wave, entry_tf=entry, upper_tf=upper, zone=ZKEY[z], **stat(ev, waves, pulls, z)))
        d = spikes(ctx, entry, chosen(ev, "Z3")[1])
        d.insert(0, "scene", d.groupby(["side", "end_i"], sort=False).ngroup() + 1)   # 時刻順の番号
        d.insert(1, "ladder", name)
        d["target_pips"] = ((d.g1 - d.entry).abs() * 100).round(1)
        d.to_csv(F.OUT / f"scenes_{name}.csv", index=False, encoding="utf-8-sig")
    t = pd.DataFrame(rows)
    t.to_csv(F.OUT / "counts.csv", index=False, encoding="utf-8-sig")
    md(t)
    print((F.OUT / "counts.md").read_text(encoding="utf-8"))


def md(t):
    L = ["# 10回目の数(細かい版)", "",
         "数えたのは場面の数だけ。勝ち負け、利確や損切りに届いたかは計算していない。",
         "ドル円、2022-01 から 2025-06(3年半=42か月)、買いも売りも。所有者は未確認。",
         "場面 = 同じ押し・戻りを1つと数えたもの。入る数 = 入り方ごと(抜けてすぐ / 戻ってから)。", "",
         "| 段 | 波を見る足 | 入る足 | 上の足(逆なら見ない) |", "|---|---|---|---|"]
    for n, (w, e, u, _) in F.LADDERS.items():
        L.append(f"| {n} | {NAME[w]} | {NAME[e]} | {NAME[u]} |")
    for z in ZKEY.values():
        d = t[t.zone == z]
        L += ["", f"## 帯 {z}{'(基本)' if z == ZKEY['Z3'] else ''}", "",
              "| 段 | 場面 | 入る数(抜けてすぐ/戻ってから) | 月平均(場面/入る) | 2022(場面/入る) | 2023 | 2024 | 2025(6月まで) | 買/売(場面) | 買/売(入る) |",
              "|" + "---|" * 10]
        for r in d.itertuples():
            r = r._asdict()
            y = " | ".join(f"{r['scenes_' + y]}/{r['entries_' + y]}" for y in YEARS)
            L.append(f"| {r['ladder']} | {r['scenes']} | {r['entries']} ({r['A']}/{r['B']}) | {r['scenes_per_month']}/{r['entries_per_month']} | {y} | "
                     f"{r['buy_scenes']}/{r['sell_scenes']} | {r['buy_entries']}/{r['sell_entries']} |")
        L += ["", "| 段 | 底(上)から入るまで(時間・中央) | 損切り幅pips(中央) | 損切り5pips未満の場面 | 10pips未満の場面 | 利確幅pips(中央) | 利確÷損切り(中央) | 0.3pipsの手数料は損切り幅(中央)の何% |",
              "|" + "---|" * 8]
        for r in d.itertuples():
            L.append(f"| {r.ladder} | {r.median_hours} | {r.median_stop_pips} | {r.stop_under5_pct}% | {r.stop_under10_pct}% | "
                     f"{r.median_target_pips} | {r.median_target_over_stop} | {r.spread03_pct_of_stop}% |")
        L += ["", "| 段 | 波 | 帯まで戻った(上の足が逆でない) | 向きが戻った | 利確が損切りの2倍以上(=場面) |", "|---|---|---|---|---|"]
        for r in d.itertuples():
            L.append(f"| {r.ladder} | {r.waves} | {r.in_zone} | {r.turned} | {r.scenes} |")
    L += ["", "- 中央の値は「入る数」の行で取った。5・10pips未満の割合は、場面の1つ目の入りで数えた。",
          "- 0.3pips はどの数にも入れていない。上の表の最後の列は参考。0.3pips は指示された参考の大きさで、実際の手数料は確かめていない。",
          "- 段の足の組み合わせ(L1〜L4)は、AI が置いた仮の組。所有者は未確認。",
          "- 足の数で決めている物(山谷は左右5本、戻りを待つのは24本まで2回まで、波の始点を探すのは250本、週末の隣=3時間より大きいすきまの隣)は、足を下げても本数のまま。"]
    (F.OUT / "counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def cut(name, ks):
    """判断の足でデータを切って走らせ直し、そこまでの行が全部同じか。"""
    P = F.params()
    bars = F.all_bars(P)
    ev = pd.read_pickle(F.CACHE / f"events_{name}.pkl")[0]
    tf = F.LADDERS[name][1]
    ctx = F.context(P, bars, name)
    base = chosen(ev, "Z3")[1]
    ok = True
    for k in ks:
        r = base.iloc[int((k + .5) * len(base) / 6)]
        short = F.context(P, bars, name, until=r.time)
        assert short[0][tf].end.iloc[-1] == pd.Timestamp(r.time)
        ev2 = F.run(P, short, tf, 5)[0]
        want = ev[ev.i <= r.i].reset_index(drop=True)
        same = want.equals(ev2)
        x = spikes(short, tf, chosen(ev2, "Z3")[1])
        y = spikes(ctx, tf, base)
        same2 = y[y.i <= r.i].reset_index(drop=True).equals(x)
        ok &= same and same2
        print(name, r.time, r.side, r.kind, "rows", len(want), len(ev2), "same", same, "scenes+wick", same2, flush=True)
    print(name, "ALL SAME" if ok else "DIFFERENT")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["bars"]:
        P = F.params()
        print({k: len(v) for k, v in F.all_bars(P).items()})
    elif a[0] == "ladder":
        ladder(a[1])
    elif a[0] == "report":
        report()
    elif a[0] == "cut":
        cut(a[1], [int(x) for x in a[2:]] or [1, 4])
