from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).with_name("segment_mechanism.py")
SPEC = importlib.util.spec_from_file_location("segment_mechanism", MODULE_PATH)
segment = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(segment)


def anchor_entry(seq: int, prev: str, payload: dict) -> dict:
    entry = {"seq": seq, "prev": prev, "payload": payload}
    entry["hash"] = hashlib.sha256(
        segment.canonical_json({"seq": seq, "prev": prev, "payload": payload})
    ).hexdigest()
    return entry


def receipt_entry(index: int, prev: str, content: dict) -> dict:
    entry = {"i": index, "prev": prev, "content": content}
    entry["hash"] = hashlib.sha256(
        prev.encode("utf-8") + segment.canonical_json(content)
    ).hexdigest()
    return entry


def chain4_entry(seq: int, prev: str, kind: str, body: dict) -> dict:
    entry = {"seq": seq, "prev": prev, "kind": kind, "body": body}
    entry["hash"] = hashlib.sha256(
        segment.canonical_json(entry, ensure_ascii=False)
    ).hexdigest()
    return entry


def linked_entry(seq: int, prev_hash: str, value: str) -> dict:
    entry = {"seq": seq, "prev_hash": prev_hash, "value": value}
    entry["hash"] = hashlib.sha256(
        segment.canonical_json(entry, ensure_ascii=False)
    ).hexdigest()
    return entry


class SegmentMechanismTests(unittest.TestCase):
    def write_jsonl(self, directory: Path, name: str, entries: list[dict]) -> Path:
        path = directory / name
        path.write_text(
            "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries),
            encoding="utf-8",
        )
        return path

    def test_extract_by_index_and_verify_is_standalone(self):
        first = anchor_entry(1, "GENESIS", {"text": "café"})
        second = anchor_entry(2, first["hash"], {"text": "middle"})
        third = anchor_entry(3, second["hash"], {"text": "terminal"})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chain.jsonl"
            path.write_text(
                "\n".join(json.dumps(row, ensure_ascii=False) for row in [first, second, third])
                + "\n",
                encoding="utf-8",
            )
            extracted = segment.extract([path], "1", "2")
            self.assertEqual(extracted["leading_edge"]["entry"], first)
            self.assertEqual(extracted["interior"], [])
            self.assertEqual(extracted["terminal"]["entry"], second)
            path.unlink()
            self.assertEqual(segment.verify(extracted)["verdict"], "MATCH")
            self.assertEqual(
                extracted["leading_edge"]["resolution"]["fold"],
                "anchor-seq-prev-payload-sha256",
            )

    def test_extract_by_hash_includes_interior(self):
        first = anchor_entry(1, "GENESIS", {"value": 1})
        middle = anchor_entry(2, first["hash"], {"value": 2})
        terminal = anchor_entry(3, middle["hash"], {"value": 3})
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_jsonl(Path(tmp), "chain.jsonl", [first, middle, terminal])
            extracted = segment.extract([path], first["hash"], terminal["hash"])
        self.assertEqual(extracted["interior"], [middle])
        self.assertEqual(segment.verify(extracted)["verdict"], "MATCH")

    def test_receipt_fold_is_selected_from_record_entry_shape(self):
        first = receipt_entry(1, "GENESIS", {"pair_id": "P-1", "index_in_pair": 0})
        second = receipt_entry(
            2, first["hash"], {"pair_id": "P-1", "index_in_pair": 1}
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_jsonl(Path(tmp), "receipts.jsonl", [first, second])
            extracted = segment.extract([path], "1", "2")
        self.assertEqual(
            extracted["leading_edge"]["resolution"]["fold"],
            "receipt-prev-content-sha256",
        )
        self.assertEqual(segment.verify(extracted)["verdict"], "MATCH")

    def test_chain4_fold_preserves_raw_utf8_canonicalization(self):
        first = chain4_entry(0, "0" * 64, "GENESIS", {"label": "specimen — rail"})
        second = chain4_entry(1, first["hash"], "PAIR_A", {"value": "ok"})
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_jsonl(Path(tmp), "chain4.jsonl", [first, second])
            extracted = segment.extract([path], "0", "1")
        self.assertEqual(
            extracted["leading_edge"]["resolution"]["fold"],
            "chain4-entry-sha256",
        )
        self.assertEqual(segment.verify(extracted)["verdict"], "MATCH")

    def test_hash_links_select_one_path_through_forks(self):
        genesis = receipt_entry(1, "GENESIS", {"value": "genesis"})
        branch_a = receipt_entry(2, genesis["hash"], {"value": "branch-a"})
        branch_b = receipt_entry(2, genesis["hash"], {"value": "branch-b"})
        terminal = receipt_entry(4, branch_b["hash"], {"value": "terminal"})
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_jsonl(
                Path(tmp), "forked.jsonl", [genesis, branch_a, branch_b, terminal]
            )
            extracted = segment.extract([path], genesis["hash"], terminal["hash"])
            with self.assertRaisesRegex(segment.SegmentError, "ambiguous"):
                segment.extract([path], "2", terminal["hash"])
        self.assertEqual(extracted["interior"], [branch_b])
        self.assertEqual(segment.verify(extracted)["verdict"], "MATCH")

    def test_prev_hash_full_entry_fold(self):
        first = linked_entry(0, "GENESIS", "démarrage")
        second = linked_entry(1, first["hash"], "terminal")
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_jsonl(Path(tmp), "full-entry.jsonl", [first, second])
            extracted = segment.extract([path], "0", "1")
        self.assertEqual(
            extracted["leading_edge"]["resolution"]["fold"],
            "full-entry-prev-hash-sha256",
        )
        self.assertEqual(segment.verify(extracted)["verdict"], "MATCH")

    def test_points_file_supplies_leading_and_terminal_entries(self):
        first = receipt_entry(1, "GENESIS", {"value": "genesis"})
        middle = receipt_entry(2, first["hash"], {"value": "interior"})
        terminal = receipt_entry(3, middle["hash"], {"value": "terminal"})
        points = {
            "entries": 3,
            "terminal_anchor": terminal["hash"],
            "leading_point": {"entry": first, "hash": first["hash"]},
            "terminal_point": {"entry": terminal, "hash": terminal["hash"]},
        }
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            points_path = directory / "points.json"
            points_path.write_text(json.dumps(points), encoding="utf-8")
            interior_path = self.write_jsonl(directory, "interior.jsonl", [middle])
            extracted = segment.extract([interior_path], None, None, points_path)
        self.assertEqual(segment.verify(extracted)["verdict"], "MATCH")
        self.assertEqual(extracted["interior"], [middle])

    def test_invalid_utf8_is_reported_as_a_segment_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.jsonl"
            path.write_bytes(b"\xff\n")
            with self.assertRaisesRegex(segment.SegmentError, "invalid UTF-8"):
                list(segment._read_jsonl([path]))

    def test_tamper_reports_first_divergent_entry(self):
        first = receipt_entry(1, "GENESIS", {"value": "leading"})
        middle = receipt_entry(2, first["hash"], {"value": "interior"})
        terminal = receipt_entry(3, middle["hash"], {"value": "terminal"})
        extracted = segment.make_segment(
            [first, middle, terminal], "receipt-prev-content-sha256", "i"
        )
        extracted["interior"][0]["content"]["value"] = "altered"
        result = segment.verify(extracted)
        self.assertEqual(result["verdict"], "NON_MATCH")
        self.assertEqual(result["first_divergence"]["entry"], 2)

    def test_single_point_segment_matches(self):
        first = anchor_entry(1, "GENESIS", {"only": True})
        extracted = segment.make_segment(
            [first], "anchor-seq-prev-payload-sha256", "seq"
        )
        self.assertEqual(segment.verify(extracted)["verdict"], "MATCH")


if __name__ == "__main__":
    unittest.main()
