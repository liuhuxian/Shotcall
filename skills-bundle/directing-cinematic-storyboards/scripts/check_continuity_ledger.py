#!/usr/bin/env python3
"""Validate a JSON continuity ledger.

The ledger is the machine-readable half of the continuity system: per-shot state that a
script can check, so that a reversed eyeline or an object that changes hands is caught
before generation rather than after thirty images exist.

Checks performed:

  * duplicate JSON keys, and IDs reused across namespaces
  * every reference resolves (shot -> location, axis, characters, props, vehicles)
  * wardrobe states exist on the character that claims them
  * prop states are declared, and hands are left / right / both / null
  * vehicle orientation and travel direction use known values, and travel direction is
    consistent within a scene unless a reversal is declared
  * screen positions, facings, and eyeline verticals use known values
  * eyeline pairs invert correctly (frame right + slightly up -> frame left + slightly down)
  * camera side matches the axis's approved side unless a crossing is declared for that shot
  * declared axis crossings name a legitimate method and a re-establishing shot
  * locked properties are not contradicted by any shot

Findings are graded error / warning / review. Exit status is 1 when errors are present
(or when warnings are present under --strict), 2 when the file cannot be read or parsed.

Usage:
    check_continuity_ledger.py continuity-ledger.json
    check_continuity_ledger.py continuity-ledger.json --strict --format json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

ERROR = "error"
WARNING = "warning"
REVIEW = "review"

SCREEN_POSITIONS = {
    "frame_left",
    "frame_right",
    "centre",
    "center",
    "left_third",
    "right_third",
    "foreground_left",
    "foreground_right",
    "background_left",
    "background_right",
    "off_frame",
}
FACINGS = {"frame_left", "frame_right", "camera", "away", "up", "down"}
VERTICALS = {"level", "slightly_up", "sharply_up", "slightly_down", "sharply_down"}
VERTICAL_INVERSE = {
    "level": "level",
    "slightly_up": "slightly_down",
    "slightly_down": "slightly_up",
    "sharply_up": "sharply_down",
    "sharply_down": "sharply_up",
}
DIRECTION_INVERSE = {"frame_left": "frame_right", "frame_right": "frame_left"}
HANDS = {"left", "right", "both", None}
TRAVEL_DIRECTIONS = {
    "left_to_right",
    "right_to_left",
    "toward_camera",
    "away_from_camera",
    "stationary",
}
CROSSING_METHODS = {
    "camera_movement_across_line",
    "neutral_frontal_shot",
    "overhead_reestablish",
    "subject_crosses_line",
    "new_establishing_shot",
    "scene_transition",
}
CAMERA_SIDES = {"A", "B", "on_axis"}
VALID_PRIORITIES = {"Essential", "Hero", "Editorial coverage", "Safety", "Optional"}

TOP_LEVEL = [
    "project",
    "characters",
    "locations",
    "props",
    "vehicles",
    "axes",
    "eyelines",
    "shots",
]


@dataclass
class Finding:
    severity: str
    scope: str
    rule_id: str
    message: str


class Report:
    def __init__(self) -> None:
        self.findings: list = []

    def add(self, severity: str, scope: str, rule_id: str, message: str) -> None:
        self.findings.append(Finding(severity, scope, rule_id, message))

    def error(self, scope, rule_id, message):
        self.add(ERROR, scope, rule_id, message)

    def warn(self, scope, rule_id, message):
        self.add(WARNING, scope, rule_id, message)

    def review(self, scope, rule_id, message):
        self.add(REVIEW, scope, rule_id, message)

    def counts(self) -> dict:
        c = {ERROR: 0, WARNING: 0, REVIEW: 0}
        for f in self.findings:
            c[f.severity] += 1
        return c


def load_ledger(path: Path, report: Report) -> dict:
    """Load JSON, rejecting duplicate keys rather than silently keeping the last one."""

    def object_pairs_hook(pairs):
        seen = set()
        for key, _ in pairs:
            if key in seen:
                report.error(
                    "(file)",
                    "duplicate-key",
                    f"Duplicate JSON key {key!r}; the earlier value would be silently lost.",
                )
            seen.add(key)
        return dict(pairs)

    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")
    try:
        return json.loads(text, object_pairs_hook=object_pairs_hook)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"error: {path} is not valid JSON: {exc}")


def strip_private(mapping):
    if not isinstance(mapping, dict):
        return {}
    return {k: v for k, v in mapping.items() if not k.startswith("_")}


def check_structure(ledger: dict, report: Report) -> None:
    for key in TOP_LEVEL:
        if key not in ledger:
            report.error("(file)", "missing-section", f"Missing top-level key '{key}'.")
        elif not isinstance(ledger[key], dict):
            report.error(
                "(file)", "bad-section", f"Top-level key '{key}' must be an object."
            )

    project = strip_private(ledger.get("project", {}))
    if not project.get("aspect_ratio"):
        report.warn(
            "project", "missing-aspect-ratio", "No aspect ratio declared for the project."
        )


def check_unique_ids(ledger: dict, report: Report) -> None:
    owners: dict = {}
    for section in ("characters", "locations", "props", "vehicles", "axes", "eyelines", "shots"):
        for ident in strip_private(ledger.get(section, {})):
            if ident in owners:
                report.error(
                    ident,
                    "id-collision",
                    f"ID reused in both '{owners[ident]}' and '{section}'. IDs must be "
                    "unique across every namespace.",
                )
            else:
                owners[ident] = section


def check_locked(entity_id: str, entity: dict, report: Report) -> dict:
    locked = entity.get("locked")
    if locked is None:
        report.review(
            entity_id,
            "no-locked-properties",
            "No locked properties declared. Without them nothing about this entity is "
            "enforceable during the audit.",
        )
        return {}
    if not isinstance(locked, dict):
        report.error(
            entity_id,
            "bad-locked",
            "'locked' must be an object mapping property names to required values.",
        )
        return {}
    return locked


def check_characters(ledger: dict, report: Report) -> None:
    for cid, char in strip_private(ledger.get("characters", {})).items():
        if not isinstance(char, dict):
            report.error(cid, "bad-entity", "Character entry must be an object.")
            continue
        if not char.get("identity"):
            report.warn(
                cid,
                "missing-identity",
                "No canonical identity description. Identity drift is the most common "
                "storyboard failure and this is the only defence against it.",
            )
        wardrobe = strip_private(char.get("wardrobe", {}))
        if not wardrobe:
            report.warn(cid, "missing-wardrobe", "No wardrobe states declared.")
        locked = check_locked(cid, char, report)
        locked_wardrobe = locked.get("wardrobe")
        if locked_wardrobe and locked_wardrobe not in wardrobe:
            report.error(
                cid,
                "locked-wardrobe-undeclared",
                f"Locked wardrobe '{locked_wardrobe}' is not among the declared wardrobe "
                f"states {sorted(wardrobe)}.",
            )


def check_props(ledger: dict, report: Report) -> None:
    for pid, prop in strip_private(ledger.get("props", {})).items():
        if not isinstance(prop, dict):
            report.error(pid, "bad-entity", "Prop entry must be an object.")
            continue
        states = prop.get("states")
        if not states:
            report.warn(
                pid,
                "missing-states",
                "No declared states. A prop with no state list cannot be checked for "
                "state continuity.",
            )
        elif not isinstance(states, list):
            report.error(pid, "bad-states", "'states' must be a list.")
        hand = prop.get("default_hand")
        if hand not in HANDS:
            report.error(
                pid,
                "bad-hand",
                f"default_hand {hand!r} must be one of left, right, both, or null.",
            )
        check_locked(pid, prop, report)


def check_axes(ledger: dict, report: Report) -> None:
    # A conversation axis is defined by two people, but a travel axis is defined by a
    # subject and the path it travels — so locations are valid defining elements too.
    known = set(strip_private(ledger.get("characters", {})))
    known |= set(strip_private(ledger.get("props", {})))
    known |= set(strip_private(ledger.get("vehicles", {})))
    known |= set(strip_private(ledger.get("locations", {})))
    shots = strip_private(ledger.get("shots", {}))

    for aid, axis in strip_private(ledger.get("axes", {})).items():
        if not isinstance(axis, dict):
            report.error(aid, "bad-entity", "Axis entry must be an object.")
            continue
        defined_by = axis.get("defined_by") or []
        if len(defined_by) < 2:
            report.error(
                aid,
                "axis-underdefined",
                "An axis must be defined by two named elements; asserting it is not enough.",
            )
        for ref in defined_by:
            if ref not in known:
                report.error(
                    aid, "unknown-reference", f"defined_by references unknown ID {ref!r}."
                )
        if axis.get("approved_side") not in {"A", "B"}:
            report.error(
                aid,
                "bad-approved-side",
                f"approved_side {axis.get('approved_side')!r} must be 'A' or 'B'.",
            )
        if not axis.get("side_description"):
            report.warn(
                aid,
                "missing-side-description",
                "No description of the approved side in terms of the real space, so the "
                "camera zone cannot be checked by a human.",
            )
        for pos in strip_private(axis.get("screen_assignments", {})).values():
            if pos not in SCREEN_POSITIONS:
                report.warn(
                    aid, "unknown-screen-position", f"Unknown screen position {pos!r}."
                )
        for crossing in axis.get("crossings", []) or []:
            shot = crossing.get("shot")
            method = crossing.get("method")
            reestablished = crossing.get("re_established_at")
            if shot not in shots:
                report.error(
                    aid, "unknown-reference", f"Crossing references unknown shot {shot!r}."
                )
            if method not in CROSSING_METHODS:
                report.error(
                    aid,
                    "bad-crossing-method",
                    f"Crossing method {method!r} is not one of: "
                    + ", ".join(sorted(CROSSING_METHODS))
                    + ". An axis crossing without a legitimate method is an error, not a "
                    "choice.",
                )
            if not reestablished:
                report.warn(
                    aid,
                    "crossing-not-reestablished",
                    f"Crossing at {shot} does not name a re-establishing shot.",
                )
            elif reestablished not in shots:
                report.error(
                    aid,
                    "unknown-reference",
                    f"re_established_at references unknown shot {reestablished!r}.",
                )


def check_eyelines(ledger: dict, report: Report) -> None:
    characters = set(strip_private(ledger.get("characters", {})))
    props = set(strip_private(ledger.get("props", {})))
    vehicles = set(strip_private(ledger.get("vehicles", {})))
    targets = characters | props | vehicles | {"camera", "off_frame"}

    for eid, eye in strip_private(ledger.get("eyelines", {})).items():
        if not isinstance(eye, dict):
            report.error(eid, "bad-entity", "Eyeline entry must be an object.")
            continue
        looker = eye.get("looker")
        target = eye.get("target")
        direction = eye.get("direction")
        vertical = eye.get("vertical")

        if looker not in characters:
            report.error(eid, "unknown-reference", f"Unknown looker {looker!r}.")
        if target not in targets:
            report.error(eid, "unknown-reference", f"Unknown target {target!r}.")
        if direction not in FACINGS:
            report.error(eid, "bad-direction", f"Unknown eyeline direction {direction!r}.")
        if vertical not in VERTICALS:
            report.error(eid, "bad-vertical", f"Unknown eyeline vertical {vertical!r}.")

        reverse = eye.get("expected_reverse")
        if not reverse:
            # An explicit null on a look at an object is correct — a slab does not look
            # back. Only a look at another character owes the ledger a reverse.
            if "expected_reverse" in eye and target not in characters:
                pass
            else:
                report.warn(
                    eid,
                    "missing-expected-reverse",
                    "No expected reverse recorded. A look at another character needs one, "
                    "or the reverse shot cannot be checked; if this look is at an object, "
                    'set "expected_reverse": null explicitly.',
                )
            continue
        if reverse.get("looker") != target:
            report.error(
                eid,
                "reverse-looker-mismatch",
                f"Expected reverse looker should be {target!r}, found "
                f"{reverse.get('looker')!r}.",
            )
        if reverse.get("target") != looker:
            report.error(
                eid,
                "reverse-target-mismatch",
                f"Expected reverse target should be {looker!r}, found "
                f"{reverse.get('target')!r}.",
            )
        if direction in DIRECTION_INVERSE:
            want = DIRECTION_INVERSE[direction]
            if reverse.get("direction") != want:
                report.error(
                    eid,
                    "reverse-direction-not-inverted",
                    f"{looker} looks {direction}, so the reverse must be {want}; found "
                    f"{reverse.get('direction')!r}. A non-inverted reverse reads as both "
                    "characters looking the same way.",
                )
        if vertical in VERTICAL_INVERSE:
            want = VERTICAL_INVERSE[vertical]
            if reverse.get("vertical") != want:
                report.error(
                    eid,
                    "reverse-vertical-not-inverted",
                    f"{looker} looks {vertical}, so the reverse must be {want}; found "
                    f"{reverse.get('vertical')!r}.",
                )


def check_shots(ledger: dict, report: Report) -> dict:
    characters = strip_private(ledger.get("characters", {}))
    locations = strip_private(ledger.get("locations", {}))
    props = strip_private(ledger.get("props", {}))
    vehicles = strip_private(ledger.get("vehicles", {}))
    axes = strip_private(ledger.get("axes", {}))
    eyelines = strip_private(ledger.get("eyelines", {}))
    shots = strip_private(ledger.get("shots", {}))

    crossing_shots: dict = {}
    for aid, axis in axes.items():
        for crossing in (axis.get("crossings") or []):
            crossing_shots.setdefault(crossing.get("shot"), []).append(aid)

    travel_by_scene: dict = {}
    stats = {"shots": len(shots), "scenes": set()}

    for sid, shot in shots.items():
        if not isinstance(shot, dict):
            report.error(sid, "bad-entity", "Shot entry must be an object.")
            continue
        scene = shot.get("scene")
        if scene:
            stats["scenes"].add(scene)

        location = shot.get("location")
        if location and location not in locations:
            report.error(sid, "unknown-reference", f"Unknown location {location!r}.")
        elif not location:
            report.warn(sid, "missing-location", "No location recorded.")

        axis_id = shot.get("axis")
        if axis_id and axis_id not in axes:
            report.error(sid, "unknown-reference", f"Unknown axis {axis_id!r}.")

        camera_side = shot.get("camera_side")
        if camera_side is not None and camera_side not in CAMERA_SIDES:
            report.error(
                sid,
                "bad-camera-side",
                f"camera_side {camera_side!r} must be 'A', 'B', or 'on_axis'.",
            )
        elif axis_id in axes and camera_side in {"A", "B"}:
            approved = axes[axis_id].get("approved_side")
            if approved in {"A", "B"} and camera_side != approved:
                if sid in crossing_shots and axis_id in crossing_shots[sid]:
                    report.review(
                        sid,
                        "declared-axis-crossing",
                        f"Camera is on the {camera_side}-side of {axis_id} (approved: "
                        f"{approved}). A crossing is declared — confirm the method reads "
                        "on screen.",
                    )
                else:
                    report.error(
                        sid,
                        "axis-violation",
                        f"Camera is on the {camera_side}-side of {axis_id} but the approved "
                        f"side is {approved}, and no crossing is declared for this shot. "
                        "Move the camera or declare the crossing with a legitimate method.",
                    )

        priority = shot.get("priority")
        if priority is not None and priority not in VALID_PRIORITIES:
            report.error(
                sid,
                "invalid-priority",
                f"Priority {priority!r} is not one of: " + ", ".join(sorted(VALID_PRIORITIES)),
            )

        for cid in shot.get("characters", []) or []:
            if cid not in characters:
                report.error(sid, "unknown-reference", f"Unknown character {cid!r}.")

        for cid, pos in strip_private(shot.get("screen_positions", {})).items():
            if cid not in characters and cid not in vehicles and cid not in props:
                report.error(sid, "unknown-reference", f"Unknown subject {cid!r}.")
            if pos not in SCREEN_POSITIONS:
                report.warn(
                    sid,
                    "unknown-screen-position",
                    f"Unknown screen position {pos!r} for {cid}.",
                )

        for cid, facing in strip_private(shot.get("facing", {})).items():
            if facing not in FACINGS:
                report.warn(sid, "unknown-facing", f"Unknown facing {facing!r} for {cid}.")

        for cid, state in strip_private(shot.get("wardrobe", {})).items():
            char = characters.get(cid)
            if char is None:
                report.error(sid, "unknown-reference", f"Unknown character {cid!r}.")
                continue
            declared = strip_private(char.get("wardrobe", {}))
            if state not in declared:
                report.error(
                    sid,
                    "unknown-wardrobe-state",
                    f"{cid} wardrobe {state!r} is not declared on the character "
                    f"(known: {sorted(declared) or 'none'}).",
                )
            locked_wardrobe = (char.get("locked") or {}).get("wardrobe")
            if locked_wardrobe and state != locked_wardrobe:
                report.error(
                    sid,
                    "locked-property-contradiction",
                    f"{cid} wardrobe is locked to {locked_wardrobe!r} but this shot uses "
                    f"{state!r}.",
                )

        for eid in shot.get("eyelines", []) or []:
            if eid not in eyelines:
                report.error(sid, "unknown-reference", f"Unknown eyeline {eid!r}.")

        for pid, state in strip_private(shot.get("props", {})).items():
            prop = props.get(pid)
            if prop is None:
                report.error(sid, "unknown-reference", f"Unknown prop {pid!r}.")
                continue
            if not isinstance(state, dict):
                report.error(sid, "bad-prop-state", f"Prop {pid} state must be an object.")
                continue
            declared_states = prop.get("states") or []
            if declared_states and state.get("state") not in declared_states:
                report.error(
                    sid,
                    "unknown-prop-state",
                    f"{pid} state {state.get('state')!r} is not declared on the prop "
                    f"(known: {declared_states}).",
                )
            if state.get("hand") not in HANDS:
                report.error(
                    sid,
                    "bad-hand",
                    f"{pid} hand {state.get('hand')!r} must be left, right, both, or null.",
                )

        for vid, vstate in strip_private(shot.get("vehicles", {})).items():
            vehicle = vehicles.get(vid)
            if vehicle is None:
                report.error(sid, "unknown-reference", f"Unknown vehicle {vid!r}.")
                continue
            if not isinstance(vstate, dict):
                report.error(sid, "bad-vehicle-state", f"Vehicle {vid} state must be an object.")
                continue
            travel = vstate.get("travel_direction")
            if travel is not None and travel not in TRAVEL_DIRECTIONS:
                report.error(
                    sid,
                    "bad-travel-direction",
                    f"{vid} travel_direction {travel!r} is not one of: "
                    + ", ".join(sorted(TRAVEL_DIRECTIONS)),
                )
            elif travel in {"left_to_right", "right_to_left"} and scene:
                key = (scene, vid)
                previous = travel_by_scene.get(key)
                if previous is None:
                    travel_by_scene[key] = (travel, sid)
                elif previous[0] != travel and not vstate.get("reversal_declared"):
                    report.error(
                        sid,
                        "screen-direction-reversal",
                        f"{vid} travels {previous[0]} in {previous[1]} and {travel} here "
                        "within the same scene, with no declared reversal. The audience "
                        "reads this as the vehicle turning around.",
                    )
            if not vstate.get("orientation"):
                report.warn(
                    sid,
                    "missing-vehicle-orientation",
                    f"{vid} has no orientation recorded; vehicles amplify every "
                    "screen-direction error.",
                )

        if location in locations:
            locked_light = (locations[location].get("locked") or {}).get(
                "key_light_direction"
            )
            light = shot.get("light_direction")
            if locked_light and light and light != locked_light:
                report.error(
                    sid,
                    "locked-property-contradiction",
                    f"{location} key light is locked to {locked_light!r} but this shot uses "
                    f"{light!r}. Key direction that jumps sides breaks a cut as badly as a "
                    "reversed eyeline.",
                )
            elif locked_light and not light:
                report.warn(
                    sid,
                    "missing-light-direction",
                    "No light_direction recorded, so key continuity cannot be checked.",
                )

    stats["scenes"] = len(stats["scenes"])
    return stats


def report_text(report: Report, stats: dict, stream) -> None:
    if report.findings:
        order = {ERROR: 0, WARNING: 1, REVIEW: 2}
        for f in sorted(report.findings, key=lambda x: (order[x.severity], x.scope)):
            print(f"{f.severity.upper():<7} {f.scope:<18} [{f.rule_id}]", file=stream)
            print(f"        {f.message}", file=stream)
    counts = report.counts()
    print("", file=stream)
    print(
        f"{stats.get('shots', 0)} shot(s) across {stats.get('scenes', 0)} scene(s)",
        file=stream,
    )
    print(
        f"{counts[ERROR]} error, {counts[WARNING]} warning, {counts[REVIEW]} review",
        file=stream,
    )
    if not report.findings:
        print("ledger is consistent.", file=stream)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="check_continuity_ledger.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("path", help="continuity ledger JSON file")
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)

    path = Path(args.path)
    if not path.is_file():
        print(f"error: no such file: {path}", file=sys.stderr)
        return 2

    report = Report()
    ledger = load_ledger(path, report)
    if not isinstance(ledger, dict):
        print("error: ledger root must be a JSON object", file=sys.stderr)
        return 2

    check_structure(ledger, report)
    check_unique_ids(ledger, report)
    check_characters(ledger, report)
    check_props(ledger, report)
    check_axes(ledger, report)
    check_eyelines(ledger, report)
    stats = check_shots(ledger, report)

    if args.format == "json":
        json.dump(
            {
                "stats": stats,
                "counts": report.counts(),
                "findings": [vars(f) for f in report.findings],
            },
            sys.stdout,
            indent=2,
        )
        sys.stdout.write("\n")
    else:
        report_text(report, stats, sys.stdout)

    counts = report.counts()
    if counts[ERROR] or (args.strict and counts[WARNING]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
