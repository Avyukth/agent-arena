#!/usr/bin/env python3
"""colouraudit.py — apply a recipe's colour rules to every part name and print the verdict.

The build prints a tally like `colours {'#5b6e9a': 48, '#a8323c': 44}`. That tells you the rules
fired; it does not tell you they fired CORRECTLY. Trap 2 in the orders — "bronch" matching
bronchopulmonary_segment and colouring 49 of 67 parts as airway — produced a perfectly plausible
tally too.

For vasculature the convention follows the BLOOD, not the vessel name, so the four parts that
break the naive rule are exactly the ones a count cannot show:
  pulmonary veins  -> red  (oxygenated, though veins)
  pulmonary artery -> blue (deoxygenated, though an artery)
  pulmonary trunk  -> blue (the main pulmonary artery)
  coronary sinus   -> blue (a vein, despite the name)

Run: python3 tools/blender/colouraudit.py <organ> [parts.txt]   (reads recipes/<organ>.json)
where parts.txt is one part name per line (from inspect/dump). With no file it reads stdin.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RECIPE_DIR = os.path.join(HERE, "recipes")

# Parts whose correct colour is NOT what the plain artery/vein reading of the name implies.
# Checked explicitly so a future rule reorder that breaks one of them fails loudly here.
EXPECTED = {
    "vasculature": {
        "pulmonary_vein": "#a8323c",
        "pulmonary_artery": "#5b6e9a",
        "pulmonary_trunk": "#5b6e9a",
        "coronary_sinus": "#5b6e9a",
    }
}


def pick_color(name, rules):
    """Same resolution order as convert.py: first pattern found in the lowercased name wins."""
    low = name.lower()
    for pattern, hexcolor in rules:
        if pattern != "default" and pattern in low:
            return hexcolor, pattern
    for pattern, hexcolor in rules:
        if pattern == "default":
            return hexcolor, "default"
    return "#cccccc", "none"


def main(organ, lines):
    recipe = json.load(open(os.path.join(RECIPE_DIR, f"{organ}.json")))
    rules = [tuple(c) for c in recipe["colors"]]
    inc = recipe.get("include")
    exc = recipe.get("exclude", [])

    kept, dropped = [], []
    for raw in lines:
        name = raw.strip()
        if not name:
            continue
        low = name.lower()
        if inc and not any(p in low for p in inc):
            dropped.append(name)
            continue
        if exc and any(p in low for p in exc):
            dropped.append(name)
            continue
        kept.append(name)

    by_colour = {}
    verdicts = []
    for name in kept:
        colour, pattern = pick_color(name, rules)
        by_colour.setdefault(colour, []).append(name)
        verdicts.append((name, colour, pattern))

    print(f"== {organ}: {len(kept)} parts kept, {len(dropped)} excluded")
    for colour, names in sorted(by_colour.items(), key=lambda kv: -len(kv[1])):
        print(f"   {colour}: {len(names)} parts")

    print("\n-- exceptions to the naive artery=red / vein=blue reading --")
    failures = 0
    for key, want in EXPECTED.get(organ, {}).items():
        hits = [(n, c, p) for (n, c, p) in verdicts if key in n.lower()]
        if not hits:
            print(f"   {key}: NO PARTS MATCHED — rule is dead or the model renamed them")
            failures += 1
            continue
        for name, colour, pattern in hits:
            ok = colour == want
            failures += 0 if ok else 1
            mark = "ok " if ok else "BAD"
            print(f"   {mark} {name}: {colour} via '{pattern}' (want {want})")

    fell_through = [(n, c) for (n, c, p) in verdicts if p == "default"]
    if fell_through:
        print(f"\n-- {len(fell_through)} parts hit the DEFAULT rule; each is an unclassified "
              f"guess, check them --")
        for name, colour in fell_through:
            print(f"   {name} -> {colour}")

    print(f"\n{'PASS' if failures == 0 else f'FAIL: {failures} wrong'}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    organ = sys.argv[1]
    src = open(sys.argv[2]) if len(sys.argv) > 2 else sys.stdin
    sys.exit(main(organ, src.readlines()))
