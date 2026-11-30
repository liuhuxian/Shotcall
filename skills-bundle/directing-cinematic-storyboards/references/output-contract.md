# Output Contract

The exact shapes the deliverables take. The validators parse these formats, so deviating
from them silently disables the checks.

## Contents

- [Delivery order](#delivery-order)
- [ID formats](#id-formats)
- [Shot-list format](#shot-list-format)
- [Required shot fields](#required-shot-fields)
- [Panel package format](#panel-package-format)
- [Static prompt blocks](#static-prompt-blocks)
- [Continuity ledger](#continuity-ledger)
- [Tables vs headings](#tables-vs-headings)
- [File layout for a delivered project](#file-layout-for-a-delivered-project)
- [What never appears in the output](#what-never-appears-in-the-output)

## Delivery order

Full package mode, in this order:

1. Assumptions
2. Script analysis
3. Directorial treatment
4. Visual continuity bible
5. Scene geography
6. Professional shot list
7. Static storyboard panel packages
8. Continuity report
9. Final audit (including corrections applied)

Shot-list-only mode delivers 1, 3, 5, 6 and a short continuity summary. Prompt-package-only
mode delivers 7 plus a continuity report and a static-prompt audit. Review mode delivers
findings, corrections, and the revised material.

## ID formats

```text
SC01                 Scene — two digits, screen order
SC01-S030            Shot — scene ID, hyphen, S + three digits in tens
PNL_SC01_S030_A      Panel — parent shot with underscores, trailing letter
B03                  Beat
CHAR_A               Character
LOC_GARAGE           Location
PROP_ENVELOPE        Prop
VEHICLE_A            Vehicle
AXIS_SC01_A          Axis
EYE_SC01_01          Eyeline pair
```

Number shots in tens so insertions (`S025`) never force a renumber. IDs are permanent once
issued; a deleted shot's ID is retired, not reused.

## Shot-list format

Two layers per scene: a compact overview table for scanning, and one detail record per shot
for the fields that need sentences.

The overview table is optional and ignored by the validator:

```markdown
| Shot | Size | Angle | Movement | Dur | Priority | Purpose |
|---|---|---|---|---|---|---|
| SC01-S010 | MWS | Level | Static | 3.5s | Essential | GEOGRAPHY |
| SC01-S020 | OTS MCU | Level | Static | 4s | Essential | PERFORMANCE |
```

The detail record is what `validate_shotlist.py` parses. Heading, then `- Field: value` lines:

```markdown
### Shot SC01-S010
- Scene ID: SC01
- Shot ID: SC01-S010
- Timecode: 00:00
- Duration: 3.5s
- Covers: Scene opening through CHAR_B's entrance
- Beat: B01
- Narrative purpose: Establish that CHAR_A is alone with the folder before anyone arrives
- Audience information: The room, the folder's position, and that CHAR_A has been waiting
- Audience emotion: Low-grade anticipation
- Shot size: MWS
- Camera angle: Level
- Camera height: Seated eye level
- Camera orientation: Facing the corridor door across the desk
- Lens intention: Approximately 40mm, neutral proportions, deep enough to hold the door
- Camera position: A-side of the axis, two metres from the desk's near edge
- Camera movement: Static
- Subject movement: None
- Blocking: CHAR_A seated at the desk's far side, squared to camera, folder centred
- Performance beat: Waiting; hands still, gaze unfocused toward the door
- Composition: CHAR_A on the centre line, door visible in the upper left third
- Foreground: Near edge of the desk, out of focus along the lower frame
- Midground: CHAR_A and the folder
- Background: Corridor door, closed, and the pale wall
- Focus target: CHAR_A's face
- Focus behaviour: Locked
- Axis ID: AXIS_SC01_A
- Camera side of axis: A-side (window wall)
- Screen direction: CHAR_A faces camera; door is frame left
- Eyeline: Toward the door, frame left and level
- Lighting intention: Window key camera-left, soft, low afternoon sun; no fill on the door side
- Dialogue: None
- SFX: Corridor door latch, off-screen, at the end of the shot
- Music: None
- Transition in: Fade from black
- Transition out: Hard cut
- Match-cut opportunity: None
- Continuity dependencies: PROP_FOLDER closed and centred; CHAR_A wardrobe state W1
- AI-generation risks: Door hardware detail; keep out of focus
- Priority: Essential
```

Field names are matched case-insensitively with punctuation ignored, so `Shot size`,
`Shot Size`, and `shot-size` are all fine. `None` and `N/A` are valid values. `TBD`, `TODO`,
`FIXME`, `???`, and unreplaced `[brackets]` are flagged as placeholders.

## Required shot fields

The validator requires these; the rest are strongly recommended and warned about if absent.

`Scene ID` · `Shot ID` · `Duration` · `Narrative purpose` · `Shot size` · `Camera angle` ·
`Camera movement` · `Screen direction` · `Axis ID` · `Continuity dependencies` · `Priority`

Priority must be one of: `Essential`, `Hero`, `Editorial coverage`, `Safety`, `Optional`.

## Panel package format

Heading, then the five blocks in this order. Prose sections, not a table — these fields
contain sentences.

````markdown
### Panel PNL_SC01_S030_A

**PARENT SHOT INFORMATION**
- Parent shot: SC01-S030
- Narrative purpose: …
- Director's intent: …
- Parent-shot camera movement (context only, never in the prompt): Slow push from MWS to MCU

**SELECTED STATIC MOMENT**
- Selected frozen moment: …
- Static camera specification: …
- Visible blocking: …
- Eyeline: …
- Screen direction: …
- Axis status: On the approved A-side of AXIS_SC01_A; no crossing

**STATIC IMAGE PROMPT**
- Required references: …
- Reference-role mapping: …

```prompt
Create a single static cinematic storyboard frame in 16:9…
…
This is one frozen story moment, not a sequence or video.
```

**CONTINUITY CONTRACT**
- Inherits from PNL_SC01_S020_A: …
- Changes from PNL_SC01_S020_A: …
- Continuity dependencies: …
- Generation risks: …

**ACCEPTANCE CRITERIA**
Accept only if:
- …

Reject for:
- …
````

The parent-shot camera movement line exists so a human reading the board understands the
shot. It is explicitly labelled as context and sits outside the prompt block.

## Static prompt blocks

Prompt text goes in a fenced block tagged ` ```prompt `. Everything inside such a block is
treated by the validator as text sent to the image model.

- One `prompt` block per panel.
- Use ` ```text ` for illustrative fragments, counter-examples, and anything not intended for
  a model.
- Never put two panels' prompts in one block.
- Never put a grid or contact-sheet instruction in a prompt block unless the user explicitly
  asked for one.

## Continuity ledger

JSON, matching [../templates/continuity-ledger.json](../templates/continuity-ledger.json).
Deliver it as a file when the project is written to disk, or as a fenced ` ```json ` block
when the answer is conversational.

Top-level keys: `project`, `characters`, `locations`, `props`, `vehicles`, `axes`,
`eyelines`, `shots`.

## Tables vs headings

- **Tables** for compact, single-value fields: the shot overview, priority summaries,
  continuity state grids, duration sums.
- **Headings and bullet lists** for anything containing a sentence: narrative purpose,
  treatment claims, panel packages, acceptance criteria, audit findings.

A table whose cells contain paragraphs is unreadable in every renderer. Split it.

## File layout for a delivered project

When writing to disk (recommended for anything longer than one scene, since it lets the
validators run):

```text
<project>/
├── 01-assumptions.md
├── 02-script-analysis.md
├── 03-treatment.md
├── 04-continuity-bible.md
├── 05-scene-geography.md
├── 06-shot-list.md
├── 07-panels.md
├── 08-continuity-report.md
├── 09-final-audit.md
└── continuity-ledger.json
```

Panels may be split per scene (`07-panels-sc01.md`) on larger projects. Keep the numeric
prefixes — they preserve reading order and make the validator commands predictable.

## What never appears in the output

- Hidden reasoning or chain-of-thought. Deliver decisions, brief rationale, checks, results.
- The full script pasted into prompts or panel packages.
- Unresolved placeholders.
- Motion, timing, audio, or transition language inside a ` ```prompt ` block.
- Grids or contact sheets that were not requested.
- Fixed-count structures imposed on material that did not call for them.
- Praise adjectives standing in for decisions.
