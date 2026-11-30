# Scene Geography

The floor plan that every shot in a scene has to obey. Build it before coverage, not after.

## Contents

- [Why geography comes first](#why-geography-comes-first)
- [ID conventions](#id-conventions)
- [What a geography map records](#what-a-geography-map-records)
- [Defining the axis](#defining-the-axis)
- [The approved camera zone](#the-approved-camera-zone)
- [Screen-left and screen-right derivation](#screen-left-and-screen-right-derivation)
- [Eyeline geometry](#eyeline-geometry)
- [Movement paths](#movement-paths)
- [Vehicles and travel direction](#vehicles-and-travel-direction)
- [Multiple axes in one scene](#multiple-axes-in-one-scene)
- [Writing the map in text](#writing-the-map-in-text)
- [Geography checklist](#geography-checklist)

## Why geography comes first

Coverage designed shot by shot produces frames that are individually fine and collectively
incoherent: reversed eyelines, characters who swap sides between cuts, cars that change
direction, doors that move. In AI-generated storyboards the problem is worse, because each
panel is generated independently and will happily invent a different room.

A geography map is the single source of truth that the shot list, the continuity ledger, and
every panel prompt all reference.

## ID conventions

Stable, uppercase, underscore-separated. Assign once and never renumber.

```text
SC01                 Scene
SC01-S030            Shot (scene, then shot number in tens for insertion room)
PNL_SC01_S030_A      Panel (parent shot plus panel letter)
CHAR_A               Character
LOC_GARAGE           Location
PROP_ENVELOPE        Hero prop
VEHICLE_A            Vehicle
AXIS_SC01_A          Line of action
EYE_SC01_01          Eyeline pair
```

Number shots in tens (`S010`, `S020`, `S030`) so an inserted shot becomes `S025` instead of
forcing a renumber that invalidates every panel ID downstream.

## What a geography map records

Per scene:

- **Location ID** and a short description of the space's shape.
- **Architectural anchors** — doors, windows, corridors, stairs, the wall the desk is against.
  These are what the audience uses to orient, and what the generator must not move.
- **Character positions** at scene start, with facing directions.
- **Character movement paths**, including entrances and exits and which frame edge they use.
- **Hero object positions** and orientations.
- **Vehicle positions**, orientation, and travel direction.
- **Light sources** and their direction relative to the room, since key direction is a
  geographic fact.
- **The primary axis** and any secondary axis.
- **The approved camera zone.**
- **Any planned axis crossing** and the method that legitimises it.

Layout: [../templates/scene-geography-map.md](../templates/scene-geography-map.md).

## Defining the axis

The **line of action** (the axis) is the imaginary line connecting the two things whose
spatial relationship the audience is tracking. It is defined by:

- **Two people talking** — the line between their heads.
- **One person and their object of attention** — the line of their gaze.
- **A moving subject** — the line of travel.

Once defined, keeping the camera on one side of it keeps everyone on consistent sides of the
frame across cuts. Crossing it without a legitimate device makes people appear to swap
places or look the wrong way.

Record for each axis:

```text
AXIS_SC01_A
  Defined by:  CHAR_A (seated, south side of desk) ↔ CHAR_B (standing, north side)
  A-side:      the window wall side (camera between the desk and the window)
  Approved:    A-side only for SC01-S010 through SC01-S090
  Crossing:    none planned
```

Detail on crossings, including the six legitimate methods:
[continuity-system.md](continuity-system.md#the-180-degree-rule).

## The approved camera zone

The 180° arc on the approved side of the axis. Write it as a physical description of where a
camera may stand, using the location's own landmarks:

```text
Approved camera zone (SC01): anywhere between the window wall and the desk's south edge —
that is, camera never goes behind CHAR_B's chair or past the filing cabinet.
```

Every shot then records `Camera side of axis` and the audit can check it mechanically.

Shots on the line itself (neutral, frontal, subject facing lens) belong to neither side and
are the sanctioned way to move the audience across.

## Screen-left and screen-right derivation

Fix these once per axis, in the geography map, and every shot inherits them:

```text
From the A-side of AXIS_SC01_A:
  CHAR_A appears frame LEFT, facing frame RIGHT.
  CHAR_B appears frame RIGHT, facing frame LEFT.
  The window is behind CHAR_B, upper right of frame.
  The door is behind CHAR_A, off frame left.
```

Any shot that contradicts this without a declared crossing is an error, and the shot list's
`Screen direction` field is what makes it visible.

## Eyeline geometry

An eyeline has three components, and all three must be recorded or the reverse will not cut:

1. **Frame direction** — frame left or frame right.
2. **Vertical angle** — level, slightly up, sharply up, slightly down, sharply down.
3. **Relative height** — whose eyes are higher in the world.

Reverses invert direction and vertical angle:

```text
EYE_SC01_01
  CHAR_A (seated) looks frame RIGHT and slightly UP at CHAR_B.
  Therefore CHAR_B must look frame LEFT and slightly DOWN at CHAR_A.
  Height difference: CHAR_B's eyes ~45 cm above CHAR_A's.
```

For a POV, the camera height must match the looker's eye height, or the shot reads as
somebody else's view. A seated character's POV filmed from standing height is a common and
very visible error.

## Movement paths

Record the path, the entry edge, and the exit edge:

```text
CHAR_A path: enters through the corridor door (frame left), crosses to the desk on a
diagonal toward frame right, stops at the desk's near edge, remains there for the rest of
the scene.
```

The entry and exit edges are what make consecutive shots cut. Someone exiting frame right
should enter the next shot from frame left, unless the geography has been re-established.

## Vehicles and travel direction

Vehicles amplify every screen-direction error because their direction is unmistakable.
Record, per scene:

- **Orientation** — which way the front points relative to the camera and the location.
- **Travel direction** — screen left-to-right or right-to-left, established in the first shot
  that shows movement and then held.
- **Which side** of the vehicle faces camera in each shot, since badging, trim, mirrors, and
  door handles differ between sides.
- **State** — clean/dusty, wet/dry, lights on/off, doors open/closed, covered/uncovered.

A vehicle that travels frame-left-to-right in one shot and right-to-left in the next reads as
turning around. If the journey genuinely changes direction, show the turn or re-establish.

## Multiple axes in one scene

Scenes often contain more than one relationship. Handle it explicitly rather than hoping:

- A conversation axis (`AXIS_SC01_A`) plus a movement axis (`AXIS_SC01_B`) for a character
  crossing the room.
- When a third character joins, the two-person axis is replaced; declare the new axis and
  the shot at which it takes effect.
- When a character moves, the axis moves with them. State the shot where the axis re-forms
  and what it is defined by afterwards.

Each shot in the list names the axis it belongs to, so a scene with two axes stays legible.

## Writing the map in text

An ASCII plan beats a paragraph. Keep it small and label the camera zone.

```text
LOC_OFFICE — SC01 plan (viewed from above)

        window wall (motivated key, low afternoon sun)
   ──────────────────────────────────────────────
        ▲ approved camera zone (A-side)
        │
   [CHAR_B standing] ────── desk ────── [CHAR_A seated]
        │                    │
        │              PROP_FOLDER (centre of desk, label toward CHAR_A)
        │
   ── AXIS_SC01_A runs left-right through both heads ──
        ✗ camera never below this line (filing cabinet side)
                                          door (frame left, behind CHAR_A)
```

## Geography checklist

- [ ] Does every scene have a location ID and named architectural anchors?
- [ ] Is the axis defined by two named elements, not just asserted?
- [ ] Is the approved camera zone described in terms of the real space?
- [ ] Are screen-left/right assignments derived once and stated?
- [ ] Does every eyeline have direction, vertical angle, and relative height?
- [ ] Are entry and exit edges recorded for every movement?
- [ ] For vehicles: orientation, travel direction, camera-facing side, and state?
- [ ] Are additional axes named, and is the shot where each takes effect identified?
- [ ] Is any planned crossing paired with one of the legitimate methods?
