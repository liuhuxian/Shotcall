# 适配来源与范围

本地版本 h3-adapted-1.0.0，2026-11-30。
上游：https://github.com/wangsalin/ai-acting-system ，从main下载后改编。保留原LICENSE（MIT，AI Acting System Contributors）。未声明本地修改已获上游认可。

H3结构依据：https://github.com/MiniMax-AI/MiniMax-H3/tree/main/skills/h3-prompt-writing
项目内原有h3BaseGuide.txt及h3ReferenceGuide.txt用于核对规则；本版独立提供摘要，不依赖作者机器的绝对路径。
社区经验：https://github.com/phileiny/h3-storyboard-skill ，只作为可选试拍经验，不当作官方能力合同。

改动覆盖总入口、15个子模块、5个prompts、6个presets和5个examples，避免被路由回旧的固定时长、改词、自动高赌注或负向模板。
上游6个schemas原样保留供旧数据识别，属于上游历史格式，不是本版默认输出合同；不能为满足其中必填secret/defense等概念捏造事实。当前H3结构检查以references/h3-format.md的unit.json和scripts/validate_h3.py为准。
原开发规范改为历史指针，README与llms索引同步本地入口。付费视频、模型参数或本机运行时不属于本Skill执行范围。

明确移除的偏见：潜台词与台词一致不扣分；人物可以共享情绪；特写可以哭笑，不以极度克制一刀切；停顿有价值，不每秒填动作；手可以空着，不强加道具；陌生素材不能因路径存在就报告视觉验收。
该版本仅做文本与结构适配；具体视频效果待实际H3试拍验证。
