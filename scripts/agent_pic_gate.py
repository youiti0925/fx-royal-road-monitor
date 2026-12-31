"""係に絵を作らせる前の門(PreToolUse: Agent。所有者 M676 M677)。
そのルートに、AI 本人がまだ開いていない絵が 48 枚より多く残っている間は、新しく絵を作る係を出させない。先に開く。"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import unopened_pics
LIMIT = 48
def main():
    d = json.load(sys.stdin); prompt = str(d.get("tool_input", {}).get("prompt", ""))
    if ".png" not in prompt: return 0
    o = unopened_pics.main(); bad = []
    for key, name in (("bb_playbook", "ボリンジャー"), ("v9_maride", "別ルート")):
        n = sum(b for a, b, c in o if key in a)
        if key in prompt and n > LIMIT: bad.append(f"{name}に開いていない絵が {n} 枚ある({LIMIT} 枚以下になるまで、新しい絵を作る係を出さない)")
    if bad:
        print(" / ".join(bad) + "。先に絵を開いて LOOK の表に 1 枚ずつ書く。", file=sys.stderr); return 2
    return 0
if __name__ == "__main__": sys.exit(main())
