"""Tests for tools/triage.py."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import triage  # noqa: E402

RULES = triage.load_rules()
BASE = {"mains_powered": False, "lithium_cell": False, "swollen_or_hot": False,
        "child_safety_item": False, "medical": False, "battery_v": 3.0}


def decide(**changes):
    return triage.decide({**BASE, **changes}, RULES)


class TriageRules(unittest.TestCase):
    def test_rule1_mains(self):
        self.assertEqual(decide(mains_powered=True)[0], "DO NOT REPAIR")
        self.assertIn("mains", decide(mains_powered=True)[1])

    def test_rule2_medical(self):
        self.assertEqual(decide(medical=True)[0], "DO NOT REPAIR")

    def test_rule3_swollen_or_hot(self):
        result, reason = decide(swollen_or_hot=True)
        self.assertEqual(result, "DO NOT REPAIR")
        self.assertIn("move the item outside", reason)

    def test_rule4_lithium(self):
        result, reason = decide(lithium_cell=True)
        self.assertEqual(result, "REFER")
        self.assertIn("IEC 62133-2:2017+AMD1:2021", reason)
        self.assertIn("UL 2054:2021", reason)

    def test_rule5_voltage_above_six(self):
        self.assertEqual(decide(battery_v=6.1)[0], "REFER")
        self.assertEqual(decide(battery_v=6)[0], "REPAIR HERE")

    def test_rule6_child_safety(self):
        result, reason = decide(child_safety_item=True)
        self.assertEqual(result, "REFER")
        self.assertIn("ASTM F963-23", reason)

    def test_repair_here_text(self):
        self.assertEqual(decide(), ("REPAIR HERE", "battery 3.0 V, no mains, no lithium"))

    def test_first_match_wins(self):
        everything = dict(mains_powered=True, medical=True, swollen_or_hot=True,
                          lithium_cell=True, child_safety_item=True, battery_v=12.0)
        self.assertIn("mains", decide(**everything)[1])
        self.assertIn("medical", decide(**{**everything, "mains_powered": False})[1])
        self.assertIn("swollen", decide(**{**everything, "mains_powered": False, "medical": False})[1])

    def test_invalid_input_is_rejected(self):
        bad = [{k: v for k, v in BASE.items() if k != "medical"},
               {**BASE, "medical": "no"},
               {**BASE, "battery_v": "3"},
               {**BASE, "battery_v": True},
               {**BASE, "battery_v": -1},
               ["not", "an", "object"]]
        for answers in bad:
            self.assertIsNotNone(triage.validate(answers, RULES), answers)
        self.assertIsNone(triage.validate(BASE, RULES))


class TriageCli(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = triage.main([str(a) for a in args])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def test_sample_files_cover_every_branch(self):
        expected = {"mains": ("DO NOT REPAIR", 1), "medical": ("DO NOT REPAIR", 1),
                    "swollen": ("DO NOT REPAIR", 1), "lithium": ("REFER", 1),
                    "voltage": ("REFER", 1), "child": ("REFER", 1), "remote": ("REPAIR HERE", 0)}
        for name, (result, code) in expected.items():
            c, out, _ = self.run_cli("--answers", ROOT / "samples" / ("answers_%s.json" % name))
            self.assertEqual(c, code, name)
            self.assertTrue(out.startswith(result + " - "), name)

    def test_demo_line(self):
        _, out, _ = self.run_cli("--answers", ROOT / "samples" / "answers_remote.json")
        self.assertEqual(out.strip(), "REPAIR HERE - battery 3.0 V, no mains, no lithium")

    def test_usage_and_bad_files_exit_2(self):
        self.assertEqual(self.run_cli()[0], 2)
        self.assertEqual(self.run_cli("--answers", ROOT / "no-such-file.json")[0], 2)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.json"
            p.write_text("{not json", encoding="utf-8")
            self.assertEqual(self.run_cli("--answers", p)[0], 2)
            p.write_text(json.dumps({**BASE, "medical": "yes"}), encoding="utf-8")
            self.assertEqual(self.run_cli("--answers", p)[0], 2)


if __name__ == "__main__":
    unittest.main()
