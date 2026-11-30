# Audit System

Five internal audits, then the validators, then the revision. Finding a problem and
reporting it is half the job; the deliverable is the corrected package.

## Contents

- [How to run an audit](#how-to-run-an-audit)
- [Director audit](#director-audit)
- [Cinematography audit](#cinematography-audit)
- [Continuity audit](#continuity-audit)
- [Editorial audit](#editorial-audit)
- [Static-prompt audit](#static-prompt-audit)
- [Severity](#severity)
- [The revision rule](#the-revision-rule)
- [Recording corrections](#recording-corrections)
- [Deliberate violations](#deliberate-violations)
- [Validator commands](#validator-commands)

## How to run an audit

Each audit is a separate pass with a single lens. Do not merge them — a combined read
finds the loudest problem in each category and misses the rest.

Every finding names an ID (`SC02-S040`, `PNL_SC01_S030_B`, `AXIS_SC01_A`), states what is
wrong in one sentence, and states the fix. Findings without IDs cannot be acted on.

## Director audit

- Does every shot have a narrative purpose that is not "coverage"?
- Does the visual treatment actually reflect *this* script, or would it fit any script?
- Is the emotional progression visible in the framing, height, and negative-space choices —
  not only asserted in the treatment?
- Does camera behaviour follow a coherent philosophy across the piece?
- Are the hero shots earned by the beats that precede them?
- Does any shot exist only because it would look attractive?
- Has repetitive coverage been removed?
- Where two options exist, has the simpler and stronger one been chosen over the ornamental one?
- Does the piece answer its own stated objective and audience takeaway?

Typical finding:

```text
SC02-S050 — Crane-up at the end of the scene has no narrative purpose; the beat has already
resolved on the reaction in S040. Fix: cut S050 and hold S040 an extra beat.
```

## Cinematography audit

- Is every shot size chosen from need rather than variation?
- Are angle and camera height motivated, and are departures from the governing height tied to
  a beat?
- Does lens intent support the emotion and the geography, and is it translated into visible
  optics in the prompt?
- Does each composition have a clear visual hierarchy — is the first read unambiguous?
- Is every camera movement motivated by following, revealing, changing relationship, or
  establishing?
- Is any movement present only to make the shot feel expensive?
- Are the three planes coherent and specified, including deliberate emptiness?
- Does each shot's light have a source a viewer could point to?
- Does key direction remain continuous across shots that will cut together?

Typical finding:

```text
SC01-S040 / SC01-S050 — Reverse pair has the key from camera-left in both, which places it on
opposite sides of the room. Fix: S050 key comes from camera-right, motivated by the same
window.
```

## Continuity audit

Walk the shot list in cut order and check each pair:

- 180-degree rule and camera side of axis.
- Screen direction: entry edge, exit edge, travel direction.
- Eyelines: frame direction, vertical angle, relative height, and the reverse's inversion.
- Prop states: which hand, orientation, open/closed, full/empty, clean/damaged.
- Wardrobe and hair, including progressive states that must be monotonic.
- Product and vehicle details: model, proportions, trim, badging, paint, wheels.
- Damage, dirt, moisture, and wear states.
- Time of day and weather.
- Location geometry: the fixed relationships between architectural anchors.
- Light direction and quality.

Then run `check_continuity_ledger.py` to catch what the walk missed.

Typical finding:

```text
SC01-S060 → SC01-S070 — PROP_FOLDER is in CHAR_A's right hand in S060 and her left in S070
with no visible transfer. Fix: left hand in S070; update the ledger and the acceptance
criteria for PNL_SC01_S070_A.
```

## Editorial audit

- Coverage gaps: geography, reactions, inserts, cutaways, entrances, exits.
- Missing reactions on lines that change someone.
- Redundant shots sharing purpose, size, and subject with nothing changed between them.
- Jump-cut risk on every adjacency: size change, angle change, subject change, match on
  action, or intent — at least one must be true.
- Match-cut feasibility: do both frames actually share position and scale?
- Dialogue edit points: is there somewhere to cut on every line?
- Transition logic: does each scene boundary have a decision?
- Timing versus target: sum the durations and report the delta.
- Excessive shot count for the duration.
- Insufficient safety coverage on high-risk beats.

Typical finding:

```text
SC03 — No cutaway anywhere in the scene; if the two singles do not join, there is nothing to
cut to. Fix: add SC03-S045, insert of the keys on the counter, priority Safety.
```

## Static-prompt audit

Per prompt block:

- Exactly one frozen moment.
- No camera movement of any kind.
- No temporal action sequence.
- No duration, no fps.
- No audio, music, SFX, ambience, dialogue, or voice-over.
- No transition or match-cut language.
- One clear pose per character, every limb accounted for.
- Clear hand placement wherever hands are visible.
- Clear gaze with frame direction and vertical angle.
- Clear subject position and scale.
- Foreground, midground, and background all specified.
- Explicit, exclusive reference roles plus the exclusion clause.
- No contradictions with the shot list, the geography, or the ledger.
- No generic adjective padding and no quality filler.
- Nothing that would make sense only as an instruction to a video model.

Then run `validate_static_prompts.py` over the panel file. The script catches the mechanical
violations; the human-judgment ones — contradictions, wrong decisive moment, padded
adjectives — are yours.

Typical finding:

```text
PNL_SC02_S080_A — Prompt contains "the camera pushes in as she turns". Two violations: camera
movement and a temporal action. Fix: split into PNL_SC02_S080_A (wide, head not yet turned)
and PNL_SC02_S080_B (tight, head turned, gaze landed).
```

## Severity

| Level | Meaning | Action |
|---|---|---|
| **Error** | Breaks the package — an axis violation, motion in a prompt, a missing required field | Must be fixed before delivery |
| **Warning** | Very likely wrong — an unmotivated angle change, a missing reaction, an unspecified foreground | Fix, or state the defence explicitly |
| **Review** | A judgment call the script cannot make — is this the right decisive moment, is this hero shot earned | Resolve deliberately and say why |

## The revision rule

**Do not merely report audit failures.** Revise the affected artifact:

| Finding | What gets rewritten |
|---|---|
| Axis violation | The shot list entry and the geography map, plus every affected panel |
| Motion in a prompt | The prompt, and possibly the panel count for that shot |
| Missing reaction | The shot list gains a shot; timing and timecodes recompute |
| Identity anchor too weak | The continuity bible, plus the reference plan |
| Duration over target | Shots are cut, not compressed; the treatment's pacing claim updates |
| Unmotivated hero shot | The shot is cut or given a purpose in the treatment |

Then re-run the audits and the validators on the revised material. A package delivered with
known outstanding errors is not delivered.

## Recording corrections

Close the package with a short list — the IDs that changed and why, one line each:

```text
CORRECTIONS APPLIED
- SC01-S050: camera moved to the A-side; it had crossed AXIS_SC01_A with no motivated method.
- SC01-S070: PROP_FOLDER returned to the right hand for consistency with S060.
- SC02-S050: crane-up cut; the beat resolves on S040.
- SC03-S045: insert of the keys added as Safety coverage (no cutaway existed in the scene).
- PNL_SC02_S080: split into A and B; the single prompt described a camera push.
- Total estimated duration recalculated: 31.5s against a 30s target; SC01-S010 shortened by 1.5s.
```

This is the most-read part of a revision. Keep it factual and short.

## Deliberate violations

Some rules are broken on purpose. An intentional axis cross, a deliberate jump cut, a denied
looking room, a shot that holds far past comfort. These are directing decisions and must be
declared, not discovered:

```text
DELIBERATE: SC02-S060 crosses AXIS_SC02_A. Method: CHAR_A physically crosses the line on
screen in S055, so the axis re-forms with them. The reversal marks the moment they stop
negotiating and start refusing.
```

An undeclared violation is an error. A declared one with a named method is a choice. The
difference is entirely in whether the method that makes it legible was chosen on purpose.

## Validator commands

```bash
python3 scripts/validate_shotlist.py <project>/06-shot-list.md
```

```bash
python3 scripts/validate_static_prompts.py <project>/07-panels.md
```

```bash
python3 scripts/check_continuity_ledger.py <project>/continuity-ledger.json
```

```bash
python3 scripts/validate_skill_structure.py .claude/skills/directing-cinematic-storyboards
```

All four accept `--help`. The first three accept `--strict` to fail on warnings as well as
errors. Non-zero exit means something needs fixing before delivery.
