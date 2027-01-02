"""実験。観測専用 / READY通知不可 / 売買未使用。手順FN(1): つないだ後の段取りを順に走らせ、どこで止まったかを 1 枚の表にする。勝ち負けは読まない。
python -B step_fn_after.py          試し: 何もつながない。本番の表を書き換える段は走らせない -> tables/step_fn_after_try.csv
python -B step_fn_after.py --real   本番(全部そろった後だけ) -> tables/step_fn_after.csv
1 段は 60 秒まで(つなぐ段だけ 300 秒)。落ちても次へ進む。つないだ表が今回出来ていなければ、その表を使う段は「止まった」(古い表は使わない)。
注意: step_db_join と step_di_join は step_ck_items3 を読まない(前の表を読んで自分の出力を書き直す)。"""
import csv
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]; LIMIT = 60
NEW = TAB / "step_ck_items3.csv.gz"
GATE = ("import sys,gzip,csv;sys.path.insert(0,sys.argv[1]);import table_gate as g;"
        "h=next(csv.reader(x for x in gzip.open(sys.argv[3],'rt',encoding='utf-8') if not x.startswith('#')));"
        "g.require(sys.argv[2],sys.argv[3],[c for c in h if len(c)==3 and c[0]=='K' and c[1:].isdigit() and c!='K59']+['利確','損切り','入る値段','入る時刻_utc','数える組'])")


def run(args, limit=LIMIT):
    t = time.time()
    try:
        r = subprocess.run([sys.executable, "-B", *map(str, args)], capture_output=True, text=True, cwd=HERE, timeout=limit)
        return r.returncode, r.stdout + r.stderr, time.time() - t
    except subprocess.TimeoutExpired:
        return None, f"{limit} 秒を超えた", time.time() - t


def number(pattern, said):
    m = re.findall(pattern, said); return m[-1] if m else ""


def diff():
    """前の回(step_ck_items)との違い。主の行(数える組=主)の項目ごと。"""
    import pandas as pd
    rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False, comment="#").set_index("id")
    new, old = rd(NEW), rd(TAB / "step_ck_items.csv.gz"); ids = new.index[new["数える組"] == "主"].intersection(old.index)
    K = [c for c in new.columns if re.fullmatch(r"K\d\d", c) and c in old.columns]
    rows = [dict(項目=k, 主で変わった行=int((new.loc[ids, k] != old.loc[ids, k]).sum())) for k in K]
    pd.DataFrame(rows).to_csv(TAB / "step_fn_after_diff.csv", index=False)
    return sum(r["主で変わった行"] for r in rows)


def main(real):
    start = time.time(); rows = []
    fresh = lambda: NEW.exists() and NEW.stat().st_mtime >= start
    C = HERE / "code"
    steps = [("つなぐ" + ("" if real else "(確かめだけ)"), [C / "step_ck_join3.py", *(["--join"] if real else [])], r"問題 (\d+)", False, False),
             ("table_gate", ["-c", GATE, ROOT / "scripts", HERE, NEW], None, True, False),
             ("直した物が戻っていないか", [C / "check_fixed_defects_by_designer.py", *([] if real else ["--plan"])], r"戻っている物 (\d+)", real, False),
             ("絵で決まった答え(eg)", [C / "step_eg_check.py", NEW if real else "plan"], r"違う (\d+)", real, False),
             ("step_db_join", [C / "step_db_join.py"], None, False, True),
             ("step_di_join", [C / "step_di_join.py"], None, False, True),
             ("前の回との違い", None, None, True, False)]
    for n, (name, args, pattern, needs_new, writes) in enumerate(steps, 1):
        state, count, said, sec = "通った", "", "", 0.0
        if writes and not real:
            state = "走らせていない(試し)"
        elif needs_new and not fresh():
            state, said = "止まった", "今回つないだ表が無い"
        elif args is None:
            t = time.time()
            try: count = diff()
            except Exception as e: state, said = "止まった", repr(e)
            sec = time.time() - t
        else:
            code, said, sec = run(args, 300 if n == 1 else LIMIT)       # つなぐだけは途中で切らない(確かめだけでも 50 秒台)
            count = number(pattern, said) if pattern else ""
            if code != 0 or count not in ("", "0"): state = "止まった"
        if state == "止まった": print(f"--- {n} {name}\n" + said[-300:])
        rows.append([n, name, state, count, round(sec, 1)])
    out = TAB / ("step_fn_after.csv" if real else "step_fn_after_try.csv")
    with out.open("w", encoding="utf-8", newline="") as h:
        w = csv.writer(h); w.writerow(["順番", "名前", "通った/止まった", "件数", "秒"]); w.writerows(rows)
    for r in rows: print(*r, sep=" | ")
    stop = [r[1] for r in rows if r[2] != "通った"]
    print("全部通った" if not stop else "全部は通っていない: " + "、".join(stop))
    return 1 if stop else 0


if __name__ == "__main__":
    sys.exit(main("--real" in sys.argv))
