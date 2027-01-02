#!/usr/bin/env python3
"""Study gate: outcomes may be computed only after the study passes.

CLI:     python scripts/study_gate.py <study_dir>     PASS (exit 0) / FAIL (exit 1)
         python scripts/study_gate.py --audit         outcome scripts that never call require()
         python scripts/study_gate.py --pin-core      record the hash of CORE.csv in CORE.lock
Library: ``require(study_dir)`` -- call it first in every outcome script.

A study directory needs five files:

FIDELITY.csv       columns id,status,where,note -- one row per id in CORE.csv.
                   status: implemented / not_applicable / waived / missing
                   implemented: where = "path:line" or "path:function_name"
                       (repo-relative; several separated by ";"). The file must be
                       code, inside the study directory or named in PREREG.md, and
                       the id (for example "K07") must be written in a comment in
                       that function or within 3 lines above that line. One place
                       may answer at most 3 ids.
                   waived: note holds the owner's words inside 「」. The owner's
                       message that holds those words must name the id ("K07").
                   not_applicable: the same as waived, plus a reason of 20
                       characters or more. The AI may not decide this alone.
                   Rows whose CORE.csv kind is show_owner (points the material
                   leaves open): implemented and waived also need the owner's
                   decision inside 「」, as whole owner lines, from a message that
                   names the id. Otherwise "owner has not decided this point".
ASSUMPTIONS.csv    columns item,value,basis,quote,where_used -- one row for every
                   number, threshold, definition or time limit the rules use.
                   basis: material (quote is literally, 6 characters or more, in a
                       material file named in SOURCES.md; owner_messages* files do
                       not count here)
                   owner (quote is one or more whole owner lines)
                   textbook_candidate / ai_assumption: always FAIL
                       ("undecided value") until the owner decides.
                   Every number in PREREG.md (dates, section and list numbers,
                   core ids and file names aside) must be in some row's value.
OWNER_APPROVAL.md  chart files shown, then the owner's approval::

                       - charts/sample_01.png
                       timestamp: 2026-12-23T10:00:00.000Z
                       > the owner's message, whole lines, unchanged

                   Charts are real PNG images inside the study directory. The
                   approving message names the study folder and is newer than
                   every chart and than PREREG.md. Charts, PREREG.md and
                   owner_messages.txt are committed in git: file times are not
                   trusted. The study folder name is 4 or more of a-z, 0-9, _.
PREREG.md          the rules, committed before any result file exists. Every file
                   in the study directory counts as a result unless it is code,
                   one of these five files, DESIGN.md/README.md, or under cache/
                   data/ charts/. A result older than PREREG.md or than the
                   owner's approval fails.
SOURCES.md         "- research_pdca/materials/..." for each material file read;
                   must name CORE.csv, LEDGER.md, owner_messages.txt and the
                   owner's 10-step text.

What a script can never check -- a reviewer must read these (see REVIEW below).
"""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import re
import struct
import subprocess
import sys
import time
import unicodedata
import zlib
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MATERIALS = "research_pdca/materials"
CORE_CSV = f"{MATERIALS}/CORE.csv"
CORE_LOCK = f"{MATERIALS}/CORE.lock"
MESSAGES = f"{MATERIALS}/owner_messages.txt"
REQUIRED_SOURCES = (CORE_CSV, f"{MATERIALS}/LEDGER.md", MESSAGES,
                    f"{MATERIALS}/drive/owner_10steps_テキスト.txt")
STATUSES = ("implemented", "not_applicable", "waived", "missing")
GATE_FILES = ("FIDELITY.csv", "OWNER_APPROVAL.md", "PREREG.md", "SOURCES.md",
              "ASSUMPTIONS.csv")
ASSUMPTION_COLUMNS = ("item", "value", "basis", "quote", "where_used")
UNDECIDED_BASES = ("textbook_candidate", "ai_assumption")
BASES = ("material", "owner", *UNDECIDED_BASES)
CODE_SUFFIXES = {".py", ".pine", ".js", ".ts", ".tsx", ".mq4", ".mq5", ".c", ".rs", ".go",
                 ".sql", ".sh"}
NOT_RESULT_NAMES = {*GATE_FILES, "DESIGN.md", "README.md"}
NOT_RESULT_DIRS = {"cache", "data", "charts", "__pycache__"}
NOT_RESULT_SUFFIXES = CODE_SUFFIXES | {".pyc", ".so"}
MIN_NOTE = 20
MIN_PARTIAL_QUOTE = 6
MIN_FOLDER_NAME = 4
MAX_IDS_PER_WHERE = 3
TAG_LINES_ABOVE = 3
MIN_CHART_WIDTH, MIN_CHART_HEIGHT, MIN_CHART_ROWS = 400, 300, 20
AUDIT_DIRS = ("research_pdca", "scripts")
AUDIT_SKIP = (MATERIALS, "research_pdca/gate_retro", "research_pdca/textbooks",
              "scripts/study_gate.py")
OUTCOME_WORDS = re.compile(
    r"pnl|profit|win_?rate|expectancy|pips|payoff|sharpe|drawdown|outcome|backtest"
    r"|勝率|損益|期待値", re.I)

REVIEW = """A script cannot check the following. A reviewer who did not build the study reads them:
1. Each FIDELITY.csv "where": open the code and compare it with the requirement and its quote
   in CORE.csv. A tag like "K07" in a comment proves nothing by itself.
2. Each waiver / not_applicable quote: read the owner's whole message. Did the owner really
   say this item may be left out of THIS study?
3. The approval quote: read the owner's whole message. Is it a clear OK for THESE charts?
4. The charts: do they show the lines, the entry, the stop and the target, drawn by the
   study's own code? Are they samples, not hand-picked good cases?
5. owner_messages.txt, CORE.csv and CORE.lock: read the git diff. Every added owner line must
   be in the session log; no core row may be removed or weakened.
6. PREREG.md: do the written rules match the code? Were results made anywhere else first
   (another folder, a notebook, a terminal)?
7. The outcome script: does it call require() on its own study before any outcome is computed,
   with no try/except around it and no changed gate settings?
8. ASSUMPTIONS.csv: is every number, threshold, definition and time limit of the code there
   (the script only looks at digits in PREREG.md)? Open each quote: does it really give that
   value for that item? Is a "material" quote the owner's material itself and not an AI summary
   (LEDGER.md and CORE.csv hold AI-written text)? Is an "owner" quote about this item?
Final check: show the owner the charts and the quoted approval again and ask "is this what you
approved?". Only the owner's answer closes the review."""


# ---------------------------------------------------------------- helpers

def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def _parse_time(text: str) -> float | None:
    text = text.strip().replace(" UTC", "+00:00").replace("Z", "+00:00")
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.timestamp()


def _inside(path: Path, root: Path) -> bool:
    return path.resolve().is_relative_to(root.resolve())


def _norm(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def _skipped(rel: str) -> bool:
    return any(rel == skip or rel.startswith(skip + "/") for skip in AUDIT_SKIP)


def _names(text: str, token: str) -> bool:
    """True if text holds token as a whole word (letters/digits around it do not count)."""
    return re.search(rf"(?<![a-z0-9_]){re.escape(_norm(token))}(?![a-z0-9_])",
                     _norm(text)) is not None


def owner_messages(text: str) -> list[tuple[float | None, list[str]]]:
    """Return (time, lines) of the owner's own words only.

    File headers, message separators and the AI's turns in voice transcripts
    are dropped, so that words written by the AI cannot be quoted as the owner's.
    """
    segments: list[tuple[float | None, list[str]]] = []
    current: list[str] | None = None
    header_time: float | None = None
    voice = False
    for line in text.splitlines():
        header = re.match(r"^===== .*?\| (\d{4}-\d\d-\d\dT[\d:.]+Z) \|", line)
        if header:
            header_time, voice = _parse_time(header.group(1)), False
            current = []
            segments.append((header_time, current))
            continue
        if current is None:
            continue
        if line.startswith("[Latest talk"):
            voice, current = True, []
            segments.append((header_time, current))
            continue
        turn = re.match(r"^\[(\d{4}-\d\d-\d\d \d\d:\d\d UTC)\] ([^:]+): ?(.*)$", line)
        if voice and turn:
            current = []
            if turn.group(2) == "Speaker not verified":
                current.append(turn.group(3).strip())
                segments.append((_parse_time(turn.group(1)), current))
            continue  # AI turn: its lines go to a list nobody reads
        current.append(line.strip())
    return [(t, lines) for t, lines in segments if any(lines)]


def _whole_lines(quote: list[str], lines: list[str]) -> bool:
    n = len(quote)
    return any(lines[i:i + n] == quote for i in range(len(lines) - n + 1))


def png_problem(data: bytes) -> str | None:
    """Why these bytes are not a usable chart image (None if they are)."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return "is not a PNG image"
    pos, idat, header = 8, [], None
    while pos + 12 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR" and length == 13:
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat.append(body)
        pos += 12 + length
    if not header:
        return "is not a PNG image"
    width, height, depth, colour, _, _, interlace = header
    if width < MIN_CHART_WIDTH or height < MIN_CHART_HEIGHT:
        return f"is only {width}x{height} pixels (a chart is at least " \
               f"{MIN_CHART_WIDTH}x{MIN_CHART_HEIGHT})"
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(colour)
    if channels is None or interlace:
        return "is a PNG of a kind the gate cannot read (save it without interlacing)"
    try:
        pixels = zlib.decompress(b"".join(idat))
    except zlib.error:
        return "is a broken PNG image"
    row = 1 + (width * channels * depth + 7) // 8
    if len(pixels) != row * height:
        return "is a broken PNG image"
    if len({pixels[i:i + row] for i in range(0, len(pixels), row)}) < MIN_CHART_ROWS:
        return "is a blank image (almost every row of pixels is the same)"
    return None


# ---------------------------------------------------------------- git times

class _Times:
    """Git commit time for committed, unchanged files; file time otherwise."""

    def __init__(self, where: Path):
        self.top = None
        top = self._git(where, "rev-parse", "--show-toplevel")
        if top:
            self.top = Path(top.strip()).resolve()

    @staticmethod
    def _git(cwd: Path, *args: str) -> str:
        try:
            done = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd,
                                  capture_output=True, text=True, encoding="utf-8")
        except OSError:
            return ""
        return done.stdout if done.returncode == 0 else ""

    def commit(self, file: Path) -> tuple[str, float] | None:
        """(hash, time) of the last commit, if the file is committed and unchanged."""
        if not self.top or not file.resolve().is_relative_to(self.top):
            return None
        rel = str(file.resolve().relative_to(self.top))
        if self._git(self.top, "status", "--porcelain", "--ignored", "--", rel).strip():
            return None
        out = self._git(self.top, "log", "-1", "--format=%H %ct", "--", rel).split()
        return (out[0], float(out[1])) if out else None

    def backdated(self, sha: str) -> bool:
        """True if the commit claims to be older than a commit it is built on."""
        out = self._git(self.top, "log", "-1", "--format=%ct %P", sha).split()
        if len(out) < 2:
            return False
        parents = self._git(self.top, "log", "--no-walk", "--format=%ct", *out[1:]).split()
        return any(float(t) > float(out[0]) for t in parents)

    def changed(self, file: Path) -> float:
        commit = self.commit(file)
        return commit[1] if commit else file.stat().st_mtime

    def added(self, folder: Path) -> list[tuple[str, str, float]]:
        """(path below folder, hash, time) for every file ever added, deleted ones too."""
        if not self.top or not folder.resolve().is_relative_to(self.top):
            return []
        prefix = folder.resolve().relative_to(self.top)
        out = self._git(self.top, "log", "--no-renames", "--diff-filter=A",
                        "--format=@%H %ct", "--name-only", "--", str(prefix))
        found, sha, when = [], "", 0.0
        for line in out.splitlines():
            if line.startswith("@"):
                sha, stamp = line[1:].split()
                when = float(stamp)
            elif line:
                found.append((Path(line).relative_to(prefix).as_posix(), sha, when))
        return found


def _need_commit(file: Path, label: str, times: _Times, reasons: list[str]) -> None:
    """File times can be changed by hand, so the file must be in git, unchanged."""
    if not times.top or not file.is_file():
        return
    commit = times.commit(file)
    if not commit:
        reasons.append(f"{label} is not committed in git, or was changed after the commit: "
                       "its time cannot be trusted (commit it; 'git add -f' if it is ignored)")
    elif times.backdated(commit[0]):
        reasons.append(f"{label}: its commit {commit[0][:8]} is dated before the commit it is "
                       "built on, so its time cannot be trusted")


# ---------------------------------------------------------------- core list

def _core_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _core_rows(path: Path) -> dict[str, str]:
    """id -> kind (kind is 'must' when CORE.csv has no kind column)."""
    rows = csv.DictReader(_read(path).splitlines(keepends=True))
    return {(r.get("id") or "").strip(): (r.get("kind") or "must").strip()
            for r in rows if (r.get("id") or "").strip()}


def _lock(repo: Path) -> tuple[str, list[str]]:
    path = repo / CORE_LOCK
    if not path.is_file():
        return "", []
    text = _read(path)
    digest = re.search(r"^sha256:\s*([0-9a-f]{64})\s*$", text, re.M)
    ids = re.search(r"^ids:\s*(.*)$", text, re.M)
    return (digest.group(1) if digest else ""), (ids.group(1).split() if ids else [])


def pin_core(repo=None) -> str:
    """Record the hash and ids of CORE.csv in CORE.lock. Ids may be added, never removed."""
    repo = Path(repo or REPO)
    core = _core_rows(repo / CORE_CSV)
    gone = [i for i in _lock(repo)[1] if i not in core]
    if gone:
        raise SystemExit("CORE.csv lost ids that were pinned before: " + ", ".join(gone)
                         + ". A core requirement is not removed by a script. If the owner "
                         "said to remove it, delete CORE.lock by hand and say so in the commit.")
    digest = _core_hash(repo / CORE_CSV)
    (repo / CORE_LOCK).write_text(
        "# Written by: python scripts/study_gate.py --pin-core\n"
        "# The gate refuses every study when CORE.csv does not match this hash.\n"
        f"sha256: {digest}\nids: {' '.join(core)}\n", encoding="utf-8")
    return digest


def _check_core(repo: Path, reasons: list[str]) -> dict[str, str]:
    path = repo / CORE_CSV
    core = _core_rows(path) if path.is_file() else {}
    if not core:
        reasons.append(f"{CORE_CSV} is missing or has no ids")
        return {}
    digest, _ = _lock(repo)
    if not digest:
        reasons.append(f"{CORE_LOCK} is missing: the core list is not pinned "
                       "(python scripts/study_gate.py --pin-core)")
    elif digest != _core_hash(path):
        reasons.append(f"{CORE_CSV} was changed: it does not match the hash in {CORE_LOCK}")
    return core


# ---------------------------------------------------------------- b. approval

def _check_approval(study: Path, messages: list, times: _Times, registered: float | None,
                    reasons: list[str]) -> tuple[list[str], float | None]:
    """Check OWNER_APPROVAL.md; return the proven owner quotes and the approval time."""
    path = study / "OWNER_APPROVAL.md"
    if not path.is_file():
        reasons.append("OWNER_APPROVAL.md is missing: the owner has not approved sample charts")
        return [], None
    charts: list[str] = []
    approvals: list[tuple[str, list[str]]] = []
    stamp, quote = "", []
    for line in _read(path).splitlines() + [""]:
        if line.startswith(">"):
            quote.append(line[1:].strip())
            continue
        if quote:
            approvals.append((stamp, [q for q in quote if q]))
            stamp, quote = "", []
        found = re.match(r"^\s*(?:[-*]\s*)?timestamp\s*[:：]\s*(.+?)\s*$", line, re.I)
        item = re.match(r"^\s*[-*]\s+`?([^`]+?)`?\s*$", line)
        if found:
            stamp = found.group(1)
        elif item and Path(item.group(1)).suffix:
            charts.append(item.group(1))

    chart_times, digests = [], {}
    if not charts:
        reasons.append("OWNER_APPROVAL.md lists no chart files (lines like '- charts/x.png')")
    for name in charts:
        file = study / name
        if not file.is_file() or not _inside(file, study):
            reasons.append("OWNER_APPROVAL.md: chart file does not exist inside the study "
                           f"directory: {name}")
            continue
        data = file.read_bytes()
        problem = png_problem(data)
        digest = hashlib.sha256(data).hexdigest()
        if problem:
            reasons.append(f"OWNER_APPROVAL.md: chart file {name} {problem}")
        elif digest in digests:
            reasons.append(f"OWNER_APPROVAL.md: chart file {name} is a copy of {digests[digest]}")
        else:
            digests[digest] = name
            chart_times.append(times.changed(file))
            _need_commit(file, f"chart file {name}", times, reasons)
    charts_ok = bool(charts) and len(chart_times) == len(charts)

    proven: list[str] = []
    covering: list[float] = []
    notes: list[str] = []
    if not any(q for _, q in approvals):
        reasons.append("OWNER_APPROVAL.md has no quoted owner message (lines starting with '>')")
    if not re.fullmatch(rf"[A-Za-z0-9_]{{{MIN_FOLDER_NAME},}}", study.name):
        reasons.append(f"the study folder name '{study.name}' cannot be named by the owner "
                       f"without doubt: use {MIN_FOLDER_NAME} or more of a-z, 0-9 and _")
    for stamp, quote in approvals:
        if not quote:
            continue
        shown = " / ".join(quote)
        when = _parse_time(stamp) if stamp else None
        if when is None:
            reasons.append(f"OWNER_APPROVAL.md: quote has no readable 'timestamp:' line: {shown}")
            continue
        hits = [(t, lines) for t, lines in messages if _whole_lines(quote, lines)]
        timed = [lines for t, lines in hits if t is not None and abs(t - when) < 60]
        if not hits:
            reasons.append("OWNER_APPROVAL.md: approval quote is not in the owner's messages "
                           f"(whole lines, owner's words only): {shown}")
        elif not timed:
            reasons.append(f"OWNER_APPROVAL.md: timestamp {stamp} does not match the message "
                           f"that holds the quote: {shown}")
        elif when > time.time():
            reasons.append(f"OWNER_APPROVAL.md: timestamp {stamp} is in the future: {shown}")
        else:
            proven.append("\n".join(quote))
            if not any(_names("\n".join(lines), study.name) for lines in timed):
                notes.append(f"the owner's message does not name this study folder "
                             f"'{study.name}', so it may be about something else: {shown}")
            elif charts_ok and when < max(chart_times):
                notes.append("the approving message is older than the chart files, "
                             f"so it cannot be approval of these charts: {shown}")
            elif registered is not None and when < registered:
                notes.append("the approving message is older than PREREG.md, so the charts "
                             f"were approved under other rules: {shown}")
            else:
                covering.append(when)
    if proven and not covering:
        reasons.extend(f"OWNER_APPROVAL.md: {note}" for note in notes)
    return proven, (min(covering) if covering else None)


# ---------------------------------------------------------------- a. fidelity

def _tag_span(lines: list[str], target: str) -> tuple[int, int] | None:
    """(first, last) line index where the id tag may stand, or None if target is absent."""
    if target.isdigit():
        number = int(target)
        if not (1 <= number <= len(lines)) or not lines[number - 1].strip():
            return None
        return max(0, number - 1 - TAG_LINES_ABOVE), number - 1
    func = re.escape(target.removesuffix("()"))
    pattern = rf"^(\s*)(?:(?:export|async)\s+)*(?:def|class|function)\s+{func}\b"
    for index, line in enumerate(lines):
        found = re.match(pattern, line)
        if found:
            indent, end = len(found.group(1)), index
            for later in range(index + 1, len(lines)):
                text = lines[later]
                if text.strip() and len(text) - len(text.lstrip()) <= indent \
                        and not text.lstrip().startswith(("}", ")")):
                    break
                end = later
            return max(0, index - TAG_LINES_ABOVE), end
    return None


def _check_where(key: str, where: str, study: Path, repo: Path, prereg: str,
                 used: dict[str, list[str]]) -> str | None:
    parts = [p.strip() for p in where.split(";") if p.strip()]
    if not parts:
        return "implemented needs 'where' (path:line or path:function_name)"
    for part in parts:
        name, sep, target = part.rpartition(":")
        if not sep or not name or not target:
            return f"'where' needs a line number or function name: {part}"
        file = repo / name
        if not file.is_file() or not _inside(file, repo):
            return f"'where' points at a file that does not exist in the repo: {name}"
        rel = file.resolve().relative_to(repo.resolve()).as_posix()
        if (_inside(file, repo / MATERIALS) or rel.startswith("tests/")
                or _skipped(rel) or file.suffix.lower() not in CODE_SUFFIXES):
            return f"'where' points at a file that is not the study's code: {name}"
        if not _inside(file, study) and rel not in prereg:
            return (f"'where' points at {name}, which is neither inside the study directory "
                    "nor named in PREREG.md")
        lines = _read(file).splitlines()
        span = _tag_span(lines, target)
        if span is None:
            return (f"'where' line {target} is blank or not in {name}" if target.isdigit()
                    else f"'where' function '{target}' is not defined in {name}")
        if not any(_names(text.partition("#")[2] or text.partition("//")[2], key)
                   for text in lines[span[0]:span[1] + 1]):
            return (f"the code at {part} does not name {key} in a comment "
                    f"(write '# {key}' in the function, or within {TAG_LINES_ABOVE} lines "
                    "above the line)")
        users = used.setdefault(f"{rel}:{target.removesuffix('()')}", [])
        users.append(key)
        if len(users) > MAX_IDS_PER_WHERE:
            return (f"{part} is given as the answer to more than {MAX_IDS_PER_WHERE} ids "
                    f"({', '.join(users)}): point at the exact place for each")
    return None


def _check_waiver(key: str, note: str, messages: list, whole_only: bool = False) -> str | None:
    quotes = [q.strip() for q in re.findall(r"「([^」]+)」", note) if q.strip()]
    if not quotes:
        return "needs the owner's words inside 「」 in 'note'"
    for quote in quotes:
        lines = [q.strip() for q in quote.splitlines() if q.strip()]
        holders = [m for _, m in messages
                   if _whole_lines(lines, m)
                   or (not whole_only and len(quote) >= MIN_PARTIAL_QUOTE
                       and quote in "\n".join(m))]
        if not holders:
            return f"waiver quote is not in the owner's messages: {quote}"
        if not any(_names("\n".join(m), key) for m in holders):
            return (f"the owner's message that holds the quote does not name {key}, "
                    f"so it is not shown to be about this item: {quote}")
    return None


def _check_fidelity(study: Path, repo: Path, core: dict[str, str], messages: list,
                    reasons: list[str]) -> None:
    path = study / "FIDELITY.csv"
    if not path.is_file():
        reasons.append("FIDELITY.csv is missing")
        return
    reader = csv.DictReader(_read(path).splitlines(keepends=True))
    lacking = {"id", "status", "where", "note"} - set(reader.fieldnames or [])
    if lacking:
        reasons.append(f"FIDELITY.csv lacks columns: {', '.join(sorted(lacking))}")
        return
    prereg = _read(study / "PREREG.md") if (study / "PREREG.md").is_file() else ""
    seen: set[str] = set()
    used: dict[str, list[str]] = {}
    for row in reader:
        key, status, where, note = ((row.get(c) or "").strip()
                                    for c in ("id", "status", "where", "note"))
        if key in seen:
            reasons.append(f"FIDELITY.csv: {key} appears twice")
        seen.add(key)
        problem = None
        if key not in core:
            problem = "id is not in CORE.csv"
        elif status not in STATUSES:
            problem = f"unknown status '{status}'"
        elif status == "missing":
            problem = "status is missing (not implemented)"
        elif status in ("implemented", "waived") and core[key] == "show_owner" \
                and (undecided := _check_waiver(key, note, messages, whole_only=True)):
            problem = f"owner has not decided this point: {undecided}"
        elif status == "implemented":
            problem = _check_where(key, where, study, repo, prereg, used)
        elif status == "not_applicable":
            reason = re.sub(r"「[^」]*」", "", note).strip()
            if len(reason) < MIN_NOTE:
                problem = (f"not_applicable needs a reason of at least {MIN_NOTE} characters "
                           "(besides the owner's words)")
            else:
                problem = _check_waiver(key, note, messages)
                if problem:
                    problem = (f"not_applicable on a '{core[key]}' item needs the owner's "
                               f"agreement: {problem}")
        elif status == "waived":
            problem = _check_waiver(key, note, messages)
            if problem:
                problem = f"waived: {problem}"
        if problem:
            reasons.append(f"FIDELITY.csv {key or '(blank id)'}: {problem}")
    absent = [i for i in core if i not in seen]
    if absent:
        reasons.append(f"FIDELITY.csv does not answer {len(absent)} core id(s): {', '.join(absent)}")


# ---------------------------------------------------------------- c. prereg

def _is_result(rel: str) -> bool:
    """Everything in a study directory is a result unless it is clearly something else."""
    parts = Path(rel).parts
    return not (parts[-1] in NOT_RESULT_NAMES and len(parts) == 1
                or Path(rel).suffix.lower() in NOT_RESULT_SUFFIXES
                or any(p.lower() in NOT_RESULT_DIRS or p.startswith(".") for p in parts[:-1]))


def _registered(study: Path, times: _Times, reasons: list[str]) -> float | None:
    prereg = study / "PREREG.md"
    if not prereg.is_file() or not _read(prereg).strip():
        reasons.append("PREREG.md is missing or empty: rules are not registered")
        return None
    _need_commit(prereg, "PREREG.md", times, reasons)
    return times.changed(prereg)


def _check_results(study: Path, times: _Times, registered: float, approved_at: float | None,
                   reasons: list[str]) -> None:
    commit = times.commit(study / "PREREG.md")
    bad: dict[str, str] = {}

    def judge(rel: str, when: float, sha: str = "") -> None:
        if when < registered:
            bad[rel] = "is older than PREREG.md"
        elif commit and sha == commit[0]:
            bad[rel] = "was committed together with PREREG.md, so the order cannot be shown"
        elif approved_at is not None and when < approved_at:
            bad[rel] = "is older than the owner's approval of the charts"

    for rel, sha, when in times.added(study):
        if _is_result(rel):
            judge(rel, when, sha)
    for file in study.rglob("*"):
        rel = file.relative_to(study).as_posix()
        if file.is_file() and _is_result(rel) and rel not in bad:
            judge(rel, times.changed(file))
    for rel in sorted(bad):
        reasons.append(f"result file {rel} {bad[rel]}")


# ---------------------------------------------------------------- e. assumptions

_DATES = (r"\d{4}[-/]\d{1,2}[-/]\d{1,2}(?:[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z| ?UTC)?)?"
          r"|\d{4}年\d{1,2}月(?:\d{1,2}日)?|\d{1,2}月\d{1,2}日")
_SECTIONS = (r"(?m)^[ \t]*(?:#+[ \t]*|[-*][ \t]+)?\d+(?:\.\d+)*[.)](?=\s)"
             r"|§\s*\d+(?:\.\d+)*|\b[Ss]ection\s+\d+(?:\.\d+)*|第\s*\d+\s*[章節項]")
_EXT = r"\.(?:py|pine|js|ts|md|csv|txt|png|json|parquet|sh|sql|mq4|mq5)(?::\d+)?"
_FILES = rf"`[^`\s]*{_EXT}`|[A-Za-z0-9_./\-]*[A-Za-z0-9_]{_EXT}(?![A-Za-z0-9])"
_NUMBER = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"


def _numbers(text: str) -> dict[Decimal, str]:
    """value -> as written, for every number in text (full-width digits count too)."""
    found: dict[Decimal, str] = {}
    for token in re.findall(_NUMBER, unicodedata.normalize("NFKC", text)):
        found.setdefault(Decimal(token.replace(",", "")), token)
    return found


def _prereg_numbers(text: str, core_ids) -> dict[Decimal, str]:
    text = unicodedata.normalize("NFKC", text)
    for pattern in (_FILES, _DATES, _SECTIONS):
        text = re.sub(pattern, " ", text)
    for key in core_ids:
        text = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(key)}(?![A-Za-z0-9_])", " ", text)
    return _numbers(text)


def _material_texts(study: Path, repo: Path) -> list[str]:
    """Text of the material files named in SOURCES.md, without the message logs
    (they hold the AI's words too; the owner's words are quoted with basis owner)."""
    path = study / "SOURCES.md"
    if not path.is_file():
        return []
    return [unicodedata.normalize("NFC", _read(file))
            for _, file in _named_material(path, repo)
            if file.is_file() and not file.name.startswith("owner_messages")]


def _check_assumptions(study: Path, repo: Path, core: dict[str, str], messages: list,
                       reasons: list[str]) -> None:
    path = study / "ASSUMPTIONS.csv"
    if not path.is_file():
        reasons.append("ASSUMPTIONS.csv is missing: the values the rules use are not listed")
        return
    reader = csv.DictReader(_read(path).splitlines(keepends=True))
    lacking = set(ASSUMPTION_COLUMNS) - set(reader.fieldnames or [])
    if lacking:
        reasons.append(f"ASSUMPTIONS.csv lacks columns: {', '.join(sorted(lacking))}")
        return
    materials = _material_texts(study, repo)
    listed: set[Decimal] = set()
    for number, row in enumerate(reader, start=1):
        item, value, basis, quote, where_used = ((row.get(c) or "").strip()
                                                 for c in ASSUMPTION_COLUMNS)
        listed.update(_numbers(value))
        name = item or f"(row {number})"
        blank = [c for c, v in (("item", item), ("value", value), ("where_used", where_used))
                 if not v]
        if blank:
            reasons.append(f"ASSUMPTIONS.csv {name}: empty {', '.join(blank)}")
        if quote.startswith("「") and quote.endswith("」"):
            quote = quote[1:-1].strip()
        if basis in UNDECIDED_BASES:
            reasons.append(f"undecided value: {name}")
        elif basis not in BASES:
            reasons.append(f"ASSUMPTIONS.csv {name}: unknown basis '{basis}'")
        elif basis == "material":
            text = unicodedata.normalize("NFC", quote)
            if len(text) < MIN_PARTIAL_QUOTE or not any(text in m for m in materials):
                reasons.append(f"ASSUMPTIONS.csv {name}: quote is not in a material file named "
                               f"in SOURCES.md ({MIN_PARTIAL_QUOTE} characters or more): {quote}")
        else:
            lines = [q.strip() for q in quote.splitlines() if q.strip()]
            if not lines or not any(_whole_lines(lines, m) for _, m in messages):
                reasons.append(f"ASSUMPTIONS.csv {name}: quote is not a whole owner line in the "
                               f"messages file: {quote}")
    prereg = study / "PREREG.md"
    if prereg.is_file():
        found = _prereg_numbers(_read(prereg), core)
        unlisted = [found[n] for n in sorted(found) if n not in listed]
        if unlisted:
            reasons.append("PREREG.md numbers with no row in ASSUMPTIONS.csv: "
                           + ", ".join(unlisted))


# ---------------------------------------------------------------- d. sources

def _named_material(path: Path, repo: Path) -> list[tuple[str, Path]]:
    """(name, file) for every material file that SOURCES.md lists."""
    found = []
    for line in _read(path).splitlines():
        item = re.match(r"^\s*[-*]\s+(?:`([^`]+)`|(\S+))", line)
        if not item:
            continue
        name = item.group(1) or item.group(2)
        file = repo / name
        if (file.resolve().is_relative_to((repo / MATERIALS).resolve())
                or file.resolve() == (repo / "docs/doctrine_v7.md").resolve()):
            found.append((name, file))
    return found


def _check_sources(study: Path, repo: Path, reasons: list[str]) -> None:
    path = study / "SOURCES.md"
    if not path.is_file():
        reasons.append("SOURCES.md is missing: the material files read are not named")
        return
    named: set[str] = set()
    for name, file in _named_material(path, repo):
        if file.is_file():
            named.add(file.resolve().relative_to(repo.resolve()).as_posix())
        else:
            reasons.append(f"SOURCES.md names a material file that does not exist: {name}")
    if not named:
        reasons.append(f"SOURCES.md names no existing material file ('- {MATERIALS}/...')")
    for needed in REQUIRED_SOURCES:
        if named and unicodedata.normalize("NFC", needed) not in {
                unicodedata.normalize("NFC", n) for n in named}:
            reasons.append(f"SOURCES.md does not name {needed}")


# ---------------------------------------------------------------- audit

def _calls_require(source: str) -> bool:
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if name == "require" and "study_gate" in source:
                return True
    return False


def audit(repo=None) -> list[str]:
    """Python files that look like outcome code and never call study_gate.require()."""
    repo = Path(repo or REPO)
    found = []
    for top in AUDIT_DIRS:
        for file in sorted((repo / top).rglob("*.py")):
            rel = file.relative_to(repo).as_posix()
            if _skipped(rel):
                continue
            source = file.read_text(encoding="utf-8", errors="replace")
            if OUTCOME_WORDS.search(source) and not _calls_require(source):
                found.append(rel)
    return found


# ---------------------------------------------------------------- entry points

def check(study_dir, messages=None, repo=None) -> list[str]:
    """Return every reason the study fails; an empty list means PASS."""
    repo = Path(repo or REPO).resolve()
    study = Path(study_dir).resolve()
    if not study.is_dir():
        return [f"study directory does not exist: {study}"]
    reasons: list[str] = []
    source = Path(messages) if messages else repo / MESSAGES
    owner = []
    if source.is_file():
        owner = owner_messages(_read(source))
    if not owner:
        reasons.append(f"owner messages file is missing or has no messages: {source}")
    times = _Times(study)
    if not times.top:
        reasons.append("the study directory is not inside a git repository: "
                       "the order of rules, charts and results cannot be shown")
    _need_commit(source, f"owner messages file {source.name}", times, reasons)
    core = _check_core(repo, reasons)
    registered = _registered(study, times, reasons)
    _, approved_at = _check_approval(study, owner, times, registered, reasons)
    if core:
        _check_fidelity(study, repo, core, owner, reasons)
    if registered is not None:
        _check_results(study, times, registered, approved_at, reasons)
    _check_sources(study, repo, reasons)
    _check_assumptions(study, repo, core, owner, reasons)
    return reasons


def _caller_script() -> Path | None:
    main = sys.modules.get("__main__")
    name = getattr(main, "__file__", None)
    return Path(name).resolve() if name else None


def require(study_dir) -> None:
    """Call first in outcome scripts: raises SystemExit unless the study passes.

    It always reads the repo's own CORE.csv and owner_messages.txt. The script that is
    running must be inside the study directory or be named in the study's PREREG.md, so
    that one study's pass cannot be used for another study's outcomes.
    """
    study = Path(study_dir).resolve()
    reasons = check(study)
    script = _caller_script()
    prereg = study / "PREREG.md"
    if script is None:
        reasons.append("require() was not called from a script file")
    elif not _inside(script, study):
        rel = script.relative_to(REPO.resolve()).as_posix() if _inside(script, REPO) else ""
        if not rel or not prereg.is_file() or rel not in _read(prereg):
            reasons.append(f"the running script {script.name} is neither inside the study "
                           "directory nor named in its PREREG.md")
    if reasons:
        raise SystemExit("study gate FAIL: no outcome may be computed\n"
                         + "\n".join(f"- {r}" for r in reasons))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, epilog=REVIEW,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("study_dir", nargs="?")
    parser.add_argument("--audit", action="store_true",
                        help="list outcome scripts that never call require()")
    parser.add_argument("--pin-core", action="store_true",
                        help=f"record the hash of {CORE_CSV} in {CORE_LOCK}")
    args = parser.parse_args(argv)
    if args.pin_core:
        print(f"{CORE_LOCK}: sha256 {pin_core()}")
        return 0
    if args.audit:
        found = audit()
        print(f"{len(found)} outcome script(s) never call study_gate.require():")
        for rel in found:
            print(f"- {rel}")
        return 1 if found else 0
    if not args.study_dir:
        parser.error("study_dir is needed")
    reasons = check(args.study_dir)
    print("FAIL" if reasons else "PASS")
    for reason in reasons:
        print(f"- {reason}")
    if not reasons:
        print("\nPASS only means the papers are in order.\n" + REVIEW)
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main())
