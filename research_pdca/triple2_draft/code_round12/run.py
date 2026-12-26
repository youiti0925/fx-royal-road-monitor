"""round12 の数を数える。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run.py bars            -> 足を作ってキャッシュする
        python run.py ladder L0       -> 段の全部の版の行を作る(round10 と同じ版は round10 の行と突き合わせる)
        python run.py report          -> counts.csv, counts.md, scenes_<段>.csv(全部入り), scenes_<段>_round10.csv
        python run.py cut L0 0 1 2 3  -> 全部入りの場面を選び、1分足をその判断の足で切って足から作り直し、同じ行かを確かめる
"""
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F
import common

MONTHS = 42
YEARS = ("2022", "2023", "2024", "2025")
SPIKE = 2.0                                   # 波の端のひげ(round9 と同じ)
LADDERS = ("L0", "L1", "L3")
# 版: (行を作る時の切り替え, 急な1本のふるい)
EVENTS = {"base": (False, False, False), "F1": ("close", False, False), "F1neck": ("neck", False, False),
          "F2": (False, True, False), "F2near": (False, "near", False), "F4": (False, False, True), "all": ("close", True, True)}
VARIANTS = {"round10": ("base", False), "F1": ("F1", False), "F2": ("F2", False), "F3": ("base", True),
            "F4": ("F4", False), "all": ("all", True), "F1neck": ("F1neck", False), "F2near": ("F2near", False)}
LABEL = {"round10": "10回目のまま", "F1": "①戻りは一度離れてから", "F2": "②波の始まりを広く探す",
         "F3": "③急な大きい1本は見送る", "F4": "④山と谷の順を1分足で決める", "all": "①〜④全部",
         "F1neck": "参考: ①の別の読み(ネックから離れればよい)",
         "F2near": "参考: ②を「左端から10本以内」にした時"}
NAME = {"L0": "4時間足の波→15分足", "L1": "1時間足の波→5分足", "L3": "15分足の波→1分足"}


def switch(key):
    F.SW["F1"], F.SW["F2"], F.SW["F4"] = EVENTS[key]


def spikes(ctx, tf, d):
    """波の端がある波の足のひげが、その前の足の ATR の何倍か。判断の足までの値だけ(round9 と同じ)。"""
    bars = ctx[0]
    T, H = bars[tf], bars["H4"]
    hend, tend, tstart = H.end.values, T.end.values, T.t.values
    o_, h_, l_, c_, a_ = (H[x].values for x in ("o", "h", "l", "c", "atr"))
    th, tl, to, tc = (T[x].values for x in ("h", "l", "o", "c"))
    out = []
    for r in d.itertuples():
        t, e = int(r.i), int(r.wave_end_h4)
        closed = int(np.searchsorted(hend, tend[t], side="right"))
        if e < closed:
            o, h, l, c = o_[e], h_[e], l_[e], c_[e]
        else:
            assert e == closed
            s = int(np.searchsorted(tstart, hend[closed - 1]))
            o, h, l, c = to[s], th[s:t + 1].max(), tl[s:t + 1].min(), tc[t]
        wick = h - max(o, c) if r.side == "long" else min(o, c) - l
        out.append(round(float(wick / a_[e - 1]), 3))
    d = d.reset_index(drop=True).copy()
    d["spike_wick_atr"] = np.array(out, float)
    d["spike"] = d.spike_wick_atr > SPIKE
    return d


def chosen(ctx, tf, ev, f3):
    """round10 と同じ順(帯 38.2〜78.6% → 押しごとに型ごと最初の1回 → 利確が損切りの2倍以上)。
    F3 は「最初の1回」を選ぶ前にふるう(見送った後、同じ押しの別の抜けは数えてよい = AI の仮定)。"""
    ev = spikes(ctx, tf, ev)
    if f3:
        ev = ev[~(ev.spike | ev.sp_low | ev.sp_brk | ev.sp_entry)]
    full = F.pick(ev, "Z3")
    d = full[full.rr1 >= 2].sort_values(["i", "side", "kind"]).reset_index(drop=True)
    d.insert(0, "scene", d.groupby(["side", "end_i"], sort=False).ngroup() + 1)
    d["target_pips"] = ((d.g1 - d.entry).abs() * 100).round(1)
    return d


def load(name):
    return pd.read_pickle(F.CACHE / f"events_{name}.pkl")


def ladder(name):
    t0 = time.time()
    P = F.params()
    bars = F.all_bars(P)
    tf = F.LADDERS[name][1]
    path = F.CACHE / f"events_{name}.pkl"
    out = pd.read_pickle(path) if path.exists() else {}
    for key in EVENTS:
        if key in out:
            continue
        switch(key)
        out[key] = F.run(P, F.context(P, bars, name), tf, 5)[0]
        print(name, key, "rows", len(out[key]), round(time.time() - t0, 1), flush=True)
    pd.to_pickle(out, F.CACHE / f"events_{name}.pkl")
    # 全部 off は round10 の行と同じでなければならない
    old = pd.read_pickle(F.CACHE.parent / "round10_cache" / f"events_{name}.pkl")[0]
    pd.testing.assert_frame_equal(out["base"][old.columns], old)
    print(name, "base = round10: all", len(old), "rows identical")
    for key, e in out.items():
        print(name, key, "i0==forming bar", int((e.wave_start_h4 >= e.wave_end_h4).sum()), "extended", int((e.window > P.lookback).sum()),
              "still on edge", int(e.start_edge.sum()))


def stat(d):
    pb = d.drop_duplicates("scene")
    r = dict(scenes=len(pb), entries=len(d), A=int((d.kind == "A").sum()), B=int((d.kind == "B").sum()),
             scenes_per_month=round(len(pb) / MONTHS, 2), entries_per_month=round(len(d) / MONTHS, 2))
    for y in YEARS:
        r["scenes_" + y] = int((pb.time.str[:4] == y).sum())
        r["entries_" + y] = int((d.time.str[:4] == y).sum())
    r["buy_scenes"], r["sell_scenes"] = int((pb.side == "long").sum()), int((pb.side == "short").sum())
    r["buy_entries"], r["sell_entries"] = int((d.side == "long").sum()), int((d.side == "short").sum())
    r["median_stop_pips"] = round(float(d.stop_pips.median()), 1) if len(d) else None
    r["median_target_over_stop"] = round(float(d.rr1.median()), 2) if len(d) else None
    return r


def report():
    P = F.params()
    bars = F.all_bars(P)
    rows, diag = [], []
    for name in LADDERS:
        evs = load(name)
        tf = F.LADDERS[name][1]
        base = None
        for v, (key, f3) in VARIANTS.items():
            switch(key)
            ctx = F.context(P, bars, name)
            d = chosen(ctx, tf, evs[key], f3)
            d.insert(1, "ladder", name)
            ids = set(zip(d.side, d.time, d.kind))
            base = ids if v == "round10" else base
            rows.append(dict(ladder=name, variant=v, label=LABEL[v], **stat(d),
                             same_entries_as_round10=len(ids & base), removed=len(base - ids), added=len(ids - base)))
            if v in ("round10", "all"):
                d.to_csv(F.OUT / (f"scenes_{name}.csv" if v == "all" else f"scenes_{name}_round10.csv"), index=False, encoding="utf-8-sig")
            if v == "F3":
                r10 = chosen(ctx, tf, evs["base"], False)
                diag.append(dict(ladder=name, sp_low=int(r10.sp_low.sum()), sp_brk=int(r10.sp_brk.sum()), sp_entry=int(r10.sp_entry.sum()),
                                 wave_end_wick=int(r10.spike.sum()), any=int((r10.sp_low | r10.sp_brk | r10.sp_entry | r10.spike).sum())))
            if v in ("F2", "F2near"):
                r10 = chosen(ctx, tf, evs["base"], False)
                print(name, v, "round10 entries with start on first bar", int(r10.start_edge.sum()),
                      "| entries with widened window", int((d.window > P.lookback).sum()), d.window.value_counts().to_dict())
        switch("F4")
        ctx0 = F.context(P, bars, name)
        for k, fr, n in ((P.k_h4, ctx0[0]["H4"], "wave"), (P.k_htf, ctx0[0]["D"], "upper")):
            print(name, "both-swing bars", n, F.low_first(fr, bars["M1"], k)[1])
    t = pd.DataFrame(rows)
    t.to_csv(F.OUT / "counts.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(diag).to_string(index=False))
    md(t, pd.DataFrame(diag))
    print((F.OUT / "counts.md").read_text(encoding="utf-8"))


def md(t, diag):
    L = ["# 12回目の数(勝ち負けは計算していない)", "",
         "ドル円、2022-01 から 2025-06(42か月)、買いも売りも。帯は 38.2〜78.6%、利確が損切りの2倍以上。所有者は未確認。",
         "場面 = 同じ押し・戻りを1つと数えたもの。入る回数 = 抜けてすぐ(A)と戻ってから(B)。", "",
         "- ① 戻ってから: 抜けた足より後に、抜けた足の終値より普段の値幅の0.3倍先まで一度進み、それから後の足でネックへ戻った時だけ。",
         "- ② 大きい波の始まりが、探す250本の一番左の足なら、500・1000・2000本へ広げる。帯も、波をやめる線(78.6%)もその始まりから測る。",
         "- ③ 押しの端・抜けた足・入る足の値幅が、その1本前の普段の値幅の3倍以上、または波の端の足のひげが2倍超なら見送る。",
         "- ④ 1本が山でも谷でもある足は、1分足で先に付いた方を先に並べる。"]
    for name in LADDERS:
        d = t[t.ladder == name]
        L += ["", f"## {name} {NAME[name]}", "",
              "| 版 | 場面 | 入る回数(A/B) | 月平均(場面/回) | 2022(場面/回) | 2023 | 2024 | 2025(6月まで) | 買/売(場面) | 買/売(回) | 損切り幅pips(中央) | 利確÷損切り(中央) | 10回目から消えた/増えた(回) |",
              "|" + "---|" * 13]
        for r in d.to_dict("records"):
            y = " | ".join(f"{r['scenes_' + y]}/{r['entries_' + y]}" for y in YEARS)
            L.append(f"| {r['label']} | {r['scenes']} | {r['entries']} ({r['A']}/{r['B']}) | {r['scenes_per_month']}/{r['entries_per_month']} | {y} | "
                     f"{r['buy_scenes']}/{r['sell_scenes']} | {r['buy_entries']}/{r['sell_entries']} | {r['median_stop_pips']} | "
                     f"{r['median_target_over_stop']} | {r['removed']}/{r['added']} |")
    L += ["", "## ②で気を付けること", "",
          "- 指示どおり「一番左の足」にすると、4時間足と1時間足の組は1回も変わらない(場面に残る入りで、始まりが一番左の物が無い)。",
          "- 点検が「切れている」と言った場面は、始まりが左端の数本内側にある。参考の行(左端から10本以内なら広げる)がそれ。全部入りには入れていない。"]
    L += ["", "## ③に当たった入り(10回目の入りのうち。重なりあり)", "",
          "| 段 | 押しの端が急な1本 | 抜けた足 | 入る足 | 波の端のひげ | どれか1つ以上 |", "|" + "---|" * 6]
    for r in diag.itertuples():
        L.append(f"| {r.ladder} | {r.sp_low} | {r.sp_brk} | {r.sp_entry} | {r.wave_end_wick} | {r.any} |")
    L += ["", "## AI の仮定(所有者は未確認)", "",
          "- ①の「離れる」は、抜けた足の終値より先へ0.3倍と読んだ。ネックから0.3倍と読むと、次の足でほぼ成り立つ(表の参考の行)。",
          "- ②の窓の広げ方(500・1000・2000本)は指示のまま。2000本でも左端ならそのまま。データの最初より前は無い。",
          "- ③の「普段の値幅」は、その足の1本前の値(その足自身を混ぜない)。見送った後、同じ押しで別の抜けができれば数える。",
          "- ④で高値と安値が同じ1分足の時は、陽線なら安値が先。"]
    (F.OUT / "counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def cut(name, ks):
    """1分足を読む所で判断の時より前に切り、足を全部作り直して、同じ行になるか。"""
    P = F.params()
    bars = F.all_bars(P)
    tf = F.LADDERS[name][1]
    evs = load(name)
    switch("all")
    full = chosen(F.context(P, bars, name), tf, evs["all"], True)
    real_read, real_c, real_f = pd.read_csv, common.CACHE, F.CACHE
    for k in ks:
        r = full.iloc[int((k + .5) * len(full) / 4)]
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
                ctx = F.context(P, b2, name)
                ev2 = F.run(P, ctx, tf, 5)[0]
                d2 = chosen(ctx, tf, ev2, True)
            finally:
                pd.read_csv, common.CACHE, F.CACHE = real_read, real_c, real_f
        want = evs["all"][evs["all"].i <= r.i].reset_index(drop=True)
        same_rows = want.equals(ev2)
        x = full[full.i <= r.i].drop(columns="ladder", errors="ignore").reset_index(drop=True)
        same_scenes = x.equals(d2)
        line = dict(ladder=name, time=r.time, side=r.side, kind=r.kind, m1_bars=len(b2["M1"]), rows=len(ev2),
                    same_rows=same_rows, scenes=len(d2), same_scenes=same_scenes)
        print(line, flush=True)
        pd.DataFrame([line]).to_csv(F.OUT / f"cut_{name}_{k}.csv", index=False)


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
        cut(a[1], [int(x) for x in a[2:]])
