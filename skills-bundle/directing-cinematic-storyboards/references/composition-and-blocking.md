# Composition and Blocking

Where things sit in the frame, why, and how to write it so a still-image model puts them
there.

## Contents

- [Composition is an argument](#composition-is-an-argument)
- [Frame position language](#frame-position-language)
- [Subject scale](#subject-scale)
- [The three planes](#the-three-planes)
- [Negative space](#negative-space)
- [Headroom, looking room, lead room](#headroom-looking-room-lead-room)
- [Blocking principles](#blocking-principles)
- [Blocking two people](#blocking-two-people)
- [Blocking groups](#blocking-groups)
- [Blocking with objects](#blocking-with-objects)
- [Frozen pose writing](#frozen-pose-writing)
- [Composition checklist](#composition-checklist)

## Composition is an argument

Every frame asserts a hierarchy: what to look at first, second, and not at all. If a frame
has no hierarchy, it has no meaning and the audience reads it as "an establishing shot" no
matter what size it is.

Build hierarchy with, in rough order of strength: **contrast**, **movement** (unavailable in
a still, so in a panel it becomes implied tension), **focus**, **scale**, **isolation from
surroundings**, **leading lines**, **frame position**, **colour**.

## Frame position language

Be spatial and specific. A still-image model places what it can locate.

| Vague | Usable |
|---|---|
| "On the left" | "Occupying the left third, her shoulder just inside the frame edge" |
| "In the background" | "In the far background at the end of the corridor, roughly one-tenth of frame height" |
| "Off to the side" | "At the right edge, cropped from the elbow outward" |
| "Centred" | "Centred on the vertical midline with equal wall on both sides" |

Useful anchors: `left third`, `right third`, `centre`, `upper third`, `lower third`,
`frame edge`, `just inside the frame`, `cropped at the [body part]`, `on the horizon line`,
`at the vanishing point`, `breaking the top of frame`.

## Subject scale

State scale as a fraction of frame height or as a crop point on the body. "The figure stands
about one-fifth of the frame height" is unambiguous. "Small in frame" is not.

For products and vehicles, scale plus the visible extremities is what protects proportion:
"the vehicle spans the middle two-thirds of the frame width, both front wheels visible, roof
line below the upper third."

## The three planes

Name what is in each plane every time. A frame with an unspecified foreground gets a random
one, and random foregrounds are where continuity dies.

- **Foreground** — nearest the lens. Often out of focus. Its job: depth, obstruction,
  framing, or a continuity anchor (a shoulder in an OTS).
- **Midground** — usually the subject. The plane the audience reads.
- **Background** — the world. Its job: geography, scale, motivated light, and separation.

If a plane is genuinely empty, say so: "no foreground element; the desk edge is the nearest
object." That is a decision, and it prevents invention.

## Negative space

Negative space is not leftover; it is the frame's other subject. Decide what it means in
this project and then keep the rule:

- Space **ahead** of a looking or moving subject reads as possibility, destination, future.
- Space **behind** reads as what is being left or what is pursuing.
- Space **above** reads as pressure from the environment or smallness.
- **Symmetry with equal space** reads as control, order, institution, stasis.
- **Crowded frame edges** read as constraint.

A film that gives away looking room and then, at the turn, takes it away has said something
without a line of dialogue. Put the shot IDs of that change in the treatment.

## Headroom, looking room, lead room

- **Headroom** shrinks as the shot tightens; in an ECU the top of the head is normally cropped.
  Say where the crop falls.
- **Looking room** — space on the side the subject faces. Standard practice gives it; denying
  it is a deliberate, legible discomfort.
- **Lead room** — space ahead of movement. In a static panel this becomes implied direction:
  a body angled toward the space it would move into.

## Blocking principles

Blocking is the physical argument of the scene. Before framing anything, decide where bodies
are and why:

- **Proximity is relationship.** The distance between two people at the start of a scene and
  at its end is a plot summary.
- **Height is status.** Who is standing, who is seated, who is on the stairs.
- **Barriers are conflict.** A desk, a counter, a car door, a glass partition. Barriers put
  themselves in the foreground naturally.
- **Facing is intention.** A character who wants something faces it. A character avoiding
  something turns away before they say anything.
- **Movement is decision.** People move when they change tactic. Blocking that moves people
  for camera reasons alone reads as choreography.

## Blocking two people

The most common configuration and the one most likely to go wrong.

| Arrangement | Reads as | Coverage note |
|---|---|---|
| Facing across a barrier | Negotiation, opposition | Clean OTS pairs; the barrier is the foreground |
| Side by side facing the same thing | Alliance, shared problem | Two-shot holds; singles need a reason |
| One seated, one standing | Power imbalance | Eyeline angles differ — record them |
| One in the foreground turned away, one behind facing | Withheld connection | A single frame does the work of a reverse pair |
| Diagonal across the space | Distance without a barrier | Wide holds; the empty middle is the subject |

Set the axis from the two characters' positions and record it (`AXIS_SC01_A`) before writing
any shot. See [scene-geography.md](scene-geography.md).

## Blocking groups

Three or more figures need depth, not a line. Stagger them so each silhouette is separable
and no head touches another head or a strong background line ("tangents" — the composition
error a generator makes constantly).

Give the group a focal figure — closest, brightest, most isolated, or the only one facing
camera — or the frame has no hierarchy.

## Blocking with objects

The hero object's position is a continuity fact and a compositional one:

- Which hand holds it, palm up or down, fingers visible or occluded.
- Its orientation relative to camera (label edge toward lens, at an angle, edge-on).
- Its state: sealed/open, full/empty, clean/marked.
- Its position relative to the body: chest height, resting on the desk, at the hip.

All four belong in the ledger and in the acceptance criteria for any panel where the object
appears. See [continuity-system.md](continuity-system.md#prop-and-object-continuity).

## Frozen pose writing

A panel needs a pose that could be held. Write it as a body inventory, from the largest to
the smallest:

```text
BODY      Standing, weight on the back foot, torso squared to the desk, shoulders dropped.
HEAD      Turned about 30° toward frame right, chin slightly lowered.
ARMS      Left arm hanging; right forearm resting on the desk edge.
HANDS     Right hand flat on the folder, fingers spread; left hand relaxed and open.
FACE      Brows drawn slightly together, mouth closed, jaw set.
GAZE      Directed at the other character's eyes, frame right and marginally downward.
```

That inventory converts directly into prompt prose. Anything you leave out, the model
invents — and it invents differently every generation, which is exactly what breaks
continuity across panels.

Prefer *near-contact* to contact: a hand a few centimetres above a shoulder generates far
more reliably than a hand gripping one, and it usually reads more tense anyway.

## Composition checklist

Run this on any panel before writing its prompt.

- [ ] Is the primary read unambiguous?
- [ ] Is subject scale stated as a fraction or a crop point?
- [ ] Are all three planes specified, including "empty" where true?
- [ ] Is the negative space intentional and consistent with the treatment?
- [ ] Does the frame position match the axis and screen-direction rules?
- [ ] Are there tangents — heads touching lines, limbs merging with edges?
- [ ] Is the pose holdable, and is every limb accounted for?
- [ ] Is the gaze direction stated as a frame direction *and* a vertical angle?
- [ ] Would a viewer know where this is without a caption?
