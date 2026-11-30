# Visual Continuity Bible — [Project name]

The world's fixed facts. Anything not on the LOCKED or VARIABLE list is a gap; the generation
operator will fill it, differently each time.

## Project

| Property | Value |
|---|---|
| Aspect ratio | 16:9 |
| Rendering treatment | [photographic / illustrated / etc.] |
| Target duration | [x]s |

## Characters

### CHAR_A — [name or role]

**Canonical identity** (keep to ~50 words; strong anchors beat exhaustive portraits)

> [Age range, face shape, brow, jaw, hair length/texture/colour/parting, facial hair, skin
> tone, glasses, one memorable asymmetry.]

**Reference assignment:** [IDENTITY_REFERENCE = approved panel PNL___ / none yet — this panel
defines the canon: PNL___]

| Property | State | Scenes |
|---|---|---|
| Wardrobe W1 | [garments, layering, colours, fit] | SC01–SC02 |
| Wardrobe W2 | [what changed and where] | SC03– |
| Hair / grooming | [as worn; any change] | all |
| Accessories | [watch, ring, lanyard, glasses — side and hand] | all |
| Wear state | [clean → dusty at SC02-S060 → wet at SC03-S010] | progressive, monotonic |

Repeat per character.

## Props

### PROP_[NAME]

| Property | Value |
|---|---|
| Description | [material, colour, size relative to a hand] |
| Orientation convention | [label toward camera / edge-on / etc.] |
| States | [sealed → opened at SC01-S070; clean throughout] |
| Default hand | [right] |
| Appears in | SC01-S030, SC01-S060, SC01-S070 |

## Product

| Property | Value |
|---|---|
| Form and finish | |
| Colour (name and value) | |
| Badging / markings | |
| Features that must read | |
| Features that must not be invented | |
| Reference | PRODUCT_REFERENCE = [source] |

## Vehicles

### VEHICLE_A

| Property | Value |
|---|---|
| Model / body style | |
| Colour and finish | |
| Wheels and trim | |
| Condition | [clean / dust film / wet] |
| Camera-facing side per scene | SC02: driver's side; SC03: front three-quarter |
| Orientation per scene | SC02: nose toward frame right |
| Travel direction | SC02: frame left → frame right, held throughout |
| Lights / doors | |

## Locations

### LOC_[NAME]

| Property | Value |
|---|---|
| Space shape | [dimensions and layout in a sentence] |
| Architectural anchors | [doors, windows, columns, stairs — with positions] |
| Materials | [floor, walls, ceiling] |
| Furniture placement | [fixed relationships] |
| Visible through openings | |
| Fixed relationships | [e.g. "the desk is always between the door and the window"] |

## Light and time

| Scene | Time of day | Weather | Motivated source | Key direction | Quality |
|---|---|---|---|---|---|
| SC01 | | | | camera-left | soft, directional |

How the light changes across the piece: [one sentence — light that never changes makes a film
feel like a catalogue].

## Colour and material language

- **Palette relationships:** [protagonist / environment / collision]
- **Surface behaviour:** [matte concrete, brushed metal, worn leather — what the materials do
  with light]

## Motifs

| Motif | Shots |
|---|---|
| | |

## Screen-direction and axis rules

| Axis | Defined by | Approved side | Screen assignments | Crossings |
|---|---|---|---|---|
| AXIS_SC01_A | CHAR_A ↔ CHAR_B across the desk | A-side (window wall) | CHAR_A frame left facing right; CHAR_B frame right facing left | none |

## LOCKED — must be identical wherever visible

- [CHAR_A face, hair, and W1 wardrobe]
- [VEHICLE_A model, proportions, paint, wheel design]
- [LOC_ column spacing and door position]
- [Key direction per location]
- [PROP_ state and default hand]

## VARIABLE — may differ between panels

- [Background vehicle positions beyond the second column]
- [Cloud pattern through the doorway]
- [Dust particle distribution]
- [Background figures beyond ten metres]

Anything on neither list is a gap. Resolve it before generation.

## Never-drift summary for the operator

One short paragraph an operator can hold in their head while reviewing thirty images:

> [e.g. "CHAR_A is the same man in every frame: heavy brows, greying temples, scar through the
> left eyebrow, charcoal overcoat. The garage light always comes from the open door on
> camera-left. The folder is always in his right hand and always closed until SC01-S070."]
