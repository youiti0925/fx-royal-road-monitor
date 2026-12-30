"""実験。観測専用 / READY通知不可 / 売買未使用。
PREREG.md の look48 を 1 回数える。入り方・降り方は signals.py・exits.py のまま。  python -B count_look48.py"""
import sys
import csv
from pathlib import Path
sys.dont_write_bytecode = True
FOLDER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER.parent.parent / "scripts"))
import conditions_gate, looked_gate                            # noqa: E402,E401
BANNER1 = conditions_gate.require(FOLDER)
with open(FOLDER / "tables" / "look_set.csv", encoding="utf-8") as f:
    LOOK = list(csv.DictReader(line for line in f if not line.startswith("#")))
BANNER2 = looked_gate.require(FOLDER, [r["id"] for r in LOOK])

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np                                             # noqa: E402
import pandas as pd                                            # noqa: E402
from exits import load, one_trade, EXTRA                       # noqa: E402
from signals import NOTE, PIP, TABLES, indicators              # noqa: E402


def line(label, t):
    n = len(t)
    w = int((t.pips_cost05 > 0).sum())
    rate = f"{100 * w / n:.1f}%" if n else "—"
    a, b = t.pips_cost05.sum(), t.pips_spread_only.sum()
    return (f"{label}: {n}回 {w}勝{n - w}敗 勝率{rate} / 費用込み(スプレッド+0.5) {a:+.1f}pips {a * 100:+,.0f}円"
            f" / スプレッドだけ {b:+.1f}pips {b * 100:+,.0f}円")


def main():
    assert len(LOOK) == 48 and len({r["id"] for r in LOOK}) == 48
    with open(FOLDER / "LOOKED.csv", encoding="utf-8") as f:
        grade = {r["name"].strip(): r["grade"].strip() for r in csv.DictReader(f)}
    s = pd.read_csv(TABLES / "signals.csv", comment="#").set_index("id")
    d = load()
    x = indicators(d)
    index = pd.Series(np.arange(len(d)), index=d.t)
    jst = lambda j: str(d.t.iat[j] + pd.Timedelta(hours=9))
    trades, skips = [], []
    for look in LOOK:
        r = s.loc[look["id"]]
        assert r.break_by == "close" and r.side == look["side"]
        k = int(index[pd.Timestamp(r.trigger_utc)])
        res = one_trade(d, x, k, r.side)
        base = dict(id=look["id"], picture=look["picture"], side=r.side, grade=grade[look["id"]], session=r.session)
        at_entry = dict(stop_pips=round(r.stop_pips, 2), target1_pips=round(r.target1_pips, 2), spread_pips=round(r.spread_pips, 2))
        if res["reason"] == "skipped_past_target":
            skips.append(dict(base, entry_jst=jst(res["entry_i"]), **at_entry))
            continue
        sg = 1 if r.side == "buy" else -1
        e, i = res["entry_i"], res["exit_i"]
        entry_mid = (d.o.iat[e] + d.ao.iat[e]) / 2
        # 出た時の中値:始値・終値で出た回はその時の bid と ask の真ん中。線で出た回は出た足の始値のスプレッドの半分で直した近似
        if res["reason"] in ("weekend_gap", "data_end"):
            exit_mid = (d.c.iat[i] + d.ac.iat[i]) / 2
        elif res["reason"] in ("S12", "S10"):
            exit_mid = res["price"] + sg * (d.ao.iat[i] - d.o.iat[i]) / 2
        else:
            exit_mid = (d.o.iat[i] + d.ao.iat[i]) / 2
        trades.append(dict(base, entry_jst=jst(e), exit_jst=jst(i), bars_held=i - e, reason=res["reason"], entry=res["entry"],
                           exit=round(res["price"], 4), **at_entry,
                           pips_spread_only=res["pips_no_extra"], pips_cost05=res["pips_cost"],
                           gross_mid_pips=round(sg * (exit_mid - entry_mid) / PIP, 3),
                           entry_gap_min=int(r.entry_gap_min),
                           max_gap_min_in_trade=int(d.t.iloc[e - 1:i + 1].diff().max().total_seconds() // 60)))
    t = pd.DataFrame(trades)
    head = [f"# {NOTE}", BANNER1, BANNER2]
    out = head + ["", f"数えた組:look48(48 回中 取引 {len(t)}・見送り {len(skips)})。王道の検証ではない。48 回は少なく結論にしない。",
                  "勝ち = 費用込み(スプレッド+0.5)の pips が 0 より上。1万通貨 1pip=100円。", "", "[全部]", line("全部", t), "", "[AI の目]"]
    out += [line(g, t[t.grade == g]) for g in ("yes", "weak", "no")]
    out += ["", "[買い・売り]"] + [line(g, t[t.side == g]) for g in ("buy", "sell")]
    out += ["", "[時間帯(入る足の日本時間。重なりはそのままの名前)]"] + [line(g, t[t.session == g]) for g in sorted(t.session.unique())]
    out += ["", "[出た理由]"] + [line(g, t[t.reason == g]) for g in sorted(t.reason.unique())]
    cost = (t.spread_pips + EXTRA).sum()
    out += ["", "[費用と動き]",
            f"払った費用(入る時のスプレッド+0.5 の合計){cost:.1f}pips / 費用前の動き(中値から中値。線で出た回は近似){t.gross_mid_pips.sum():+.1f}pips",
            "", f"[見送り {len(skips)} 回(A23。取引に数えない)]"]
    out += [f"{k['picture']} {k['id']} {k['side']} 目={k['grade']} {k['entry_jst']} 利確1まで {k['target1_pips']:+.1f}pips スプレッド {k['spread_pips']:.1f}pips"
            for k in skips]
    with open(TABLES / "count_look48.csv", "w", encoding="utf-8") as f:
        f.write("".join(f"# {h.lstrip('# ')}\n" for h in head))
        t.to_csv(f, index=False)
    (TABLES / "count_look48_summary.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
