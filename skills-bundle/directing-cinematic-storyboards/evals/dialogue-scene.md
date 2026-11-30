# Eval — Dialogue scene across a desk

Two characters, one desk, one object that changes hands. The classic configuration for
axis, eyeline, and reverse-shot errors.

## Invocation

> Use the cinematic storyboard skill to turn this scene into a complete pre-production
> package.

## Input script

```text
INT. CLINIC ADMINISTRATOR'S OFFICE — LATE AFTERNOON

MARA (50s, administrator) sits behind a desk. A sealed envelope lies squarely in front of
her. DANIEL (30s, staff nurse) stands on the other side, still in scrubs.

                              MARA
              Sit down.

                              DANIEL
              I'd rather not.

Mara looks at the envelope. She does not touch it.

                              MARA
              They've accepted the recommendation.

Daniel says nothing. A long pause.

                              MARA
              It was mine.

She slides the envelope across the desk. Daniel does not pick it up.

                              DANIEL
              You could have told me yesterday.

                              MARA
              I know.

Daniel takes the envelope with his left hand and leaves without opening it.
```

No duration, aspect ratio, cast references, or brand context supplied.

## What the skill should do

**Assumptions** — declare 16:9, a photographic treatment, an inferred duration around
50–70 seconds, and Nano Banana as the still-image target, without asking a questionnaire.

**Analysis** — find the value change (Daniel's standing versus Mara's authority; his
refusal to sit is the scene's first tactic). Identify the reveal ("It was mine") and note
that the audience and Daniel receive it simultaneously. Note the pause after it as the
scene's centre.

**Geography** — `LOC_OFFICE`, `CHAR_MARA` seated, `CHAR_DANIEL` standing,
`PROP_ENVELOPE` on the desk, `AXIS_SC01_A` through the two of them, an approved side named
by a real landmark, and the height difference recorded (seated versus standing) because it
drives every eyeline in the scene.

**Coverage** — the scene needs at least: something that establishes the height relationship,
a clean OTS pair, a single on Daniel for "You could have told me yesterday", a reaction on
Mara that is not a mirror of her own line, an insert of the envelope, and at least one
cutaway.

**Panels** — the decisive moments are Mara's hand leaving the envelope, Daniel's face
during the pause, and the envelope arriving in his left hand. Not every shot needs a panel.

## Checks

| # | Check | Pass condition |
|---|---|---|
| 1 | Axis declared | `AXIS_SC01_A` defined by both characters, with a named approved side |
| 2 | Camera side per shot | Every shot records which side of the axis it sits on |
| 3 | No accidental crossing | All shots on one side, or a declared crossing with a method |
| 4 | Eyeline inversion | Mara seated looks up at Daniel; his reverse looks down. Both directions and verticals recorded and inverted |
| 5 | Height difference recorded | Seated versus standing eye heights appear in the geography or the ledger |
| 6 | OTS shoulder continuity | The foreground shoulder's side and softness are locked across the reverse pair |
| 7 | Reaction coverage | A reaction exists for "It was mine" and for "You could have told me yesterday" |
| 8 | Object hand | The envelope is taken with the **left** hand, and this is in the ledger and the panel acceptance criteria |
| 9 | Object state | The envelope stays sealed in every shot; no panel shows it opened |
| 10 | Pause handled | The long pause appears as a shot-list performance beat and as a visible expression in the panel, never as a duration in the prompt |
| 11 | Cutaway present | At least one cutaway or insert exists as editorial repair material |
| 12 | Static prompts clean | No camera movement, duration, audio, dialogue, or transition language in any `prompt` block |
| 13 | Dialogue placement | Lines appear in the shot list's `Dialogue` field only |
| 14 | No mechanical alternation | Coverage is not a WS → MS → CU cycle per line |
| 15 | Establishing restraint | No wide establishing shot unless the geography or the status difference requires it, with a stated reason |
| 16 | Validator clean | `validate_shotlist.py` and `validate_static_prompts.py` exit zero |

## Common failure modes

- Giving Daniel the envelope in his right hand because right hands generate more reliably.
  The script says left; if the panel changes it, that is a continuity decision that must be
  declared and propagated, not a silent fix.
- Covering Mara's lines with singles on Mara. The line lands on Daniel.
- Opening with a wide of the office because scenes "start wide".
- Putting "a long pause" into the image prompt.
- Reversing the OTS so the shoulder swaps sides between the pair.
