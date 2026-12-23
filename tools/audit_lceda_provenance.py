#!/usr/bin/env python3
"""Minimal static provenance gate for EasyEDA Pro design files (.eprj3/.esch2/.epcb2).

Checks (read-only; never modifies design files):
1. Added lines in git diff do not directly write/mutate .eprj3/.esch2/.epcb2 from
   scripts (only tools/audit_eprj3_hygiene.py is allowlisted for EOF newline fixes).
2. Copper-affecting .epcb2 edits in the diff are accompanied by POURED updates
   (catches blind edits that skipped lceda-pro copper-pour rebuild).
3. Commits touching .eprj3/.esch2/.epcb2 carry LCEDA-Method and LCEDA-Version trailers.

Honest boundary: plain-text logs lack vendor signatures; this gate catches accidental
edits, un-rebuilt pours, and missing audit trails, not intentional format forgery.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

DESIGN_EXTS = (".eprj3", ".esch2", ".epcb2")
SCRIPT_ALLOWLIST = {"tools/audit_eprj3_hygiene.py"}
COPPER_TYPES = {"VIA", "LINE", "ARC", "PAD", "REGION", "COMPONENT", "FILL"}

WRITE_PATTERNS = [
    re.compile(r"\.write_(?:text|bytes)\s*\("),
    re.compile(r"open\s*\([^)]*['\"][wa+]['\"]"),
    re.compile(r"sed\s+-i\b"),
    re.compile(r"(?:>>?|tee\s+)[^\n]*\.(?:eprj3|esch2|epcb2)\b"),
]
DESIGN_REF_RE = re.compile(r"\.(?:eprj3|esch2|epcb2)\b")
METHOD_RE = re.compile(r"^LCEDA-Method:\s*(cli|gui)\s*$", re.MULTILINE | re.IGNORECASE)
VERSION_RE = re.compile(r"^LCEDA-Version:\s*\d+\.\d+(?:\.\d+)?\b", re.MULTILINE | re.IGNORECASE)
EPCB_TYPE_RE = re.compile(r'"type"\s*:\s*"([A-Z_]+)"|\["([A-Z_]+)"')


def run_git(repo: Path, args: list[str]) -> str:
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed (rc={res.returncode}): {res.stderr.strip()}")
    return res.stdout


def check_no_direct_writes(diff_text: str) -> list[str]:
    findings: list[str] = []
    cur_file = ""
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            cur_file = line[6:].strip()
            continue
        if not line.startswith("+") or line.startswith("+++"):
            continue
        if cur_file in SCRIPT_ALLOWLIST or cur_file.endswith(DESIGN_EXTS) or cur_file.endswith(".md"):
            continue
        body = line[1:]
        if DESIGN_REF_RE.search(body) and any(p.search(body) for p in WRITE_PATTERNS):
            findings.append(f"direct write pattern in {cur_file}: {body.strip()[:120]}")
    return findings


def check_pour_rebuild(diff_text: str) -> list[str]:
    findings: list[str] = []
    copper_touched: dict[str, set[str]] = {}
    poured_touched: set[str] = set()
    cur_file = ""

    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            cur_file = line[6:].strip()
            continue
        if not cur_file.endswith(".epcb2"):
            continue
        if not (line.startswith("+") or line.startswith("-")) or line.startswith(("+++", "---")):
            continue
        body = line[1:]
        m = EPCB_TYPE_RE.search(body)
        if not m:
            continue
        rec_type = m.group(1) or m.group(2)
        if rec_type == "POURED":
            poured_touched.add(cur_file)
        elif rec_type in COPPER_TYPES:
            copper_touched.setdefault(cur_file, set()).add(rec_type)

    for pcb, types in sorted(copper_touched.items()):
        if pcb not in poured_touched:
            findings.append(
                f"{pcb}: copper-affecting records changed ({', '.join(sorted(types))}) "
                "without any POURED update; rebuild copper regions via lceda-pro."
            )
    return findings


def check_commit_trailers(repo: Path, rev_range: str) -> list[str]:
    findings: list[str] = []
    log = run_git(repo, ["log", "--format=%H", rev_range]).strip()
    if not log:
        return findings
    for sha in log.splitlines():
        rows = run_git(repo, ["diff-tree", "--no-commit-id", "--name-status", "-r", "-M", sha]).splitlines()
        touched: list[str] = []
        for row in rows:
            parts = row.split("\t")
            if len(parts) < 2:
                continue
            status = parts[0]
            if status == "R100":
                continue
            path = parts[2] if len(parts) >= 3 else parts[1]
            if path.endswith(DESIGN_EXTS):
                touched.append(path)
        if not touched:
            continue
        msg = run_git(repo, ["show", "-s", "--format=%B", sha])
        short = sha[:7]
        if not METHOD_RE.search(msg):
            findings.append(f"commit {short} touches {touched[0]} without 'LCEDA-Method: cli|gui' trailer")
        if not VERSION_RE.search(msg):
            findings.append(f"commit {short} touches {touched[0]} without 'LCEDA-Version: <x.y.z>' trailer")
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Static lceda-pro provenance gate for .eprj3/.esch2/.epcb2")
    ap.add_argument("--repo", type=Path, default=Path("."), help="Git repository/worktree root")
    ap.add_argument("--range", dest="rev_range", default="HEAD~1..HEAD", help="Git revision range to check")
    args = ap.parse_args()

    repo = args.repo.resolve()
    try:
        diff_text = run_git(repo, ["diff", "--unified=0", args.rev_range])
        findings = []
        findings.extend(check_no_direct_writes(diff_text))
        findings.extend(check_pour_rebuild(diff_text))
        findings.extend(check_commit_trailers(repo, args.rev_range))
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if findings:
        print(f"Result: FAIL ({len(findings)} findings)")
        for item in findings:
            print(f"- {item}")
        return 1

    print(f"Result: PASS (range={args.rev_range}, 0 findings)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
