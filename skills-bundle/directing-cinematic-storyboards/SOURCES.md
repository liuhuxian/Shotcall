# Sources and authorship

## Authorship statement

Every file in this skill — `SKILL.md`, the sixteen reference documents, the eight templates,
the four validators, and the five evaluations — was written independently for this project.
No wording, template, schema, or code was copied from any external skill, repository, or
tool.

Nothing at runtime depends on this file. It exists as a record.

## Craft foundations

The filmmaking substance here comes from standard, long-established professional practice
rather than from any single source: shot-size and angle vocabulary, the 180-degree rule,
eyeline matching, screen direction, match on action, coverage and editorial repair
material, and transition types. These are the common grammar of film production, taught in
every film school and used on every set. They are treated here as craft knowledge, not as
anyone's intellectual property.

## Conceptual inspirations

The following public AI-storyboard and skill projects were noted as prior art in this
problem space. Several tackle similar problems, and the general ideas below are current in
the field. Each was re-derived and rewritten for this skill's own architecture, and in each
case the treatment here differs substantially in scope and mechanism:

```text
inference-sh/skills
aicontentskills/ai-video-storyboard-skill
RainLib/AI-Storyboard
smixs/visual-skills
```

Concepts acknowledged as current in the field, and how this skill handles them differently:

| Concept | Treatment here |
|---|---|
| Professional shot vocabulary | Extended with purpose labels and a decision procedure (information / distance / geography tests) rather than a glossary |
| 180-degree and continuity principles | Made machine-checkable through a JSON ledger, with six named legitimate crossing methods and a declared-vs-discovered distinction |
| Shared visual-language planning | Split into a prose continuity bible and a validated ledger, with explicit locked and variable lists |
| Shot-purpose labels | Used to detect redundancy mechanically (purpose + size + subject collisions) |
| Progressive refinement | Expressed as an audit → revise → re-audit loop where the artifact is rewritten, not annotated |
| Continuity inheritance | Written as an explicit per-panel inherits/changes contract that drives targeted editing |
| Separate review stages | Five distinct audits with separate lenses, plus deterministic validators |
| Model-aware prompt compilation | An eleven-component architecture with a documented porting procedure for other models |
| Reference-image role assignment | Eleven named roles, an exclusivity requirement, and a conflict-resolution table |
| Change/preserve editing logic | A three-part change/preserve/constraints format with one-change-per-iteration and edit-chain hygiene |

## Deliberately not inherited

Patterns seen in the field that this skill rejects, with reasons:

| Not inherited | Why |
|---|---|
| Belt / inference.sh or any hosted-service dependency | The skill must work offline with no API key and no paid service |
| Fixed nine-beat requirements | Beat count belongs to the material; nine beats is a template pretending to be analysis |
| Fixed four-panel requirements | Same reason, and every extra panel is another chance for identity drift |
| Mandatory 3×3 storyboard grids | Grids are produced only on explicit request; one prompt per panel is the default |
| Mandatory five-second shots | Duration follows the beat, the line, and the cut |
| "Synchronized audio" prompt suffixes | A still image has no audio; the phrase is flagged as an error by the validator |
| Video prompts disguised as storyboard prompts | The central prohibition of this skill |
| Generic repeated style suffixes | Consistency comes from concrete continuity anchors and reference roles, not from repeating adjectives |
| Model pricing, benchmark, and capability claims | They go stale and the skill would quietly start lying; `references/nano-banana-prompting.md` states this explicitly |
| GPL or attribution-required text | Nothing was copied, so nothing carries an obligation |

## Documentation consulted

The Agent Skills frontmatter requirements applied by `scripts/validate_skill_structure.py`
— `name` at most 64 characters using lowercase letters, numbers, and hyphens with no
reserved words, and `description` non-empty and at most 1024 characters, both required —
follow Anthropic's published Agent Skills documentation. Only `name` and `description` are
used, since those are the documented supported fields.

Nano Banana prompting guidance deliberately encodes technique rather than model facts.
Where Google's official documentation should be consulted for current operational limits,
`references/nano-banana-prompting.md` says so instead of hard-coding values that change.
