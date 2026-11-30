# Continuity System

The visual continuity bible, the rules that protect it, and the ledger that makes it
checkable.

## Contents

- [Two layers: the bible and the ledger](#two-layers-the-bible-and-the-ledger)
- [Building the visual continuity bible](#building-the-visual-continuity-bible)
- [Locked vs variable](#locked-vs-variable)
- [Writing an identity description](#writing-an-identity-description)
- [The 180-degree rule](#the-180-degree-rule)
- [Legitimate axis crossings](#legitimate-axis-crossings)
- [Eyeline matching](#eyeline-matching)
- [Screen direction](#screen-direction)
- [Match on action](#match-on-action)
- [Prop and object continuity](#prop-and-object-continuity)
- [Wardrobe, hair, and wear states](#wardrobe-hair-and-wear-states)
- [Light direction as continuity](#light-direction-as-continuity)
- [The continuity ledger](#the-continuity-ledger)
- [Continuity inheritance between panels](#continuity-inheritance-between-panels)

## Two layers: the bible and the ledger

**The visual continuity bible** is prose for humans: what the world looks like and what must
never drift. Layout:
[../templates/visual-continuity-bible.md](../templates/visual-continuity-bible.md).

**The continuity ledger** is JSON for machines: per-shot state that
`check_continuity_ledger.py` can validate. Schema:
[../templates/continuity-ledger.json](../templates/continuity-ledger.json).

Write both. The bible tells the generation operator what to look for; the ledger catches the
errors nobody looked for.

## Building the visual continuity bible

Cover, per project:

**Project** — aspect ratio, rendering treatment, target duration.

**Characters** (`CHAR_A`, …) — canonical identity description, wardrobe state per scene,
hair and grooming, accessories, any change of state across the film (a jacket removed, a tie
loosened) and the shot where it happens.

**Props** (`PROP_*`) — physical description, dimensions relative to a hand, orientation
conventions, states it can be in, and which shots each state appears in.

**Product** — form, finish, colour name and value, badging, the features that must read, and
the ones that must not be invented.

**Vehicles** (`VEHICLE_*`) — model, body style, colour and finish, wheel design, trim,
condition, and per-scene orientation and travel direction.

**Locations** (`LOC_*`) — architectural anchors, materials, furniture placement, what is
visible through windows, and the fixed relationships between elements.

**Light and time** — time of day per scene, weather, motivated sources, key direction
relative to the geography, and how the light changes across the film.

**Colour and material language** — the palette relationships and the surface behaviour
(matte concrete, brushed metal, worn leather) that make the world feel like one world.

**Motifs** — recurring visible elements and the shots they appear in.

## Locked vs variable

State both lists. This is what makes an audit possible: without a variable list, every
difference looks like a bug; without a locked list, nothing is enforceable.

```text
LOCKED (must be identical in every panel where visible)
  CHAR_A face, hair, and the charcoal jacket
  VEHICLE_A model, proportions, paint, and wheel design
  LOC_GARAGE column spacing and the roller door position
  Key-light direction in LOC_GARAGE (from the open door, camera-left)

VARIABLE (may differ between panels)
  Background vehicle positions beyond the second column
  Exact cloud pattern through the doorway
  Dust particle distribution
  Crowd extras beyond ten metres
```

Anything not on either list is a gap — resolve it before generation, or the operator will
resolve it for you.

## Writing an identity description

Identity drift is the single most common storyboard failure. Fight it with a small number of
strong, generation-relevant anchors rather than an exhaustive portrait.

Good anchors: apparent age range, face shape, distinctive brow or jaw, hair length, texture,
colour, parting, and how it is worn; facial hair with length; skin tone; glasses and their
frame shape; one memorable asymmetry.

Weak anchors: personality adjectives, height in centimetres (invisible in a CU), backstory,
"handsome", "kind eyes".

```text
CHAR_A — mid-forties, long oval face, heavy straight brows, short dark hair greying at the
temples and pushed back without a parting, three-day stubble, deep-set eyes, a small vertical
scar through the left eyebrow. Charcoal wool overcoat over a grey crew-neck; no tie.
```

Keep it to roughly this length. Longer descriptions do not increase consistency; a dedicated
`IDENTITY_REFERENCE` image does. See
[reference-image-mapping.md](reference-image-mapping.md).

## The 180-degree rule

Keep the camera on one side of the axis so subjects hold their screen positions and their
looking directions across cuts.

Track per shot: the axis ID, which subjects define it, which side is approved, which side the
camera is actually on, each subject's screen position, each looking direction, and any travel
direction.

A conversation axis is defined by two people. A **travel** axis is defined by the moving
subject *and the path it travels*, so in the ledger it names a location alongside the subject
(`"defined_by": ["VEHICLE_A", "LOC_RIDGE_ROAD"]`). Crossing a travel axis reverses the
direction of travel, which on a vehicle is the most visible continuity error available — the
audience will not name it, but they will feel the truck turn around.

The failure looks like this: in shot 1 CHAR_A is frame left looking right; in shot 2, shot
from the far side, CHAR_A is frame right looking left. The audience reads it as the
characters having swapped places, and the conversation stops making spatial sense.

Flag accidental crossings as **errors**, not notes, and fix them by moving the camera — not
by adding a caveat.

## Legitimate axis crossings

A crossing is allowed when it is motivated and handled by one of these:

| Method | How it works | Cost |
|---|---|---|
| Visible camera movement across the line | The audience watches the camera travel; the new geography is earned | Requires a moving shot, so at least two panels |
| Neutral frontal shot | A shot on the line with the subject facing camera belongs to neither side and resets the reading | Cheap and reliable; can feel formal |
| Overhead re-establishing shot | A top-down view restates the plan diagrammatically | Strong but conspicuous |
| Subject physically crosses the line | A character walks around the desk; the axis moves with them | Needs to be visible on screen |
| New establishing shot | A fresh wide restates the whole geography | Costs a shot and a beat of momentum |
| Explicit scene or time transition | The audience accepts a new geography after a hard scene change | Only works at a real break |

Record the crossing in the shot list and the ledger: which shot crosses, which method, and
which shot re-establishes. A crossing that is *announced* is a directing choice; a crossing
that is *discovered in the audit* is a mistake.

## Eyeline matching

Reverses must invert both the horizontal direction and the vertical angle.

```text
CHAR_A looks frame right and slightly upward.
→ CHAR_B must appear looking frame left and slightly downward.
```

Also track: whether the look is at the other character's eyes or elsewhere (a look at the
hands is a different shot), and where the eyeline sits relative to the lens. A look "just off
the lens" reads as connection; a look far off-axis reads as distraction; a look down the lens
breaks the fourth wall.

For a POV, camera height must equal the looker's eye height.

## Screen direction

Track entry edge, exit edge, movement direction, vehicle direction, and any intentional
reversal. Someone exiting frame right enters the next shot from frame left.

A reversal must either communicate something (a return, a retreat, a change of mind) or be
re-established with a shot that shows the turn. Silent reversals read as continuity errors
even when the audience cannot name what is wrong.

## Match on action

When a cut happens mid-action, both shots must contain the same action state at the cut
point, and the shot list must say exactly what that state is:

```text
SC01-S040 out point: the folder is lifted to roughly 20 cm above the desk, both hands on it,
still level.
SC01-S050 in point: the same folder at the same height and angle, now framed in CU from the
opposite side of the desk.
```

"They pick up the folder" is not a match-on-action note — it does not tell the editor or the
generator where the cut is.

## Prop and object continuity

Per prop, per shot, record all of these:

- Which hand holds it (or what surface it rests on).
- Its orientation relative to camera.
- Open / closed.
- Full / empty.
- Clean / marked / damaged.
- Position relative to the body or the furniture.
- Whether it is visible in the adjacent shots.

Objects switching hands between panels is one of the most common AI-generation errors, and
it is invisible until someone lays the panels side by side. Put the hand in the acceptance
criteria of every panel where the prop appears.

## Wardrobe, hair, and wear states

Record the state and the shot where it changes. Sleeves rolled or down; jacket on, off, or
carried; top button; tie loosened; hair disturbed; sweat; dust; rain wetness; blood; grease.

Progressive states are the trickiest, because they must be monotonic in story time: someone
cannot get less wet. Write them as a small table with the shot range for each state.

## Light direction as continuity

Key direction is a continuity property with the same force as an eyeline. If the key comes
from camera-left in a shot and from camera-right in its reverse, the two frames will not sit
together no matter how good each one is.

Derive key direction from the geography (the window is on the north wall), state it in the
bible, and restate it in every panel prompt as a preserved element. Also lock: the quality
(hard/soft), the colour of the source, and the presence or absence of visible practicals in
the background.

## The continuity ledger

The ledger records per-shot state so a script can catch what the eye misses. It carries:

- `project` — aspect ratio, target duration.
- `characters`, `locations`, `props`, `vehicles` — declarations with locked properties.
- `axes` — definition, approved side, planned crossings.
- `eyelines` — looker, target, direction, vertical angle, and the expected reverse.
- `shots` — for each shot: scene, location, axis, camera side, screen positions, prop
  ownership and hand, vehicle orientation and travel, wardrobe state.

`check_continuity_ledger.py` validates references, detects unknown IDs, contradictory locked
properties, inconsistent eyeline pairs, and undeclared axis crossings. Run it every time the
shot list changes.

## Continuity inheritance between panels

Panels inherit from their parent shot, and from the previous panel in the same scene. Write
inheritance explicitly in the panel package:

```text
Inherits from PNL_SC01_S030_A: LOC_OFFICE geometry, key direction, CHAR_A wardrobe and hair,
PROP_FOLDER position on the desk.
Changes from PNL_SC01_S030_A: CHAR_A's head turn (now toward frame right), gaze target.
```

That two-line contract is what allows generation to proceed by **targeted edits** to an
approved image rather than a fresh roll of the dice. See
[targeted-image-editing.md](targeted-image-editing.md).
