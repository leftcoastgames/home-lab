"""recon_lint.py — the topology leak gate for home-lab.

Produces: exit 0 when every tracked file is free of real network
topology (tailscale/LAN addresses, dunaway.io subdomains); otherwise a
report naming the file, line, and matched pattern, and exit 1.
Consumes: `git ls-files` (tracked files only — ignored files are where
real values are supposed to live) and the pattern table below.
"""
import re
import subprocess
import sys
from pathlib import Path

# (label, compiled pattern) — tailscale is 100.64.0.0/10; the rest is
# RFC1918; subdomains of the real domain aggregate the ingress map.
PATTERNS = [
    ("tailscale address (100.64.0.0/10)",
     re.compile(r"100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}")),
    ("RFC1918 address (10/8)",
     re.compile(r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")),
    ("RFC1918 address (172.16/12)",
     re.compile(r"\b172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}\b")),
    ("RFC1918 address (192.168/16)",
     re.compile(r"\b192\.168\.\d{1,3}\.\d{1,3}\b")),
    ("real subdomain (*.dunaway.io)",
     re.compile(r"\b[a-z0-9-]+\.dunaway\.io\b")),
]

# The fleet templates carry the contact address — a bare domain, never
# a subdomain. The lint does not scan itself: its pattern table IS the
# topology text by definition (the docs_map-never-lists-itself
# precedent).
ALLOWLIST = {"SECURITY.md", "CONTRIBUTING.md", "tools/recon_lint.py"}


def tracked_files() -> list:
    """List every git-tracked file in the repo."""
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True)
    return [name for name in out.stdout.decode().split("\0") if name]


def scan(files: list) -> list:
    """Return one report line per topology hit across the tracked files."""
    hits: list = []
    for name in files:
        if name in ALLOWLIST:
            continue
        try:
            text = Path(name).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            hits.append(f"{name}: unreadable ({exc})")
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for label, pattern in PATTERNS:
                if pattern.search(line):
                    hits.append(f"{name}:{number}: {label}")
    return hits


def main() -> int:
    """Run the gate; print the report; return the exit code."""
    hits = scan(tracked_files())
    if hits:
        print("recon_lint: topology leaks found")
        for hit in hits:
            print(f"  {hit}")
        return 1
    print("recon_lint: clean — no tracked topology")
    return 0


if __name__ == "__main__":
    sys.exit(main())