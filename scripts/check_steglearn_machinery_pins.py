#!/usr/bin/env python3
"""Check the StegLearn worker's machinery pins against the files they name.

The worker (steglearn/worker/steglearn-worker.js) carries MACHINERY_HASHES: a
SHA-256 for each machinery file it names, and it writes those values into the
chain entries it appends. A pin that no longer equals the file's hash puts a
wrong hash on the chain, and nothing else in the repository notices.

This check reads the pins from the worker's source and recomputes each hash
from steglearn/machinery/ in the same tree. It also reads the lists of file
names the worker passes when it appends an entry, and refuses when one of
those names has no pin. It is read-only. Any difference is refused in
six-field form and the exit status is 1.

Limit: a file-name list the worker builds at run time is not visible here;
only lists written as literals are read.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

WORKER = "steglearn/worker/steglearn-worker.js"
MACHINERY = "steglearn/machinery"
OWNING_GOAL = "FAILURE-SERIES-LESSON-BUILDS-001"
BLOCK = re.compile(r"const\s+MACHINERY_HASHES\s*=\s*\{(.*?)\}\s*;", re.S)
ENTRY = re.compile(r'"([^"\\]+)"\s*:\s*"([^"\\]*)"')
_ENTRY = r'"[^"\\]+"\s*:\s*"[^"\\]*"'
# The whole body: entries separated by exactly one comma, one optional trailing comma, nothing else.
MAP_BODY = re.compile(r"\s*(?:%s(?:\s*,\s*%s)*\s*,?)?\s*\Z" % (_ENTRY, _ENTRY))
# An array literal of quoted machinery file names: how the worker asks for pins when it appends an entry.
REQUEST = re.compile(r'\[\s*"[A-Za-z0-9_.-]+\.(?:py|sh)"(?:\s*,\s*"[A-Za-z0-9_.-]+\.(?:py|sh)")*\s*,?\s*\]')
REQUEST_NAME = re.compile(r'"([^"]+)"')
HEX64 = re.compile(r"^[0-9a-f]{64}$")
SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]+$")


def six(code: str, predicate: str, repair: str) -> dict:
    return {
        "failure_code": code,
        "failed_predicate": predicate,
        "required_evidence_or_repair": repair,
        "retry_entrypoint": "python3 scripts/check_steglearn_machinery_pins.py",
        "owning_goal": OWNING_GOAL,
        "next_attempt": "after the repair, in the same change",
    }


def read_pins(worker_text: str) -> tuple[dict, list]:
    """The pins as written in the worker, and any refusal about their form."""
    blocks = BLOCK.findall(worker_text)
    if len(blocks) != 1:
        return {}, [six("MACHINERY_PIN_MAP_NOT_FOUND",
                        f"exactly one `const MACHINERY_HASHES = {{...}};` in {WORKER} (found {len(blocks)})",
                        "restore the single MACHINERY_HASHES declaration in the worker")]
    body = blocks[0]
    pairs = ENTRY.findall(body)
    refusals = []
    if not MAP_BODY.match(body):
        refusals.append(six("MACHINERY_PIN_MAP_UNREADABLE",
                            "MACHINERY_HASHES is quoted name and quoted value entries, one comma between "
                            "entries, at most one trailing comma, and nothing else",
                            "write each pin as \"name\": \"sha256\" and separate entries with one comma"))
    pins: dict = {}
    for name, value in pairs:
        if name in pins:
            refusals.append(six("MACHINERY_PIN_DUPLICATE", f"{name} is pinned once", f"keep one pin for {name}"))
        pins[name] = value
    if not pins and not refusals:
        refusals.append(six("MACHINERY_PIN_MAP_EMPTY", "MACHINERY_HASHES names at least one file",
                            "restore the pins"))
    return pins, refusals


def requested_names(worker_text: str) -> list:
    """Every machinery file name the worker asks a pin for, read from its file-name lists."""
    names = set()
    for literal in REQUEST.findall(worker_text):
        names.update(REQUEST_NAME.findall(literal))
    return sorted(names)


def check(root: Path) -> dict:
    worker = root / WORKER
    if not worker.is_file():
        return {"decision": "FAIL_CLOSED", "pins": {}, "refusals": [
            six("MACHINERY_WORKER_NOT_FOUND", f"{WORKER} exists", "restore the worker source")]}
    worker_text = worker.read_text(encoding="utf-8")
    pins, refusals = read_pins(worker_text)
    for name in requested_names(worker_text):
        if name not in pins:
            refusals.append(six("MACHINERY_PIN_REQUIRED_MISSING",
                                f"{name}, which the worker writes into chain entries, has a pin in MACHINERY_HASHES",
                                f"restore the pin for {name}; without it the worker writes an entry with no "
                                "hash for that file"))
    rows = {}
    for name, pinned in sorted(pins.items()):
        row = {"pinned": pinned}
        if not SAFE_NAME.match(name):
            refusals.append(six("MACHINERY_PIN_NAME_UNSAFE", f"{name!r} is a plain file name",
                                "pin machinery files by their bare names"))
            rows[name] = row
            continue
        if not HEX64.match(pinned):
            refusals.append(six("MACHINERY_PIN_MALFORMED",
                                f"the pin for {name} is 64 lowercase hexadecimal characters",
                                f"set the pin for {name} to the SHA-256 of {MACHINERY}/{name}"))
        path = root / MACHINERY / name
        if not path.is_file():
            refusals.append(six("MACHINERY_PINNED_FILE_MISSING", f"{MACHINERY}/{name} exists",
                                f"restore {MACHINERY}/{name} or remove its pin"))
            rows[name] = row
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        row["actual"] = actual
        if actual != pinned:
            refusals.append(six("MACHINERY_PIN_STALE",
                                f"MACHINERY_HASHES[{name!r}] == sha256({MACHINERY}/{name})",
                                f"set the pin for {name} to {actual} in the change that edits the file"))
        rows[name] = row
    return {"decision": "ALLOW" if not refusals else "FAIL_CLOSED", "pins": rows, "refusals": refusals}


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="repository root (default: the current directory)")
    args = parser.parse_args(argv)
    result = check(Path(args.root))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["decision"] == "ALLOW" else 1


if __name__ == "__main__":
    sys.exit(main())
