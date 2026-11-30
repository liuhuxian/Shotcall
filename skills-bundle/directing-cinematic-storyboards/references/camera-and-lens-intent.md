# Camera and Lens Intent

Lens choice as a story decision, and how to express it twice: once for humans in the shot
list, once as visible optics in the image prompt.

## Contents

- [Two vocabularies, one intent](#two-vocabularies-one-intent)
- [What a lens actually changes](#what-a-lens-actually-changes)
- [Focal-length bands and their behaviour](#focal-length-bands-and-their-behaviour)
- [Translating lens intent into visible optics](#translating-lens-intent-into-visible-optics)
- [Camera distance vs focal length](#camera-distance-vs-focal-length)
- [Focus as a directing tool](#focus-as-a-directing-tool)
- [Movement types and their motivations](#movement-types-and-their-motivations)
- [Movement in a static-panel world](#movement-in-a-static-panel-world)
- [Common mistakes](#common-mistakes)

## Two vocabularies, one intent

The shot list is read by people who know what "35mm, close in, chest height" means. A
still-image model does not reliably act on focal-length numbers, but it does respond to
descriptions of what those numbers *do to the picture*.

So every lens decision gets written twice:

```text
SHOT LIST     Approximately 85mm, mild compression, shallow separation.
STATIC PROMPT A tightly framed portrait with mild telephoto compression, natural facial
              proportions, and clear separation from a softly receding background.
```

Never put the number in the prompt as the operative instruction. Put the consequence.

## What a lens actually changes

Only three things, and conflating them is the source of most bad lens notes:

1. **Angle of view** — how much of the world fits at a given distance.
2. **Apparent depth compression** — how far apart planes look. This is really a function of
   camera *distance*, but because focal length forces distance for a given framing, the two
   travel together.
3. **Rendering** — depth of field at a given aperture, and the character of out-of-focus
   areas.

Perspective distortion of a face is caused by being close, not by the lens itself. Say
"camera close to the subject" when that is what you mean.

## Focal-length bands and their behaviour

Full-frame equivalents. Adjust the numbers for other formats; the behaviour is what matters.

| Band | Approx. | Behaviour | Story use |
|---|---|---|---|
| Ultra wide | 12–20mm | Extreme spatial expansion, edge stretch, everything sharp | Disorientation, architecture as force, subjective distortion |
| Wide | 24–35mm | Space feels open; foreground large relative to background; movement reads fast | Environment matters as much as the person; energetic handheld |
| Neutral | 40–58mm | Close to unforced human perception | Observational registers; when the frame should not editorialise |
| Short telephoto | 75–105mm | Mild compression, flattering proportions, background separates | Portraits, the reaction that has to land |
| Telephoto | 135–200mm | Strong compression, planes stack, shallow focus | Isolation, surveillance, a subject trapped in a texture of background |
| Long telephoto | 300mm+ | Extreme stacking, heat and haze read | Distance as theme; the observed subject |

## Translating lens intent into visible optics

A working phrasebook for prompt text.

| Intent | Prompt-side description |
|---|---|
| Wide lens, camera close | "Camera positioned close to the subject; the nearest hand and shoulder read noticeably larger than the head, and the background feels far away and open" |
| Wide lens, camera back | "A broad view of the room with the figure small in the frame and all planes rendered crisply" |
| Neutral | "Natural proportions with no exaggerated near-far difference; the background sits at a believable distance" |
| Short telephoto | "Mild telephoto compression, natural facial proportions, background softly separated" |
| Telephoto | "Strong compression; background elements appear stacked close behind the subject and dissolve into soft, undetailed shapes" |
| Deep focus | "Foreground, subject, and background all rendered sharply" |
| Shallow focus | "Only the subject's eyes are crisply rendered; the near shoulder and the background fall away into soft blur" |
| Anamorphic character | "Slight horizontal stretch in the out-of-focus highlights and a gentle fall-off toward the frame edges" |

Say *which plane* is sharp. "Shallow depth of field" alone leaves the model to guess, and it
often picks the wrong one.

## Camera distance vs focal length

Two shots can both be MCUs and look nothing alike:

- **Long lens from far away:** the character is compressed into the background, isolated,
  observed. Reads as distance even though the frame is tight.
- **Wide lens from close:** the character is physically crowded by the camera, the room
  yawns behind them. Reads as intrusion.

Choose deliberately and write both facts into the shot list (`Lens intention` and `Camera
position`). Then the prompt describes the *result* — near-far exaggeration or plane
stacking — rather than the mechanism.

## Focus as a directing tool

- **Focus target** — the plane the audience is instructed to read. Always name it.
- **Focus behaviour** — locked, rack to a second target, follow the subject, or split-diopter
  style dual-plane. The *behaviour* is a shot-list field; only the *state at the frozen
  moment* enters the prompt.

A panel taken from a rack-focus shot must pick a side of the rack. "Mid-rack" is not a
picture; it is a smear. Split the shot into two panels if both states matter.

## Movement types and their motivations

| Movement | Physical description | Legitimate motivation |
|---|---|---|
| Static / locked | Camera fixed | Stillness as pressure; letting performance carry |
| Pan | Rotates horizontally on axis | Following, or connecting two things in one space |
| Tilt | Rotates vertically on axis | Revealing scale, or connecting a person to what they look at |
| Dolly in / out | Camera translates toward or away | Changing the audience's relationship at a specific beat |
| Track / follow | Camera travels with a subject | Preserving a relationship during movement |
| Crane / jib | Vertical translation with framing change | Shifting from personal to systemic scale, or the reverse |
| Handheld | Operator-carried, visible instability | Contingency, present tense, physical stress |
| Steadicam / gimbal | Smooth travelling | Continuous space; a character's uninterrupted passage |
| Arc / orbit | Circles the subject | Sustained scrutiny; product form; a decision being circled |
| Whip pan | Fast rotation | Transition device, not coverage |
| Push through | Camera passes an obstruction | Entering a private space; a barrier crossed |

Every movement in the shot list carries a `why`. "Slow push in on her as she decides"
is a motivation. "Slow push in for interest" is not.

## Movement in a static-panel world

Movement is real in the shot list and invisible in the prompt. Handle it by choosing states:

- A **push in** becomes two panels: the wide opening composition and the tight arrival
  composition. Both are still frames; neither mentions the push.
- A **track alongside** becomes the opening relationship and the closing relationship, with
  the background landmarks changed to show the travel happened.
- An **arc** becomes two or three angles on the same subject at the same instant of action —
  the geometry changes, the pose does not.
- A **rack focus** becomes two panels differing only in which plane is sharp.

Choose the fewest panels that let a viewer reconstruct the move. Two is usually enough.
Three when the midpoint is the story. Detail:
[static-storyboard-protocol.md](static-storyboard-protocol.md#multi-panel-treatment-of-moving-shots).

## Common mistakes

- **Focal length in the prompt.** The model may ignore it or treat it as a style token.
  Describe the optical result instead.
- **"Shallow depth of field" with no focus target.** Ambiguous; the model picks.
- **Lens as decoration.** A long lens used for "look" while the scene needs spatial clarity.
- **Movement everywhere.** If every shot moves, no movement means anything, and every panel
  needs splitting — which doubles the generation cost for no story gain.
- **Compression claimed but not composed.** Telephoto compression only reads if there *is* a
  background at a distance. Specify what stacks up behind the subject.
