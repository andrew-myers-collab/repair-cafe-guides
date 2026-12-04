Title: Triage at the door
Doc-ID: RCG-01
Revision: 0.1
Status: draft
Hazard-Class: none
Max-Voltage-V: 0
Reviewed-By: none
Reviewed-Date: none
---
# Triage at the door

Do this for every item before a volunteer picks up a tool. The same rules are in tools/triage_rules.json. The command tools/triage.py applies them.

## Decision flow
Go down the list. Stop at the first rule that matches.
1. The item plugs into the wall, or it has a plug-in supply: DO NOT REPAIR.
2. The item is for medical use: DO NOT REPAIR.
3. The item is hot or has a puffed-up part: DO NOT REPAIR. Move it outside. Tell the host.
4. The item has a rechargeable pack: REFER.
5. The battery is above 6 V: REFER.
6. The item is a child safety item, such as a toy for a young child: REFER.
7. None of the above: REPAIR HERE. Choose the guide that fits the fault.

WARNING: Rule 1 covers chargers, kettles, power tools, and all items with a mains cord. Refuse them even if the visitor says that the fault is small.
WARNING: Rule 4 covers any lithium cell or pack, including e-bike and car packs. IEC 62133-2:2017+AMD1:2021 and UL 2054:2021 (3rd ed.) are the standards that listed lithium packs meet. This cafe makes no claim of meeting them.
WARNING: Rule 6 refers toys that fail the check in guide G05. ASTM F963-23 and 16 CFR part 1250 are the toy rules. This cafe makes no claim of compliance.

## Checklist
Answer each line with yes or no. Write the battery voltage in volts.
- [ ] mains_powered: Does the item plug into the wall or need a plug-in supply?
- [ ] lithium_cell: Does the item have a rechargeable pack or a coin cell?
- [ ] swollen_or_hot: Is any part puffed up, hot, leaking, or does it smell of burning?
- [ ] child_safety_item: Is it a toy or an item for a young child?
- [ ] medical: Is it a medical item?
- [ ] battery_v: What is the total battery voltage?

## Results
- REPAIR HERE: choose a guide from the list below.
- REFER: tell the owner to use a qualified repair service.
- DO NOT REPAIR: return the item to the owner. Do not touch it again.

## Guides
- G01 Headphone and cable plug repair (3.5 mm)
- G02 USB cable and connector inspection and cleaning
- G03 Battery contact cleaning and spring repair
- G04 Remote control contacts and buttons
- G05 Battery toy switch and wire check
- G06 Flashlight and LED lamp
- G07 Low-voltage speaker wire and terminal repair
- G08 Battery compartment cover repair
