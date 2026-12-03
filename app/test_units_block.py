#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""units 表 → shotcall-units 数据块：资产 ID 归一与报错类型。

回归背景（2026-12-03）：08 的 units 表里写成「L02--L02-A」这种复合 ID，
绑定表里只有短 ID「L02-A」，build_block 解析不到就 raise SystemExit；
服务端 except Exception 接不住，HTTP 连接被直接掐断，
前台只显示「登记失败：TypeError: Failed to fetch」，09 无法登记。

这里锁住两件事：
  1. 复合 ID 与短 ID 都能解析到同一张绑定图；
  2. 解析失败抛 Exception 子类（UnitsError），不能再是 SystemExit。
"""
import sys
from pathlib import Path
from tempfile import mkdtemp

sys.path.insert(0, str(Path(__file__).resolve().parent))

import unitslib

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ✓ " if ok else "  ✗ ") + name + ("" if ok else f"  ← {detail}"))


TABLE_HEAD = ("| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
              "|---|---|---|---|---|---|---|---|---|---|---|\n")


def make_project(row_images: str, row_scene: str = "L02--L02-A", with_l02_binding=True) -> Path:
    p = Path(mkdtemp(prefix="units-test-"))
    (p / "07-图像资产/资产绑定").mkdir(parents=True)
    (p / "07-图像资产/候选图片").mkdir(parents=True)
    for name in ("c01a.png", "l02a.png"):
        (p / "07-图像资产/候选图片" / name).write_bytes(b"\x89PNG\r\n\x1a\n")
    blocks = [
        "## 陈铭·校服\n- 资产 ID：C01--C01-A\n- 类型与状态：character / C01-A\n"
        "- 已采用版本：v1\n- 图片：07-图像资产/候选图片/c01a.png\n- 场次：N001\n",
    ]
    if with_l02_binding:
        blocks.append("## 教学楼走廊楼梯·晨\n- 资产 ID：L02-A\n- 类型与状态：scene / L02-A\n"
                      "- 已采用版本：v10\n- 图片：07-图像资产/候选图片/l02a.png\n- 场次：N001\n")
    (p / "07-图像资产/资产绑定/asset-bindings-r000001-test.md").write_text(
        "\n".join(blocks), encoding="utf-8")
    d = p / "08-镜头规划/N001"
    d.mkdir(parents=True)
    (d / "units-v001.md").write_text(
        TABLE_HEAD +
        f"| U001 | SC01-S010 | 无 | 175 | 7.291667 | {row_images} | {row_scene} | 无 | 无 | null | 无 |\n",
        encoding="utf-8")
    return p, d / "units-v001.md"


def main():
    print("= 资产 ID 归一 =")
    p, md = make_project("C01--C01-A")
    blk = unitslib.build_block(p, md, None)
    u = blk["units"][0]
    check("复合 ID 能生成数据块", len(blk["units"]) == 1, blk)
    check("身份图解析到绑定图",
          u["referenceImages"][0].endswith("c01a.png"), u["referenceImages"])
    check("场景图 L02--L02-A 解析到 L02-A 的绑定图",
          u["referenceImages"][-1].endswith("l02a.png"), u["referenceImages"])
    check("角色是 identity / scene",
          [r["role"] for r in u["referenceImageRoles"]] == ["identity", "scene"],
          u["referenceImageRoles"])

    print("= 提示词单元解析 =")
    txt = ("### U001｜7.291667秒｜SC01-S010｜175帧\n\n```text\nsubject_definitions:\nA.\n```\n\n"
           "### U002\n\n- 内部镜号: SC01-S020\n- 时长(秒): 6.583333\n\n```text\nsubject_definitions:\nB.\n```\n")
    us = unitslib.prompt_units(txt)
    check("提示词两种标题都能解析",
          [(u["id"], u["seconds"], u["shots"]) for u in us] ==
          [("U001", 7.291667, "SC01-S010"), ("U002", 6.583333, "SC01-S020")], us)
    check("取到 ```text 六段正文",
          us[0]["prompt"].startswith("subject_definitions:") and
          us[1]["prompt"].startswith("subject_definitions:"), [u["prompt"][:20] for u in us])

    print("= 报错类型 =")
    p2, md2 = make_project("C01--C01-A", with_l02_binding=False)
    try:
        unitslib.build_block(p2, md2, None)
        check("没有绑定图时抛错", False, "没有抛错")
    except BaseException as e:
        check("没有绑定图时抛 Exception 子类（HTTP 能接住）",
              isinstance(e, Exception), f"{type(e).__name__}: {e}")
        check("不再是 SystemExit", not isinstance(e, SystemExit), type(e).__name__)
        check("报错文本点明缺图资产", "L02" in str(e), str(e))

    try:
        unitslib.parse_table("没有表头的正文\n")
        check("表头缺失时抛错", False, "没有抛错")
    except BaseException as e:
        check("表头缺失抛 UnitsError 而非 SystemExit",
              isinstance(e, unitslib.UnitsError) and not isinstance(e, SystemExit),
              f"{type(e).__name__}: {e}")

    print(f"\n通过 {len(PASS)} · 失败 {len(FAIL)}")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
