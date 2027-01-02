"""実験。観測専用 / READY通知不可 / 売買未使用。
PREREG_tp5.md を 1 回数える。同じ 108 の合図を (0) exits.py (a) tp5 逃げ 1 分足 (b) tp5 逃げ 5 分足 で並べる。  python -B count_tp5.py"""
import sys
import csv
from pathlib import Path
sys.dont_write_bytecode = True
FOLDER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER.parent.parent / "scripts"))
import conditions_gate, looked_gate                            # noqa: E402,E401
BANNER1 = conditions_gate.require(FOLDER)
LOOK, BANNERS = [], []
for group, file in (("look48", "look_set.csv"), ("n60", "look_set_n.csv")):
    with open(FOLDER / "tables" / file, encoding="utf-8") as f:
        rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
    BANNERS.append(looked_gate.require(FOLDER, [r["id"] for r in rows]))
    LOOK += [dict(r, group=group) for r in rows]

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np                                             # noqa: E402
import pandas as pd                                            # noqa: E402
from exits import load, one_trade                              # noqa: E402
from exits_tp5 import m5_bands, one_trade5                     # noqa: E402
from signals import NOTE, PIP, TABLES, indicators              # noqa: E402

WAYS = {"0": "(0) 資料どおり(exits.py)", "a": "(a) 利確5分足・逃げ1分足", "b": "(b) 利確5分足・逃げ5分足"}
OUT_CSV, OUT_TXT = TABLES / "count_tp5.csv", TABLES / "count_tp5_summary.txt"


def line(label, t):
    n = len(t)
    w = int((t.pips_cost05 > 0).sum())
    rate = f"{100 * w / n:.1f}%" if n else "—"
    a, b, g = t.pips_cost05.sum(), t.pips_spread_only.sum(), t.gross_mid_pips.sum()
    return (f"{label}: {n}回 {w}勝{n - w}敗 勝率{rate} / 費用込み(スプレッド+0.5) {a:+.1f}pips {a * 100:+,.0f}円"
            f" / スプレッドだけ {b:+.1f}pips / 費用を抜く前 {g:+.1f}pips")


def main():
    assert not OUT_CSV.exists() and not OUT_TXT.exists(), "数え直さない"
    assert len(LOOK) == 108 and len({r["id"] for r in LOOK}) == 108
    with open(FOLDER / "LOOKED.csv", encoding="utf-8") as f:
        grade = {r["name"].strip(): r["grade"].strip() for r in csv.DictReader(f)}
    s = pd.read_csv(TABLES / "signals_3.csv", comment="#").set_index("id")
    d = load()
    x = indicators(d)
    m5 = m5_bands(d)
    index = pd.Series(np.arange(len(d)), index=d.t)
    jst = lambda j: str(d.t.iat[j] + pd.Timedelta(hours=9))
    rows = []
    for look in LOOK:
        r = s.loc[look["id"]]
        assert r.break_by == "close" and r.side == look["side"] and r.trigger_utc == look["trigger_utc"]
        k = int(index[pd.Timestamp(r.trigger_utc)])
        for way in WAYS:
            res = one_trade(d, x, k, r.side) if way == "0" else one_trade5(d, x, m5, k, r.side, {"a": "m1", "b": "m5"}[way])
            sg = 1 if r.side == "buy" else -1
            e, i = res["entry_i"], res["exit_i"]
            row = dict(way=way, group=look["group"], id=look["id"], picture=look["picture"], side=r.side, grade=grade[look["id"]],
                       entry_jst=jst(e), reason=res["reason"], entry=res["entry"], stop_pips=round(r.stop_pips, 2),
                       spread_pips=round(r.spread_pips, 2), spread_ge_stop="○" if r.spread_pips >= r.stop_pips - 1e-6 else "×")
            if res["reason"] != "skipped_past_target":
                entry_mid = (d.o.iat[e] + d.ao.iat[e]) / 2
                if res["reason"] in ("weekend_gap", "data_end"):
                    exit_mid = (d.c.iat[i] + d.ac.iat[i]) / 2
                elif res["reason"] in ("S12", "S10", "TP5"):          # 線で出た回は近似(前の回と同じ)
                    exit_mid = res["price"] + sg * (d.ao.iat[i] - d.o.iat[i]) / 2
                else:
                    exit_mid = (d.o.iat[i] + d.ao.iat[i]) / 2
                row.update(exit_jst=jst(i), bars_held=i - e, exit=round(res["price"], 4), pips_cost05=res["pips_cost"],
                           pips_spread_only=res["pips_no_extra"], gross_mid_pips=round(sg * (exit_mid - entry_mid) / PIP, 3))
            rows.append(row)
    a = pd.DataFrame(rows)
    traded = a[a.reason != "skipped_past_target"]

    # (0) が前の数と 1 回ずつ同じか。違えば何も書かずに止める
    old = pd.concat([pd.read_csv(TABLES / f"count_{g}.csv", comment="#") for g in ("look48", "n60")]).set_index("id")
    new = traded[traded.way == "0"].set_index("id")
    assert set(new.index) == set(old.index), f"取引した回が違う {set(new.index) ^ set(old.index)}"
    old = old.loc[new.index]
    bad = new.index[(new.reason != old.reason) | (new.exit_jst != old.exit_jst) |
                    ((new.pips_cost05 - old.pips_cost05).abs() > 1e-3) |
                    ((new.pips_spread_only - old.pips_spread_only).abs() > 1e-3) |
                    ((new.gross_mid_pips - old.gross_mid_pips).abs() > 2e-3)]
    assert len(bad) == 0, f"(0) が前の数と違う: {list(bad)}"

    tp5_skip = set(a[(a.way == "a") & (a.reason == "skipped_past_target")].id)
    head = [f"# {NOTE}", BANNER1] + BANNERS
    out = head + ["", "数えた組:look48 の 48 回 + n60 の 60 回 = 同じ 108 の合図を 3 つの出方で。王道の検証ではない。資料どおりは (0) だけ。",
                  "(a)(b) は所有者 M512 の案の実験。仮定 A29〜A32 は所有者未決。回数が少なく結論にしない。",
                  "勝ち = 費用込み(スプレッド+0.5)の pips が 0 より上。1万通貨 1pip=100円。",
                  f"(0) は前の数(count_look48.csv・count_n60.csv)の {len(new)} 回と 1 回ずつ一致。"]
    for way, label in WAYS.items():
        t = traded[traded.way == way]
        w = int((t.pips_cost05 > 0).sum())
        out += ["", f"==== {label} ====", line("全部", t), f"見送り {108 - len(t)}回 / 勝率70%まで {70 - 100 * w / len(t):.1f}ポイント",
                f"持った時間のまん中 {t.bars_held.median():g}本(1分足)"]
        out += ["[出た理由]"] + [line(g, t[t.reason == g]) for g in sorted(t.reason.unique())]
        out += ["[AI の目]"] + [line(g, t[t.grade == g]) for g in ("yes", "weak", "no")]
        out += ["[買い・売り]"] + [line(g, t[t.side == g]) for g in ("buy", "sell")]
        out += ["[組]"] + [line(g, t[t.group == g]) for g in ("look48", "n60")]
    out += ["", f"==== tp5 で入らない回({len(tp5_skip)}回)を 3 つとも外した組 ===="]
    out += [line(label, traded[(traded.way == way) & ~traded.id.isin(tp5_skip)]) for way, label in WAYS.items()]
    wide = set(a[a.spread_ge_stop == "○"].id)
    out += ["", f"==== スプレッドが損切り幅以上の回({len(wide)}回)を除いた数(記録だけ) ===="]
    out += [line(label, traded[(traded.way == way) & ~traded.id.isin(wide)]) for way, label in WAYS.items()]
    out += ["", "==== 同じ回で (0) からどう変わったか(勝ち/負けは費用込み) ===="]
    base = traded[traded.way == "0"].set_index("id")
    for way in ("a", "b"):
        t = traded[traded.way == way].set_index("id")
        both = base.index.intersection(t.index)
        p, q = base.pips_cost05.loc[both], t.pips_cost05.loc[both]
        out += [f"{WAYS[way]}: 両方入った {len(both)}回 / 勝ち→勝ち {int(((p > 0) & (q > 0)).sum())} / 勝ち→負け {int(((p > 0) & (q <= 0)).sum())}"
                f" / 負け→勝ち {int(((p <= 0) & (q > 0)).sum())} / 負け→負け {int(((p <= 0) & (q <= 0)).sum())}"
                f" / pips が増えた {int((q - p > 1e-6).sum())}・減った {int((p - q > 1e-6).sum())}・同じ {int(((q - p).abs() <= 1e-6).sum())}"
                f" / 両方入った回の合計 (0) {p.sum():+.1f} → {q.sum():+.1f}pips",
                f"    (0) だけ入った {list(base.index.difference(t.index))} / {way} だけ入った "
                + str([(n, round(float(t.pips_cost05[n]), 1)) for n in t.index.difference(base.index)])]
    with open(OUT_CSV, "w", encoding="utf-8") as f:
        f.write("".join(f"# {h.lstrip('# ')}\n" for h in head))
        a.to_csv(f, index=False, float_format="%.4f")
    OUT_TXT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
