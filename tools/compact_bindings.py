#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整理资产绑定快照：把 57 份累积快照压成 1 份，每个资产只留最新一块。

背景：每份快照都会复制前面所有块，导致旧块不断堆积；槽位块与状态块
（L05 与 L05-A）并存时，旧槽位块会与状态块冲突。

规则：
- 每个资产只保留最新一块（按拼接顺序，后者覆盖前者）
- 槽位块若存在对应的状态块，改写为状态块的内容（保留槽位 ID 作别名）
- 旧快照整体移入备份目录（不删）
- 图片采用.jsonl 中同一资产+同一图片的重复行合并，保留最后一条

用法：
    python3 tools/compact_bindings.py --project <项目根> [--dry]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(APP))
import assetsdb  # noqa: E402

ASSET_DIR = "07-图像资产"
BIND_DIR = ASSET_DIR + "/资产绑定"
ADOPT_LOG = "制作运行/图片采用.jsonl"


def load_blocks(bind_dir: Path) -> tuple[str, dict, int]:
    files = sorted(bind_dir.glob("asset-bindings*.md"))
    header, blocks = "", {}
    rev = 0
    for f in files:
        m = re.search(r"-r(\d+)", f.name)
        if m:
            rev = max(rev, int(m.group(1)))
        txt = f.read_text(encoding="utf-8")
        if not header:
            header = txt.split("\n## ", 1)[0].rstrip()
        for b in re.split(r"(?m)^## ", txt)[1:]:
            aid = re.search(r"资产 ID：(.+)", b)
            if not aid:
                continue
            key = aid.group(1).strip().split("--")[-1]
            blocks[key] = "## " + b.rstrip()
    return header, blocks, rev


def normalize_aliases(blocks: dict) -> dict:
    """槽位块（L05）若与状态块（L05-A）指同一资产，改写为状态块内容。"""
    out = dict(blocks)
    for key, block in blocks.items():
        if "-" in key:
            continue
        sid = re.search(r"类型与状态：.+?/\s*([A-Z]\d{2}(?:-[A-Z])?)", block)
        state = sid.group(1) if sid else ""
        if state and state in blocks and state != key:
            alias = blocks[state]
            alias = re.sub(r"资产 ID：.+", f"资产 ID：{key}", alias, count=1)
            out[key] = alias
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    bind_dir = project / BIND_DIR
    files = sorted(bind_dir.glob("asset-bindings*.md"))
    header, blocks, rev = load_blocks(bind_dir)
    fixed = normalize_aliases(blocks)

    # 计算整理前后的有效映射，确认不变
    before = {}
    for f in files:
        for b in re.split(r"(?m)^## ", f.read_text(encoding="utf-8"))[1:]:
            aid = re.search(r"资产 ID：(.+)", b)
            img = re.search(r"图片：(.+)", b)
            if aid:
                before[aid.group(1).strip().split("--")[-1]] = (img.group(1).strip() if img else "")

    after = {}
    for key, block in fixed.items():
        img = re.search(r"图片：(.+)", block)
        after[key] = img.group(1).strip() if img else ""

    changed = {k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)}

    print(f"快照文件：{len(files)} 份，合并后块数：{len(fixed)}")
    print(f"相对原有映射变化：{len(changed)} 项")
    for k, (b, a) in list(changed.items())[:6]:
        print(f"  {k}: {b.split('/')[-1][:10]} -> {a.split('/')[-1][:10]}")

    if args.dry:
        return 0

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = project / "00-项目管理/备份" / f"资产绑定-归档-{stamp}"
    backup.mkdir(parents=True, exist_ok=True)
    for f in files:
        shutil.move(str(f), str(backup / f.name))
    print(f"已归档 {len(files)} 份旧快照 → {backup}")

    new_rev = rev + 1
    out = bind_dir / f"asset-bindings-r{new_rev:06d}-compacted.md"
    body = header.rstrip() + "\n\n" + "\n\n".join(fixed[k] for k in sorted(fixed)) + "\n"
    out.write_text(body, encoding="utf-8")
    print(f"已写入整理快照：{out.name}（{len(fixed)} 个资产）")

    # 采用记录去重（同资产+同图片保留最后一条）
    log = project / ADOPT_LOG
    if log.is_file():
        raw = [l for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
        keep, order = {}, []
        for line in raw:
            try:
                rec = json.loads(line)
            except Exception:
                keep[line] = line
                order.append(line)
                continue
            key = (rec.get("asset"), rec.get("file"))
            if key not in keep:
                order.append(key)
            keep[key] = line
        deduped = [keep[k] for k in order] if order else []
        if len(deduped) != len(raw):
            shutil.copy(log, backup / "图片采用.before.jsonl")
            log.write_text("\n".join(deduped) + "\n", encoding="utf-8")
            print(f"采用记录去重：{len(raw)} → {len(deduped)} 条")

    print("完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
