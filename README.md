DRAFT. Not reviewed by an experienced repairer. Do not open anything that plugs into the wall.

# repair-cafe-guides

[![ci](https://github.com/andrew-myers-collab/repair-cafe-guides/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/repair-cafe-guides/actions/workflows/ci.yml)

A repair cafe needs short guides that a volunteer can follow and a visitor can read. This repository holds a triage guide, eight repair guides for battery-powered and low-voltage items, a tools-and-parts master list, a visitor sign, and a Python linter. The linter checks that the safety step comes first, that each parts list is complete, and that no guide tells a reader to open mains-powered equipment. The guides are a draft. A person with repair and electronics experience must review them before anyone uses them at an event.

## Quick start

Python 3.12 or later. No dependencies.

```
python tools/guidelint.py guides --report parts-use.md
python tools/triage.py --answers samples/answers_remote.json
python -m unittest discover -s tests
```

## Triage

`tools/triage.py` reads a JSON answer file and applies the rules in `tools/triage_rules.json`. The first match wins. Exit code 0 means repair, 1 means refer or do not repair, 2 means bad input.

| Order | Answer | Result |
|---|---|---|
| 1 | `mains_powered` is true | DO NOT REPAIR |
| 2 | `medical` is true | DO NOT REPAIR |
| 3 | `swollen_or_hot` is true | DO NOT REPAIR (stop, move the item outside) |
| 4 | `lithium_cell` is true | REFER |
| 5 | `battery_v` is above 6 | REFER |
| 6 | `child_safety_item` is true | REFER |
| 7 | none of the above | REPAIR HERE |

## Guides

| ID | Guide | Hazard class | Max V |
|---|---|---|---|
| G01 | Headphone and cable plug repair (3.5 mm) | solder | 3 |
| G02 | USB cable and connector inspection and cleaning | hand-tools | 5 |
| G03 | Battery contact cleaning and spring repair (AA, AAA) | low-voltage-dc | 6 |
| G04 | Remote control contacts and buttons | low-voltage-dc | 3 |
| G05 | Battery toy switch and wire check | solder | 4.5 |
| G06 | Flashlight and LED lamp (battery only) | low-voltage-dc | 6 |
| G07 | Low-voltage speaker wire and terminal repair | hand-tools | 6 |
| G08 | Battery compartment cover repair | hand-tools | 6 |

Other files in `guides/`: `00-read-first.md`, `01-triage.md` (decision flow and checklist), `tools-and-parts.csv`, `signs/safety-sign.md`.

## What the linter checks

`python tools/guidelint.py <guides_dir> [--json] [--strict] [--report FILE]`. Exit 0 means no errors, 1 means errors, 2 means bad usage. `--strict` counts warnings as errors. `--report` writes a table of each item and the guides that use it. The file count is every `.md` file under the folder plus the CSV file.

| ID | Check |
|---|---|
| GDE001, 002 | Header keys are present. A `reviewed` status has a name and a date. |
| GDE003 | The nine sections are present and in order. |
| GDE004 | The first line under `Safety` starts with `WARNING:` or `CAUTION:`. |
| GDE005, 006 | Step 1 starts with `Safety:` and names an action. Steps count up from 1. |
| GDE007, 008 | Each `[T-nnn]` is in the CSV. Each CSV item is cited in a guide. |
| GDE009 | The `Tools and parts` list and the steps name the same items. |
| GDE010 | The CSV has the right header, no duplicate, no gap, a safety note, a good quantity, and a known type. |
| GDE011 | Forbidden words appear only in a `WARNING:` line or in `Stop and refer`. |
| GDE012 | No voltage above 6 V in the header or in a step. |
| GDE013 | `Stop and refer` has 3 or more conditions, including the 3 required ones. |
| GDE014 | A step has at most 25 words and no `and then`. Warning if it does not start with a listed verb. |
| GDE015 | `00-read-first.md` has the two fixed lines. |
| GDE016 | A claim word (`safe`, `certified`, `guaranteed`, `compliant`) appears only in a negation or in `Stop and refer`. |
| GDE017 | `01-triage.md` has one checklist line per answer key. |
| GDE018 | Warning if the reading level is above grade 8. The score is printed per file. |

## Sample output

```
$ python tools/guidelint.py guides --report parts-use.md
grade 00-read-first.md 3.1
grade 01-triage.md 3.9
grade G01-headphone-cable-plug.md 2.4
...
grade signs/safety-sign.md 5.0
files=12 findings=0 errors=0 warnings=0

$ python tools/guidelint.py samples/bad/GDE004
G01-headphone-cable-plug.md:16 GDE004 first line under Safety must start with WARNING: or CAUTION:
grade G01-headphone-cable-plug.md 2.4
files=2 findings=1 errors=1 warnings=0

$ python tools/triage.py --answers samples/answers_remote.json
REPAIR HERE - battery 3.0 V, no mains, no lithium
```

`samples/bad/` holds ten one-defect folders, one for each of GDE003, 004, 005, 007, 008, 011, 012, 013, 014, and 015. Each folder gives only its own error.

## Design notes

- The linter and the triage command use only the standard library.
- The triage rules live in `tools/triage_rules.json`, so a reviewer can read and change them without code.
- The imperative verb list for GDE014 lives in `tools/verbs.txt`.
- Reading grade is the Flesch-Kincaid formula with a vowel-group syllable count. It skips headings and `[T-nnn]` tags. Each list line counts as a sentence.
- A guide is a file named `Gnn-*.md`. Only guides get the section, step, parts, and stop-condition checks.
- Every document header says `Status: draft`. The linter accepts `reviewed` only with a name and a date. No document is set to reviewed.
- A tool or part must be cited as `[T-nnn]` in both the `Tools and parts` list and a step.

## Limits

- The guides are not reviewed. The linter checks form, not whether a repair is correct or whether a reader will understand it.
- No guide claims that a repaired item is safe, certified, or compliant.
- Out of scope: any item that plugs into the wall, chargers, adapters, lithium packs, microwave ovens, tube displays, mains plug or cord repair, soldering on a live circuit, medical items, car and e-bike batteries.
- ASTM F963-23 and 16 CFR part 1250 (toys) are named only as a reason to refer a child item. IEC 62133-2:2017+AMD1:2021 and UL 2054:2021 (3rd ed.) are named only as the reason to refuse lithium work. The repository makes no claim of meeting them.
- The word lists in the linter are simple text matches. They do not catch a hazard that is written in other words.
- The 6 V limit, the soldering steps, the tool list, and the visitor sign need review by an electronics instructor.

All data is synthetic.
