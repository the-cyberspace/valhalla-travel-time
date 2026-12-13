#!/usr/bin/env python3
"""Fail when the repository contains private data.

Checks every tracked text file for:
- private (RFC 1918) and loopback IPv4 addresses,
- local Home Assistant paths (/config/, /local/, /media/),
- a list of personal place names, domain names and home coordinates of the
  maintainer. These are stored only as truncated SHA-256 hashes, so this
  script does not itself publish them. Words are compared in lower case;
  numbers are compared truncated to two decimals.

Usage: python3 scripts/privacy_check.py
"""

from __future__ import annotations

import hashlib
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SELF = pathlib.Path(__file__).resolve()

BLOCKED = {
    "3e6372e106f49352",
    "2305faad6be26191",
    "9b7936194a6fcdb2",
    "2ccaeabe3ab7aa1d",
    "01c60aeea4014f3a",
    "95d5c35439f580bc",
    "0635c04a6c6ea1d3",
    "d68ef54c6cbda9c5",
    "5f92544940e1a98b",
    "c6fc04aa257e2d10",
}
PRIVATE_IP = re.compile(
    r"\b(?:10|127|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?:\.\d{1,3})?\b"
)
LOCAL_PATHS = ("/config/", "/local/", "/media/")


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def files() -> list[pathlib.Path]:
    try:
        out = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.split()
        paths = [ROOT / p for p in out]
    except (OSError, subprocess.CalledProcessError):
        paths = [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    return [p for p in paths if p.suffix != ".png" and p.resolve() != SELF]


def main() -> int:
    problems: list[str] = []
    for path in files():
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        rel = path.relative_to(ROOT)
        for no, line in enumerate(text.splitlines(), 1):
            if PRIVATE_IP.search(line):
                problems.append(f"{rel}:{no}: private IP address")
            for bad in LOCAL_PATHS:
                if bad in line:
                    problems.append(f"{rel}:{no}: local path {bad}")
            for word in re.findall(r"[a-z]+", line.lower()):
                if digest(word) in BLOCKED:
                    problems.append(f"{rel}:{no}: personal name or domain")
            for num in re.findall(r"-?\d+\.\d{2,}", line):
                if digest(num[: num.index(".") + 3]) in BLOCKED:
                    problems.append(f"{rel}:{no}: personal coordinates")
    if problems:
        print("privacy check failed:\n  " + "\n  ".join(problems))
        return 1
    print("privacy check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
