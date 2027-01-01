"""AI 本人が絵を開いた時、その絵の中身の指紋を自動で控える(.claude/settings.json の PostToolUse: Read)。
2027-01-01、係が絵を描き替えた後も「開いていない絵:0 枚」と出ていた(王道の最近の絵で約 30 枚。FIX_HISTORY 250)。
控えた指紋と今の絵が違えば、unopened_pics.py が「開いていない」に戻す。係(subagent)が開いた分は控えない。
これは「開いた」事しか示さない。見えた事は今まで通り LOOK の表に 1 枚ずつ書く。"""
import csv, datetime, hashlib, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
TABLE = R + "docs/research/PIC_SEEN.csv"
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
def load(table=None):
    out = {}
    if os.path.exists(table or TABLE):
        for r in csv.DictReader(open(table or TABLE, encoding="utf-8")): out.setdefault(r["picture"], set()).add(r["sha"])
    return out
def record(path, table=None, when=None):
    path = os.path.abspath(path); t = table or TABLE
    if not path.startswith(R + "docs/") or not path.endswith(".png") or not os.path.exists(path): return False
    p, s = path[len(R):], sha(path)
    if s in load(t).get(p, ()): return False
    new = not os.path.exists(t)
    with open(t, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new: w.writerow(["picture", "sha", "seen_utc"])
        w.writerow([p, s, when or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")])
    return True
def hook(d, table=None):
    if d.get("tool_name") != "Read" or d.get("agent_id") or d.get("agent_type"): return False
    return record(str((d.get("tool_input") or {}).get("file_path", "")), table)
if __name__ == "__main__":
    try: hook(json.load(sys.stdin))
    except Exception as e: print(f"pic_seen: 控えられなかった {e}", file=sys.stderr)
