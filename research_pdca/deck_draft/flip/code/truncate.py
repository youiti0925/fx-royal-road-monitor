"""打ち切り試験: 選んだ6件について、判断の時より後の1分足を捨てて作り直し、同じ入りが出るかを見る。
判断の時までの全部の入りの行が、同じかどうかも比べる。"""
import csv
from pathlib import Path

import data
import find as F
from run import LADDERS, write

OUT = Path(__file__).resolve().parents[1] / "tables"
KEYS = ("decision_time", "side", "price", "stop", "target", "rr", "line", "pullback_low_time", "higher_pullback_low_time")


def main():
    with open(OUT / "chart_choice.csv", encoding="utf-8-sig") as f:
        chosen = list(csv.DictReader(f))
    full = data.build("USDJPY", ["M5", "M15", "H1", "H4"])
    Ls = {n: F.Ladder(full, *v) for n, v in LADDERS.items()}
    out = []
    for c in chosen:
        t, n, when = c["type"], c["ladder"], c["decision_time"]
        a = [tuple(str(r[k]) for k in KEYS) for r in Ls[n].run(t, F.P)[0] if r["decision_time"] <= when]
        cut = data.build("USDJPY", list(LADDERS[n]), cut=when)
        assert str(cut["M1"].t.max()) < when
        b = [tuple(str(r[k]) for k in KEYS) for r in F.Ladder(cut, *LADDERS[n]).run(t, F.P)[0]]
        same_entry = any(x[0] == when and x[1] == c["side"] for x in b)
        out.append(dict(chart=c["chart"], decision_time=when, last_m1_used=str(cut["M1"].t.max()),
                        entry_reappears=same_entry, rows_full_up_to_cut=len(a), rows_cut=len(b), identical=a == b))
        print(out[-1], flush=True)
    write(OUT / "truncation.csv", out)


if __name__ == "__main__":
    main()
