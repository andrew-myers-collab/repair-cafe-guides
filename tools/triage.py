"""Triage an item at the door from a JSON answer file."""
import argparse
import json
import math
import sys
from pathlib import Path

RULES_FILE = Path(__file__).resolve().parent / "triage_rules.json"


def load_rules(path=RULES_FILE):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate(answers, rules):
    """Return an error text, or None when the answers are valid."""
    if not isinstance(answers, dict):
        return "answer file must hold a JSON object"
    for key, kind in rules["keys"].items():
        if key not in answers:
            return "missing key: " + key
        v = answers[key]
        if kind == "bool" and type(v) is not bool:
            return "key %s must be true or false" % key
        if kind == "number" and (type(v) not in (int, float) or not math.isfinite(v) or v < 0):
            return "key %s must be a number of 0 or more" % key
    return None


def decide(answers, rules):
    """Return (result, reason). The first matching rule wins."""
    for r in rules["rules"]:
        v = answers[r["key"]]
        if (r["test"] == "true" and v is True) or (r["test"] == "above" and v > r["value"]):
            return r["result"], r["reason"]
    return rules["repair_result"], "battery %s V, no mains, no lithium" % float(answers["battery_v"])


def main(argv=None):
    ap = argparse.ArgumentParser(prog="triage.py", description="Triage an item from an answer file.")
    ap.add_argument("--answers", required=True, help="JSON answer file")
    ap.add_argument("--rules", default=str(RULES_FILE), help="rules file (default: triage_rules.json)")
    args = ap.parse_args(argv)
    try:
        rules = load_rules(args.rules)
        answers = json.loads(Path(args.answers).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read input: %s" % e, file=sys.stderr)
        return 2
    err = validate(answers, rules)
    if err:
        print("invalid answers: " + err, file=sys.stderr)
        return 2
    result, reason = decide(answers, rules)
    print("%s - %s" % (result, reason))
    return 0 if result == rules["repair_result"] else 1


if __name__ == "__main__":
    sys.exit(main())
