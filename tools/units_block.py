#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""units 表 → shotcall-units 数据块（CLI）。

核心逻辑在 app/unitslib.py。用法：
    python3 tools/units_block.py <units-vNNN.md> [--project 项目根] \\
        [--storyboard 分镜.md] [--check 提示词.md]
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(APP))
import unitslib as U  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("units_md")
    ap.add_argument("--project", default=None)
    ap.add_argument("--storyboard", default=None)
    ap.add_argument("--check", default=None)
    args = ap.parse_args()

    units_md = Path(args.units_md).resolve()
    project = Path(args.project).resolve() if args.project else units_md.parents[1]
    try:
        blk = U.build_block(project, units_md, args.storyboard)
    except U.UnitsError as e:            # 表/绑定有问题：只报文本，不打 traceback
        print(f"✗ {e}", file=sys.stderr)
        return 1
    text = U.normalize(blk)

    if args.check:
        prompt = Path(args.check).read_text(encoding="utf-8")
        m = re.search(r"```shotcall-units\n(\{.*?\})\n```", prompt, re.S)
        if not m:
            print("✗ 提示词里没有 shotcall-units 块", file=sys.stderr)
            return 1
        embedded = U.normalize(json.loads(m.group(1)))
        if embedded != text:
            print("✗ 数据块与 units 表不一致；请重新运行本脚本并替换", file=sys.stderr)
            for line in list(difflib.unified_diff(embedded.splitlines(), text.splitlines(),
                                                  "提示词块", "由 units 生成", lineterm=""))[:40]:
                print(line, file=sys.stderr)
            return 1
        print("✓ 数据块与 units 表一致", file=sys.stderr)
        return 0

    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
