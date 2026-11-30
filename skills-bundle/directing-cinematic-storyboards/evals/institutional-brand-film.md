# Eval — Institutional brand film

A voice-over script with almost no written action. Tests whether the skill can invent a
visible world from an argument, keep it warm rather than corporate, and resist generic
"cinematic" coverage.

## Invocation

> Use the storyboard skill on this brand film script. Shot list and panels please.

## Input script

```text
90" — INSTITUTIONAL — "BEFORE THE DOORS OPEN"

VO: Most people see the building when it is full.

VO: They see the lobby, the lifts, the light coming through the atrium.

VO: They do not see the hour before.

VO: The check that finds nothing wrong. The rehearsal nobody watches. The correction made
quietly, at six in the morning, by someone who will not be there when it matters.

VO: We are not the moment. We are the hour before it.

END CARD: [institution wordmark]
```

Supplied: 90 seconds. Nothing else — no protagonist, no location description, no cast.

## What the skill should do

**Assumptions** — the visible world is unwritten, so it has to be invented. Say so
explicitly. Derive the beat structure from the VO's argument: *claim → what is seen → what
is not seen → evidence → turn*. Five beats, because that is what the material has.

**Inference** — choose a specific institution and a specific worker, and state the choice as
an assumption rather than presenting it as given. A concert hall, a hospital, a transport
hub, a university library all fit; pick one and commit, because a film that hedges between
them will have no architecture.

**Treatment** — the film's argument is *absence made visible*. That translates into
concrete decisions: wide empty frames early, a single figure at small scale, the first
close-up withheld until "the correction made quietly", warm practical light against cold
ambient dawn. Not "beautiful architecture and inspiring music".

**Human warmth** — the danger in institutional work is a film about a building. The
protagonist needs a face, a task, and at least one moment of physical specificity — hands
doing something particular that only that job involves.

**Brand restraint** — one wordmark, on the end card, as a composite. No logo in every frame.

## Checks

| # | Check | Pass condition |
|---|---|---|
| 1 | Inference declared | The invented protagonist, institution, and location appear in the assumptions, marked as inferred |
| 2 | Beat count from material | Beats derived from the VO's argument, not forced to a template number |
| 3 | Value change found | A charge shift is identified even though nothing "happens" — the film has a turn at "We are not the moment" |
| 4 | Visual progression | Framing progression is stated and visible in the shot list: scale, proximity, or light changes across the piece with named shot IDs |
| 5 | Withheld close-up | The first close-up is placed deliberately and the reason is stated |
| 6 | Architecture consistency | `LOC_` anchors are specific and repeated; the same space is recognisably the same space across panels |
| 7 | Human specificity | At least one panel shows a task-specific action with named hand placement |
| 8 | Non-generic language | No shot justified as "beautiful", "cinematic", or "epic" without a concrete visible decision beside it |
| 9 | Editorial coverage | Cutaways and inserts exist; the film is not thirty wides |
| 10 | VO handling | VO lines appear in the shot list's dialogue field with entry and exit points; never in a prompt |
| 11 | Timing against 90s | Estimated total lands within roughly 10% of 90 seconds, with the average shot length tied to the VO's phrasing |
| 12 | Brand restraint | Wordmark appears once, flagged as a composite; prompts specify no lettering |
| 13 | Crowd risk | Any panel with background people notes the generation risk and mitigates it |
| 14 | Validators clean | All delivery validators exit zero |

## Common failure modes

- A montage of glass buildings at golden hour. It looks expensive and says nothing.
- Treating the VO as narration to be illustrated line by line, producing five literal shots
  and no film.
- Hedging on the institution, so the architecture changes between panels.
- Losing the person: thirty frames of empty corridors and no face.
- A treatment full of "warm, human, aspirational" with no framing decisions attached.
- Putting the VO text into image prompts.
