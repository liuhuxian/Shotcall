---
name: ai-acting-system
description: 为H3剧情视频设计人物目标、倾听、身体行为与跨镜表演连续性；可交付表演主稿、编译交接或MiniMax H3官方结构提示词。适用于生活化表演、对手戏、无对白反应与僵硬表演修复；已有拍法时保留机位与剪点。
license: MIT
metadata:
  version: "h3-adapted-1.0.0"
---

# AI Acting System H3适配版

用角色此刻的行动、接收与选择支撑表演。默认交付中文表演主稿；只有用户要求编译视频提示词时才进入H3编译。目标模型默认MiniMax H3，不从模板切换到其他厂商。

先读[表演与交接约定](references/performance-contract.md)。本地版本由 wangsalin/ai-acting-system 派生，保留LICENSE；出处和改动范围见[适配依据](references/adaptation-notes.md)。

## 工作方式

1. 读取本次指定的剧本、角色依据及已有拍法，区分事实、可修改的表演提案和未知信息。
2. 选择本次模式：
   - **表演设计**：整场或单镜的目标、策略、刺激反应、身体行为、准确对白、状态交接。不编写最终视频提示词。
   - **编译交接**：在既定镜头/单元内选择可见表演信号，交给项目的视频编译器；避免另建一套权威分镜。
   - **H3官方编译**：读取[H3格式](references/h3-format.md)，按实际参考职责选择T2VA、I2VA、FL2VA、L2VA或Ref2VA。作者要求中文直投时按该文的中文模式执行，明确不是官方结构英文稿。
   - **诊断**：分清文字方案问题与真实视频证据，只修作者要求的范围。没有视频时不声称看过表演。
3. 按内容定向读取下列模块；不全库加载。模块只能补专业方法，不能覆盖本入口的剧本、对白、拍法与H3约定。
4. 将专项建议合并进唯一表演主稿。输出实际依据、当前状态及缺项，保存到作者指定目录；沿用项目路径与版本规范，无项目规范时另存草稿，不覆盖原件。

|需要|模块|
|---|---|
|人物行为、当场目标|[心理](skills/01-心理动机/character-psychology/SKILL.md)、[目标](skills/01-心理动机/scene-objective/SKILL.md)|
|言行反差，证据允许时|[潜台词](skills/01-心理动机/subtext/SKILL.md)|
|对手与倾听|[关系](skills/02-人际博弈/relationship-dynamics/SKILL.md)、[反应](skills/02-人际博弈/reaction/SKILL.md)|
|准确对白与声音|[对白](skills/02-人际博弈/dialogue-performance/SKILL.md)、[声音](skills/04-视听呈现/voice-acting/SKILL.md)|
|分配节拍|[节拍](skills/03-时空节拍/action-beat/SKILL.md)|
|跨镜、跨场|[状态记忆](skills/01-心理动机/character-memory/SKILL.md)、[连续性](skills/03-时空节拍/continuity/SKILL.md)|
|无声或身体任务|[身体](skills/04-视听呈现/physical-acting/SKILL.md)|
|脸部可读性|[面部](skills/04-视听呈现/facial-performance/SKILL.md)、[景别适配](skills/04-视听呈现/camera-acting/SKILL.md)|
|抽象表演要求|[转译](skills/05-导演与评审/director-translation/SKILL.md)|
|交付前复核|[复核](skills/05-导演与评审/performance-review/SKILL.md)|

## 项目协作

- directing-cinematic-storyboards负责镜头与空间设计；本Skill提供表演依据。尚未定拍法时可提出可读性需求，已有拍法时只报告具体冲突与修订提案，不静默重排。
- h3-storyboard可补H3执行经验，但表情密度、引子、片尾退化、种子规律是配置相关经验，不作为本Skill的绝对定律；不强制2—3秒、固定尾余量或每镜双人引子。
- performance-scene-director仅在作者选择的情绪重点段落使用。若不可用，直接完成可做的表演设计，不伪称调用。五层递进按剧情取舍，其摄影、灯光和负向模板不覆盖本项目方案。
- 已有CINEDANCE/H3编译器时，默认只交表演包；只有明确交付最终提示词时才编译。改表演不自动触发付费生成。
- 讨论、试写与正式采用分开；用户已授权的局部修改直接完成草稿。缺少非关键资料标明假设，不要求全剧资产齐备。

## 交付与检查

表演主稿包括来源、角色目标及证据、事件节拍、少量可见信号、准确台词与声音身份、各单元首尾状态和需要验证的风险。不要把人物心理分析原封不动塞入生成正文。

官方提示词使用独立正文文件，中文说明及真实素材映射另列。若交付H3官方稿，同时写unit.json以[校验器](scripts/validate_h3.py)复核：
`python scripts/validate_h3.py unit.json prompt.txt`。
unit.json字段与限制见references/h3-format.md。校验通过只表示结构、引用、对白等已检查，不表示模型表演通过。中文直投只作人工对应核对，不伪报英文结构校验通过。

具体改动按[行为用例](evals/behavior-cases.md)检查；不能用自评总分批准实际视频质量。
