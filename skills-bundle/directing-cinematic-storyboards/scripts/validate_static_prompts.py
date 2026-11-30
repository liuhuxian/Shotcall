#!/usr/bin/env python3
"""Validate storyboard static image prompts.

A storyboard prompt must describe exactly one frozen instant. This script finds the
mechanical violations of that rule: camera movement, durations, frame rates, audio,
transitions, sequential connectors, and multi-action sentences.

It reads fenced code blocks tagged ``prompt``:

    ```prompt
    Create a single static cinematic storyboard frame in 16:9 ...
    ```

Blocks tagged anything else (``text``, ``json``, ...) are ignored, so counter-examples
and illustrative fragments can live safely in the same document.

Semantic detection is genuinely imperfect. Findings are graded so that judgement calls
stay with a human:

    error    a definite violation; fix before delivery
    warning  very likely wrong; fix or state the defence
    review   needs a human decision; the script cannot tell

Exit status is 1 when errors are present (or when warnings are present under --strict),
2 when the input cannot be read.

Usage:
    validate_static_prompts.py PATH [PATH ...]
    validate_static_prompts.py panels.md --strict
    validate_static_prompts.py project/ --format json
    validate_static_prompts.py --list-rules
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

SEVERITY_ORDER = {ERROR: 0, WARNING: 1, REVIEW: 2}

# A block shorter than this many words is treated as a skeleton or excerpt: pattern rules
# still run, but the "is anything missing" structural checks are suppressed, because an
# excerpt is missing things by definition.
SKELETON_WORD_COUNT = 25


@dataclass(frozen=True)
class Rule:
    rule_id: str
    severity: str
    pattern: re.Pattern
    message: str


@dataclass
class Finding:
    path: str
    line: int
    severity: str
    rule_id: str
    matched: str
    message: str


@dataclass
class Block:
    path: str
    start_line: int  # line number of the fence opener
    lines: list = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    def line_of(self, offset: int) -> int:
        """Absolute file line for a character offset inside the block text."""
        return self.start_line + 1 + self.text.count("\n", 0, offset)


def _r(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


# --------------------------------------------------------------------------------------
# Pattern rules
# --------------------------------------------------------------------------------------

PATTERN_RULES: list = [
    # ---- camera movement ---------------------------------------------------------
    Rule(
        "camera-movement",
        ERROR,
        _r(
            r"\bcamera\b[^.\n]{0,45}?\b("
            r"mov(?:e|es|ing)|pan(?:s|ning)?|tilt(?:s|ing)?|track(?:s|ing)?|"
            r"push(?:es|ing)?|pull(?:s|ing)?|orbit(?:s|ing)?|cranes?|craning|"
            r"follow(?:s|ing)?|glid(?:e|es|ing)|drift(?:s|ing)?|circl(?:e|es|ing)|"
            r"sweep(?:s|ing)?|ris(?:e|es|ing)|descend(?:s|ing)?|hold(?:s|ing)?|"
            r"linger(?:s|ing)?|shak(?:e|es|ing)|travel(?:s|l?ing)?|swing(?:s|ing)?|"
            r"clos(?:es|ing) in|back(?:s|ing) (?:away|off))\b"
        ),
        "The camera in a still frame has a position, never a behaviour. Describe where it "
        "is, not what it does.",
    ),
    Rule(
        "camera-movement",
        ERROR,
        _r(
            r"\b(push(?:es|ing)? in|pull(?:s|ing)? (?:back|out|away)|"
            r"zoom(?:s|ing)? (?:in|out)|dollies|dollying|dolly (?:in|out|forward|back)|"
            r"tracking (?:shot|move)|whip pan|crash zoom|slow (?:push|pull|zoom)|"
            r"steadicam move|arc(?:s|ing)? around|orbit(?:s|ing)? (?:around|the))\b"
        ),
        "Camera movement over time cannot exist in a single frame. Split the shot into "
        "separate panels instead.",
    ),
    Rule(
        "camera-movement",
        WARNING,
        _r(r"\b(handheld|shaky cam|gimbal move|drone (?:shot|move|flight))\b"),
        "Reads as an operating style over time. Keep the camera's position, drop the "
        "operating behaviour.",
    ),
    # ---- duration and frame rate --------------------------------------------------
    Rule(
        "duration",
        ERROR,
        _r(r"\b\d+(?:\.\d+)?\s*(?:seconds?|secs?|minutes?|mins?)\b"),
        "A still frame has no duration.",
    ),
    Rule(
        "duration",
        ERROR,
        _r(
            r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|several)\s+"
            r"(?:seconds?|minutes?)\b"
        ),
        "A still frame has no duration.",
    ),
    Rule(
        "duration",
        ERROR,
        _r(r"\b(?:over|for|lasting|during|within|across|throughout)\s+the\s+(?:shot|take)\b"),
        "Describes a span of time; a still frame is one instant.",
    ),
    Rule(
        "frame-rate",
        ERROR,
        _r(r"\b\d+\s*fps\b|\bframes? per second\b|\b(?:24|25|30|48|50|60|120)p\b"),
        "Frame rate is a motion property.",
    ),
    # ---- audio --------------------------------------------------------------------
    Rule(
        "audio",
        ERROR,
        _r(
            r"\b(music|soundtrack|score cue|sfx|sound effects?|sound design|"
            r"ambient sound|ambience|ambiance|audio|voice-?over|narration|dialogue|"
            r"synchroni[sz]ed audio|the sound of|foley)\b"
        ),
        "A still image has no audio. Audio belongs in the shot list.",
    ),
    Rule(
        "audio",
        WARNING,
        _r(r"\b(says?|speaking|speaks|shouts?|whispers?|screams?|sings?|talking)\b"),
        "Implies delivery over time. If the mouth position matters, describe the mouth.",
    ),
    # ---- transitions --------------------------------------------------------------
    Rule(
        "transition",
        ERROR,
        _r(
            r"\b(cuts? to|match cut|smash cut|jump cut|dissolv(?:e|es|ing)|"
            r"cross-?fade|fades? (?:in|out|to)|fade-?in|fade-?out|wipes? to|"
            r"transitions? (?:in)?to|graphic match|sound bridge|j-cut|l-cut|"
            r"invisible cut)\b"
        ),
        "Transitions describe a relationship between two frames. This prompt makes one.",
    ),
    # ---- sequential and temporal connectors ---------------------------------------
    Rule(
        "temporal-connector",
        ERROR,
        _r(r"(?<![\w-])(?:and\s+)?then\b"),
        "'then' introduces a second instant.",
    ),
    Rule(
        "temporal-connector",
        ERROR,
        _r(
            r"\b(begins? to|starts? to|continues? to|proceeds? to|goes? on to|"
            r"about to begin|before turning|after which|moments? later|"
            r"a moment later|subsequently|eventually|thereafter)\b"
        ),
        "Describes a change unfolding rather than a state.",
    ),
    Rule(
        "temporal-adverb",
        ERROR,
        _r(r"\b(slowly|gradually|progressively|increasingly|steadily|swiftly|rapidly)\b"),
        "Adverbs of rate describe motion. A still frame has no rate.",
    ),
    Rule(
        "temporal-connector",
        ERROR,
        _r(
            r"\bas the (?:shot|scene|sequence|camera|action|moment)\b|"
            r"\bthe (?:shot|scene|sequence) (?:begins|ends|opens|closes|starts|progresses)\b"
        ),
        "Refers to the shot as something that unfolds.",
    ),
    Rule(
        "temporal-framing",
        ERROR,
        _r(r"\b(?:begins?|opens?|ends?|closes?|starts?|finishes) on\b"),
        "'opens on' / 'ends on' frames the image as the boundary of something that runs. A "
        "still frame has no opening or ending.",
    ),
    Rule(
        "motion-effect",
        ERROR,
        _r(
            r"\b(slow[- ]?motion|time[- ]?lapse|motion blur|speed ramp|bullet time|"
            r"freeze[- ]frame)\b"
        ),
        "A time-based effect cannot be rendered in a single frame.",
    ),
    Rule(
        "animation-instruction",
        ERROR,
        _r(
            r"\b(first frame|last frame|start frame|end frame|starting frame|"
            r"ending frame|keyframe|animat(?:e|es|ed|ing|ion)|seamless loop|"
            r"loops? (?:back|continuously|seamlessly))\b"
        ),
        "Animation instruction. Storyboard prompts do not produce motion.",
    ),
    Rule(
        "animation-instruction",
        WARNING,
        _r(r"\bloop(?:s|ing|ed)?\b"),
        "Check whether this means an animation loop or a physical loop of material.",
    ),
    Rule(
        "reveal",
        ERROR,
        _r(r"\breveals? gradually\b|\bslowly reveals?\b|\bis revealed\b"),
        "A reveal is a change over time. Describe the revealed state.",
    ),
    # ---- movement verbs -----------------------------------------------------------
    Rule(
        "motion-verb",
        WARNING,
        _r(
            r"\b(walk(?:s|ing)|run(?:s|ning)|driv(?:es|ing)|mov(?:es|ing)|"
            # "leaves/leaving" is deliberately absent: "leaving the right side in shadow"
            # and "leaving room above the head" are standard composition language.
            # "enters/exits frame" is the standard spatial idiom for where a limb crosses
            # the frame edge in a still, so it is excluded by lookahead; "enters the room"
            # still matches.
            r"approach(?:es|ing)|enter(?:s|ing)(?!\s+(?:the\s+)?frame\b)|"
            r"exit(?:s|ing)(?!\s+(?:the\s+)?frame\b)|"
            r"reach(?:es|ing) (?:for|toward|out)|step(?:s|ping) (?:forward|back|into|out)|"
            r"pick(?:s|ing) up|put(?:s|ting) down|sit(?:s|ting) down|stand(?:s|ing) up|"
            r"hand(?:s|ing) (?:him|her|them|it|over)|toss(?:es|ing)|throw(?:s|ing)|"
            r"jump(?:s|ing)|rush(?:es|ing)|hurr(?:ies|ying))\b"
        ),
        "A verb of travel implies time passing. Convert it to a held position with "
        "visible evidence of the change (weight on one foot, a hand suspended).",
    ),
    # ---- multiple prompts / grids -------------------------------------------------
    Rule(
        "grid",
        WARNING,
        _r(
            r"\b(contact sheet|storyboard sheet|\d\s*[x×]\s*\d\s*(?:grid|panel)|"
            r"grid of (?:panels|frames|images)|multiple panels|panels arranged|"
            r"split into panels|comic strip layout)\b"
        ),
        "Grids are produced only when the user explicitly asks for one. Default is one "
        "image per panel.",
    ),
    # ---- filler and unearned praise -----------------------------------------------
    Rule(
        "quality-filler",
        WARNING,
        _r(
            r"\b(8k|4k|masterpiece|award[- ]winning|trending on|ultra[- ]detailed|"
            r"best quality|highly detailed|hyper[- ]?realistic|insanely detailed|"
            r"professional lighting|photorealistic masterpiece)\b"
        ),
        "Encodes no visual decision. Replace with the decision it was standing in for, or "
        "delete it.",
    ),
    Rule(
        "unearned-praise",
        REVIEW,
        _r(
            r"\bcinematic\b(?!\s+storyboard)|\b(epic|stunning|breathtaking|gorgeous|"
            r"majestic|hollywood|dramatic lighting|moody)\b"
        ),
        "Allowed only when a concrete visible decision sits beside it. Confirm it does.",
    ),
    # ---- script leakage -----------------------------------------------------------
    Rule(
        "script-leakage",
        WARNING,
        _r(r"^\s*(INT\.|EXT\.|FADE IN:|CUT TO:|V\.O\.|O\.S\.)", ),
        "Screenplay formatting has leaked into the prompt.",
    ),
]

# Verbs counted for the multi-action heuristic. Present-tense finite forms only, because
# participles ("turned", "seated", "suspended") describe states and are exactly what a
# good prompt uses.
MULTI_ACTION_VERBS = _r(
    r"\b(walks|runs|stops|turns|smiles|enters|exits|reaches|lifts|raises|lowers|"
    r"opens|closes|sits|stands|steps|nods|drives|moves|grabs|takes|puts|places|"
    r"pushes|pulls|drops|throws|waves|points|leans|rises|falls|approaches|arrives|"
    r"departs|crosses|kneels|bends|glances|looks away|reacts|smirks|frowns|laughs)\b"
)

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")

# --------------------------------------------------------------------------------------
# Structural checks
# --------------------------------------------------------------------------------------

STATIC_DECLARATION = _r(
    r"\b(static|frozen|still frame|single frame|one frozen|storyboard frame|"
    r"not a sequence)\b"
)
FRAMING_VOCAB = _r(
    r"\b(extreme close-?up|close-?up|medium close-?up|medium shot|medium wide|"
    r"medium long|full shot|long shot|wide shot|extreme wide|establishing|"
    r"over[- ]the[- ]shoulder|two-?shot|insert|point of view|ecu|cu|mcu|ms|mws|mls|"
    r"fs|ls|ws|ews|ots|pov|framed|framing|frame fills)\b"
)
SUBJECT_VOCAB = _r(
    r"\b(man|woman|men|women|person|people|figure|character|child|boy|girl|"
    r"worker|driver|hand|hands|face|vehicle|car|truck|product|bottle|device|"
    r"building|room|interior|exterior|landscape|object|animal|dog|horse|machine|"
    r"engineer|technician|nurse|doctor|teacher|student|crowd)\b"
)
POSE_VOCAB = _r(
    r"\b(stands?|standing|seated|sits?|sitting|kneel\w*|crouch\w*|lean\w*|pose|"
    r"posture|gaze|gazing|expression|holds?|holding|rest\w*|positioned|oriented|"
    r"turned|tilted|lowered|raised|suspended|clasped|spread|closed|open|motionless|"
    r"still|angled|facing|squared|dropped|crossed|extended|gripping|cradl\w*)\b"
)
ASPECT_RATIO = _r(r"\b\d{1,2}\s*:\s*\d{1,2}\b|\baspect ratio\b")
REFERENCE_MENTION = _r(r"\breference\s*\d|\breferences?\b")
REFERENCE_ROLE_BOUND = _r(r"\bonly for\b|\bsupplies only\b|\bonly the\b|\bonly supplies\b")
OPERATION_OPENER = _r(
    r"^\s*(create|generate|recreate|edit|recompose|render|produce|use the supplied)\b"
)
MULTIPLE_PROMPTS = _r(r"create a single static", )


def structural_findings(block: Block) -> list:
    text = block.text
    out = []

    def add(severity, rule_id, message, line=None):
        out.append(
            Finding(
                path=block.path,
                line=line if line is not None else block.start_line + 1,
                severity=severity,
                rule_id=rule_id,
                matched="(whole block)",
                message=message,
            )
        )

    if not STATIC_DECLARATION.search(text):
        add(
            WARNING,
            "missing-static-declaration",
            "No statement that this is a single static frame. Add the closing declaration.",
        )
    if not FRAMING_VOCAB.search(text):
        add(
            WARNING,
            "missing-framing",
            "No shot size or framing information. The model needs to know how much of the "
            "world to show.",
        )
    if not SUBJECT_VOCAB.search(text):
        add(
            WARNING,
            "missing-subject",
            "No recognisable visual subject. State what is actually in frame.",
        )
    if not POSE_VOCAB.search(text):
        add(
            WARNING,
            "missing-pose-or-state",
            "No frozen pose or object state. Without one the model invents a different "
            "pose on every generation.",
        )
    if not ASPECT_RATIO.search(text):
        add(
            REVIEW,
            "missing-aspect-ratio",
            "No aspect ratio stated. Confirm it is set elsewhere in the request.",
        )
    if not OPERATION_OPENER.search(text):
        add(
            REVIEW,
            "missing-operation",
            "Does not open with a generation or editing operation (Create, Generate, "
            "Recreate, Edit, Recompose).",
        )
    if REFERENCE_MENTION.search(text) and not REFERENCE_ROLE_BOUND.search(text):
        add(
            WARNING,
            "unbounded-reference-role",
            "References are mentioned without an exclusive role ('use Reference 1 only "
            "for ...'), so the model will inherit everything in them.",
        )
    if len(MULTIPLE_PROMPTS.findall(text)) > 1:
        add(
            ERROR,
            "multiple-prompts-in-block",
            "More than one prompt in a single block. Use one block per panel.",
        )
    return out


def multi_action_findings(block: Block) -> list:
    out = []
    offset = 0
    for sentence in SENTENCE_SPLIT.split(block.text):
        if not sentence.strip():
            offset += len(sentence) + 1
            continue
        verbs = MULTI_ACTION_VERBS.findall(sentence)
        if len(verbs) >= 3:
            out.append(
                Finding(
                    path=block.path,
                    line=block.line_of(offset),
                    severity=ERROR,
                    rule_id="multi-action",
                    matched=", ".join(verbs[:6]),
                    message=(
                        "Three or more actions in one sentence describe a sequence, not an "
                        "instant. Pick the decisive moment, or split into separate panels."
                    ),
                )
            )
        elif len(verbs) == 2:
            out.append(
                Finding(
                    path=block.path,
                    line=block.line_of(offset),
                    severity=REVIEW,
                    rule_id="multi-action",
                    matched=", ".join(verbs),
                    message=(
                        "Two action verbs in one sentence. Confirm both can be true in the "
                        "same instant."
                    ),
                )
            )
        offset += len(sentence) + 1
    return out


def skeleton_finding(block: Block) -> Finding:
    return Finding(
        path=block.path,
        line=block.start_line + 1,
        severity=REVIEW,
        rule_id="skeleton-block",
        matched="(whole block)",
        message=(
            f"Fewer than {SKELETON_WORD_COUNT} words — treated as a skeleton or excerpt, so "
            "completeness checks were skipped. Pattern checks still ran."
        ),
    )


# --------------------------------------------------------------------------------------
# Extraction
# --------------------------------------------------------------------------------------

FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([A-Za-z0-9_-]*)\s*$")


def extract_prompt_blocks(path: Path, whole_file: bool) -> list:
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")

    lines = raw.splitlines()
    if whole_file:
        return [Block(path=str(path), start_line=0, lines=lines)]

    blocks = []
    open_fence = None  # (marker, tag, start_line)
    current: list = []
    for idx, line in enumerate(lines, start=1):
        m = FENCE.match(line)
        if open_fence is None:
            if m:
                open_fence = (m.group(2), (m.group(3) or "").lower(), idx)
                current = []
            continue
        marker, tag, start = open_fence
        # A closing fence uses the same character and is at least as long.
        if m and m.group(2)[0] == marker[0] and len(m.group(2)) >= len(marker) and not m.group(3):
            if tag == "prompt":
                blocks.append(Block(path=str(path), start_line=start, lines=current))
            open_fence = None
            current = []
            continue
        current.append(line)

    if open_fence is not None and open_fence[1] == "prompt":
        blocks.append(Block(path=str(path), start_line=open_fence[2], lines=current))
    return blocks


def collect_paths(inputs: list) -> list:
    paths: list = []
    for raw in inputs:
        p = Path(raw)
        if p.is_dir():
            paths.extend(sorted(q for q in p.rglob("*.md") if q.is_file()))
        elif p.is_file():
            paths.append(p)
        else:
            raise SystemExit(f"error: no such file or directory: {p}")
    if not paths:
        raise SystemExit("error: no markdown files found in the given paths")
    return paths


def check_block(block: Block) -> list:
    findings: list = []
    text = block.text

    for rule in PATTERN_RULES:
        for m in rule.pattern.finditer(text):
            findings.append(
                Finding(
                    path=block.path,
                    line=block.line_of(m.start()),
                    severity=rule.severity,
                    rule_id=rule.rule_id,
                    matched=m.group(0).strip(),
                    message=rule.message,
                )
            )

    findings.extend(multi_action_findings(block))

    if len(text.split()) < SKELETON_WORD_COUNT:
        findings.append(skeleton_finding(block))
    else:
        findings.extend(structural_findings(block))

    return findings


# --------------------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------------------


def report_text(findings: list, block_count: int, file_count: int, stream) -> None:
    if findings:
        by_file: dict = {}
        for f in findings:
            by_file.setdefault(f.path, []).append(f)
        for path in sorted(by_file):
            print(f"\n{path}", file=stream)
            for f in sorted(
                by_file[path], key=lambda x: (x.line, SEVERITY_ORDER[x.severity])
            ):
                print(
                    f"  line {f.line:>4}  {f.severity.upper():<7} [{f.rule_id}] "
                    f'"{f.matched}"',
                    file=stream,
                )
                print(f"                     {f.message}", file=stream)

    counts = {ERROR: 0, WARNING: 0, REVIEW: 0}
    for f in findings:
        counts[f.severity] += 1
    print(
        f"\n{block_count} prompt block(s) in {file_count} file(s): "
        f"{counts[ERROR]} error, {counts[WARNING]} warning, {counts[REVIEW]} review",
        file=stream,
    )
    if block_count == 0:
        print(
            "note: no ```prompt blocks found. Prompt text must live in a fenced block "
            "tagged 'prompt'; use --whole-file to scan a file that holds nothing else.",
            file=stream,
        )
    if counts[REVIEW]:
        print(
            "note: 'review' findings are judgement calls this script cannot make. "
            "Resolve them deliberately.",
            file=stream,
        )


def report_json(findings: list, block_count: int, file_count: int, stream) -> None:
    counts = {ERROR: 0, WARNING: 0, REVIEW: 0}
    for f in findings:
        counts[f.severity] += 1
    json.dump(
        {
            "files": file_count,
            "prompt_blocks": block_count,
            "counts": counts,
            "findings": [vars(f) for f in findings],
        },
        stream,
        indent=2,
    )
    stream.write("\n")


def list_rules(stream) -> None:
    print("Pattern rules:", file=stream)
    seen = []
    for rule in PATTERN_RULES:
        key = (rule.rule_id, rule.severity)
        if key in seen:
            continue
        seen.append(key)
        print(f"  {rule.severity.upper():<7} {rule.rule_id}", file=stream)
    print("\nStructural checks:", file=stream)
    for rid, sev in [
        ("missing-static-declaration", WARNING),
        ("missing-framing", WARNING),
        ("missing-subject", WARNING),
        ("missing-pose-or-state", WARNING),
        ("missing-aspect-ratio", REVIEW),
        ("missing-operation", REVIEW),
        ("unbounded-reference-role", WARNING),
        ("multiple-prompts-in-block", ERROR),
        ("multi-action", "error / review"),
        ("skeleton-block", REVIEW),
    ]:
        print(f"  {str(sev).upper():<7} {rid}", file=stream)
    print(
        "\nDetection is deliberately imperfect: a prompt can pass every pattern and still "
        "read as a video prompt. Apply the four questions in "
        "references/static-storyboard-protocol.md.",
        file=stream,
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="validate_static_prompts.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "paths", nargs="*", help="markdown files or directories to scan recursively"
    )
    parser.add_argument(
        "--strict", action="store_true", help="exit non-zero on warnings as well as errors"
    )
    parser.add_argument(
        "--whole-file",
        action="store_true",
        help="treat each file's entire contents as one prompt (for bare prompt files)",
    )
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument(
        "--list-rules", action="store_true", help="print the rules and exit"
    )
    args = parser.parse_args(argv)

    if args.list_rules:
        list_rules(sys.stdout)
        return 0
    if not args.paths:
        parser.error("at least one path is required (or use --list-rules)")

    paths = collect_paths(args.paths)
    findings: list = []
    block_count = 0
    for path in paths:
        for block in extract_prompt_blocks(path, args.whole_file):
            block_count += 1
            findings.extend(check_block(block))

    if args.format == "json":
        report_json(findings, block_count, len(paths), sys.stdout)
    else:
        report_text(findings, block_count, len(paths), sys.stdout)

    has_error = any(f.severity == ERROR for f in findings)
    has_warning = any(f.severity == WARNING for f in findings)
    if has_error or (args.strict and has_warning):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
