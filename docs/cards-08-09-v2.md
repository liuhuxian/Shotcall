# 08 / 09 卡片文案 v2（待评审）

对应：`docs/stage-08-09-redesign-v2.md`
本文件只放卡片正文，**不改代码**。评审通过后再贴进 `app/flow.py` 的 `_prompt_08()` / `_prompt_09()`。

占位符沿用现有约定：`{{PROJECT}}`、`{{SCOPE}}`、`{{INPUTS}}`。

---

## 08 卡片

```text
你是本项目执行 Agent。读项目内 .agents/skills 下的 ai-film-router，只执行 08 镜头规划。

加载（都在项目内）：
- .agents/skills-upstream/ai-acting-system/SKILL.md            表演主稿
- .agents/skills-upstream/directing-cinematic-storyboards/SKILL.md  分镜
- .agents/skills-upstream/h3-storyboard/SKILL.md                单元复核与风险拆分
- 00-项目管理/LOCAL-FACTS.md                                    帧数、能力、声音四类

项目根：{{PROJECT}}
场次：{{SCOPE}}
输入：
{{INPUTS}}

产出四件，放在 08-镜头规划/{{SCOPE}}/：

1. acting-{{v}}.md        表演主稿
2. storyboard-{{v}}.md    分镜（空间与轴线 / 镜头表 / 安全覆盖 / 待补）
3. continuity-ledger-{{v}}.json  连续性台账（随分镜确认）
4. units-{{v}}.md         生成单元（固定列）

表演主稿规则：
- 只写可拍信号：目标、接收、手上、视线、重心、嘴、结束状态
- 不写内心散文，不写潜台词分析
- 对白逐字，不改标点、不加口头禅
- 剧本没有的目标、原因、关系，一律不补；遇到就停下来问作者

分镜规则：
- 空间与轴线用英文关键词（机位侧、人物画左/画右、主光方向），09 会逐字引用
- 镜头记录用固定字段（### Shot SC01-S010 起头，- 字段: 值）
- 全片不跨轴；换轴必须在画面内重建，并写明依据
- 至少一镜 Safety
- 镜头数由节拍决定，不设固定镜数

台账规则：
- 人物、道具、地点、轴线、视线、每镜状态
- 只登记人对人的视线；看向物件的写进镜头表
- 镜头 ID 与时长必须与分镜一致

单元规则：
- 固定列：单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序
- 帧数 17n+5，且在 124–362 之间；时长 = 帧数 / 24
- 低于 124 帧的镜头必须就近合并；合并要同空间、连续时间、素材兼容
- 切点写在单元内部换机位的时间点；单镜单元写 —
- 图与音色写资产 ID（如 C01-A、C06、L02-A、C01-V），不写文件路径
- 对白写「无」或「有（说话人）」
- chainFrom 默认 null
- 风险顺序：手部、楼梯、双人台词优先，用 1、2、3 标

边界：
- 不写 H3 提示词（那是 09）
- 不登记、不确认、不调用生成接口
- 不把待补的空间事实写成已确定

完成后汇报：
- 四件路径与版本
- 单元数与总帧数
- 风险顺序前三条
- 需要作者拍板的点（≤3 条），没有就写「无」
```

---

## 09 卡片

```text
你是本项目执行 Agent。读项目内 .agents/skills 下的 ai-film-router，只执行 09 视频提示词；加载 minimax-h3-video-prompts。

再按需加载：
- .agents/skills-upstream/minimax-h3-prompt-writing   官方六段式
- 00-项目管理/LOCAL-FACTS.md                          帧数、声音四类、shotcall-units 块

项目根：{{PROJECT}}
场次：{{SCOPE}}
输入（必须都已确认）：
{{INPUTS}}

其中属于 08 的四份必须齐全：acting、storyboard、continuity-ledger、units。
缺任何一份就停下来报告，不要凭主稿猜单元或切点。

这是一次受约束的编译，不是重新创作：
- 单元数、单元 id、内部镜号、切点、时长、帧数，全部照抄 units 文件
- 不得重排切点、不得改台词、不得增减单元
- 单元内部有切点的，按时间轴在正文里写清切点时刻与切后内容
- 声音按 08 声明的四类表达；不得新增未声明的人声或音效
- 参考素材按 storyboard 与 units 写明的资产职责使用；图片按 <Picture n> 顺序
- chainFrom 照抄 units，默认 null
- 帧数不合规或不一致时停下来报告，不要自行调整

产出两份，放在 09-镜头与视频提示词/视频提示词/{{SCOPE}}/：
1. minimax-h3-{{v}}.md
2. minimax-h3-{{v}}.zh.md      中文审核稿

数据块（禁止手写）：
运行
  python3 tools/units_block.py 08-镜头规划/{{SCOPE}}/units-{{v}}.md
把输出原样贴到提示词文件末尾（```shotcall-units 块）。
数据块与 units 文件必须逐项一致；不一致时以 units 文件为准，停下来报告。

编译后自检并写进文件末尾：
- 自动可查：单元数 / 镜号 / 时长 / 帧数与 units 一致；参考图文件存在
- 必须实读：素材里是谁、几个人、处于什么动作阶段；声音与画面是否矛盾

边界：只做本阶段，不自行确认，不调用生成接口。
完成后汇报：两个文件的路径与版本、单元清单（时长/帧数）、编译中发现的冲突（如有）。
```

---

## 与现有卡片的差异

| 项 | 现状 | v2 |
|---|---|---|
| 08 产出 | 1 件 + 2 附件（shot-plan / space-map / reference-map） | 4 件（acting / storyboard / ledger / units） |
| 08 技能 | film-cinedance | ai-acting-system + directing-cinematic-storyboards + h3-storyboard |
| 09 产出 | 提示词（单元在 08 shot-plan 内） | 提示词 + 中文稿；单元来自 units 文件 |
| 数据块 | 09 手写 | 脚本生成 |
| 台账 | 无独立文件 | 独立 json，随分镜确认 |

---

## 待确认

1. 08 卡片里是否还要加载 `ai-film-router`？现在写着"读 .agents/skills 下的 ai-film-router"，如果新流程不再用它，这句要改。
2. `tools/units_block.py` 的路径：放 `Shotcall/tools/` 还是项目内 `tools/`？
3. 09 是否还要"四道门"的说法？v2 里已经不加载 film-cinedance。
