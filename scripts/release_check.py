"""Privacy and publication hygiene check for the public Mirrorborn repository.

Fails closed if any private paths, personal fixtures, credentials, or disallowed
artifacts are present in tracked or untracked non-ignored files.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ALLOWED_TOP = {
    ".gitignore",
    "GLOSSARY.md",
    "LICENSE",
    "README.md",
    "README.zh-CN.md",
    "assets",
    "docs",
    "skills",
    "spec",
    "examples",
    "scripts",
}

FORBIDDEN_PARTS = {".local", ".venv", "__pycache__", ".pytest_cache", "runs", "private"}
FORBIDDEN_SUFFIXES = {".sqlite", ".db", ".key", ".pem", ".p8", ".pyc", ".zip", ".tar", ".gz"}

FORBIDDEN_PATTERNS = [
    ("local_mac_path", re.compile(r"/Users/[A-Za-z0-9_.-]+/")),
    ("local_win_path", re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9_.-]+\\")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{24,}\b")),
    ("api_key", re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b")),
    ("hardcoded_src_path", re.compile(r"[A-Za-z]:\\src\\[A-Za-z0-9_.-]+\\", re.IGNORECASE)),
]


def list_repo_files() -> list[Path]:
    res = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    )
    return [Path(p) for p in sorted(set(res.stdout.decode("utf-8").split("\0"))) if p]


def main() -> None:
    failures: list[dict] = []
    files = list_repo_files()

    for rel in files:
        if rel.parts[0] not in ALLOWED_TOP:
            failures.append({"file": str(rel), "reason": "not in allowed top-level set"})
            continue
        if FORBIDDEN_PARTS.intersection(rel.parts) or rel.suffix.lower() in FORBIDDEN_SUFFIXES:
            failures.append({"file": str(rel), "reason": "forbidden private or binary artifact"})
            continue
        path = ROOT / rel
        if not path.is_file():
            continue
        if rel.parts[0] == "assets" and rel.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg", ".gif"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            failures.append({"file": str(rel), "reason": "non-UTF-8 binary file"})
            continue
        if rel == Path("scripts/release_check.py"):
            continue
        for name, pat in FORBIDDEN_PATTERNS:
            if pat.search(text):
                failures.append({"file": str(rel), "reason": f"matched forbidden pattern: {name}"})
                break

    report = {"files_checked": len(files), "failures": failures}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
