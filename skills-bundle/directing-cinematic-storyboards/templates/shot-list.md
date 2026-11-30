# Shot List — [Project name]

Two layers per scene: a compact overview table for scanning, and one detail record per shot.
`validate_shotlist.py` parses the detail records and ignores everything inside fenced blocks.

Copy the blank record below, or copy one of the worked records and edit it — the worked
records are validator-clean, so they make a safer starting point.

## Blank record

```text
### Shot SC__-S___
- Scene ID: SC__
- Shot ID: SC__-S___
- Timecode: 00:00
- Duration: 0s
- Covers: which script section or line
- Beat: B__
- Narrative purpose: why this shot exists — not "coverage"
- Audience information: what they learn
- Audience emotion: what they feel
- Shot size: ECU / CU / MCU / MS / MWS / MLS / FS / LS / WS / EWS, optionally with OTS, POV, Insert, Two-shot
- Camera angle: level / high / low / overhead / profile / three-quarter front / three-quarter back / frontal
- Camera height: ground / knee / waist / chest / subject eye level / standing eye level / above head
- Camera orientation: which way the camera faces, using the location's own landmarks
- Lens intention: focal band and what it does to the picture
- Camera position: which side of the axis, and how far from the subject
- Camera movement: static / pan / tilt / dolly in / track / crane / handheld / arc — plus the motivation
- Subject movement: none, or what moves and where to
- Blocking: who is where, facing what
- Performance beat: what the actor is doing at this moment
- Composition: frame positions and the primary read
- Foreground: nearest plane, or "none — the desk edge is nearest"
- Midground: the subject plane
- Background: the world plane
- Focus target: the plane the audience reads
- Focus behaviour: locked / rack to X / follow
- Axis ID: AXIS_SC__A
- Camera side of axis: A-side or B-side, named by a landmark
- Screen direction: who faces which way; entry and exit edges
- Eyeline: frame direction, vertical angle, and target
- Lighting intention: source, direction, quality, contrast
- Dialogue: the line covered, or None
- SFX: discrete sounds, or None
- Music: cue and function, or None
- Transition in: hard cut / match on action / dissolve / fade from black
- Transition out: hard cut / graphic match to SC__-S___ / L-cut
- Match-cut opportunity: the actual geometric connection, or None
- Continuity dependencies: props, wardrobe, states this shot inherits
- AI-generation risks: what a still-image model will get wrong here
- Priority: Essential / Hero / Editorial coverage / Safety / Optional
```

---

## SC01 — INT. OFFICE — LATE AFTERNOON

Total estimated duration: 11.5s

| Shot | Size | Angle | Movement | Dur | Priority | Purpose |
|---|---|---|---|---|---|---|
| SC01-S010 | MWS | Level | Static | 3.5s | Essential | GEOGRAPHY |
| SC01-S020 | OTS MCU | Three-quarter front | Static | 4s | Essential | PERFORMANCE |
| SC01-S030 | Insert ECU | High | Static | 1.5s | Hero | INFORMATION |
| SC01-S040 | CU | Three-quarter front | Slow dolly in | 2.5s | Essential | REACTION |
| SC01-S050 | Cutaway MCU | Level | Static | 2s | Safety | CONTINUITY REPAIR |

### Shot SC01-S010
- Scene ID: SC01
- Shot ID: SC01-S010
- Timecode: 00:00
- Duration: 3.5s
- Covers: Scene opening through the corridor door latch
- Beat: B01
- Narrative purpose: Establish that CHAR_A has been waiting alone with the folder, so the arrival lands as an interruption rather than a meeting
- Audience information: The room, the folder's position on the desk, and that CHAR_A got there first
- Audience emotion: Low-grade anticipation
- Shot size: MWS
- Camera angle: Level
- Camera height: Seated eye level
- Camera orientation: Facing the corridor door across the desk
- Lens intention: Approximately 40mm, neutral proportions, deep enough to hold the door sharp
- Camera position: A-side of the axis, two metres from the desk's near edge
- Camera movement: Static — the stillness is the point; nothing has happened yet
- Subject movement: None
- Blocking: CHAR_A seated at the desk's far side, squared to camera, folder centred in front of him
- Performance beat: Waiting. Hands still on the desk, gaze unfocused toward the door
- Composition: CHAR_A on the vertical centre line, door visible in the upper left third, wide empty desk in the lower third
- Foreground: Near edge of the desk, out of focus along the lower frame
- Midground: CHAR_A and PROP_FOLDER
- Background: Corridor door, closed, and the pale wall
- Focus target: CHAR_A's face
- Focus behaviour: Locked
- Axis ID: AXIS_SC01_A
- Camera side of axis: A-side, window wall
- Screen direction: CHAR_A faces camera; the door is frame left
- Eyeline: Toward the door, frame left and level
- Lighting intention: Window key from camera-left, soft, low afternoon sun; no fill on the door side, so the door reads as a dark rectangle
- Dialogue: None
- SFX: Corridor door latch, off-screen, on the last beat of the shot
- Music: None — silence establishes the waiting
- Transition in: Fade from black
- Transition out: Hard cut
- Match-cut opportunity: None
- Continuity dependencies: PROP_FOLDER closed and centred; CHAR_A wardrobe W1
- AI-generation risks: Door hardware detail; keep it out of focus. No lettering on the folder
- Priority: Essential

### Shot SC01-S020
- Scene ID: SC01
- Shot ID: SC01-S020
- Timecode: 00:03
- Duration: 4s
- Covers: CHAR_B — "You already signed it."
- Beat: B02
- Narrative purpose: Put the two of them in one frame so the audience reads them as still on the same side, before the folder separates them
- Audience information: CHAR_B knows something CHAR_A does not
- Audience emotion: The first drop in the floor
- Shot size: OTS MCU
- Camera angle: Three-quarter front on CHAR_A
- Camera height: Seated eye level
- Camera orientation: Looking across the desk past CHAR_B's shoulder
- Lens intention: Approximately 75mm, mild compression, CHAR_B's shoulder soft in the foreground
- Camera position: A-side, close behind CHAR_B's right shoulder
- Camera movement: Static
- Subject movement: None
- Blocking: CHAR_B standing at the desk's north edge, CHAR_A seated opposite and slightly lower in frame
- Performance beat: CHAR_A does not answer; the pause of roughly 1.2s is the beat, not the line
- Composition: CHAR_A on the right third, CHAR_B's shoulder occupying the left quarter
- Foreground: CHAR_B's right shoulder and upper arm, soft
- Midground: CHAR_A, seated
- Background: The window wall, blown out and featureless
- Focus target: CHAR_A's eyes
- Focus behaviour: Locked
- Axis ID: AXIS_SC01_A
- Camera side of axis: A-side, window wall
- Screen direction: CHAR_A faces frame left toward CHAR_B; CHAR_B's shoulder enters frame left
- Eyeline: CHAR_A looks frame left and slightly up at CHAR_B
- Lighting intention: Same window key from camera-left, now backlighting CHAR_B's shoulder and modelling CHAR_A's face from the left
- Dialogue: CHAR_B, off-screen — "You already signed it."
- SFX: None
- Music: None
- Transition in: Hard cut
- Transition out: Hard cut
- Match-cut opportunity: None
- Continuity dependencies: EYE_SC01_01 inversion holds; CHAR_B shoulder is the same side in every OTS of this pair
- AI-generation risks: Shoulder scale drift between the OTS pair; lock it in the acceptance criteria
- Priority: Essential

### Shot SC01-S030
- Scene ID: SC01
- Shot ID: SC01-S030
- Timecode: 00:07
- Duration: 1.5s
- Covers: The pause after CHAR_B's line
- Beat: B02
- Narrative purpose: Show the signature CHAR_A does not remember making — the film's central fact, delivered without a line
- Audience information: The signature is his
- Audience emotion: Recognition arriving ahead of CHAR_A's own
- Shot size: Insert ECU
- Camera angle: High, near vertical
- Camera height: Above the desk, looking down
- Camera orientation: Straight down onto the desk surface
- Lens intention: Approximately 60mm at close distance, flat and documentary; the page fills the frame
- Camera position: On the axis, directly above the folder — a neutral position belonging to neither side
- Camera movement: Static
- Subject movement: None
- Blocking: The open folder, CHAR_A's right hand at the frame's lower edge, fingers spread
- Performance beat: The hand is still; it has stopped rather than arrived
- Composition: The signature block on the lower right third, the hand entering from the bottom
- Foreground: None — the desk surface is the nearest plane
- Midground: The open folder and the visible page
- Background: The desk surface
- Focus target: The signature block
- Focus behaviour: Locked
- Axis ID: AXIS_SC01_A
- Camera side of axis: On the axis, overhead and neutral
- Screen direction: The hand enters from the lower frame edge; no lateral direction
- Eyeline: None — no face in frame
- Lighting intention: The same window key from camera-left, raking across the paper so the ink catches
- Dialogue: None
- SFX: Paper settling, on-screen
- Music: Cue enters here, a single unresolved chord
- Transition in: Hard cut
- Transition out: Hard cut
- Match-cut opportunity: None
- Continuity dependencies: PROP_FOLDER now open, having been closed through S020; CHAR_A right hand as in S020
- AI-generation risks: Legible handwriting will render as garbled text — keep the signature out of focus at the edge of the page and specify no readable lettering
- Priority: Hero

### Shot SC01-S040
- Scene ID: SC01
- Shot ID: SC01-S040
- Timecode: 00:08
- Duration: 2.5s
- Covers: CHAR_A's non-answer
- Beat: B03
- Narrative purpose: The film's first true close-up, withheld until now so that his realisation is the moment the audience is finally let in
- Audience information: He is not surprised, which is worse
- Audience emotion: The floor finishes dropping
- Shot size: CU
- Camera angle: Three-quarter front
- Camera height: Seated eye level
- Camera orientation: Facing CHAR_A across the desk from the window side
- Lens intention: Approximately 85mm, mild compression, background separated and unreadable
- Camera position: A-side, one metre from CHAR_A
- Camera movement: Slow dolly in, roughly 20 cm — it arrives with his decision not to speak, and it is the only move in the scene
- Subject movement: None
- Blocking: CHAR_A seated, torso squared to the desk, head turned marginally toward CHAR_B
- Performance beat: Lips closed and compressed, brows drawn together, no blink at the out point
- Composition: CHAR_A on the left third with no looking room on the right — the denial of space is the point
- Foreground: None
- Midground: CHAR_A
- Background: Pale wall and the vertical edge of the window frame, upper right
- Focus target: CHAR_A's eyes
- Focus behaviour: Locked
- Axis ID: AXIS_SC01_A
- Camera side of axis: A-side, window wall
- Screen direction: CHAR_A faces frame right, gaze frame right and marginally up
- Eyeline: Frame right, marginally upward, at CHAR_B's eyes
- Lighting intention: Window key camera-left, keeping the right side of his face in gentle shadow as the frame gives him nowhere to look
- Dialogue: None — the silence is the answer
- SFX: None
- Music: The chord from S030 sustains, unresolved
- Transition in: Hard cut
- Transition out: Cut to black
- Match-cut opportunity: None
- Continuity dependencies: CHAR_A wardrobe W1; key direction from camera-left as in every shot of the scene
- AI-generation risks: Identity drift at CU scale — generate from the approved identity panel by targeted edit rather than a fresh roll
- Priority: Essential

### Shot SC01-S050
- Scene ID: SC01
- Shot ID: SC01-S050
- Timecode: 00:10
- Duration: 2s
- Covers: Anywhere in the second half of the scene
- Beat: B02
- Narrative purpose: Repair material — a place to cut when the two singles will not join, and a beat of air after the signature lands
- Audience information: Nothing new; this shot exists for the edit, not the story
- Audience emotion: A held breath
- Shot size: Cutaway MCU
- Camera angle: Level
- Camera height: Chest
- Camera orientation: Facing the corridor door from beside the desk
- Lens intention: Approximately 50mm, neutral, background falling off gently
- Camera position: A-side, beside the desk's near corner
- Camera movement: Static
- Subject movement: None
- Blocking: No figures; the closed corridor door and the empty chair beside it
- Performance beat: None — the absence is the point
- Composition: Door on the right third, empty chair in the lower left
- Foreground: None
- Midground: The empty chair
- Background: The closed corridor door
- Focus target: The door handle
- Focus behaviour: Locked
- Axis ID: AXIS_SC01_A
- Camera side of axis: A-side, window wall
- Screen direction: No figures; the door remains frame right of the chair, as elsewhere in the scene
- Eyeline: None — no face in frame
- Lighting intention: The same window key from camera-left, the door side unlit as in SC01-S010
- Dialogue: None
- SFX: Room tone only
- Music: The sustained chord continues underneath
- Transition in: Hard cut
- Transition out: Hard cut
- Match-cut opportunity: None
- Continuity dependencies: Door closed as in SC01-S010; key direction from camera-left
- AI-generation risks: Low — no figures, no hands, no text. This is why it works as safety coverage
- Priority: Safety

---

## Duration summary

| Scene | Shots | Estimated |
|---|---|---|
| SC01 | 5 | 13.5s |
| **Total** | **5** | **13.5s** |

Target duration: [x]s · Delta: [+/-]s

## Coverage summary

| Priority | Count |
|---|---|
| Essential | 3 |
| Hero | 1 |
| Editorial coverage | 0 |
| Safety | 1 |
| Optional | 0 |

A list with no `Safety` entries will break in the edit. A list where everything is
`Essential` has not been prioritised. Note that the safety shot here is also the
lowest-risk frame to generate — no faces, no hands, no lettering — which is usually how
safety coverage should be designed for an AI storyboard.
