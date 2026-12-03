#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补图回填出新版 08（不调 Agent）。

用真实项目的一份拷贝跑：把已核对已绑定的 L10-A / L11-A 机械回填进 units，
复制 08 五件到下一版（保证同版），只改 units 的待补单元格与 asset-needs 的回填记录，
登记成草稿（仍需导演确认）。
"""
import json
import shutil
import sys
from pathlib import Path
from tempfile import mkdtemp

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flow

REAL = Path('/users/huxian/short_v/有谁共鸣2')
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ✓ " if ok else "  ✗ ") + name + ("" if ok else f"  ← {detail}"))


def make_copy() -> Path:
    p = Path(mkdtemp(prefix="backfill-test-"))
    shutil.copytree(REAL / ".agents", p / ".agents")
    (p / "05-正式剧本").parent.mkdir(parents=True, exist_ok=True)
    if (REAL / "05-正式剧本").is_dir():
        shutil.copytree(REAL / "05-正式剧本", p / "05-正式剧本")
    (p / "07-图像资产/候选图片").mkdir(parents=True)
    (p / "07-图像资产/资产绑定").mkdir(parents=True)
    for f in (REAL / "07-图像资产").glob("assets-v*.md"):
        shutil.copy(f, p / "07-图像资产" / f.name)
    for f in (REAL / "07-图像资产/资产绑定").glob("*.md"):
        shutil.copy(f, p / "07-图像资产/资产绑定" / f.name)
    for f in (REAL / "07-图像资产/候选图片").glob("N001-MIN0*.png"):
        shutil.copy(f, p / "07-图像资产/候选图片" / f.name)
    (p / "08-镜头规划/N001").mkdir(parents=True)
    for f in (REAL / "08-镜头规划/N001").glob("*-v003.*"):
        shutil.copy(f, p / "08-镜头规划/N001" / f.name)
    (p / "00-项目管理").mkdir(parents=True, exist_ok=True)
    shutil.copy(REAL / "00-项目管理/artifact-state.json", p / "00-项目管理/artifact-state.json")
    (p / "制作运行").mkdir(parents=True, exist_ok=True)
    shutil.copy(REAL / "制作运行/素材需求.json", p / "制作运行/素材需求.json")
    return p


def main():
    p = make_copy()
    print(f"= 回填（{p}）")
    out = flow.backfill_units(p, "N001")
    ver = out["version"]
    check("返回新版本 v004", ver == "v004", ver)
    rep = {x["need"]: x["asset"] for x in out["replaced"]}
    check("AN01→L10-A、AN02→L11-A", rep.get("AN01") == "L10-A" and rep.get("AN02") == "L11-A", rep)
    check("AN03（待替代）不回填", "AN03" not in rep, rep)

    base = p / "08-镜头规划/N001"
    names = sorted(f.name for f in base.glob("*-v004.*"))
    check("五件（含台账）都升到 v004", len(names) == 5, names)

    units4 = (base / "units-v004.md").read_text(encoding="utf-8")
    line4 = next(x for x in units4.splitlines() if x.startswith("| U004"))
    line5 = next(x for x in units4.splitlines() if x.startswith("| U005"))
    check("U004 场景图换成 L10-A", "L10-A" in line4 and "待补（AN01" not in line4, line4)
    check("U005 场景图换成 L11-A", "L11-A" in line5 and "待补（AN02" not in line5, line5)
    check("U004 音色待补（AN03）保留", "待补（AN03" in line4, line4)

    needs4 = (base / "asset-needs-v004.md").read_text(encoding="utf-8")
    check("asset-needs-v004 写了回填记录", "回填记录" in needs4 and "L10-A" in needs4, needs4[-200:])

    old = {k: (base / f"{k}-v003.md").read_text(encoding="utf-8")
           for k in ("acting", "storyboard", "asset-needs")}
    check("acting 原样复制", (base / "acting-v004.md").read_text(encoding="utf-8") == old["acting"], "")
    check("storyboard 原样复制", (base / "storyboard-v004.md").read_text(encoding="utf-8") == old["storyboard"], "")

    reg = json.loads((p / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    drafts = [a["path"] for a in reg["artifacts"]
              if a["path"].startswith("08-镜头规划/") and "-v004." in a["path"]]
    check("新版登记为草稿（5 个）", len(drafts) >= 5, drafts)
    statuses = {a["path"]: a["status"] for a in reg["artifacts"]}
    check("草稿状态", all(statuses.get(x) == "草稿待确认" for x in drafts), statuses)

    try:
        flow.backfill_units(p, "N001")
        check("重复点击会被拦", False, "没有报错")
    except ValueError as e:
        check("重复点击会被拦", "已存在" in str(e) or "同版" in str(e), str(e)[:80])

    print(f"\n通过 {len(PASS)} · 失败 {len(FAIL)}")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
