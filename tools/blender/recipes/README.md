# Organ build recipes

One file per organ: `<organ>.json`. `convert.py <organ>` reads `recipes/<organ>.json`.

Recipes were originally one shared `organs.json`. With several agents building organs in
parallel that made every one of them edit the same file, so it is split per organ. **Edit only
your own organ's file.**

```jsonc
{
  "src": "VH_M_Liver.glb",          // one filename, or a list -- see below
  "budget": 9000,                   // triangles after decimation (exporter triangulates)
  "include": ["gyrus", "cerebell"], // optional: keep only parts whose name contains one of these
  "exclude": ["bronchial_cartilage"], // optional: drop parts whose name contains one of these
  "colors": [                       // ordered; first substring found in the lowercased part name wins
    ["gallbladder", "#4f7a3f"],
    ["default",     "#8c4a3f"]
  ]
}
```

## `src` may be a list

Several organs are anatomically more than one reference model — digestive is small plus large
intestine, nervous is brain plus spinal cord, immune is spleen plus thymus plus nodes. Every HRA
model is registered to the **same body frame**, so importing them together already places them
correctly relative to one another. Do not add offsets to "line them up"; they are already lined
up, and moving one breaks the registration.

## Two traps that have already cost time

1. **Colour patterns match too broadly.** `"bronch"` also matches `bronchopulmonary_segment`,
   which is lung *parenchyma*, not airway — it mis-coloured 49 of 67 parts. Put specific rules
   before general ones, and read the `colours {...}` tally the build prints.
2. **Budget goes where the triangles are, not where the interest is.** The lung airway tree was
   ~250k of 288k triangles, so a global decimate starved the lobes and left them faceted. Run
   `inspect.py` and look at the part histogram before choosing a budget or an exclude list.

## Verify, always

```bash
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" --background --python tools/blender/convert.py    -- <organ> assets/organs
"$BLENDER" --background --python tools/blender/preview.py    -- assets/organs/<organ>.glb /tmp/<organ>.png 3
"$BLENDER" --background --python tools/blender/preview.py    -- assets/organs/<organ>.glb /tmp/<organ>-vc.png 1 vertex
"$BLENDER" --background --python tools/blender/checkcolor.py -- assets/organs/<organ>.glb
```

A clean export log is not evidence — it reported success on two hearts that rendered as
potatoes. Render it, look at it, fix it, repeat. The bar is the naming test: hide the labels,
and someone who has seen a biology textbook must be able to name it.
