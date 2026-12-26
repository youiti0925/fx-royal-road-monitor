"""打ち切り試験: 判断の時より後の1分足を消して作り直し、その時までの行(印も)と直した後の場面が同じかを6件で見る。
python cut46.py <0..5>  /  python cut46.py sum。一時ファイルは scratchpad/r46。"""
import json, os, runpy, shutil, subprocess, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/r46")


def own_lib44():
    """lib44 の一時フォルダだけを round46 用にして読む(元のファイルは変えない)。"""
    f = ROOT / "code_round44/lib44.py"
    src = f.read_text(encoding="utf-8").replace("scratchpad/r44", "scratchpad/r46")
    m = types.ModuleType("lib44")
    m.__file__ = str(f)
    sys.path.insert(0, str(f.parent))
    sys.modules["lib44"] = m
    exec(compile(src, str(f), "exec"), m.__dict__)
    assert m.BASE == SCR
    return m


if sys.argv[1] in ("gen", "marks"):                       # 打ち切ったデータで gen44 を動かす(CUT は環境変数)
    M = own_lib44()
    mode, args = sys.argv[1], sys.argv[2:]
    if mode == "gen":
        sys.argv = ["gen44.py", *args]
        runpy.run_path(str(ROOT / "code_round44/gen44.py"), run_name="__main__")
    else:
        import lib46 as X
        P, bars = M.L.Z.load()
        X.raw_marked(bars, args[0], folder=M.SCR).to_pickle(M.SCR / "marked.pkl")
    sys.exit()

from lib46 import *

# (組, 選び方): 早い時期の細かい組と、B の印がある行より後の入りを混ぜる
PICK = [("S1", "break"), ("S6", "ret"), ("S2", "after_b"), ("P15", "card"), ("S3", "early"), ("P05", "early")]
if sys.argv[1] == "sum":
    r = pd.DataFrame([json.loads((SCR / f"cut{i}.json").read_text()) for i in range(6)])
    r.to_csv(OUT / "truncation_check.csv", index=False, encoding="utf-8-sig")
    print(r.to_string(index=False))
    sys.exit()

k = int(sys.argv[1])
name, kind = PICK[k]
P, bars = L.Z.load()
full = raw_marked(bars, name)
fix = lambda d: S.run(apply_fix(d, B="drop", col="b_close"))
y = fix(full)
if kind == "break":
    pick = y[y.etype == "抜け"].iloc[len(y) // 4]
elif kind == "ret":
    pick = y[y.etype == "戻り"].iloc[2]
elif kind == "after_b":
    first = full[full.b_close].time.min()
    pick = y[(pd.to_datetime(y.time) > pd.Timestamp(first) + pd.Timedelta(days=200)) & (y.form == "HS")].iloc[0]
elif kind == "card":                                       # 20枚の15番(A の形。直しは切なので残る)
    pick = y[y.time == "2022-03-28 23:00:00"].iloc[0]
else:
    pick = y[(y.time < "2022-05-01") & (y.etype == ("戻り" if name == "P05" else "抜け"))].iloc[-1]
until = str(pd.Timestamp(pick.time))
env = dict(os.environ, CUT=until, CUR="USDJPY")
for args in (["gen", "prep"], ["gen", name, "whole"], ["marks", name]):
    p = subprocess.run([sys.executable, str(HERE / "cut46.py"), *args], env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-3000:]
tmp = SCR / ("USDJPY_cut_" + until.replace(" ", "_").replace(":", ""))
got = pd.read_pickle(tmp / "marked.pkl")


def same(a, b):
    a = a[pd.to_datetime(a.time) <= until].reset_index(drop=True)
    b = b[pd.to_datetime(b.time) <= until].reset_index(drop=True)
    if len(a) != len(b):
        return len(a), [f"rows {len(a)} != {len(b)}"]
    return len(a), [c for c in a.columns if c not in b.columns or not (a[c].map(repr) == b[c].map(repr)).all()]


n_rows, d_rows = same(full, got)
n_sc, d_sc = same(y, fix(got))
last = max(pd.to_datetime(pd.read_csv(f, usecols=["DateTime"]).DateTime, format="%m/%d/%Y %H:%M:%S.%f").max()
           for f in (tmp / "data/ohlc/fxcm_m1").glob("*.csv.gz") if len(pd.read_csv(f, nrows=1)))
assert last < pd.Timestamp(until)
res = dict(k=k, pair=NAME[name], decision_utc=until, side=pick.side, form=pick.form, etype=pick.etype, last_minute_kept=str(last),
           candidate_rows=n_rows, scenes_after_fix=n_sc, rows_same=not d_rows, scenes_same=not d_sc, differs="; ".join((d_rows + d_sc)[:8]))
(SCR / f"cut{k}.json").write_text(json.dumps(res, ensure_ascii=False))
print(res)
shutil.rmtree(tmp, ignore_errors=True)
