"""実験。観測専用 / READY通知不可 / 売買未使用。K59 の振り返り(1,723 回)を、AI 設計者が 431 枚の絵を見て書いた記録(LOOK_RV)と、入る前の記録(LOOKED)から 1 回 1 行に写す。新しい判断は足さない。"""
import sys
from pathlib import Path
V = Path(__file__).resolve().parents[1] / "v7_scenes"; sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import study_gate, conditions_gate, review_gate  # noqa: E401
study_gate.require(Path(__file__).resolve().parent); conditions_gate.require(V)
import pandas as pd
read = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
r = read(V / "REVIEW_royal1_下書き.csv"); L = read(V / "tables/LOOK_RV_BY_DESIGNER.csv"); L.columns = ["絵", "番", "id", "分け", "見えた事"]; L = L[L["絵"].str.startswith("RV_")].set_index("id")
k = r.name.str.replace("_cf", "", regex=False); lab, say = k.map(L["分け"]), k.map(L["見えた事"]); win = r["勝ち負け"] == "勝ち"; pre = r["数える前の記録(参考)"]
assert lab.notna().all() and ((lab == "勝ち") == win).all() and pre.str.match("yes|no").all()
r["should_not_enter"] = ["勝った回" if w else "はい:入る価値が無い形だった" if a == "価値が無い" else "言えない" for w, a in zip(win, lab)]
r["stop_bad"] = ["勝った回" if w else "切られた後に利確の方へ戻った:" + s if a in ("入る時が悪い", "両方") else "絵では言えない" for w, a, s in zip(win, lab, say)]
r["entry_bad"] = ["勝った回" if w else a for w, a in zip(win, lab)]
r["no_line_or_reason"] = say
r["pre_match"] = [("入る前は「入る」" if p.startswith("yes") else "入る前は「入らない」") + "。結果は" + ("勝ち" if w else "負け") + ("で合っていた" if p.startswith("yes") == w else "で合っていない") for p, w in zip(pre, win)]
for c in review_gate.COLS: r.loc[r[c].str.strip() == "", c] = "なし"
r.to_csv(V / "REVIEW_royal1.csv", index=False, encoding="utf-8"); print("書いた", len(r), "残り", len(review_gate.check(V, "royal1")))
