#!/usr/bin/env python3
"""Extract and verify hash-chain segments using only the Python standard library."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import Iterable, Iterator
from urllib.request import urlopen


SCHEMA = "stegverse.segment-mechanism/v1"
MAX_REMOTE_BYTES = 1024 * 1024 * 1024
MAX_REMOTE_LINE_BYTES = 16 * 1024 * 1024
MAX_REMOTE_ENTRIES = 10_000_000
FOLDS = {
    "anchor-seq-prev-payload-sha256": {
        "algorithm": "SHA-256",
        "canonical_json": "sorted keys; compact separators; ASCII-escaped UTF-8",
        "formula": "SHA-256(canonical_json({seq, prev, payload}))",
    },
    "receipt-prev-content-sha256": {
        "algorithm": "SHA-256",
        "canonical_json": "sorted keys; compact separators; ASCII-escaped UTF-8",
        "formula": "SHA-256(UTF-8(prev) || canonical_json(content))",
    },
    "chain4-entry-sha256": {
        "algorithm": "SHA-256",
        "canonical_json": "sorted keys; compact separators; raw UTF-8",
        "formula": "SHA-256(canonical_json(entry without hash))",
    },
    "full-entry-prev-hash-sha256": {
        "algorithm": "SHA-256",
        "canonical_json": "sorted keys; compact separators; raw UTF-8",
        "formula": "SHA-256(canonical_json(entry without hash))",
    },
}


class SegmentError(ValueError):
    pass


def canonical_json(value: object, *, ensure_ascii: bool = True) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=ensure_ascii
    ).encode("utf-8")


def resolution_for(entry: dict) -> tuple[str, str, str, str]:
    if all(key in entry for key in ("seq", "prev", "payload", "hash")):
        return "anchor-seq-prev-payload-sha256", "seq", "GENESIS", "prev"
    if all(key in entry for key in ("i", "prev", "content", "hash")):
        return "receipt-prev-content-sha256", "i", "GENESIS", "prev"
    if all(key in entry for key in ("seq", "prev", "body", "hash", "kind")):
        return (
            "chain4-entry-sha256",
            "seq",
            entry["prev"],
            "prev",
        )
    if all(key in entry for key in ("seq", "prev_hash", "hash")):
        return (
            "full-entry-prev-hash-sha256",
            "seq",
            entry["prev_hash"],
            "prev_hash",
        )
    raise SegmentError("unrecognized leading-entry fold")


def entry_hash(entry: dict, resolution: str) -> str:
    if resolution == "anchor-seq-prev-payload-sha256":
        preimage = {
            "seq": entry["seq"],
            "prev": entry["prev"],
            "payload": entry["payload"],
        }
        encoded = canonical_json(preimage)
    elif resolution == "receipt-prev-content-sha256":
        encoded = str(entry["prev"]).encode("utf-8") + canonical_json(
            entry["content"]
        )
    elif resolution == "chain4-entry-sha256":
        encoded = canonical_json(
            {key: value for key, value in entry.items() if key != "hash"},
            ensure_ascii=False,
        )
    elif resolution == "full-entry-prev-hash-sha256":
        encoded = canonical_json(
            {key: value for key, value in entry.items() if key != "hash"},
            ensure_ascii=False,
        )
    else:
        raise SegmentError(f"unsupported resolution: {resolution}")
    return hashlib.sha256(encoded).hexdigest()


def _read_jsonl(paths: Iterable[Path | str]) -> Iterator[dict]:
    for path in paths:
        source_name = str(path)

        def parse_lines(lines, *, remote: bool = False):
            total_bytes = 0
            for line_number, raw_line in enumerate(lines, 1):
                if remote:
                    total_bytes += len(raw_line)
                    if len(raw_line) > MAX_REMOTE_LINE_BYTES:
                        raise SegmentError(f"{source_name}: entry exceeds remote line limit")
                    if total_bytes > MAX_REMOTE_BYTES:
                        raise SegmentError(f"{source_name}: response exceeds remote byte limit")
                    if line_number > MAX_REMOTE_ENTRIES:
                        raise SegmentError(f"{source_name}: response exceeds remote entry limit")
                try:
                    line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
                except UnicodeDecodeError as exc:
                    raise SegmentError(f"{source_name}:{line_number}: invalid UTF-8") from exc
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise SegmentError(
                        f"{path}:{line_number}: invalid JSON: {exc.msg}"
                    ) from exc
                if not isinstance(entry, dict):
                    raise SegmentError(f"{path}:{line_number}: entry must be an object")
                yield entry

        if source_name.startswith(("https://", "http://")):
            with urlopen(source_name, timeout=90) as source:
                content_length = source.headers.get("Content-Length")
                if content_length:
                    try:
                        content_length = int(content_length)
                    except ValueError as exc:
                        raise SegmentError(
                            f"{source_name}: invalid Content-Length response header"
                        ) from exc
                    if content_length > MAX_REMOTE_BYTES:
                        raise SegmentError(
                            f"{source_name}: response exceeds remote byte limit"
                        )
                yield from parse_lines(source, remote=True)
        else:
            with Path(path).open("rb") as source:
                yield from parse_lines(source)


def extract(
    paths: list[Path | str],
    start: str | None,
    end: str | None,
    points_file: Path | None = None,
) -> dict:
    with tempfile.TemporaryDirectory() as temporary_directory:
        temp_path = Path(temporary_directory)
        index = sqlite3.connect(temp_path / "index.sqlite")
        try:
            with (temp_path / "source.jsonl").open("w+b") as spool:
                return _extract_from_paths(paths, start, end, points_file, spool, index)
        finally:
            index.close()


def _extract_from_paths(
    paths: list[Path | str],
    start: str | None,
    end: str | None,
    points_file: Path | None,
    spool,
    index: sqlite3.Connection,
) -> dict:
    index.executescript(
        "CREATE TABLE entries (hash TEXT PRIMARY KEY, prev TEXT, point_index INTEGER, "
        "hash_valid INTEGER, spool_offset INTEGER);"
        "CREATE INDEX entries_by_point_index ON entries(point_index);"
        "CREATE TEMP TABLE visited (hash TEXT PRIMARY KEY);"
    )
    point_entries = {}
    if points_file:
        points = json.loads(points_file.read_text(encoding="utf-8"))
        try:
            leading = points["leading_point"]["entry"]
            terminal = points["terminal_point"]["entry"]
            if points["leading_point"].get("hash", leading["hash"]) != leading["hash"]:
                raise SegmentError("leading point hash does not match POINTS entry")
            if points["terminal_point"].get("hash", terminal["hash"]) != terminal["hash"]:
                raise SegmentError("terminal point hash does not match POINTS entry")
        except (KeyError, TypeError) as exc:
            raise SegmentError(f"invalid points file: {exc}") from exc
        point_entries = {leading["hash"]: leading, terminal["hash"]: terminal}
        fold, index_field, genesis_prev, prev_field = resolution_for(leading)
        if resolution_for(terminal)[0] != fold:
            raise SegmentError("POINTS terminal uses a different fold schema")
        start = start or leading["hash"]
        end = end or terminal["hash"]
    else:
        fold = index_field = genesis_prev = prev_field = None

    def add_entry(
        entry: dict, *, allow_point_duplicate: bool = False, offset: int | None = None
    ) -> None:
        nonlocal fold, index_field, genesis_prev, prev_field
        if fold is None:
            fold, index_field, genesis_prev, prev_field = resolution_for(entry)
        elif resolution_for(entry)[0] != fold:
            raise SegmentError(f"entry {entry.get(index_field)} changes fold schema")

        point_index = entry.get(index_field)
        if not isinstance(point_index, int) or isinstance(point_index, bool):
            raise SegmentError(f"entry index {point_index!r} is not an integer")
        digest = entry.get("hash")
        if not isinstance(digest, str):
            raise SegmentError(f"missing entry hash at index {point_index}")
        existing = index.execute(
            "SELECT hash FROM entries WHERE hash = ?", (digest,)
        ).fetchone()
        if existing:
            if allow_point_duplicate and point_entries.get(digest) == entry:
                return
            raise SegmentError(f"duplicate entry hash at index {point_index}")
        index.execute(
            "INSERT INTO entries VALUES (?, ?, ?, ?, ?)",
            (
                digest,
                entry.get(prev_field),
                point_index,
                int(digest == entry_hash(entry, fold)),
                offset,
            ),
        )

    for digest, entry in point_entries.items():
        if digest != entry.get("hash"):
            raise SegmentError("point hash does not match its entry")
        add_entry(entry)
    for entry in _read_jsonl(paths):
        offset = spool.tell()
        spool.write(
            (json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n").encode(
                "utf-8"
            )
        )
        add_entry(entry, allow_point_duplicate=bool(points_file), offset=offset)

    if fold is None or index_field is None or genesis_prev is None or prev_field is None:
        raise SegmentError("record is empty")

    def resolve_address(address: str) -> str:
        if index.execute(
            "SELECT hash FROM entries WHERE hash = ?", (address,)
        ).fetchone():
            return address
        try:
            point_index = int(address, 10)
        except ValueError as exc:
            raise SegmentError(f"point not found: {address}") from exc
        matches = index.execute(
            "SELECT hash FROM entries WHERE point_index = ? LIMIT 2", (point_index,)
        ).fetchall()
        if not matches:
            raise SegmentError(f"point not found: {address}")
        if len(matches) != 1:
            raise SegmentError(
                f"index {point_index} is ambiguous; address the point by hash"
            )
        return matches[0][0]

    if start is None or end is None:
        raise SegmentError("both segment points must be supplied")
    start_hash = resolve_address(start)
    end_hash = resolve_address(end)
    selected_reverse_path = []
    found_start = False
    current_hash = end_hash
    while True:
        current = index.execute(
            "SELECT prev, point_index, hash_valid, spool_offset "
            "FROM entries WHERE hash = ?",
            (current_hash,),
        ).fetchone()
        if current is None:
            raise SegmentError(f"missing predecessor entry for hash {current_hash}")
        try:
            index.execute("INSERT INTO visited VALUES (?)", (current_hash,))
        except sqlite3.IntegrityError as exc:
            raise SegmentError("cycle in chain links") from exc
        predecessor, point_index, hash_valid, _spool_offset = current
        if not hash_valid:
            raise SegmentError(f"hash mismatch at entry {point_index}")
        if not found_start:
            selected_reverse_path.append(current_hash)
        if current_hash == start_hash:
            found_start = True
        if predecessor == genesis_prev:
            break
        if not index.execute(
            "SELECT 1 FROM entries WHERE hash = ?", (predecessor,)
        ).fetchone():
            raise SegmentError(
                f"chain to terminal point is missing predecessor {predecessor}"
            )
        current_hash = predecessor
    if not found_start:
        raise SegmentError("leading point is not on the terminal point's chain")

    selected_path = list(reversed(selected_reverse_path))
    if not selected_path:
        raise SegmentError("segment is empty")
    if points_file and points.get("entries") not in (None, len(selected_path)):
        raise SegmentError(
            f"POINTS declares {points['entries']} entries; reconstructed {len(selected_path)}"
        )
    if points_file and points.get("terminal_anchor") not in (None, end_hash):
        raise SegmentError("POINTS terminal_anchor does not match terminal point")

    selected_entries = []
    for digest in selected_path:
        point_entry = point_entries.get(digest)
        if point_entry is not None:
            selected_entries.append(point_entry)
            continue
        spool_offset = index.execute(
            "SELECT spool_offset FROM entries WHERE hash = ?", (digest,)
        ).fetchone()[0]
        if spool_offset is None:
            raise SegmentError(f"missing source entry for hash {digest}")
        spool.seek(spool_offset)
        selected_entries.append(json.loads(spool.readline()))
    return make_segment(selected_entries, fold, index_field)


def make_segment(entries: list[dict], fold: str, index_field: str) -> dict:
    if not entries:
        raise SegmentError("segment is empty")
    _, _, _, prev_field = resolution_for(entries[0])
    return {
        "schema": SCHEMA,
        "leading_edge": {
            "entry": entries[0],
            "hash": entries[0]["hash"],
            "resolution": {
                "fold": fold,
                "index_field": index_field,
                "prev_field": prev_field,
                **FOLDS[fold],
            },
        },
        "interior": entries[1:-1],
        "terminal": {"entry": entries[-1], "hash": entries[-1]["hash"]},
    }


def verify(segment: dict) -> dict:
    try:
        if segment.get("schema") != SCHEMA:
            raise SegmentError("unsupported segment schema")
        leading = segment["leading_edge"]
        start = leading["entry"]
        resolution = leading["resolution"]
        fold, index_field, _genesis_prev, prev_field = resolution_for(start)
        if resolution.get("fold") != fold:
            raise SegmentError("leading-edge resolution does not match its entry schema")
        if resolution.get("index_field") != index_field:
            raise SegmentError("leading-edge index field does not match its entry schema")
        if resolution.get("prev_field") != prev_field:
            raise SegmentError("leading-edge prev field does not match its entry schema")
        if any(resolution.get(key) != value for key, value in FOLDS[fold].items()):
            raise SegmentError("leading-edge fold parameters are invalid")
        terminal = segment["terminal"]
        terminal_entry = terminal["entry"]
        if leading.get("hash") != start.get("hash"):
            return _non_match(
                start.get(index_field),
                "leading-edge hash does not match its entry",
                fold,
                0,
            )
        if terminal.get("hash") != terminal_entry.get("hash"):
            return _non_match(
                terminal_entry.get(index_field),
                "terminal hash does not match its entry",
                fold,
                len(segment["interior"]) + 1,
            )
        if not segment["interior"] and start.get("hash") == terminal_entry.get("hash"):
            if start != terminal_entry:
                raise SegmentError("single-point segment entries differ")
            entries = [start]
        else:
            entries = [start, *segment["interior"], terminal_entry]
        previous_hash = None
        for offset, entry in enumerate(entries):
            index = entry.get(index_field)
            if not isinstance(index, int) or isinstance(index, bool):
                return _non_match(index, "index is not an integer", fold, offset)
            if resolution_for(entry)[0] != fold:
                return _non_match(index, "fold schema changed", fold, offset)
            if previous_hash is not None:
                if entry.get(prev_field) != previous_hash:
                    return _non_match(index, "previous hash does not continue", fold, offset)
            if entry.get("hash") != entry_hash(entry, fold):
                return _non_match(index, "entry hash does not recompute", fold, offset)
            previous_hash = entry["hash"]
        return {
            "verdict": "MATCH",
            "entries": len(entries),
            "leading_hash": start["hash"],
            "terminal_hash": terminal_entry["hash"],
            "resolution": fold,
        }
    except (KeyError, TypeError, SegmentError) as exc:
        return {
            "verdict": "NON_MATCH",
            "first_divergence": {"entry": None, "reason": str(exc)},
        }


def _non_match(index: object, reason: str, fold: str, offset: int) -> dict:
    return {
        "verdict": "NON_MATCH",
        "entries_checked": offset,
        "resolution": fold,
        "first_divergence": {"entry": index, "reason": reason},
    }


def _write_json(value: dict, output: str | None) -> None:
    text = json.dumps(value, ensure_ascii=True, indent=2) + "\n"
    if output:
        Path(output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="segment")
    commands = parser.add_subparsers(dest="command", required=True)
    extract_parser = commands.add_parser("extract")
    extract_parser.add_argument("records", nargs="+")
    extract_parser.add_argument("--from", dest="start")
    extract_parser.add_argument("--to", dest="end")
    extract_parser.add_argument("--points", type=Path)
    extract_parser.add_argument("--output", "-o")
    verify_parser = commands.add_parser("verify")
    verify_parser.add_argument("segment", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "extract":
            if args.points and (args.start or args.end):
                raise SegmentError("--points supplies both segment endpoints")
            if not args.points and (args.start is None or args.end is None):
                raise SegmentError("--from and --to are required without --points")
            segment = extract(args.records, args.start, args.end, args.points)
            _write_json(segment, args.output)
            return 0
        segment = json.loads(args.segment.read_text(encoding="utf-8"))
        result = verify(segment)
        _write_json(result, None)
        return 0 if result["verdict"] == "MATCH" else 1
    except (OSError, json.JSONDecodeError, SegmentError) as exc:
        _write_json(
            {"verdict": "NON_MATCH", "first_divergence": {"entry": None, "reason": str(exc)}},
            None,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
