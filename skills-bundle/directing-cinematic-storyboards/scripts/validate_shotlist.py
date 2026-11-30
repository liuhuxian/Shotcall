#!/usr/bin/env python3
"""Validate a cinematic shot list written in the canonical detail-record format.

The parser reads records shaped like this, and ignores everything inside fenced code
blocks so that blank templates and examples can share the file:

    ### Shot SC01-S010
    - Scene ID: SC01
    - Shot ID: SC01-S010
    - Duration: 3.5s
    - Narrative purpose: ...
    - Priority: Essential

Field names are matched case-insensitively with punctuation and spacing ignored, so
`Shot size`, `Shot Size`, and `shot-size` are equivalent. `None` and `N/A` are valid
values for dialogue, SFX, music, and other optional-content fields.

Findings are graded error / warning / review. Exit status is 1 when errors are present
(or when warnings are present under --strict), 2 when the input cannot be read.

The script deliberately does not require every optional technique in every shot — a shot
with no match cut and no dialogue is a normal shot, not an incomplete one.

Usage:
    validate_shotlist.py SHOTLIST.md
    validate_shotlist.py SHOTLIST.md --target 30
    validate_shotlist.py SHOTLIST.md --strict --format json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ERROR = "error"
WARNING = "warning"
REVIEW = "review"

REQUIRED_FIELDS = [
    "scene id",
    "shot id",
    "duration",
    "narrative purpose",
    "shot size",
    "camera angle",
    "camera movement",
    "screen direction",
    "axis id",
    "continuity dependencies",
    "priority",
]

RECOMMENDED_FIELDS = [
    "timecode",
    "covers",
    "beat",
    "audience information",
    "audience emotion",
    "camera height",
    "camera orientation",
    "lens intention",
    "camera position",
    "subject movement",
    "blocking",
    "performance beat",
    "composition",
    "foreground",
    "midground",
    "background",
    "focus target",
    "focus behaviour",
    "camera side of axis",
    "eyeline",
    "lighting intention",
    "dialogue",
    "sfx",
    "music",
    "transition in",
    "transition out",
    "match-cut opportunity",
    "ai-generation risks",
]

# Accepted spelling variants, normalised to the canonical key.
FIELD_ALIASES = {
    "focus behavior": "focus behaviour",
    "estimated duration": "duration",
    "estimated timecode": "timecode",
    "script section": "covers",
    "dramatic beat": "beat",
    "match cut opportunity": "match-cut opportunity",
    "matchcut opportunity": "match-cut opportunity",
    "eyeline direction and height": "eyeline",
    "ai generation risks": "ai-generation risks",
    "ai-generation risk": "ai-generation risks",
    "sound effects": "sfx",
}

VALID_PRIORITIES = {
    "essential",
    "hero",
    "editorial coverage",
    "safety",
    "optional",
}

SHOT_ID_RE = re.compile(r"^(SC\d{2}[A-Z]?)-S(\d{3})$")
HEADING_RE = re.compile(r"^#{2,6}\s+Shot\s+(\S+)\s*$", re.IGNORECASE)
FIELD_RE = re.compile(r"^\s*[-*]\s*\*{0,2}([^:*]+?)\*{0,2}\s*:\s*(.*)$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
PLACEHOLDER_RE = re.compile(
    r"\b(TBD|TODO|FIXME|XXX|TK)\b|\?\?\?|<[^>]*>|\[(?!.*\])", re.IGNORECASE
)
BRACKET_PLACEHOLDER_RE = re.compile(r"\[[^\]]*\]")
EMPTY_VALUES = {"", "-", "—", "…", "...", "[]"}
NONE_VALUES = {"none", "n/a", "na", "not applicable", "—", "-"}

DURATION_RE = re.compile(
    r"^\s*(?:~|approx\.?|about\s+)?(\d+(?:\.\d+)?)\s*(s|sec|secs|second|seconds)?\s*$",
    re.IGNORECASE,
)
TIMECODE_DURATION_RE = re.compile(r"^\s*(\d{1,2}):(\d{2})(?:\.(\d+))?\s*$")


@dataclass
class Finding:
    line: int
    severity: str
    shot: str
    rule_id: str
    message: str


@dataclass
class Shot:
    heading_id: str
    line: int
    fields: dict = field(default_factory=dict)
    field_lines: dict = field(default_factory=dict)


def normalise_key(raw: str) -> str:
    key = raw.strip().lower()
    key = key.replace("’", "'")
    key = re.sub(r"[^a-z0-9\- ]+", "", key)
    key = re.sub(r"\s+", " ", key).strip()
    key = key.replace("-", " ") if key not in {"ai-generation risks", "match-cut opportunity"} else key
    key = re.sub(r"\s+", " ", key).strip()
    # Re-apply hyphenated canonical forms after the space normalisation above.
    if key == "ai generation risks":
        key = "ai-generation risks"
    if key in ("match cut opportunity", "matchcut opportunity"):
        key = "match-cut opportunity"
    return FIELD_ALIASES.get(key, key)


def parse_duration(value: str):
    """Return seconds as a float, or None if unparseable."""
    m = DURATION_RE.match(value)
    if m:
        return float(m.group(1))
    m = TIMECODE_DURATION_RE.match(value)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2)) + (
            float("0." + m.group(3)) if m.group(3) else 0.0
        )
    return None


def parse_shots(path: Path):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")

    shots = []
    current = None
    in_fence = False
    fence_marker = ""
    for idx, line in enumerate(lines, start=1):
        fm = FENCE_RE.match(line)
        if fm:
            if not in_fence:
                in_fence = True
                fence_marker = fm.group(1)[0]
            elif fm.group(1)[0] == fence_marker:
                in_fence = False
            continue
        if in_fence:
            continue

        hm = HEADING_RE.match(line)
        if hm:
            current = Shot(heading_id=hm.group(1).strip(), line=idx)
            shots.append(current)
            continue
        if line.startswith("#"):
            current = None
            continue
        if current is None:
            continue
        fmatch = FIELD_RE.match(line)
        if fmatch:
            key = normalise_key(fmatch.group(1))
            if not key:
                continue
            current.fields[key] = fmatch.group(2).strip()
            current.field_lines[key] = idx
    return shots


def check_shot(shot: Shot, seen_ids: dict, findings: list) -> None:
    def add(sev, rule_id, message, line=None):
        findings.append(
            Finding(
                line=line if line is not None else shot.line,
                severity=sev,
                shot=shot.heading_id,
                rule_id=rule_id,
                message=message,
            )
        )

    # --- ID integrity ---------------------------------------------------------
    if not SHOT_ID_RE.match(shot.heading_id):
        add(
            WARNING,
            "shot-id-format",
            f"Shot ID '{shot.heading_id}' does not match the SCnn-Snnn convention. "
            "Non-standard IDs break panel IDs and cross-references.",
        )
    if shot.heading_id in seen_ids:
        add(
            ERROR,
            "duplicate-shot-id",
            f"Shot ID '{shot.heading_id}' already used at line {seen_ids[shot.heading_id]}. "
            "IDs are permanent and unique; use an inserted number such as S025.",
        )
    else:
        seen_ids[shot.heading_id] = shot.line

    field_shot_id = shot.fields.get("shot id", "").strip()
    if field_shot_id and field_shot_id != shot.heading_id:
        add(
            ERROR,
            "shot-id-mismatch",
            f"Heading says '{shot.heading_id}' but the Shot ID field says "
            f"'{field_shot_id}'.",
            shot.field_lines.get("shot id"),
        )

    scene_id = shot.fields.get("scene id", "").strip()
    if scene_id:
        m = SHOT_ID_RE.match(shot.heading_id)
        if m and m.group(1) != scene_id:
            add(
                ERROR,
                "scene-id-mismatch",
                f"Shot ID implies scene '{m.group(1)}' but Scene ID says '{scene_id}'.",
                shot.field_lines.get("scene id"),
            )

    # --- required and recommended fields --------------------------------------
    for key in REQUIRED_FIELDS:
        if key not in shot.fields:
            add(ERROR, "missing-required-field", f"Missing required field: {key}.")
        elif shot.fields[key].strip() in EMPTY_VALUES:
            add(
                ERROR,
                "empty-required-field",
                f"Required field '{key}' is empty.",
                shot.field_lines.get(key),
            )

    missing_recommended = [k for k in RECOMMENDED_FIELDS if k not in shot.fields]
    if missing_recommended:
        add(
            WARNING,
            "missing-recommended-fields",
            "Missing recommended field(s): " + ", ".join(missing_recommended) + ".",
        )

    # --- placeholders ----------------------------------------------------------
    for key, value in shot.fields.items():
        stripped = value.strip()
        if PLACEHOLDER_RE.search(stripped) or BRACKET_PLACEHOLDER_RE.fullmatch(stripped):
            add(
                ERROR,
                "unresolved-placeholder",
                f"Field '{key}' still contains a placeholder: {stripped!r}.",
                shot.field_lines.get(key),
            )

    # --- narrative purpose quality --------------------------------------------
    purpose = shot.fields.get("narrative purpose", "").strip()
    if purpose:
        if purpose.lower() in NONE_VALUES:
            add(
                ERROR,
                "no-narrative-purpose",
                "Every shot needs a reason to exist. 'None' is not one.",
                shot.field_lines.get("narrative purpose"),
            )
        elif len(purpose.split()) < 4 or re.fullmatch(
            r"(coverage|b-?roll|filler|establishing|nice shot)\.?", purpose, re.IGNORECASE
        ):
            add(
                WARNING,
                "weak-narrative-purpose",
                f"Narrative purpose {purpose!r} does not say what the shot does for the "
                "story.",
                shot.field_lines.get("narrative purpose"),
            )

    # --- priority --------------------------------------------------------------
    priority = shot.fields.get("priority", "").strip().lower().rstrip(".")
    if priority and priority not in VALID_PRIORITIES:
        add(
            ERROR,
            "invalid-priority",
            f"Priority {shot.fields['priority']!r} is not one of: Essential, Hero, "
            "Editorial coverage, Safety, Optional.",
            shot.field_lines.get("priority"),
        )

    # --- duration --------------------------------------------------------------
    dur_raw = shot.fields.get("duration", "").strip()
    if dur_raw:
        seconds = parse_duration(dur_raw)
        if seconds is None:
            add(
                ERROR,
                "invalid-duration",
                f"Duration {dur_raw!r} is not parseable. Use '3.5s', '4 seconds', or "
                "'MM:SS'.",
                shot.field_lines.get("duration"),
            )
        elif seconds <= 0:
            add(
                ERROR,
                "invalid-duration",
                "Duration must be greater than zero.",
                shot.field_lines.get("duration"),
            )
        elif seconds > 60:
            add(
                REVIEW,
                "long-duration",
                f"{seconds:g}s is a long single shot. Confirm it is deliberate.",
                shot.field_lines.get("duration"),
            )

    # --- axis and screen direction --------------------------------------------
    axis = shot.fields.get("axis id", "").strip()
    if axis and axis.lower() not in NONE_VALUES and not re.match(r"^AXIS_", axis):
        add(
            WARNING,
            "axis-id-format",
            f"Axis ID {axis!r} does not use the AXIS_SCnn_X convention.",
            shot.field_lines.get("axis id"),
        )
    if axis and axis.lower() not in NONE_VALUES and "camera side of axis" not in shot.fields:
        add(
            WARNING,
            "missing-camera-side",
            "An axis is named but the camera's side of it is not recorded, so the "
            "180-degree rule cannot be checked.",
        )


def check_list_level(shots: list, findings: list, target: float | None) -> dict:
    total = 0.0
    unparsed = 0
    priorities: dict = {}
    scenes: dict = {}

    for shot in shots:
        seconds = parse_duration(shot.fields.get("duration", "").strip())
        if seconds is None:
            unparsed += 1
        else:
            total += seconds
        pr = shot.fields.get("priority", "").strip().lower().rstrip(".")
        if pr:
            priorities[pr] = priorities.get(pr, 0) + 1
        sc = shot.fields.get("scene id", "").strip()
        if sc:
            scenes.setdefault(sc, []).append(shot.heading_id)

    # Shot numbers should ascend within a scene; out-of-order IDs usually mean an
    # insertion that was never renumbered in the prose around it.
    for scene, ids in scenes.items():
        numbers = []
        for sid in ids:
            m = SHOT_ID_RE.match(sid)
            if m:
                numbers.append(int(m.group(2)))
        if numbers != sorted(numbers):
            findings.append(
                Finding(
                    line=0,
                    severity=WARNING,
                    shot=scene,
                    rule_id="shot-order",
                    message=f"Shot numbers in {scene} are not in ascending order: {ids}.",
                )
            )

    if not priorities.get("safety"):
        findings.append(
            Finding(
                line=0,
                severity=WARNING,
                shot="(list)",
                rule_id="no-safety-coverage",
                message="No shot is marked Safety. A list with no safety coverage tends to "
                "break in the edit.",
            )
        )
    if priorities and set(priorities) == {"essential"}:
        findings.append(
            Finding(
                line=0,
                severity=WARNING,
                shot="(list)",
                rule_id="unprioritised",
                message="Every shot is Essential, which means nothing has been prioritised.",
            )
        )

    if target is not None and total:
        delta = total - target
        if abs(delta) > target * 0.15:
            if delta > 0:
                advice = (
                    "The list is a plan for a longer piece. Cut shots rather than shaving "
                    "seconds — a 30-second spot with forty shots is a trailer, not a spot."
                )
            else:
                advice = (
                    "Either shots will run longer than estimated (say so), beats are "
                    "missing, or this is one scene of a longer piece — in which case pass "
                    "--target for this scene's own allocation rather than the whole film's."
                )
            findings.append(
                Finding(
                    line=0,
                    severity=WARNING,
                    shot="(list)",
                    rule_id="duration-vs-target",
                    message=f"Estimated total {total:g}s against a {target:g}s target "
                    f"(delta {delta:+g}s, more than 15%). {advice}",
                )
            )

    return {
        "shots": len(shots),
        "scenes": len(scenes),
        "total_duration_seconds": round(total, 2),
        "unparsed_durations": unparsed,
        "priorities": priorities,
    }


def report_text(findings, summary, stream) -> None:
    for f in sorted(findings, key=lambda x: (x.line, x.severity)):
        loc = f"line {f.line:>4}" if f.line else "list-level"
        print(f"{loc}  {f.severity.upper():<7} [{f.rule_id}] {f.shot}", file=stream)
        print(f"                     {f.message}", file=stream)

    counts = {ERROR: 0, WARNING: 0, REVIEW: 0}
    for f in findings:
        counts[f.severity] += 1
    print("", file=stream)
    print(
        f"{summary['shots']} shot(s) across {summary['scenes']} scene(s); "
        f"estimated total {summary['total_duration_seconds']:g}s"
        + (
            f" ({summary['unparsed_durations']} duration(s) unparsed)"
            if summary["unparsed_durations"]
            else ""
        ),
        file=stream,
    )
    if summary["priorities"]:
        spread = " · ".join(
            f"{k.title()} {v}" for k, v in sorted(summary["priorities"].items())
        )
        print(f"priority spread: {spread}", file=stream)
    print(
        f"{counts[ERROR]} error, {counts[WARNING]} warning, {counts[REVIEW]} review",
        file=stream,
    )
    if summary["shots"] == 0:
        print(
            "note: no shot records found. Records must be headed '### Shot SC01-S010' "
            "followed by '- Field: value' lines, outside any fenced code block.",
            file=stream,
        )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="validate_shotlist.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("path", help="shot-list markdown file")
    parser.add_argument(
        "--target",
        type=float,
        default=None,
        help="target duration in seconds, for the timing check",
    )
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)

    path = Path(args.path)
    if not path.is_file():
        print(f"error: no such file: {path}", file=sys.stderr)
        return 2

    shots = parse_shots(path)
    findings: list = []
    seen_ids: dict = {}
    for shot in shots:
        check_shot(shot, seen_ids, findings)
    summary = check_list_level(shots, findings, args.target)

    if args.format == "json":
        counts = {ERROR: 0, WARNING: 0, REVIEW: 0}
        for f in findings:
            counts[f.severity] += 1
        json.dump(
            {"summary": summary, "counts": counts, "findings": [vars(f) for f in findings]},
            sys.stdout,
            indent=2,
        )
        sys.stdout.write("\n")
    else:
        report_text(findings, summary, sys.stdout)

    has_error = any(f.severity == ERROR for f in findings)
    has_warning = any(f.severity == WARNING for f in findings)
    if has_error or (args.strict and has_warning):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
