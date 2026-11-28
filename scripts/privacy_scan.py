#!/usr/bin/env python3
"""Scan git-tracked text files for confidential terms and secrets.

Usage: python scripts/privacy_scan.py [repo_root]
Terms come from <root>/.privacy-terms.local (one per line, optional).
Exact fixtures are allowed via privacy_allow.txt next to this script.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills" / "devlog" / "scripts"))
from devlog_tools import scan_text  # noqa: E402


def read_lines(path: Path) -> list:
    if not path.is_file():
        return []
    out = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def main(argv: list) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path.cwd()
    try:
        proc = subprocess.run(["git", "ls-files", "-z"], cwd=str(root), capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        sys.stderr.write("git ls-files failed: %s\n" % e)
        return 2
    try:
        terms = read_lines(root / ".privacy-terms.local")
        allow = read_lines(HERE / "privacy_allow.txt")
    except (OSError, UnicodeDecodeError) as e:
        sys.stderr.write("cannot read privacy list file: %s\n" % e)
        return 2
    cfg = {"confidentiality": {"mode": "restricted", "banned_terms": terms,
                               "default_rules": True, "allow": allow}}
    found = False
    for name in proc.stdout.decode("utf-8", "replace").split("\0"):
        if not name:
            continue
        try:
            text = (root / name).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            continue
        for h in scan_text(text, cfg):
            found = True
            match = h["match"][:4] + "…" if h["kind"] == "key" else h["match"]  # CI logs are public
            sys.stdout.buffer.write(("%s:%d: %s %s\n" % (name, h["line"], h["kind"], match)).encode("utf-8"))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
