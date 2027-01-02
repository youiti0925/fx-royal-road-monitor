"""Save the answers of the scorer task unchanged; audit the six reader transcripts. No outcome is opened."""
import hashlib, json, re
from pathlib import Path
T = Path("/root/.claude/projects/-home-user-fx-royal-road-monitor/8401b8f8-005c-52b5-9357-561b678c89b7/subagents/workflows/wf_451433c5-548")
OUT = Path(__file__).resolve().parent
first = json.loads(open(T / "agent-a69edaedad01f4109.jsonl").readline())["message"]["content"]
first = first if isinstance(first, str) else "".join(x.get("text", "") for x in first)
rows = re.findall(r"^\s*(c\d{3}\.png,\d+,\d+,\d+,\d+,\d+)\s*$", first, re.M)
f = OUT / "answers.csv"
assert not f.exists()
f.write_text("file,a,b,c,d,e\n" + "".join(r + "\n" for r in rows))
h = hashlib.sha256(f.read_bytes()).hexdigest()
(OUT / "answers.sha256").write_text(h + "  answers.csv\n")
want = [f"c{i:03d}.png" for i in range(480)]
names = [r.split(",")[0] for r in rows]
print("rows", len(rows), "sha256", h, "missing", sorted(set(want) - set(names)), "repeated", len(names) - len(set(names)))
audit, sessions, got = {}, {}, {}
for p in sorted(T.glob("agent-*.jsonl")):
    ls = [json.loads(x) for x in open(p)]
    s = json.dumps(ls[0])
    if "strict blind chart reader" not in s:
        continue
    reads, other, so, errs, imgs = [], [], [], 0, 0
    for d in ls:
        c = d.get("message", {}).get("content")
        if not isinstance(c, list):
            continue
        for x in c:
            if x.get("type") == "tool_use":
                if x["name"] == "Read": reads.append(x["input"]["file_path"])
                elif x["name"] == "StructuredOutput": so = x["input"]["answers"]
                else: other.append(x["name"])
            if x.get("type") == "tool_result":
                errs += bool(x.get("is_error"))
                imgs += isinstance(x.get("content"), list) and any(y.get("type") == "image" for y in x["content"])
    pics = [Path(r).name for r in reads if r.endswith(".png")]
    for a in so:
        got.setdefault(a["file"], []).append(",".join([a["file"]] + [str(a[k]) for k in "abcde"]))
        sessions[a["file"]] = p.stem
    audit[p.stem] = dict(first=min(pics), last=max(pics), images_opened=len(pics), distinct=len(set(pics)),
                         image_results=imgs, errors=errs, other_tools=other,
                         other_files=[r for r in reads if not r.endswith(".png")],
                         dirs=sorted({str(Path(r).parent) for r in reads}), answers=len(so),
                         answered_equals_opened=sorted(a["file"] for a in so) == sorted(pics))
audit["mismatch_vs_task_answers"] = [r for r in rows if got.get(r.split(",")[0]) != [r]]
(OUT / "audit.json").write_text(json.dumps(audit, indent=1))
(OUT / "sessions.json").write_text(json.dumps(sessions))
print(json.dumps(audit, indent=1))
