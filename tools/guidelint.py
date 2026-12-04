"""Lint repair guides: safety step first, parts list complete, no mains work."""
import argparse
import csv
import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEYS = ["Title", "Doc-ID", "Revision", "Status", "Hazard-Class",
        "Max-Voltage-V", "Reviewed-By", "Reviewed-Date"]
HAZARDS = {"none", "hand-tools", "low-voltage-dc", "solder"}
SECTIONS = ["Purpose", "Safety", "Before you start", "Tools and parts", "Steps",
            "Check your work", "If it does not work", "Stop and refer", "References"]
CSV_HEADER = ["item_id", "name", "spec", "type", "qty", "safety_note"]
CSV_TYPES = {"tool", "part", "consumable"}
FORBIDDEN = ["mains", "120 V", "230 V", "240 V", "wall outlet", "power adapter",
             "charger", "microwave", "capacitor", "backfeed", "lithium", "LiPo", "swollen"]
CLAIMS = ["safe", "certified", "guaranteed", "compliant"]
STOP_PHRASES = ["smell of burning", "hot battery", "any part connected to mains"]
FIXED_LINES = ["Status: not reviewed by an experienced repairer",
               "Do not open anything that plugs into the wall."]
MAX_V = 6
MAX_WORDS = 25
MAX_GRADE = 8

FORBIDDEN_RE = re.compile(
    r"(?<![\w])(?:%s)s?(?![\w])" % "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in FORBIDDEN),
    re.I)
CLAIM_RE = re.compile(r"\b(?:%s)\b" % "|".join(CLAIMS), re.I)
NEGATION_RE = re.compile(r"\b(?:not|no|never|cannot|without|nor|unsafe)\b|n't", re.I)
CITE_RE = re.compile(r"\[(T-\d+)\]")
STEP_RE = re.compile(r"^\s*(\d+)\.\s+(.*\S)\s*$")
VOLT_RE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s?V\b")


class Doc:
    """One parsed markdown file: header keys, body lines, and sections."""

    def __init__(self, path, rel):
        self.rel = rel
        self.name = path.name
        lines = path.read_text(encoding="utf-8").splitlines()
        end = next((i for i, ln in enumerate(lines) if ln.strip() == "---"), None)
        self.header, self.has_header = {}, end is not None
        start = 0
        if end is not None:
            for ln in lines[:end]:
                m = re.match(r"^([A-Za-z-]+):\s*(.*)$", ln)
                if m:
                    self.header[m.group(1)] = m.group(2).strip()
            start = end + 1
        self.body = [(n + 1, lines[n]) for n in range(start, len(lines))]
        self.sections = []  # list of (name, heading line, [(lineno, text)])
        self.preamble = []
        for n, ln in self.body:
            m = re.match(r"^##\s+(.+?)\s*$", ln)
            if m:
                self.sections.append((m.group(1), n, []))
            elif self.sections:
                self.sections[-1][2].append((n, ln))
            else:
                self.preamble.append((n, ln))

    def section(self, name):
        return next((s for s in self.sections if s[0] == name), None)

    @property
    def is_guide(self):
        return re.match(r"^G\d\d-.*\.md$", self.name) is not None

    @property
    def guide_id(self):
        return self.name[:3]


def syllables(word):
    n = len(re.findall(r"[aeiouy]+", word.lower()))
    if word.lower().endswith("e") and not word.lower().endswith("le") and n > 1:
        n -= 1
    return max(n, 1)


def reading_grade(doc):
    """Flesch-Kincaid grade of the body text, skipping headings and cites."""
    words = sents = syls = 0
    for _, ln in doc.body:
        if ln.lstrip().startswith("#"):
            continue
        t = CITE_RE.sub("", ln)
        t = re.sub(r"^\s*(?:[-*]|\d+\.)\s+(?:\[[ x]\]\s+)?", "", t)
        for seg in re.split(r"[.!?]+", t):
            toks = re.findall(r"[A-Za-z']+", seg)
            if toks:
                sents += 1
                words += len(toks)
                syls += sum(syllables(w) for w in toks)
    if not words:
        return 0.0
    return round(0.39 * words / sents + 11.8 * syls / words - 15.59, 1)


def load_csv(path, add):
    """Return {item_id: line}; report CSV defects as GDE010."""
    rel = path.name
    if not path.exists():
        add(rel, 1, "GDE010", "error", "tools-and-parts.csv not found")
        return {}
    rows = list(csv.reader(path.read_text(encoding="utf-8").splitlines()))
    if not rows or rows[0] != CSV_HEADER:
        add(rel, 1, "GDE010", "error", "header must be " + ",".join(CSV_HEADER))
        return {}
    items, nums = {}, []
    for n, row in enumerate(rows[1:], start=2):
        if len(row) != len(CSV_HEADER):
            add(rel, n, "GDE010", "error", "row has %d fields, expected 6" % len(row))
            continue
        r = dict(zip(CSV_HEADER, row))
        m = re.match(r"^T-(\d{3})$", r["item_id"])
        if not m:
            add(rel, n, "GDE010", "error", "bad item_id '%s'" % r["item_id"])
            continue
        if r["item_id"] in items:
            add(rel, n, "GDE010", "error", "duplicate item_id " + r["item_id"])
        items.setdefault(r["item_id"], n)
        nums.append(int(m.group(1)))
        if not r["name"].strip():
            add(rel, n, "GDE010", "error", r["item_id"] + " has an empty name")
        if not r["safety_note"].strip():
            add(rel, n, "GDE010", "error", r["item_id"] + " has an empty safety_note")
        if not re.match(r"^[1-9]\d*$", r["qty"]):
            add(rel, n, "GDE010", "error", r["item_id"] + " has a bad qty '%s'" % r["qty"])
        if r["type"] not in CSV_TYPES:
            add(rel, n, "GDE010", "error", r["item_id"] + " has an unknown type '%s'" % r["type"])
    missing = sorted(set(range(1, max(nums, default=0) + 1)) - set(nums))
    if missing:
        add(rel, 1, "GDE010", "error", "gap in item ids: " + ", ".join("T-%03d" % m for m in missing))
    return items


def check_header(doc, add):
    h = doc.header
    if not doc.has_header:
        add(doc.rel, 1, "GDE001", "error", "no header block ended by ---")
    for k in KEYS:
        if not h.get(k):
            add(doc.rel, 1, "GDE001", "error", "header key missing or empty: " + k)
    if h.get("Status") and h["Status"] not in ("draft", "reviewed"):
        add(doc.rel, 1, "GDE001", "error", "Status must be draft or reviewed")
    if h.get("Hazard-Class") and h["Hazard-Class"] not in HAZARDS:
        add(doc.rel, 1, "GDE001", "error", "bad Hazard-Class '%s'" % h["Hazard-Class"])
    if h.get("Doc-ID") and not re.match(r"^RCG-\d\d$", h["Doc-ID"]):
        add(doc.rel, 1, "GDE001", "error", "Doc-ID must look like RCG-nn")
    volts = None
    if h.get("Max-Voltage-V"):
        try:
            volts = float(h["Max-Voltage-V"])
        except ValueError:
            add(doc.rel, 1, "GDE001", "error", "Max-Voltage-V is not a number")
    if volts is not None and volts > MAX_V:
        add(doc.rel, 1, "GDE012", "error", "Max-Voltage-V %g is above %d" % (volts, MAX_V))
    if h.get("Status") == "reviewed":
        who = h.get("Reviewed-By", "")
        try:
            datetime.date.fromisoformat(h.get("Reviewed-Date", ""))
            date_ok = True
        except ValueError:
            date_ok = False
        if not who or who.lower() == "none" or not date_ok:
            add(doc.rel, 1, "GDE002", "error", "Status reviewed needs a name and a YYYY-MM-DD date")


def check_text_rules(doc, add):
    """GDE011 forbidden words and GDE016 claim words."""
    stop = doc.section("Stop and refer")
    stop_lines = {n for n, _ in stop[2]} if stop else set()
    for n, ln in doc.body:
        in_stop = n in stop_lines
        if not in_stop and not ln.lstrip("- ").startswith("WARNING:"):
            for m in FORBIDDEN_RE.finditer(ln):
                add(doc.rel, n, "GDE011", "error", "forbidden word '%s'" % m.group(0))
        if not in_stop:
            for m in CLAIM_RE.finditer(ln):
                sentence = re.split(r"[.!?;]", ln[:m.start()])[-1]
                if not NEGATION_RE.search(sentence):
                    add(doc.rel, n, "GDE016", "error", "claim word '%s'" % m.group(0))


def check_guide(doc, csv_ids, verbs, add):
    names = [s[0] for s in doc.sections]
    missing = [s for s in SECTIONS if s not in names]
    for s in missing:
        add(doc.rel, 1, "GDE003", "error", "missing section: " + s)
    if not missing and [n for n in names if n in SECTIONS] != SECTIONS:
        add(doc.rel, 1, "GDE003", "error", "sections are out of order")
    safety = doc.section("Safety")
    if safety:
        first = next(((n, t) for n, t in safety[2] if t.strip()), None)
        if not first or not first[1].lstrip("- ").startswith(("WARNING:", "CAUTION:")):
            add(doc.rel, first[0] if first else safety[1], "GDE004", "error",
                "first line under Safety must start with WARNING: or CAUTION:")
    steps_sec = doc.section("Steps")
    steps = []
    if steps_sec:
        steps = [(n, int(m.group(1)), m.group(2)) for n, t in steps_sec[2]
                 for m in [STEP_RE.match(t)] if m]
        if not steps:
            add(doc.rel, steps_sec[1], "GDE005", "error", "no numbered steps")
        else:
            n0, _, t0 = steps[0]
            rest = re.sub(r"^Safety:\s*", "", t0)
            if not t0.startswith("Safety:") or len(rest.split()) < 3:
                add(doc.rel, n0, "GDE005", "error", "step 1 must start with Safety: and name an action")
            if [s[1] for s in steps] != list(range(1, len(steps) + 1)):
                add(doc.rel, n0, "GDE006", "error", "steps are not consecutive from 1")
        for n, _, t in steps:
            if len(t.split()) > MAX_WORDS:
                add(doc.rel, n, "GDE014", "error", "step has more than %d words" % MAX_WORDS)
            if re.search(r"\band then\b", t, re.I):
                add(doc.rel, n, "GDE014", "error", "step has two actions joined by 'and then'")
            first_word = re.match(r"[A-Za-z]+", re.sub(r"^Safety:\s*", "", t))
            if not first_word or first_word.group(0).lower() not in verbs:
                add(doc.rel, n, "GDE014", "warning", "step does not start with a listed verb")
            for m in VOLT_RE.finditer(t):
                if float(m.group(1)) > MAX_V:
                    add(doc.rel, n, "GDE012", "error", "step voltage %s V is above %d V" % (m.group(1), MAX_V))
    # parts: list and steps must agree
    parts_sec = doc.section("Tools and parts")
    if parts_sec and steps_sec:
        listed = {}
        for n, t in parts_sec[2]:
            for c in CITE_RE.findall(t):
                listed.setdefault(c, n)
        used = {}
        for n, t in steps_sec[2]:
            for c in CITE_RE.findall(t):
                used.setdefault(c, n)
        for c in sorted(set(listed) - set(used)):
            add(doc.rel, listed[c], "GDE009", "error", "%s is listed but no step uses it" % c)
        for c in sorted(set(used) - set(listed)):
            add(doc.rel, used[c], "GDE009", "error", "%s is used in a step but not listed" % c)
    # stop conditions
    stop = doc.section("Stop and refer")
    if stop:
        bullets = [t for _, t in stop[2] if re.match(r"^\s*[-*]\s+\S", t)]
        if len(bullets) < 3:
            add(doc.rel, stop[1], "GDE013", "error", "Stop and refer lists fewer than 3 conditions")
        text = " ".join(bullets).lower()
        for p in STOP_PHRASES:
            if p not in text:
                add(doc.rel, stop[1], "GDE013", "error", "Stop and refer lacks '%s'" % p)
    # cites must exist in the CSV
    for n, t in doc.body:
        for c in CITE_RE.findall(t):
            if c not in csv_ids:
                add(doc.rel, n, "GDE007", "error", "%s is not in tools-and-parts.csv" % c)


def triage_keys():
    return list(json.loads((HERE / "triage_rules.json").read_text(encoding="utf-8"))["keys"])


def lint(guides_dir, strict=False):
    """Return (findings, grades, files, cited). Finding = (file, line, id, severity, message)."""
    root = Path(guides_dir)
    findings = []

    def add(file, line, fid, sev, msg):
        if strict and sev == "warning":
            sev = "error"
        findings.append((file, line, fid, sev, msg))

    verbs = {v.strip().lower() for v in (HERE / "verbs.txt").read_text(encoding="utf-8").splitlines() if v.strip()}
    csv_path = root / "tools-and-parts.csv"
    csv_ids = load_csv(csv_path, add)
    docs = [Doc(p, p.relative_to(root).as_posix()) for p in sorted(root.rglob("*.md"))]
    grades, cited = {}, {}
    for doc in docs:
        check_header(doc, add)
        check_text_rules(doc, add)
        grades[doc.rel] = reading_grade(doc)
        if grades[doc.rel] > MAX_GRADE:
            add(doc.rel, 1, "GDE018", "warning", "reading grade %.1f is above %d" % (grades[doc.rel], MAX_GRADE))
        if doc.is_guide:
            check_guide(doc, csv_ids, verbs, add)
            for _, t in doc.body:
                for c in CITE_RE.findall(t):
                    cited.setdefault(c, []).append(doc.guide_id)
        if doc.name == "00-read-first.md":
            have = {t.strip() for _, t in doc.body}
            for fixed in FIXED_LINES:
                if fixed not in have:
                    add(doc.rel, 1, "GDE015", "error", "missing line: " + fixed)
        if doc.name == "01-triage.md":
            for k in triage_keys():
                if not any(re.match(r"^\s*-\s*\[[ x]\]\s*%s\b" % re.escape(k), t) for _, t in doc.body):
                    add(doc.rel, 1, "GDE017", "error", "no checklist line for key " + k)
    for item, line in sorted(csv_ids.items()):
        if item not in cited:
            add(csv_path.name, line, "GDE008", "error", "%s is cited in no guide" % item)
    nfiles = len(docs) + (1 if csv_path.exists() else 0)
    findings.sort(key=lambda f: (f[0], f[1], f[2]))
    return findings, grades, nfiles, cited, csv_path


def write_report(path, csv_path, cited):
    rows = list(csv.DictReader(csv_path.read_text(encoding="utf-8").splitlines())) if csv_path.exists() else []
    out = ["# Parts use", "", "| item_id | name | type | guides |", "|---|---|---|---|"]
    for r in rows:
        guides = ", ".join(sorted(set(cited.get(r["item_id"], [])))) or "none"
        out.append("| %s | %s | %s | %s |" % (r["item_id"], r["name"], r["type"], guides))
    Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="guidelint.py", description="Lint repair guides.")
    ap.add_argument("guides_dir")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    ap.add_argument("--report", metavar="FILE", help="write a part-to-guides table")
    args = ap.parse_args(argv)
    if not Path(args.guides_dir).is_dir():
        print("not a directory: " + args.guides_dir, file=sys.stderr)
        return 2
    findings, grades, nfiles, cited, csv_path = lint(args.guides_dir, args.strict)
    errors = sum(1 for f in findings if f[3] == "error")
    warnings = len(findings) - errors
    if args.report:
        write_report(args.report, csv_path, cited)
    if args.json:
        print(json.dumps({
            "files": nfiles, "errors": errors, "warnings": warnings, "readability": grades,
            "findings": [dict(zip(("file", "line", "id", "severity", "message"), f)) for f in findings],
        }, indent=2))
    else:
        for f in findings:
            print("%s:%d %s %s" % (f[0], f[1], f[2], f[4]))
        for name, g in grades.items():
            print("grade %s %.1f" % (name, g))
        print("files=%d findings=%d errors=%d warnings=%d" % (nfiles, len(findings), errors, warnings))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
