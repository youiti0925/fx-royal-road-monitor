"""出どころ (CYCLE2_PLAN 1.3)。run_id は入力とコミットだけで決まる (時刻を入れない)。読む側で照合する。"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping, Sequence

SCHEMA_VERSION: str = "c2.1"
_MANIFEST = "manifest.json"


class ProvenanceError(ValueError):
    pass


@dataclass(frozen=True)
class Provenance:
    run_id: str
    git_sha: str
    schema_version: str
    profile_id: str
    split: str
    prereg_hash: str
    inputs: tuple[tuple[str, str], ...]  # (名前, sha256) の昇順


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_sha(repo_root: Path) -> str:
    def run(*args: str) -> str | None:
        try:
            p = subprocess.run(["git", *args], cwd=repo_root, capture_output=True, text=True)
        except OSError:
            return None
        return p.stdout if p.returncode == 0 else None

    head = run("rev-parse", "HEAD")
    if head is None:
        return "UNKNOWN"
    dirty = run("status", "--porcelain", "--", "src", "research_state/c2/prereg")
    # 状態が読めない時は、きれいとは言わない
    return head.strip() + ("-dirty" if dirty is None or dirty.strip() else "")


def make_provenance(profile_id: str, split: str, input_files: Sequence[Path], prereg_hash: str,
                    *, repo_root: Path, sha: str | None = None) -> Provenance:
    inputs = tuple(sorted((Path(p).name, file_sha256(p)) for p in input_files))
    sha = sha or git_sha(repo_root)
    key = json.dumps([SCHEMA_VERSION, profile_id, split, sha, prereg_hash, inputs],
                     ensure_ascii=False, separators=(",", ":"))
    run_id = hashlib.sha256(key.encode()).hexdigest()[:16]
    return Provenance(run_id, sha, SCHEMA_VERSION, profile_id, split, prereg_hash, inputs)


def stamp(payload: dict, prov: Provenance) -> dict:
    return {**payload, "_provenance": asdict(prov)}


def write_manifest(out_dir: Path, prov: Provenance, files: Sequence[str]) -> None:
    out_dir = Path(out_dir)
    data = {"_provenance": asdict(prov),
            "files": {name: file_sha256(out_dir / name) for name in files}}
    (out_dir / _MANIFEST).write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
        encoding="utf-8", newline="")


def load_run(out_dir: Path, *, profile_id: str, split: str) -> dict:
    out_dir = Path(out_dir)
    path = out_dir / _MANIFEST
    if not path.exists():
        raise ProvenanceError(f"manifest がありません: {out_dir}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    prov = manifest.get("_provenance") or {}
    if prov.get("schema_version") != SCHEMA_VERSION:
        raise ProvenanceError(f"schema_version が違います: {prov.get('schema_version')!r}")
    if prov.get("profile_id") != profile_id:
        raise ProvenanceError(f"profile_id が違います: {prov.get('profile_id')!r}")
    if prov.get("split") != split:
        raise ProvenanceError(f"split が違います: {prov.get('split')!r}")
    for name, digest in manifest["files"].items():
        p = out_dir / name
        if not p.exists():
            raise ProvenanceError(f"ファイルがありません: {name}")
        if file_sha256(p) != digest:
            raise ProvenanceError(f"ファイルが書き換わっています: {name}")
    for p in sorted(out_dir.glob("*.json")):
        if p.name == _MANIFEST:
            continue
        other = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(other, dict) and "_provenance" in other:
            if other["_provenance"].get("run_id") != prov.get("run_id"):
                raise ProvenanceError(f"run_id が違います: {p.name}")
    return manifest


def provenance_line(prov: Provenance) -> str:
    return (f"<!-- provenance run_id={prov.run_id} git_sha={prov.git_sha} "
            f"schema={prov.schema_version} profile={prov.profile_id} split={prov.split} "
            f"prereg={prov.prereg_hash[:12]} -->")


def append_jsonl_once(path: Path, record: Mapping, key_fields: Sequence[str]) -> bool:
    path = Path(path)
    want = [record.get(k) for k in key_fields]
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    for line in text.splitlines():
        if line.strip():
            old = json.loads(line)
            if [old.get(k) for k in key_fields] == want:
                return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as f:
        if text and not text.endswith("\n"):
            f.write("\n")
        f.write(json.dumps(dict(record), ensure_ascii=False, sort_keys=True) + "\n")
    return True
