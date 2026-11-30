# Final Audit — [Project name]

Five audits, the validator results, the corrections applied, and the declared deliberate
violations. Findings without an ID cannot be acted on, so every line names one.

## Summary

| Audit | Errors | Warnings | Review | Status |
|---|---|---|---|---|
| Director | 0 | 0 | 0 | Pass |
| Cinematography | 0 | 0 | 0 | Pass |
| Continuity | 0 | 0 | 0 | Pass |
| Editorial | 0 | 0 | 0 | Pass |
| Static prompt | 0 | 0 | 0 | Pass |

Package status: **[Ready for delivery / Revision required]**

## Director audit

| ID | Severity | Finding | Fix applied |
|---|---|---|---|
| | | | |

Checks run: narrative purpose per shot · treatment reflects this script · emotional
progression visible in framing · coherent camera philosophy · hero shots earned · no
shots existing only to look attractive · repetitive coverage removed · simpler choice
preferred over ornamental · objective and takeaway answered.

## Cinematography audit

| ID | Severity | Finding | Fix applied |
|---|---|---|---|
| | | | |

Checks run: purposeful shot size · motivated angle and height · lens intent supports emotion
and geography · clear visual hierarchy · motivated movement · movement not used for expense ·
coherent planes · visible light motivation · continuous key direction.

## Continuity audit

| ID | Severity | Finding | Fix applied |
|---|---|---|---|
| | | | |

Checks run: 180-degree rule · axis side per shot · screen direction and entry/exit edges ·
eyeline direction, vertical angle, and reverse inversion · prop state and hand · wardrobe and
hair · product and vehicle details · damage, dirt, and moisture states · time of day and
weather · location geometry · light direction.

`check_continuity_ledger.py`: [x errors, y warnings]

## Editorial audit

| ID | Severity | Finding | Fix applied |
|---|---|---|---|
| | | | |

Checks run: coverage gaps · missing reactions · redundant shots · jump-cut risk on every
adjacency · match-cut feasibility · dialogue edit points · transition logic · timing versus
target · shot count · safety coverage.

**Duration:** [x]s estimated against a [y]s target — delta [+/-]s.
**Shot count:** [n] shots across [m] scenes; average shot length [z]s.
**Priority spread:** Essential [n] · Hero [n] · Editorial coverage [n] · Safety [n] · Optional [n]

## Static-prompt audit

| Panel ID | Severity | Finding | Fix applied |
|---|---|---|---|
| | | | |

Checks run: exactly one frozen moment · no camera movement · no temporal action sequence ·
no duration or fps · no audio · no transition language · one clear pose per character · clear
hand placement · clear gaze · clear subject position · specified planes · explicit reference
roles · no contradictions with the shot list or ledger · no adjective padding · nothing that
reads as a video prompt.

`validate_static_prompts.py`: [x errors, y warnings, z review]

## Validator results

```text
validate_shotlist.py         [n] shots checked — [x] errors, [y] warnings
validate_static_prompts.py   [n] prompt blocks checked — [x] errors, [y] warnings, [z] review
check_continuity_ledger.py   [n] shots, [n] axes, [n] eyelines — [x] errors, [y] warnings
```

All validators must exit clean before delivery. If one does not, the package is not finished.

## Corrections applied

The most-read section. One line per change, factual, with IDs.

```text
- SC0_-S0__: [what changed and why]
- PNL_SC0__S0___: [what changed and why]
- Total estimated duration recalculated: [x]s against a [y]s target.
```

If nothing needed correcting, say so plainly — but a package that needed no corrections
usually means the audits were run too gently.

## Deliberate violations

Declared choices, not discovered errors. Each names the method that makes it legible.

```text
DELIBERATE: SC0_-S0__ crosses AXIS_SC0__A.
Method:     [one of the six legitimate methods]
Motivation: [what the reversal means]
Re-established at: SC0_-S0__
```

## Open risks handed to production

Things this package cannot resolve, listed so nobody discovers them at generation time.

| Risk | Affects | Mitigation |
|---|---|---|
| [e.g. legible signage in LOC_] | PNL_ | Generate clean; composite the mark downstream |
| [e.g. hand-and-object interaction] | PNL_ | Safety panel PNL_ designed with the grip occluded |
