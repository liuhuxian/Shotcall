# Scene Geography — [Project name]

One map per scene. Written before any coverage is designed.

---

## SC01 — [INT./EXT. LOCATION — TIME]

**Location:** LOC_[NAME]
**Present:** CHAR_A, CHAR_B
**Objects:** PROP_[NAME]
**Time / light:** [time of day; motivated source and its direction relative to the space]

### Plan

```text
                 window wall (motivated key, low afternoon sun)
        ────────────────────────────────────────────────────
                 ▲ APPROVED CAMERA ZONE (A-side)
                 │
   [CHAR_B standing] ──────── desk ──────── [CHAR_A seated]
     facing frame left          │            facing frame right
                          PROP_FOLDER
                       (centre, label toward CHAR_A)
                 │
        ──── AXIS_SC01_A runs through both heads ────
                 ✗ camera never crosses to the filing-cabinet side
                                        door (frame left, behind CHAR_A)
```

### Positions and facing

| Element | Position at scene start | Facing | Notes |
|---|---|---|---|
| CHAR_A | Seated, south side of the desk | Toward CHAR_B, frame right | Eye height ~115 cm |
| CHAR_B | Standing, north side | Toward CHAR_A, frame left | Eye height ~165 cm |
| PROP_FOLDER | Centre of the desk | Long edge toward CHAR_A | Closed |

### Movement paths

| Who | Path | Entry edge | Exit edge | Shots |
|---|---|---|---|---|
| CHAR_B | Enters through the corridor door, crosses to the desk's north edge, remains | frame left | — | SC01-S020 → S030 |

### Architectural anchors

- Corridor door: frame left, behind CHAR_A, closed at scene start.
- Window: full-height, behind CHAR_B, upper right of frame from the A-side.
- Filing cabinet: against the south wall — camera never goes past it.

### Axis

```text
AXIS_SC01_A
  Defined by:  CHAR_A (seated, south) ↔ CHAR_B (standing, north)
  A-side:      the window wall side
  Approved:    A-side only, SC01-S010 through SC01-S090
  Crossing:    none planned
```

### Screen-direction derivation (from the A-side)

- CHAR_A appears **frame left**, facing **frame right**.
- CHAR_B appears **frame right**, facing **frame left**.
- The window is behind CHAR_B, upper right.
- The door is behind CHAR_A, off frame left.

### Eyelines

```text
EYE_SC01_01
  CHAR_A (seated) looks frame RIGHT and slightly UP at CHAR_B.
  → CHAR_B must look frame LEFT and slightly DOWN at CHAR_A.
  Height difference: CHAR_B's eyes ~50 cm above CHAR_A's.
```

### Approved camera zone

> Anywhere between the window wall and the desk's south edge. Camera never goes behind
> CHAR_B's side of the desk or past the filing cabinet.

### Planes

| Plane | Typical content |
|---|---|
| Foreground | Desk edge; CHAR_B's shoulder in the OTS pair |
| Midground | Whichever character the shot is on; the folder |
| Background | The window wall or the corridor door, depending on the side |

### Vehicles

*(Delete if none.)*

| Property | Value |
|---|---|
| Orientation | Nose toward frame right, parallel to the building line |
| Travel direction | Frame left → frame right, established SC02-S010 |
| Camera-facing side | Driver's side |
| State | Clean, dry, lights off, all doors closed |

### Planned axis crossings

*(Delete if none.)*

```text
SC0_-S0__ crosses AXIS_SC0__A.
Method:    [visible camera movement / neutral frontal shot / overhead re-establish /
            subject physically crosses / new establishing shot / scene transition]
Motivation:[why the reversal means something]
Re-established at: SC0_-S0__
```

---

## Geography checklist

- [ ] Location ID and named architectural anchors
- [ ] Axis defined by two named elements
- [ ] Approved camera zone described in terms of the real space
- [ ] Screen-left/right derived once and stated
- [ ] Every eyeline has direction, vertical angle, and relative height
- [ ] Entry and exit edges recorded for every movement
- [ ] Vehicle orientation, travel direction, camera-facing side, and state
- [ ] Additional axes named with the shot where each takes effect
- [ ] Any planned crossing paired with a legitimate method
