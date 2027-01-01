import hashlib
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_steglearn_machinery_pins.py"
SPEC = importlib.util.spec_from_file_location("machinery_pins", SCRIPT)
pins = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(pins)

FILES = {"validate.py": b"validate\n", "serve.py": b"serve one\n", "railed.py": b"railed\n"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def worker_source(pin_map: dict, declaration: str = "const MACHINERY_HASHES = {\n%s\n};") -> str:
    body = ",\n".join(f'  "{name}": "{value}"' for name, value in pin_map.items())
    return 'const GENESIS = "0".repeat(64);\n' + (declaration % body) + '\nconst PAGES = {"/": "index.html"};\n'


class Tree:
    """A throwaway repository tree holding a worker and its machinery."""

    def __init__(self, files=None, pin_map=None, worker_text=None):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        files = FILES if files is None else files
        (self.root / pins.MACHINERY).mkdir(parents=True)
        (self.root / "steglearn" / "worker").mkdir(parents=True)
        for name, data in files.items():
            (self.root / pins.MACHINERY / name).write_bytes(data)
        if pin_map is None:
            pin_map = {name: sha(data) for name, data in files.items()}
        if worker_text is None:
            worker_text = worker_source(pin_map)
        if worker_text is not False:
            (self.root / pins.WORKER).write_text(worker_text, encoding="utf-8")

    def __enter__(self):
        return self.root

    def __exit__(self, *exc):
        self.tmp.cleanup()


def codes(result: dict) -> list:
    return [refusal["failure_code"] for refusal in result["refusals"]]


class MachineryPinTests(unittest.TestCase):
    def test_this_repository_passes(self):
        result = pins.check(ROOT)
        self.assertEqual(result["decision"], "ALLOW", result["refusals"])
        self.assertIn("serve.py", result["pins"])

    def test_matching_pins_are_allowed(self):
        with Tree() as root:
            result = pins.check(root)
        self.assertEqual(result["decision"], "ALLOW")
        self.assertEqual(sorted(result["pins"]), ["railed.py", "serve.py", "validate.py"])
        self.assertEqual(result["pins"]["serve.py"]["actual"], sha(FILES["serve.py"]))

    def test_an_edited_file_with_the_old_pin_is_refused(self):
        # The failure this check exists for: serve.py changes, the pin stays.
        stale = {name: sha(data) for name, data in FILES.items()}
        edited = dict(FILES, **{"serve.py": b"serve two\n"})
        with Tree(files=edited, pin_map=stale) as root:
            result = pins.check(root)
        self.assertEqual(result["decision"], "FAIL_CLOSED")
        self.assertEqual(codes(result), ["MACHINERY_PIN_STALE"])
        refusal = result["refusals"][0]
        self.assertIn("serve.py", refusal["failed_predicate"])
        self.assertIn(sha(b"serve two\n"), refusal["required_evidence_or_repair"])
        self.assertEqual(sorted(refusal), sorted(
            ["failure_code", "failed_predicate", "required_evidence_or_repair",
             "retry_entrypoint", "owning_goal", "next_attempt"]))

    def test_each_stale_pin_is_named(self):
        stale = {name: sha(data) for name, data in FILES.items()}
        edited = {name: data + b"x" for name, data in FILES.items()}
        with Tree(files=edited, pin_map=stale) as root:
            result = pins.check(root)
        self.assertEqual(codes(result), ["MACHINERY_PIN_STALE"] * 3)

    def test_a_pinned_file_that_is_missing_is_refused(self):
        pin_map = {name: sha(data) for name, data in FILES.items()}
        pin_map["record.py"] = sha(b"record\n")
        with Tree(pin_map=pin_map) as root:
            result = pins.check(root)
        self.assertEqual(codes(result), ["MACHINERY_PINNED_FILE_MISSING"])

    def test_malformed_pins_are_refused(self):
        good = sha(FILES["serve.py"])
        for bad in (good[:-1], good + "0", good.upper(), "g" * 64, ""):
            with self.subTest(pin=bad):
                with Tree(pin_map=dict({n: sha(d) for n, d in FILES.items()}, **{"serve.py": bad})) as root:
                    result = pins.check(root)
                self.assertEqual(result["decision"], "FAIL_CLOSED")
                self.assertIn("MACHINERY_PIN_MALFORMED", codes(result))

    def test_a_missing_map_is_refused_not_passed(self):
        with Tree(worker_text='const PAGES = {"/": "index.html"};\n') as root:
            result = pins.check(root)
        self.assertEqual(codes(result), ["MACHINERY_PIN_MAP_NOT_FOUND"])

    def test_two_maps_are_refused(self):
        one = worker_source({"serve.py": sha(FILES["serve.py"])})
        with Tree(worker_text=one + one) as root:
            result = pins.check(root)
        self.assertEqual(codes(result), ["MACHINERY_PIN_MAP_NOT_FOUND"])

    def test_an_empty_map_is_refused(self):
        with Tree(worker_text="const MACHINERY_HASHES = {};\n") as root:
            result = pins.check(root)
        self.assertEqual(codes(result), ["MACHINERY_PIN_MAP_EMPTY"])

    def test_an_entry_the_check_cannot_read_is_refused(self):
        text = 'const MACHINERY_HASHES = {\n  "serve.py": SERVE_HASH\n};\n'
        with Tree(worker_text=text) as root:
            result = pins.check(root)
        self.assertEqual(result["decision"], "FAIL_CLOSED")
        self.assertIn("MACHINERY_PIN_MAP_UNREADABLE", codes(result))

    def good_body(self):
        good = {name: sha(data) for name, data in FILES.items()}
        return ",\n".join(f'  "{name}": "{value}"' for name, value in good.items())

    def map_codes(self, body):
        text = 'const GENESIS = "0".repeat(64);\nconst MACHINERY_HASHES = {\n' + body + '\n};\nconst PAGES = {};\n'
        with Tree(worker_text=text) as root:
            return codes(pins.check(root))

    def test_separators_between_entries_are_checked(self):
        # Each of these is a worker that Node refuses to load (CODEX R105).
        body = self.good_body()
        first = body.index(",")
        broken = {
            "first comma deleted": body[:first] + body[first + 1:],
            "first comma doubled": body[:first] + "," + body[first:],
            "leading comma": ",\n" + body,
            "two trailing commas": body + ",,",
            "comma only": ",",
            "stray text": body + "\n  oops",
        }
        for label, text in broken.items():
            self.assertEqual(self.map_codes(text), ["MACHINERY_PIN_MAP_UNREADABLE"], label)

    def test_one_trailing_comma_is_allowed(self):
        self.assertEqual(self.map_codes(self.good_body() + ","), [])
        self.assertEqual(self.map_codes(self.good_body()), [])

    def test_a_name_the_worker_requests_must_be_pinned(self):
        uses = ('\nawait appendChainEntry(env, "a", d, ["validate.py", "serve.py"]);'
                '\nawait appendChainEntryX(env, "b", d, x, ["validate.py", "serve.py", "railed.py"]);\n')
        for dropped in ("validate.py", "railed.py", "serve.py"):
            kept = {name: sha(data) for name, data in FILES.items() if name != dropped}
            with Tree(worker_text=worker_source(kept) + uses) as root:
                result = pins.check(root)
            self.assertEqual(codes(result), ["MACHINERY_PIN_REQUIRED_MISSING"], dropped)
            self.assertIn(dropped, result["refusals"][0]["failed_predicate"])
        full = {name: sha(data) for name, data in FILES.items()}
        with Tree(worker_text=worker_source(full) + uses) as root:
            self.assertEqual(pins.check(root)["decision"], "ALLOW")

    def test_a_file_the_worker_never_requests_needs_no_pin(self):
        # record.py sits in the machinery directory and is not written into entries.
        files = dict(FILES, **{"record.py": b"record\n"})
        pinned = {name: sha(data) for name, data in FILES.items()}
        uses = '\nawait appendChainEntry(env, "a", d, ["serve.py"]);\n'
        with Tree(files=files, worker_text=worker_source(pinned) + uses) as root:
            self.assertEqual(pins.check(root)["decision"], "ALLOW")

    def test_this_repository_requests_three_names_and_pins_them(self):
        worker = (ROOT / pins.WORKER).read_text(encoding="utf-8")
        self.assertEqual(pins.requested_names(worker), (["railed.py", "serve.py", "validate.py"], []))

    def request_codes(self, uses, dropped="railed.py"):
        kept = {name: sha(data) for name, data in FILES.items() if name != dropped}
        with Tree(worker_text=worker_source(kept) + uses) as root:
            return codes(pins.check(root))

    def test_a_request_is_read_in_either_quote_style_and_through_comments(self):
        # CODEX R108: each form loads in Node and each asks for railed.py.
        forms = {
            "single quotes": "await appendChainEntry(env, 'a', d, ['validate.py', 'serve.py', 'railed.py']);",
            "comment before a name": 'await appendChainEntry(env, "a", d, ["validate.py", /* last */ "railed.py"]);',
            "line comment and newlines": 'await appendChainEntryX(env, "a", d, x, [\n  "serve.py", // first\n  "railed.py",\n]);',
            "nested call in an earlier argument": 'await appendChainEntry(env, f(1, [2, 3]), {a: [1]}, ["railed.py"]);',
        }
        for label, use in forms.items():
            self.assertEqual(self.request_codes("\n" + use + "\n"), ["MACHINERY_PIN_REQUIRED_MISSING"], label)

    def test_an_array_that_is_not_an_append_argument_asks_for_nothing(self):
        # CODEX R108: an unrelated declaration is not a request.
        extra = ('\nconst sampleFiles = ["example.py"];'
                 '\nconst text = `appendChainEntry(env, "a", d, ["example.py"])`;'
                 '\n// await appendChainEntry(env, "a", d, ["example.py"]);'
                 '\n/* appendChainEntry(env, "a", d, ["example.py"]) */'
                 '\nconst note = "appendChainEntry(env, a, d, [\'example.py\'])";'
                 '\nasync function appendChainEntry(env, act, detail, fileNames) { return fileNames; }\n')
        full = {name: sha(data) for name, data in FILES.items()}
        with Tree(worker_text=worker_source(full) + extra) as root:
            self.assertEqual(pins.check(root)["decision"], "ALLOW")

    def test_a_slash_before_a_call_does_not_hide_it(self):
        # CODEX R110: division read as the start of a regular expression swallowed the call.
        call = ' await appendChainEntry(env, "a", d, ["railed.py"]); '
        hidden = {
            "division after a postfix increment": "let r = i++ / 2;" + call + "r = r / 2;",
            "division after a property named of": "let r = group.of / 2;" + call + "r = r / 2;",
            "division after a property named in": "let r = group.in / 2;" + call + "r = r / 2;",
            "division after a parenthesis": "let r = (a + b) / 2;" + call + "r = r / 2;",
            "division after an index": "let r = a[0] / 2;" + call + "r = r / 2;",
            "regular expression after an if head": "if (s) /[\"']/.test(s);" + call,
            "regular expression after return": "function f(s) { return /[\"']/.test(s); }" + call,
        }
        for label, use in hidden.items():
            self.assertEqual(self.request_codes("\n" + use + "\n"), ["MACHINERY_PIN_REQUIRED_MISSING"], label)

    def test_a_line_comment_ends_at_every_line_terminator(self):
        # CODEX R111: Node ends a line comment at CR, LF, CRLF, U+2028 and U+2029.
        call = 'await appendChainEntry(env, "a", d, ["railed.py"]);'
        for label, end in {"LF": "\n", "CR": "\r", "CRLF": "\r\n",
                           "U+2028": "\u2028", "U+2029": "\u2029"}.items():
            use = "\n// a note" + end + call + "\n"
            self.assertEqual(self.request_codes(use), ["MACHINERY_PIN_REQUIRED_MISSING"], label)
        # Still a comment when nothing ends the line.
        self.assertEqual(self.request_codes("\n// " + call + "\n", dropped="record.py"), [])
        # U+2028 inside a string is legal and does not end it.
        held = '\nconst s = "a\u2028b"; ' + call + "\n"
        self.assertEqual(self.request_codes(held), ["MACHINERY_PIN_REQUIRED_MISSING"])

    def test_a_refusal_names_the_line_counted_by_every_terminator(self):
        kept = {name: sha(data) for name, data in FILES.items()}
        text = worker_source(kept)
        lines_before = len(text.splitlines())
        use = "// one\r// two\u2028// three\r\nawait appendChainEntry(env, 'a', d, names);\n"
        with Tree(worker_text=text + use) as root:
            result = pins.check(root)
        self.assertEqual(codes(result), ["MACHINERY_PIN_REQUEST_UNREADABLE"])
        self.assertIn(f"line {lines_before + 4} ", result["refusals"][0]["failed_predicate"])

    def test_an_ambiguous_slash_is_refused(self):
        for label, use in {"after a closing brace": "let o = {}\n/ 2 / 1;",
                           "after a variable named of": "let of = 4; let r = of / 2;"}.items():
            self.assertEqual(self.request_codes("\n" + use + "\n", dropped="record.py"),
                             ["MACHINERY_WORKER_UNLEXABLE"], label)

    def test_a_call_in_any_written_form_is_a_request(self):
        # CODEX R110: a template substitution and an optional call both run the function.
        forms = {
            "inside a template substitution": 'const t = `a ${await appendChainEntry(env, "a", d, ["railed.py"])} b`;',
            "nested template": 'const t = `a ${`b ${appendChainEntry(env, "a", d, ["railed.py"])}`}`;',
            "optional call": 'await appendChainEntry?.(env, "a", d, ["railed.py"]);',
            "through an object": 'await globalThis.appendChainEntry(env, "a", d, ["railed.py"]);',
            "trailing comma after the list": 'await appendChainEntry(env, "a", d, ["railed.py"],);',
        }
        for label, use in forms.items():
            self.assertEqual(self.request_codes("\n" + use + "\n"), ["MACHINERY_PIN_REQUIRED_MISSING"], label)

    def test_a_trailing_comma_after_a_pinned_list_is_allowed(self):
        # CODEX R110: a legal call-level trailing comma is not an empty argument.
        use = '\nawait appendChainEntry(env, "a", d, ["serve.py"],);\n'
        self.assertEqual(self.request_codes(use, dropped="record.py"), [])

    def test_naming_the_function_without_calling_it_is_refused(self):
        indirect = {
            "an alias": "const f = appendChainEntry; await f(env, 'a', d, ['railed.py']);",
            "call": "await appendChainEntry.call(null, env, 'a', d, ['railed.py']);",
            "apply": "await appendChainEntryX.apply(null, args);",
            "passed as a value": "run(appendChainEntry);",
            "two commas at the end": "await appendChainEntry(env, 'a', d, ['serve.py'],,);",
        }
        for label, use in indirect.items():
            got = self.request_codes("\n" + use + "\n", dropped="record.py")
            self.assertEqual(got, ["MACHINERY_PIN_REQUEST_UNREADABLE"], label)

    def test_a_request_the_check_cannot_read_is_refused(self):
        unreadable = {
            "a variable": "await appendChainEntry(env, 'a', d, names);",
            "a spread": 'await appendChainEntry(env, "a", d, [...base, "railed.py"]);',
            "a template string": "await appendChainEntry(env, 'a', d, [`railed.py`]);",
            "an escaped string": 'await appendChainEntry(env, "a", d, ["rail\\x65d.py"]);',
            "a concatenation": 'await appendChainEntry(env, "a", d, ["railed" + ".py"]);',
            "two commas": 'await appendChainEntry(env, "a", d, ["serve.py",, "railed.py"]);',
        }
        for label, use in unreadable.items():
            got = self.request_codes("\n" + use + "\n", dropped="record.py")
            self.assertEqual(got, ["MACHINERY_PIN_REQUEST_UNREADABLE"], label)

    def test_an_empty_request_list_is_allowed(self):
        self.assertEqual(self.request_codes('\nawait appendChainEntry(env, "a", d, []);\n', dropped="record.py"), [])

    def test_a_worker_that_does_not_lex_is_refused(self):
        for label, tail in {"open comment": "\n/* never closed", "open string": '\nconst x = "abc;\n',
                            "open call": '\nawait appendChainEntry(env, "a", d, ["serve.py"]\n'}.items():
            self.assertEqual(self.request_codes(tail, dropped="record.py"), ["MACHINERY_WORKER_UNLEXABLE"], label)

    def test_a_regular_expression_holding_quotes_does_not_hide_a_request(self):
        use = '\nconst ok = /["\']/.test(s);\nawait appendChainEntry(env, "a", d, ["railed.py"]);\n'
        self.assertEqual(self.request_codes(use), ["MACHINERY_PIN_REQUIRED_MISSING"])

    def test_a_duplicate_pin_is_refused(self):
        good = sha(FILES["serve.py"])
        text = 'const MACHINERY_HASHES = {\n  "serve.py": "%s",\n  "serve.py": "%s"\n};\n' % ("0" * 64, good)
        with Tree(worker_text=text) as root:
            result = pins.check(root)
        self.assertIn("MACHINERY_PIN_DUPLICATE", codes(result))

    def test_a_pin_name_cannot_leave_the_machinery_directory(self):
        with Tree() as root:
            (root / "outside.py").write_bytes(b"outside\n")
            text = worker_source({"../../outside.py": sha(b"outside\n")})
            (root / pins.WORKER).write_text(text, encoding="utf-8")
            result = pins.check(root)
        self.assertEqual(codes(result), ["MACHINERY_PIN_NAME_UNSAFE"])

    def test_a_missing_worker_is_refused(self):
        with Tree(worker_text=False) as root:
            result = pins.check(root)
        self.assertEqual(codes(result), ["MACHINERY_WORKER_NOT_FOUND"])

    def test_the_command_exits_zero_on_allow_and_one_on_refusal(self):
        with Tree() as root:
            ok = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], capture_output=True, text=True)
            (root / pins.MACHINERY / "serve.py").write_bytes(b"changed\n")
            bad = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        self.assertEqual(bad.returncode, 1, bad.stdout)
        self.assertIn("MACHINERY_PIN_STALE", bad.stdout)

    def test_the_check_changes_nothing(self):
        with Tree() as root:
            before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
            pins.check(root)
            after = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
