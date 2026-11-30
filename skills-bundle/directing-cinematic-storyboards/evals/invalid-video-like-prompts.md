# Eval — Invalid, video-like prompts (failing fixture)

**This file is expected to fail validation.** It exists so that
`validate_static_prompts.py` can be tested against material that should be rejected. A clean
run over this file means the validator is broken, not that the prompts are fine.

```bash
python3 scripts/validate_static_prompts.py evals/invalid-video-like-prompts.md
```

Expected: a non-zero exit, with errors on every block below.

---

## Case 1 — The canonical failure

Camera movement, a rate adverb, a four-action sequence, audio, and a duration, all in one
sentence.

```prompt
The camera slowly dollies forward as the man walks toward the car, stops, turns, and smiles
while music rises over five seconds.
```

Expected findings: `camera-movement` ("dollies"), `temporal-adverb` ("slowly"),
`multi-action` ("walks, stops, turns, smiles, rises"), `motion-verb` ("walks"),
`duration` ("five seconds"), `audio` ("music"), plus a `skeleton-block` review note —
the block is under 25 words, so the completeness checks are skipped and only the pattern
rules run. Six independent errors on one sentence.

**Corrected** — one panel, one instant:

```text
A frontal medium wide shot of the man halted an arm's length from the driver's door, weight
settled on his forward foot, shoulders squared to the car, the beginning of a smile at the
corners of his mouth and his gaze on the door handle.
```

If the smile and the arrival both matter, that is two panels, not one prompt.

---

## Case 2 — Edit language inside an image prompt

```prompt
Create a storyboard frame that begins on the woman's face and then cuts to the vehicle wheel
as a match cut, with a soft dissolve into the next scene at 24fps. Synchronized audio of the
engine turning over.
```

Expected findings: `temporal-framing` ("begins on"), `temporal-connector` ("and then"),
`transition` ("cuts to", "match cut", "dissolve"), `frame-rate` ("24fps"), `audio`
("Synchronized audio"), plus structural warnings for missing framing and missing pose.

**Corrected** — the match cut is a shot-list note; each side is its own panel:

```text
Shot list — SC02-S080 → SC03-S010, graphic match: the wheel arch occupies the same
lower-right quadrant at the same diameter as the woman's cheekbone in the outgoing frame.

Panel A prompt describes only the woman's face. Panel B prompt describes only the wheel.
Neither prompt mentions the other frame.
```

---

## Case 3 — Animation instructions

```prompt
Generate the first frame of the shot, in which the driver starts to lift the cover, and the
last frame where it is fully removed. The reveal happens gradually and the sequence loops
seamlessly. Slow motion throughout.
```

Expected findings: `animation-instruction` ("first frame", "last frame") and a warning on
"loops", `temporal-connector` ("starts to"), `temporal-adverb` ("gradually"),
`motion-effect` ("Slow motion"), plus structural warnings for missing static declaration,
framing, and pose.

Note what the patterns do *not* isolate here: "the reveal happens gradually" is caught by
the adverb, not by a rule about reveals. That is the intended behaviour — one violation
caught once is enough to reject the prompt, and chasing every phrasing of the same error
would make the rule set brittle.

**Corrected** — two independent panels:

```text
PNL_SC02_S040_A — the cover in place, ropes taut, the driver's hands closed on the near rope
at chest height.
PNL_SC02_S040_B — the cover on the ground in a loose heap, the sculpture standing clear, the
driver's hands empty and lowered.
```

---

## Case 4 — Keyword soup with unbounded references

```prompt
man, garage, cinematic, dramatic lighting, 8k, ultra-detailed, masterpiece, moody
atmosphere, professional lighting, award-winning composition. Use the references for
consistency. Make it look epic and stunning with beautiful colours throughout the frame.
```

Expected findings: `quality-filler`, `unearned-praise`, `unbounded-reference-role`, and the
structural checks for missing framing, missing pose, missing aspect ratio, and missing
operation.

**Corrected** — decisions instead of preferences:

```text
A medium close-up of a man standing just inside a garage doorway, lit from behind by
overcast daylight through the open roller door so that his face falls into soft shadow while
a hard rim traces his left shoulder and jaw. Use Reference 1 only for his facial identity and
hairstyle; use Reference 2 only for the garage's structure and materials.
```

---

## Case 5 — A subtle one the keyword list alone would miss

```prompt
Create a static storyboard frame in 16:9. The nurse stands at the counter, having just put
down the chart, about to turn toward the door as the shot progresses, her expression shifting
from concentration to concern.
```

Expected findings: `temporal-connector` ("as the shot progresses"), and — for the parts the
patterns cannot catch — the four semantic questions from
[../references/static-storyboard-protocol.md](../references/static-storyboard-protocol.md):

- "having just put down the chart" implies a previous instant.
- "about to turn" implies a following instant.
- "shifting from concentration to concern" describes two expressions, which is two moments.

**Corrected**:

```text
A medium shot of the nurse at the counter, the chart flat on the surface under her right
hand, her body squared to the counter and her head turned about twenty degrees toward the
door at frame right. Her brows are drawn together and her lips parted very slightly — the
expression reads as concern arriving, not as concentration.
```

Note that the corrected version keeps the *reading* of a change ("concern arriving") while
describing a single set of facial positions. That is the technique: visible evidence of a
change, not a description of the change happening.

---

## What this fixture proves

1. The pattern rules catch the obvious violations with line numbers and matched text.
2. The structural checks catch prompts that are missing framing, pose, or an operation.
3. Cases 1 and 5 show the limits: case 1 is caught many times over, case 5 only partly. The
   validator reports what it can and does not pretend the rest is clean, which is why
   `review` findings exist and why the semantic questions remain a human step.
