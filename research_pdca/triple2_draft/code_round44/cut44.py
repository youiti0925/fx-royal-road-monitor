"""打ち切り試験: 判断の時より後の1分足を消したデータから作り直し、その時までの主の表の場面が全部同じかを見る。
通貨ごとに2件(直し1で入れるようになった入り 1件、直し2の三尊 1件)、組を散らす。  python cut44.py <0..9>  /  python cut44.py sum"""
import json, os, shutil, subprocess, sys
sys.dont_write_bytecode = True
k = sys.argv[1]
import lib44 as M
assert M.CUR == "USDJPY" and not M.CUT
from lib44 import np, pd
from sel44 import load, run

if k == "sum":
    r = pd.DataFrame([json.loads((M.BASE / f"cut{i}.json").read_text()) for i in range(10)])
    r.to_csv(M.OUT / "truncation_check.csv", index=False, encoding="utf-8-sig")
    print(r.to_string(index=False))
    sys.exit()

k = int(k)
PICK = [("USDJPY", "S1", "fix1"), ("USDJPY", "P05", "hs"), ("EURJPY", "P15", "fix1"), ("EURJPY", "S6", "hs"), ("EURUSD", "S2", "fix1"),
        ("EURUSD", "S3", "hs"), ("GBPUSD", "S4", "fix1"), ("GBPUSD", "P15", "hs"), ("AUDUSD", "S3", "fix1"), ("AUDUSD", "S1", "hs")]
cur, name, kind = PICK[k]
full = run(load(cur, name, "whole"))
x = full[full.form == "HS"] if kind == "hs" else full[(full.dir_h4_hl != 1)]
if kind == "hs" and k % 4 == 3 and (x.etype == "戻り").any():
    x = x[x.etype == "戻り"]
pick = x.iloc[len(x) // 2]
until = str(pd.Timestamp(pick.time))
env = dict(os.environ, CUR=cur, CUT=until)
here = M.HERE
for args in (["prep"], [name, "whole"]):
    p = subprocess.run([sys.executable, str(here / "gen44.py"), *args], env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-3000:]
tmp = M.BASE / (cur + "_cut_" + until.replace(" ", "_").replace(":", ""))
got = run(load(cur, name, "whole", folder=tmp))
a = full[pd.to_datetime(full.time) <= until].reset_index(drop=True)
b = got[pd.to_datetime(got.time) <= until].reset_index(drop=True)
txt = lambda s: s.map(repr)
differs = [f"rows {len(a)} != {len(b)}"] if len(a) != len(b) else [c for c in a.columns if c not in b.columns or not (txt(a[c]) == txt(b[c])).all()]
last = max(pd.to_datetime(pd.read_csv(f, usecols=["DateTime"]).DateTime, format="%m/%d/%Y %H:%M:%S.%f").max()
           for f in (tmp / "data/ohlc/fxcm_m1").glob("*.csv.gz") if len(pd.read_csv(f, nrows=1)))
assert last < pd.Timestamp(until)
res = dict(k=k, currency=cur, note="" if cur == "USDJPY" else M.LABEL, pair=M.G.PAIRS[name], what={"fix1": "直し1で通る入り", "hs": "直し2の三尊"}[kind],
           decision_utc=until, side=pick.side, form=pick.form, etype=pick.etype, last_minute_kept=str(last),
           scenes_up_to_here=len(a), columns_compared=len(a.columns), same=not differs, differs="; ".join(differs[:8]))
(M.BASE / f"cut{k}.json").write_text(json.dumps(res, ensure_ascii=False))
print(res)
shutil.rmtree(tmp, ignore_errors=True)
