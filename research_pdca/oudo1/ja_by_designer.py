"""実験。観測専用 / READY通知不可 / 売買未使用。PREREG_ROYAL1 追記 38A・40:入る前の値動きから確率で選ぶ(AI 設計者)。
計算は v7_scenes/code/step_ja_learn.py のまま。ここで変えるのは 1 つだけ:K27 の答えが人の目と違うと分かっている 2 場面(X4982・X4988。所有者 M783)を「分からない」にする。
置き場所が oudo1 の中なのは、登録に名前が無い道具を門が止めるため(hint24・bb8 と同じ)。
python3 -B research_pdca/oudo1/ja_by_designer.py 学ぶ / 答え合わせ(どちらも 1 回だけ)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v7_scenes/code"))
import step_ja_learn as L  # noqa: E402
old = L.pd.get_dummies
def unknown(df, **k):
    df = df.copy(); assert "K27" in df and {"X4982", "X4988"} <= set(df.index)
    df.loc[["X4982", "X4988"], "K27"] = "分からない"; return old(df, **k)
L.pd.get_dummies = unknown
L.INPUTS.append(Path(__file__).resolve())
if sys.argv[1:] not in (["学ぶ"], ["答え合わせ"]): sys.exit("学ぶ か 答え合わせ")
L.stage(sys.argv[1], None)
