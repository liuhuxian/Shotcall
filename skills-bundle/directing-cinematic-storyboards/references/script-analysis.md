# Script Analysis

Reading a script for direction, not for comprehension. The goal is a list of moments that
demand images and a list of facts that constrain them.

## Contents

- [What analysis has to produce](#what-analysis-has-to-produce)
- [Scene boundaries and IDs](#scene-boundaries-and-ids)
- [Finding the beats](#finding-the-beats)
- [The five beat questions](#the-five-beat-questions)
- [Value change](#value-change)
- [Reveals and withholding](#reveals-and-withholding)
- [Objectives and obstacles](#objectives-and-obstacles)
- [Brand and product obligations](#brand-and-product-obligations)
- [Dialogue emphasis](#dialogue-emphasis)
- [Sound and transition opportunities](#sound-and-transition-opportunities)
- [Risk register](#risk-register)
- [Scripts that barely are scripts](#scripts-that-barely-are-scripts)

## What analysis has to produce

| Output | Used by |
|---|---|
| Project objective and audience takeaway | Treatment, final audit |
| Scene boundaries with IDs | Geography, shot list |
| Dramatic beats with IDs | Shot list, panel selection |
| Reveals and value changes | Framing progression, panel selection |
| Objectives and obstacles | Blocking, performance beats |
| Visual motifs | Treatment, continuity bible |
| Product / brand obligations | Coverage, hero shots |
| Dialogue emphasis | Coverage, timing |
| Sound opportunities | Transitions, J/L-cut planning |
| Risk register | AI-generation notes, acceptance criteria |

## Scene boundaries and IDs

A scene changes when location, time, or continuous action changes. Slug lines make this
easy; unformatted client scripts do not, so infer it and say so.

Assign `SC01`, `SC02`, … in screen order. Renumbering later invalidates every downstream ID,
so fix the numbering before writing shots. If a scene is later split, use `SC02A` rather
than renumbering the film.

## Finding the beats

A beat is a unit where something changes: someone learns something, decides something,
fails at something, or the audience's understanding shifts. Beats are not sentences,
paragraphs, or shots.

Signals that a beat boundary just occurred:

- A character's tactic changes ("asking" becomes "demanding").
- Information arrives that the audience did not have.
- A physical object changes state or ownership.
- The emotional charge flips sign — relief to dread, doubt to certainty.
- A decision is made, even silently.

Give beats IDs: `B01`, `B02`, … Beats can span scenes and scenes can contain several beats.
Do not normalise the count. Four is fine. Thirteen is fine.

## The five beat questions

Answer these per beat, briefly. They drive shot selection more than any other artifact.

```text
KNOW      — What must the audience know by the end of this beat?
FEEL      — What must they feel while it happens?
ANTICIPATE— What should they expect next?
CHANGES   — What visibly changes on screen?
DESERVES  — Why does this moment need a shot or a panel of its own?
```

If `CHANGES` is empty, the beat is probably dialogue exposition and needs a visible
correlative — an object, a gesture, a spatial shift — or it will produce a shot of someone
talking with nothing to look at.

If `DESERVES` is empty, merge the beat into its neighbour.

## Value change

Track the charge of each beat as a sign, not an adjective: safety `+` → exposure `−`,
anonymity `−` → recognition `+`. The sequence of signs is the emotional shape of the film,
and it is what framing progression, camera height, and negative space should follow.

Flat sign sequences (`+ + + +`) are a warning: the piece may be a brochure, and the shot
list will drift toward pretty coverage with no through-line. Find the friction, even in a
positive brand film — a problem being solved is still a problem.

## Reveals and withholding

For each reveal, record what is revealed, to whom (character, audience, or both), and
whether the audience gets it before, with, or after the character. That timing decision is
a directing decision, not a coverage detail:

- **Audience first** builds tension — they wait for the character to catch up.
- **Simultaneous** builds identification.
- **Character first** builds mystery and buys a reaction shot before an explanation.

Panels usually want the frame *just before* or *at* the reveal, rarely after.

## Objectives and obstacles

Per character per scene: what they want, what is in the way, what tactic they use. This
produces blocking. A character who wants something from another character moves toward
them; a character avoiding something puts an object between themselves and it. Obstacles
become foreground.

## Brand and product obligations

List them explicitly and separately from story beats, because they are contractual, not
dramatic:

- Product must be identifiable (which features must read).
- Logo or wordmark appearances and their legibility requirements.
- Legally required supers or disclaimers.
- Colour or trim that cannot change.
- Minimum hero-shot count or duration.

Then integrate them into beats rather than bolting them on. An obligation satisfied inside
a story beat plays; an obligation satisfied in an isolated pack shot announces itself.

## Dialogue emphasis

Mark the operative words — the ones carrying new information. Coverage follows emphasis:
the operative word usually wants to land on the listener's face, not the speaker's, because
the meaning of a line is the effect it has.

Also mark: lines that can play off-screen, lines that can be cut without losing sense, and
pauses that are dramatic rather than incidental.

## Sound and transition opportunities

Note where sound could carry across a cut before the picture does (J-cut), where a sound
continues past its image (L-cut), and where an on-screen sound source could motivate a
match cut. These notes live in the shot list and never enter a static prompt.

## Risk register

Two kinds, tracked separately.

**Practical / production risk:** locations that do not exist, crowd control, driving shots,
minors, animals, weather dependency, product availability.

**AI-generation risk:** the things a still-image model gets wrong. Flag them at analysis
time so panel design can avoid them rather than fight them.

| Risk | Typical failure | Mitigation at design time |
|---|---|---|
| Hands interacting with small objects | Extra fingers, object floating | Choose a moment where the grip is simple and partly occluded |
| Text, logos, signage | Garbled lettering | Keep text out of focus or out of frame; specify "no lettering" |
| Specific vehicle or product model | Mutated proportions, invented badges | Assign a dedicated reference and lock proportions in acceptance criteria |
| Crowds and background people | Duplicated faces, melted figures | Reduce count, push out of focus, or block out of frame |
| Reflections in glass and paint | Impossible geometry | Choose angles where reflection is soft or simplified |
| Mirrors | Wrong reflected content | Avoid, or frame so the mirror is not the subject |
| Two characters in physical contact | Fused limbs | Choose a moment of near-contact instead |
| Exact repeated identity across many panels | Face drift | Fewer, stronger identity anchors + edit-based iteration |

## Scripts that barely are scripts

Client material often arrives as a paragraph of intent, a voice-over track with no action,
or a mood description. Handle it directly:

- **VO-only script:** the images are unwritten, so the analysis has to invent the visible
  world. Say so explicitly in assumptions, then derive beats from the VO's argument
  structure — claim, evidence, turn, conclusion.
- **Mood paragraph:** extract the implied protagonist, the implied problem, and the implied
  resolution, and present that as the inferred narrative spine before designing anything.
- **Storyboard-less pack shot brief:** treat product obligations as the beat list, but still
  find a value change, or the film will have no shape.

In every case, state the inference in assumptions rather than silently inventing a story.
