# Targeted Image Editing

Once a panel is approved, change it — do not roll the dice again.

## Contents

- [Why editing beats rerolling](#why-editing-beats-rerolling)
- [The targeted-edit format](#the-targeted-edit-format)
- [One change per iteration](#one-change-per-iteration)
- [What counts as one change](#what-counts-as-one-change)
- [Worked edit examples](#worked-edit-examples)
- [The composition-transfer format](#the-composition-transfer-format)
- [Generating panel B from panel A](#generating-panel-b-from-panel-a)
- [When rerolling is correct](#when-rerolling-is-correct)
- [Edit-chain hygiene](#edit-chain-hygiene)

## Why editing beats rerolling

A fresh generation re-decides everything: the face, the wardrobe, the wall colour, the light
direction, the exact angle of the desk. Even with identical prompt text and references, it
lands somewhere new. On a board of thirty panels that is thirty independent chances to drift.

An edit starts from an image that is already correct and changes one bounded thing. It is
faster, cheaper, and — the part that actually matters — it is the only way to keep a
character recognisably the same person across a sequence.

The rule: **once a panel is approved, every subsequent panel that shares its world should be
derived from it wherever the framing allows.**

## The targeted-edit format

```text
Change:
[One clearly bounded change.]

Preserve exactly:
[Identity, pose, composition, camera, geometry, background, lighting, object positions,
aspect ratio, and all other approved elements.]

Constraints:
[No reinterpretation of unaffected areas, no added objects, no identity drift, no spatial
drift.]
```

Three properties make this work:

- **Change** is first and short, so it is unambiguous what the task is.
- **Preserve exactly** enumerates rather than gestures. "Keep everything else the same" is
  weaker than a list, because the model has no way to know what "everything else" contains.
- **Constraints** blocks the specific failure modes: silent re-interpretation of untouched
  regions, helpful additions, and drift.

## One change per iteration

Prefer one primary change per edit. Two related sub-changes are acceptable when they are
physically inseparable — changing a head turn also changes which ear is visible — but three
independent changes in one edit usually produce one correct change and two surprises.

If a panel needs five fixes, do five edits and check between them. It feels slower and is
almost always faster.

## What counts as one change

| One change | Not one change |
|---|---|
| Change the expression from neutral to recognition | Change the expression and the head angle and the hand |
| Move the folder from the desk into his right hand | Move the folder and open it and change the light |
| Change the key direction from camera-left to camera-right | Change the lighting and the time of day and the wall colour |
| Remove the background figure | Remove the figure and close the door and add a window |
| Change the wardrobe from the overcoat to shirtsleeves | Change wardrobe and pose |

## Worked edit examples

**Expression change**

```text
Change:
The man's expression shifts from neutral attention to the first instant of recognition —
brows drawn together and slightly raised at the inner ends, eyes widened fractionally, lips
closed and compressed.

Preserve exactly:
His facial identity, hairstyle, and stubble. The charcoal overcoat and grey crew-neck. His
head angle, body orientation, and seated posture. The position of both hands, including the
right hand flat on the closed folder. The camera position, framing, and subject scale. The
office background, wall colour, and window frame position. The key light from camera-left
and its softness. The 16:9 frame.

Constraints:
No reinterpretation of unaffected areas. No added objects or people. No identity drift. No
change to the position of anything in the frame.
```

**Object state change**

```text
Change:
The manila folder under his right hand is now open, with the topmost page visible and
unmarked.

Preserve exactly:
The folder's position on the desk, its angle relative to the camera, and the placement of his
right hand resting on it. His identity, expression, gaze direction, posture, and wardrobe.
The camera position, framing, and all background geometry. The key direction and contrast.
The 16:9 frame.

Constraints:
No legible text on the visible page. No reinterpretation of unaffected areas. No added
objects. No identity drift.
```

**Framing change**

```text
Recompose the supplied image as a medium shot rather than a medium close-up, revealing the
desk edge and both of his forearms.

Preserve exactly:
His facial identity, expression, gaze direction, posture, and hand positions relative to his
body. The wardrobe. The camera height, angle, and lens character. The background geometry,
wall colour, window frame position, and key direction. The 16:9 frame.

Constraints:
No new objects introduced in the revealed area beyond the desk surface. No identity drift.
No change to the light source or its direction.
```

## The composition-transfer format

When a sketch, a thumbnail, or a previously approved panel defines the geometry:

```text
Use the supplied storyboard sketch as the exact geometric composition reference.

Preserve:
- Camera position
- Camera height
- Horizon
- Subject scale
- Subject placement
- Facing direction
- Eyeline
- Foreground/background spacing
- Negative space
- Aspect ratio

Use other references only for their assigned identity, wardrobe, object, vehicle, location,
lighting, or material roles.
```

This is the strongest tool available for matching a board to an approved layout, and it is
badly underused. A rough grey-scale sketch with correct proportions will hold a composition
better than three paragraphs of description.

Follow it with the normal descriptive prompt for content, and with the reference-role
assignments from
[reference-image-mapping.md](reference-image-mapping.md).

## Generating panel B from panel A

For multi-panel shots (`08A`, `08B`, `08C`), derive each panel from its predecessor rather
than generating all of them independently. Panel B's job is stated as a change:

```text
Change:
The camera is now closer, framing the man from mid-chest rather than the waist, and his head
is turned a further fifteen degrees toward frame right so that his gaze meets the vehicle.

Preserve exactly:
His facial identity, hairstyle, stubble, and the charcoal overcoat. His seated posture and
the position of both hands. The office geometry, wall colour, window frame position, and the
key direction from camera-left. The 16:9 frame.

Constraints:
No reinterpretation of unaffected areas. No added objects or people. No identity drift. No
change to the background layout.
```

Note that this describes the *difference between two still frames*, not the camera move
between them. The move exists in the shot list. The panels are two photographs.

### The shared-camera-position rule

When two panels are designed from the **same camera position** — a before-and-after reveal, a
prop that changes state, a figure who leaves an otherwise unchanged frame — the second panel
must be an edit of the first. This is not a preference.

A fresh generation re-decides every spatial fact the two frames were supposed to share: the
subject drifts a metre closer to the building, the horizon shifts, the background furniture
rearranges. The audience reads that as the camera having moved, which destroys the very thing
a matched pair exists to do — showing that *only the subject changed*.

The rule generalises: **if the storytelling depends on two frames being identical except in
one respect, the second frame must be derived from the first.** A reveal, an overhead insert
with and without a hand, a room before and after someone leaves it, a match cut whose two
sides must share a position and scale. Describing the sameness in words is not enough, because
the words are re-interpreted on every roll.

## When rerolling is correct

Editing is the default, not a religion. Reroll when:

- The base image has a structural error — wrong room, wrong number of people, broken anatomy
  in the area you need.
- The change is so large that nothing meaningful is preserved (a different location, a
  different character).
- The panel is the first in a location or the identity-defining panel, so there is nothing to
  inherit from yet.
- Repeated edits have accumulated artefacts (see below).

When rerolling, reroll from the *written* prompt plus the approved references — not from a
degraded edit chain.

## Edit-chain hygiene

Each edit is a re-encode. After several generations of edits, faces soften, textures smear,
and colours shift, and no single edit is to blame.

Practical hygiene:

- Keep the **approved originals**, not just the latest state, and label them by panel ID.
- Limit a chain to roughly three or four edits before returning to the last clean approved
  image and applying the accumulated changes as a shorter chain.
- Promote the best clean image of each character and location to a stored reference and
  reuse it rather than re-deriving.
- Note in the panel package which image the edit was applied to, by panel ID and version:
  `Edited from PNL_SC01_S030_A v2`.

That last note is what makes a board reproducible three weeks later, which is when someone
always asks.
