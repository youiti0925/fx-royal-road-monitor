"""返事を出し終える時の点検(所有者 M578「gitは常に更新して、chatgptに伝えれるように」)。

止める物は 2 つだけ:
1. push していないコミットがある。
2. 直しの履歴・不具合・結果の一覧が、引き継ぎ(docs/HANDOFF.md)より新しい。
中身が正しいかは見られない。止めるのは 1 回だけ(stop_hook_active なら通す)。
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = "docs/HANDOFF.md"
WATCHED = ("docs/research/FIX_HISTORY.md", "docs/research/DEFECTS.csv", "docs/research/RESULTS_LEDGER.md")


def git(root, *args):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=20)
    return r.stdout.strip() if r.returncode == 0 else ""


def problems(root=ROOT):
    out = []
    ahead = git(root, "rev-list", "--count", "@{u}..HEAD")
    if ahead and ahead != "0":
        out.append(f"push していないコミットが {ahead} 個ある。push する。")
    base = git(root, "log", "-1", "--format=%H", "--", HANDOFF)
    if not base:
        return out + [f"{HANDOFF} が git に無い。"]
    late = [p for p in WATCHED if git(root, "rev-list", "--count", f"{base}..HEAD", "--", p) not in ("", "0")]
    if late:
        out.append(f"{HANDOFF} が古い({'、'.join(late)} の方が新しい)。今の状態に書き直して push する。")
    return out


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        event = {}
    if event.get("stop_hook_active"):
        return 0
    bad = problems()
    if bad:
        print("引き継ぎの点検(所有者 M578): " + " ".join(bad), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
