"""round16 の行と数(code_round15/A/run.py の写しを短くした)。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run16.py events <段> <N> <W2 0/1>  (N=0 は W1 なし) / python run16.py report
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F

MONTHS = 42
YEARS = ("2022", "2023", "2024", "2025")
LADDERS = ("L0", "L1", "L3")
NAME = {"L0": "4時間足の波→15分足で入る(中くらい=1時間足)", "L1": "1時間足の波→5分足(中くらい=15分足)", "L3": "15分足の波→1分足(中くらい=5分足)"}
NS = (20, 27, 36, 48)
BASE_N = 27


def switch(x1, x2b, x3):
    F.SW.update(F1="close", F2="near", F4=True, G1=12, H1=False, H2A=False, H2B=True, H4=False, RE=False,
                R1=True, R2=True, R3=True, W1=BASE_N, W2=True, X1=bool(x1), X2b=bool(x2b), X3=bool(x3))


def path(name, x1, x2b, x3):
    return F.CACHE / f"ev_{name}_{int(x1)}{int(x2b)}{int(x3)}.pkl"


def events(name, x1, x2b, x3):
    P = F.params()
    switch(x1, x2b, x3)
    ev = F.run(P, F.context(P, F.all_bars(P), name), F.LADDERS[name][1], 5)[0]
    ev.to_pickle(path(name, x1, x2b, x3))
    print(name, x1, x2b, x3, "rows", len(ev), flush=True)


def chosen(ev, x2a=False, x2c=False, x4=False):
    """round16 と同じ順(急な1本の波を外す → 損切りは右肩の外 → 帯 → 押しごとに型ごと最初の1回 → 利確が損切りの2倍以上)。
    X2a・X2c は帯の前のふるい、X4 は損切りの置き直し(その後で2倍を見る)。"""
    ev = ev[~(ev.same_bar | (ev.one_bar > 0.5))].copy()
    if x2a:
        ev = ev[ev.x2a_ok]
    if x2c:
        ev = ev[ev.old_visits < 2]
    ev["stop13"] = ev.stop
    ev["stop"] = ev.stop4 if x4 else ev.stop3
    ev["x4_moved"] = bool(x4) & ((ev.stop4 - ev.stop3).abs() > 1e-9)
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
    assert (d.bars_from_extreme >= BASE_N).all()
    return d


def firsts(d):
    return d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "end_i"]).reset_index(drop=True)


def load(name, x1=0, x2a=0, x2b=0, x2c=0, x3=0, x4=0):
    return chosen(pd.read_pickle(path(name, x1, x2b, x3)), x2a, x2c, x4)


BASE = {"L0": dict(x1=1), "L1": dict(x1=1, x2a=1, x2b=1, x2c=1, x3=1, x4=1), "L3": dict(x1=1, x2a=1, x2b=1, x2c=1, x3=1, x4=1)}
_ALL = dict(x1=1, x2a=1, x2b=1, x2c=1, x3=1, x4=1)
_X2 = dict(x2a=1, x2b=1, x2c=1)
VERSIONS = [("16回目のまま", {}), ("X1だけ(不具合直し)", dict(x1=1)), ("X2aだけ(波の中に山谷2つか20本)", dict(x2a=1)),
            ("X2bだけ(端の長いひげは実体)", dict(x2b=1)), ("X2cだけ(3回目は使わない)", dict(x2c=1)), ("X2全部", _X2),
            ("X3だけ(中くらいの足で1回)", dict(x3=1)), ("X4だけ(荒い足の外に損切り)", dict(x4=1)),
            ("X1+X2", dict(x1=1, **_X2)), ("X1+X3", dict(x1=1, x3=1)), ("X1+X4", dict(x1=1, x4=1)),
            ("全部からX2を抜く", dict(x1=1, x3=1, x4=1)), ("全部からX3を抜く", dict(x1=1, x4=1, **_X2)),
            ("全部からX4を抜く", dict(x1=1, x3=1, **_X2)), ("全部からX1を抜く", dict(x3=1, x4=1, **_X2)),
            ("X1+X2+X3+X4 全部", _ALL)]
# ---------------------------------------------------------------- 上の足の線(情報だけ。入る・入らないは変えない)
KINDS_LV = (("day", "前の日の高値安値"), ("week", "前の週の高値安値"), ("round", "1円ごとのきりのいい値"), ("swing", "一度抜けた山・谷"))


def big_window(bars, name, r):
    """大きく見た図に出る足(判断の足まで。できかけの波の足も入る足から作る)と、その先頭の波の足の番号。"""
    wave, entry = F.LADDERS[name][0], F.LADDERS[name][1]
    base, t = bars[entry], int(r.i)
    close = base.end.values[t]
    closed = int(np.searchsorted(bars[wave].end.values, close, side="right"))
    d = bars[wave].iloc[:closed]
    s = int(np.searchsorted(base.t.values, d.end.values[-1]))
    part = base.iloc[s:t + 1]
    d = d[["t", "o", "h", "l", "c"]].iloc[-2400:]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(), l=part.l.min(), c=part.c.iloc[-1])])])
    d = d.reset_index(drop=True)
    cut_off = closed - min(closed, 2400)
    first = max(0, min(len(d) - 120, int(r.wave_start_h4) - cut_off - 10))
    return d.iloc[first:].reset_index(drop=True), cut_off + first, closed


def levels(bars, P, name, r):
    """判断の時までに分かる線。day/week = 確定した最後の日・週の高値安値。swing = 大きく見た図の範囲の波の足の確定した山(谷)で、
    その後に終値が上(下)で閉じた物(判断の足の終値も数える)。"""
    wave, entry = F.LADDERS[name][0], F.LADDERS[name][1]
    close = bars[entry].end.values[int(r.i)]
    out = {}
    for kind, tf in (("day", "D"), ("week", "W")):
        n = int(np.searchsorted(bars[tf].end.values, close, side="right"))
        out[kind] = [(float(bars[tf].h.iloc[n - 1]), "高値"), (float(bars[tf].l.iloc[n - 1]), "安値")] if n else []
    _, first, closed = big_window(bars, name, r)
    w = bars[wave].iloc[:closed]
    h, l = w.h.values, w.l.values
    c = w.c.values
    now = bars[entry].c.values[int(r.i)]
    hi, lo = F.pivot_flags(h, l, P.k_h4)
    sw = []
    for j in np.nonzero(hi[:max(closed - P.k_h4, 0)])[0]:
        if j >= first and max(c[j + 1:].max(initial=-np.inf), now) > h[j]:
            sw.append((float(h[j]), "山"))
    for j in np.nonzero(lo[:max(closed - P.k_h4, 0)])[0]:
        if j >= first and min(c[j + 1:].min(initial=np.inf), now) < l[j]:
            sw.append((float(l[j]), "谷"))
    out["swing"] = sw
    return out


def distances(bars, P, name, r):
    lv = levels(bars, P, name, r)
    res = {}
    for key, px in (("extreme", r.low), ("entry", r.entry)):
        for kind, _ in KINDS_LV:
            if kind == "round":
                d = abs(px - round(px))
            else:
                d = min((abs(px - v) for v, _ in lv[kind]), default=np.nan)
            res[f"{key}_to_{kind}_pips"] = round(float(d) * 100, 1)
    return res


def stat(d):
    f = firsts(d)
    r = dict(scenes=len(f), entries=len(d))
    for y in YEARS:
        r["y" + y] = int((f.time.str[:4] == y).sum())
    med = lambda x: round(float(x.median()), 2) if len(x) else np.nan
    r.update(buy=int((f.side == "long").sum()), sell=int((f.side == "short").sum()),
             stop_pips=med(f.stop_pips), target_over_stop=med(f.rr1), second_scenes=int(f.second_break.sum()),
             second_entries=int(d.second_break.sum()), x4_moved=int(f.x4_moved.sum()))
    for y in YEARS:
        r["second" + y] = int(f[f.second_break].time.str[:4].eq(y).sum())
    return r


def report():
    P = F.params()
    bars = F.all_bars(P)
    rows, small = [], []
    for name in LADDERS:
        for label, sw in VERSIONS:
            d = load(name, **sw)
            rows.append(dict(ladder=name, version=label, **{k: sw.get(k, 0) for k in ("x1", "x2a", "x2b", "x2c", "x3", "x4")}, **stat(d)))
        base = load(name, **BASE[name])
        ex = pd.DataFrame([distances(bars, P, name, r) for r in base.itertuples()], index=base.index)
        base = pd.concat([base, ex], axis=1)
        base.insert(1, "ladder", name)
        base.to_csv(F.OUT / f"scenes_{name}.csv", index=False, encoding="utf-8-sig")
        for label, d in (("元の版", base), ("16回目のまま", load(name))):
            f = firsts(d)
            for y in YEARS + ("計",):
                g = f if y == "計" else f[f.time.str[:4] == y]
                small.append(dict(ladder=name, version=label, year=y, scenes=len(g), under5=int((g.stop_pips < 5).sum()),
                                  under10=int((g.stop_pips < 10).sum()), under_3spread=int((g.stop_pips < 0.9).sum())))
    t, s = pd.DataFrame(rows), pd.DataFrame(small)
    t.to_csv(F.OUT / "counts.csv", index=False, encoding="utf-8-sig")
    s.to_csv(F.OUT / "small_stop.csv", index=False, encoding="utf-8-sig")

    # round16 と同じか(全部 off)/ L0 の元の版で変わった行
    key = ["side", "time", "kind"]
    same = {}
    for name in LADDERS:
        old = pd.read_csv(F.OUT.parent / "round16" / f"scenes_{name}.csv", encoding="utf-8-sig")
        new = load(name)
        cols = key + ["entry", "stop", "g1", "rr1"]
        a, b = old[cols].sort_values(key).reset_index(drop=True), new[cols].sort_values(key).reset_index(drop=True)
        same[name] = bool(len(a) == len(b) and (a[key] == b[key]).all().all() and np.allclose(a[cols[3:]], b[cols[3:]]))
    old = pd.read_csv(F.OUT.parent / "round16" / "scenes_L0.csv", encoding="utf-8-sig")
    new = load("L0", **BASE["L0"])
    cols = key + ["wave_start", "wave_end", "low", "neck", "entry", "stop", "g1", "rr1"]
    m = old[cols].merge(new[cols], on=key, how="outer", suffixes=("_16", "_17"), indicator=True)
    diff = m[(m._merge != "both") | np.any([~np.isclose(m[c + "_16"], m[c + "_17"]) for c in cols[3:]], axis=0)]
    diff.to_csv(F.OUT / "L0_changes.csv", index=False, encoding="utf-8-sig")

    L = ["# 17回目の数(勝ち負けは計算していない)", "",
         "ドル円、2022-01 から 2025-06。所有者は未確認。場面 = 同じ押し・戻りを1つと数えたもの。年は入る時(世界標準時)。",
         "2回目の抜け = 一度ネックを抜けて内側に戻った後の抜け(戻ってからの入りは、その抜けが2回目かどうか)。損切り・利確÷損切りは場面の1回目の中央の値。"]
    for name in LADDERS:
        L += ["", f"## {NAME[name]}" + ("(元の版 = 16回目 + X1だけ)" if name == "L0" else "(元の版 = X1+X2+X3+X4 全部)"), "",
              "| 版 | 場面 | 2022 | 2023 | 2024 | 2025(6月まで) | 入る回数 | 買い/売り | 2回目の抜けの場面 (22/23/24/25) | 1回目の抜けの場面 | 損切りpips | 利確÷損切り | X4で損切りが動いた場面 |",
              "|" + "---|" * 13]
        for r in t[t.ladder == name].to_dict("records"):
            L.append(f"| {r['version']} | {r['scenes']} | " + " | ".join(str(r["y" + y]) for y in YEARS)
                     + f" | {r['entries']} | {r['buy']}/{r['sell']} | {r['second_scenes']} (" + "/".join(str(r["second" + y]) for y in YEARS)
                     + f") | {r['scenes'] - r['second_scenes']} | {r['stop_pips']} | {r['target_over_stop']} | {r['x4_moved']} |")
    L += ["", "## 損切りが近すぎる場面(数えただけ。外していない)", "",
          "スプレッドはドル円 0.3pips と置いた(AIの仮定)。その3倍 = 0.9pips。", "",
          "| 組 | 版 | 年 | 場面 | 5pips未満 | 10pips未満 | 0.9pips未満 |", "|" + "---|" * 7]
    for r in s.to_dict("records"):
        L.append(f"| {r['ladder']} | {r['version']} | {r['year']} | {r['scenes']} | {r['under5']} | {r['under10']} | {r['under_3spread']} |")
    L += ["", "## 16回目との比べ", "",
          "- 全部切ると16回目の表と同じ行・値: " + "、".join(f"{k} {'はい' if v else 'いいえ'}" for k, v in same.items()),
          f"- 4時間足の組の元の版で16回目から変わった行: {len(diff)}(L0_changes.csv)"]
    for r in diff.to_dict("records"):
        where = {"left_only": "16回目だけにある", "right_only": "17回目で増えた", "both": "値が変わった"}[r["_merge"]]
        ch = "、".join(f"{c} {r[c + '_16']}→{r[c + '_17']}" for c in cols[3:] if r["_merge"] == "both" and not np.isclose(r[c + '_16'], r[c + '_17']))
        L.append(f"  - {r['time']}(世界標準時) {r['side']} {r['kind']}: {where} {ch}")
    L += ["", "## 読み方と AI の仮定(所有者は未確認。資料に根拠の無い数字)", "",
          "- X1: 波の始まりの次の足から今までの一番先の値を終わりにする(不具合直し)。",
          "- X2a: 波の中の確定した山谷が2つ以上、または波が20本以上。X2b: 端の足のひげが ATR×2 超なら実体の端。",
          "- X2c: 「半分以上戻る」は、帯に入ってからの底から波の端までの半分を終値で越えること(AIの読み)。2回あったら次は使わない。",
          "- X3: 端より後の、端より高い安値(左右2本、確定)。無ければ抜けを数えず、次の抜けか戻りを待つ(待ち方はAIの読み)。",
          "- X4: 前の6本に値幅 ATR×3 以上の足があれば、損切りはそのひげの外 ATR×0.5。その後で利確が損切りの2倍未満なら見送り。",
          "- 線: 前の日・前の週は確定した最後の足(NY17時区切り)。一度抜けた山・谷は大きく見た図の範囲だけ。入る・入らないには使っていない。",
          "- 線までの距離は scenes_*.csv の extreme_to_* と entry_to_*(pips)。"]
    L += ["", "## 気づいた事(数と絵から。判定ではない)", "",
          "- X4(荒い足の外に損切り)は、場面の数も損切りの値も1つも変えなかった。値幅が ATR×3 以上の足が少なく、あっても損切りの側のひげでないことが多い。",
          "  16回目の目で「入る直前に大きく振れた」とされた5場面の前6本の最大は ATR の 2.84 / 1.51 / 3.09 / 1.90 / 0.92 倍(3倍を超えるのは1つ)。2つは入る足自体が 4.13 倍と 3.17 倍(前の6本に入らない)。",
          "- X1 は1時間足の組だけ効いた(2場面が消えた。2023-06-07 と 06-09 の売り)。4時間足と15分足の組の場面は同じ。",
          "- 線までの距離: 「前の日の高値安値」は押し・戻りの先そのものである事が多い(先が前の日にできた場合)。抜けた山・谷は数が多く、どこにいても近くにある。このままでは「線の所で入った」の証拠にならない。",
          "- 絵の抜けた山・谷は、多すぎて足が読めないので、押し・戻りの先と入る値に近い2本ずつまでに減らした(表の距離は全部から)。幅の広い絵の1円の線は薄くし、字は5円ごと。",
          "", "## 絵と確かめ(docs/research/round17/index.html)", "",
          "- 4時間足の組は全11場面、1時間足と15分足の組は時刻順に同じ間隔で15場面ずつ。41場面 123枚。ページ 2.1MB。",
          "- 123枚とも: 判断の時より後の足は無い・足の値は元の1分足と一致・描き直して同じ(check_pictures.csv)。",
          "- 1分足を判断の時で切って作り直し: 8場面中8が同じ行・同じ線の距離(check_cut.csv)。",
          "- 4時間足の組の場面の行は16回目と同じ。絵は、点線と「2回目の抜け」の字が増えたので16回目と見た目が違う。",
          "- 元の大きさで開いた絵: 約20枚(途中の版を含む)。残りとスマホでの見え方は未確認。",
          "- 読んだ: 作業の決まり、失敗の記録、16回目のまとめ・目の判定・数の紙・コード。",
          "- 読んでいない: 元のスライド2つ(元の教材は未読)、先生の図そのもの、必須項目の一覧、所有者の決定の記録。"]
    (F.OUT / "counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    a = sys.argv[1:]
    F.OUT.mkdir(parents=True, exist_ok=True)
    if a[0] == "events":
        events(a[1], int(a[2]), int(a[3]), int(a[4]))
    else:
        report()
