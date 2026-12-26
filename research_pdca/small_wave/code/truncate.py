"""打ち切り試験: 判断の時より後の1分足を消して1から作り直し、その時までの候補の行と入りが同じかを8件で見る。
    python truncate.py        # → data/truncation_check.csv(成績は計算しない)"""
import os
import pickle
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pandas as pd

import data
import rules
import run

# (組, 入り方, その組の中で何番目か: 0〜1)。足の組7つ全部と、抜け・戻りの両方
PICK = [("S1", "抜け", 0.5), ("S6", "戻り", 0.7), ("S4", "抜け", 0.3), ("S2", "戻り", 0.4),
        ("P15", "抜け", 0.8), ("S3", "戻り", 0.2), ("P05", "抜け", 0.6), ("P05", "戻り", 0.9)]


def child(name, out):
    """(SW_CUT を付けて呼ばれる)候補の行・入り・使った1分足の最後。"""
    bars = data.load_bars()
    pairs = {}
    rows = run.candidates_of(bars, name, pairs)
    entries, _ = run.evaluate(bars, rules.Ctx(bars), name, pairs)
    Path(out).write_bytes(pickle.dumps((rows, entries, bars["M1"].t.max())))


def run_child(name, cut, folder):
    out = Path(folder) / f"{name}_{'full' if cut is None else cut.replace(' ', '_').replace(':', '')}.pkl"
    env = dict(os.environ)
    env.pop("SW_CUT", None)
    if cut:
        env["SW_CUT"] = cut
    p = subprocess.run([sys.executable, str(HERE / "truncate.py"), "child", name, str(out)], env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-3000:]
    return pickle.loads(out.read_bytes())


def upto(rows, t):
    return [repr({k: v for k, v in sorted(r.items()) if k != "_row"}) for r in rows if r["time"] <= t]


def one(job):
    k, (name, etype, where), folder, full = job
    rows, entries, _ = full[name]
    same = [r for r in entries if r["etype"] == etype]
    pick = same[int((len(same) - 1) * where)]
    t = pick["time"]
    got_rows, got_entries, last = run_child(name, t, folder)
    assert last < pd.Timestamp(t)
    a, b = upto(rows, t), upto(got_rows, t)
    c, d = upto(entries, t), upto(got_entries, t)
    return dict(k=k, ladder=name, decision_utc=t, side=pick["side"], form=pick["form"], etype=etype, last_minute_kept=str(last),
                candidate_rows=len(a), entries=len(c), rows_same=a == b, entries_same=c == d, picked_entry_present=upto([pick], t)[0] in d)


def main():
    with tempfile.TemporaryDirectory() as folder:
        names = list(dict.fromkeys(n for n, _, _ in PICK))
        with ThreadPoolExecutor(4) as ex:
            full = dict(zip(names, ex.map(lambda n: run_child(n, None, folder), names)))
            res = list(ex.map(one, [(k, p, folder, full) for k, p in enumerate(PICK)]))
    r = pd.DataFrame(res)
    r.to_csv(data.STUDY / "data/truncation_check.csv", index=False, encoding="utf-8-sig")
    print(r.to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1:2] == ["child"]:
        child(*sys.argv[2:4])
    else:
        main()
