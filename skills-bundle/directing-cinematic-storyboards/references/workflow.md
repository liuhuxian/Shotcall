# Workflow

The twelve stages, in order, with what each one must produce before the next begins.

## Contents

- [Stage 1 — Intake and assumptions](#stage-1--intake-and-assumptions)
- [Stage 2 — Script analysis](#stage-2--script-analysis)
- [Stage 3 — Directorial treatment](#stage-3--directorial-treatment)
- [Stage 4 — Visual continuity bible](#stage-4--visual-continuity-bible)
- [Stage 5 — Scene geography and blocking](#stage-5--scene-geography-and-blocking)
- [Stage 6 — Shot-list design](#stage-6--shot-list-design)
- [Stage 7 — Continuity pass](#stage-7--continuity-pass)
- [Stage 8 — Editorial coverage pass](#stage-8--editorial-coverage-pass)
- [Stage 9 — Transitions and match cuts](#stage-9--transitions-and-match-cuts)
- [Stage 10 — Timing, dialogue, sound](#stage-10--timing-dialogue-sound)
- [Stage 11 — Panel selection and static prompts](#stage-11--panel-selection-and-static-prompts)
- [Stage 12 — Audit, revise, re-audit](#stage-12--audit-revise-re-audit)
- [Working order notes](#working-order-notes)

## Stage 1 — Intake and assumptions

Minimum input: a script. Everything else is optional and most of it can be inferred.

Optional inputs worth using when supplied: intended duration, aspect ratio, platform or
screen, audience, brand, campaign objective, available cast, available locations, product
or vehicle references, visual references, production restrictions, preferred image model,
storyboard rendering style.

When only the script arrives, do not send back a questionnaire. Infer and declare:

| Unknown | Default | How to override the default |
|---|---|---|
| Aspect ratio | 16:9 | Script mentions a vertical/social placement, cinema release, or a stated frame |
| Duration | Derived from script length and beat count | Stated duration, media buy, or format convention |
| Image model | Nano Banana | User names another still-image model |
| Visual treatment | Inferred from genre, tone, and references in the script | Script or brand context implies illustration, animation, archival, or documentary handling |
| Audience | Inferred from the script's own address | Brief states it |

Only ask a question when the answer changes the shot design and cannot be reasonably
assumed — for example, a product film where the product is never described anywhere and no
reference image exists. Even then, ask one focused question and offer a working assumption
so progress isn't blocked.

Record everything in [../templates/project-assumptions.md](../templates/project-assumptions.md)
format. An assumption stated up front is a decision the user can correct in one line; an
unstated assumption is a rewrite later.

## Stage 2 — Script analysis

Analysis precedes design. Detail: [script-analysis.md](script-analysis.md).

Produce: objective, audience takeaway, scene boundaries with IDs, narrative structure,
dramatic beats with IDs, information reveals, emotional value changes, character objectives
and obstacles, decisions and turning points, visual motifs, product and brand obligations,
dialogue emphasis, sound opportunities, transition opportunities, and both practical and
AI-generation risks.

For each beat answer five questions: what must the audience *know*, what must they *feel*,
what should they *anticipate*, what visibly *changes*, and why does this moment deserve a
shot or a panel at all. A beat that cannot answer the fifth question is not a beat.

Beat count comes from the material. A 30-second product spot may have four beats; a
six-minute brand film may have eleven.

## Stage 3 — Directorial treatment

The specific visual argument of this script, not a catalogue of technique. Detail:
[directing-principles.md](directing-principles.md).

Each treatment claim states a decision *and* the script fact that motivates it. A treatment
that would fit any other script has failed.

## Stage 4 — Visual continuity bible

Everything that must stay identical across panels, written concretely enough that a
generation operator could catch a drift without asking. Detail:
[continuity-system.md](continuity-system.md); layout:
[../templates/visual-continuity-bible.md](../templates/visual-continuity-bible.md).

The bible also states what is *allowed* to vary. Locking everything is as useless as
locking nothing, because it gives the audit no signal.

## Stage 5 — Scene geography and blocking

Positions, facings, paths, entrances and exits, object and vehicle placement, the primary
line of action, the approved camera zone. Detail: [scene-geography.md](scene-geography.md).

Geography before coverage. Close shots designed without a floor plan are where axis and
eyeline errors are born.

## Stage 6 — Shot-list design

Every shot earns its place. Detail: [shot-vocabulary.md](shot-vocabulary.md),
[camera-and-lens-intent.md](camera-and-lens-intent.md),
[composition-and-blocking.md](composition-and-blocking.md); format:
[../templates/shot-list.md](../templates/shot-list.md).

Do not alternate wide / medium / close mechanically. Choose size from what the audience
needs to see and how close the story wants them.

## Stage 7 — Continuity pass

Walk the shot list in cut order and check the axis, eyelines, screen direction, match on
action, and prop states shot by shot. Detail: [continuity-system.md](continuity-system.md).

Update the continuity ledger as you go rather than reconstructing it afterwards.

## Stage 8 — Editorial coverage pass

Read the shot list as an editor who has to cut it. Detail:
[editorial-coverage.md](editorial-coverage.md).

## Stage 9 — Transitions and match cuts

Name the actual visual or aural connection between the outgoing and incoming frames.
Detail: [editorial-coverage.md](editorial-coverage.md#transitions-and-match-cuts).

## Stage 10 — Timing, dialogue, sound

Durations, dialogue coverage, pauses, SFX, ambience, music cues, silences, J- and L-cuts —
all of it lives in the shot list. None of it enters a static prompt. Detail:
[timing-dialogue-and-sound.md](timing-dialogue-and-sound.md).

## Stage 11 — Panel selection and static prompts

Not every shot becomes a panel, and a panel is not a shot summary. Detail:
[static-storyboard-protocol.md](static-storyboard-protocol.md),
[nano-banana-prompting.md](nano-banana-prompting.md),
[reference-image-mapping.md](reference-image-mapping.md),
[targeted-image-editing.md](targeted-image-editing.md); layout:
[../templates/storyboard-panel-package.md](../templates/storyboard-panel-package.md).

Select the moment that carries the most story per frame — usually the instant of change,
not the middle of an action.

## Stage 12 — Audit, revise, re-audit

Five audits, then the validators, then rewrite the affected artifacts, then run both again.
Detail: [audit-system.md](audit-system.md); layout:
[../templates/final-audit.md](../templates/final-audit.md).

## Working order notes

- Stages 2–5 are analysis and can be compressed for a short script, but not skipped. A
  30-second spot still needs a geography, even if it fits in four lines.
- Stages 6–10 iterate together. Discovering a coverage gap in stage 8 sends you back into
  stage 6; that is normal and cheap.
- Stage 11 is the only stage that produces prompt text. If prompt-shaped language appears
  earlier, it has leaked out of place.
- The user's mode (full package / shot-list only / prompt package only / review) changes
  what is *delivered*, not which stages are *performed*. Shot-list-only work still needs the
  continuity ledger, because the shot list makes promises the ledger has to keep.
