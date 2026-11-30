# Timing, Dialogue, and Sound

Everything time-based and audible belongs in the shot list. None of it belongs in a static
image prompt.

## Contents

- [The boundary](#the-boundary)
- [Estimating duration](#estimating-duration)
- [Timecode](#timecode)
- [Dialogue coverage fields](#dialogue-coverage-fields)
- [Pauses and performance beats](#pauses-and-performance-beats)
- [Sound fields](#sound-fields)
- [J-cuts and L-cuts](#j-cuts-and-l-cuts)
- [Music](#music)
- [Silence](#silence)
- [Duration and the target](#duration-and-the-target)
- [What survives into a panel](#what-survives-into-a-panel)

## The boundary

| Fact | Shot list | Panel package (parent-shot section) | Static prompt |
|---|---|---|---|
| Estimated duration | Yes | Yes | **Never** |
| Timecode | Yes | Yes | **Never** |
| Dialogue text | Yes | Yes | **Never** |
| SFX / ambience | Yes | Yes | **Never** |
| Music cue | Yes | Yes | **Never** |
| J-cut / L-cut | Yes | Yes | **Never** |
| Performance pause | Yes | Yes | Only as a **visible** pose or expression |

The last row is the one that matters creatively. A pause has no sound and no duration in a
still frame, but it has a face: a held breath, a mouth about to open, a hand stopped
mid-gesture. Convert it into that.

## Estimating duration

Estimates, clearly labelled as estimates. Useful anchors:

- Dialogue: roughly 2.5 words per second for conversational delivery, plus explicit pauses.
- A reaction with no line: 1.5–4 seconds. Under 1.5 it reads as a flinch; over 4 it becomes
  a scene of its own.
- An insert the audience must *read* (a label, a screen, a number): at least 1.5 seconds.
- A hero product frame the audience must appreciate: 2–3 seconds.
- An establishing frame with new geography: 2–3 seconds; 1 second if it is a re-establish.
- A camera move that must complete on screen: the move's own duration plus a beat at each end.

Write durations in seconds with one decimal at most: `3.5s`, `2s`. The shot-list validator
accepts `3.5s`, `3.5 sec`, `4 seconds`, or `MM:SS`.

## Timecode

Running estimated start time from the head of the piece: `00:00`, `00:04`, `00:07`. Recompute
after any shot is added or removed rather than leaving stale values — a shot list whose
timecodes do not sum is worse than one with none.

For multi-minute films, `MM:SS` is enough. Frame-accurate timecode is a post-production
artifact, not a pre-production one.

## Dialogue coverage fields

Per shot, record what the shot *covers*, not the whole script:

```text
Covers: CHAR_B, "You already signed it." through the end of CHAR_A's pause.
Dialogue: CHAR_B (off-screen) — "You already signed it."
```

Mark whether the line is on-screen or off-screen, since an off-screen line changes what the
shot must contain (a listener, not a speaker). Mark the operative word if the framing depends
on it landing.

Also record the **entry and exit points**: where the shot picks up the line and where it
hands off. That is what tells the editor the cut is available.

## Pauses and performance beats

Record pauses explicitly with a duration, because they are the difference between a scene
that plays and one that races:

```text
Performance beat: CHAR_A holds for ~1.2s before answering; the hesitation is the beat, not
the line.
```

If a pause is the reason a shot exists, say so in the narrative purpose. Editors cut pauses
first unless they know they are load-bearing.

## Sound fields

Three separate fields; `None` is a legitimate value and the validator accepts it.

- **SFX** — discrete, synchronised sounds tied to visible events: a door latch, a folder
  landing, a handbrake, a boot on gravel. Note whether the source is on-screen, because an
  off-screen sound is a directing choice that often earns a look.
- **Ambience** — the bed: room tone, traffic, wind, HVAC, distant machinery. Changes in
  ambience are how an audience feels a location change before they see one.
- **Music** — cue name, entry point, and function.

## J-cuts and L-cuts

Record them at the boundary between two shots, naming both shot IDs:

```text
SC01-S060 → SC01-S070: J-cut. CHAR_B's line begins 0.5s before we cut to their single, so
the cut lands on the listener's reaction rather than the speaker's mouth.
```

```text
SC02-S090 → SC03-S010: L-cut. The garage ambience continues 1.5s over the exterior frame,
so the location change registers visually before it registers aurally.
```

These are the most commonly forgotten annotations and the ones that most change how a scene
feels. They cost nothing to record.

## Music

Note the cue, its entry, and what it is doing. "Music rises" is not a note; "cue enters under
the folder insert and sustains a single unresolved chord until the answer" is.

If the film is music-led — most brand and institutional work is — the music structure is
effectively the edit structure. Map the beats to the cue's sections in the treatment, and
let shot durations follow the phrasing rather than fighting it.

## Silence

Silence is a cue. Mark it: `Music: out — silence from SC02-S050 to the end of the scene`.
An audience notices the absence of a bed immediately, which is why it works.

## Duration and the target

Sum the estimates and compare to the target duration. Report the sum, the target, and the
delta explicitly in the editorial audit. If the delta is more than roughly 15%, the shot list
needs restructuring, not trimming.

For a hard-duration deliverable (a 30-second spot, a 6-second bumper), the sum is a
constraint, not an observation. State which shots are the flex.

**Delivering one scene of a longer piece:** compare against that scene's own allocation, not
the whole film's runtime, or the check fires every time and stops meaning anything. Say which
allocation you used. Running under a whole-film target is not a defect to be padded away —
adding shots to reach a number is exactly how coverage becomes redundant.

## What survives into a panel

From all of the above, exactly one thing crosses into the image: **the visible state of a
performance at the chosen instant.**

```text
SHOT LIST   CHAR_A holds a 1.2s pause before answering; the line lands on CHAR_B's face.
PANEL       Selected moment: the middle of the pause.
PROMPT      Her lips are closed and slightly compressed, eyes fixed on him, chin fractionally
            raised; her hands rest still on the folder.
```

The prompt does not mention the pause, its length, the line, or the fact that an answer is
coming. It describes a face that a viewer would read as *about to answer* — which is what the
pause looks like.
