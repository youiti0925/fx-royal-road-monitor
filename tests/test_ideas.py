"""良くなるかもしれない案の一覧(M774)。空の欄・知らない状態・結果の無い「数えた」を止める。"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ideas", ROOT / "scripts/ideas.py")
I = importlib.util.module_from_spec(spec); spec.loader.exec_module(I)
GOOD = dict(id="I001", route="王道", kind="損切り", title="a", plain="b", source="c", state="まだ", where="d", result="無し", next="e")


def test_real_list_is_complete():
    R = I.rows(); assert R and I.problems(R) == []


def test_bad_rows_are_caught():
    assert I.problems([GOOD]) == []
    assert I.problems([GOOD | {"next": ""}])
    assert I.problems([GOOD | {"state": "たぶん"}])
    assert I.problems([GOOD | {"state": "数えた"}])
    assert I.problems([GOOD | {"state": "やめた", "result": "なし"}])
    assert I.problems([GOOD, GOOD])
