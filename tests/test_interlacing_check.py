import importlib.util
import pathlib
import unittest


path = pathlib.Path(__file__).resolve().parents[1] / "interlacing" / "check.py"
spec = importlib.util.spec_from_file_location("interlacing_check", path)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def fixture():
    def digest(number):
        return f"{number:064x}"

    anchor, dcac = [], []
    for i in range(8):
        pin = check.PIN if i == 0 else digest(100 + i)
        anchor.append({"seq": 293 + i, "hash": digest(200 + i),
                       "payload": {"digest": pin}})
        dcac.append({"seq": 2 + i, "hash": digest(300 + i),
                     "payload": {"digest": pin}})
    return ({"entries": anchor, "replay": {"verdict": "MATCH"}},
            {"entries": dcac}, {"verdict": "MATCH"},
            {"pairs": 659, "entries": 1588, "terminal_anchor": digest(500)})


class InterlacingCheckTest(unittest.TestCase):
    def test_advanced_and_current_tip(self):
        records = fixture()
        self.assertIn("HISTORICAL_PIN_TIP_ADVANCED", "\n".join(check.check(*records)))
        records[3]["terminal_anchor"] = check.PIN
        self.assertIn("PINNING_MATCH_CURRENT", "\n".join(check.check(*records)))

    def test_mismatch_and_unsubstantiated_advance(self):
        records = fixture()
        records[1]["entries"][1]["payload"]["digest"] = "a" * 64
        with self.assertRaises(ValueError):
            check.check(*records)
        records = fixture()
        records[3]["pairs"] = 658
        with self.assertRaises(ValueError):
            check.check(*records)

    def test_replay_and_cross_reference(self):
        records = fixture()
        records[2]["verdict"] = "NON_MATCH"
        with self.assertRaises(ValueError):
            check.check(*records)
        records = fixture()
        records[0]["entries"][0]["payload"]["back_reference"] = records[1]["entries"][-1]["hash"]
        with self.assertRaises(ValueError):
            check.check(*records)


if __name__ == "__main__":
    unittest.main()
