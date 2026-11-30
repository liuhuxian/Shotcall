# Nano Banana Prompt Compiler

How to compile a panel package into prompt text for Nano Banana, Google's image generation
and editing model family. Written to stay correct as the model changes.

## Contents

- [What this file does and does not claim](#what-this-file-does-and-does-not-claim)
- [The stable prompt architecture](#the-stable-prompt-architecture)
- [Prompt rules](#prompt-rules)
- [Prose, not keyword soup](#prose-not-keyword-soup)
- [Opening operations](#opening-operations)
- [Describing emotion](#describing-emotion)
- [Translating abstract themes](#translating-abstract-themes)
- [Optical language translation](#optical-language-translation)
- [Aspect ratio](#aspect-ratio)
- [Text in images](#text-in-images)
- [Preservation constraints](#preservation-constraints)
- [Prompt length](#prompt-length)
- [The three prompt formats](#the-three-prompt-formats)
- [Porting to another still-image model](#porting-to-another-still-image-model)

## What this file does and does not claim

This file describes **prompt construction technique**. It deliberately does not hard-code
model IDs, pricing, resolution limits, reference-image counts, benchmark claims, or marketing
names presented as permanent facts — all of those change, and a skill that bakes them in
starts lying quietly.

When network access is available, check Google's current official documentation for the
model's supported aspect ratios, the number of reference images it accepts, and its current
editing endpoints. When it is not, the technique below still works; only the operational
limits are unknown, and it is better to state that than to guess.

The one durable property this compiler relies on: Nano Banana responds well to **descriptive
natural-language prose**, and supports **image-plus-text editing** where an existing image is
supplied and modified. Everything here is built on those two behaviours.

## The stable prompt architecture

Eleven components, in this order. Not every prompt needs every one; a prompt with no
foreground element says so instead of omitting the plane.

```text
1.  Clear image-generation or editing operation
2.  Shot framing and static camera relationship
3.  Subject identity
4.  Exact frozen pose, gesture, expression, and gaze
5.  Spatial blocking and screen direction
6.  Environment and scene geography
7.  Foreground, midground, and background
8.  Lighting motivation and material behaviour
9.  Reference-image role assignments
10. Continuity and preservation requirements
11. Aspect ratio and output purpose
```

Order matters for two reasons: the operation up front tells the model what kind of task this
is, and the preservation constraints at the end sit closest to the generation decision, where
they are least likely to be diluted by the description that precedes them.

## Prompt rules

- Clear natural-language prose. Complete sentences.
- Avoid keyword soup and comma-chains of adjectives.
- Open with a strong operation: **Create**, **Generate**, **Recreate**, **Edit**,
  **Recompose**, **Preserve**.
- One prompt per storyboard panel by default.
- Never produce a combined grid or contact sheet unless the user explicitly asks for one.
- No motion language. Ever. See
  [static-storyboard-protocol.md](static-storyboard-protocol.md).
- Describe emotion through visible performance, not emotion words alone.
- Translate abstract themes into composition, distance, gaze, posture, light, scale, and
  negative space.
- Translate lens intention into visible optical behaviour, not focal-length numbers.
- Keep framing and spatial relationships explicit.
- Prefer positive description of the intended state over negation — with the exception of a
  short, specific exclusion list at the end (see [Preservation constraints](#preservation-constraints)).
- Place hard preservation constraints after the desired image description.
- No generic quality filler: "8k", "masterpiece", "award-winning", "trending", "ultra
  detailed", "best quality". These do not encode a visual decision.
- Include only details that affect the generated image. A character's backstory does not.
- Preserve approved images through targeted edits instead of full rerolls. See
  [targeted-image-editing.md](targeted-image-editing.md).

## Prose, not keyword soup

**Weak**

```text
man, garage, dramatic lighting, 85mm, cinematic, moody, detailed, 8k, professional
```

**Strong**

```text
A medium close-up of a man standing just inside a garage doorway, lit from behind by
overcast daylight through the open roller door so that his face falls into soft shadow while
a hard rim traces his left shoulder and jaw.
```

The second version encodes decisions: shot size, position, light source, direction, contrast
behaviour. The first encodes preferences and leaves every actual decision to the model, which
is why it produces a different picture every time.

## Opening operations

| Operation | Use when |
|---|---|
| `Create a single static cinematic storyboard frame in …` | A new panel with no base image |
| `Generate …` | Interchangeable with Create; pick one and stay consistent |
| `Recreate the supplied composition as …` | A sketch or previous panel defines the geometry |
| `Edit the supplied image: change …` | A targeted edit to an approved panel |
| `Recompose the supplied image so that …` | Framing or blocking changes, content stays |
| `Preserve …` | Never opens a prompt; always a constraint clause |

## Describing emotion

Emotion words alone are unreliable — "sad" generates a generic sad face, and the generic sad
face is different every time. Anchor the emotion in muscles and posture, then name it once so
the model knows what the anatomy is for.

| Instead of | Write |
|---|---|
| "He looks worried" | "Brows drawn together and slightly raised at the inner ends, jaw set, lips pressed thin" |
| "She is confident" | "Chin level, shoulders back and open, direct gaze, hands relaxed at her sides" |
| "He is exhausted" | "Shoulders collapsed forward, head heavy, eyelids low, mouth slack and open" |
| "She is angry" | "Lowered brows, hard fixed stare, jaw muscle visible, one hand closed" |
| "Wonder" | "Chin lifted, eyes wide with the whites visible below the iris, mouth slightly open" |

Naming the emotion after the anatomy — "the expression reads as recognition rather than
alarm" — is useful because it disambiguates similar muscle descriptions, and it gives the
acceptance criteria something to test.

## Translating abstract themes

Briefs arrive full of abstractions: trust, momentum, heritage, precision, belonging. None of
them are visible. Convert each into frame decisions.

| Theme | Visible translation |
|---|---|
| Trust | Two figures at conversational distance, no barrier between them, eyelines level, open posture, soft even light |
| Isolation | Small subject scale, large negative space above and behind, no other figure, hard directional light |
| Momentum | Body angled into a large area of open space, weight forward, leading lines converging ahead of the subject |
| Precision | Symmetry, hard edges, shallow focus on a single detail, controlled specular highlights on machined surfaces |
| Heritage | Worn material, patina, warm low sun, a hand in contact with an old surface |
| Belonging | Subject inside a group's silhouette rather than beside it, shared light, overlapping shapes |
| Scale | A human figure at a small fraction of frame height against a continuous architectural mass |
| Relief | Shoulders dropped, eyes closed or looking away from the source of pressure, light entering the frame |

Pick one or two translations per panel. Stacking five makes an illustration of a concept
rather than a frame from a film.

## Optical language translation

Keep focal-length notation in the shot list; convert it for the model. Full table:
[camera-and-lens-intent.md](camera-and-lens-intent.md#translating-lens-intent-into-visible-optics).

```text
Shot-list lens intention: Approximately 85mm, mild compression.
Static prompt: A tightly framed portrait with mild telephoto compression, natural facial
proportions, and clear separation from the softly receding background.
```

```text
Shot-list lens intention: Wide lens close to subject.
Static prompt: A close camera position with pronounced foreground scale and visibly expanded
distance between the subject and background.
```

## Aspect ratio

State it in the prompt text, in the opening line and again in the preservation clause. Where
the interface also exposes an aspect-ratio parameter, set it there too — the parameter is
usually more reliable than the text, and the text stops the composition being designed for a
different frame.

Project default is 16:9. Vertical placements (9:16) change composition, not just the crop:
negative space moves above and below, two-shots become stacked or foreground-background, and
wide establishing frames stop working.

## Text in images

Still-image models render text unreliably. Rules of thumb:

- If text is not needed, exclude it explicitly: "No lettering or signage anywhere in the
  image."
- If a logo must appear, treat it as a compositing plate: generate the frame with a clean
  surface and note in the panel package that the mark is added downstream.
- If incidental signage is unavoidable, put it out of focus or at an oblique angle and say so.
- Never rely on a generated frame for legally required supers or legible brand wordmarks.

## Preservation constraints

Two clauses at the end, in this order:

1. **Preserve exactly** — the continuity anchors that must not drift: identity, wardrobe,
   key direction, object state and hand, spatial relationships, aspect ratio.
2. **A short exclusion list** — the specific things that must not appear: lettering,
   additional people, added objects, reflections of the camera, visible logos.

Keep the exclusion list short and specific. Long negative lists dilute attention and
sometimes summon what they forbid; three to five targeted exclusions outperform fifteen.

## Prompt length

Long enough to remove ambiguity, short enough that every sentence does work. In practice a
complete panel prompt runs roughly 150–320 words.

Signs it is too long: the script is being retold, the character's history appears, adjectives
are stacking without adding visual information, or the same constraint is stated three times.
Signs it is too short: hands, gaze direction, planes, or light source are unspecified.

Never paste the script into the prompt. The model is generating one frame, not reading a
screenplay.

## The three prompt formats

**New frame** — the default. Full architecture, prose, closing declaration:

```text
Create a single static cinematic storyboard frame in [ASPECT RATIO].
[Shot size, camera position, angle, and optical character.]
[Character identity and exact frozen pose.]
[Blocking, screen position, gaze, and object relationships.]
[Environment and scene geography.]
[Foreground, midground, background, negative space, and lighting.]
[Reference assignments.]
[Continuity requirements.]
This is one frozen story moment, not a sequence or video.
```

Do not mechanically include every bracket. Write natural prose; skip a component when it has
nothing to say, and say "no foreground element" rather than silently dropping the plane.

**Targeted edit** and **composition transfer** — see
[targeted-image-editing.md](targeted-image-editing.md).

## Porting to another still-image model

The architecture is model-agnostic; only the surface changes. To add a compiler for a
different still-image model:

1. Keep sections 1–8 and 11 of the architecture unchanged — they describe the picture, and
   every still-image model needs the picture described.
2. Adjust section 9 (reference roles) to the target model's reference mechanism: some accept
   multiple labelled images, some accept one, some use inversion or an identity adapter.
3. Adjust section 10 to the target's editing mechanism: masked inpainting, instruction
   editing, or full re-generation with a seed.
4. Adjust aspect-ratio handling to the target's parameter.
5. Adjust phrasing density: models trained on caption data often prefer shorter, denser
   description than models trained on instruction data.

Add the new compiler as `references/<model>-prompting.md`, link it from `SKILL.md`, and leave
this file untouched. The static-prompt protocol applies to every compiler equally — the
prohibition on motion, audio, and transitions is a property of still images, not of Nano
Banana.
