"""Validate an H3 prompt against a local unit manifest; never submits generation."""
import argparse
import json
import math
import re
from pathlib import Path

BASE = ["integrated_multimodal_description", "overall_soundscape", "non_diegetic_music"]
REF = ["subject_definitions", "summary", "retention_analysis", "detailed_description",
       "overall_soundscape", "non_diegetic_music"]
LABEL = re.compile(r"<((?:Subject|Picture|Video|Audio) [1-9]\d*)>")
DIALOGUE = re.compile(r"<d>\[([^\]\n]+)\]([\s\S]*?)</d>")
MODES = {"T2VA", "I2VA", "FL2VA", "L2VA", "Ref2VA"}

def validate(unit, prompt, base_dir=Path(".")):
    errors, notes = [], []
    mode = unit.get("mode")
    if mode not in MODES:
        return ["Unknown H3 mode"], notes
    duration = unit.get("duration_seconds")
    if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration <= 0:
        return ["duration_seconds must be positive and finite"], notes
    count = unit.get("shot_count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        return ["shot_count must be a positive integer"], notes
    headers = list(re.finditer(r"(?m)^([a-z_]+):", prompt))
    names = [h.group(1) for h in headers]
    expected = REF if mode == "Ref2VA" else BASE
    if names != expected:
        errors.append("Fields missing, duplicated, mixed or out of order: " + repr(names))
    fields = {}
    for i, h in enumerate(headers):
        body = prompt[h.end():headers[i+1].start() if i+1 < len(headers) else len(prompt)].strip()
        fields[h.group(1)] = body
        if not body:
            errors.append("Empty field: " + h.group(1))
    main = fields.get("detailed_description" if mode == "Ref2VA" else BASE[0], "")
    cuts = list(re.finditer(r"\[Shot (\d+)\]", main))
    if [int(c.group(1)) for c in cuts] != list(range(1, count+1)):
        errors.append("Shot numbers/count do not match manifest")
    previous = 0
    for i, c in enumerate(cuts):
        tail = main[c.end():]
        stamp = re.match(r"\s*At (\d{2}):(\d{2})\.(\d{3}),", tail)
        if i == 0 and stamp:
            errors.append("Shot 1 must not start with a cut timestamp")
        if i > 0:
            if not stamp:
                errors.append("Later shot requires At MM:SS.mmm,")
            else:
                minute, second, millis = map(int, stamp.groups())
                t = minute*60 + second + millis/1000
                if second >= 60 or not previous < t < duration:
                    errors.append("Cut timestamps must increase inside the unit duration")
                previous = t
    refs = unit.get("references", [])
    if not isinstance(refs, list):
        return errors + ["references must be an array"], notes
    declared = set()
    roles = {}
    for asset in refs:
        if not isinstance(asset, dict):
            errors.append("Each reference must be an object")
            continue
        label = asset.get("label", "")
        if not re.fullmatch(r"(Picture|Video|Audio) [1-9]\d*", label):
            errors.append("Invalid input asset label: " + repr(label))
        if label in declared:
            errors.append("Duplicate reference asset label: " + label)
        declared.add(label)
        roles[label] = asset.get("role")
        if not asset.get("role"):
            errors.append("Missing asset role: " + label)
        if unit.get("illustrative") is True:
            if not asset.get("source") and not asset.get("path"):
                errors.append("Illustrative reference needs a source identifier")
        else:
            path = asset.get("path")
            if not path or not (base_dir / path).is_file():
                errors.append("Missing real reference file: " + label)
    if unit.get("illustrative") is True:
        notes.append("ILLUSTRATIVE ONLY: no claim that reference media exist or were inspected")
    if mode == "T2VA" and refs:
        errors.append("T2VA cannot silently bind reference media")
    required = {"I2VA": {"Picture 1":"first_frame"},
                "L2VA": {"Picture 1":"last_frame"},
                "FL2VA": {"Picture 1":"first_frame","Picture 2":"last_frame"}}.get(mode,{})
    if required and roles != required:
        errors.append("Base frame mode requires exactly its first/last frame assets; use Ref2VA for extra reference roles")
    if mode == "Ref2VA" and not refs:
        errors.append("Ref2VA needs actual mapped references or an explicitly illustrative example")
    used = set(LABEL.findall(prompt))
    subjects = set(re.findall(r"(?m)^<(Subject [1-9]\d*)>\s+", fields.get("subject_definitions","")))
    if len(subjects) != len(re.findall(r"(?m)^<Subject [1-9]\d*>\s+", fields.get("subject_definitions",""))):
        errors.append("Duplicate Subject definition")
    if used - declared - subjects:
        errors.append("Unresolved reference labels: " + repr(sorted(used-declared-subjects)))
    if declared - used and mode == "Ref2VA":
        errors.append("Mapped reference not used: " + repr(sorted(declared-used)))
    if mode == "Ref2VA":
        if not re.match(r"\[[^\]\n]+\]", fields.get("summary","")):
            errors.append("Ref2VA summary needs its task-type prefix")
        if re.search(r"\(S\d+(?:,S\d+)*\)", fields.get("retention_analysis","")):
            errors.append("retention_analysis must not contain speaker IDs")
    prefix = prompt[:headers[0].start()].strip() if headers else ""
    first = "For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced."
    if mode == "I2VA" and prefix != first:
        errors.append("I2VA opening alignment instruction missing or changed")
    if mode == "FL2VA":
        wanted = ("How the reference pictures align with the target video — Picture 1 (from Shot 1) "
                  "aligns with the 0.00-second mark of the target video; Picture 2 (from Shot "
                  + str(count) + ") aligns with the " + f"{duration:.2f}"
                  + "-second mark of the target video.")
        if prefix != wanted:
            errors.append("FL2VA alignment must bind the real first and last times")
    if mode == "L2VA":
        wanted = ("How the reference pictures align with the target video — <Picture 1> (from [Shot "
                  + str(count) + "]) aligns with the " + f"{duration:.2f}"
                  + "-second mark of the target video.")
        if prefix != wanted:
            errors.append("L2VA must anchor the last frame, not the opening")
    if mode in {"T2VA","Ref2VA"} and prefix:
        errors.append("Unexpected material before H3 fields")
    actual = DIALOGUE.findall(main)
    if main.count("<d>") != len(actual) or main.count("</d>") != len(actual):
        errors.append("Malformed dialogue tag")
    expected_lines = unit.get("dialogue", [])
    if not isinstance(expected_lines, list) or any(not isinstance(x,dict) for x in expected_lines):
        return errors + ["dialogue must be an array of objects"], notes
    if actual != [(d.get("language"),d.get("text")) for d in expected_lines]:
        errors.append("Dialogue language/text/order differs from authoritative manifest")
    vocal_order = []
    for line in expected_lines:
        speaker = line.get("speaker", "")
        if not re.fullmatch(r"S[1-9]\d*(?:,S[1-9]\d*)*", speaker):
            errors.append("Invalid manifest speaker ID")
            continue
        for part in speaker.split(","):
            if part not in vocal_order:
                vocal_order.append(part)
    if vocal_order != [f"S{i+1}" for i in range(len(vocal_order))]:
        errors.append("New speakers must follow first-vocalization order S1, S2, ...")
    for block, expected_line in zip(DIALOGUE.finditer(main), expected_lines):
        preceding = main[:block.start()]
        last_boundary = max(preceding.rfind("</d>"), preceding.rfind("[Shot "))
        preceding = preceding[last_boundary:]
        speakers = re.findall(r"\((S\d+(?:,S\d+)*)\)", preceding)
        if not speakers or speakers[-1] != expected_line.get("speaker"):
            errors.append("Missing or mismatched dialogue speaker")
    non_main = "\n".join(v for k,v in fields.items() if k not in {"detailed_description",BASE[0]})
    if "<d>" in non_main:
        errors.append("Dialogue must stay in main timeline, not soundscape or summary")
    if re.search(r"(?mi)^(?:negative constraints|negative prompt|video model prompt)\s*[:(]",prompt):
        errors.append("Foreign generic/negative prompt section")
    if re.search(r"\[(?:sigh|whisper|softly|pause=[^\]]+)\]",prompt,re.I):
        errors.append("Foreign TTS control tag")
    if any(x in prompt for x in ["同上","上一镜头","延续刚才"]):
        errors.append("Independent unit relies on external context")
    return errors, notes

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("prompt",type=Path)
    args = parser.parse_args()
    try:
        unit = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
        prompt = args.prompt.read_text(encoding="utf-8-sig")
        if not isinstance(unit,dict):
            raise ValueError("manifest root must be an object")
        errors, notes = validate(unit,prompt,args.manifest.parent)
    except (OSError,ValueError,TypeError) as exc:
        print("ERROR:",exc)
        return 2
    for note in notes:
        print("NOTE:",note)
    for error in errors:
        print("ERROR:",error)
    print(f"{len(errors)} error(s). Structure check only; media/performance not validated.")
    return int(bool(errors))

if __name__ == "__main__":
    raise SystemExit(main())
