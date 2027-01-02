"""登録する時の指紋の行を出す。 python freeze.py          … PREREG.md に貼る行
python freeze.py <PREREG の文書>   … 文書の指紋と今のファイルが同じかだけを見る(違えば止まる)。値段は読まない。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import arith

STUDY = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    if sys.argv[1:]:
        arith.check_fingerprints(STUDY, Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
        print("同じ")
    else:
        print("\n".join(f"- 指紋 {k} {v}" for k, v in arith.fingerprints(STUDY).items()))
