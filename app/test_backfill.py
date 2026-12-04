#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补图回填出新版 08（不调 Agent）。

用真实项目的一份拷贝跑：把已核对已绑定的 L10-A / L11-A 机械回填进 units，
复制 08 五件到下一版（保证同版），只改 units 的待补单元格与 asset-needs 的回填记录，
登记成草稿（仍需导演确认）。
"""
import json
import re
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
    for f in (REAL / "08-镜头规划/N001").glob("*-v*.*"):
        if f.is_file():
            shutil.copy(f, p / "08-镜头规划/N001" / f.name)
    (p / "00-项目管理").mkdir(parents=True, exist_ok=True)
    shutil.copy(REAL / "00-项目管理/artifact-state.json", p / "00-项目管理/artifact-state.json")
    (p / "制作运行").mkdir(parents=True, exist_ok=True)
    shutil.copy(REAL / "制作运行/素材需求.json", p / "制作运行/素材需求.json")
    return p


def rollback_last(p: Path) -> int:
    """把拷贝退回到上一版（模拟「补图还没回填」的状态），返回新的当前版本号。"""
    st = json.loads((p / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    vers = [int(re.search(r"-v(\d{3})\.", a["path"]).group(1))
            for a in st["artifacts"] if a["path"].startswith("08-镜头规划/")]
    v = max(vers)
    for f in (p / "08-镜头规划/N001").glob(f"*-v{v:03d}.*"):
        f.unlink()
    st["artifacts"] = [a for a in st["artifacts"] if f"-v{v:03d}." not in a["path"]]
    for a in st["artifacts"]:
        if a["path"].startswith("08-镜头规划/") and f"-v{v-1:03d}." in a["path"]:
            a["status"] = "已确认-当前"
    (p / "00-项目管理/artifact-state.json").write_text(
        json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    return v - 1


def main():
    p = make_copy()
    rollback_last(p)
    print(f"= 回填（{p}）")
    st0 = json.loads((p / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    import re as _re
    vers0 = [int(_re.search(r"-v(\d{3})\.", a["path"]).group(1))
             for a in st0["artifacts"]
             if a["path"].startswith("08-镜头规划/") and a.get("status") == "已确认-当前"]
    cur_ver = max(vers0)
    out = flow.backfill_units(p, "N001")
    ver = out["version"]
    check(f"返回新版本 v{cur_ver+1:03d}", ver == f"v{cur_ver+1:03d}", ver)
    rep = {x["need"]: x["asset"] for x in out["replaced"]}
    check("AN01→L10-A、AN02→L11-A", rep.get("AN01") == "L10-A" and rep.get("AN02") == "L11-A", rep)
    check("AN03（待替代）不回填", "AN03" not in rep, rep)

    base = p / "08-镜头规划/N001"
    nv = cur_ver + 1
    names = sorted(f.name for f in base.glob(f"*-v{nv:03d}.*"))
    check(f"五件（含台账）都升到 v{nv:03d}", len(names) == 5, names)

    units4 = (base / f"units-v{nv:03d}.md").read_text(encoding="utf-8")
    line4 = next(x for x in units4.splitlines() if x.startswith("| U004"))
    line5 = next(x for x in units4.splitlines() if x.startswith("| U005"))
    check("U004 场景图换成 L10-A", "L10-A" in line4 and "待补（AN01" not in line4, line4)
    check("U005 场景图换成 L11-A", "L11-A" in line5 and "待补（AN02" not in line5, line5)
    check("U004 音色待补（AN03）保留", "待补（AN03" in line4, line4)

    needs4 = (base / f"asset-needs-v{nv:03d}.md").read_text(encoding="utf-8")
    check("asset-needs-v004 写了回填记录", "回填记录" in needs4 and "L10-A" in needs4, needs4[-200:])

    old = {k: (base / f"{k}-v{cur_ver:03d}.md").read_text(encoding="utf-8")
           for k in ("acting", "storyboard")}
    check("acting 原样复制", (base / f"acting-v{nv:03d}.md").read_text(encoding="utf-8") == old["acting"], "")
    check("storyboard 原样复制", (base / f"storyboard-v{nv:03d}.md").read_text(encoding="utf-8") == old["storyboard"], "")

    reg = json.loads((p / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    drafts = [a["path"] for a in reg["artifacts"]
              if a["path"].startswith("08-镜头规划/") and f"-v{nv:03d}." in a["path"]]
    check("新版登记为草稿（5 个）", len(drafts) >= 5, drafts)
    statuses = {a["path"]: a["status"] for a in reg["artifacts"]}
    check("草稿状态", all(statuses.get(x) == "草稿待确认" for x in drafts), statuses)

    try:
        flow.backfill_units(p, "N001")
        check("重复点击会被拦", False, "没有报错")
    except ValueError as e:
        check("重复点击会被拦", "已存在" in str(e) or "同版" in str(e), str(e)[:80])

    print("= 不采纳（不补）后回填删掉待补 =")
    import assetneeds
    p7 = make_copy()
    sc = [x for x in assetneeds.merged(p7) if x["scene"] == "N001"][0]
    an = next((n for n in sc["needs"] if n["id"] == "AN03"), None)
    check("测试前置：AN03 存在", an is not None, [n["id"] for n in sc["needs"]])
    rec = assetneeds.decide(p7, "N001", an["fp"], "drop", "不需要这条音色参考")
    check("不采纳后状态为已裁决", rec.get("status") == "已裁决", rec.get("status"))
    out7 = flow.backfill_units(p7, "N001")
    check("回填记录了被删掉的 AN03", "AN03" in (out7.get("dropped") or []), out7.get("dropped"))
    u7 = (p7 / "08-镜头规划/N001" / f"units-{out7['version']}.md").read_text(encoding="utf-8")
    line7 = next(x for x in u7.splitlines() if x.startswith("| U004"))
    check("U004 音色待补被删掉", "待补（AN03" not in line7, line7)
    check("U004 保留音色参考 C01--C01-V", "C01--C01-V" in line7, line7)

    print(f"\n通过 {len(PASS)} · 失败 {len(FAIL)}")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
