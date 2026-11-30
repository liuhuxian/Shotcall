# Static Storyboard Protocol

The strictest file in this skill. A storyboard image prompt describes **one frozen instant**
and nothing else.

## Contents

- [The core rule](#the-core-rule)
- [What a prompt must not read like](#what-a-prompt-must-not-read-like)
- [Describe this](#describe-this)
- [Exclude this](#exclude-this)
- [Forbidden temporal constructions](#forbidden-temporal-constructions)
- [Semantic detection: the four questions](#semantic-detection-the-four-questions)
- [Converting actions into frozen states](#converting-actions-into-frozen-states)
- [Choosing the decisive moment](#choosing-the-decisive-moment)
- [Multi-panel treatment of moving shots](#multi-panel-treatment-of-moving-shots)
- [Deciding panel count](#deciding-panel-count)
- [A complete compliant prompt](#a-complete-compliant-prompt)
- [Self-check before delivery](#self-check-before-delivery)

## The core rule

```text
The shot list describes the complete shot through time.
The storyboard panel describes one selected frozen moment within that shot.
The static image prompt describes only what is visibly present in that frozen moment.
The motion prompt belongs to a separate downstream animation stage and is not created here.
```

A still-image model has no timeline. Every temporal instruction it receives is either ignored
(wasted tokens, diluted attention) or misinterpreted (multiple limbs, ghosted duplicates,
split frames, motion smears). Neither outcome is acceptable in a document whose whole purpose
is to lock a frame down.

## What a prompt must not read like

- A video prompt or animation prompt.
- A timeline or a sequence of actions.
- The full shot description from the shot list.
- An edit description.
- A sound-design instruction.

If the prompt would make sense as an instruction to a video model, it is wrong.

## Describe this

What is visible · the selected decisive moment · subject identity · subject scale · subject
position in frame · body orientation · pose · gesture · hand placement · facial expression ·
gaze · eyeline direction and vertical angle · object state · camera position · camera angle ·
camera height · framing · optical character · foreground · midground · background · negative
space · scene geography · lighting sources and direction · continuity anchors · aspect ratio.

## Exclude this

Camera movement over time · subject movement across time · duration · frames per second ·
the beginning and ending of an action · multiple consecutive actions · cuts · transitions ·
match cuts · dialogue delivery · music · SFX · ambient audio · voice-over · looping ·
start-frame-to-end-frame behaviour · animation instructions.

## Forbidden temporal constructions

Flag and remove these. The list is a floor, not a ceiling.

```text
then                        the camera follows
and then                    the camera pans
begins to                   the camera tilts
starts to                   the camera dollies
continues to                the camera pushes in
slowly                      the camera pulls back
gradually                   the camera orbits
eventually                  the camera tracks
as the shot progresses      the scene begins
over five seconds           the scene ends
synchronized audio          slow motion
transitions into            reveals gradually
```

Also: `next`, `finally`, `moments later`, `before turning`, `after which`, `mid-way through`,
`for three seconds`, `24fps`, `loop`, `seamless loop`, `first frame`, `last frame`,
`start frame`, `end frame`, `cut to`, `dissolve to`, `fade in`, `fade out`.

`scripts/validate_static_prompts.py` catches most of these mechanically. It cannot catch all
of them, which is why the next section exists.

## Semantic detection: the four questions

A prompt can pass every keyword check and still be a video prompt. Ask:

1. **Could a photograph contain this?** If the sentence requires two instants to be true, it
   is temporal. "His hand rests on the door and he steps back" needs two moments.
2. **How many verbs of change are there?** More than one action verb about the same body in
   the same sentence almost always means a sequence.
3. **Does anything imply a before or an after?** "Just about to", "having just", "on his way
   to" smuggle in time. Some are acceptable as *readable expressions* ("an expression of
   someone who has just understood") — but only when the evidence is visible on the face,
   not narrated.
4. **Does the camera do anything?** The camera in a still prompt has a *position*, never a
   behaviour. "The camera is positioned low and close" is fine; "the camera holds on him" is
   not, because holding is a duration.

## Converting actions into frozen states

The technique: find the instant, then inventory the body.

**Bad**

```text
The man enters the garage, walks forward, notices the vehicle, stops, and turns toward it.
```

**Correct**

```text
The man stands motionless near the garage entrance, his body still oriented toward frame
right while his head is turned toward the vehicle in the distant background. His eyes remain
fixed on it and his tightened brows show the first instant of recognition.
```

**Bad**

```text
The woman slowly reaches for the handle as the camera pushes toward her.
```

**Correct**

```text
A medium close-up of the woman beside the vehicle door, her hand suspended several
centimetres from the handle, fingers slightly extended, gaze fixed on the handle.
```

**Bad**

```text
The vehicle drives toward the camera and stops.
```

**Correct**

```text
A frontal low-angle wide shot of the stationary vehicle positioned directly before the
building, its grille facing the camera and its front wheels straight.
```

The pattern in all three: replace the verb of change with a **held position plus visible
evidence of the change**. Suspended hands, mid-stride weight on one foot, a head turned
further than the shoulders, an expression caught at its first onset. These read as motion
without describing motion.

## Choosing the decisive moment

Most shots have one frame that carries more story than any other. Usually it is:

- The instant of **recognition**, not the reaction that follows.
- The instant **before** contact, not the contact.
- The instant a decision is **visible** on a face, not the action it causes.
- The moment of **greatest spatial clarity** for a geography shot.
- The moment of **peak asymmetry** for a shot about imbalance, or peak symmetry for one about
  control.

Avoid the literal middle of an action. Mid-stride, mid-turn, and mid-gesture are the hardest
states for a still-image model to render coherently and the least legible to a human reading
the board.

## Multi-panel treatment of moving shots

When one composition cannot carry the shot, split it:

```text
Shot 08A — Opening composition
Shot 08B — Decisive intermediate composition
Shot 08C — Closing composition
```

Each panel gets its own independent static prompt describing only its own instant. Never
describe the whole camera move in one prompt, and never write "the first frame shows… and
the last frame shows…".

The panels are related through the **continuity contract**, not through narration: panel B
states what it inherits from panel A and what changes.

## Deciding panel count

From visual complexity, never from a template.

| Panels | When |
|---|---|
| One | A locked shot, or a moving shot whose single decisive composition communicates the idea |
| Two | Opening and closing compositions are both necessary — a push that starts wide and lands tight, a rack focus, a reveal |
| Three | Opening, decisive midpoint, and closing are all necessary — the midpoint must carry information the other two lack |
| More | Complex blocking or spatial change that genuinely cannot be understood otherwise |

Most shots need one panel. A shot list of twenty shots does not need sixty panels; it
typically needs twenty-four to thirty, concentrated on the `Hero` and `Essential` shots.

Panels also cost consistency: every additional panel is another chance for identity drift.
Fewer, better panels beat exhaustive ones.

## A complete compliant prompt

```prompt
Create a single static cinematic storyboard frame in 16:9, photographic treatment.

A medium close-up from a chest-height camera positioned on the window side of the desk,
angled about thirty degrees off the man's facing. Mild telephoto compression, natural facial
proportions, sharp on his eyes with the background softly separated.

The man is in his mid-forties, long oval face, heavy straight brows, short dark hair greying
at the temples and pushed back, three-day stubble, a small vertical scar through the left
eyebrow. He wears a charcoal wool overcoat over a grey crew-neck, no tie.

He occupies the left third of the frame, seated, torso squared to the desk, shoulders
dropped. His head is turned about thirty degrees toward frame right and his chin is
fractionally lowered. His gaze is directed frame right and marginally upward, fixed on
something just outside the frame. His right hand rests flat on a closed manila folder,
fingers spread; his left hand is open and relaxed on his thigh. His lips are closed and
slightly compressed, brows drawn together — the expression of someone who has understood
something unwelcome.

The setting is a plain corporate office. In the immediate foreground, out of focus at the
right frame edge, the near corner of the desk. In the midground, the man and the folder. In
the background, a pale wall and the vertical edge of a window frame at the upper right. The
right half of the frame is empty wall, giving him no looking room.

The only light source is the window camera-left, low afternoon sun, soft and directional,
placing the key on the left side of his face and leaving the right side in gentle shadow.

Reference 1 supplies only his facial identity and hairstyle. Reference 2 supplies only the
overcoat and crew-neck. Reference 3 supplies only the office architecture, wall colour, and
window frame. Do not inherit any subject, garment, object, lighting, or framing from a
reference assigned to a different role.

Preserve exactly: his facial identity, the charcoal overcoat, the key direction from
camera-left, the folder closed and flat under his right hand, and the 16:9 frame. No
lettering or signage anywhere in the image. No additional people.

This is one frozen story moment, not a sequence or video.
```

Note what is absent: no duration, no camera behaviour, no dialogue, no music, no transition,
no "then", no second action. Note what is present: an exact pose, an exact gaze, an exact
hand, three named planes, one motivated light source, and explicit reference roles.

## Self-check before delivery

Run these on every prompt, then run the validator.

- [ ] Could a single photograph contain everything described?
- [ ] Is there exactly one pose per character, with every limb accounted for?
- [ ] Is hand placement explicit wherever hands are visible?
- [ ] Is gaze given a frame direction **and** a vertical angle?
- [ ] Is subject position given as a frame region or a fraction?
- [ ] Are foreground, midground, and background all named, including "empty"?
- [ ] Is the camera given a position, never a behaviour?
- [ ] Zero mentions of duration, fps, audio, dialogue, cuts, or transitions?
- [ ] Are reference roles explicit and exclusive?
- [ ] Is the aspect ratio stated?
- [ ] Does the closing line declare a single frozen moment?
- [ ] Is every adjective doing visible work?
