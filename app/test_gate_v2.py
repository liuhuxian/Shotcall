#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N001 门禁契约测试：场次证据、镜头覆盖、units 版本、重复活动。

只读临时项目；不碰真实 approvals / 05/08/09。
"""
import tempfile
from pathlib import Path

import approvals
import gate

P = Path(tempfile.mkdtemp(prefix="gate-v2-"))
(P / "05-正式剧本").mkdir(parents=True)
(P / "08-镜头规划/N001").mkdir(parents=True)
(P / "09-镜头与视频提示词/视频提示词/N001").mkdir(parents=True)

(P / "05-正式剧本/screenplay-v001.md").write_text("# script\n", encoding="utf-8")
(P / "08-镜头规划/N001/acting-v004.md").write_text("# acting\n", encoding="utf-8")
(P / "08-镜头规划/N001/storyboard-v004.md").write_text(
    "### Shot SC01-S010\n- Unit: U001\n\n### Shot SC01-S050\n- Unit: U004\n",
    encoding="utf-8")

UNIT_HEAD = ("| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
             "|---|---|---|---|---|---|---|---|---|---|---|\n")
(P / "08-镜头规划/N001/units-v004.md").write_text(
    UNIT_HEAD
    + "| U001 | SC01-S010 | 0 → 1 | 24 | 1 | C01 | L01 | 无 | 无 | null | 无 |\n"
    + "| U004 | SC01-S050 | 0 → 1 | 24 | 1 | C01 | L02 | 无 | 无 | null | 无 |\n",
    encoding="utf-8")
(P / "08-镜头规划/N001/units-v002.md").write_text(
    UNIT_HEAD
    + "| U006 | SC01-S050 | 0 → 1 | 24 | 1 | C01 | L02 | 无 | 无 | null | 无 |\n",
    encoding="utf-8")
(P / "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v002.md").write_text(
    "### U001｜1秒｜SC01-S010｜24帧\n```text\np1\n```\n"
    "### U004｜1秒｜SC01-S050｜24帧\n```text\np4\n```\n",
    encoding="utf-8")

# 1) units 必须取 v004，不是 sorted(glob)[0]
assert gate.current_units_path(P, "N001").name == "units-v004.md"
ev = gate.scene_evidence(P, "N001")
assert ev["units"]["version"] == "v004", ev
assert ev["acting"]["version"] == "v004", ev

# 2) 场次三态
assert gate.scene_state(P, "N001")["level"] == "red"
rec = approvals.append(P, "scene", "scene:N001", "pass",
                       path=ev["script"]["path"], evidence=ev,
                       scope={"scene": "N001"})
assert rec["evidence"]["acting"]["version"] == "v004", rec
assert gate.scene_state(P, "N001")["level"] == "green"

(P / "08-镜头规划/N001/acting-v004.md").write_text("# acting changed\n", encoding="utf-8")
assert gate.scene_state(P, "N001")["status"] == "pending"
assert gate.scene_state(P, "N001")["block"] is True

# 3) 镜头覆盖：S050 revise 只阻断 U004；U001 未审是 amber 不 block
ev2 = gate.scene_evidence(P, "N001")
approvals.append(P, "scene", "scene:N001", "pass",
                 path=ev2["script"]["path"], evidence=ev2, scope={"scene": "N001"})
shot_ev = gate.shot_evidence(P, "N001")
approvals.append(P, "shot", "shot:N001/SC01-S050", "revise",
                 path=shot_ev["storyboard"]["path"], evidence=shot_ev,
                 scope={"scene": "N001", "shot": "SC01-S050"})
rg = gate.review_gate(P, "N001", [
    {"unit": {"id": "U001", "shots": "SC01-S010"}},
    {"unit": {"id": "U004", "shots": "SC01-S050"}},
])
by = {u["unit"]: u for u in rg["units"]}
assert by["U004"]["level"] == "red" and by["U004"]["ok"] is False, by
assert by["U001"]["level"] == "amber" and by["U001"]["ok"] is True, by
assert "SC01-S050" in " ".join(r["message"] for r in rg["reasons"])

# 4) hold 阻断
approvals.append(P, "shot", "shot:N001/SC01-S050", "hold",
                 path=shot_ev["storyboard"]["path"], evidence=shot_ev)
assert gate.review_gate(P, "N001", [{"unit": {"id": "U004", "shots": "SC01-S050"}}])["units"][0]["level"] == "red"

# 5) 场次 revise 必须让所有单元红（P0-03 闭环）
approvals.append(P, "scene", "scene:N001", "revise",
                 path=ev2["script"]["path"], evidence=ev2, scope={"scene": "N001"})
rg3 = gate.review_gate(P, "N001", [{"unit": {"id": "U001", "shots": "SC01-S010"}}])
assert rg3["canSubmit"] is False and rg3["units"][0]["level"] == "red", rg3

# 6) 08/09 不同版 -> UNITS_PROMPT_MISMATCH
approvals.append(P, "scene", "scene:N001", "pass",
                 path=ev2["script"]["path"], evidence=ev2, scope={"scene": "N001"})
old_parse = gate.vjobs.parse_units
gate.vjobs.parse_units = lambda project, scene: [{"id": "U999", "shots": "SC01-S999"}]
try:
    rgx = gate.review_gate(P, "N001", [{"unit": {"id": "U001", "shots": "SC01-S010"}}])
    assert rgx["canSubmit"] is False, rgx
    assert "UNITS_PROMPT_MISMATCH" in " ".join(r["code"] for r in rgx["reasons"]), rgx
finally:
    gate.vjobs.parse_units = old_parse

# 7) 同单元 running/queued -> DUPLICATE_ACTIVE
old_jobs = gate.vjobs.list_jobs
gate.vjobs.list_jobs = lambda project=None: [{"unit": "U001", "status": "running"}]
try:
    rg4 = gate.review_gate(P, "N001", [{"unit": {"id": "U001", "shots": "SC01-S010"}}])
    assert rg4["units"][0]["level"] == "red", rg4
    assert "DUPLICATE_ACTIVE" in " ".join(r["code"] for r in rg4["reasons"]), rg4
finally:
    gate.vjobs.list_jobs = old_jobs

# 8) 旧 target 写法 N001/SC01-S010 也能被 gate 读到
approvals.append(P, "shot", "N001/SC01-S010", "revise",
                 path=shot_ev["storyboard"]["path"], evidence=shot_ev)
assert gate.shot_state(P, "N001", "SC01-S010")["level"] == "red"

# 9) units/storyboard 变更不应把场次/镜头直接拖成 stale（决策 1/2）
approvals.append(P, "scene", "scene:N001", "pass",
                 path=ev2["script"]["path"], evidence=ev2, scope={"scene": "N001"})
approvals.append(P, "shot", "shot:N001/SC01-S010", "pass",
                 path=shot_ev["storyboard"]["path"], evidence=shot_ev,
                 scope={"scene": "N001", "shot": "SC01-S010"})
(P / "08-镜头规划/N001/units-v004.md").write_text(
    (P / "08-镜头规划/N001/units-v004.md").read_text(encoding="utf-8") + "\n<!-- units changed -->\n",
    encoding="utf-8")
assert gate.scene_state(P, "N001")["status"] == "pass", gate.scene_state(P, "N001")
assert gate.shot_state(P, "N001", "SC01-S010")["level"] == "green", gate.shot_state(P, "N001", "SC01-S010")

# 10) 09 的 sourceGenerationUnits 指向旧版：即使覆盖相同也必须阻断
import json as _json
p9 = P / "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v002.md"
block = {"schemaVersion": 1, "units": [{
    "id": "U001", "shotIds": ["SC01-S010"],
    "sourceGenerationUnits": "08-镜头规划/N001/units-v003.md",
    "sourceShotPlan": "08-镜头规划/N001/storyboard-v004.md"}]}
p9.write_text(p9.read_text(encoding="utf-8") + "\n```shotcall-units\n" +
             _json.dumps(block, ensure_ascii=False) + "\n```\n", encoding="utf-8")
rg5 = gate.review_gate(P, "N001", [{"unit": {"id": "U001", "shots": "SC01-S010"}}])
assert rg5["canSubmit"] is False, rg5
assert "UNITS_PROMPT_MISMATCH" in " ".join(r["code"] for r in rg5["reasons"]), rg5

# 11) 05 变更 -> 场次待复核；storyboard 变更 -> 镜头 stale
script = P / "05-正式剧本/screenplay-v001.md"
script.write_text(script.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")
assert gate.scene_state(P, "N001")["status"] == "pending", gate.scene_state(P, "N001")
sb = P / "08-镜头规划/N001/storyboard-v004.md"
sb.write_text(sb.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")
assert gate.shot_state(P, "N001", "SC01-S010")["level"] == "red", gate.shot_state(P, "N001", "SC01-S010")

print("gate-v2 ok")
