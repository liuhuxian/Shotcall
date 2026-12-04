# N001 实施决策记录（2026-12-03/04）

本记录补充 `docs/superpowers/specs/2026-12-03-director-console-design.md`；实现以设计 + 本记录为准。

1. **批 1 范围**：只做 P0-01/02/03 与 P1-01…P1-09；不做设计 §15 批 2 的 9 tab 重排/双视图动作白名单、旧 SH 借用 UI、挑片 pick gate、45 stale 批量重审、全局 10s 超时。
2. **场次证据**：05 剧本 sha + 08 acting sha；storyboard/units 记录版本但不单独让场次 stale。旧审批无 evidence 时判“待复核”，不静默升级。
3. **未审镜头**：黄灯放行（批次备注由 gate reason 提示）；`revise`/`hold` 红灯阻断；“采用/交付”仍应全绿（本批只做提交 gate）。
4. **旧 SH001**：不自动映射；首帧页只展示“旧档”；借用/指定目标镜未实现（批 2）。
5. **首帧**：生成/候选/采用/`vjobs.firstFrame` 统一 `SC01-S###`；真实 N001 仍有 AN03 待补，E2E 只绕过“补图/09 待补”，不绕过场次/镜头 gate。
6. **测试隔离**：临时项目 + `WORKBENCH_PROJECT` + `WORKBENCH_STATE=<临时项目>/制作运行` + `SHOTCALL_VJOBS_FILE/IMGJOBS_FILE` 临时；E2E 不碰真实 approvals/05/08/09；真实 GPU 0 条。
7. **运行中的 8790**：未重启；它仍运行 23:54 的旧 server 代码。新代码用随机端口临时 server 验证；真实页面要等人工重启后才代表新服务端。真实 N001 旧场次审批会显示“待复核”，需要导演重新审一次（不在本批写真实 approvals）。
8. **兼容**：`gate.review_gate` 在“没有当前 08 units”的旧项目上跳过新门禁，保留旧逐镜分支；N001 有 units-v004，完整启用新门禁。

## PM 验收后的修订（2026-12-04）

- 场次 stale 只由 05/acting 两个证据决定；units/storyboard 变更不会让场次待复核。镜头 stale 只由 storyboard 决定；units 变更由覆盖关系重算。`test_gate_v2` 新增证据范围回归。
- 场次卡的“已通过 x/y”和绿边改为读 `reviewState`，不再用旧 `approval` 记录；E2E 断言 1/8 → acting 变更后不再 1/8。
- 无当前 08 units 的旧项目仍跳过新单元门禁，但若已有场次审批且为 revise/pending，`review_gate` 仍返回 SCENE_* 阻断。
- `scenes.shot_details` 取当前确认 storyboard，而不是 `sorted(glob)[-1]`。
- 红色单元 checkbox 保持可点：用户需要能取消勾选红单元来“只提交绿/黄单元”；提交按钮由 gate 的 selected-units 结果控制。API 已测只勾 U001 可提交；E2E 未保留该 UI 正向断言（时序不稳定），列入测试缺口而不是假通过。

## 最终验收记录（2026-12-04 17:25）

- **PM 产品验收：通过（N001 批 1）**。剩余非阻断：`/api/reviews/export` 仍用全量 evidence 判 stale；镜头 pass 但缺 storyboard evidence 已改为 pending；P1-07 重复提交建议补 HTTP 断言（当前 gate 单测覆盖）。
- **QA 测试验收：通过**。`test_gate_v2` 24 断言、`test_scenes_v2` 6、`test_firstframe_v2` 4、`test_director_api` 22、`e2e_n001` 31、`test_all --fast` 57 通过/0 失败/2 跳过；连跑稳定。
- 隔离证据：临时项目 + fake + 随机端口；真实 05/07/08/09/00/制作运行快照 0 差异；8790 PID 2035910 未变；真实 GPU 生成 0 条。
- 已知缺口（不阻塞批 1）：09 缺 `shotcall-units`/source 字段时版本校验按旧格式放行；重复活动仅 mock；并发 gate / 后退恢复 / 旧 SH 不采用缺端到端强断言。
- **8790 仍是旧进程**：它不会运行新 server 代码；真实 N001 的旧场次审批显示“待复核”，需要人工重启 8790 后由导演重审一次。此动作不在本轮自动执行。
