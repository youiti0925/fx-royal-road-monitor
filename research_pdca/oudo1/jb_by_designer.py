"""実験。観測専用 / READY通知不可 / 売買未使用。PREREG_ROYAL1 追記 38B・40:入った後の値動きから確率で降りる形と、I325・I328(AI 設計者)。
計算は v7_scenes/code/step_jb_exit.py のまま。置き場所が oudo1 の中なのは、登録に名前が無い道具を門が止めるため。
python3 -B research_pdca/oudo1/jb_by_designer.py 学ぶ / 答え合わせ(答え合わせは 1 回だけ)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v7_scenes/code"))
import step_jb_exit as E  # noqa: E402
if sys.argv[1:] == ["学ぶ"]: E.main_learn()
elif sys.argv[1:] == ["答え合わせ"]: E.main_answer()
else: sys.exit("学ぶ か 答え合わせ")
