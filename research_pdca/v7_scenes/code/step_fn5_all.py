"""実験。観測専用 / READY通知不可 / 売買未使用。手順FN5: つないだ後の点検を 1 本の命令で順に走らせる。どれか 1 つ落ちたら、そこで止まる。勝ち負けは読まない。
python -B step_fn5_all.py             今の古い表で読むだけの点検(本番の表は書き換えない。つながない)
python -B step_fn5_all.py --all       同上。落ちても最後まで走らせて全部見る
python -B step_fn5_all.py --real      本番(全部そろった後だけ): つなぐ -> 点検 -> db_join・di_join -> FL との照らし
python -B step_fn5_all.py --selftest  作り物の段で、最後まで行く事と、どの 1 段が落ちてもそこで止まる事を確かめる
記録: tables/step_fn5_try.csv(本番は step_fn5.csv)。落ちた段の出力は画面の末尾に出る。"""
import csv
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import step_fn_after as A  # noqa: E402  (run・number・GATE・diff を使う)

C, TAB, HERE, NEW = A.HERE / "code", A.TAB, A.HERE, A.NEW


def steps(real):
    """(名前, 引数, 件数を拾う形 or None, 今回つないだ表が要る, 本番だけ, 秒)。件数は 0 でないと落ちる。"""
    return [("つなぐ" + ("" if real else "(確かめだけ)"), [C / "step_ck_join3.py", *(["--join"] if real else [])], r"問題 (\d+)", False, False, 300),
            ("直した物が戻っていないか", [C / "check_fixed_defects_by_designer.py", *([] if real else ["--plan"])], r"戻っている物 (\d+)", real, False, A.LIMIT),
            ("table_gate", ["-c", A.GATE, A.ROOT / "scripts", HERE, NEW], None, True, False, A.LIMIT),
            ("絵で決まった答え(eg)", [C / "step_eg_check.py", NEW if real else "plan"], r"違う (\d+)", real, False, A.LIMIT),
            ("step_db_join", [C / "step_db_join.py"], None, False, True, A.LIMIT),
            ("step_di_join", [C / "step_di_join.py"], None, False, True, A.LIMIT),
            ("FL を作る", [C / "step_fl_join2.py"], None, False, True, 180),
            ("FL との照らし", [C / "step_fl_join2.py", "--compare"], "FL", True, False, A.LIMIT),
            ("前の回との違い", None, None, True, False, A.LIMIT)]


def bad_count(pattern, said):
    """-> (件数の文字, 落ちたか)。件数の行が出なければ落ちたと見る。"""
    if pattern is None: return "", False
    if pattern == "FL":                                     # FL は終わりの印を出さないので、画面の文で見る
        if "相手" not in said or "まだ無い" in said: return "", True
        n = sum(" 違い " in x for x in said.splitlines()) + ("相手に無い項目 []" not in said)
        return str(n), n != 0
    n = A.number(pattern, said); return n, n != "0"


def go(S, real, keep, runner=A.run, fresh=None):
    start = time.time(); fresh = fresh or (lambda: NEW.exists() and NEW.stat().st_mtime >= start); rows = []; stopped = False
    for k, (name, args, pattern, needs_new, writes, limit) in enumerate(S, 1):
        state, count, said, sec = "通った", "", "", 0.0
        if stopped and not keep: state = "走らせていない(前で止まった)"
        elif writes and not real: state = "走らせていない(本番だけ)"
        elif needs_new and not fresh(): state, said = "落ちた", "今回つないだ表が無い"
        elif args is None:
            try: count = A.diff()
            except Exception as e: state, said = "落ちた", repr(e)
        else:
            code, said, sec = runner(args, limit); count, bad = bad_count(pattern, said)
            if code != 0 or bad: state = "落ちた"
        if state == "落ちた": stopped = True; print(f"--- {k} {name}\n" + said[-600:])
        rows.append([k, name, state, count, round(sec, 1)])
    return rows


def selftest():
    S = [x for x in steps(True) if x[1] is not None]
    good = {r"問題 (\d+)": "問題 0", r"戻っている物 (\d+)": "戻っている物 0", r"違う (\d+)": "違う 0", "FL": "行 自分 1 相手 1\n相手に無い項目 []", None: ""}
    worse = {r"問題 (\d+)": "問題 3", r"戻っている物 (\d+)": "戻っている物 3", r"違う (\d+)": "違う 3", "FL": "行 自分 1 相手 1\n相手に無い項目 []\nK01 違い 3"}

    def fake(bad=None, how=""):
        def run(args, limit):
            i = next(n for n, x in enumerate(S) if x[1] == args)
            if i != bad: return 0, good[S[i][2]], 0.0
            return {"code": lambda: (1, good[S[i][2]], 0.0), "time": lambda: (None, "秒を超えた", 0.0), "count": lambda: (0, worse[S[i][2]], 0.0)}[how]()
        return run

    out = go(S, True, False, fake(), lambda: True); assert all(r[2] == "通った" for r in out), out
    n = 0
    for i, x in enumerate(S):
        for how in ("code", "time", "count"):
            if how == "count" and x[2] is None: continue
            r = go(S, True, False, fake(i, how), lambda: True); n += 1
            assert [q[2] == "通った" for q in r] == [j < i for j in range(len(S))] and r[i][2] == "落ちた", (x[0], how, r)
    r = go(S, True, False, fake(), lambda: False); assert r[next(i for i, x in enumerate(S) if x[3])][2] == "落ちた"
    print(f"selftest OK: {len(S)} 段が最後まで通る。落とし方 {n} 通りは全部その段で止まる")


def main(a):
    if "--selftest" in a: selftest(); return 0
    real = "--real" in a
    rows = go(steps(real), real, "--all" in a and not real)
    with (TAB / ("step_fn5.csv" if real else "step_fn5_try.csv")).open("w", encoding="utf-8", newline="") as h:
        w = csv.writer(h); w.writerow(["順番", "名前", "通った/落ちた", "件数", "秒"]); w.writerows(rows)
    for r in rows: print(*r, sep=" | ")
    stop = [r[1] for r in rows if r[2] == "落ちた"]
    print("落ちた段: " + "、".join(stop) if stop else "走らせた段は全部通った")
    return 1 if stop else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
