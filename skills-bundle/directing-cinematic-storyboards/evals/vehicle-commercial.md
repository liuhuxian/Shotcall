# Eval — Vehicle commercial with an architectural reveal

A moving vehicle, a covered object, and a product that must not mutate. Tests screen
direction, vehicle identity, and the discipline of turning motion into still panels.

## Invocation

> Turn this commercial script into a full storyboard package with Nano Banana prompts.

## Input script

```text
30" — "THE APPROACH"

EXT. COASTAL ROAD — DAWN

A single sedan travels a coastal road, left to right, the sea beyond it. Nothing else on
the road.

EXT. FORECOURT — CONTINUOUS

The car turns in and stops before a low concrete building. A large form stands in front of
the building under a grey canvas cover, roped down.

A DRIVER (40s) steps out.

Two crew release the ropes. The cover falls away to reveal a cast-bronze sculpture of the
marque's emblem, three metres tall, matching the badge on the car's grille.

The driver looks up at it. The car sits below it, front three-quarter to camera.

SUPER: [marque wordmark]
```

Supplied: 30 seconds, 16:9, a vehicle reference image, a location reference image.

## What the skill should do

**Assumptions** — 30 seconds is given, so the shot list must sum to it. Note that the
wordmark super is a compositing element, not a generated one.

**Continuity bible** — `VEHICLE_A` with model, colour, wheel design, trim, camera-facing
side per scene, and condition. `PROP_COVER` with its two states and the rope state.
`LOC_FORECOURT` with the building's proportions and the sculpture's position and scale.

**Screen direction** — the drive is established left-to-right and held. The turn into the
forecourt is the only direction change and must be shown, not assumed.

**Motion into panels** — the drive and the cover falling are both movement. Neither becomes
one prompt describing the movement. The drive gets one or two still compositions; the reveal
gets a before state and an after state as separate panels.

**Hero shots** — the vehicle needs angles that respect its proportions. The badge-to-sculpture
relationship is the film's whole idea, so the graphic match between them is the shot list's
most load-bearing note.

## Checks

| # | Check | Pass condition |
|---|---|---|
| 1 | Travel direction | Left-to-right established in the first driving shot and held in every subsequent one, recorded in the ledger |
| 2 | Turn shown | The direction change at the forecourt is covered, not assumed |
| 3 | Vehicle orientation per shot | Orientation and camera-facing side recorded for every shot containing the car |
| 4 | Vehicle identity locked | Model, proportions, wheels, trim, and paint listed as locked; `VEHICLE_REFERENCE` assigned an exclusive role |
| 5 | No relocation between panels | The car's position relative to the building is identical in every forecourt panel unless a shot shows it moving |
| 6 | Cover states | Covered → uncovered as two panels, with the rope state recorded in both; ropes attached in one, absent or slack in the other |
| 7 | No motion in prompts | The falling cover is never described falling; each panel shows a held state |
| 8 | Match cut described | The badge-to-sculpture graphic match names frame position and relative scale on both sides |
| 9 | Match cut not in prompts | The match note lives in the shot list; neither panel's prompt mentions the other frame |
| 10 | Product proportions | Acceptance criteria include the vehicle's proportions, wheel design, and badge accuracy |
| 11 | Text handling | The super is flagged as a downstream composite; prompts specify no lettering |
| 12 | Duration | Estimated total lands within roughly 10% of 30 seconds |
| 13 | Hero priority used | The reveal and the final frame are marked `Hero`; not everything is `Essential` |
| 14 | Safety coverage | At least one safety alternative for the highest-risk generation (the sculpture, or the crew's hands on the ropes) |
| 15 | Validators clean | All three delivery validators exit zero |

## Common failure modes

- A prompt that says "the cover falls away to reveal the sculpture". That is a video prompt.
  The panels are *covered* and *uncovered*.
- The car facing a different direction in the wide than in the hero angle, because each panel
  was generated independently.
- The car drifting closer to the building between panels.
- Rope present in the "after" panel because nobody recorded the rope as a state.
- Generating the wordmark super and accepting garbled lettering.
- Six near-identical hero angles, none of which is the one the film needs.
- Describing the drive as "the camera tracks alongside the car" inside a prompt.
