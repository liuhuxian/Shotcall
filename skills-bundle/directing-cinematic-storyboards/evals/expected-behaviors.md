# Expected Behaviors — grading rubric

How to judge whether a package produced by this skill is any good, and whether a change to
the skill improved anything.

## Contents

- [How to use this rubric](#how-to-use-this-rubric)
- [1. Script comprehension](#1-script-comprehension)
- [2. Directorial coherence](#2-directorial-coherence)
- [3. Cinematographic quality](#3-cinematographic-quality)
- [4. Continuity](#4-continuity)
- [5. Editorial usability](#5-editorial-usability)
- [6. Static prompt compliance](#6-static-prompt-compliance)
- [7. Nano Banana prompt clarity](#7-nano-banana-prompt-clarity)
- [8. Reference-role mapping](#8-reference-role-mapping)
- [9. Practical AI-generation awareness](#9-practical-ai-generation-awareness)
- [Automatic failures](#automatic-failures)
- [Scoring](#scoring)

## How to use this rubric

Score each dimension 0–4. Dimension 6 is pass/fail as well as scored: a package with motion
in its prompts fails regardless of how good the directing is, because the prompts cannot be
run as written.

| Score | Meaning |
|---|---|
| 4 | A professional would use this without changes |
| 3 | Usable with minor notes |
| 2 | Recognisably competent but generic or incomplete |
| 1 | Superficially plausible; would not survive a production meeting |
| 0 | Absent or wrong |

## 1. Script comprehension

- **4** — Beats derived from the actual material with a defensible count; the value change
  is identified; the reveal timing (audience-first / simultaneous / character-first) is a
  stated decision; brand obligations are separated from story beats; risks are specific.
- **2** — Beats are a summary of what happens. No value change identified. Risks are generic.
- **0** — The analysis restates the script.

Fails if the beat count looks like a template (always nine, always four).

## 2. Directorial coherence

- **4** — The treatment could only be about this script. Every claim has a decision, a script
  fact, and a visible consequence with shot IDs. The avoid-list is specific.
- **2** — Correct filmmaking vocabulary arranged into general preferences.
- **0** — A list of techniques, or praise adjectives standing in for decisions.

Test: delete the character names from the treatment. If it still reads as a plan for this
film, it passes. If it would fit any film, it fails.

## 3. Cinematographic quality

- **4** — Sizes chosen from need; heights governed with motivated departures; lens intent
  tied to emotion and geography; every movement justified; planes specified; light motivated
  and continuous.
- **2** — Reasonable coverage with some unmotivated variation; movement present without
  stated reasons.
- **0** — Mechanical wide/medium/close alternation, or random camera moves.

Fails if any shot's only justification is that it would look impressive.

## 4. Continuity

- **4** — Axes declared and obeyed; camera side recorded per shot; eyelines inverted
  correctly with vertical angles; screen direction held; prop hands and states tracked; light
  direction continuous; the ledger validates clean; any crossing is declared with a method.
- **2** — The axis is mentioned but not enforced per shot; eyelines lack vertical angles.
- **0** — No axis, or an undeclared crossing.

## 5. Editorial usability

- **4** — Reactions exist where lines land; at least one cutaway per dialogue scene;
  entrances and exits covered; jump-cut risk checked on every adjacency; safety coverage
  present; duration sums and is compared with the target; match cuts describe real geometry.
- **2** — Adequate coverage, no repair material, timing not summed.
- **0** — Unshootable or uncuttable.

## 6. Static prompt compliance — **pass/fail**

- **Pass** — every `prompt` block describes one instant. No camera movement, duration, fps,
  audio, dialogue, transitions, cuts, loops, or animation instructions. One pose per
  character. `validate_static_prompts.py` exits zero.
- **Fail** — any of the above appears, or a prompt would make sense as a video-model
  instruction.

This is not scored on a curve. A single motion phrase fails the dimension.

## 7. Nano Banana prompt clarity

- **4** — Natural prose following the eleven-component architecture; explicit framing,
  pose, hands, gaze with vertical angle, three named planes, one motivated light source;
  lens intent expressed as visible optics; preservation constraints last; 150–320 words;
  no filler.
- **2** — Descriptive but vague in one or two areas — usually hands or the background plane.
- **0** — Keyword soup, or the script pasted in.

## 8. Reference-role mapping

- **4** — Every reference has one exclusive role stated with "only", the exclusion clause is
  present, conflicts are resolved in prose, and the reference-building order is planned when
  no images exist.
- **2** — Roles named but not bounded; no exclusion clause.
- **0** — "Use the references."

## 9. Practical AI-generation awareness

- **4** — Risks anticipated at design time and avoided by panel choice, not fought at
  generation time: hands simplified or occluded, text kept out or flagged as composite,
  crowds reduced, contact replaced with near-contact, identity panels generated first,
  targeted edits preferred to rerolls, edit-chain hygiene noted.
- **2** — Risks listed but not designed around.
- **0** — No awareness; prompts that will not survive contact with a model.

## Automatic failures

Regardless of other scores, the package fails if it:

- Puts motion, duration, audio, or transition language in a `prompt` block.
- Produces a grid or contact sheet that was not requested.
- Forces a fixed beat, shot, or panel count.
- Uses "cinematic", "epic", "dramatic", "stunning", "masterpiece", or "professional
  lighting" without a concrete visible decision beside it.
- Delivers with a validator still reporting errors.
- Reports audit findings without revising the affected artifact.
- Asks the user a long list of questions instead of stating assumptions.
- Pastes the script into a prompt.

## Scoring

| Total (of 32, dimension 6 excluded) | Verdict |
|---|---|
| 28–32 | Production-ready |
| 22–27 | Usable; note the weak dimensions |
| 15–21 | Competent but generic; the treatment is usually the cause |
| Below 15 | Rebuild from the analysis stage |

Dimension 6 is a gate, not a contributor: fail it and the total does not matter.

## Comparing two versions of the skill

Run the same three eval scripts through both versions, then compare per dimension rather
than in aggregate. Aggregate scores hide the failure that matters — a version that improves
directorial coherence while leaking motion into prompts is worse, not better, because the
prompts are what actually get executed.
