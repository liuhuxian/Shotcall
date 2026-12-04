#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""流程页：提示词/登记/确认（调用项目 artifact_guard.py）。"""
import json
import shutil
import tempfile
from pathlib import Path

import flow

REAL = Path('/users/huxian/short_v/有谁共鸣2')
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ✓ " if ok else "  ✗ ") + name + ("" if ok else f"  ← {detail}"))


def main():
    data = flow.steps_payload(REAL, 'N001')
    check("9 个流程卡", len(data['steps']) == 9, len(data['steps']))
    s05 = next(x for x in data['steps'] if x['key'] == '05')
    check("05 一次产出 4 个文件", len(s05.get("outputs") or []) == 4, [o.get("label") for o in s05.get("outputs") or []])
    s01 = data['steps'][0]
    check("01 已确认", s01['status'] == 'confirmed', s01['status'])
    check("提示词含项目根", str(REAL) in s01['prompt'], s01['prompt'][:80])
    s09 = data['steps'][-1]
    cur_v = int(str(s09.get('version') or 'v000')[1:])
    nxt_v = int(str(s09.get('nextVersion') or 'v000')[1:])
    # 磁盘上若有未登记的更高版本，下一版会跳过它们，所以只要求严格大于当前版
    check("09 下一版已递增", nxt_v > cur_v, (s09.get('version'), s09.get('nextVersion')))
    s08 = next(x for x in data['steps'] if x['key'] == '08')
    check("08 依赖剧本与资产", any("剧本" in x or "图像资产" in x
          for x in (s08.get('inputs') or [])), s08.get('inputs'))
    check("08 一次产出 5 件（表演/分镜/台账/单元/素材需求）", len(s08.get("outputs") or []) == 5,
          [o.get("label") for o in s08.get("outputs") or []])
    check("09 只产出提示词", len(s09.get("outputs") or []) == 1,
          [o.get("label") for o in s09.get("outputs") or []])

    p09 = flow._prompt_09()
    check("09 卡片给出固定文件骨架", all(x in p09 for x in
          ("## 单元提示词", "## 编译核对", "### {{单元ID}}｜", "subject_definitions")), p09[:60])
    check("09 卡片要求过程说明不进文件",
          "不附 08 原文、过程说明或自述" in p09 and "完成后在对话汇报" in p09, "")

    step08 = next(x for x in flow.STEPS if x["key"] == "08")
    p08 = flow._render(step08, REAL, "N001")["prompt"]
    # 08 卡片不再无条件附「补图决策」：那会把历史镜号塞进一个只读当前输入的新对话。
    # 现在只附「本轮素材现状」，且必须带任务类型。
    check("08 卡片带任务类型", "任务类型：" in p08, p08[:200])
    check("08 卡片不再夹带替换清单", "补图决策" not in p08, p08[-200:])
    check("08 卡片附素材现状而非决策", "本轮素材现状" in p08 or "仍缺" not in p08, p08[-200:])

    hs = flow._headings(
        "### U001｜7.291667秒｜SC01-S010｜175帧\n\n"
        "### U002\n\n- 内部镜号: SC01-S020\n- 时长(秒): 6.583333\n")
    check("单元标题两种写法都能解析",
          hs.get("U001") == (7.291667, "SC01-S010") and
          hs.get("U002") == (6.583333, "SC01-S020"), hs)

    src = next(REAL.glob('.agents/skills/*/ai-film-router/scripts/artifact_guard.py')).parent
    p = Path(tempfile.mkdtemp(prefix="flow-test-"))
    (p / "01-概念锚定").mkdir(parents=True)
    (p / "00-项目管理").mkdir(parents=True)
    (p / "01-概念锚定/synopsis-v001.md").write_text("# v1\n", encoding="utf-8")
    dst = p / ".agents/skills/test/ai-film-router/scripts"
    dst.mkdir(parents=True)
    for f in src.glob("*.py"):
        shutil.copy(f, dst / f.name)
    check("找到 guard 脚本（嵌套）", flow.guard_script(p) is not None)
    p2 = Path(tempfile.mkdtemp(prefix="flow-flat-"))
    flat = p2 / ".agents/skills/ai-film-router/scripts"
    flat.mkdir(parents=True)
    for f in src.glob("*.py"):
        shutil.copy(f, flat / f.name)
    check("找到 guard 脚本（扁平）", flow.guard_script(p2) is not None and
          flow.guard_script(p2).parent == flat, flow.guard_script(p2))

    r = flow.register(p, "01")
    check("登记 v001", r.get("ok") and r.get("path", "").endswith("synopsis-v001.md"), r)
    state = json.loads((p / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    check("状态为草稿", state["artifacts"][0]["status"] == "草稿待确认", state["artifacts"][0]["status"])
    c = flow.confirm(p, "01")
    check("确认 v001", c.get("ok"), c)
    state2 = json.loads((p / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    check("状态为已确认", state2["artifacts"][0]["status"] == "已确认-当前",
          state2["artifacts"][0]["status"])

    print(f"\n通过 {len(PASS)} · 失败 {len(FAIL)}")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
