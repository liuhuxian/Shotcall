# directing-cinematic-storyboards

A Claude Code Agent Skill that turns a script into a director-grade pre-production package:
script analysis, directorial treatment, scene geography, a professional shot list, a
continuity ledger, selected storyboard moments, and static image prompts for Nano Banana —
plus acceptance criteria for every frame and a five-part audit.

## What it does

| Stage | Output |
|---|---|
| Intake | Stated assumptions, not a questionnaire |
| Analysis | Beats, reveals, value changes, obligations, risks |
| Treatment | A visual argument specific to this script |
| Continuity bible | Identity, wardrobe, props, product, location, light — locked and variable |
| Geography | Floor plans, axes, approved camera zones, eyeline geometry |
| Shot list | Every shot with 40 fields and a reason to exist |
| Continuity ledger | Machine-checkable per-shot state (JSON) |
| Panels | Selected frozen moments with reference roles and acceptance criteria |
| Prompts | One static image prompt per panel |
| Audit | Director, cinematography, continuity, editorial, and prompt passes — then a revision |

Works for film, commercials, campaigns, brand films, institutional films, and any cinematic
video script.

## What it does not do

- **It does not generate images.** It writes the plans and the prompts; you run them.
- **It does not write motion prompts.** Storyboard prompts describe still frames. Animation
  is a separate downstream stage — see [below](#why-motion-is-excluded).
- **It does not need the internet, an API key, or a paid service.** The validators are pure
  standard-library Python and the knowledge is bundled.
- **It does not build grids or contact sheets** unless you explicitly ask.
- **It does not impose fixed counts.** Beats, shots, and panels come from the material.

## Installation

Project-level (this repository):

```text
.claude/skills/directing-cinematic-storyboards/
```

Personal, for use across all your projects — copy the same directory to:

```text
~/.claude/skills/directing-cinematic-storyboards/
```

Nothing to install or build. Python 3.9+ is needed only to run the validators.

## Triggering

The skill activates on requests involving film, commercial, brand-film,
institutional-video, narrative-video, storyboard, shot-list, cinematography, pre-production,
visual-script, camera-plan, and script-to-storyboard work — with or without the skill being
named.

## Example invocations

```text
Use the cinematic storyboard skill to analyze this script and create the complete
pre-production package.
```

```text
Turn this commercial script into a professional shot list. Do not generate image prompts yet.
```

```text
Using this approved shot list, produce one static Nano Banana prompt for every selected
storyboard panel.
```

```text
Review these storyboard prompts for continuity and remove any video-like language.
```

## Inputs

**Required:** a script. Screenplay format, a voice-over track, or a paragraph of intent all
work — the skill states what it inferred.

**Optional, used when supplied:** intended duration · aspect ratio · platform or screen ·
audience · brand · campaign objective · available cast · available locations · product or
vehicle references · visual references · production restrictions · preferred image model ·
storyboard rendering style.

Anything missing is inferred and declared. Defaults: 16:9, Nano Banana, treatment inferred
from the material.

## Outputs

Written to files for anything longer than a single scene, so the validators can run:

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

## Validation commands

```bash
python3 .claude/skills/directing-cinematic-storyboards/scripts/validate_skill_structure.py .claude/skills/directing-cinematic-storyboards
```

```bash
python3 .claude/skills/directing-cinematic-storyboards/scripts/validate_shotlist.py <project>/06-shot-list.md --target 30
```

```bash
python3 .claude/skills/directing-cinematic-storyboards/scripts/validate_static_prompts.py <project>/07-panels.md
```

```bash
python3 .claude/skills/directing-cinematic-storyboards/scripts/check_continuity_ledger.py <project>/continuity-ledger.json
```

All four accept `--help`, `--format json`, and (except the structure validator, which also
accepts it) `--strict` to fail on warnings. Non-zero exit means something needs fixing.

Findings are graded **error**, **warning**, and **review**. The `review` grade exists
because semantic detection is imperfect and the script says so rather than pretending
otherwise.

`evals/invalid-video-like-prompts.md` is a deliberately failing fixture — running the
prompt validator over it *should* report errors.

## Customising it

| To change | Edit |
|---|---|
| House shot-list fields | `templates/shot-list.md` and `REQUIRED_FIELDS` in `scripts/validate_shotlist.py` |
| Priority vocabulary | `references/shot-vocabulary.md` and `VALID_PRIORITIES` in both `validate_shotlist.py` and `check_continuity_ledger.py` |
| Default aspect ratio | The defaults table in `references/workflow.md` and the standing rules in `SKILL.md` |
| Banned prompt language | `PATTERN_RULES` in `scripts/validate_static_prompts.py` and the list in `references/static-storyboard-protocol.md` |
| Delivery file names | `references/output-contract.md` |
| Panel package sections | `templates/storyboard-panel-package.md` |
| Continuity vocabularies | The constant sets at the top of `scripts/check_continuity_ledger.py` |

Keep the reference files and the validators in step. A rule that lives only in prose gets
argued with; a rule that lives only in the validator gets misunderstood.

## Adding another still-image model compiler

The prompt architecture is model-agnostic — what changes is the reference mechanism, the
editing mechanism, and the phrasing density.

1. Copy `references/nano-banana-prompting.md` to `references/<model>-prompting.md`.
2. Keep architecture components 1–8 and 11 unchanged; they describe the picture.
3. Rewrite component 9 for the target's reference mechanism (multiple labelled images, a
   single image, an identity adapter, inversion).
4. Rewrite component 10 for the target's editing mechanism (masked inpainting, instruction
   editing, seeded regeneration).
5. Adjust aspect-ratio handling and phrasing density.
6. Link the new file from `SKILL.md` and add it to `REQUIRED_REFERENCES` in
   `scripts/validate_skill_structure.py`.

`references/static-storyboard-protocol.md` needs no changes — the prohibition on motion,
audio, and transitions is a property of still images, not of any particular model.

## Creating a separate animation skill later

If you want motion prompts, build a second skill that consumes this one's output rather than
extending this one. The handoff already exists:

- The shot list carries movement, duration, subject movement, and transitions.
- The panel packages carry the start and end states as separate approved frames.
- The continuity ledger carries the identity and spatial facts to preserve.

An animation skill would take a parent shot plus its approved panels and produce a motion
prompt — first-frame/last-frame conditioning, camera move, timing, and audio sync. Keeping it
separate is what stops motion vocabulary leaking back into the storyboard prompts, which is
the single most common failure in AI storyboard tooling.

## Why motion is excluded

A still-image model has no timeline. Every temporal instruction it receives is either
ignored — wasted tokens and diluted attention — or misinterpreted, producing duplicated
limbs, ghosted figures, split frames, and motion smears.

The deeper reason is that a storyboard panel is not a shortened shot. It is a **decision
about which single instant carries the shot's meaning**. Writing "the camera pushes in as she
turns" avoids making that decision. Writing "her head is turned twenty degrees past her
shoulders, gaze landed, the frame tight enough to remove her looking room" makes it — and
that decision is the actual work of storyboarding.

So the boundary is not a technical workaround. It is what forces the thinking:

```text
The shot list describes the complete shot through time.
The storyboard panel describes one selected frozen moment within that shot.
The static image prompt describes only what is visibly present in that frozen moment.
The motion prompt belongs to a separate downstream animation stage.
```

## Layout

```text
directing-cinematic-storyboards/
├── SKILL.md          entry point; workflow, boundary, validators
├── README.md         this file
├── SOURCES.md        conceptual inspirations and authorship note
├── references/       16 files — the craft knowledge, loaded on demand
├── templates/        8 copy-ready output shapes
├── scripts/          4 standard-library validators
└── evals/            5 scenarios + a grading rubric
```

## Licence and authorship

Independently authored. See [SOURCES.md](SOURCES.md).
