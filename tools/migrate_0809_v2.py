#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把旧的 08 / 09 产物整体归档，让两个阶段回到“未执行”。

用法：
    python3 tools/migrate_0809_v2.py --project /path/to/project [--dry]

做的事：
  1. 新建 00-项目管理/备份/0809v2-<时间>/
  2. 把 08-镜头规划/ 与 09-镜头与视频提示词/ 整个移进备份（含 mp4）
  3. 重建空目录
  4. 备份并清理登记表里旧的 08/09 记录
不回滚文件内容，不删任何素材。
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

DIRS = ["08-镜头规划", "09-镜头与视频提示词"]
PREFIXES = ("08-镜头规划", "09-镜头与视频提示词")
STATE = "00-项目管理/artifact-state.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = project / "00-项目管理/备份" / f"0809v2-{stamp}"

    print(f"项目：{project}")
    print(f"备份：{backup}")
    if args.dry:
        for d in DIRS:
            src = project / d
            n = sum(1 for _ in src.rglob("*")) if src.is_dir() else 0
            print(f"  [dry] {d}: {n} 个条目")
        return 0

    backup.mkdir(parents=True, exist_ok=True)
    for d in DIRS:
        src = project / d
        if src.is_dir():
            dst = backup / d
            if dst.exists():
                raise SystemExit(f"备份目标已存在：{dst}")
            shutil.move(str(src), str(dst))
            print(f"  已移动 {d} → {dst}")
        src.mkdir(parents=True, exist_ok=True)

    state = project / STATE
    if state.is_file():
        shutil.copy(state, backup / "artifact-state.before.json")
        data = json.loads(state.read_text(encoding="utf-8"))
        before = len(data.get("artifacts") or [])
        data["artifacts"] = [a for a in (data.get("artifacts") or [])
                             if not str(a.get("path", "")).startswith(PREFIXES)]
        for k in list((data.get("current") or {})):
            if k.startswith(("08 ", "09 ")) or k.startswith(("08-", "09-")):
                data["current"].pop(k)
        state.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  登记表：移除 {before - len(data['artifacts'])} 条 08/09 记录")

    print("完成。08 / 09 现在视为未执行。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
