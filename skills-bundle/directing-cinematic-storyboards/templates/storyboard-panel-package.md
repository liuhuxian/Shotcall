# Storyboard Panel Packages — [Project name]

One package per selected panel, in five blocks. `validate_static_prompts.py` reads the
` ```prompt ` blocks and treats their contents as text sent to the image model — so nothing
but prompt text goes inside one.

Panel count comes from visual complexity, not a template. Most shots need one panel.

---

## Panel PNL_SC01_S040_A

**PARENT SHOT INFORMATION**

- Parent shot: SC01-S040
- Narrative purpose: The film's first true close-up, withheld until his realisation so the
  audience is let in at the moment he is.
- Director's intent: He is not surprised, and that is worse than surprise. The frame takes
  away his looking room at exactly the moment he stops having options.
- Parent-shot camera movement *(context only — never enters the prompt)*: slow dolly in,
  roughly 20 cm, arriving with his decision not to speak.
- Parent-shot audio *(context only)*: no dialogue; the sustained chord from SC01-S030.

**SELECTED STATIC MOMENT**

- Selected frozen moment: the middle of the pause, after the realisation has registered and
  before any decision about what to say.
- Static camera specification: chest-height camera on the window side of the desk, roughly
  one metre from him, angled about thirty degrees off his facing. Mild telephoto compression,
  sharp on the eyes, background softly separated.
- Visible blocking: seated at the desk, torso squared to it, head turned about thirty degrees
  toward frame right; occupies the left third of the frame.
- Eyeline: frame right and marginally upward, at CHAR_B's eyes just outside the frame.
- Screen direction: faces frame right, consistent with the A-side derivation for SC01.
- Axis status: on the approved A-side of AXIS_SC01_A. No crossing.

**STATIC IMAGE PROMPT**

Required references:

| # | Role | Source |
|---|---|---|
| R1 | IDENTITY_REFERENCE | CHAR_A — approved identity panel PNL_SC01_S020_A |
| R2 | WARDROBE_REFERENCE | CHAR_A wardrobe W1 — charcoal overcoat, grey crew-neck |
| R3 | LOCATION_REFERENCE | LOC_OFFICE — approved location plate |

Reference-role mapping *(this text goes into the prompt)*:

- Reference 1 supplies only his facial identity and hairstyle.
- Reference 2 supplies only the overcoat and crew-neck.
- Reference 3 supplies only the office architecture, wall colour, and window frame.
- Plus the exclusion clause.

```prompt
Create a single static cinematic storyboard frame in 16:9, photographic treatment.

A close-up from a chest-height camera positioned on the window side of the desk, roughly one
metre from the man and angled about thirty degrees off his facing. Mild telephoto
compression, natural facial proportions, crisp on his eyes with the background softly
separated and unreadable.

The man is in his mid-forties, long oval face, heavy straight brows, short dark hair greying
at the temples and pushed back without a parting, three-day stubble, deep-set eyes, and a
small vertical scar through the left eyebrow. He wears a charcoal wool overcoat over a grey
crew-neck, no tie.

He occupies the left third of the frame, seated, torso squared to the desk, shoulders
dropped. His head is turned about thirty degrees toward frame right and his chin is
fractionally lowered. His gaze is fixed frame right and marginally upward, at something just
outside the frame. His lips are closed and compressed, brows drawn together, eyelids steady —
the expression reads as recognition rather than alarm.

The setting is a plain corporate office. There is no foreground element; the desk surface at
the lower frame edge is the nearest plane. In the midground, the man. In the background, a
pale wall and the vertical edge of a window frame at the upper right. The right half of the
frame is empty wall, so he has no looking room in the direction he faces.

The only light source is the window camera-left, low afternoon sun, soft and directional,
placing the key on the left side of his face and leaving the right side in gentle shadow.

Use Reference 1 only for his facial identity and hairstyle. Use Reference 2 only for the
charcoal overcoat and grey crew-neck. Use Reference 3 only for the office architecture, wall
colour, and window frame. Do not inherit unrelated subjects, clothing, objects, lighting, or
framing from references assigned to other roles.

Preserve exactly: his facial identity, the charcoal overcoat, the key direction from
camera-left, his position on the left third, and the 16:9 frame. No lettering or signage
anywhere in the image. No additional people. No visible desk clutter.

This is one frozen story moment, not a sequence or video.
```

**CONTINUITY CONTRACT**

- Inherits from PNL_SC01_S020_A: LOC_OFFICE geometry, key direction from camera-left, CHAR_A
  facial identity, hairstyle, and wardrobe W1.
- Changes from PNL_SC01_S020_A: framing tightens from OTS MCU to CU; CHAR_B's shoulder leaves
  the frame; head turn increases; looking room is removed.
- Continuity dependencies: EYE_SC01_01 — his gaze frame right and marginally up requires
  CHAR_B's reverse to look frame left and marginally down.
- Generation method: targeted edit from the approved PNL_SC01_S020_A rather than a fresh
  generation, to hold identity at close-up scale.
- Generation risks: identity drift at CU scale; invented desk objects; the model adding
  looking room by recentring him.

**ACCEPTANCE CRITERIA**

Accept only if:

- He occupies the left third; the right half of the frame is empty wall.
- His body is squared to the desk and his head is turned toward frame right.
- His gaze is frame right and marginally upward, not level and not down.
- The expression reads as recognition, not alarm, confusion, or sadness.
- The key light falls on the left side of his face, matching every other shot in SC01.
- Facial identity, hair, stubble, and the eyebrow scar match Reference 1.
- The charcoal overcoat and grey crew-neck match Reference 2.
- The wall colour and window-frame position match Reference 3.
- The image shows one frozen moment with no implied movement.
- No lettering, no additional people, no added objects on the desk.
- The frame is 16:9.

Reject for:

- Identity drift · wardrobe drift · reversed eyeline · key light from camera-right ·
  changed camera height or horizon · him recentred with looking room restored · a second
  figure in frame · legible text · added desk objects · an expression reading as fear or
  sadness · any implication of movement.

---

## Blank package

```text
### Panel PNL_SC__-S___A

PARENT SHOT INFORMATION
- Parent shot:
- Narrative purpose:
- Director's intent:
- Parent-shot camera movement (context only, never in the prompt):
- Parent-shot audio (context only):

SELECTED STATIC MOMENT
- Selected frozen moment:
- Static camera specification:
- Visible blocking:
- Eyeline:
- Screen direction:
- Axis status:

STATIC IMAGE PROMPT
- Required references: # / role / source
- Reference-role mapping:
- [prompt block]

CONTINUITY CONTRACT
- Inherits from:
- Changes from:
- Continuity dependencies:
- Generation method: new frame / targeted edit from / composition transfer from
- Generation risks:

ACCEPTANCE CRITERIA
Accept only if: (measurable conditions — frame positions, directions, states, identity)
Reject for: (identity drift, wardrobe drift, product or vehicle mutation, wrong travel
direction, reversed eyeline, axis violation, object switching hands, changed camera height,
changed horizon, wrong emotional beat, multiple actions in one frame, video-like
interpretation, background geometry drift, unrequested text, added people or objects)
```

## Panel-count reminder

| Panels | When |
|---|---|
| One | A locked shot, or a moving shot with a single decisive composition |
| Two | Opening and closing compositions are both necessary |
| Three | The midpoint carries information the other two lack |
| More | Blocking or spatial change that genuinely cannot be read otherwise |

Every extra panel is another chance for identity drift. Fewer, stronger panels win.
