"""実験。観測専用 / READY通知不可 / 売買未使用。
PREREG_n60.md の n60 を 1 回数える。入り方・降り方・費用は look48 と同じ(exits.py は変えない)。  python -B count_n60.py"""
import sys
import csv
from pathlib import Path
sys.dont_write_bytecode = True
FOLDER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER.parent.parent / "scripts"))
import conditions_gate, looked_gate                            # noqa: E402,E401
BANNER1 = conditions_gate.require(FOLDER)
with open(FOLDER / "tables" / "look_set_n.csv", encoding="utf-8") as f:
    LOOK = list(csv.DictReader(line for line in f if not line.startswith("#")))
BANNER2 = looked_gate.require(FOLDER, [r["id"] for r in LOOK])

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np                                             # noqa: E402
import pandas as pd                                            # noqa: E402
from exits import load, one_trade, EXTRA                       # noqa: E402
from signals import NOTE, PIP, TABLES                          # noqa: E402
from conditions import COLS                                    # noqa: E402

DECLARED = dict(pull_depth=0.50, bars_since_extreme=22)        # PREREG_n60 の境目


def line(label, t):
    n = len(t)
    w = int((t.pips_cost05 > 0).sum())
    rate = f"{100 * w / n:.1f}%" if n else "—"
    a, b = t.pips_cost05.sum(), t.pips_spread_only.sum()
    return (f"{label}: {n}回 {w}勝{n - w}敗 勝率{rate} / 費用込み(スプレッド+0.5) {a:+.1f}pips {a * 100:+,.0f}円"
            f" / スプレッドだけ {b:+.1f}pips {b * 100:+,.0f}円")


def main():
    assert len(LOOK) == 60 and len({r["id"] for r in LOOK}) == 60
    with open(FOLDER / "LOOKED.csv", encoding="utf-8") as f:
        grade = {r["name"].strip(): r["grade"].strip() for r in csv.DictReader(f)}
    s = pd.read_csv(TABLES / "signals_3.csv", comment="#").set_index("id")
    old = (TABLES / "look48_conditions_summary.txt").read_text(encoding="utf-8").splitlines()
    d = load()
    index = pd.Series(np.arange(len(d)), index=d.t)
    jst = lambda j: str(d.t.iat[j] + pd.Timedelta(hours=9))
    # 指標は exits.one_trade に渡す分だけ(look48 と同じ)
    from signals import indicators
    x = indicators(d)
    trades, skips = [], []
    for look in LOOK:
        r = s.loc[look["id"]]
        assert r.break_by == "close" and r.side == look["side"] and r.trigger_utc == look["trigger_utc"]
        k = int(index[pd.Timestamp(r.trigger_utc)])
        res = one_trade(d, x, k, r.side)
        base = dict(id=look["id"], picture=look["picture"], side=r.side, grade=grade[look["id"]], session=r.session)
        rec = {c: r[c] for c in COLS}
        if res["reason"] == "skipped_past_target":
            skips.append(dict(base, entry_jst=jst(res["entry_i"]), target1_pips=r.target1_pips, spread_pips=r.spread_pips))
            continue
        sg = 1 if r.side == "buy" else -1
        e, i = res["entry_i"], res["exit_i"]
        entry_mid = (d.o.iat[e] + d.ao.iat[e]) / 2
        if res["reason"] in ("weekend_gap", "data_end"):
            exit_mid = (d.c.iat[i] + d.ac.iat[i]) / 2
        elif res["reason"] in ("S12", "S10"):                      # 線で出た回は近似(look48 と同じ)
            exit_mid = res["price"] + sg * (d.ao.iat[i] - d.o.iat[i]) / 2
        else:
            exit_mid = (d.o.iat[i] + d.ao.iat[i]) / 2
        trades.append(dict(base, entry_jst=jst(e), exit_jst=jst(i), entry=res["entry"], exit=round(res["price"], 4),
                           reason=res["reason"], pips_cost05=res["pips_cost"], pips_spread_only=res["pips_no_extra"],
                           gross_mid_pips=round(sg * (exit_mid - entry_mid) / PIP, 3), bars_held=i - e,
                           stop_pips=round(r.stop_pips, 2), target1_pips=round(r.target1_pips, 2),
                           spread_pips=round(r.spread_pips, 2), **rec,
                           max_gap_min_in_trade=int(d.t.iloc[e - 1:i + 1].diff().max().total_seconds() // 60)))
    t = pd.DataFrame(trades)
    close = s[s.break_by == "close"]

    def before(label):
        hit = [v for v in old if v.startswith(label + ":")]
        assert len(hit) == 1, label
        return hit[0].split(": ", 1)[1]

    def pair(label, sub):
        return [line(label, sub), f"    look48 の同じ分け方: {before(label)}"]

    head = [f"# {NOTE}", BANNER1, BANNER2]
    out = head + ["", f"数えた組:n60(60 回中 取引 {len(t)}・見送り {len(skips)})。王道の検証ではない。60 回は少なく結論にしない。",
                  "勝ち = 費用込み(スプレッド+0.5)の pips が 0 より上。1万通貨 1pip=100円。", "", "[全部]", line("全部", t),
                  f"払った費用(入る時のスプレッド+0.5 の合計){(t.spread_pips + EXTRA).sum():.1f}pips / "
                  f"費用前の動き(中値から中値。線で出た回は近似){t.gross_mid_pips.sum():+.1f}pips",
                  "", "[出た理由]"]
    out += [line(g, t[t.reason == g]) for g in sorted(t.reason.unique())]
    out += ["", "[買い・売り]"] + [line(g, t[t.side == g]) for g in ("buy", "sell")]
    out += ["", "[AI の目]"] + [line(g, t[t.grade == g]) for g in ("yes", "weak", "no")]
    out += ["", "[先に決めた比べ方 2 つ(look48 の行は「中央値」の分け方)]"]
    for c, cut in DECLARED.items():
        med = close[c].median()
        for part, sub in (("以下", t[t[c] <= cut]), ("より上", t[t[c] > cut])):
            label = f"{c} 中央値 {med:.3f} {part}" if part == "以下" else f"{c} 中央値 {med:.3f} より上"
            out += [line(f"{c} {cut:g} {part}", sub), f"    look48 の同じ分け方: {before(label)}"]
    out += ["", "[参考(look48 と同じ境目)]"]
    for v in ("○", "×", "？"):
        out += pair(f"m5_with {v}", t[t.m5_with == v])
    for c in ("sma200_slope", "stop_vs_noise", "band_w_vs_spread"):
        med = close[c].median()
        out += pair(f"{c} 中央値 {med:.3f} 以下", t[t[c] <= med]) + pair(f"{c} 中央値 {med:.3f} より上", t[t[c] > med])
        if t[c].isna().any():
            out.append(line(f"{c} 値なし", t[t[c].isna()]))
    out += ["", f"[見送り {len(skips)} 回(A23。取引に数えない)]"]
    out += [f"{k['picture']} {k['id']} {k['side']} 目={k['grade']} {k['entry_jst']}" for k in skips]
    # 決めた境目と全部の合図のまん中がずれて組が変わる回がないか
    moved = {c: int(((t[c] > cut) != (t[c] > close[c].median())).sum()) for c, cut in DECLARED.items()}
    out += ["", "[点検] 決めた境目(0.50・22)と全部の合図のまん中で組が変わる回: " + " / ".join(f"{c} {n}回" for c, n in moved.items())]
    with open(TABLES / "count_n60.csv", "w", encoding="utf-8") as f:
        f.write("".join(f"# {h.lstrip('# ')}\n" for h in head))
        t.to_csv(f, index=False, float_format="%.4f")
    (TABLES / "count_n60_summary.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
