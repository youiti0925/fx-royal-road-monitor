"""round16 の行と数(code_round15/A/run.py の写しを短くした)。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run16.py events <段> <N> <W2 0/1>  (N=0 は W1 なし) / python run16.py report
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F
PR = F.PR

MONTHS = 42
YEARS = ("2022", "2023", "2024", "2025")
LADDERS = ("L0", "L1", "L3")
NAME = {"L0": "4時間足の波→15分足で入る(中くらい=1時間足)", "L1": "1時間足の波→5分足(中くらい=15分足)", "L3": "15分足の波→1分足(中くらい=5分足)"}
NS = (20, 27, 36, 48)
BASE_N = 27


def switch(n, w2):
    F.SW.update(F1="close", F2="near", F4=True, G1=12, H1=False, H2A=False, H2B=True, H4=False, RE=False,
                R1=True, R2=True, R3=True, W1=n, W2=bool(w2))


def path(name, n, w2):
    return F.CACHE / f"ev_{name}_{n}_{int(w2)}.pkl"


def events(name, n, w2):
    P = F.params()
    switch(n, w2)
    rej = []
    ev = F.run(P, F.context(P, F.all_bars(P), name), F.LADDERS[name][1], 5, rejected=rej)[0]
    ev.to_pickle(path(name, n, w2))
    print(name, n, w2, "rows", len(ev), flush=True)


def chosen(ev):
    """round15 A の「3つ全部」と同じ順(急な1本の波を外す → 損切りは右肩の外 → 帯 → 押しごとに型ごと最初の1回 → 利確が損切りの2倍以上)。"""
    ev = ev.copy() if "onebar" in PR.OFF else ev[~(ev.same_bar | (ev.one_bar > 0.5))].copy()
    ev["stop13"] = ev.stop
    ev["stop"] = ev.stop3
    ev["rr1"] = ((ev.g1 - ev.entry) / (ev.entry - ev.stop)).round(3)
    ev["rr2"] = ((ev.g2 - ev.entry) / (ev.entry - ev.stop)).round(3)
    ev["stop_pips"] = ((ev.entry - ev.stop).abs() * PR.SCALE).round(1)
    bad = ((ev.entry - ev.stop) > 0) != (ev.side == "long")
    assert PR.OFF or F.OFFRUN or not bad.any()
    ev = ev[~bad].copy()     # 条件を外すと損切りが入る値の向こう側に来る行が出る: 取引にならないので除く
    full = F.pick(ev, "Z3")
    d = full if "rr" in PR.OFF else full[full.rr1 >= 2].sort_values(["i", "side", "kind"]).reset_index(drop=True)
    d.insert(0, "scene", d.groupby(["side", "end_i"], sort=False).ngroup() + 1)
    d["target_pips"] = ((d.g1 - d.entry).abs() * PR.SCALE).round(1)
    d["bars_from_extreme"] = d.i - d.low_i
    d["edge_only"] = d.retrace <= 0.382 + 0.1 * (0.786 - 0.382)
    return d


def firsts(d):
    return d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "end_i"]).reset_index(drop=True)


def load(name, n, w2, w3):
    d = chosen(pd.read_pickle(path(name, n, w2)))
    if n:
        assert (d.bars_from_extreme >= n).all()
    if w2:
        b = d[d.kind == "B"]
        assert (b.beyond_atr <= 1 + 1e-3).all()
    if w3:                                   # 場面の1回目の入りが帯の端なら、場面ごと別にする
        f = firsts(d)
        bad = set(zip(f[f.edge_only].side, f[f.edge_only].end_i))
        d = d[[(s, e) not in bad for s, e in zip(d.side, d.end_i)]]
    return d


def stat(d):
    f = firsts(d)
    r = dict(scenes=len(f), entries=len(d))
    for y in YEARS:
        r["y" + y] = int((f.time.str[:4] == y).sum())
    med = lambda x: round(float(x.median()), 2) if len(x) else np.nan
    r.update(buy=int((f.side == "long").sum()), sell=int((f.side == "short").sum()), per_month=round(len(f) / MONTHS, 2),
             stop_pips=med(f.stop_pips), target_over_stop=med(f.rr1), hours=med(f.hours), edge=int(f.edge_only.sum()))
    return r


def versions():
    v = [("なし(15回目のまま)", 0, 0, 0)]
    v += [(f"待つ{n}本だけ", n, 0, 0) for n in NS]
    v += [("戻りはネックの近くだけ", 0, 1, 0), ("帯の端を別にするだけ", 0, 0, 1)]
    v += [(f"待つ{n}本+戻り近く" + ("(元の版)" if n == BASE_N else ""), n, 1, 0) for n in NS]
    v += [("待つ27本+帯の端を別", BASE_N, 0, 1), ("戻り近く+帯の端を別", 0, 1, 1)]
    v += [(f"待つ{n}本+戻り近く+帯の端を別", n, 1, 1) for n in NS]
    return v


def report():
    rows = []
    for name in LADDERS:
        for label, n, w2, w3 in versions():
            d = load(name, n, w2, w3)
            rows.append(dict(ladder=name, version=label, N=n, W2=w2, W3=w3, **stat(d)))
        d = load(name, BASE_N, 1, 0)
        d.insert(1, "ladder", name)
        f = firsts(d)
        edge = set(zip(f[f.edge_only].side, f[f.edge_only].end_i))
        is_edge = np.array([(s, e) in edge for s, e in zip(d.side, d.end_i)], bool)
        for suffix, part in (("", d), ("_no_edge", d[~is_edge]), ("_edge", d[is_edge])):
            part.to_csv(F.OUT / f"scenes_{name}{suffix}.csv", index=False, encoding="utf-8-sig")
    t = pd.DataFrame(rows)
    t.to_csv(F.OUT / "counts.csv", index=False, encoding="utf-8-sig")
    L = ["# 16回目の数(勝ち負けは計算していない)", "",
         "ドル円、2022-01 から 2025-06(42か月)。所有者は未確認。場面 = 同じ押し・戻りを1つと数えたもの。",
         "損切り・利確÷損切り・時間は、場面の1回目の入りの中央の値。時間 = 端の足の始まりから入る足の終わりまで(時計の時間)。",
         "「元の版」= 15回目A(3つ全部)+ 待つ27本 + 戻りはネックから ATR×1 以内。帯の端は残して、別の表にも分ける。"]
    for name in LADDERS:
        L += ["", f"## {name} {NAME[name]}", "",
              "| 版 | 場面 | 2022 | 2023 | 2024 | 2025(6月まで) | 入る回数 | 買い/売り | 月あたり | 損切りpips | 利確÷損切り | 端から入るまで(時間) | 帯の端の場面 |",
              "|" + "---|" * 13]
        for r in t[t.ladder == name].to_dict("records"):
            L.append(f"| {r['version']} | {r['scenes']} | " + " | ".join(str(r["y" + y]) for y in YEARS)
                     + f" | {r['entries']} | {r['buy']}/{r['sell']} | {r['per_month']} | {r['stop_pips']} | {r['target_over_stop']} | {r['hours']} | {r['edge']} |")
    L += ["", "## AI の読み・仮定(所有者は未確認)", "",
          "- 待つ本数: 調べて決めた + AIの仮定。先生の図の形は入る足で12〜136本(中央48くらい)、目の判定では27本で分かれた。27という数字は AI の仮定。",
          "- 早い抜けは数えず、値段が一度ネックの内側に戻ってからの次の抜け、または早い抜けの後の戻りの入り(27本以上の時)を使う(AIの読み)。",
          "- 戻りはネックから ATR×1 以内(入る足、1本前の ATR): AIの仮定。外れた足は見送り、同じ戻り待ちを続ける。",
          "- 帯の端: 端が38.2の線から帯の幅の1割以内(AIの仮定)。場面の1回目の入りで決める。",
          "- R1〜R3、帯、利確÷損切り2以上などは15回目のまま(資料に根拠の無い数字を含む)。"]
    L += ["", "## 絵とページ(docs/research/round16/)", "",
          "- index.html: 大きい波(4時間足)は元の版の全11場面(帯の端の1場面も入れた)。1時間足の波と15分足の波は、時刻順に同じ間隔で15場面ずつ。番号は全体で通し。場面ごとに1回目の入りだけ。",
          "- wait.html: 頼まれたのは6組。早い(27本未満)と待った(元の版)の両方がある4時間足の戻りはちょうど6つ。そのうち3つは、待った方の底(天井)が早い方と違い、",
          "  待った方の絵に、早い入りの後で底(天井)を超えた値動きが映る(早い入りの結果が見える)ので出していない。同じ底(天井)の3組だけを出した(選び直しはしていない)。",
          "- それでも、待った方の絵には、早い入りの判断より後の足が映る(待った方の判断の足まで)。損切り・利確に届いたかは計算も確認もしていない。",
          "", "## 確かめ", "",
          "- W1・W2 を両方切ると、15回目A(3つ全部)の行と3つの組とも同じ(248・731・3581 行)。",
          "- 絵 141 枚: 判断の時より後の足は無い。足の値は元の1分足から作り直した値と一致。描き直して1点も違わない(check_pictures.csv)。",
          "- 1分足を判断の時で切って作り直し: 8場面中8が同じ(check_cut.csv)。",
          "- 開いた絵(元の大きさ): 14 枚(4時間足の組の1番の3枚、2・4・5・8・11番の入る所、1時間足の組2枚、15分足の組2枚、比べ1の早い・待った)。残り 127 枚とスマホでの見え方は未確認。",
          "- 読んだ: 作業の決まり、失敗の記録、15回目のまとめ・形の数字・A の数、15回目A のコードと確かめのコード。",
          "- 読んでいない: 元のスライド2つ(元の教材は未読)、先生の図そのもの、資料の必須項目の一覧、所有者の決定の記録。"]
    (F.OUT / "counts.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    a = sys.argv[1:]
    F.OUT.mkdir(parents=True, exist_ok=True)
    if a[0] == "events":
        events(a[1], int(a[2]), int(a[3]))
    else:
        report()
