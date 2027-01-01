"""手順CX-2a の続き: FOMC 会見に時刻を入れると K02 の「分からない」が何行減るか。元の表は変えない。勝ち負けは計算しない。
python -B step_cx2a_fomc.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("cx2an1", HERE / "code/step_bn_items.py"); N1 = importlib.util.module_from_spec(sp); sp.loader.exec_module(N1)
pd, G = N1.pd, N1.BG.G
rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False)
new = N1.news(); r = new[0]
T_ = rd("step_cx2a_fomc_times.csv")
X = rd("step_cm_trades.csv.gz")


def run(n):
    return [N1.k02_k05(x["入る時刻_utc"][:16], x["向き"], float(x["入る値段"]), n)["K02_2y"] for _, x in X.iterrows()]


before = run(new)
print("作り直し(前)と表の違い", sum(a != b for a, b in zip(before, X.K02)), "行")
r2 = r.copy(); hit = 0
for t in T_.itertuples():
    m = r2.title.astype(str).str.contains("FOMC press conference") & (r2.date_local == t.date_local) & r2.start.isna()
    utc = lambda hm: pd.Timestamp(f"{t.date_local} {hm}").tz_localize(t.tz).tz_convert("UTC").tz_localize(None)
    r2.loc[m, "start"], r2.loc[m, "stop"], r2.loc[m, "time_local"] = utc(t.time_local), utc(t.time_end_local), t.time_local; hit += int(m.sum())
after = run((r2, *new[1:]))
print("時刻を入れた会見", hit)
print(pd.crosstab(pd.Series(X.K02.values, name="表"), pd.Series(after, name="時刻を入れた後")))
print("分からない", (pd.Series(before) == "分からない").sum(), "->", (pd.Series(after) == "分からない").sum())
