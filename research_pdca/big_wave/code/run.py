"""2つの版の入りを1分足から作る。成績は計算しない。
使い方: python run.py --out <フォルダ> [--sell-h4]   (付けなければ 2版とも数え、entries_<版>.csv を書く)
        python run.py --switches              (切ってある決まりを1つずつ入れた時の回数だけを出す)"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
import record as Rc
import rules as Q

VERSIONS = {"sell_as_buy": False, "sell_h4": True}


def table(judge, d):
    rows = []
    opp = {v: k for k, v in enumerate(dict.fromkeys(Q.opportunities(d)), 1)}
    group = [opp[v] for v in Q.opportunities(d)]
    for n, r in enumerate(d.itertuples(), 1):
        x = judge.record(r)
        rows.append(dict(entry_no=n, 機会=group[n - 1], **{k: getattr(r, k) for k in (
            "side", "time", "kind", "entry", "stop", "g1", "g_tf", "g_name", "fig_wave_end", "entry_retrace", "retrace_lastleg", "pattern_retrace", "flip_retrace", "rr", "stop_pips", "target_pips", "neck", "low", "retrace", "form",
            "wave_start", "wave_end", "end_i", "low_i", "one_bar", "gap_bad")},
            根拠の数=Q.axis_count(r, x), 根拠の数_50から61の帯だけ=int(x["axis_a"]) + 1 + int(x["axis_c"]),
            指標なしの5軸=Rc.five_axes(x, False), **Rc.flat(x)))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--switches", action="store_true")
    ap.add_argument("--sell-h4", action="store_true")
    ap.add_argument("--no-k28", action="store_true", help="戻りの入りに次の足の続きを求めない(前の作り)")
    a = ap.parse_args()
    if a.switches:
        judge = Q.load()
        for k in ((),) + tuple((k,) for k in Q.SWITCHES) + (("K53_線の外",),):
            got = [judge.choose(s, switches=k, k28=not a.no_k28) for s in VERSIONS.values()]
            print(k[0] if k else "今の版", " / ".join(f"場面 {len(Q.scenes(d))} 回数 {len(d)}" for d in got))
        return
    if not a.out:
        ap.error("--out が要る")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    judge = Q.load()
    for name, sell4h in VERSIONS.items():
        if a.sell_h4 and not sell4h:
            continue
        d = judge.choose(sell4h, k28=not a.no_k28)
        off = judge.choose(sell4h, indicators=False, k28=not a.no_k28)
        keys = lambda t: set(zip(t.side, t.time))
        print(f"{name}: 機会 {len(set(Q.opportunities(d)))} scenes {len(Q.scenes(d))} entries {len(d)} / 指標を全部切ると scenes {len(Q.scenes(off))} entries {len(off)}"
              f" (消える {len(keys(d) - keys(off))}, 増える {len(keys(off) - keys(d))})")
        table(judge, d).to_csv(out / f"entries_{name}.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
