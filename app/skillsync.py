#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""项目技能同步：把工作台内置的 skills-bundle 补到项目 .agents/skills-upstream/。

策略（A+B）：
- 缺的文件补上（不覆盖项目里已存在且内容不同的文件）
- 内容不同的只报告，不动手
- 同步后写 00-项目管理/skills.lock.json 记录版本与哈希

用法：
    python3 app/skillsync.py --project <项目根> [--status]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

BUNDLE = Path(__file__).resolve().parent.parent / "skills-bundle"
TARGET = Path(".agents/skills-upstream")
LOCK = Path("00-项目管理/skills.lock.json")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def manifest() -> dict:
    f = BUNDLE / "skills.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {"skills": {}}


def status(project: Path) -> dict:
    man = manifest()
    out = {"missing": [], "diff": [], "ok": [], "project": str(project)}
    for skill, info in man.get("skills", {}).items():
        base = project / TARGET / skill
        for rel, want in info.get("files", {}).items():
            f = base / rel
            if not f.is_file():
                out["missing"].append(f"{skill}/{rel}")
            elif sha(f) != want:
                out["diff"].append(f"{skill}/{rel}")
            else:
                out["ok"].append(f"{skill}/{rel}")
    return out


def sync(project: Path) -> dict:
    man = manifest()
    copied, kept = [], []
    for skill, info in man.get("skills", {}).items():
        base = project / TARGET / skill
        for rel, want in info.get("files", {}).items():
            dst = base / rel
            src = BUNDLE / skill / rel
            if dst.is_file():
                if sha(dst) != want:
                    kept.append(f"{skill}/{rel}")   # 项目里有改动过的版本，不覆盖
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
            copied.append(f"{skill}/{rel}")
    lock = project / LOCK
    lock.parent.mkdir(parents=True, exist_ok=True)
    prev = {}
    if lock.is_file():
        try:
            prev = json.loads(lock.read_text(encoding="utf-8"))
        except Exception:
            prev = {}
    skills = prev.get("skills", {})
    for skill, info in man.get("skills", {}).items():
        skills[skill] = {"source": info.get("source", {}), "fileCount": len(info.get("files", {}))}
    lock.write_text(json.dumps({"version": 1, "bundle": str(BUNDLE.name), "skills": skills},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    return {"copied": copied, "keptLocal": kept, "lock": str(lock)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    st = status(project)
    if args.status:
        print(json.dumps(st, ensure_ascii=False, indent=1))
        return 0
    res = sync(project)
    print(json.dumps({"status": st, "result": res}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
