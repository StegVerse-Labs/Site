#!/usr/bin/env python3
"""Check the StegLearn worker's machinery pins against the files they name.

The worker (steglearn/worker/steglearn-worker.js) carries MACHINERY_HASHES: a
SHA-256 for each machinery file it names, and it writes those values into the
chain entries it appends. A pin that no longer equals the file's hash puts a
wrong hash on the chain, and nothing else in the repository notices.

This check reads the pins from the worker's source and recomputes each hash
from steglearn/machinery/ in the same tree. It also reads the file-name list at every
call to appendChainEntry and appendChainEntryX, and refuses when a name has
no pin. A call whose list is not a literal array of plain strings is refused
as unreadable: a list this check cannot see is never passed over. It is
read-only. Any difference is refused in six-field form and the exit status
is 1.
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
APPEND_CALLS = ("appendChainEntry", "appendChainEntryX")
REGEX_MAY_FOLLOW = set("(,=:[!&|?{};+-*%<>~^")
REGEX_WORDS = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else", "do"}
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


class Unlexable(Exception):
    """The worker's source could not be read as JavaScript tokens."""


def tokens(text: str) -> list:
    """The worker's source as (kind, value, offset) tokens, comments and space dropped.

    Kinds: word, str (value is the string's content, or None when it holds an
    escape), tmpl, regex, punct. Enough of JavaScript to find a call and read
    its arguments; anything left open raises Unlexable.
    """
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            if j < 0:
                raise Unlexable("a block comment is not closed")
            i = j + 2
        elif c in "\"'":
            j, escaped = i + 1, False
            while j < n and text[j] != c:
                if text[j] == "\n":
                    raise Unlexable("a string runs past its line")
                if text[j] == "\\":
                    escaped = True
                    j += 1
                j += 1
            if j >= n:
                raise Unlexable("a string is not closed")
            out.append(("str", None if escaped else text[i + 1:j], i))
            i = j + 1
        elif c == "`":
            j, depth = i + 1, 0
            while j < n and (text[j] != "`" or depth):
                if text[j] == "\\":
                    j += 1
                elif text.startswith("${", j):
                    depth += 1
                    j += 1
                elif text[j] == "}" and depth:
                    depth -= 1
                j += 1
            if j >= n:
                raise Unlexable("a template literal is not closed")
            out.append(("tmpl", None, i))
            i = j + 1
        elif c == "/":
            last = out[-1] if out else None
            regex = (last is None or (last[0] == "punct" and last[1] in REGEX_MAY_FOLLOW)
                     or (last[0] == "word" and last[1] in REGEX_WORDS))
            if not regex:
                out.append(("punct", c, i))
                i += 1
                continue
            j, in_class = i + 1, False
            while j < n and (text[j] != "/" or in_class):
                if text[j] == "\n":
                    raise Unlexable("a regular expression runs past its line")
                if text[j] == "\\":
                    j += 1
                elif text[j] == "[":
                    in_class = True
                elif text[j] == "]":
                    in_class = False
                j += 1
            if j >= n:
                raise Unlexable("a regular expression is not closed")
            j += 1
            while j < n and (text[j].isalnum() or text[j] in "_$"):
                j += 1
            out.append(("regex", None, i))
            i = j
        elif c.isalnum() or c in "_$":
            j = i
            while j < n and (text[j].isalnum() or text[j] in "_$"):
                j += 1
            out.append(("word", text[i:j], i))
            i = j
        else:
            out.append(("punct", c, i))
            i += 1
    return out


def requested_names(worker_text: str) -> tuple[list, list]:
    """The file names the worker asks pins for, and the call sites that could not be read.

    Only the last argument of a call to appendChainEntry or appendChainEntryX
    counts. It must be an array of plain string literals, in either quote
    style, with comments and one trailing comma allowed. Any other last
    argument is returned as an unreadable call site (its line number), so a
    list this check cannot see is refused and never passed over.
    """
    toks = tokens(worker_text)
    names, unreadable = set(), []
    opens, closes = "([{", ")]}"
    for k, (kind, value, offset) in enumerate(toks):
        if kind != "word" or value not in APPEND_CALLS:
            continue
        if k + 1 >= len(toks) or toks[k + 1][:2] != ("punct", "("):
            continue
        if k and toks[k - 1][:2] == ("word", "function"):
            continue                      # the definition, not a call
        if k and toks[k - 1][:2] == ("punct", "."):
            continue                      # some other object's method
        depth, j, last_start = 1, k + 2, k + 2
        while j < len(toks) and depth:
            tk, tv = toks[j][0], toks[j][1]
            if tk == "punct" and tv in opens:
                depth += 1
            elif tk == "punct" and tv in closes:
                depth -= 1
            elif tk == "punct" and tv == "," and depth == 1:
                last_start = j + 1
            j += 1
        line = worker_text.count("\n", 0, offset) + 1
        if depth:
            raise Unlexable(f"the call at line {line} is not closed")
        arg = toks[last_start:j - 1]
        ok = len(arg) >= 2 and arg[0][:2] == ("punct", "[") and arg[-1][:2] == ("punct", "]")
        found = []
        if ok:
            inner = arg[1:-1]
            if inner and inner[-1][:2] == ("punct", ","):
                inner = inner[:-1]
            for pos, (tk, tv, _) in enumerate(inner):
                if pos % 2 == 0 and tk == "str" and tv is not None:
                    found.append(tv)
                elif pos % 2 == 1 and (tk, tv) == ("punct", ","):
                    continue
                else:
                    ok = False
                    break
            if inner and len(inner) % 2 == 0:
                ok = False
        if ok:
            names.update(found)
        else:
            unreadable.append(line)
    return sorted(names), unreadable


def check(root: Path) -> dict:
    worker = root / WORKER
    if not worker.is_file():
        return {"decision": "FAIL_CLOSED", "pins": {}, "refusals": [
            six("MACHINERY_WORKER_NOT_FOUND", f"{WORKER} exists", "restore the worker source")]}
    worker_text = worker.read_text(encoding="utf-8")
    pins, refusals = read_pins(worker_text)
    try:
        requested, unreadable = requested_names(worker_text)
    except Unlexable as problem:
        requested, unreadable = [], []
        refusals.append(six("MACHINERY_WORKER_UNLEXABLE",
                            f"{WORKER} reads as JavaScript tokens ({problem})",
                            "repair the worker source; its file-name lists cannot be read until it parses"))
    for line in unreadable:
        refusals.append(six("MACHINERY_PIN_REQUEST_UNREADABLE",
                            f"the last argument of the append call at line {line} of {WORKER} is an array "
                            "of plain string literals",
                            "write the file names as a literal list at the call, so this check can see "
                            "which pins the entry needs"))
    for name in requested:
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
