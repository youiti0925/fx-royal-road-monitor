"""小さい波の版の成績。    python report.py
門(study_gate.require)を通るまで何も読まず、何も計算しない。まだ一度も本物の値段で動かしていない。
足の組ごとに分けて出し、まとめ(組をまたいで1時間あけ)は別に出す。"""
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import study_gate

import numpy as np
import pandas as pd

import arith
import choose
import data
import run
import values as V

NAMES = {"S1": "1時間足の波→5分足", "S6": "1時間足の波→15分足", "S4": "1時間足の波→1分足", "S2": "30分足の波→5分足",
         "P15": "15分足の波→5分足", "S3": "15分足の波→1分足", "P05": "5分足の波→1分足"}
FORMS = {"C3": "三回の底・天井の首", "C2": "二番底・二番天井の首", "SH": "旗・三角・くさびの線", "HS": "三尊・逆三尊の首"}


def m1_quotes():
    d = data._read(["BidOpen", "BidHigh", "BidLow", "AskOpen", "AskHigh", "AskLow"])
    return dict(t=d.t.values, bo=d.BidOpen.values, bh=d.BidHigh.values, bl=d.BidLow.values,
                ao=d.AskOpen.values, ah=d.AskHigh.values, al=d.AskLow.values)


def settle(quotes, trades, extra_pips):
    """入りの表に、結果・出た時刻・損益÷損切り幅・損益がゼロになる勝率を足す。"""
    out = []
    for r in trades:
        sp = r["spread_pips"] * data.PIP
        ex = extra_pips * data.PIP
        res, when, ratio = arith.resolve(quotes, r["side"], r["time"], r["entry"], r["stop"], r["wave_end"], sp, ex)
        out.append(dict(r, result=res, exit_time=when, r=ratio,
                        be=arith.breakeven(r["side"], r["entry"], r["stop"], r["wave_end"], sp, ex)))
    return pd.DataFrame(out)


def line(label, t):  # K65
    """1行。勝率の横に必ず損益がゼロになる勝率。未決着は勝率に入れない。"""
    done = t[t.result.isin(["win", "loss"])] if len(t) else t
    n = len(done)
    if not n:
        return f"{label}: 件数 {len(t)}、決着 0"
    wins = int((done.result == "win").sum())
    lo, hi = arith.wilson(wins, n)
    return (f"{label}: 件数 {len(t)} 勝ち {wins} 負け {n - wins} 未決着 {len(t) - n} 勝率 {100 * wins / n:.1f}%"
            f"(95%の幅 {100 * lo:.1f}〜{100 * hi:.1f}%) 損益がゼロになる勝率 {100 * done.be.mean():.1f}%"
            f" 1回の損益÷損切り幅 {done.r.mean():.3f}")


def controls(rng, bars, ctx, quotes, spread, trades, extra_pips):
    """偶然の入り2つ(同じ月・同じ向き / さらに4時間足の向きも同じ)と、にせの線。損切り幅と利確幅は本物と同じ。"""
    cache = {}
    for name in sorted({r["ladder"] for r in trades}):
        tf = run.C.ladders()[name][1]
        b = bars[tf]
        end = b.end.values
        calm = np.array([not ctx.near_release(x) for x in end])
        n = np.searchsorted(ctx.h4_end, end, side="right")
        cache[name] = dict(c=b.c.values, atr=b.atr.values, end=end, months=end.astype("datetime64[M]"), calm=calm,
                           h4=np.where(n > 0, ctx.h4_dir[np.maximum(n - 1, 0)], 0))
    draws = V.whole("B01")
    results = {"偶然の入り": [], "偶然の入り(4時間足の向きも同じ)": [], "にせの線": []}
    for k in range(draws):
        got = {key: [] for key in results}
        for r in trades:
            x = cache[r["ladder"]]
            sign = 1 if r["side"] == "long" else -1
            month = np.datetime64(pd.Timestamp(r["time"]), "M")
            picks = {"偶然の入り": arith.random_bar(rng, x["months"], month, x["calm"]),
                     "偶然の入り(4時間足の向きも同じ)": arith.random_bar(rng, x["months"], month, x["calm"] & (x["h4"] == sign)),
                     "にせの線": arith.fake_line_entry(rng, x, r["side"], r["level"], int(r["low_i"]))}
            for key, i in picks.items():
                if i is None:
                    continue
                price = float(x["c"][i])
                when = str(pd.Timestamp(x["end"][i]))
                sp = float(spread[1][spread[0].searchsorted(np.datetime64(pd.Timestamp(when))) - 1])
                got[key].append(dict(side=r["side"], time=when, entry=price, stop=price - (r["entry"] - r["stop"]),
                                     wave_end=price + (r["wave_end"] - r["entry"]), spread_pips=sp))
        for key, rows in got.items():
            t = settle(quotes, rows, extra_pips)
            done = t[t.result.isin(["win", "loss"])] if len(t) else t
            if len(done):
                results[key].append((100 * (done.result == "win").mean(), done.r.mean()))
    return results


def show_controls(results, real):
    done = real[real.result.isin(["win", "loss"])]
    out = []
    for key, sets in results.items():
        if not sets or not len(done):
            out.append(f"■ {key}: 比べられない")
            continue
        a = np.array(sets)
        out.append(f"■ {key}({len(a)}組) 勝率の中央値 {np.median(a[:, 0]):.1f}% 損益÷損切り幅の中央値 {np.median(a[:, 1]):.3f}"
                   f" / 本物以上だった組の割合: 勝率 {(a[:, 0] >= 100 * (done.result == 'win').mean()).mean():.3f}"
                   f" 損益 {(a[:, 1] >= done.r.mean()).mean():.3f}")
    return out


def reason(r):
    """入る理由を普通の言葉で(足の組・向き・時刻・入り方)。"""  # K64
    how = f"{FORMS[r['form']]}を終値で抜けて次の足も続いた" if r["etype"] == "抜け" else f"{FORMS[r['form']]}の抜けた線まで戻って反発した"
    return f"{NAMES[r['ladder']]} {'買い' if r['side'] == 'long' else '売り'} {r['time'][:16]}(世界標準時): 4時間足の向きと同じ、{how}"


# 所有者の形ごとに、見るか・根拠Bに数えるか・コードの場所
COVERAGE = (("二番底・二番天井", "見る", "rules.py:second_bottom", "数える"), ("三回の底・天井", "見る", "candidates.py:triple_bottom", "数える(底の高さがそろう時)"),
            ("三尊・逆三尊", "見る", "candidates.py:hs_points", "数える"), ("上昇フラッグ・下降フラッグ", "見る(戻りの向きに傾く平行)", "shapes.py:classify", "数える"),
            ("上昇三角・下降三角(抜ける側が平ら)", "見る", "shapes.py:classify", "数える"), ("対称三角", "見る", "shapes.py:classify", "数える"),
            ("抜ける側と反対が平らな三角", "見ない", "", ""), ("くさび", "見る", "shapes.py:classify", "数える"),
            ("抜けて戻って反発(第2波)", "見る", "candidates.py:retests", "入り方「戻り」として分ける"), ("横ばいの箱", "見ない", "", ""))


def coverage():
    """見る形と見ない形。"""  # K38
    return ["■ 見る形・見ない形"] + [f"- {a}: {b}{'。根拠Bに' + d if d else ''}{'(' + c + ')' if c else ''}" for a, b, c, d in COVERAGE]


def release_counts(ctx, t):
    """指標の幅・介入の帯・急な値動きの中の入りの数(0 のはず)と、使った幅。"""  # K03 K05 K06
    when = [np.datetime64(pd.Timestamp(x)) for x in t.time]
    lo, hi = V.nums("A42")
    inside = sum(ctx.near_release(x) for x in when)
    band = t[(t.side == "long") & (t.entry >= lo) & (t.entry <= hi)]
    sharp = sum(ctx.crisis(run.C.ladders()[n][1], x) for n, x in zip(t.ladder, when))
    return [f"■ 指標の前後{V.text('A41')}分の中の入り: {inside}(幅は所有者が未決)。見た指標: {V.text('A40')}。要人発言は集めていない",
            f"■ {lo:g}〜{hi:g}円の買い: {len(band)}。要人発言は集めていない",
            f"■ 急な値動き(ATRの{V.text('A43')}倍)の最中の入り: {sharp}(決め方は AI の仮定、所有者は未決)"]


def checked_lists():
    """確かめた物と確かめていない物。原因と対策の場所。"""  # K62 K67 K69
    import csv
    with open(STUDY / "FIDELITY.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    missing = [r["id"] for r in rows if r["status"] == "missing"]
    with open(V.PATH, encoding="utf-8-sig") as f:
        ai = [r for r in csv.DictReader(f) if r["basis"] not in ("owner", "material")]
    done = [r["id"] for r in rows if r["status"] == "implemented"]
    return ["■ 前の調査の原因と対策: research_pdca/triple2_draft/causes/causes.md",
            f"■ 確かめた物: コードがある項目 {len(done)} 個: {' '.join(done)}。1分足から作り直して前の328件と同じ。打ち切り試験8件",
            "■ 確かめていない物", f"■ できていない資料の項目 {len(missing)} 個: {' '.join(missing)}", f"■ AI が選んだ値(所有者は未決) {len(ai)} 個(ASSUMPTIONS.csv)",
            "■ 楽天の値段と費用は確かめていない。FXCM の値段。ファンダと要人発言は集めていない"]


def header(per, pooled):
    """何を調べたか: 王道(波と形)の調査。時間帯の手法は使っていない。通貨・足の組・期間・件数。"""  # K68
    return [f"調査の種類: 王道(波の形)。時間帯を選んで入る手法は使っていない。通貨の組: {V.text('A01')}",
            "件数: " + "、".join(f"{NAMES[n]} {len(per[n])}" for n in V.words("A83")) + f"、まとめ {len(pooled)}"]


def main():
    study_gate.require(STUDY)                        # 門が通らなければここで止まる。これより前に何も読まない
    values_ok = V.assert_no_override()
    assert values_ok is None and data.CUT is None
    per, _ = run.build(list(run.C.ladders()), jobs=4)
    quotes, spread = m1_quotes(), data.spread_table()
    bars = data.load_bars()
    import rules
    ctx = rules.Ctx(bars)
    print("登録した決まり PREREG.md の sha256:", hashlib.sha256((STUDY / "PREREG.md").read_bytes()).hexdigest())   # K63
    print(f"ドル円。期間 {V.text('A02')}(終わりの日は入らない)。値段は {V.text('A04')}。足の組 {len(per)} 個。")
    print("\n".join(checked_lists() + coverage()))
    pooled = choose.pool(per)
    print("\n".join(header(per, pooled)))
    print("\n".join(release_counts(ctx, pooled)))
    groups = [(NAMES[n], per[n]) for n in V.words("A83")] + [("まとめ(組をまたいで1時間あけ)", pooled)]
    costs = V.nums("B05")
    for label, d in groups:
        rows = d.to_dict("records")
        if not rows:
            print(f"\n## {label}: 入りなし")
            continue
        print(f"\n## {label}")
        for pips in costs:
            t = settle(quotes, rows, pips)
            tag = "記録の売値と買値の差だけ" if pips == 0 else f"差+{pips:g}pips"
            print(line(f"全部の入りを数える({tag})", t))
            s = t.sort_values("time")
            keep = arith.one_at_a_time(pd.to_datetime(s.time).values, [None if pd.isna(x) else x for x in s.exit_time])
            print(line(f"持っている間は次を入らない({tag})", s[keep]))
        base = settle(quotes, rows, costs[0])
        for col, title in (("side", "向き"), ("etype", "入り方"), ("form", "形"), ("axes", "根拠の数"), ("five", "5軸の数")):
            for key, g in base.groupby(col):
                print(line(f"  {title}={key}", g))
        for key, g in base.groupby(base.time.str[:4]):
            print(line(f"  年={key}", g))
        rng = np.random.default_rng(V.whole("B02"))
        print("\n".join(show_controls(controls(rng, bars, ctx, quotes, spread, rows, costs[0]), base)))
    t = settle(quotes, pooled.to_dict("records"), costs[0])
    print("\n■ 入る理由(まとめの1回ずつ)")
    for r in t.to_dict("records"):
        print(reason(r), "→", r["result"])
    review = t[["ladder", "time", "side", "result", "axes", "five", "dir_w", "dir_d", "rev_kind"]].copy()      # K59
    for col in ("そろっていた物", "欠けていた物", "入るべきでなかった条件", "損切りの位置", "入る位置", "上の足に逆らったか", "ファンダ", "線と理由", "原因と対策"):
        review[col] = ""
    review.to_csv(STUDY / "data/review.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
