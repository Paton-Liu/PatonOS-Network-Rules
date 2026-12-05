#!/usr/bin/env python3
"""Fail if the public tree contains credentials, proxy URIs, or key material.

Rule CIDRs and domain names from public upstream lists are allowed.
This scanner looks for secret-shaped material, not every IP address.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "bin", "__pycache__", ".venv", "venv", "tmp", ".cache"}
SKIP_SUFFIXES = {".mrs", ".gz", ".png", ".zip"}

PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("pem", re.compile(r"-----BEGIN [A-Z ]*(?:PRIVATE KEY|CERTIFICATE)-----")),
    (
        "proxy-uri",
        re.compile(r"(?i)\b(?:vmess|vless|trojan|ss|ssr|hysteria2?|anytls|tuic)://"),
    ),
    (
        "credential-assignment",
        re.compile(
            r"(?i)\b(?:password|passwd|secret|api[_-]?key|private[_-]?key|"
            r"authorization|token|uuid)\s*[:=]\s*(?:['\"][^'\"]+['\"]|[A-Za-z0-9+/_=-]{24,})"
        ),
    ),
    (
        "uuid",
        re.compile(
            r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-5][0-9a-fA-F]{3}-"
            r"[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}\b"
        ),
    ),
    ("reality", re.compile(r"(?i)\breality-opts\b|\bpublic-key\s*:")),
]


def iter_files() -> list[Path]:
    found: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        found.append(path)
    return found


def main() -> int:
    findings: list[str] = []
    for path in iter_files():
        data = path.read_bytes()
        if b"\0" in data:
            continue
        text = data.decode("utf-8", errors="replace")
        rel = path.relative_to(ROOT).as_posix()
        for lineno, line in enumerate(text.splitlines(), 1):
            for name, pattern in PATTERNS:
                if pattern.search(line):
                    findings.append(f"{rel}:{lineno}: {name}")
    if findings:
        print("secret scan failed:", file=sys.stderr)
        for item in findings:
            print(item, file=sys.stderr)
        return 1
    print(f"secret scan ok ({len(list(iter_files()))} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
