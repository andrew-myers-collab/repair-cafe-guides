"""Tests for tools/guidelint.py."""
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import guidelint  # noqa: E402

GUIDES = ROOT / "guides"
G01 = "G01-headphone-cable-plug.md"
G05 = "G05-battery-toy-switch-wire.md"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.dir = self.tmp / "guides"
        shutil.copytree(GUIDES, self.dir)

    def edit(self, name, old, new, count=1):
        p = self.dir / name
        text = p.read_text(encoding="utf-8")
        self.assertIn(old, text)
        p.write_text(text.replace(old, new, count), encoding="utf-8")

    def lint(self, strict=False):
        return guidelint.lint(self.dir, strict)[0]

    def ids(self, strict=False):
        return {f[2] for f in self.lint(strict)}

    def sev(self, fid):
        return {f[3] for f in self.lint() if f[2] == fid}

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = guidelint.main([str(a) for a in args])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()


class RealGuides(Base):
    def test_real_guides_have_zero_errors(self):
        code, out, _ = self.run_cli(GUIDES)
        self.assertEqual(code, 0)
        self.assertIn("files=12 findings=0 errors=0 warnings=0", out)

    def test_eight_guides_and_triage_exist(self):
        names = sorted(p.name for p in GUIDES.glob("G0?-*.md"))
        self.assertEqual(len(names), 8)
        self.assertTrue((GUIDES / "01-triage.md").exists())
        self.assertTrue((GUIDES / "signs" / "safety-sign.md").exists())

    def test_each_guide_has_8_to_16_steps(self):
        for p in GUIDES.glob("G0?-*.md"):
            doc = guidelint.Doc(p, p.name)
            n = sum(1 for _, t in doc.section("Steps")[2] if guidelint.STEP_RE.match(t))
            self.assertTrue(8 <= n <= 16, "%s has %d steps" % (p.name, n))

    def test_verb_list_has_40_words(self):
        words = [w for w in (ROOT / "tools" / "verbs.txt").read_text().split() if w]
        self.assertEqual(len(words), 40)

    def test_no_guide_is_set_to_reviewed(self):
        for p in GUIDES.rglob("*.md"):
            self.assertIn("Status: draft", p.read_text(encoding="utf-8"), p.name)


class HeaderAndSections(Base):
    def test_missing_header_key(self):
        self.edit(G01, "Revision: 0.1\n", "")
        self.assertIn("GDE001", self.ids())

    def test_empty_header_key(self):
        self.edit(G01, "Hazard-Class: solder", "Hazard-Class:")
        self.assertIn("GDE001", self.ids())

    def test_reviewed_without_name(self):
        self.edit(G01, "Status: draft", "Status: reviewed")
        self.assertIn("GDE002", self.ids())

    def test_reviewed_with_name_and_date_is_clean(self):
        self.edit(G01, "Status: draft", "Status: reviewed")
        self.edit(G01, "Reviewed-By: none", "Reviewed-By: Demo Reviewer")
        self.edit(G01, "Reviewed-Date: none", "Reviewed-Date: 2026-01-31")
        self.assertNotIn("GDE002", self.ids())

    def test_reviewed_with_bad_date(self):
        self.edit(G01, "Status: draft", "Status: reviewed")
        self.edit(G01, "Reviewed-By: none", "Reviewed-By: Demo Reviewer")
        self.edit(G01, "Reviewed-Date: none", "Reviewed-Date: 2026-13-45")
        self.assertIn("GDE002", self.ids())

    def test_missing_section(self):
        self.edit(G01, "## Check your work\n", "")
        self.assertIn("GDE003", self.ids())

    def test_sections_out_of_order(self):
        self.edit(G01, "## Check your work", "## TMP")
        self.edit(G01, "## If it does not work", "## Check your work")
        self.edit(G01, "## TMP", "## If it does not work")
        self.assertIn("GDE003", self.ids())


class SafetyFirst(Base):
    def test_safety_must_start_with_warning(self):
        self.edit(G01, "## Safety\nWARNING:", "## Safety\nNote:")
        self.assertIn("GDE004", self.ids())

    def test_safety_may_start_with_caution(self):
        self.edit(G01, "## Safety\nWARNING:", "## Safety\nCAUTION:")
        self.assertNotIn("GDE004", self.ids())

    def test_step_one_must_start_with_safety(self):
        self.edit(G01, "1. Safety: Put on", "1. Put on")
        self.assertIn("GDE005", self.ids())

    def test_step_one_must_name_an_action(self):
        self.edit(G01, "1. Safety: Put on eye protection [T-001].", "1. Safety: Wait.")
        self.assertIn("GDE005", self.ids())

    def test_steps_not_consecutive(self):
        self.edit(G01, "\n3. Cut off", "\n4. Cut off")
        self.assertIn("GDE006", self.ids())


class PartsBothWays(Base):
    def test_cited_item_not_in_csv(self):
        self.edit(G01, "- [T-001] Eye protection\n", "- [T-001] Eye protection\n- [T-099] Extra\n")
        self.edit(G01, "magnifier [T-017].", "magnifier [T-017] [T-099].")
        self.assertIn("GDE007", self.ids())

    def test_csv_item_cited_nowhere(self):
        with (self.dir / "tools-and-parts.csv").open("a", encoding="utf-8") as f:
            f.write("T-034,Spare,none,tool,1,Keep clear\n")
        self.assertIn("GDE008", self.ids())

    def test_listed_item_not_used_in_steps(self):
        self.edit(G01, "- [T-017] Magnifier\n", "- [T-017] Magnifier\n- [T-004] Screwdriver set\n")
        self.assertIn("GDE009", self.ids())

    def test_step_item_not_in_list(self):
        self.edit(G01, "- [T-017] Magnifier\n", "")
        self.assertIn("GDE009", self.ids())

    def test_csv_duplicate_and_gap(self):
        self.edit("tools-and-parts.csv", "T-005,", "T-004,")
        msgs = " ".join(f[4] for f in self.lint() if f[2] == "GDE010")
        self.assertIn("duplicate", msgs)
        self.assertIn("gap", msgs)

    def test_csv_field_defects(self):
        self.edit("tools-and-parts.csv", "tool,1,Wear when you cut or scrape or glue or solder", "gadget,0,")
        msgs = " ".join(f[4] for f in self.lint() if f[2] == "GDE010")
        for word in ("safety_note", "qty", "type"):
            self.assertIn(word, msgs)

    def test_csv_bad_header(self):
        self.edit("tools-and-parts.csv", "item_id,name", "id,name")
        self.assertIn("GDE010", self.ids())


class ForbiddenAndVoltage(Base):
    def test_forbidden_word_in_step(self):
        self.edit(G01, "no battery or power source.", "no charger.")
        self.assertIn("GDE011", self.ids())

    def test_every_forbidden_word_is_caught(self):
        for word in guidelint.FORBIDDEN:
            self.edit(G01, "Clear the table and keep it dry.", "Clear the table about %s." % word)
            self.assertIn("GDE011", self.ids(), word)
            self.edit(G01, "Clear the table about %s." % word, "Clear the table and keep it dry.")

    def test_forbidden_word_allowed_in_warning_line(self):
        self.edit(G01, "WARNING: Do not open anything that plugs into the wall.",
                  "WARNING: Do not open anything with mains power or a charger.")
        self.assertNotIn("GDE011", self.ids())

    def test_forbidden_word_allowed_in_stop_and_refer(self):
        self.edit(G01, "- Cable with a cracked", "- Lithium pack or swollen cell.\n- Cable with a cracked")
        self.assertNotIn("GDE011", self.ids())

    def test_header_voltage_above_limit(self):
        self.edit(G01, "Max-Voltage-V: 3", "Max-Voltage-V: 12")
        self.assertIn("GDE012", self.ids())

    def test_step_voltage_above_limit(self):
        self.edit(G05, "uses 4.5 V or less.", "uses 9 V or less.")
        self.assertIn("GDE012", self.ids())


class StopConditions(Base):
    def test_fewer_than_three_conditions(self):
        text = (self.dir / G01).read_text(encoding="utf-8")
        head, tail = text.split("## Stop and refer\n")
        _, refs = tail.split("## References")
        (self.dir / G01).write_text(head + "## Stop and refer\n- Smell of burning.\n\n## References" + refs,
                                    encoding="utf-8")
        msgs = " ".join(f[4] for f in self.lint() if f[2] == "GDE013")
        self.assertIn("fewer than 3", msgs)

    def test_required_phrase_missing(self):
        self.edit(G01, "- Any part connected to mains.\n", "")
        msgs = " ".join(f[4] for f in self.lint() if f[2] == "GDE013")
        self.assertIn("any part connected to mains", msgs)


class StepLength(Base):
    def test_step_over_25_words(self):
        self.edit(G01, "7. Twist the strands of each wire tip tight.",
                  "7. Twist the strands of each wire tip tight " + "again " * 20 + ".")
        self.assertIn("GDE014", self.ids())

    def test_step_with_and_then(self):
        self.edit(G01, "15. Tighten the sleeve by hand.", "15. Tighten the sleeve by hand and then test it.")
        self.assertEqual(self.sev("GDE014"), {"error"})

    def test_step_without_listed_verb_is_warning(self):
        self.edit(G01, "15. Tighten the sleeve by hand.", "15. Sleeve must be tight.")
        self.assertEqual(self.sev("GDE014"), {"warning"})


class FixedLinesAndClaims(Base):
    def test_read_first_lacks_status_line(self):
        self.edit("00-read-first.md", "Status: not reviewed by an experienced repairer\n", "")
        self.assertIn("GDE015", self.ids())

    def test_read_first_lacks_wall_line(self):
        self.edit("00-read-first.md", "Do not open anything that plugs into the wall.\n", "")
        self.assertIn("GDE015", self.ids())

    def test_claim_word_flagged(self):
        self.edit(G01, "Clear the table and keep it dry.", "The repair is safe and certified.")
        self.assertIn("GDE016", self.ids())

    def test_claim_word_allowed_in_negation(self):
        self.edit(G01, "Clear the table and keep it dry.", "Do not say that the repair is safe.")
        self.assertNotIn("GDE016", self.ids())

    def test_triage_lacks_checklist_line(self):
        self.edit("01-triage.md", "- [ ] medical:", "- [ ] other:")
        self.assertIn("GDE017", self.ids())


class Readability(Base):
    def test_grade_is_reported_per_file(self):
        code, out, _ = self.run_cli(GUIDES)
        for p in GUIDES.rglob("*.md"):
            self.assertIn("grade %s " % p.relative_to(GUIDES).as_posix(), out)

    def test_hard_text_gives_warning(self):
        hard = ("Notwithstanding considerable environmental complications, "
                "instrumentation recalibration necessitates comprehensive documentation "
                "before reconnection of electromechanical subassemblies is attempted.")
        self.edit(G01, "Clear the table and keep it dry.", "\n".join([hard] * 12))
        self.assertEqual(self.sev("GDE018"), {"warning"})


class Cli(Base):
    def test_exit_codes(self):
        self.assertEqual(self.run_cli(self.dir)[0], 0)
        self.edit(G01, "1. Safety: Put on", "1. Put on")
        self.assertEqual(self.run_cli(self.dir)[0], 1)
        self.assertEqual(self.run_cli()[0], 2)
        self.assertEqual(self.run_cli(self.tmp / "missing")[0], 2)

    def test_json_output(self):
        self.edit(G01, "1. Safety: Put on", "1. Put on")
        code, out, _ = self.run_cli(self.dir, "--json")
        data = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(data["files"], 12)
        self.assertEqual(data["errors"], 1)
        self.assertEqual(data["findings"][0]["id"], "GDE005")
        self.assertIn(G01, data["readability"])

    def test_strict_turns_warning_into_error(self):
        self.edit(G01, "15. Tighten the sleeve by hand.", "15. Sleeve must be tight.")
        self.assertEqual(self.run_cli(self.dir)[0], 0)
        code, out, _ = self.run_cli(self.dir, "--strict")
        self.assertEqual(code, 1)
        self.assertIn("errors=1 warnings=0", out)

    def test_report_table(self):
        rep = self.tmp / "parts-use.md"
        code, _, _ = self.run_cli(self.dir, "--report", rep)
        self.assertEqual(code, 0)
        text = rep.read_text(encoding="utf-8")
        self.assertIn("| item_id | name | type | guides |", text)
        self.assertIn("| T-001 | Eye protection | tool |", text)
        self.assertIn("G01", text.split("T-010")[1].splitlines()[0])
        self.assertEqual(text.count("\n| T-"), 33)


class BadSamples(unittest.TestCase):
    """Each sample in samples/bad holds one planted defect."""


def _make(fid):
    def test(self):
        findings = guidelint.lint(ROOT / "samples" / "bad" / fid)[0]
        errors = {f[2] for f in findings if f[3] == "error"}
        self.assertEqual(errors, {fid})
    return test


for _fid in ["GDE003", "GDE004", "GDE005", "GDE007", "GDE008",
             "GDE011", "GDE012", "GDE013", "GDE014", "GDE015"]:
    setattr(BadSamples, "test_sample_" + _fid, _make(_fid))


if __name__ == "__main__":
    unittest.main()
