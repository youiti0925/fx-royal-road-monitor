"""実験。観測専用 / READY通知不可 / 売買未使用。PREREG_ROYAL1 追記 41・44 の 41B(入る場面 4 つ)を 1 回だけ数える(AI 設計者)。
  照らし:王道の主の記録を同じ道具で出し直し、1 つでも違えば止まる。勝ち負けは出さない。
  数える:前の年の平均の損得(損切り幅の何個分)が一番良い形を 1 つ選び、その形だけ後の年を 1 回見る。ほかの形の後の年は計算しない。"""
import sys, json, hashlib
from pathlib import Path
V = Path(__file__).resolve().parents[1] / "v7_scenes"; sys.path.insert(0, str(V / "code")); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import study_gate, conditions_gate  # noqa: E401
study_gate.require(Path(__file__).resolve().parent); conditions_gate.require(V)
import numpy as np, pandas as pd  # noqa: E401
import step_ed_engine as E
import step_kb_build as KB
import step_kc_wave as KC

SCENES, ANS, OUT = V / "tables/step_kb_scenes.csv.gz", V / "tables/step_kb_answer.json", V / "tables/step_kb_trades.csv.gz"
SHA = "9da5d472f7c6094273ae2277c6dfe13d8f5df406c2f8408dae975fe425e1576a"  # 追記 44 で固定
B = next(getattr(E, n) for n in ("Bars", "Book", "M1") if hasattr(E, n))(KB.A.load()[0])


def walk(r, t, px, st, tp):
    s = 1 if r["向き"] == "買い" else -1; i = B.entry_index(t); assert abs(float(B.entry_px(s, "o")[i]) - px) < 6e-4, r["id"]
    k, got, why = E.exit_xA(B, s, i, st, tp)
    return ("", "", "まだ", None) if k is None else (str(B.t[k])[:16], f"{got:.3f}", why, s * (got - px) / abs(px - st))


def check():
    T = pd.read_csv(V / "tables/ROYAL1_TRADES.csv.gz", dtype=str, comment="#", keep_default_na=False); T = T[T["組"] == "主"]
    bad = sum(walk(r, r["入る時刻"], float(r["入る値段"]), float(r["損切り"]), float(r["利確"]))[:3] != (r["出た時刻"], r["出た値段"], r["理由"]) for r in T.to_dict("records"))
    print("照らし", len(T), "回 / 違い", bad); return bad


def count():
    if ANS.exists(): sys.exit("止まる: もう数えてある")
    if hashlib.sha256(SCENES.read_bytes()).hexdigest() != SHA: sys.exit("止まる: 場面の表が固定した時と違う")
    if check(): sys.exit("止まる: 王道の記録と合わない")
    X = pd.read_csv(SCENES, dtype=str, comment="#", keep_default_na=False); CUT = "2023-02-01"; res = {}; keep = []

    def run(x):
        o = pd.DataFrame([dict(zip(("出た時刻", "出た値段", "理由", "R"), walk(r, r["入る時刻_utc"], float(r["入る値段"]), float(r["損切り"]), float(r["利確"])))) for r in x.to_dict("records")], index=x.index)
        return pd.concat([x, o], axis=1)
    judge = lambda y: KC.judge_c2(pd.to_datetime(y["入る時刻_utc"]).values.astype("datetime64[m]").astype(np.int64), y.R.to_numpy(float), 4000)
    for f in ("F1", "F2", "F3", "F4"):
        y = run(X[(X["形"] == f) & (X["入る時刻_utc"] < CUT)]); n = len(y); y = y[(y["出た時刻"] != "") & (y["出た時刻"] < CUT)]
        res[f] = judge(y) | dict(またいで外した=n - len(y), 勝=int((y.R > 0).sum())); keep.append(y)
    best = max(res, key=lambda f: res[f]["平均"]); z = run(X[(X["形"] == best) & (X["入る時刻_utc"] >= CUT)]); m = int((z["出た時刻"] == "").sum()); z = z[z["出た時刻"] != ""]; keep.append(z)
    later = judge(z) | dict(勝=int((z.R > 0).sum()), まだ=m); p = later["片側の割合"]
    later["答え"] = "まだ分からない" if later["平均"] <= 0 or len(z) < 100 or p > .05 else "残る" if 5 * p <= .05 else "弱い"
    pd.concat(keep).to_csv(OUT, index=False, encoding="utf-8"); ANS.write_text(json.dumps(dict(前の年=res, 選んだ形=best, 後の年=later), ensure_ascii=False, indent=1), encoding="utf-8"); print(ANS.read_text(encoding="utf-8"))


if __name__ == "__main__": check() if sys.argv[1:] == ["照らし"] else count() if sys.argv[1:] == ["数える"] else print(__doc__)
