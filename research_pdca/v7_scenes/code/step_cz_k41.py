"""実験。観測専用 / READY通知不可 / 売買未使用。手順CZ の K41(入る時刻の足の名前で、同じ向きだけ ○)。勝ち負けは計算しない。
元は CK の途中の保存 tables/step_ck_partial_cv*.csv.gz(線の行だけ。三角と CY の増えた行はまだ無い)。
python -B step_cz_k41.py -> tables/step_cz_k41_entry.csv.gz(K41_any=名前の向きを見ない CK の答え、K41_entry=直した後)"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("czk41", HERE / "code/step_cz_cols.py"); Z = importlib.util.module_from_spec(sp); sp.loader.exec_module(Z)
import pandas as pd  # noqa: E402

rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False)
t = rd("step_ck_partial_cv.csv.gz"); w = rd("step_ck_partial_cv_why.csv.gz"); w = w[w["item"] == "K41"]
reasons = {(i, "K41"): (a, n) for i, a, n in zip(w.id, w.answer, w.numbers)}
cm = rd("step_cm_trades.csv.gz").set_index("id")
R = pd.DataFrame(dict(id=t.id, 向き=cm["向き"].reindex(t.id).values, 入る時刻_utc=t.入る時刻_utc, K41=t.K41)); assert R["向き"].notna().all()
names = Z.entry_names(R, reasons); assert len(names) == len(R)
I = Z._load("czk41_i", HERE.parent / "v7_items/code/items.py")
side = [Z.side_of(names[i], 1 if s == "買い" else -1, I.NAME_SIDE) for i, s in zip(R.id, R["向き"])]
X = pd.DataFrame(dict(id=R.id, 数える組=cm["数える組"].reindex(R.id).values, K41_scene=cm.K41.reindex(R.id).values, K41_any=R.K41, K41_name=[names[i] for i in R.id], K41_side=side,
                      K41_entry=[Z.judge(k, s) for k, s in zip(R.K41, side)]))
X.to_csv(HERE / "tables/step_cz_k41_entry.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
for nm, z in (("全部", X), ("主", X[X.数える組 == "主"])):
    print(nm, len(z), "向きを見ない", z.K41_any.value_counts().to_dict(), "直した後", z.K41_entry.value_counts().to_dict(), "○→×", int((z.K41_any != z.K41_entry).sum()),
          "場面の時刻の答えと違う", int((z.K41_scene != z.K41_entry).sum()), "○なのに名前なし", int(((z.K41_any == "○") & (z.K41_side == "名前なし")).sum()))
# 確かめ: ○ の行に逆向きだけの名前が残っていない / 逆向きだけの行は全部 ×
assert not ((X.K41_entry == "○") & (X.K41_side.isin(["逆だけ"]))).any()
print("向きの内訳(主の向きを見ない○)", X[(X.数える組 == "主") & (X.K41_any == "○")].K41_side.value_counts().to_dict())
