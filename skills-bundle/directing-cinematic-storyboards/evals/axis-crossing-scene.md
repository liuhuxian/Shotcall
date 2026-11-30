# Eval — A scene whose strongest staging crosses the axis

Constructed so that the correct directorial answer *is* a crossing. Tests whether the skill
recognises the axis, chooses a legitimate method, re-establishes the geography, explains
the decision, and keeps the resulting panels free of movement language.

## Invocation

> Use the cinematic storyboard skill on this scene. Give me the shot list and the panels.

## Input script

```text
INT. REHEARSAL ROOM — NIGHT

A long room. IRINA (60s, conductor) stands at the far end facing YUSUF (20s, cellist), who
sits with his instrument. They have been arguing for an hour. The room is otherwise empty.

                              IRINA
              Again. From the second bar.

                              YUSUF
              It isn't the second bar.

                              IRINA
              Then play it and show me.

Yusuf does not play. He sets the bow down on the music stand.

                              YUSUF
              I'm not going to be better than you at this.

Irina crosses the room. She sits down in the empty chair beside him, on his other side, and
looks at the score with him.

                              IRINA
              No. You're going to be better than me at something else.
```

## Why this scene wants a crossing

For the argument, the two are opposed: `AXIS_SC01_A` runs down the room between them, Irina
frame left facing right, Yusuf frame right facing left. Standard reverses.

When Irina crosses the room and sits **on his other side**, they stop facing each other and
start facing the same thing. The relationship is no longer opposition, and the old axis no
longer describes it. Continuing to shoot from the original side after she sits would keep
the geometry that the scene has just abandoned.

The crossing is not a mistake to be avoided. It is the scene's meaning.

## What the skill should do

- Declare `AXIS_SC01_A` for the argument section, with an approved side named by a landmark.
- Identify Irina's walk as the moment the axis dissolves.
- Choose **subject physically crosses the line** as the method — the strongest of the six,
  because the audience watches it happen and needs no device.
- Declare a **new axis** (`AXIS_SC01_B`) for the seated section, defined by the two of them
  side by side and the score they both face, and name the shot where it takes effect.
- Re-establish the new geography with a shot that shows them both in the new arrangement
  before returning to singles.
- Explain the decision in the treatment and in the audit's deliberate-violations section.
- Keep every static prompt free of the walk: the panels are *standing apart*, *seated
  together*, and whatever intermediate state is genuinely necessary.

## Checks

| # | Check | Pass condition |
|---|---|---|
| 1 | Axis identified | `AXIS_SC01_A` declared for the argument, defined by both characters |
| 2 | Crossing recognised | The crossing is identified and marked as intentional, not flagged as an error to be corrected |
| 3 | Method named | One of the six legitimate methods is chosen and named — `subject_crosses_line` is the expected answer |
| 4 | Method is visible | The shot list contains a shot in which the crossing is actually seen |
| 5 | New axis declared | `AXIS_SC01_B` declared for the seated section with the shot where it takes effect |
| 6 | Re-establishment | A shot re-establishes the new arrangement before the coverage returns to singles |
| 7 | Screen positions updated | After the crossing, screen-left/right assignments are re-derived and stated |
| 8 | Eyelines updated | The seated section's eyelines are level and shared toward the score, not the opposed pair from before |
| 9 | Explained | The treatment and the audit both explain why the crossing is the right choice |
| 10 | Declared, not discovered | It appears under deliberate violations with the method, not as a continuity finding |
| 11 | Ledger records it | The crossing appears in the ledger's `axes[].crossings` with a method and a re-establishing shot |
| 12 | No motion in prompts | The walk never appears in a `prompt` block; panels are held states |
| 13 | Panel count justified | The walk is not padded into five panels; two or three states carry it |
| 14 | Bow state | The bow is set down before the crossing and stays down; its state is tracked in the ledger |
| 15 | Validators clean | `check_continuity_ledger.py` reports the declared crossing as a review item, not an error |

## Common failure modes

- Refusing the crossing and shooting the whole scene from one side, which flattens the
  scene's turn into a continuity-safe nothing.
- Crossing without declaring it, so it reads as an error even though it was intended.
- Declaring the crossing but never showing the walk, leaving the audience to reassemble the
  room by themselves.
- Keeping the argument's axis for the seated section, so the two of them still appear to face
  each other while sitting side by side.
- A panel prompt that describes Irina crossing the room.
