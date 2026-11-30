#!/usr/bin/env python3
"""Validate the structure of the directing-cinematic-storyboards Agent Skill.

Checks the things that silently break a skill: malformed frontmatter, a name or
description outside the documented limits, missing bundled files, dead relative links,
Windows-style paths, third-party imports in the bundled scripts, and reference files that
exist but are not reachable in one hop from SKILL.md.

Frontmatter limits follow the published Agent Skills requirements: `name` is at most 64
characters using only lowercase letters, numbers, and hyphens, and must not contain the
reserved words "anthropic" or "claude"; `description` is non-empty and at most 1024
characters. Both are required; other fields are reported as unrecognised so that an
unsupported key does not pass unnoticed.

Exit status is 1 when errors are present (or when warnings are present under --strict),
2 when the skill directory cannot be read.

Usage:
    validate_skill_structure.py [SKILL_DIR]
    validate_skill_structure.py .claude/skills/directing-cinematic-storyboards --strict
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

ERROR = "error"
WARNING = "warning"

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NAME_MAX = 64
DESCRIPTION_MAX = 1024
RESERVED_WORDS = ("anthropic", "claude")
DEFAULT_SKILL_MD_MAX_LINES = 500

KNOWN_FRONTMATTER_KEYS = {"name", "description"}

REQUIRED_REFERENCES = [
    "workflow.md",
    "script-analysis.md",
    "directing-principles.md",
    "shot-vocabulary.md",
    "camera-and-lens-intent.md",
    "composition-and-blocking.md",
    "scene-geography.md",
    "continuity-system.md",
    "editorial-coverage.md",
    "timing-dialogue-and-sound.md",
    "static-storyboard-protocol.md",
    "nano-banana-prompting.md",
    "reference-image-mapping.md",
    "targeted-image-editing.md",
    "output-contract.md",
    "audit-system.md",
]
REQUIRED_TEMPLATES = [
    "project-assumptions.md",
    "creative-treatment.md",
    "visual-continuity-bible.md",
    "scene-geography-map.md",
    "shot-list.md",
    "storyboard-panel-package.md",
    "continuity-ledger.json",
    "final-audit.md",
]
REQUIRED_SCRIPTS = [
    "validate_skill_structure.py",
    "validate_static_prompts.py",
    "validate_shotlist.py",
    "check_continuity_ledger.py",
]
REQUIRED_EVALS = [
    "dialogue-scene.md",
    "vehicle-commercial.md",
    "institutional-brand-film.md",
    "axis-crossing-scene.md",
    "invalid-video-like-prompts.md",
    "expected-behaviors.md",
]
REQUIRED_ROOT = ["SKILL.md", "README.md", "SOURCES.md"]

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
TOC_THRESHOLD = 100

findings: list = []


def add(severity: str, where: str, rule_id: str, message: str) -> None:
    findings.append((severity, where, rule_id, message))


def err(where, rule_id, message):
    add(ERROR, where, rule_id, message)


def warn(where, rule_id, message):
    add(WARNING, where, rule_id, message)


def parse_frontmatter(text: str, where: str) -> dict:
    """Parse the small subset of YAML a SKILL.md frontmatter block needs."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        err(where, "missing-frontmatter", "SKILL.md must open with a '---' frontmatter block.")
        return {}
    try:
        end = next(i for i, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    except StopIteration:
        err(where, "unterminated-frontmatter", "Frontmatter block is never closed with '---'.")
        return {}

    data: dict = {}
    key = None
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw)
        if m:
            key = m.group(1)
            data[key] = m.group(2).strip()
        elif key and raw.startswith((" ", "\t")):
            data[key] = (data[key] + " " + raw.strip()).strip()
        else:
            warn(where, "unparsed-frontmatter-line", f"Could not parse frontmatter line: {raw!r}")
    return data


def check_frontmatter(skill_md: Path) -> None:
    where = skill_md.name
    text = skill_md.read_text(encoding="utf-8")
    data = parse_frontmatter(text, where)
    if not data:
        return

    name = data.get("name", "").strip().strip("\"'")
    if not name:
        err(where, "missing-name", "Frontmatter must contain a non-empty 'name'.")
    else:
        if len(name) > NAME_MAX:
            err(where, "name-too-long", f"name is {len(name)} characters; the limit is {NAME_MAX}.")
        if not NAME_RE.match(name):
            err(
                where,
                "name-format",
                f"name {name!r} must use only lowercase letters, numbers, and hyphens.",
            )
        for word in RESERVED_WORDS:
            if word in name.lower():
                err(where, "name-reserved-word", f"name must not contain the reserved word {word!r}.")
        if name != "directing-cinematic-storyboards":
            warn(
                where,
                "unexpected-name",
                f"name is {name!r}; this validator's required-file list is written for "
                "'directing-cinematic-storyboards'.",
            )

    description = data.get("description", "").strip().strip("\"'")
    if not description:
        err(where, "missing-description", "Frontmatter must contain a non-empty 'description'.")
    else:
        if len(description) > DESCRIPTION_MAX:
            err(
                where,
                "description-too-long",
                f"description is {len(description)} characters; the limit is {DESCRIPTION_MAX}.",
            )
        if "<" in description and ">" in description:
            err(where, "description-xml", "description must not contain XML tags.")
        lowered = description.lower()
        if not any(k in lowered for k in ("use for", "use when", "use this")):
            warn(
                where,
                "description-missing-trigger",
                "description should say when to use the skill, not only what it does.",
            )

    unknown = set(data) - KNOWN_FRONTMATTER_KEYS
    if unknown:
        warn(
            where,
            "unknown-frontmatter-key",
            "Unrecognised frontmatter key(s): "
            + ", ".join(sorted(unknown))
            + ". Only 'name' and 'description' are documented as supported.",
        )


def check_required_files(root: Path) -> None:
    groups = [
        ("", REQUIRED_ROOT),
        ("references", REQUIRED_REFERENCES),
        ("templates", REQUIRED_TEMPLATES),
        ("scripts", REQUIRED_SCRIPTS),
        ("evals", REQUIRED_EVALS),
    ]
    for subdir, names in groups:
        base = root / subdir if subdir else root
        if subdir and not base.is_dir():
            err(subdir or ".", "missing-directory", f"Missing directory: {subdir}/")
            continue
        for name in names:
            if not (base / name).is_file():
                rel = f"{subdir}/{name}" if subdir else name
                err(rel, "missing-file", f"Required file is missing: {rel}")


def check_skill_md_length(skill_md: Path, limit: int) -> None:
    count = len(skill_md.read_text(encoding="utf-8").splitlines())
    if count > limit:
        err(
            skill_md.name,
            "skill-md-too-long",
            f"SKILL.md is {count} lines; the limit is {limit}. Move detail into references/.",
        )
    elif count > limit * 0.9:
        warn(
            skill_md.name,
            "skill-md-near-limit",
            f"SKILL.md is {count} lines, close to the {limit}-line limit.",
        )


def check_links(root: Path) -> None:
    for md in sorted(root.rglob("*.md")):
        rel = md.relative_to(root)
        text = md.read_text(encoding="utf-8")
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            if "\\" in target:
                err(
                    str(rel),
                    "windows-path",
                    f"Link {target!r} uses a backslash. Paths must use forward slashes.",
                )
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            resolved = (md.parent / path_part).resolve()
            if not resolved.exists():
                err(str(rel), "dead-link", f"Link target does not exist: {target}")


REGEX_CONTEXT = re.compile(r"""\br['"]|re\.(compile|sub|match|search|findall|split)""")
ESCAPE_TOKENS = ("\\n", "\\t", "\\b", "\\s", "\\d", "\\w", "\\.", "\\-", "\\(", "\\[")


def check_backslash_paths(root: Path) -> None:
    pattern = re.compile(r"(?:\.{0,2}/)?(?:[A-Za-z0-9_.-]+\\){1,}[A-Za-z0-9_.-]+")
    for path in sorted(list(root.rglob("*.md")) + list(root.rglob("*.py"))):
        rel = path.relative_to(root)
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            # Regex sources are full of backslashes that are not paths.
            if "\\\\" in line or REGEX_CONTEXT.search(line):
                continue
            m = pattern.search(line)
            if m and not any(token in m.group(0) for token in ESCAPE_TOKENS):
                warn(
                    f"{rel}:{lineno}",
                    "windows-path",
                    f"Possible Windows-style path: {m.group(0)!r}",
                )


def check_references_linked_from_skill_md(root: Path) -> None:
    skill_md = root / "SKILL.md"
    if not skill_md.is_file():
        return
    text = skill_md.read_text(encoding="utf-8")
    linked = {t.split("#", 1)[0] for t in LINK_RE.findall(text)}
    for name in REQUIRED_REFERENCES:
        target = f"references/{name}"
        if target not in linked:
            err(
                "SKILL.md",
                "reference-not-linked",
                f"{target} is not linked directly from SKILL.md. Progressive disclosure "
                "breaks when a reference is only reachable through another reference.",
            )
    for name in REQUIRED_TEMPLATES:
        target = f"templates/{name}"
        if target not in linked:
            warn(
                "SKILL.md",
                "template-not-linked",
                f"{target} is not linked directly from SKILL.md.",
            )


def check_reference_tocs(root: Path) -> None:
    refs = root / "references"
    if not refs.is_dir():
        return
    for md in sorted(refs.glob("*.md")):
        lines = md.read_text(encoding="utf-8").splitlines()
        if len(lines) <= TOC_THRESHOLD:
            continue
        head = "\n".join(lines[:40]).lower()
        if "## contents" not in head and "table of contents" not in head:
            warn(
                f"references/{md.name}",
                "missing-toc",
                f"{len(lines)} lines but no table of contents near the top.",
            )


def check_script_imports(root: Path) -> None:
    stdlib = getattr(sys, "stdlib_module_names", None)
    scripts = root / "scripts"
    if not scripts.is_dir():
        return
    for py in sorted(scripts.glob("*.py")):
        rel = f"scripts/{py.name}"
        source = py.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=str(py))
        except SyntaxError as exc:
            err(rel, "syntax-error", f"Script does not parse: {exc}")
            continue
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    modules.add(node.module.split(".")[0])
        if stdlib is None:
            continue
        for module in sorted(modules):
            if module in ("__future__",):
                continue
            if module not in stdlib:
                err(
                    rel,
                    "third-party-import",
                    f"Imports {module!r}, which is not in the standard library. The "
                    "validators must run with no installed dependencies.",
                )


def check_scripts_run(root: Path) -> None:
    """Confirm each script exposes --help without executing its main work."""
    scripts = root / "scripts"
    if not scripts.is_dir():
        return
    for py in sorted(scripts.glob("*.py")):
        source = py.read_text(encoding="utf-8")
        if "argparse" not in source:
            warn(f"scripts/{py.name}", "no-cli-help", "Script has no argparse CLI help.")
        if '__name__ == "__main__"' not in source:
            warn(
                f"scripts/{py.name}",
                "no-main-guard",
                "Script has no __main__ guard, so importing it would run it.",
            )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="validate_skill_structure.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "skill_dir",
        nargs="?",
        default=".",
        help="path to the skill directory (default: current directory)",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=DEFAULT_SKILL_MD_MAX_LINES,
        help=f"SKILL.md line limit (default {DEFAULT_SKILL_MD_MAX_LINES})",
    )
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    args = parser.parse_args(argv)

    root = Path(args.skill_dir).resolve()
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2

    skill_md = root / "SKILL.md"
    if not skill_md.is_file():
        print(f"error: {root}/SKILL.md not found", file=sys.stderr)
        return 2

    check_frontmatter(skill_md)
    check_skill_md_length(skill_md, args.max_lines)
    check_required_files(root)
    check_links(root)
    check_backslash_paths(root)
    check_references_linked_from_skill_md(root)
    check_reference_tocs(root)
    check_script_imports(root)
    check_scripts_run(root)

    errors = [f for f in findings if f[0] == ERROR]
    warnings = [f for f in findings if f[0] == WARNING]

    for severity, where, rule_id, message in sorted(findings, key=lambda f: (f[0], f[1])):
        print(f"{severity.upper():<7} {where:<40} [{rule_id}]")
        print(f"        {message}")

    print()
    print(f"skill: {root}")
    print(f"{len(errors)} error, {len(warnings)} warning")
    if not findings:
        print("structure is valid.")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
