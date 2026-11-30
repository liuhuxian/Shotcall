# Editorial Coverage

Reading the shot list as the editor who has to cut it, and designing the transitions between
frames.

## Contents

- [The editor's question](#the-editors-question)
- [What every scene needs](#what-every-scene-needs)
- [Coverage that is actually missing](#coverage-that-is-actually-missing)
- [Redundancy](#redundancy)
- [Jump-cut risk](#jump-cut-risk)
- [Safety coverage](#safety-coverage)
- [Shot count and duration](#shot-count-and-duration)
- [Transitions and match cuts](#transitions-and-match-cuts)
- [Transition vocabulary](#transition-vocabulary)
- [Writing a match cut](#writing-a-match-cut)
- [Where transitions must not appear](#where-transitions-must-not-appear)
- [Editorial checklist](#editorial-checklist)

## The editor's question

Not "is this a nice shot" but "what do I cut to, and what do I cut away from, when the
performance in the middle of this take falls apart?"

A shot list that answers that question is a production document. One that doesn't is a
wish list.

## What every scene needs

Not every item every time — the point is to make the omission conscious.

| Need | Satisfied by | Skip when |
|---|---|---|
| Geography | Establishing shot, or a wide inside a moving shot, or a two-shot that shows the space | The space is already known, or the meaning depends on withholding it |
| Master / continuous coverage | A shot that runs the whole beat | Short spots; heavily designed single-shot scenes |
| Main performance | Singles or a sustained two-shot on the character carrying the beat | — |
| Dialogue editing | Coverage on both speakers, or a listener single | Voice-over-driven pieces |
| Reactions | A single on whoever the line lands on | Nobody is affected by the line, which usually means the line is cuttable |
| Inserts | Detail of the object the beat turns on | No object is involved |
| Cutaways | A detail outside the action | Never skip in dialogue scenes — this is your repair kit |
| Pacing adjustment | Alternate lengths, entrances, exits | — |
| Transition options | A frame that connects graphically or aurally to the next scene | — |
| Continuity repair | A cutaway that lets two mismatched frames sit together | — |
| Sound bridge | A shot that can carry incoming or outgoing sound | — |
| Safety | A second angle on anything hard to get right | The shot is trivially reliable |

## Coverage that is actually missing

The gaps that show up in edit, in rough order of frequency:

1. **No reaction on the person who is changed by the line.** The most common and most costly.
2. **No cutaway anywhere in a dialogue scene.** Nothing to cut to when two takes won't join.
3. **No exit or entrance.** Characters teleport between scenes.
4. **No clean single on the character whose decision the scene is about.**
5. **No detail of the object the plot turns on.**
6. **No frame that establishes the new geography after a move.**
7. **No alternate for the shot with the hardest AI-generation risk** (hands, text, a specific
   vehicle). In generated storyboards, the safety shot is a second panel design, not a
   second take.

## Redundancy

Two shots are redundant when they share **purpose, size, and subject** within a scene and
nothing has changed between them. Merge or cut one.

Also look for:

- Repeated compositions across different scenes that make the film feel static.
- Two angles on the same information where one would be stronger.
- The impressive orphan — a shot with no purpose label that survives because it looks good.
  Give it a job or delete it.
- Coverage of a line that is already cuttable. If the line goes, so does the shot.

Deleting a shot is a directing decision worth stating: "SC02-S040 removed — the reaction in
S030 already carries the beat and the extra angle diluted it."

## Jump-cut risk

Two shots of the same subject cut together will read as a jump unless one of these is true:

- The **size** changes substantially (roughly a third of the frame or more).
- The **angle** changes by roughly 30° or more.
- The **subject** changes.
- The cut is **on action** with matching states.
- The jump is **intentional** and reads as punctuation.

Flag every adjacency in the shot list that fails all five. The fix is usually a size change,
a cutaway between them, or merging the two into one shot.

## Safety coverage

At least one `Safety` shot per scene that contains any of: a difficult performance beat, a
hand-and-object interaction, visible text or signage, a specific product or vehicle, or a
match cut the whole sequence depends on.

For AI storyboards specifically, safety means an alternative panel design that gets the same
information across with less generation risk — a tighter crop that excludes the hands, an
angle where the logo is not legible, a moment where the two characters are not touching.

## Shot count and duration

Sum the estimated durations and compare with the target:

- **Over target** — the shot list is a plan for a longer film. Cut shots, not seconds; a
  30-second spot with forty shots is not a shot list, it is a trailer.
- **Under target** — either shots are running longer than estimated (fine, say so) or beats
  are missing.
- **Wildly variable average shot length with no pattern** — the rhythm is accidental. Tie it
  to the treatment's pacing argument.

Rough guide for estimating: a reaction with no dialogue rarely holds under 1.5 seconds or
over 4; a line of dialogue is roughly 2.5 words per second plus its pauses; a hero product
frame that has to be read needs at least 2 seconds.

## Transitions and match cuts

Every scene boundary and every notable in-scene cut gets a transition decision recorded in
the shot list's `Transition in` and `Transition out` fields.

## Transition vocabulary

| Transition | What it is | Good for |
|---|---|---|
| Hard cut | No device | The default; most cuts should be this |
| Match on action | Movement continues across the cut | Invisible continuity; compresses time |
| Graphic match | Shape, line, or mass repeats across the cut | Connecting ideas across space or time |
| Shape match | A specific silhouette repeats | Product-to-world associations |
| Motion match | Direction and speed of movement continue | Travel montages |
| Eyeline match | A look, then what is looked at | Binding a person to a place or object |
| Colour match | A dominant colour carries over | Softening a hard scene change |
| Sound bridge | Audio from the next scene starts under the current picture | Pulling the audience forward |
| J-cut | Incoming audio precedes incoming picture | Dialogue scenes; anticipating an arrival |
| L-cut | Outgoing audio continues over incoming picture | Letting a reaction breathe |
| Foreground wipe | An object passes close to the lens and covers the frame | Hiding a cut; changing location cheaply |
| Smash cut | An abrupt cut between highly contrasting frames | Shock, joke, hard turn |
| Dissolve | Cross-fade | Time passing, or a dreamlike link |
| Fade to black / from black | Frame goes to black | Act boundaries |
| Invisible cut | A cut disguised inside a whip, a pass-by, or darkness | Apparent oners |

## Writing a match cut

A match cut note must describe the actual geometric or tonal connection, with frame
positions and scale. Otherwise nobody can execute it and the panels will not line up.

```text
SC02-S080 → SC03-S010 (graphic match)
Out: the circular coffee cup rim fills the lower-right quadrant, roughly one-third of frame
height, warm brown against a pale desk.
In:  the vehicle's wheel occupies the same lower-right quadrant at the same diameter, dark
tyre against pale concrete.
Both frames share the horizon at the upper third and the same warm-to-cool shift.
```

Both panels then get acceptance criteria referencing the shared position and scale, so the
match survives generation.

## Where transitions must not appear

Transition notes live in the shot list and in the panel package's parent-shot section. They
never appear inside a static image prompt. A prompt containing "match cut to", "dissolve
into", or "cut to" is asking a still-image model to render an edit, and the result is
usually a split-screen or a double exposure. See
[static-storyboard-protocol.md](static-storyboard-protocol.md).

The same applies to J-cuts, L-cuts, and sound bridges — they are audio-editorial facts and
have no visible existence in a single frame.

## Editorial checklist

- [ ] Does each scene have geography, or a deliberate reason not to?
- [ ] Is there a reaction for every line that changes someone?
- [ ] Is there at least one cutaway per dialogue scene?
- [ ] Are entrances and exits covered?
- [ ] Does every shot have a purpose label, and are there no duplicate purpose+size+subject pairs?
- [ ] Has every adjacency been checked for jump-cut risk?
- [ ] Is there a `Safety` shot for every high-risk beat?
- [ ] Does the total duration match the target within a sensible margin?
- [ ] Does every match cut describe positions and scale on both sides?
- [ ] Are all transition notes confined to the shot list and parent-shot sections?
