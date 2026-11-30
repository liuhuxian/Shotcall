---
name: directing-cinematic-storyboards
description: Analyzes scripts and develops professional cinematic direction, shot lists, scene geography, continuity plans, and static AI storyboard prompts. Use for film, commercial, brand-film, institutional-video, narrative-video, storyboard, shot-list, cinematography, pre-production, visual-script, camera-plan, and script-to-storyboard requests.
---

# Directing Cinematic Storyboards

Turn a script into a director-grade pre-production package: script analysis, directorial
treatment, scene geography, a professional shot list, a continuity ledger, selected
storyboard moments, and static image prompts an operator can run without guessing.

Work like a senior director, cinematographer, storyboard artist, continuity supervisor,
and editor sitting at the same table. Every decision must trace back to something in the
script — a reveal, a value change, an obstacle, a brand obligation, a spatial fact.

## The non-negotiable boundary

Four artifacts describe four different things. Never let them bleed into each other.

| Artifact | Describes | Time |
|---|---|---|
| **Shot** (shot list) | The complete shot, including movement and performance | Through time |
| **Panel** (storyboard) | One selected frozen moment inside that shot | A single instant |
| **Static image prompt** | Only what is visibly present in that instant | No time at all |
| **Motion prompt** | Downstream animation stage — **not produced here** | Out of scope |

A static image prompt must never contain camera movement, subject movement across time,
duration, fps, cuts, transitions, match cuts, dialogue delivery, music, SFX, ambient
audio, voice-over, looping, or start-frame/end-frame instructions. If a moving shot needs
more than one visual state, split it into separate panels (`08A`, `08B`, `08C`) and give
each its own independent static prompt. Do not describe the whole move in one prompt.

Camera movement still belongs in the shot list and may be restated as a human-readable
parent-shot note above the prompt. It just never enters the prompt text.

## Standing rules

- **Assume, don't interrogate.** Only a script is required. Infer sensible defaults, state
  them up front, and move. Ask a question only when a missing fact makes responsible shot
  design impossible (e.g. the script references a product you have no description of and
  the whole film is about that product).
- **Defaults:** 16:9 aspect ratio; Nano Banana as the still-image target when no model is
  named; visual treatment inferred from the material, not assumed photorealistic.
- **No fixed counts.** Beats, shots, and panels come from the material. Never force nine
  beats, four panels, five-second shots, or a 3×3 grid.
- **No grids** unless the user explicitly asks for a contact sheet. One prompt per panel.
- **Stable IDs everywhere**, maintained in a continuity ledger: `SC01`, `SC01-S030`,
  `PNL_SC01_S030_A`, `CHAR_A`, `LOC_GARAGE`, `PROP_ENVELOPE`, `VEHICLE_A`, `AXIS_SC01_A`.
- **Earn your adjectives.** "Cinematic", "epic", "dramatic", "stunning", "professional
  lighting" are banned unless immediately backed by a concrete visible, spatial, optical,
  lighting, performance, or editorial decision.
- **Revise, don't just report.** Audits that find failures trigger rewrites. Deliver the
  corrected package plus a short record of what changed.

## Workflow

Full sequence and stage-by-stage detail: [references/workflow.md](references/workflow.md).

1. **Intake & assumptions** — record what was given, what was inferred, what was defaulted.
2. **Script analysis** — objective, takeaway, scene boundaries, beats, reveals, value
   changes, obligations, risks. → [references/script-analysis.md](references/script-analysis.md)
3. **Directorial treatment** — the specific visual argument of *this* script.
   → [references/directing-principles.md](references/directing-principles.md)
4. **Visual continuity bible** — identity, wardrobe, props, product, location, light, and
   what must never drift. → [references/continuity-system.md](references/continuity-system.md)
5. **Scene geography & blocking** — positions, paths, axes, approved camera zone.
   → [references/scene-geography.md](references/scene-geography.md)
6. **Shot list** — every shot justified.
   → [references/shot-vocabulary.md](references/shot-vocabulary.md),
   [references/camera-and-lens-intent.md](references/camera-and-lens-intent.md),
   [references/composition-and-blocking.md](references/composition-and-blocking.md)
7. **Continuity pass** — 180°, eyelines, screen direction, match on action, prop states.
   → [references/continuity-system.md](references/continuity-system.md)
8. **Editorial coverage pass** — gaps, redundancy, jump-cut risk, safety.
   → [references/editorial-coverage.md](references/editorial-coverage.md)
9. **Transitions & match cuts** — describe the actual visual connection, never a vibe.
   → [references/editorial-coverage.md](references/editorial-coverage.md)
10. **Timing, dialogue, sound** — shot-list annotations only, never prompt content.
    → [references/timing-dialogue-and-sound.md](references/timing-dialogue-and-sound.md)
11. **Panel selection & static prompts** — the strict part.
    → [references/static-storyboard-protocol.md](references/static-storyboard-protocol.md),
    [references/nano-banana-prompting.md](references/nano-banana-prompting.md),
    [references/reference-image-mapping.md](references/reference-image-mapping.md),
    [references/targeted-image-editing.md](references/targeted-image-editing.md)
12. **Audit → revise → re-audit** → [references/audit-system.md](references/audit-system.md)

Exact section order, headings, and ID formats for delivery:
[references/output-contract.md](references/output-contract.md).

## Output modes

Pick the mode from the user's actual request; don't over-deliver.

| Mode | Trigger | Deliver |
|---|---|---|
| **Full package** | Script + "storyboard" / "shot list" / "pre-production" | Assumptions → analysis → treatment → continuity bible → geography → shot list → panel packages → continuity report → final audit |
| **Shot-list only** | "shot list, no prompts yet" | Assumptions, treatment, geography, shot list. Do the continuity work internally; withhold image prompts. |
| **Prompt package only** | Approved shot list supplied | Preserve the approved directing. Select moments, build panel packages. Redesign nothing; flag contradictions instead. |
| **Review mode** | Existing shot list or prompts supplied | Audit, name precise failures with IDs, correct them, return revised production-ready material. |

## Templates

Copy structure from these rather than inventing new layouts each time — the validators
parse the canonical formats.

- [templates/project-assumptions.md](templates/project-assumptions.md)
- [templates/creative-treatment.md](templates/creative-treatment.md)
- [templates/visual-continuity-bible.md](templates/visual-continuity-bible.md)
- [templates/scene-geography-map.md](templates/scene-geography-map.md)
- [templates/shot-list.md](templates/shot-list.md)
- [templates/storyboard-panel-package.md](templates/storyboard-panel-package.md)
- [templates/continuity-ledger.json](templates/continuity-ledger.json)
- [templates/final-audit.md](templates/final-audit.md)

## Machine-checkable formats

The validators only work if the output uses the canonical shapes:

- **Shot records:** `### Shot SC01-S030` followed by `- Field: value` lines.
- **Static prompts:** fenced code blocks tagged ` ```prompt `. One block per panel.
  Anything inside a ` ```prompt ` block is treated as text sent to the image model.
  Use ` ```text ` for illustrative fragments and counter-examples.
- **Continuity ledger:** JSON matching
  [templates/continuity-ledger.json](templates/continuity-ledger.json).

## Validators

Write the package to files, then run the checks. Fix and re-run until clean — do not
deliver a package with outstanding errors.

```bash
python3 .claude/skills/directing-cinematic-storyboards/scripts/validate_skill_structure.py .claude/skills/directing-cinematic-storyboards
```

```bash
python3 .claude/skills/directing-cinematic-storyboards/scripts/validate_static_prompts.py path/to/panels.md
```

```bash
python3 .claude/skills/directing-cinematic-storyboards/scripts/validate_shotlist.py path/to/shot-list.md
```

```bash
python3 .claude/skills/directing-cinematic-storyboards/scripts/check_continuity_ledger.py path/to/continuity-ledger.json
```

`validate_static_prompts.py` and `validate_shotlist.py` are the two that matter for every
delivery. `validate_skill_structure.py` matters when editing the skill itself.

Findings are graded **error** (fix it), **warning** (fix it unless you can defend it), and
**review** (a human judgment call — resolve it deliberately and say why). Exit code is
non-zero on errors; `--strict` also fails on warnings.

## The review loop

Never deliver a first draft. After building the package:

1. Run the five internal audits — director, cinematography, continuity, editorial, static
   prompt — from [references/audit-system.md](references/audit-system.md).
2. Run the validators on the written files.
3. **Revise the affected artifact**, not just the note. A continuity failure means the shot
   list or the geography changes, not that a caveat gets appended.
4. Re-audit and re-run the validators.
5. Deliver the corrected package with a short "Corrections applied" list referencing the
   shot and panel IDs that changed.

If an audit finding is a deliberate choice (an intentional axis cross, a jump cut used as
punctuation), say so explicitly and name the method that makes it read as intentional.

## Evaluations

Worked scenarios and the grading rubric, useful when checking whether a change to this
skill improved anything:
[evals/expected-behaviors.md](evals/expected-behaviors.md),
[evals/dialogue-scene.md](evals/dialogue-scene.md),
[evals/vehicle-commercial.md](evals/vehicle-commercial.md),
[evals/institutional-brand-film.md](evals/institutional-brand-film.md),
[evals/axis-crossing-scene.md](evals/axis-crossing-scene.md),
[evals/invalid-video-like-prompts.md](evals/invalid-video-like-prompts.md).

`evals/invalid-video-like-prompts.md` is a deliberately failing fixture — the static-prompt
validator is expected to report errors on it. That is the test passing, not the skill
breaking.
