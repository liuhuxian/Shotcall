# 导演工作台 N001 P0/P1 与自动化验收实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **本计划按用户硬约束执行：不 commit / 不 push / 不 reset / 不 checkout；不改 05/08/09 创作文件；不写真实 approvals；真实 GPU 最多 2 条 TEST（默认 0 条，只用 fake）。**

**Goal:** 按已批准设计完成导演台 P0/P1 修复与 N001 自动化验收，做到 P0 清零、测试全绿、临时项目 E2E 通过、刷新状态保留、无假绿色。

**Architecture:** 服务端新增单一 `gate.py` 证据/覆盖门禁；`approvals.py` 支持 evidence 多文件哈希；`scenes.py`/`firstframe.py` 统一 `SC01-S###` 与当前确认版 units；`server.py` 只做 API 编排。前端把 boot 从 legacy `/api/data` 解耦到 `/api/scenes` + `/api/overview`，URL 承载 `ep/scene/shot/tab`。**双视图/9 tab 重排是设计 §15 批 2，本批不实现**；本批只做 P0/P1 与 N001 自动化验收。

**Tech Stack:** Python 3.10+（stdlib http.server、unittest 风格脚本）、原生 JS 单页模板（`app/ui_src/template.html` + `app/build_ui.py`）、Playwright Core（本机 `~/.npm/_npx/*/node_modules/playwright-core`，不新增依赖）、临时项目 + fake 生成后端。

---

## 0. 全局护栏（每个任务都适用）

- **不 commit / 不 push / 不 reset / 不 checkout**。每个任务结束只改工作区文件，最终由用户决定提交。
- 改前必须 `read` 目标文件；不覆盖已有未提交改动。当前工作区已有 8 个未提交源文件（`artifacts.py`、`assetneeds.py`、`flow.py`、`server.py`、`test_asset_bump.py`、`test_backfill.py`、`ui_src/template.html`、`vjobs.py`），必须保留。
- 不写 `05-正式剧本/`、`08-镜头规划/N001/`、`09-镜头与视频提示词/视频提示词/N001/`。所有审批/首帧/生成写入只发生在临时项目。
- 真实 8790 只作只读复验；不重启。E2E 用随机端口和临时项目。
- 真实 GPU **默认 0 条**；如确需，最多 2 条 TEST，落 devtest，绝不进正式候选；超出立即停。
- TDD：每个任务先写失败测试，运行确认失败原因正确，再写最小实现，再跑全绿。没有测试证据不得宣称完成。
- 报告必须带命令、退出码、通过/失败数；不写“应该通过”。

## 1. 任务依赖与文件边界

```
Task 1 gate.py + approvals evidence
Task 2 scenes.py 版本/unit_details/stage/acting
Task 3 firstframe.py + vjobs firstFrame
Task 4 server.py API 编排 + gate 接线
Task 5 E2E harness + 失败的前端契约测试
Task 6 UI boot/context/URL（不重排 tab）
Task 7 UI 页面状态/gate/首帧/校验/错误
Task 8 全量回归 + PM/QA + verification
```

Task 1/2/3 可部分并行，但 Task 4 依赖 1/2/3；Task 6/7 依赖 4；Task 5 可在 4 后先写红。

## 2. 任务

### Task 1: GateEngine + approvals evidence

**Files:**
- Create: `app/gate.py`
- Create: `app/test_gate_v2.py`
- Modify: `app/approvals.py`（在 `state`/`append`/`summary` 增加 evidence）

**契约（唯一实现点）：**
- `gate.SHOT_RE = re.compile(r"^SC\d{2}-S\d{3}$")`
- `gate.current_units_path(project, scene)`：优先 artifact registry 的 `08 生成单元` + scope scene + `已确认-当前`；否则取 `units-vNNN.md` 最大版本；绝不取 `sorted()[0]`。
- `gate.current_storyboard_path` / `current_acting_path` 同理。
- `gate.valid_shot_ids(project, scene)`：从当前 storyboard 解析 `^### Shot (SC\d{2}-S\d{3})`。
- `gate.scene_evidence(project, scene)` 返回：
  ```json
  {"script":{"path":"05-正式剧本/screenplay-v001.md","sha256":"...","version":"v001"},
   "acting":{"path":"08-镜头规划/N001/acting-v004.md","sha256":"...","version":"v004"},
   "shotPlan":{"path":"08-镜头规划/N001/storyboard-v004.md","sha256":"...","version":"v004"},
   "units":{"path":"08-镜头规划/N001/units-v004.md","sha256":"...","version":"v004"}}
  ```
- `gate.shot_evidence(project, scene)` 返回 `storyboard` + `units` 两项。
- `gate.scene_state(project, scene)` 返回：
  ```json
  {"status":"pass|pending|revise|unreviewed","level":"green|amber|red",
   "block":false,"reason":"...","record":{...},"evidence":{...}}
  ```
  - 无记录 → `unreviewed/red/block=True`
  - `revise`/`hold` → `revise/red/block=True`
  - 有 pass 但 `st.stale`、缺 `evidence.script`/`evidence.acting`、或当前 sha 不匹配 → `pending/amber/block=True`（“待复核”）
  - 全部通过 → `pass/green/block=False`
- `gate.shot_state(project, scene, shot)`：
  - **target 兼容**：先查规范 `shot:N001/SC01-S050`，再查旧写法 `N001/SC01-S050`；新写入一律用 `shot:` 前缀。这样不会与旧账本/旧 UI 的 `N001/SH...` 混 key。
  - 无记录 → `unreviewed/amber/block=False`
  - `revise`/`hold` → `red/block=True`
  - `st.stale` → `stale/red/block=True`
  - pass 且有效 → `pass/green/block=False`
- `gate.unit_coverage(project, scene)`：从当前 units 表解析 `{unit, shots, frames, seconds, cut, source}`。
- `gate.review_gate(project, scene, units, allow_duplicate=False)`：
  - **先查场次**：`scene_state` 为 `unreviewed/revise/pending` 时，统一 reason `SCENE_<STATUS>`（red 或 amber+block）；场次不通过时所有单元 `level=red`/`ok=False`，不能靠“只勾某些单元”绕过。
  - 输入 units 可以是 `[{"unit":{"id":"U004","shots":"SC01-S050"}}]` 或 `[{"id":"U004","shots":"SC01-S050"}]`。
  - 校验“08 units 覆盖”与“09 单元覆盖”一致；不一致 reason `UNITS_PROMPT_MISMATCH`（red/block）。
  - 对每个单元覆盖的镜号查 `shot_state`；`revise/hold/stale` red/block；`unreviewed` amber 不 block。
  - 同单元已有 `vjobs.list_jobs(project=project)` 的 `queued/dispatched/running/starting` 时，reason `DUPLICATE_ACTIVE`（red/block，除非 `allow_duplicate=True`）。
  - 返回 `{ok, canSubmit, scene, reasons, units, warnings}`；`reasons` 每项含 `code/level/block/message`，镜头类带 `shot`，单元类带 `units`。
- `approvals.append(..., evidence=None)`：保存 `evidence` 字典；`approvals.state` 在 `path` 哈希之外，检查 `evidence.*.path` + `sha256`；任一文件缺失/改动 → `stale=True`，`reason` 指向 key。
- 旧记录无 `evidence` 不崩溃；`gate` 负责把它判为 `pending`，不是 `approvals.state` 直接判 stale。

- [ ] **Step 1: 写失败测试**

Create `app/test_gate_v2.py`。测试用 `tempfile.mkdtemp()` 建最小项目，写入：
`05-正式剧本/screenplay-v001.md`、`08-镜头规划/N001/acting-v004.md`、`storyboard-v004.md`、`units-v002.md`、`units-v004.md`、`09-.../N001/minimax-h3-v002.md`。核心断言：

```python
import tempfile
from pathlib import Path
import gate, approvals

P = Path(tempfile.mkdtemp(prefix="gate-v2-"))
(P/"05-正式剧本").mkdir(parents=True)
(P/"08-镜头规划/N001").mkdir(parents=True)
(P/"09-镜头与视频提示词/视频提示词/N001").mkdir(parents=True)
(P/"05-正式剧本/screenplay-v001.md").write_text("# script\n", encoding="utf-8")
(P/"08-镜头规划/N001/acting-v004.md").write_text("# acting\n", encoding="utf-8")
(P/"08-镜头规划/N001/storyboard-v004.md").write_text(
    "### Shot SC01-S010\n- Unit: U001\n\n### Shot SC01-S050\n- Unit: U004\n",
    encoding="utf-8")
(P/"08-镜头规划/N001/units-v004.md").write_text(
    "| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|\n"
    "| U001 | SC01-S010 | 0 → 1 | 24 | 1 | C01 | L01 | 无 | 无 | null | 无 |\n"
    "| U004 | SC01-S050 | 0 → 1 | 24 | 1 | C01 | L02 | 无 | 无 | null | 无 |\n",
    encoding="utf-8")
(P/"08-镜头规划/N001/units-v002.md").write_text(
    "| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|\n"
    "| U006 | SC01-S050 | 0 → 1 | 24 | 1 | C01 | L02 | 无 | 无 | null | 无 |\n",
    encoding="utf-8")
(P/"09-镜头与视频提示词/视频提示词/N001/minimax-h3-v002.md").write_text(
    "### U001｜1秒｜SC01-S010｜24帧\n```text\np1\n```\n"
    "### U004｜1秒｜SC01-S050｜24帧\n```text\np4\n```\n", encoding="utf-8")

# 1) units 必须取 v004
ev = gate.scene_evidence(P, "N001")
assert gate.current_units_path(P, "N001").name == "units-v004.md"
assert ev["units"]["version"] == "v004"

# 2) 场次证据：无记录 -> red；有 pass + 双证据 -> green；改 acting -> pending/block
assert gate.scene_state(P, "N001")["level"] == "red"
script = ev["script"]["path"]
rec = approvals.append(P, "scene", "scene:N001", "pass",
                       path=script, evidence=ev, scope={"scene": "N001"})
assert rec["evidence"]["acting"]["version"] == "v004"
assert gate.scene_state(P, "N001")["level"] == "green"
(P/"08-镜头规划/N001/acting-v004.md").write_text("# acting changed\n", encoding="utf-8")
assert gate.scene_state(P, "N001")["status"] == "pending"
assert gate.scene_state(P, "N001")["block"] is True

# 3) 镜头覆盖：S050 revise 只阻断 U004；未覆盖 U001 绿
shot_ev = gate.shot_evidence(P, "N001")
approvals.append(P, "shot", "shot:N001/SC01-S050", "revise",
                 path=shot_ev["storyboard"]["path"], evidence=shot_ev,
                 scope={"scene": "N001", "shot": "SC01-S050"})
rg = gate.review_gate(P, "N001", [{"unit": {"id": "U001", "shots": "SC01-S010"}},
                                  {"unit": {"id": "U004", "shots": "SC01-S050"}}])
by = {u["unit"]: u for u in rg["units"]}
assert by["U004"]["level"] == "red" and by["U004"]["ok"] is False
assert by["U001"]["level"] in ("green", "amber") and by["U001"]["ok"] is True
assert "SC01-S050" in " ".join(r["message"] for r in rg["reasons"])

# 4) hold 阻断；未审黄灯
approvals.append(P, "shot", "shot:N001/SC01-S050", "hold",
                 path=shot_ev["storyboard"]["path"], evidence=shot_ev)
assert gate.review_gate(P, "N001", [{"unit": {"id": "U004", "shots": "SC01-S050"}}])["units"][0]["level"] == "red"
# 去掉 U004 的 shot 记录（用新的空项目或换 S010）后，S010 未审应为 amber 且不 block
rg2 = gate.review_gate(P, "N001", [{"unit": {"id": "U001", "shots": "SC01-S010"}}])
assert rg2["units"][0]["level"] == "amber"
assert rg2["units"][0]["ok"] is True

# 5) 场次 revise 必须让所有单元红（P0-03 闭环）
approvals.append(P, "scene", "scene:N001", "revise", path=script, evidence=ev)
rg3 = gate.review_gate(P, "N001", [{"unit": {"id": "U001", "shots": "SC01-S010"}}])
assert rg3["canSubmit"] is False and rg3["units"][0]["level"] == "red"

# 6) 08/09 不同版 -> UNITS_PROMPT_MISMATCH
approvals.append(P, "scene", "scene:N001", "pass", path=script, evidence=ev)
old_parse = gate.vjobs.parse_units
gate.vjobs.parse_units = lambda project, scene: [{"id": "U999", "shots": "SC01-S999"}]
try:
    rgx = gate.review_gate(P, "N001", [{"unit": {"id": "U001", "shots": "SC01-S010"}}])
    assert rgx["canSubmit"] is False
    assert "UNITS_PROMPT_MISMATCH" in " ".join(r["code"] for r in rgx["reasons"])
finally:
    gate.vjobs.parse_units = old_parse

# 7) 同单元 running/queued -> DUPLICATE_ACTIVE
old_jobs = gate.vjobs.list_jobs
gate.vjobs.list_jobs = lambda project=None: [{"unit": "U001", "status": "running"}]
try:
    rg4 = gate.review_gate(P, "N001", [{"unit": {"id": "U001", "shots": "SC01-S010"}}])
    assert rg4["units"][0]["level"] == "red"
    assert "DUPLICATE_ACTIVE" in " ".join(r["code"] for r in rg4["reasons"])
finally:
    gate.vjobs.list_jobs = old_jobs

# 8) 旧 target 写法 N001/SC01-S010 也能被 gate 读到
approvals.append(P, "shot", "N001/SC01-S010", "revise",
                 path=shot_ev["storyboard"]["path"], evidence=shot_ev)
assert gate.shot_state(P, "N001", "SC01-S010")["level"] == "red"
print("gate-v2 ok")
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_gate_v2.py
```
Expected: `ModuleNotFoundError: No module named 'gate'` 或 `AttributeError`；不是断言失败。

- [ ] **Step 3: 实现 `app/gate.py` + `approvals.py`**

`gate.py` 至少实现上面契约；`approvals.py` 增加：
```python
def _evidence_state(project, evidence):
    if not isinstance(evidence, dict):
        return False, "无 evidence"
    for key, item in evidence.items():
        if not isinstance(item, dict):
            return True, f"evidence.{key} 非对象"
        rel = item.get("path")
        want = item.get("sha256")
        if not isinstance(rel, str) or not rel:
            return True, f"evidence.{key} 缺 path"
        full = _resolve_rel(project, rel)
        if full is None or not full.is_file():
            return True, f"evidence.{key} 文件不存在"
        now = _sha256_file(full)
        if want and now != want:
            return True, f"evidence.{key} 已改动"
    return False, "有效"
```
`state()` 在 path 哈希后检查 evidence；`append()` 接受 `evidence` 并写入记录；`summary()` 对 evidence stale 也计入。

- [ ] **Step 4: 重跑测试**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_gate_v2.py
```
Expected: `gate-v2 ok`，退出 0。

---

### Task 2: units 当前版 + `unit_details` + 场次 stage/acting

**Files:**
- Modify: `app/scenes.py`
- Create: `app/test_scenes_v2.py`

- [ ] **Step 1: 写失败测试**

`app/test_scenes_v2.py` 使用真实 N001 只读（不写），路径可用环境变量覆盖，避免写死：
```python
import os
from pathlib import Path
import scenes
P = Path(os.environ.get("SHOTCALL_REAL_PROJECT", "/users/huxian/short_v/有谁共鸣2"))
if not (P / "08-镜头规划/N001").is_dir():
    print("scenes-v2 skip: no N001"); raise SystemExit(0)
d = scenes.unit_details(P, "N001")
assert d["source"] == scenes._latest_units_path(P, "N001").name, d["source"]
assert len(d["units"]) == 5, len(d["units"])
by = {u["id"]: u for u in d["units"]}
assert by["U005"]["shots"] == "SC01-S065；SC01-S070"
shots = {s["id"]: s for s in scenes.shot_details(P, "N001")}
assert shots["SC01-S065"]["unit"] == "U005"
b = scenes.build(P)["scenes"]
n1 = next(s for s in b if s["id"] == "N001")
assert n1["acting"]["version"].startswith("v"), n1.get("acting")
expected_stage = 3 if n1.get("videos") else 2
assert n1["stage"] == expected_stage, n1["stage"]
print("scenes-v2 ok")
```

- [ ] **Step 2: 运行确认失败**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_scenes_v2.py
```
Expected: `AttributeError: module 'scenes' has no attribute 'unit_details'` 或 U006/stage 断言失败。

- [ ] **Step 3: 实现**

`scenes.py`：
- 把 `_units_rows` 的文件选择改为 `gate.current_units_path`（lazy import，避免顶层循环）或本地 `_latest_units_path`；**绝不** `sorted(glob)[0]`。
- 新增 `unit_details(project, scene)`：
  ```python
  def unit_details(project, scene):
      import vjobs
      f = _latest_units_path(project, scene)
      rows, U = _units_rows(project, scene)
      ops = {u["id"]: u for u in vjobs.parse_units(project, scene)}
      jobs = vjobs.list_jobs(project=project)
      out = []
      for r in rows:
          uid = U.cell(r, "单元").strip()
          shots = U.cell(r, "内部镜号").strip()
          secs = U.cell(r, "时长").strip()
          try: secs = float(secs)
          except Exception: secs = None
          frames = U.cell(r, "帧数").strip()
          op = ops.get(uid) or {}
          done = len(list((project / "09-镜头与视频提示词/生成结果" / scene / uid).glob("*.mp4")))
          running = any(j.get("unit") == uid and j.get("status") in
                        ("queued","dispatched","running","starting") for j in jobs)
          out.append({"id": uid, "shots": shots, "seconds": secs,
                      "frames": frames, "cut": U.cell(r, "切点").strip(),
                      "inner": shots, "refs": op.get("refs") or [],
                      "audios": op.get("audios") or [], "chainFrom": op.get("chainFrom"),
                      "zh": op.get("zh") or "", "done": done, "running": running})
      return {"scene": scene, "source": f.name if f else "", "units": out}
  ```
- `build` 增加 `acting`：
  ```python
  act = _current_acting(project, s["id"])
  s["acting"] = act  # {"path","version","status"} or None
  if st["videos"]: s["stage"] = 3
  elif st["planned"]: s["stage"] = 2
  elif act: s["stage"] = 1
  else: s["stage"] = 0
  ```
  UI 的 `STAGE_STEPS` 0-based 本来就匹配 0–3，不再用 1/3/4。

- [ ] **Step 4: 重跑测试**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_scenes_v2.py
```
Expected: `scenes-v2 ok`。

---

### Task 3: 首帧统一 `SC01-S###`

**Files:**
- Modify: `app/firstframe.py`
- Modify: `app/vjobs.py`
- Create: `app/test_firstframe_v2.py`

- [ ] **Step 1: 写失败测试**

`test_firstframe_v2.py` 用临时项目，不碰真实；先设 `SHOTCALL_VJOBS_FILE` 再导入：
```python
import os, tempfile
from pathlib import Path
from unittest import mock
_tmp = Path(tempfile.mkdtemp(prefix="ff-v2-"))
os.environ["SHOTCALL_VJOBS_FILE"] = str(_tmp / "vjobs.json")
import firstframe, vjobs
P = _tmp
(P/"制作运行/首帧候选/N001/SC01-S010").mkdir(parents=True)
(P/"制作运行/首帧候选/N001/SH001").mkdir(parents=True)
(P/"制作运行/首帧候选/N001/SC01-S010/a.png").write_bytes(b"x")
(P/"制作运行/首帧候选/N001/SH001/old.png").write_bytes(b"y")
firstframe.store.state_dir = lambda p: p / "制作运行"
rec = firstframe.adopt(P, "N001", "SC01-S010", "制作运行/首帧候选/N001/SC01-S010/a.png")
assert rec["shot"] == "SC01-S010"
assert firstframe.first_for_unit(P, "N001", "SC01-S010") == rec["file"]
# P0-01 生产链路：vjobs.submit 必须把 adopted 首帧写进 job.firstFrame
unit = {"id": "U001", "shots": "SC01-S010", "seconds": 1, "prompt": "p",
        "refs": [], "source": "x.md"}
with mock.patch.object(vjobs.sched, "submit"):
    out = vjobs.submit(P, "N001", [{"unit": unit, "count": 1}], seed=1, steps=6)
job = vjobs._jobs[out["jobs"][0]]
assert job.get("firstFrame") == rec["file"], job.get("firstFrame")
print("firstframe-v2 ok")
```
另加：`firstframe.first_for_unit(P,"N001","SC01-S065；SC01-S070")` 能取；`shots_payload` 对真实 N001 返回 7 镜且 `legacyCandidates` 至少 3 条（只读真实目录）。
（如果 `shots_payload` 需要 storyboard，临时项目也复制真实 N001 08/09；测试可只测 `first_for_unit`/`adopt`，`legacyCandidates` 另用真实只读。）

- [ ] **Step 2: 运行确认失败**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_firstframe_v2.py
```
Expected: `first_for_unit` 返回 None（因为只认 SH）或 `adopt` 后取不到。

- [ ] **Step 3: 实现**

`firstframe.py`：
- `first_for_unit`: `ids = re.findall(r"SC\d{2}-S\d{3}|SH\d{3}", shots or "")`；先查原 ID，查不到再尝试旧的 SH 兼容（不自动换算）。
- `shots_payload`: 增加 `legacyCandidates`：
  ```python
  legacy = []
  root = candidate_root(project) / scene
  if root.is_dir():
      for d in sorted(root.glob("SH[0-9][0-9][0-9]")):
          for f in sorted(d.glob("*")):
              if f.suffix.lower() in (".png",".jpg",".jpeg",".webp"):
                  legacy.append({"shot": d.name, "file": str(f.relative_to(project)),
                                 "name": f.name, "mtime": int(f.stat().st_mtime)})
  return {"scene": scene, "place": ..., "shots": out, "legacyCandidates": legacy}
  ```
- `adopt` 不改；调用方传 `SC`。
`vjobs.py`：把 `re.findall(r"SH\d{3}", ...)` 改为 `re.findall(r"SC\d{2}-S\d{3}|SH\d{3}", ...)`；保留旧 SH 兼容。

- [ ] **Step 4: 重跑测试**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_firstframe_v2.py
```
Expected: `firstframe-v2 ok`。

---

### Task 4: server API 编排 + gate 接线

**Files:**
- Modify: `app/server.py`
- Create: `app/test_director_api.py`

- [ ] **Step 1: 写失败测试**

`test_director_api.py` 使用临时项目（复制 N001 05/08/09；07 可只建绑定表）启动 `ThreadingHTTPServer`。**导入 server 前**必须先设置隔离环境，否则会读/写真实 `app/run` 或真实 approvals：

```python
import os
from pathlib import Path
P = Path(tempfile.mkdtemp(prefix="n001-api-"))
os.environ["WORKBENCH_PROJECT"] = str(P)
os.environ["WORKBENCH_STATE"] = str(P / "制作运行")
os.environ["SHOTCALL_VJOBS_FILE"] = str(P / "run/vjobs.json")
os.environ["SHOTCALL_IMGJOBS_FILE"] = str(P / "run/imgjobs.json")
os.environ["SHOTCALL_NO_BACKGROUND"] = "1"
os.environ["SHOTCALL_AGENT_AUTORUN"] = "0"
import server
server.PROJECT = P
# 任何没被 gate 拦住的提交都必须让测试失败，绝不能碰 8188/GPU
def _no_submit(*a, **k):
    raise AssertionError("gate 未拦住，测试禁止真实提交")
server.vjobs.submit = _no_submit
server.imgjobs.submit_batch = lambda *a, **k: {"jobs": ["TEST-FF"], "batch": "TEST-FF"}
```

fixture 必须先给 09 提示词建 file pass，否则 `/api/gen/submit` 会先报“提示词未确认”而不是镜头门禁：

```python
prompt_rel = "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v002.md"
approvals.append(P, "file", prompt_rel, "pass", path=prompt_rel)
```

测试：
1. `GET /api/scenes` 的 N001 `reviewState` 存在且 `acting.version == "v004"`。
2. `GET /api/scenes/units?scene=N001` 返回 200、5 单元、U005 覆盖 S065/S070。
3. `GET /api/scene/review-evidence?scene=N001` 含 script/acting/shotPlan/units。
4. `POST /api/approval` `kind=scene` 只传路径 → 记录自动带 evidence；`GET /api/scenes` 变 pass。
5. `POST /api/approval` `kind=shot` target `shot:N001/SC01-S050` verdict `revise` → `GET /api/gate/status?scene=N001` 中 U004 red/block，U001 不红；再 POST 场次 `revise` → 所有单元 red，`GET /api/gate/status` 的 `scene.status == "revise"`。
6. `POST /api/gen/submit` 选中 U004 → 400 且错误串包含 `SC01-S050` 和 `U004`；场次 `revise` 时提交 U001 → 400 且错误串包含 `N001`/场次。
7. 场次改回 pass + 只提交 U001（U004 不选）→ 200；为此把 `server.vjobs.submit` 换成 fake（`assert` 只允许 U001），不碰 GPU。
8. 提示词文件改一字节后，提交 U001 → 400 且错误串含“提示词/已失效”；恢复文件/重签后再继续。
9. `POST /api/firstframe/generate` `shot=SC01-S010` → 通过参数校验（可被后续 preflight 阻断，但不再是 `scene/shot 非法`）；`shot=SH001` → 400。
10. `GET /api/gate/status?scene=N001&units=U001` 在只勾 U001 时 `canSubmit=true`，并返回 U001 的 amber（未审黄灯）。

- [ ] **Step 2: 运行确认失败**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_director_api.py
```
Expected: `/api/gate/status` 404、`reviewState` 缺失、firstframe 400 等。

- [ ] **Step 3: 实现 server 接线**

- `import gate`。
- `_generation_gate`：在现有 08/提示词/资产检查后追加：
  ```python
  rg = gate.review_gate(PROJECT, scene, units)
  for r in rg["reasons"]:
      if r.get("block"):
          missing.append(r["message"])
  result["review"] = rg
  ```
  删除/跳过旧的 `else` 逐镜分支，避免两套逻辑。
- `POST /api/gen/submit` 在 gate 失败时 400；现有 `_generation_gate` 调用已覆盖。
- `GET /api/gate/status?scene=N001&units=U001,U002`：
  ```python
  want = [x for x in (q.get("units", [""])[0] or "").split(",") if x]
  units = [{"unit": {"id": u["id"], "shots": u.get("shots") or ""}}
           for u in vjobs.parse_units(PROJECT, scene)
           if not want or u["id"] in want]
  rg = gate.review_gate(PROJECT, scene, units)
  ```
  这样 UI 可以只对“已勾选单元”取 gate，避免一个未勾选的红单元把整页按钮永久禁用。
- `GET /api/scene/review-evidence` → `gate.scene_evidence`。
- `/api/scenes`：`sc["reviewState"] = gate.scene_state(PROJECT, sc["id"])`；`sc["acting"]` 已由 Task 2 提供。
- `/api/scenes/shots`：`x["reviewState"] = gate.shot_state(PROJECT, sid, x["id"])`。
- `/api/scenes/units` 已由 Task 2 修复。
- `/api/approval`：`kind=scene`/`shot` 且 body 无 evidence 时自动：
  ```python
  ev = body.get("evidence")
  if kind == "scene" and not ev:
      ev = gate.scene_evidence(PROJECT, str((body.get("scope") or {}).get("scene") or "N001"))
      rel = ev["script"]["path"]
  elif kind == "shot" and not ev:
      scene = str((body.get("scope") or {}).get("scene") or "N001")
      ev = gate.shot_evidence(PROJECT, scene)
      rel = ev["storyboard"]["path"]
  ```
  把 `evidence=ev` 传给 `approvals.append`。
- `/api/firstframe/generate` 与 `/adopt`：用 `gate.valid_shot_ids(PROJECT, scene)` 校验；错误信息带可用示例；不再用 `SH\d{3}` 正则。

- [ ] **Step 4: 重跑测试**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_director_api.py
```
Expected: 全部通过。

---

### Task 5: E2E harness + 失败的前端契约测试

**Files:**
- Create: `app/e2e_n001.py`
- Create: `app/e2e_n001.js`
- Create: `app/test_e2e_n001.py`（可选：直接 `python3 app/e2e_n001.py`）

**目标**：临时项目 + fake `imgjobs.submit_batch` + Playwright；真实项目快照只读；**不测双视图/9 tab 重排**（批 2）。

- [ ] **Step 1: 写 fixture + 启动临时 server**

`e2e_n001.py`：
- 在 `tempfile.mkdtemp(prefix="n001-e2e-")` 建 `project/`。
- 复制真实 `05-正式剧本`、`08-镜头规划/N001`、`09-镜头与视频提示词/视频提示词/N001`、`00-项目管理/artifact-state.json`、`07-图像资产/assets-v040.md`、`07-图像资产/资产绑定`；`07-图像资产/候选图片` 与 `角色音色` 用 `os.symlink` 指向真实目录（只读）；`制作运行` 新建空目录。
- **隔离环境必须在 `import server` 前设置**：
  ```python
  os.environ["WORKBENCH_PROJECT"] = str(P)
  os.environ["WORKBENCH_STATE"] = str(P / "制作运行")   # 与 candidate_root 一致
  os.environ["SHOTCALL_VJOBS_FILE"] = str(P / "run/vjobs.json")
  os.environ["SHOTCALL_IMGJOBS_FILE"] = str(P / "run/imgjobs.json")
  os.environ["SHOTCALL_NO_BACKGROUND"] = "1"
  os.environ["SHOTCALL_AGENT_AUTORUN"] = "0"
  import server
  ```
- 在临时项目里先建 09 提示词的 file pass：
  ```python
  rel = "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v002.md"
  approvals.append(P, "file", rel, "pass", path=rel)
  ```
  否则 gate 会先卡“提示词未确认”，E2E 测不到镜头/场次门禁。
- 再建 N001 场次 pass（带 05+08 evidence），否则所有单元被场次门禁红住：
  ```python
  import gate
  ev = gate.scene_evidence(P, "N001")
  approvals.append(P, "scene", "scene:N001", "pass", path=ev["script"]["path"],
                   evidence=ev, scope={"scene": "N001"})
  ```
  镜头默认保持未审（黄灯），E2E 再按用例写 revise/pass。
- monkeypatch `server.imgjobs.submit_batch`：在临时项目 `P/"制作运行/首帧候选/N001/SC01-S010"` 写一张 1x1 PNG，返回 `{"jobs":["TEST-FF-1"],"batch":"TEST-FF"}`。**不调 8188/GPU。**
- monkeypatch `server.vjobs.submit`：返回 `{"jobs":["TEST-VID-1"],"batch":"TEST-VID"}`；用 `firstframe.first_for_unit(P,"N001","SC01-S010")` 取 adopted 文件写进 fake job 的 `firstFrame`。该 fake 只用于 UI 正向路径；**生产 `vjobs.submit` 的 firstFrame 由 Task 3 的单元测试证明**。
- 用 `ThreadingHTTPServer(("127.0.0.1",0), server.Handler)` 启动，打印 `PORT=...`。
- 快照真实项目 `05/07/08/09` + `00-项目管理/artifact-state.json` + `制作运行/approvals.jsonl`、`decisions.jsonl`、`首帧采用.jsonl`、`首帧候选/`、`09-.../生成结果/`；测试结束比对，任何变化即失败。
- 运行 Node：
  ```python
  env = dict(os.environ, BASE_URL=f"http://127.0.0.1:{port}",
             PW_CORE=find_playwright_core(), PW_CHROMIUM=find_chromium())
  subprocess.run(["node", "app/e2e_n001.js"], check=True, env=env)
  ```

- [ ] **Step 2: 写 Playwright 测试（先红）**

`e2e_n001.js` 测试：
1. 首次加载：`location.search` 含 `scene=N001&tab=scenes`；正文含 N001；N001 进度含“已拆镜”，不含“已出片”。
2. 生成台：切 S050 revise 后 U004 红；取消勾选 U004、只勾 U001 → 提交按钮可用并返回 200（fake）；`/api/gate/status?scene=N001&units=U001` 为 `canSubmit=true`。
3. 场景 acting 变更（Python 写文件后再 reload）→ 场次“待复核”，生成台提交 disabled（即使只勾 U001）。
4. 刷新/后退：镜头页 URL 含 `tab=shots&shot=SC01-S050`；reload 后仍在该页/镜；`goBack` 仍在本应用。
5. `/api/gen/units?scene=N002` 失败拦截 → 显示错误/空态，不出现 U001。
6. `/api/scenes` 失败拦截 → 启动错误面板，正文含“无法读取”/“重试”。
7. 校验页进入后 `/api/skills/status` 被请求，且不再永久“读取中…”。
8. 首帧：首帧页点“出首帧” → fake 候选出现；点“采用” → 已采用；Python 断言 `firstframe.first_for_unit(P,"N001","SC01-S010")` 指向该文件。
9. 旧 SH001：首帧页显示“旧档”至少 1 条，不自动采用（借用/映射是批 2，未完成项）。

- [ ] **Step 3: 运行确认红**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/e2e_n001.py
```
Expected: 前端断言失败（当前 boot 不写 URL、tab=stages、无 gate）。记录失败输出。

---

### Task 6: UI boot / context / URL（不重排 tab）

**Files:**
- Modify: `app/build_ui.py`（替换 `BOOT` 字符串、state 默认替换）
- Modify: `app/ui_src/template.html`（`state`、`go`、`render`、header/ctxbar、`sEpSel` 兼容）
- Build: `python3 app/build_ui.py`（写 `app/ui/index.html`，gitignore）

**范围**：只恢复 `ep/scene/shot/tab`；**不改现有 9 tab 结构，不引入 mode/双视图**，避免批 1 范围膨胀。

- [ ] **Step 1: 把 boot 从 `/api/data` 解耦**

`build_ui.py` 的新 `BOOT`：
```js
let D={episode:null,episodes:[],scenes:[],shots:[],decisions:[],selections:[],files:{},empty:false},
    IMG={}, S={scenes:0,shots:0,totalDur:0,brokenOcc:0,assetFiles:0};
const TAB_SET=["stages","scenes","assets","shots","gen","first","backend","pending","verify"];
function readURL(){ const u=new URL(location.href); return {
  tab:u.searchParams.get("tab"), ep:u.searchParams.get("ep"),
  scene:u.searchParams.get("scene"), shot:u.searchParams.get("shot")}; }
function writeURL(push){
  const u=new URL(location.href);
  const q={ep:state.ep,scene:state.scene,tab:state.tab};
  if(state.shot) q.shot=state.shot;
  for(const [k,v] of Object.entries(q)){ if(v) u.searchParams.set(k,v); else u.searchParams.delete(k); }
  history[push?"pushState":"replaceState"]({}, "", u);
}
const loadBoot=async()=>{
  const [sc,ov] = await Promise.all([
    fetch('/api/scenes').then(r=>{if(!r.ok)throw new Error('scenes HTTP '+r.status);return r.json()}),
    fetch('/api/overview').then(r=>r.json()).catch(()=>null),
  ]);
  const scenes=sc.scenes||[];
  if(!scenes.length) throw new Error('项目没有可读场次（/api/scenes 为空）');
  S={...S, scenes:scenes.length, shots:ov?ov.shots:0, totalDur:ov?ov.scenes.totalSeconds:0,
     brokenOcc:0, assetFiles:ov?(ov.assets||{}).total||0:0};
  const u=readURL(); const first=scenes[0];
  const scene=scenes.some(x=>x.id===u.scene)?u.scene:first.id;
  const row=scenes.find(x=>x.id===scene)||first;
  state.ep=u.ep||row.episode||first.episode;
  state.scene=scene;
  state.shot=u.shot||null;
  state.tab=TAB_SET.includes(u.tab)?u.tab:"scenes";
  state.epOpen=false;
  D={episode:state.ep, episodes:[], scenes:[], shots:[], decisions:[], selections:[], files:{}, empty:false};
  writeURL(false);
  render();
};
const BOOT=async()=>{
  try{ await loadBoot(); }
  catch(e){ window.__BOOT_ERROR=String(e&&e.message||e); render(); return; }
  if(!TICK) TICK=setInterval(pollTick,3000);
};
```
- `state` 默认 `tab:"scenes"`, `ep:"E001"`, `scene:null`, `shot:null`；`go()` 每次 `writeURL(true)`；`window.addEventListener("popstate", ...)` 重读 URL 并 render。
- `render()` 开头若 `window.__BOOT_ERROR` 渲染全页错误面板（“无法读取项目数据”、错误、重试 `location.reload()`），不白屏；否则正常。
- 新增 `<div id="ctxbar"></div>`（在 `nav` 后），`render()` 里 `paint("#ctxbar", ctxbarHtml())`；ctxbar 显示“项目 · E001 · N001 · SC01-S010”，不做模式切换。
- `sEpSel` 无 `D.episodes` 时保留“E001–E003 · 本期”，但 ctxbar 显示真实 `state.ep`。
- 不改 `nav()` 的 9 项；不改 `TAB_LABEL`；不加 picks/mode。

- [ ] **Step 2: 构建并跑 E2E 的第一条**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/build_ui.py && python3 app/e2e_n001.py
```
Expected: 首次加载 URL/N001 断言通过；后续 gate/错误/首帧断言仍红（Task 7 再修）。

### Task 7: UI 页面状态 + gate + 首帧 + 校验 + 错误

**Files:**
- Modify: `app/ui_src/template.html`
- Rebuild: `python3 app/build_ui.py`
- Tests: `app/e2e_n001.js` 全绿

- [ ] **Step 1: 场次/镜头 reviewState**

- `sScenes`：
  - `const rs = x.reviewState || x.approval || {}`；badge：`pass→通过`、`pending→待复核`（黄）、`revise→需修改`（红）、`unreviewed→未审`。
  - “表演”列用 `x.acting`：`{version}` 显示 `表演 v004`，无则 `—`。
  - 进度文案用 `STAGE_STEPS[x.stage]`（0–3），N001 planned/videos=0 → “已拆镜”。
  - 保留现有审批按钮（本批不做模式权限白名单；双视图在批 2）。
- `sShots`：
  - 用 `x.reviewState` 替代 `x.approval` 判断 badge。
  - `approveShot` 的 target 改为规范写法 `shot:` + scene + `/` + shot；`path` 用 storyboard，服务器自动补 evidence；旧 `N001/SH...` 记录只读兼容。
  - 单元列来自 Task 2 `unit_details` 后自然变 U005。
- `reviewBadge` 增加 `pending`/`unreviewed` 三态；`shotBadge` 同。

- [ ] **Step 2: 生成台 gate**

- `let GEN={...,gate:null,gateErr:null}`。
- `loadGate(scene, ids)` fetch `/api/gate/status?scene=...&units=` + 勾选单元；`loadGen` 成功后调用；**`genUnitRow` 的 checkbox onchange 也要调用 `loadGate`**；失败设 `GEN.gateErr`。
- `sGen` 顶部显示 gate panel：
  - `canSubmit=false` 时列 `reasons`（红/黄），按钮 disabled。
  - 每个单元行显示 `GEN.gate.units[u.id]` 的 level/reasons；红色单元 checkbox disabled（`genUnitRow` 的 `picked` 逻辑）。
  - 提交按钮：`disabled` 当 `!GEN.gate?.canSubmit`；`gate` 只按当前勾选单元计算，因此“只勾 U001”可提交，U004 红不会拖死其它单元。
  - 切换 N002 或接口失败时，`GEN.gate` 必须同步清空，不能拿 N001 的 gate 结果。
- `loadGen` catch：`GEN.units=[]; GEN.results=[]; GEN.jobs=[]; GEN.gate=null; GEN.loaded=true; GEN.error=String(e)`；`sGen` 检测 `GEN.error` → 错误面板 + 重试，绝不显示上一场。
- `submitGen` 收到 400 时展示完整错误；不吞。
- 重复提交由服务端 `DUPLICATE_ACTIVE` 兜底；UI 显示 gate reason。

- [ ] **Step 3: 首帧**

- `sFirst` 用 `FF.data.legacyCandidates` 在底部渲染 `<details><summary>旧档（未归属）N 张</summary>...`；**只展示，不自动采用**。借用/指定目标镜的交互是批 2，未完成项。
- “出首帧”“采用”按钮保留现状（本批不做模式权限白名单）；采用写 SC 记录。
- `ffGenerate` 的 `shot` 是 `SC01-S###`；服务器已校验。成功后 5s 刷新候选。
- `loadFirst` error → `sFirst` 显示错误面板 + 重试，不显示空态。

- [ ] **Step 4: 校验/启动/其它错误态**

- `sVerify` 进入时若 `!SKILLS.data && !SKILLS.loading` 触发 `loadSkills()`；失败显示错误+重试，不再永久“读取中…”。
- `render()` 开头若 `window.__BOOT_ERROR` → 渲染全页错误面板（“无法读取项目数据”、错误、重试 `location.reload()`），不白屏。
- `sBackend` 失败显示“读取算力失败 + 重试”，不再无限重试；`loadBackend` 保留最后一次成功数据并标注过期。
- `sFirst`/`sGen` 的 loading 用明确的“读取…”，错误用面板，不用 toast 单通道。

- [ ] **Step 5: 构建 + E2E 全绿**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/build_ui.py && python3 app/e2e_n001.py
```
Expected: `e2e n001 ok`，退出 0。

---

### Task 8: 全量回归 + 验收

**Files:**
- Modify: `app/test_all.py`（把新测试加入子测试列表；不改真实项目）
- Optional: `app/test_gate.py` / `app/test_firstframe.py` 增加 SC 用例，保留 SH 兼容

- [ ] **Step 1: 加新测试到 test_all 子进程列表**

在 `app/test_all.py` 的列表中加入 `test_gate_v2.py`、`test_scenes_v2.py`、`test_firstframe_v2.py`、`test_director_api.py`、`e2e_n001.py`（最后一项可作为独立命令，不一定要进 test_all；至少前四项）。

- [ ] **Step 2: 跑分层测试**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_gate_v2.py
cd /users/huxian/gen_v/Shotcall && python3 app/test_scenes_v2.py
cd /users/huxian/gen_v/Shotcall && python3 app/test_firstframe_v2.py
cd /users/huxian/gen_v/Shotcall && python3 app/test_director_api.py
cd /users/huxian/gen_v/Shotcall && python3 app/e2e_n001.py
```
Expected: 每条退出 0；记录输出。

- [ ] **Step 3: 现有回归**

```bash
cd /users/huxian/gen_v/Shotcall && python3 app/test_all.py --fast
```
Expected: 0 failures；若 `test_all` 仍对真实项目做旧断言，记录哪些是本轮外的既有失败，不得用“全绿”掩盖。

- [ ] **Step 4: 真实项目只读复验**

- 用 `curl` GET `/api/scenes`、`/api/gate/status?scene=N001`、`/api/firstframe/shots?scene=N001`，记录 N001 当前 gate（应显示场次待复核/镜头未审等真实状态，不假绿）。
- 对真实项目 `05/07/08/09` + `制作运行/approvals.jsonl`、`decisions.jsonl`、`首帧采用.jsonl` 做 before/after sha 快照，断言审计前后不变。
- 不重启 8790；记录 PID 与队列数不变。

- [ ] **Step 5: PM/QA 验收**

- 派 PM 只读验收：产品验收 3 条 + 范围冻结 + 是否有假绿色。
- 派 QA 只读验收：复跑测试、检查证据、检查真实项目零写入、检查 GPU 0/≤2。
- 汇总后 `update_goal complete`（仅在全部证据齐全时）。

---

## 3. 决策记录（实现期假设，不阻塞）

1. 场次证据 = 05 剧本 sha + 08 acting sha；storyboard/units 记录版本但不单独 stale（评审包默认 1）。
2. 未审镜头黄灯放行；`revise/hold` 红；采用/交付才全绿（评审包默认 2）。
3. 旧 SH001 不自动映射；本批只做“旧档可见、不自动采用”；人工借用/指定目标镜属于批 2（未完成项），不阻塞 P0-01。
4. 双视图/动作白名单/9 tab 重排属于设计 §15 批 2，本批不实现；首帧生成与采用都保留在当前页，P0-01 只修 SC 链路。
5. E2E 临时项目 + fake，真实 8790 只读；真实 GPU 默认 0 条（评审包默认 5）。
6. 批 1 只做 P0/P1 + N001 核心；批 2 未完成项：9 tab 重排/双视图、旧 SH 人工借用/映射 UI、挑片 pick gate、45 stale 重审计划。最终报告必须单列，不勾选为完成。

### 批 2 未完成项（明确不做）

- 9 tab 重排为导演/制作双视图与动作白名单；
- 旧 SH001 借用/指定目标镜 UI（本批只展示旧档）；
- 挑片 `kind=pick` gate；
- 45 个 live stale target 的批量重审计划；
- 全局 loading 骨架/10s 超时统一（P2）。

## 4. 验收清单（最终报告必须逐项给证据）

- [ ] P0-01 首帧 SC 生成/候选/采用/`firstFrame` 全链路。
- [ ] P0-02 镜头 `revise/hold` 按当前 units 覆盖阻断；未覆盖单元仍可；服务端 400 点名。
- [ ] P0-03 场次证据 05+08；acting 变 → 待复核并阻断；场次 revise → 阻断。
- [ ] P1-01 stage 文案；P1-02 按单元 5 单元；P1-03 U005 两页一致；P1-04 刷新/后退 URL；P1-05 校验 skills；P1-06 切场失败不串数据；P1-07 重复提交拦截；P1-08 启动错误面板；P1-09 acting 可见。
- [ ] 测试全绿（命令 + 输出 + 退出码）。
- [ ] 临时项目 E2E 全绿；真实项目 05/07/08/09 + approvals 零写入；8790 未重启。
- [ ] 真实 GPU 0 条（≤2 限制未触发）。
- [ ] 未 commit/push。

## 5. 计划评审批次记录

- PM 计划评审：需修改 → 已收窄批 1（移除 9 tab/双视图/挑片/旧 SH 借用 UI）；P0-03 已补进 `review_gate` 与 API 400 用例；补“只勾 U001 提交 200”和 `DUPLICATE_ACTIVE`；夹具/快照补 00、制作运行/首帧候选、09 生成结果。
- QA 计划评审：需修改 → 已修正 shot target 规范 `shot:N001/SC01-S###` 并兼容旧 `N001/...`；Task 4 导入 server 前设 `WORKBENCH_*`/`SHOTCALL_*` 并 stub 提交；Task 5 `WORKBENCH_STATE` 指向临时项目/制作运行；Task 3 用生产 `vjobs.submit` 证明 `job.firstFrame`，不再用 E2E fake 自证；补 prompt stale、场景 revise、08/09 不同版、units 旧版、重复活动、只勾绿单元。
