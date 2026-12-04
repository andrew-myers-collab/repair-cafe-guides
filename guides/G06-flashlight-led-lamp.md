Title: Flashlight and LED lamp (battery only) bulb, switch, and contacts
Doc-ID: RCG-16
Revision: 0.1
Status: draft
Hazard-Class: low-voltage-dc
Max-Voltage-V: 6
Reviewed-By: none
Reviewed-Date: none
---
# G06 Flashlight and LED lamp (battery only)

## Purpose
Fix a flashlight or small LED lamp that does not light. Check the contacts, the switch, and the bulb. The lamp must use plain cells, four or fewer.

## Safety
WARNING: Do not open anything that plugs into the wall.
WARNING: A bulb can be hot after use. Wait until it is cool before you touch it.
WARNING: Do not look into a bright lamp at close range.
WARNING: Alcohol burns easily. Keep it away from heat and let it dry fully.

## Before you start
- Run the triage in 01-triage.md. The result must be REPAIR HERE.
- Try new cells first. Many lamps only need new cells.
- If the lamp is an LED type, skip steps 9 and 10. You cannot replace an LED here.

## Tools and parts
- [T-001] Eye protection
- [T-011] Multimeter
- [T-012] Cotton swabs
- [T-013] Isopropyl alcohol
- [T-017] Magnifier
- [T-019] Known-good AA cells
- [T-020] Replacement bulb

## Steps
1. Safety: Remove the cells from the lamp.
2. Put on eye protection [T-001].
3. Loosen the lamp head by hand.
4. Look at the contacts and the spring with the magnifier [T-017].
5. Apply two drops of alcohol [T-013] to a cotton swab [T-012].
6. Wipe the contacts and the spring with the swab.
7. Wait two minutes for the contacts to dry.
8. Set the multimeter [T-011] to the continuity setting.
9. Read the rating printed on the old bulb.
10. Replace a bulb with a broken wire inside with a new bulb [T-020] of the same rating.
11. Touch one probe to the tail spring and one to the head contact, with the switch on.
12. Check that the meter beeps.
13. Tighten the lamp head by hand.
14. Insert known-good cells [T-019].
15. Press the switch to test the light.

## Check your work
- The meter beeps with the switch on and the cells out.
- The lamp lights when you press the switch.
- The head is tight and does not wobble.

## If it does not work
- No beep: the switch or a spring is broken, so refer the lamp.
- Beep but no light: the LED or the bulb is bad.
- The light blinks: clean the contacts again.
- Tell the owner that the repair did not work.

## Stop and refer
- Smell of burning.
- Hot battery.
- Any part connected to mains.
- Lamp with a built-in rechargeable pack or a lithium cell.
- Lamp with a cracked lens or a swollen cell.

## References
- 01-triage.md
- tools-and-parts.csv
- No outside document gives the rules in this guide.
