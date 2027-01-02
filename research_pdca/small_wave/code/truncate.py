"""打ち切り試験: 判断の時より後の1分足を消して1から作り直し、その時までの候補の行・入り・記録の列が同じかを、足の組ごとに1件ずつ(7件)で見る。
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

# (組, 利確の版, 入り方, その組の中で何番目か: 0〜1)。足の組7つ全部、利確の線2つと抜け・戻りの両方
PICK = [("S1", "far", "抜け", 0.5), ("S6", "far", "戻り", 0.7), ("S4", "near", "抜け", 0.3), ("S2", "near", "戻り", 0.4),
        ("P15", "far", "抜け", 0.8), ("S3", "near", "戻り", 0.2), ("P05", "far", "抜け", 0.6)]


def child(name, out):
    """(SW_CUT を付けて呼ばれる)候補の行・入り・記録の表・使った1分足の最後。"""
    bars = data.load_bars()
    pairs = {}
    rows = run.candidates_of(bars, name, pairs)
    ctx, spread = rules.Ctx(bars), data.spread_table()
    got, _ = run.evaluate(bars, ctx, name, pairs)
    entries = [r for k in run.TARGETS for r in got[k]]
    table = [r for k in run.TARGETS for r in run.record(bars, ctx, name, got[k], pairs, spread).to_dict("records")]
    Path(out).write_bytes(pickle.dumps((rows, entries, table, bars["M1"].t.max())))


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
    same = lambda v: float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v          # 1 と 1.0 は同じ(表に空の行があるかで型が変わる)
    return [repr({k: same(v) for k, v in sorted(r.items()) if k != "_row"}) for r in rows if r["time"] <= t]


def one(job):
    k, (name, target, etype, where), folder, full = job
    rows, entries, table, _ = full[name]
    same = [r for r in entries if (r["target"], r["etype"]) == (target, etype)]
    pick = same[int((len(same) - 1) * where)]
    t = pick["time"]
    got_rows, got_entries, got_table, last = run_child(name, t, folder)
    assert last < pd.Timestamp(t)
    a, b = upto(rows, t), upto(got_rows, t)
    c, d = upto(entries, t), upto(got_entries, t)
    e, f = upto(table, t), upto(got_table, t)
    return dict(k=k, ladder=name, decision_utc=t, side=pick["side"], form=pick["form"], target=target, etype=etype, last_minute_kept=str(last),
                candidate_rows=len(a), entries=len(c), rows_same=a == b, entries_same=c == d, record_same=e == f, picked_entry_present=upto([pick], t)[0] in d, rule_id=run.rule_id())


def main():
    with tempfile.TemporaryDirectory() as folder:
        names = list(dict.fromkeys(n for n, *_ in PICK))
        with ThreadPoolExecutor(3) as ex:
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
