# -*- coding: utf-8 -*-
"""导演台流程页：01-09 阶段卡、提示词、登记/确认（调用项目 artifact_guard.py）。

只读写项目登记与文件；不生成图片/视频。技能名对应项目 .agents/skills/ 下的
ai-film-router + film-*；提示词里的 {{...}} 由 render_prompt 替换。
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import artifacts
import store
import unitslib

VER = re.compile(r"-v(\d{3})(?:-\d+)?\.(?:md|json|txt|ya?ml)$")


def _prompt(no, name, skill, inputs, output, scope):
    return f"""你是本项目执行 Agent。读项目内 .agents/skills 下的 ai-film-router，只执行 {no} {name}；加载 {skill}。

项目根：{{{{PROJECT}}}}
范围：{{{{SCOPE}}}}
输入：
{{{{INPUTS}}}}

这阶段产出哪些文件、怎么命名、验收标准，全按 {skill} 技能执行；输出路径里的版本号按项目现有版本递增。
边界：只做本阶段，不改其他阶段与登记表，不自行确认，不调用生成接口。
完成后只汇报：版本、路径、需要导演拍板的点（≤3 条）。
"""


def _prompt_05():
    return """你是本项目执行 Agent。读项目内 .agents/skills 下的 ai-film-router，只执行 05 正式剧本；加载 film-screenplay。

项目根：{{PROJECT}}
范围：当前批次
输入：
{{INPUTS}}

本阶段要产出：正式剧本、成稿时长复核、小说改编对账、生产拆解，四者同一版本。文件名、命名与验收按 film-screenplay 执行。
边界：只做本阶段，不改其他阶段与登记表，不自行确认，不调用生成接口。
完成后只汇报：两份文件的版本与路径、时长偏差、需要导演拍板的点（≤3 条）。
"""


def _prompt_08():
    return """你是本项目执行 Agent，只执行 08 镜头规划。

项目：{{PROJECT}}
场次：{{SCOPE}}
任务类型：{{TASK}}
输入：{{INPUTS}}
本轮额外条件：{{EXTRA}}
基线：{{BASELINE}}

读取项目内 .agents/skills-upstream/ 下的 ai-acting-system、
directing-cinematic-storyboards、h3-storyboard，
以及 00-项目管理/LOCAL-FACTS.md；按需读取关联模块。

一、输入与边界

先核对输入齐全、版本及确认状态；缺失或冲突先报告，不擅换版本。
不读取未列入输入或基线的旧 08 内容；基线只继承明确指定的范围。
旧文件名仅可用于确定新版号，另存新版五件，不覆盖原件。

允许提出情绪、动机、读法、调度和空间方案，明确标为提案。
可用建立镜头、主观所见、过渡等方式表达已有信息；
不得新增剧情、关系、前史或对白。
重大歧义询问作者，其余提案供整体审阅。
未知事实不得写成已确认；素材已绑定不等于适合本轮拍法。

二、设计顺序

先完成连续表演，再设计画面，最后填写技术记录、确定时长并划分生成单元。
表演稿中的镜号与镜内时间，在镜头设计完成后回填。
不得用帧数反推表演，也不预设省图、省镜或省略过渡。

明确叙事视点、观看重点、构图层次与剪辑节奏。
光线须有来源，人物与场景处于同一光照关系；跨镜变化须有依据。
检查观众需要看见什么、如何理解位置与转场，不以文档解释代替画面。
先决定拍法，再核实素材能否支持；不能为迁就现有图片降低设计要求。

给出推荐拍法；有实质不同的选择时，简列一个备选。
备选不混入正式 units，不同时执行两套拍法。

三、输出五件至 08-镜头规划/{{SCOPE}}/

1. acting-{{v}}.md

按事件连续写：
人物在哪里→接收什么→状态如何变化→怎样行动和说话→如何结束。

情绪先简述，再落实到身体和声音；
写清动作之间、动作与对白之间的先后及重叠，不只复述剧本或罗列身体部位。
进行中的行动须写清入镜时已到哪个阶段，避免为对白重新摆姿势。

每句对白逐字保留标点，紧邻表演写：
- 读法
- 开口触发
- 对应镜头及镜内起止；无录音标“估算”
- 说完后的状态及跨切关系

身份说明、防错提醒和技术风险集中后置，不插断连续表演。

2. storyboard-{{v}}.md

前部依次写：
全场拍法、空间简图及逐镜英文空间表、导演阅读表。

空间图标出人物起点、通道、主要机位及朝向，
区分已确认事实、提案、未知。
机位侧、人物画左/画右及朝向提供固定英文关键词，供 09 逐字引用。
待作者拍板的空间提案写明现状、影响和推荐。

阅读表固定列：
镜号／秒 | 画面与表演 | 对白起止及主要声音 | 切镜依据 | 素材状态

阅读表写简明概要，秒数显示两位小数。
主要声音只做人读摘要，声音编译以 units 声音行为准。

逐镜以“### Shot {{镜号}}”起头，例如“### Shot SC01-S010”。
先写完整画面：
摄影机在哪里、朝哪里看；
人物拍到身体哪里、位于画面什么位置、朝向哪里；
主要人物、物件和场景地标如何排列；
开镜看到什么、镜内怎样变化、结束停在哪里。

不得用“按本镜地标”“背景同场景”“以任务为主”代替具体决定，
不得用“表演见 acting”代替本镜实际可见的表演。

随后每行按“- 字段: 值”写齐以下固定字段，不得改名或删减：
- Shot size: ...
- Camera position: ...
- Camera movement: ...
- Blocking: ...
- Performance beat: ...
- Composition: ...
- Lighting intention: ...
- Continuity dependencies: ...
- Duration: {{六位小数}}s
- Covers: ...
- Priority: ...

其余字段按需追加；不适用写“无”，不得复制残留内容。
技术字段须与画面叙述、空间图和表演稿一致。
换轴须画内重建。

Safety 按需设计，不设最低数量。
存在明确的剪辑或生成风险，且备用覆盖有实际修补价值时才提出，
注明修补对象、风险与用途；否则写“无”。
未选用的备用方案不进入正式 units 及主线时长；
正式采用后，同步更新分镜、连续性台账与 units。
主线本身须完成空间、表演和动作接续设计。

3. continuity-ledger-{{v}}.json

记录人物、道具、地点、轴线、人际视线及逐镜首尾状态，
区分已确认、提案、待补。
镜号与精确时长须和分镜、units 一致。

逐个检查接缝的位置、朝向、视线、动作阶段、持物和光线。
连续动作不得在交接处既已完成又重新开始；
有意发生的时空跳跃须明确标出，并说明画面中的识别依据。

4. units-{{v}}.md

固定表头逐字使用，不得增删列：
单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序

生成单元帧数满足 17n+5 且在 124–362；时长 = 帧数/24。
该帧数规则只约束单元总帧数，不约束内部各镜头。

切点、时长写六位小数；切点为单元内时间。
阅读表秒数写两位小数。
精确帧数、切点、时长以 units 为准，其他文件须同步，不留冲突。
短镜仅在同空间、连续时间、素材兼容时就近合并。

素材使用真实资产 ID，核实文件存在及实际用途。
缺口写“待补（ANxx 名称）”，不得自行用其他素材顶替。
chainFrom 默认 null，仅在明确要求生成依赖且入口支持时填写。
风险前三项用 1、2、3 标记。

表格下每单元一行写全声音四类，作为声音编译权威：
U001 声音：人物对白 有（说话人）｜背景人声 有（内容或“不可辨群声”）｜环境音与音效 有（列举）｜配乐 无

无的项写“无”，不得省略或改成自由段落。
明确声音来源、说话人、发生时机及跨切关系；
声音安排须与画面、对白表演一致。

5. asset-needs-{{v}}.md

无缺口写“无”；否则 AN01 起编号，固定列：
需求编号 | 素材类型 | 缺什么 | 服务哪些镜头或单元 | 需继承的空间或身份关系 | 不解决会影响什么

先决定画面与调度，再列素材缺口；
未决定的机位或空间关系显式标待定，不能交给补图环节自行决定。

需求编号、名称须与 units 逐字一致。
缺素材单元的对应图或音色列须写待补，
不得用不满足用途的现有素材顶替。

未确认分镜前不要求出图。
逐镜首帧图不在本阶段制作。

四、交付检查

分开检查并记录结果：

① 输入
是否误继承历史限制、混用版本，
或把提案、未知事实、未决事项写成已确认。

② 表演与画面
能否连续想象整场表演及对白，无需猜测动作关系或计算对白时间；
能否直接画出每镜基本构图，无需另选机位、裁切和主要景物位置；
接收反应、情绪、对白读法、动作关系、光照与跨镜接缝是否成立；
是否存在通用套话、无关人物残留或动作交接冲突。

③ 技术
对白、镜号、固定字段、时长、切点、资产、
台账与单元规则是否一致，五件是否为同一版本。

不满足则修订后重查。
字段齐全、格式通过，不代表表演或镜头设计完成。

不写 H3 提示词，不自行确认、登记或调用生成。

文件里不要写确认状态（已确认／待确认／审阅稿／提案／草稿）。
版本号写在标题里即可；这一版算不算数，由导演台登记表判断。

完成后汇报：
五件路径与版本、推荐拍法、单元数与总帧数、
前三项风险、素材缺口、作者待定项（≤3 条），
以及三类检查各自的结果。
"""


def _prompt_09():
    return """你是本项目执行 Agent，只执行 09 视频提示词。

项目：{{PROJECT}}
场次：{{SCOPE}}
输入：{{INPUTS}}

读取项目内 .agents/skills-upstream/minimax-h3-prompt-writing/SKILL.md
及对应的 references/ref-en.txt，
以及 00-项目管理/LOCAL-FACTS.md。

一、输入与边界

08 的 acting、storyboard、continuity-ledger、units、asset-needs
须齐全、同版且已确认；07 使用本轮指定的资产版本。
不读取未列入输入的旧 08、旧 09，不隐式继承历史要求。
缺件、混版、确认状态不符或关键冲突，先报告，不擅换版本。

这是受约束的编译：
单元数、顺序、ID、内部镜号、切点、帧数、时长、对白、
素材 ID、chainFrom 及风险顺序，全部照抄 units。
帧数须满足 17n+5、124–362，时长 = 帧数/24，保留六位小数；
不合规或文件间不一致时停止，不自行调整。

08 缺少或冲突的关键机位、光照、调度、首尾状态，退回 08 处理；
不得通过增删镜头、压缩对白、补动作或替换素材消解冲突。
units 里写“待补（ANxx 名称）”的，先看下面「待补解析」：
已解析的按其资产 ID 与参考图使用；未解析的才原样保留为待补。

二、编译要求

1. 参考素材
逐张查看实际参考图，核对身份、人数、动作阶段、空间与光照。
按 08 指定职责使用，编号与实际引用顺序一致：
图片用 <Picture n>，音频用 <Audio n>。
在 subject_definitions 中明确资产 ID、标签及职责。

身份图的摆姿、场景图的观察角度，不自动成为开镜构图。
只有 08 明确指定的首帧、尾帧或构图参考，才承担对应职责。
retention_analysis 只说明参考内容的保留关系。

2. 画面与表演
按单元内时间轴写清开镜状态、动作发展、各切点及切后内容、结束状态。
完整保留 08 确定的接收反应、情绪变化、动作与对白的先后和重叠。
进行中的动作从其既定阶段继续，不改成站定后重新起步。
跨单元接续须落实为具体首尾状态，不能只写“接上镜”。

机位侧、人物画左/画右及朝向，
逐字使用 storyboard 空间表的英文关键词。
继承构图、摄影机运动、光源方向、人物受光及跨镜光照关系；
不另加滤镜、运镜、停顿或戏剧化反应。

3. 声音
以 units 的声音四类为权威：
人物对白、背景人声、环境音与音效、配乐。
保留各类“有/无”及范围，不新增未声明声音。

对白逐字保留原语言及标点，按官方格式放入 <d>[语言]…</d>。
单元内说话人使用稳定的 (Sx)，明确对应人物、音色、开口时机和读法；
对方的倾听与反应不得被写成同步说话。
音色参考只继承指定声音属性，不带入参考录音原台词。
跨切对白与持续声音按 08 关系及官方标记表达。

三、输出

另存新版两份至：
09-镜头与视频提示词/视频提示词/{{SCOPE}}/
- minimax-h3-{{v}}.md
- minimax-h3-{{v}}.zh.md

两份版本一致，不覆盖原件。
英文稿使用官方六段式；对白及画面文字保留原文。
中文审核稿正文逐段对应中文，结构标签、素材标签和数值不变。
正文写具体可见、可听的正向描述。

文件固定结构如下，每个单元重复一个完整块：

# {{SCOPE}} MiniMax H3 视频提示词 · {{v}}
状态：草稿

## 单元提示词

### {{单元ID}}｜{{时长}}秒｜{{内部镜号}}｜{{帧数}}帧
- 内部镜号：{{照抄}}
- 切点(秒)：{{照抄}}
- 帧数：{{照抄}}
- 时长(秒)：{{照抄}}
- 身份图：{{照抄}}
- 场景图：{{照抄}}
- 音色：{{照抄}}
- 对白：{{照抄}}
- chainFrom：{{照抄}}
- 风险顺序：{{照抄}}

```text
subject_definitions:
{{参考主体、资产标签及职责}}

summary:
{{官方任务类型前缀及单元概要}}

retention_analysis:
{{各参考内容的保留关系}}

detailed_description:
{{按官方分镜格式及单元时间轴，完整表达画面、表演、对白与切点}}

overall_soundscape:
{{已声明的背景人声、环境音与音效；同步事件落到具体时间段}}

non_diegetic_music:
{{按 units 填写；无配乐写 N/A}}
```

## 编译核对
- 数值：单元数、顺序、镜号、切点、帧数、时长及合计与 units 的对照结果。
- 素材：标签顺序、资产职责、参考文件存在性及待补清单。
- 实读：身份、人数、动作阶段、空间、光照及声画一致性；冲突和未核验项如实列明。

四、交付检查

自动核对两份文件与 units 的全部单元元数据及参考文件存在性；
实读核对正文，防止元数据正确而表演、方向、切点或声音写错。
中英文不得出现动作、时间、人物或声音范围的差异。
不能无损编译时报告冲突，不交付缺单元或假通过的完整稿。

文件路径使用项目相对路径。
不附 08 原文、过程说明或自述；解释仅进“编译核对”，每条一行。
不手写或改动 shotcall-units 块，不自行确认、登记或调用生成。
文件里不要写确认状态（已确认／待确认／审阅稿／提案／草稿）；
这版算不算数由导演台登记表判断。

完成后在对话汇报：
两个文件的路径与版本、单元清单（时长/帧数）、
编译冲突、待补及未核验项。
"""


STEPS = [
    dict(key="01", no="01", stage="01", name="概念锚定", skill="film-synopsis",
         kind="01 概念锚定", scope="全项目",
         pattern=r"^01-概念锚定/synopsis-v(\d{3})(?:-\d+)?\.md$",
         output="01-概念锚定/synopsis-{v}.md", deps=[],
         prompt=_prompt("01", "概念锚定", "film-synopsis", ["01-概念锚定/synopsis-vNNN.md"], "01-概念锚定/synopsis-vNNN.md", "全项目")),
    dict(key="02", no="02", stage="02", name="角色圣经", skill="film-characters",
         kind="02 角色圣经", scope="全项目",
         pattern=r"^02-角色圣经/characters-v(\d{3})(?:-\d+)?\.md$",
         output="02-角色圣经/characters-{v}.md", deps=["01"],
         prompt=_prompt("02", "角色圣经", "film-characters", ["01 已确认版"], "02-角色圣经/characters-vNNN.md", "全项目")),
    dict(key="03", no="03", stage="03", name="世界观（可选）", skill="film-worldbuilding",
         kind="03 世界观", scope="全项目",
         pattern=r"^03-世界观/worldbuilding-v(\d{3})(?:-\d+)?\.md$",
         output="03-世界观/worldbuilding-{v}.md", deps=["01", "02"],
         prompt=_prompt("03", "世界观", "film-worldbuilding", ["01/02 已确认版"], "03-世界观/worldbuilding-vNNN.md", "全项目")),
    dict(key="04", no="04", stage="04", name="分场大纲", skill="film-treatment",
         kind="04 分场大纲", scope="全项目",
         pattern=r"^04-分场大纲/treatment-v(\d{3})(?:-\d+)?\.md$",
         output="04-分场大纲/treatment-{v}.md", deps=["01", "02", "03"],
         prompt=_prompt("04", "分场大纲", "film-treatment", ["01/02/03 已确认版；原著章节范围"], "04-分场大纲/treatment-vNNN.md", "全项目")),
    dict(key="05", no="05", stage="05", name="正式剧本", skill="film-screenplay",
         kind="05 剧本深度融合", scope="{episode}",
         pattern=r"^05-正式剧本/(E\d{3})/screenplay-v(\d{3})(?:-\d+)?\.md$",
         output="05-正式剧本/{episode}/screenplay-{v}.md", deps=["04", "02", "03"],
         extra=[dict(label="时长复核", kind="05 成稿时长复核",
                     pattern=r"^05-正式剧本/(E\d{3})/screenplay-timing-audit-v(\d{3})(?:-\d+)?\.md$",
                     output="05-正式剧本/{episode}/screenplay-timing-audit-{v}.md"),
                dict(label="小说对账", kind="05 小说改编对账", deps=["primary"],
                     pattern=r"^05-正式剧本/(E\d{3})/novel-adaptation-audit-v(\d{3})(?:-\d+)?\.md$",
                     output="05-正式剧本/{episode}/novel-adaptation-audit-{v}.md"),
                dict(label="生产拆解", kind="05 生产拆解（07入口派生）", deps=["primary"],
                     pattern=r"^05-正式剧本/(E\d{3})/production-breakdown-v(\d{3})(?:-\d+)?\.md$",
                     output="05-正式剧本/{episode}/production-breakdown-{v}.md")],
         prompt=_prompt_05()),
    dict(key="06", no="06", stage="06", name="剧本压力测试（可选）", skill="film-stress-test",
         kind="06 剧本压力测试", scope="{episode}", register="conclusion",
         pattern=r"^06-剧本压力测试/(E\d{3})/stress-test-report-v(\d{3})(?:-\d+)?\.md$",
         output="06-剧本压力测试/{episode}/stress-test-report-{v}.md", deps=["05"],
         prompt=_prompt("06", "剧本压力测试", "film-stress-test", ["05 已确认版"], "06-剧本压力测试/stress-test-report-vNNN.md", "全项目")),
    dict(key="07", no="07", stage="07", name="Lira 图像资产", skill="film-lira-assets",
         kind="07 Lira 图像资产", scope="全项目",
         pattern=r"^07-图像资产/assets-v(\d{3})(?:-\d+)?\.md$",
         output="07-图像资产/assets-{v}.md", deps=["05"],
         prompt=_prompt("07", "Lira 图像资产", "film-lira-assets", ["05 已确认版；production-breakdown；02"], "07-图像资产/assets-vNNN.md", "全项目")
         + "\n每张资产卡只写两个内容标题：「完整描述符」与「完整中文生成提示词」。\n"
           "场景、道具、群体人物也要写「完整中文生成提示词」——描述符只说有什么，提示词才说怎么画。\n"
           "本轮是否出图、是否留档等状态写在卡片开头，不要写进标题（标题带括号会让下游读不到提示词）。\n"),
    dict(key="08", no="08", stage="08", name="镜头规划", skill="ai-acting-system",
         kind="08 表演主稿", scope="{scene}",
         pattern=r"^08-镜头规划/(N\d{3})/acting-v(\d{3})(?:-\d+)?\.md$",
         output="08-镜头规划/{scene}/acting-{v}.md", deps=["05", "07"],
         extra=[
             dict(label="分镜", kind="08 分镜",
                  pattern=r"^08-镜头规划/(N\d{3})/storyboard-v(\d{3})(?:-\d+)?\.md$",
                  output="08-镜头规划/{scene}/storyboard-{v}.md"),
             dict(label="连续性台账", kind="08 连续性台账", companion_of="分镜",
                  pattern=r"^08-镜头规划/(N\d{3})/continuity-ledger-v(\d{3})(?:-\d+)?\.json$",
                  output="08-镜头规划/{scene}/continuity-ledger-{v}.json"),
             dict(label="生成单元", kind="08 生成单元",
                  pattern=r"^08-镜头规划/(N\d{3})/units-v(\d{3})(?:-\d+)?\.md$",
                  output="08-镜头规划/{scene}/units-{v}.md"),
             dict(label="素材需求", kind="08 素材需求",
                  pattern=r"^08-镜头规划/(N\d{3})/asset-needs-v(\d{3})(?:-\d+)?\.md$",
                  output="08-镜头规划/{scene}/asset-needs-{v}.md"),
         ],
         prompt=_prompt_08()),
    dict(key="09", no="09", stage="09", name="视频提示词", skill="minimax-h3-prompt-writing",
         kind="09 视频提示词", scope="{scene}",
         pattern=r"^09-镜头与视频提示词/视频提示词/(N\d{3})/minimax-h3(?:-ref2va)?-v(\d{3})(?:-\d+)?\.md$",
         output="09-镜头与视频提示词/视频提示词/{scene}/minimax-h3-{v}.md", deps=["08", "07"],
         prompt=_prompt_09()),
]

BY_KEY = {s["key"]: s for s in STEPS}
STATUS = {"已确认-当前": "confirmed", "外部提供-已确认": "confirmed",
          "草稿待确认": "draft", "历史已替代": "superseded",
          "已过期-禁止使用": "superseded",
          "已完成-结论": "conclusion", "已作废（不合格）": "invalid",
          "缺文件-阻断": "missing"}


def episodes_of(project: Path) -> list:
    """从 04 分场大纲的「分集目录」表解析集号列表。"""
    latest = None
    for a in _all(project):
        m = re.search(r"^04-分场大纲/treatment-v(\d{3})", a.get("path", ""))
        if m and (latest is None or int(m.group(1)) > _ver(latest)):
            latest = a["path"]
    if not latest:
        return []
    f = project / latest
    if not f.is_file():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*(E\d{3})\s*\|", line)
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def scene_episode(project: Path, scene: str) -> str | None:
    """场次 N001 属于哪一集。优先读 04 大纲的逐场标题，其次读剧本。"""
    for a in _all(project):
        path = a.get("path", "")
        if not re.search(r"^(04|05)-", path):
            continue
        f = project / path
        if not f.is_file():
            continue
        m = re.search(rf"{re.escape(scene)}\s*[／/]\s*(E\d{{3}})", f.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return None


def _ver(path: str) -> int:
    m = VER.search(path or "")
    return int(m.group(1)) if m else 0


def _match(step, path: str, scene: str = None, which: list = None, episode: str = None):
    """匹配主产出或附带产出；which 传入时把命中的类型名追加上去。"""
    pats = [(step["pattern"], "main")] + [(x["pattern"], x["label"]) for x in (step.get("extra") or [])]
    m = None
    for pat, label in pats:
        m = re.search(pat, path)
        if m:
            if which is not None:
                which.append(label)
            break
    if not m:
        return None
    has_ver = m.lastindex and m.lastindex >= 2
    if step["scope"] == "{scene}":
        if not scene or m.group(1) != scene:
            return None
        return int(m.group(2)) if has_ver else 0
    if step["scope"] == "{episode}":
        ep = episode
        if not ep or m.group(1) != ep:
            return None
        return int(m.group(2)) if has_ver else 0
    return int(m.group(1)) if (m.lastindex or 0) >= 1 else 0   # 全项目阶段：版本号就在第 1 组


_ALL_MEMO = {"key": None, "rows": None}


def _all_key(project: Path):
    """以登记表内容为准：mtime/size 变了，或内容哈希变了，都要重新读。

    注意路径是 00-项目管理/artifact-state.json（store.state_dir 是运行状态目录，
    不是成果登记表），早先这里取错路径导致缓存永远不失效。
    """
    f = project / artifacts.STATE_FILE
    try:
        raw = f.read_bytes()
        return (str(project), len(raw), hashlib.sha1(raw).hexdigest())
    except FileNotFoundError:
        return (str(project), 0, "")


def _all(project: Path):
    key = _all_key(project)
    if _ALL_MEMO["key"] == key and _ALL_MEMO["rows"] is not None:
        return _ALL_MEMO["rows"]
    rows = artifacts.build(project).get("artifacts") or []
    _ALL_MEMO["key"] = key
    _ALL_MEMO["rows"] = rows
    return rows


def _all_drop():
    _ALL_MEMO["key"] = None
    _ALL_MEMO["rows"] = None


def _latest(project: Path, step, scene=None, main_only: bool = True, episode=None):
    rows = []
    for a in _all(project):
        if main_only and not re.search(step["pattern"], a.get("path", "")):
            continue
        ver = _match(step, a.get("path", ""), scene, None, episode)
        if ver is not None:
            rows.append((ver, a.get("mtime") or 0, a))
    if not rows:
        return None
    rows.sort(key=lambda x: (x[0], x[1]))
    return rows[-1][2]


def _new_file(project: Path, step, scene=None, episode=None):
    """目录里存在、但登记表里还没有的 vNNN 文件。"""
    known = {a.get("path") for a in _all(project)}
    best = None
    for a in _all(project):  # 只用于已知集合
        pass
    for p in project.glob("**/*"):
        if not p.is_file() or p.suffix != ".md":
            continue
        rel = str(p.relative_to(project))
        ver = _match(step, rel, scene, None, episode)
        if ver is None or rel in known:
            continue
        if best is None or (ver, p.stat().st_mtime) > best[0]:
            best = ((ver, p.stat().st_mtime), rel)
    return best[1] if best else None


def _new_files(project: Path, step, scene=None, episode=None):
    rows_all = _all(project)
    known = {a.get("path") for a in rows_all}
    pats = [step["pattern"]] + [x["pattern"] for x in (step.get("extra") or [])]
    tops = {}
    def _mver(m, scene_scope, ep=None):
        if not m:
            return None
        if scene_scope:
            if m.group(1) != scene:
                return None
            return int(m.group(2)) if (m.lastindex or 0) >= 2 else 0
        if step["scope"] == "{episode}":
            if not ep or m.group(1) != ep:
                return None
            return int(m.group(2)) if (m.lastindex or 0) >= 2 else 0
        return int(m.group(1)) if (m.lastindex or 0) >= 1 else 0

    for pat in pats:                      # 每个产出各自已登记到第几版
        vs = []
        for a in rows_all:
            mm = re.search(pat, a.get("path", ""))
            v = _mver(mm, step["scope"] == "{scene}", episode)
            if v is not None:
                vs.append(v)
        tops[pat] = max(vs, default=0)
    # 只扫这个阶段自己的目录，避免每次遍历整个项目
    roots = []
    for tpl in [step["output"]] + [x["output"] for x in (step.get("extra") or [])]:
        parts = []
        for seg in tpl.split("/"):
            if "{" in seg:
                break
            parts.append(seg)
        head = "/".join(parts[:-1] if len(parts) > 1 and parts[-1].endswith(".md") else parts)
        if head and (project / head).exists() and head not in roots:
            roots.append(head)
    seen = set()
    files = []
    for head in roots:
        for p in _doc_files(project / head):
            if p.is_file() and p not in seen:
                seen.add(p); files.append(p)
    rows = []
    for p in files:
        if p.suffix != ".md":
            continue
        rel = str(p.relative_to(project))
        for pat in pats:
            m = re.search(pat, rel)
            ver = _mver(m, step["scope"] == "{scene}", episode)
            if ver is None:
                continue
            if rel in known or ver <= tops[pat]:
                break
            rows.append((ver, p.stat().st_mtime, rel))
            break
    rows.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [r[2] for r in rows]


def _versions(project: Path, step, scene=None, episode=None):
    rows = []
    for a in _all(project):
        which = []
        ver = _match(step, a.get("path", ""), scene, which, episode)
        if ver is None:
            continue
        rows.append({"path": a["path"], "version": f"v{ver:03d}", "label": which[0] if which else "主产出",
                     "statusText": a.get("statusText"),
                     "sha256": a.get("sha256"), "dependsOn": a.get("dependsOn") or [],
                     "confirmedAt": a.get("confirmedAt") or a.get("createdAt")})
    rows.sort(key=lambda x: x["version"], reverse=True)
    return rows


def _ledger_rows(project: Path, name: str):
    f = store.state_dir(project) / name
    if not f.exists():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def _last_for(project: Path, name: str, key: str):
    rows = [r for r in _ledger_rows(project, name) if r.get("step") == key]
    return rows[-1] if rows else None


def _max_disk_ver(project: Path, step, scene=None, episode=None) -> int:
    """磁盘上匹配该卡产出模板的最大版本（含未登记文件）。"""
    best = 0
    roots = []
    for tpl in [step["output"]] + [x["output"] for x in (step.get("extra") or [])]:
        parts = []
        for seg in tpl.split("/"):
            if "{" in seg:
                break
            parts.append(seg)
        head = "/".join(parts[:-1] if len(parts) > 1 and parts[-1].endswith(".md") else parts)
        if head and (project / head).exists() and head not in roots:
            roots.append(head)
    for head in roots:
        for f in _doc_files(project / head):
            rel = str(f.relative_to(project))
            v = _match(step, rel, scene, None, episode)
            if v and v > best:
                best = v
    return best


def _next_ver(project: Path, step, scene=None, episode=None, pattern=None):
    """下一版：只按指定产出的 pattern 计算，避免被同卡的其它文件抬高（如 09 的 v017 提示词）。"""
    pat = pattern or step["pattern"]
    best = 0
    for a in _all(project):
        pth = a.get("path", "")
        if re.search(pat, pth):
            v = _match(step, pth, scene, None, episode)
            best = max(best, v or 0)
    roots = []
    for tpl in [step["output"]] + [x["output"] for x in (step.get("extra") or [])]:
        parts = []
        for seg in tpl.split("/"):
            if "{" in seg:
                break
            parts.append(seg)
        head = "/".join(parts[:-1] if len(parts) > 1 and parts[-1].endswith(".md") else parts)
        if head and (project / head).exists() and head not in roots:
            roots.append(head)
    for head in roots:
        for f in _doc_files(project / head):
            rel = str(f.relative_to(project))
            if not re.search(pat, rel):
                continue
            v = _match(step, rel, scene, None, episode)
            best = max(best, v or 0)
    return best + 1


DOC_SUFFIXES = (".md", ".json", ".txt", ".yaml", ".yml")


def _doc_files(root: Path):
    """扫描成果文件：以前只扫 *.md，台账 json 永远发现不了新版本。"""
    if not root.is_dir():
        return []
    out = []
    for suf in DOC_SUFFIXES:
        out.extend(root.rglob("*" + suf))
    return sorted(set(out))


def pack_mixed(project: Path, scene: str) -> list:
    """08 四件套版本是否齐全。返回问题描述（空列表表示配套）。"""
    dep = BY_KEY.get("08")
    if not dep:
        return []
    by_kind = {}
    for x in (dep.get("extra") or []):
        vers = {}
        for it in _all(project):
            pth = it.get("path") or ""
            m = re.search(x["pattern"], pth)
            if not m or m.group(1) != scene:
                continue
            vers[_ver(pth)] = pth
        if vers:
            by_kind[x.get("kind") or x.get("label")] = vers
    if len(by_kind) < 2:
        return []
    common = set.intersection(*[set(v) for v in by_kind.values()])
    if common:
        chosen = max(common)
        newer = {k: max(v) for k, v in by_kind.items() if max(v) > chosen}
        if newer:
            detail = "、".join(f"{k.split(' ')[-1]} v{v:03d}" for k, v in newer.items())
            return [f"08 包版本不齐：已按 v{chosen:03d} 取齐，另有 {detail} 未配套（需同版重出）"]
        return []
    detail = "、".join(f"{k.split(' ')[-1]} {sorted(v)[-1]:03d}" for k, v in by_kind.items())
    return [f"08 包版本不齐：{'；'.join(detail)}"]


MISSING_INPUTS = []


def _inputs(project: Path, step, scene=None, episode=None):
    out = []
    for key in step.get("deps") or []:
        dep = BY_KEY.get(key)
        if not dep:
            continue
        dep_ep = None
        if dep["scope"] == "{episode}":
            dep_ep = episode or (scene_episode(project, scene) if scene else None)
        dep_scene = scene if dep["scope"] == "{scene}" else None
        a = _latest(project, dep, dep_scene, episode=dep_ep)

        # 08 是「五件同版」的包：主产出（acting）和四个附带文件必须同版本、
        # 且整套都已确认。各取最新会把 units-v004 和 storyboard-v003 拼在一起，
        # 09 是照抄 units 的受约束编译，混版会产出对不上的提示词。
        wants = [("main", dep.get("pattern"), "主产出")]
        for x in (dep.get("extra") or []):
            wants.append((x.get("kind") or x.get("label") or x.get("pattern"),
                          x.get("pattern"), x.get("label") or ""))
        by_kind = {}
        for name, pat, _label in wants:
            if not pat:
                continue
            by_ver, ok_ver = {}, {}
            for it in _all(project):
                pth = it.get("path") or ""
                m = re.search(pat, pth)
                if not m:
                    continue
                # 集号与场次都要卡住：只过滤场次会让 E001 拿到 E002 的剧本
                if dep["scope"] == "{scene}" and (not dep_scene or m.group(1) != dep_scene):
                    continue
                if dep["scope"] == "{episode}" and (not dep_ep or m.group(1) != dep_ep):
                    continue
                ver = _ver(pth)
                by_ver[ver] = pth
                if _is_confirmed(it):
                    ok_ver[ver] = pth
            if by_ver:
                by_kind[name] = {"all": by_ver, "confirmed": ok_ver}

        # 是不是「多文件包」要看声明了几件，而不是找到几件。
        # 只登记了 acting 时 by_kind 只有 1 项，以前会掉进单文件分支，
        # 把 acting 当成完整依赖取用，缺四件也不报缺口。
        is_pack = len(wants) >= 2
        if is_pack:
            missing = [n for n, _p, _l in wants
                       if n not in by_kind or not by_kind.get(n, {}).get("confirmed")]
            got = [v for v in by_kind.values()]
            common_ok = set.intersection(*[set(v["confirmed"]) for v in got]) \
                if got and all(v["confirmed"] for v in got) else set()
            if missing or not common_ok:
                detail = []
                if missing:
                    detail.append("缺/未确认：" + "、".join(str(x).split(" ")[-1] for x in missing))
                if not common_ok:
                    detail.append("没有一版是全部已确认的同一版")
                MISSING_INPUTS.append(f"{dep.get('key', '')} 包不完整（{ '；'.join(detail) }），"
                                      f"已停止取用该包")
            else:
                ver = max(common_ok)
                for name in by_kind:
                    pth = by_kind[name]["confirmed"][ver]
                    if pth not in out:
                        out.append(pth)
        elif a and a["path"] not in out:
            # 单文件依赖（如 07 资产总表）：直接取最新已登记版
            out.append(a["path"])
    # 额外输入：同场某类文件的最新一版
    for spec in step.get("extra_inputs") or []:
        pat = spec["pattern"]
        best = None
        for a in _all(project):
            m = re.search(pat, a.get("path", ""))
            if m and (spec.get("scope") != "{scene}" or m.group(1) == scene):
                if best is None or _ver(a["path"]) >= _ver(best):
                    best = a["path"]
        if best is None:
            for f in project.glob(spec.get("glob") or "**/*"):
                rel = str(f.relative_to(project))
                m = re.search(pat, rel)
                if m and (spec.get("scope") != "{scene}" or m.group(1) == scene):
                    if best is None or _ver(rel) >= _ver(best):
                        best = rel
        if best and best not in out:
            out.append(best)
    return out


TASK_TYPES = {"first": "首次规划", "replan": "重新规划"}


def _backfill_hint(project: Path, scene: str) -> dict:
    """还有多少「已绑定但 units 仍写待补」的引用，可以机械回填。"""
    try:
        import assetneeds as _an
        ready = {}
        for sc in _an.merged(project):
            if sc.get("scene") != scene:
                continue
            for n in sc.get("needs") or []:
                for s in n.get("slots") or []:
                    if s.get("bound") and s.get("assetId"):
                        ready[str(n.get("id"))] = str(s.get("assetId"))
                        break
        if not ready:
            return {"count": 0, "items": []}
        # units 里还写着这些「待补」才算需要回填
        units_rel = ""
        for a in _all(project):
            if a.get("kind") == "08 生成单元" and a.get("scope") == scene and _is_confirmed(a):
                if not units_rel or _ver(a["path"]) > _ver(units_rel):
                    units_rel = a["path"]
        if not units_rel:
            return {"count": 0, "items": []}
        txt = (project / units_rel).read_text(encoding="utf-8")
        items = {k: v for k, v in ready.items() if f"待补（{k} " in txt or f"待补({k} " in txt}
        return {"count": len(items), "items": [f"{k} → {v}" for k, v in items.items()],
                "units": units_rel}
    except Exception:
        return {"count": 0, "items": []}


def _pending_resolution(project: Path, scene: str) -> str:
    """把已绑定的「待补」解析成资产 ID，直接交给 09。

    units 里那行文字不会因为绑定而改写，而 09 是照抄 units 的；
    不给出这张表，Agent 只能把「待补」原样写进提示词。
    """
    try:
        import assetneeds as _an
        rows = []
        for sc in _an.merged(project):
            if sc.get("scene") != scene:
                continue
            for n in sc.get("needs") or []:
                for s in n.get("slots") or []:
                    if s.get("bound") and s.get("assetId"):
                        rows.append(f"- {n.get('id')} {n.get('title')} → {s.get('assetId')}")
                        break
        if not rows:
            return ""
        return ("\n\n---\n\n待补解析（由导演台按当前绑定给出，直接按此使用）：\n"
                + "\n".join(rows) + "\n")
    except Exception:
        return ""


def _asset_status_block(project: Path, scene: str) -> str:
    """本轮素材现状：只报事实，不下发替换清单，避免被当成旧规划继续沿用。"""
    try:
        import assetneeds as _an
        rows = []
        for sc in _an.merged(project):
            if sc.get("scene") != scene:
                continue
            for n in sc.get("needs") or []:
                slots = [s for s in (n.get("slots") or []) if s.get("bound")]
                if slots:
                    ids = "、".join(str(s.get("assetId")) for s in slots)
                    rows.append(f"- {n.get('id')} {n.get('title')} → 已绑定 {ids}")
                elif n.get("status") == "已裁决":
                    rep = (n.get("replacedBy") or "").strip()
                    rows.append(f"- {n.get('id')} {n.get('title')} → 不补"
                                + (f"，用 {rep} 替代" if rep else "（作者决定）"))
                elif n.get("status") == "待替代":
                    # 还没定替代物：这不是裁决，是缺口
                    rows.append(f"- {n.get('id')} {n.get('title')} → 仍缺"
                                f"（替代方式待定：原需求已判不适用，但换什么还没定）")
                else:
                    rows.append(f"- {n.get('id')} {n.get('title')} → 仍缺")
        if not rows:
            return ""
        return "\n\n---\n\n本轮素材现状（仅事实，不代表沿用旧拍法）：\n" + "\n".join(rows)
    except Exception:
        return ""


def _render(step, project, scene, episode=None, task: str = "first",
            extra: str = "", baseline: str = ""):
    if step["scope"] == "{scene}":
        scope = scene
    elif step["scope"] == "{episode}":
        scope = episode or (scene_episode(project, scene) if scene else None) or "E001"
    else:
        scope = "全项目" if step["scope"] == "全项目" else step["scope"]
    latest = _latest(project, step, scene, episode=scope if step["scope"] == "{episode}" else None)
    nv = _next_ver(project, step, scene, scope if step["scope"] == "{episode}" else None)
    out = step["output"].format(scene=scope, episode=scope, v=f"v{nv:03d}")
    MISSING_INPUTS.clear()
    inputs = _inputs(project, step, scene, episode=scope if step["scope"] == "{episode}" else None)
    gaps = list(MISSING_INPUTS)
    prompt = step["prompt"]
    prompt = prompt.replace("{{PROJECT}}", str(project))
    prompt = prompt.replace("{{SCOPE}}", scope)
    prompt = prompt.replace("{{INPUTS}}", "\n".join(f"- {x}" for x in inputs) or "- （无）")
    prompt = prompt.replace("{{OUTPUT}}", out)
    task = task if task in TASK_TYPES else "first"
    prompt = prompt.replace("{{TASK}}", TASK_TYPES[task])
    # 08 卡里的手动字段与版本号占位：没填就给「无」，别把 {{…}} 原样丢给 Agent
    prompt = prompt.replace("{{EXTRA}}", str(extra or "无").strip() or "无")
    prompt = prompt.replace("{{BASELINE}}", str(baseline or "无").strip() or "无")
    prompt = prompt.replace("{{v}}", f"v{nv:03d}")
    prompt = prompt.replace("{{镜号}}", "SC01-S010")
    prompt = prompt.replace("{{六位小数}}", "7.291667")
    if step.get("key") == "09":
        prompt += _pending_resolution(project, scene)
    if step.get("key") == "08":
        # 按任务类型分流：只有创作类任务才附素材现状。
        # 回填不走这张卡（另有 backfill_units 机械处理），
        # 以前不分流，任何一次 08 都会把「替换清单」追加到末尾，
        # 连带把历史镜号、U 编号塞进一个声明只读当前剧本的新对话里。
        prompt += _asset_status_block(project, scene)
    return {"prompt": prompt, "latest": latest, "nextVersion": f"v{nv:03d}",
            "nextPath": out, "inputs": inputs, "task": task, "inputGaps": gaps}


def artifact_step(project: Path, path: str):
    """把一个登记成果路径映射到流程卡；返回 (step, scene) 或 (None, None)。"""
    scenes = re.findall(r"(?<![A-Z])(N\d{3})(?![0-9])", path or "")
    scene = scenes[0] if scenes else "N001"
    for s in STEPS:
        if _match(s, path, scene if s["scope"] == "{scene}" else None) is not None:
            return s, (scene if s["scope"] == "{scene}" else None)
    return None, None


def _outputs(project: Path, step, scene, episode=None):
    """这一阶段的全部产出：主产出 + 附带产出，各自当前版本与下一版。"""
    rows = []
    items = [("main", step["output"])] + [(x["label"], x["output"]) for x in (step.get("extra") or [])]
    for label, tpl in items:
        latest = None
        for a in _all(project):
            which = []
            v = _match(step, a.get("path", ""), scene, which, episode)
            if v is None or (which and which[0] != ("main" if label == "main" else label)):
                continue
            if latest is None or v > _ver(latest["path"]):
                latest = a
        disk = None
        if latest is None:
            for f in project.rglob("*"):
                if f.is_file() and re.search((step["pattern"] if label == "main"
                                              else next(x["pattern"] for x in (step.get("extra") or [])
                                                        if x["label"] == label)),
                                             str(f.relative_to(project))):
                    disk = str(f.relative_to(project))
                    break
        nv = (_ver(latest["path"]) + 1) if latest else (_ver(disk) + 1 if disk and _ver(disk) else 1)
        rows.append({"label": ("主产出" if label == "main" else label),
                     "path": latest["path"] if latest else disk,
                     "version": (f"v{_ver(latest['path']):03d}" if latest
                                 else (f"v{_ver(disk):03d}" if disk and _ver(disk) else None)),
                     "statusText": latest.get("statusText") if latest else ("文件已在磁盘，未登记" if disk else None),
                     "nextPath": tpl.format(scene=(scene if step["scope"] == "{scene}" else "全项目"),
                                            episode=(episode or (scene_episode(project, scene) if scene else None) or "E001"),
                                            v=f"v{nv:03d}")})
    return rows


def _stale_index(project: Path) -> dict:
    """登记表里每份成果的过期依赖（含传递），按路径索引。"""
    try:
        import artifacts as _art
        d = _art.build(project)
    except Exception:
        return {}
    return {a.get("path"): (a.get("staleDeps") or []) for a in d.get("artifacts") or []}


def _dep_gate(project: Path, step, scene: str, episode: str = None):
    """返回 (blocked, warnings)：声明的上游一张都没有 → 阻塞；有但还没确认 → 警告。"""
    blocked, warns = [], []
    for k in step.get("deps") or []:
        dep = BY_KEY.get(k)
        if not dep:
            continue
        sc = scene if dep["scope"] == "{scene}" else None
        ep = episode if dep["scope"] == "{episode}" else None
        a = _latest(project, dep, sc, episode=ep)
        if not a:
            blocked.append(f"{k} {dep['name']} 还没有任何成果")
        elif STATUS.get(a.get("statusText")) != "confirmed":
            warns.append(f"{k} {dep['name']} 当前是「{a.get('statusText')}」，尚未确认")
    return blocked, warns


def steps_payload(project: Path, scene: str = "N001", episode: str = None, task: str = "first"):
    episode = episode or (scene_episode(project, scene) if scene else None)
    out = []
    for step_obj in STEPS:
        s = step_obj
        r = _render(s, project, scene, episode, task=task)
        a = r["latest"]
        blocked_now, warns_now = _dep_gate(project, s, scene, episode)
        if r.get("inputGaps"):
            # 输入不齐就不派发：缺口必须挡在卡片上，不能只写进没人看的列表
            blocked_now = list(blocked_now) + list(r["inputGaps"])
        out.append({
            "key": s["key"], "no": s["no"], "name": s["name"], "skill": s["skill"],
            "kind": s["kind"], "scope": s["scope"].replace("{scene}", scene),
            "status": (STATUS.get(a.get("statusText"), "unknown") if a else "empty"),
            "statusText": (a.get("statusText") if a else "未开始"),
            "path": (a.get("path") if a else None),
            "version": (f"v{_ver(a['path']):03d}" if a else None),
            "nextVersion": r["nextVersion"], "nextPath": r["nextPath"],
            "inputs": r["inputs"], "prompt": r["prompt"],
            "newFiles": _new_files(project, s,
                                    scene if s["scope"] == "{scene}" else None,
                                    episode if s["scope"] == "{episode}" else None),
            "versions": _versions(project, s,
                                   scene if s["scope"] == "{scene}" else None,
                                   episode if s["scope"] == "{episode}" else None),
            "returned": _last_for(project, "flow-returns.jsonl", s["key"]),
            "skipped": _last_for(project, "flow-skips.jsonl", s["key"]),
            "canConfirm": bool(a and STATUS.get(a.get("statusText")) == "draft"),
            "canRegister": True,
            "blocked": blocked_now,
            "depWarnings": warns_now,
            "recompileNote": (a or {}).get("recompileNote"),
            "staleDeps": (_stale_index(project).get((a or {}).get("path")) if a else None) or [],
            "backfill": (_backfill_hint(project, scene) if (s.get("key") == "08" and scene) else None),
            "outputs": _outputs(project, step_obj, scene, episode),
        })
    for x in out:
        if x.get("key") == "09" and scene:
            mixed = pack_mixed(project, scene)
            if mixed:
                x["blocked"] = list(x.get("blocked") or []) + mixed
    # 自身成果的上游过期，也视为没 ready
    for x in out:
        if x["staleDeps"]:
            x["blocked"] = list(x["blocked"]) + [
                "上游已更新：" + "；".join(
                    f"{r['path'].split('/')[-1]}（{r['reason']}）" for r in x["staleDeps"][:3])
            ]
    eps = episodes_of(project)
    cur_ep = episode or (scene_episode(project, scene) if scene else None)
    return {"scene": scene, "episode": cur_ep, "episodes": eps, "steps": out}


def guard_script(project: Path):
    """兼容两种项目技能布局：
    - 嵌套：.agents/skills/<包名>/ai-film-router/scripts/artifact_guard.py
    - 扁平：.agents/skills/ai-film-router/scripts/artifact_guard.py
    """
    root = project / ".agents/skills"
    cands = list(root.glob("*/ai-film-router/scripts/artifact_guard.py"))
    cands += list(root.glob("ai-film-router/scripts/artifact_guard.py"))
    cands = sorted(set(cands), key=lambda p: p.stat().st_mtime)
    return cands[-1] if cands else None


def _run_guard(project: Path, args: list):
    script = guard_script(project)
    if not script:
        raise RuntimeError("项目内找不到 .agents/skills/*/ai-film-router/scripts/artifact_guard.py")
    r = subprocess.run([sys.executable, str(script)] + args, cwd=str(script.parent),
                       capture_output=True, text=True, timeout=60)
    text = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0:
        raise RuntimeError(text.strip()[-800:] or f"artifact_guard 退出 {r.returncode}")
    return text.strip()


PROMPT_KIND = "09 视频提示词"
STATUS_ENUM = {"planning", "compiled"}
FORMAT_ENUM = {"MiniMax H3", "Seedance 2.5", "Seedance 2.0"}


def _headings(txt: str):
    """正文里的单元标题：id -> (时长, 镜号)。

    解析规则与生成台共用 unitslib.prompt_units（两种标题写法都认）；
    没有时长/镜号就记 None/""，由校验报「标题缺少…」，而不是整条静默跳过。
    """
    return {u["id"]: (u["seconds"], u["shots"]) for u in unitslib.prompt_units(txt)}


def space_table(project: Path, scene: str) -> dict:
    """解析空间图里的机位表：镜号 -> {camera, person, light}。

    空间图压成表格后，机位侧是必填的英文关键词，提示词必须逐字使用。
    没有表格（旧版散文空间图）时返回空字典，校验自动跳过。
    """
    d = project / "08-镜头规划" / scene
    f = None
    if d.is_dir():
        cands = list(d.glob("scene-space-map*.md"))
        cands.sort(key=lambda x: int(re.search(r"-v(\d+)", x.name).group(1)) if re.search(r"-v(\d+)", x.name) else 0)
        f = cands[-1] if cands else None
    if not f:
        return {}
    out = {}
    for m in re.finditer(r"^\|\s*(SH\d{3})\s*\|([^\n]*)$", f.read_text(encoding="utf-8"), re.M):
        cells = [c.strip() for c in m.group(2).split("|")]
        if len(cells) < 3:
            continue
        out[m.group(1)] = {"camera": cells[0], "person": cells[1], "light": cells[2]}
    return out


def validate_prompt_file(project: Path, rel: str, scene: str) -> list:
    """登记视频提示词前的校验。返回问题清单，空表示通过。"""
    import vjobs
    f = project / rel
    if not f.is_file():
        return ["文件不存在"]
    txt = f.read_text(encoding="utf-8")
    units, err = vjobs.shots_block(txt)
    if err:
        return [err]
    space = space_table(project, scene)
    bodies = {}
    for bm in re.finditer(r"^### (U\d{1,3}(?:-[A-Z])?)[^\n]*\n(.*?)(?=^### |\Z)", txt, re.S | re.M):
        bodies[bm.group(1)] = bm.group(2)
    heads = _headings(txt)
    problems = []
    ids = [u.get("id") for u in units]
    if sorted(ids) != sorted(heads.keys()):
        problems.append(f"单元 id 与正文标题不一致：块 {ids} / 标题 {sorted(heads)}")
    if len(set(ids)) != len(ids):
        problems.append("单元 id 有重复")
    for u in units:
        uid = u.get("id")
        h = heads.get(uid)
        if h:
            if h[0] is None:
                problems.append(f"{uid}: 标题里没有「时长(秒)」，无法核对 duration")
            else:
                ok_dur = abs(float(u.get("duration") or 0) - float(h[0])) <= 0.15   # 一帧≈0.042s，允许取整误差
                if not ok_dur:
                    problems.append(f"{uid}: duration={u.get('duration')} 与标题 {h[0]} 秒不一致")
            def _short(tokens):
                """SC01-S010 / S010 / SH001 都归一成 S010。"""
                out = []
                for s in tokens:
                    m2 = re.search(r"S(\d{3})", s or "")
                    if m2:
                        out.append("S" + m2.group(1))
                return out

            want_ids = _short([str(x) for x in (u.get("shotIds") or [])])
            head_ids = _short(re.findall(r"[A-Z]{1,2}\d*-?S\d{3}|S\d{3}", h[1] or ""))
            if not head_ids:
                problems.append(f"{uid}: 标题里没有镜号，无法核对 shotIds")
            elif want_ids != head_ids:
                problems.append(f"{uid}: shotIds={u.get('shotIds')} 与标题镜号 {h[1]} 不一致")
        for key in ("referenceImages", "referenceAudios"):
            for pth in u.get(key) or []:
                if not (project / pth).exists():
                    problems.append(f"{uid}: {key} 文件不存在 {pth}")
        if u.get("promptStatus") not in STATUS_ENUM:
            problems.append(f"{uid}: promptStatus 非法 {u.get('promptStatus')}")
        if u.get("promptFormat") not in FORMAT_ENUM:
            problems.append(f"{uid}: promptFormat 非法 {u.get('promptFormat')}")
        # 机位侧必须逐字引用空间图；人物位置有值时同样逐字
        for sid in (u.get("shotIds") or []):
            row = (space or {}).get(str(sid))
            if not row:
                continue
            body_text = bodies.get(str(uid), "") or (u.get("prompt") or "")
            cam = row.get("camera") or ""
            if cam and cam not in ("—", "-") and cam.lower() not in body_text.lower():
                problems.append(f"{uid}: 提示词没有逐字使用空间图的机位侧「{cam}」")
            per = row.get("person") or ""
            if per and per not in ("—", "-") and per.lower() not in body_text.lower():
                problems.append(f"{uid}: 提示词没有逐字使用空间图的人物位置「{per}」")
        if u.get("control") and u.get("promptStatus") == "compiled":
            problems.append(f"{uid}: 实验单元不能是 compiled")
        cf = u.get("chainFrom")
        if cf and (cf not in heads or cf == uid):
            problems.append(f"{uid}: chainFrom 指向不存在的单元 {cf}")
    # 模型与来源一致
    for key in ("modelId", "promptFormat"):
        vals = {u.get(key) for u in units}
        if len(vals) > 1:
            problems.append(f"各单元 {key} 不一致：{vals}")
    src = units[0].get("sourceShotPlan")
    su = units[0].get("sourceGenerationUnits")
    for label, path in (("sourceShotPlan", src), ("sourceGenerationUnits", su)):
        if not path:
            problems.append(f"缺少 {label}")
            continue
        full = project / path
        if not full.exists():
            problems.append(f"{label} 指向的文件不存在：{path}")
            continue
        from_ver = _ver(path)
        if from_ver:
            fam = re.sub(r"-v\d{3}(?:-\d+)?\.md$", "", path)
            newer = [a["path"] for a in _all(project)
                     if re.sub(r"-v\d{3}(?:-\d+)?\.md$", "", a.get("path", "")) == fam
                     and _ver(a.get("path", "")) > from_ver]
            if newer:
                problems.append(f"{label} 指向旧版本 {path.split('/')[-1]}（存在更新版 {newer[0].split('/')[-1]}）")

    # 数据块必须能由 08 的 units 文件重新生成（唯一事实源）
    if su and (project / su).is_file():
        try:
            import unitslib as _ul
            built = _ul.build_block(project, project / su, None)
            want = _ul.normalize({"schemaVersion": built.get("schemaVersion", 1), "units": built["units"]})
            have = _ul.normalize({"schemaVersion": 1, "units": units})
            if want != have:
                problems.append("shotcall-units 数据块与 08 的 units 文件不一致；请用 tools/units_block.py 重新生成")
        except Exception as e:
            problems.append(f"无法用 units 文件重建数据块：{str(e)[:80]}")
    return problems


def _kind_for(step, rel: str) -> str:
    """同一张卡的多个产出共用 kind 会互相顶掉当前版，这里按路径取各自 kind。"""
    for x in (step.get("extra") or []):
        if re.search(x["pattern"], rel or ""):
            return x.get("kind") or step["kind"]
    return step["kind"]


def _extra_deps(step, rel: str, project: Path, scene: str) -> list:
    """附带产出自己的依赖：如生成单元必须依赖同场镜头表。"""
    for x in (step.get("extra") or []):
        if not re.search(x["pattern"], rel or ""):
            continue
        need = x.get("deps") or []
        out = []
        for spec in need:
            if spec == "primary":
                a = _latest(project, step, scene if step["scope"] == "{scene}" else None)
                if a:
                    out.append(a["path"])
            elif spec == "units":
                # 提示词必须直接依赖同场、同模型的生成单元
                units_def = next((x for x in (step.get("extra") or [])
                                  if (x.get("label") or "").startswith("生成单元")), None)
                best = None
                if units_def:
                    for a in _all(project):
                        mm = re.search(units_def["pattern"], a.get("path", "") or "")
                        if not mm:
                            continue
                        v = int(mm.group(2))
                        if best is None or v > best[0]:
                            best = (v, a["path"])
                if best:
                    out.append(best[1])
            elif spec == "acting":
                a = _latest(project, BY_KEY["08"], scene)
                if a:
                    out.append(a["path"])
        return out
    return []


def validate_storyboard_fields(project: Path, scene: str, path: Path = None) -> list:
    """分镜字段契约：缺字段/重复字段/时长解析不了，都算不合格。

    校验对象是「要登记的这一份」，不是当前确认版；
    否则新版缺字段会被旧版掩盖，旧版有问题又会拦住修正版。

    解析不到任何镜头也算不合格：空文件、标题格式错都会让下游读到零镜。
    """
    try:
        import scenes as _sc
    except Exception:
        return []
    shots = _sc.shot_details(project, scene, Path(path) if path else None)
    if not shots:
        return ["没有解析到任何镜头（检查 ### Shot SCxx-Sxxx 标题）"]
    bad = []
    for sh in shots:
        for e in sh.get("fieldErrors") or []:
            bad.append(f"{sh['id']} {e}")
    return bad


def register(project: Path, step_key: str, scene: str = "N001", path: str = None, outcome: str = "passed", episode: str = None):
    step = BY_KEY.get(step_key)
    if not step:
        raise ValueError("未知流程")
    ep = episode or (scene_episode(project, scene) if scene else None)
    rel = path or _new_file(project, step, scene if step["scope"] == "{scene}" else None, ep)
    if not rel:
        raise ValueError("没有发现新的 vNNN 文件；请先让 Agent 写盘")
    p = (project / rel).resolve()
    if not str(p).startswith(str(project.resolve()) + "/") or not p.is_file():
        raise ValueError("文件不在项目内或不存在")
    # 09：数据块由导演台生成，Agent 不写块（外部 Agent 看不到工作台仓库）
    if step.get("key") == "09" and rel.endswith(".md") and ".zh.md" not in rel:
        try:
            import unitslib as _ul
            rec = None
            for a in _all(project):
                if a.get("kind") == "08 生成单元" and a.get("scope") == scene:
                    if rec is None or _ver(a.get("path", "")) > _ver(rec.get("path", "")):
                        rec = a
            if not rec:
                raise ValueError("没有已登记的 08 生成单元，无法生成数据块")
            units_rel = rec["path"]
            blk = _ul.build_block(project, project / units_rel, None)
            block = "```shotcall-units\n" + _ul.normalize(blk) + "\n```"
            txt = p.read_text(encoding="utf-8")
            if "```shotcall-units" in txt:
                txt = re.sub(r"```shotcall-units\n\{.*?\}\n```", block, txt, flags=re.S)
            else:
                txt = txt.rstrip() + "\n\n" + block + "\n"
            p.write_text(txt, encoding="utf-8")
        except Exception as e:
            raise ValueError(f"自动生成 shotcall-units 失败：{str(e)[:120]}")

    if step["scope"] == "{scene}":
        scope = scene
    elif step["scope"] == "{episode}":
        scope = ep or scene_episode(project, scene) or "E001"
    else:
        scope = step["scope"]
    # 一律把「已算好的场景与集号」传下去，由每个依赖自己的 scope 决定怎么过滤。
    # 以前只在当前步骤是 {scene}/{episode} 时才传，导致 07（全项目）
    # 拿不到 E002 的 05 四件，登记时一条 --depends-on 都没有。
    reg_scene = scene if scene else (scope if re.fullmatch(r"N\d{3}", str(scope or "")) else None)
    deps = _inputs(project, step, reg_scene,
                   episode=ep or (scope if re.fullmatch(r"E\d{3}", str(scope or "")) else None))
    deps += _extra_deps(step, rel, project, scene)
    deps = list(dict.fromkeys(deps))
    kind = _kind_for(step, rel)
    if kind == "09 参考图映射":
        # 有绑定图却在映射里写"无图/仅用文字"，等于静默排除已生成的素材
        import assetsdb as _adb
        bmap = _adb.parse_bindings(project)
        text = (project / rel).read_text(encoding="utf-8")
        excluded = []
        for aid, rec in bmap.items():
            img = rec.get("image")
            if not img:
                continue
            for line in text.splitlines():
                if aid not in line:
                    continue
                if ("无图" in line) or ("仅用" in line and "文字" in line):
                    excluded.append(aid)
                    break
        if excluded:
            raise ValueError("参考图映射排除了已有绑定图的资产：" + "、".join(sorted(set(excluded))) +
                             "；如确需排除，先解除绑定或在卡片里写明理由并改为人工确认")
    if kind == PROMPT_KIND:
        problems = validate_prompt_file(project, rel, scene)
        if problems:
            raise ValueError("提示词文件校验未通过：" + "；".join(problems[:6]))
    if kind == "08 分镜":
        bad = validate_storyboard_fields(project, scene, project / rel)
        if bad:
            raise ValueError("分镜字段不符合契约：" + "；".join(bad[:8])
                             + f"（共 {len(bad)} 处）")
    if step.get("register") == "conclusion":
        args = ["register-conclusion", "--project", str(project), "--kind", kind,
                "--scope", scope, "--path", rel, "--outcome", outcome]
    else:
        args = ["register-draft", "--project", str(project), "--kind", kind,
                "--scope", scope, "--path", rel]
    for d in deps:
        args += ["--depends-on", d]
    out = _run_guard(project, args)
    companion = None
    # 08 分镜 → 连带登记连续性台账（台账随分镜确认）
    if step.get("key") == "08":
        mboard = re.search(r"storyboard-v(\d{3})", rel)
        if mboard:
            ledger = f"08-镜头规划/{scene}/continuity-ledger-v{mboard.group(1)}.json"
            if (project / ledger).is_file():
                try:
                    _run_guard(project, ["register-draft", "--project", str(project),
                                         "--kind", "08 连续性台账", "--scope", scope, "--path", ledger]
                               + sum([["--depends-on", d] for d in deps], []))
                    companion = ledger
                except Exception:
                    pass

    # 中文审核稿：作为配套件一起登记，确认主文件时一起确认
    if step.get("key") == "09" and rel.endswith(".md") and ".zh.md" not in rel:
        zh = rel[:-3] + ".zh.md"
        if (project / zh).is_file():
            try:
                _run_guard(project, ["register-draft", "--project", str(project),
                                     "--kind", "09 中文审核稿", "--scope", scope, "--path", zh]
                           + sum([["--depends-on", d] for d in deps], []))
                companion = zh
            except Exception:
                companion = None
    _all_drop()
    return {"ok": True, "path": rel, "output": out, "companion": companion}


def _is_confirmed(rec: dict) -> bool:
    """成果是否「已确认-当前」。

    _all() 返回的是归一化状态（confirmed），登记表原文是「已确认-当前」；
    两边都要认，否则会写出永远为假的条件。
    """
    return (rec.get("status") in ("confirmed", "已确认-当前")
            or rec.get("statusText") == "已确认-当前")


def _family_latest(project: Path, dep_path: str, require_confirmed: bool = False) -> str:
    """同一家族里版本号最大的已登记文件（没有则返回原路径）。

    require_confirmed=True 时只在「已确认-当前」里找：
    把依赖指到一版还没确认的草稿，会让下游永远等一个不会生效的上游。
    """
    import artifacts as _art
    fam, ver = _art.family_of(dep_path)
    best, best_ver = dep_path, ver
    for a in _all(project):
        f2, v2 = _art.family_of(a.get("path", ""))
        if f2 != fam or v2 <= best_ver:
            continue
        if require_confirmed and not _is_confirmed(a):
            continue
        best, best_ver = a["path"], v2
    return best


def _file_unchanged(project: Path, rec: dict) -> bool:
    p = project / rec.get("path", "")
    if not p.is_file():
        return False
    want = rec.get("sha256")
    if not want:
        return True
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest() == want


def _restore_status_after_ack(project: Path, rec: dict, deps: list, data: dict) -> bool:
    """上游认可后把状态恢复成「已确认-当前」，前提是真的可以确认。

    白名单：只有「本来就是 current.confirmed 的那一份」能被认可恢复。
    草稿、历史旧版、已被同族新版取代的记录，一律不许借这条路变成已确认。
    """
    if rec.get("status") != "已过期-禁止使用":
        return False

    key = "::".join([rec.get("kind", ""), rec.get("scope", ""), rec.get("model", "")])
    cur = (data.get("current") or {}).get(key) or {}
    path = rec.get("path", "")
    if cur.get("confirmed") != path:
        family_has_newer = False
        try:
            import artifacts as _art
            fam, ver = _art.family_of(path)
            for a in data.get("artifacts") or []:
                f2, v2 = _art.family_of(a.get("path", ""))
                if f2 == fam and v2 > ver and a.get("status") == "已确认-当前":
                    family_has_newer = True
            lead = family_has_newer
        except Exception:
            lead = False
        if lead:
            # 同族已有新版成为当前 → 这份是历史版本，不是待复核
            rec["status"] = "历史已替代"
            rec.pop("stale_reason", None)
            return False
        rec["stale_reason"] = "这份不是当前确认版，不能通过「认可上游」恢复；请确认或新建版本"
        return False

    if not _file_unchanged(project, rec):
        rec["stale_reason"] = "文件内容已改动，需重新确认"
        return False
    by_path = {a.get("path"): a for a in (data.get("artifacts") or [])}
    bad = []
    for dep in deps:
        drec = by_path.get(dep)
        if drec is None:
            bad.append(f"{dep}（未登记）")
        elif drec.get("status") != "已确认-当前":
            bad.append(f"{dep}（{drec.get('status')}）")
        elif not _file_unchanged(project, drec):
            bad.append(f"{dep}（内容已改动）")
    if bad:
        rec["stale_reason"] = "上游尚未确认：" + "；".join(bad[:3])
        return False
    rec["status"] = "已确认-当前"
    rec.pop("stale_reason", None)
    rec["reviewedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    if cur.get("confirmed") == rec.get("path"):
        cur["status"] = "已确认-当前"
    return True


def ack_upstream(project: Path, step_key: str, scene: str = "N001", path: str = None,
                 episode: str = None):
    """认可上游更新：把这份成果的 depends_on 改成上游当前最新版，保持原有确认状态。

    只改登记表里的依赖指向，不动文件内容、不动 sha、不动审批记录。
    """
    import json as _json
    step = BY_KEY.get(step_key)
    if not step:
        raise ValueError("未知流程")
    rel = path
    if not rel:
        a = _latest(project, step, scene if step["scope"] == "{scene}" else None,
                    episode=episode if step["scope"] == "{episode}" else None)
        if not a:
            raise ValueError("没有已登记的成果可认可")
        rel = a["path"]

    f = project / artifacts.STATE_FILE
    if not f.exists():
        raise ValueError("登记表不存在")
    d = _json.loads(f.read_text(encoding="utf-8"))
    rec = next((a for a in d.get("artifacts") or [] if a.get("path") == rel), None)
    if not rec:
        raise ValueError("这份成果还没登记，不能认可上游")

    # 上游链上还有过期的：先逐层认可上游，否则恢复时会被“上游尚未确认”卡住
    by = {a.get("path"): a for a in d.get("artifacts") or []}
    chain = [x for x in _ack_order(by, [rel]) if x != rel]
    upstream_done = []
    if chain:
        got = ack_many(project, chain)
        upstream_done = [x.get("path") for x in got.get("acked") or []]
        d = _json.loads(f.read_text(encoding="utf-8"))
        rec = next((a for a in d.get("artifacts") or [] if a.get("path") == rel), None)

    before = list(rec.get("depends_on") or [])
    after, changes = [], []
    for dep in before:
        new = _family_latest(project, dep, require_confirmed=True)
        after.append(new)
        if new != dep:
            changes.append({"from": dep, "to": new})
    if not changes:
        # 依赖已经指向新版，但状态可能还没回正（这是它一直卡在过期的原因）
        before_status = rec.get("status")
        restored = _restore_status_after_ack(project, rec, rec.get("depends_on") or [], d)
        if restored or rec.get("status") != before_status:
            rec["ackedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            f.write_text(_json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            _all_drop()
            note = ("依赖已是最新，已把状态恢复为已确认-当前" if restored
                    else f"同族已有新版成为当前，已标记为{rec.get('status')}")
            if upstream_done:
                note = f"已先认可上游 {len(upstream_done)} 份；" + note
            res = {"ok": True, "path": rel, "changes": [], "note": note}
            if upstream_done:
                res["upstream"] = upstream_done
            return res
        res = {"ok": True, "path": rel, "changes": [], "note": "依赖已经是最新，无需改动"}
        if upstream_done:
            res["upstream"] = upstream_done
            res["note"] = f"已先认可上游 {len(upstream_done)} 份"
        return res

    rec["depends_on"] = list(dict.fromkeys(after))
    rec["ackedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")

    # 认可上游 = 用新版上游重新核对过，状态要回到「已确认-当前」。
    # 以前只改 depends_on 不清状态，成果会永远停在「已过期-禁止使用」，
    # 而且 confirm 又要求状态是草稿，于是彻底卡死。
    before_status = rec.get("status")
    restored = _restore_status_after_ack(project, rec, after, d)

    f.write_text(_json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    if restored:
        changes.append({"from": "(已过期-禁止使用)", "to": "已确认-当前"})
    elif rec.get("status") != before_status:
        changes.append({"from": before_status, "to": rec.get("status")})

    log = store.state_dir(project) / "upstream-acks.jsonl"
    with open(log, "a", encoding="utf-8") as out:
        out.write(_json.dumps({"at": rec["ackedAt"], "path": rel, "changes": changes},
                              ensure_ascii=False) + "\n")
    _all_drop()
    out2 = {"ok": True, "path": rel, "changes": changes}
    if upstream_done:
        out2["upstream"] = upstream_done
        out2["note"] = f"已先认可上游 {len(upstream_done)} 份"
    return out2


ASSET_DOC_RE = re.compile(r"^07-图像资产/assets-v(\d{3})(?:-\d+)?\.md$")


def _asset_doc_bindings(project: Path, rel: str):
    """读某版资产总表的「当前绑定」机器表：{资产ID: 图片路径}；读不到返回 None。"""
    import assetsdb
    f = project / rel
    if not f.is_file():
        return None
    txt = f.read_text(encoding="utf-8")
    if assetsdb.BIND_BEGIN not in txt:
        return None
    seg = txt[txt.index(assetsdb.BIND_BEGIN):]
    if assetsdb.BIND_END in seg:
        seg = seg[:seg.index(assetsdb.BIND_END)]
    out = {}
    for line in seg.splitlines():
        m = re.match(r"\|\s*([A-Z]\d{2}(?:-[A-Z])?)\s*\|[^|]*\|\s*(.*?)\s*\|", line)
        if not m:
            continue
        img = m.group(2).strip().strip("`").strip()
        out[m.group(1)] = "" if img in ("—", "-", "") else img
    return out


def _units_used_assets(project: Path, rel: str):
    """units 表里实际引用的图像资产（身份图/场景图；跳过待补）。"""
    f = project / rel
    if not f.is_file():
        return None
    import unitslib as _ul
    try:
        _, rows = _ul.parse_table(f.read_text(encoding="utf-8"))
    except Exception:
        return None
    ids = set()
    for r in rows:
        for col in ("身份图", "场景图"):
            for seg in re.split(r"[；;]", _ul.cell(r, col) or ""):
                if "待补" in seg:
                    continue
                for aid in _ul.split_ids(seg):
                    ids.add(_ul.asset_short_id(aid))
    return ids


def _prompt_used_assets(project: Path, rel: str):
    """09 提示词数据块里实际引用的图像资产。"""
    f = project / rel
    if not f.is_file():
        return None
    import vjobs as _vj
    units, err = _vj.shots_block(f.read_text(encoding="utf-8"))
    if err:
        return None
    ids = set()
    for u in units:
        for r in (u.get("referenceImageRoles") or []):
            if isinstance(r, dict):
                ids.add(str(r.get("assetId") or r.get("label") or ""))
        for aid in (u.get("assetIds") or []):
            ids.add(str(aid))
    out = set()
    for aid in ids:
        aid = str(aid or "").split("--")[-1].split("／")[-1].strip()
        if aid:
            out.add(aid)
    return out


def _used_image_assets(project: Path, rec: dict):
    """成果实际用到的图像资产；None = 判断不了（保持旧的严格判定）。"""
    kind = str(rec.get("kind") or "")
    rel = str(rec.get("path") or "")
    if "音色" in kind or "音色参考" in rel:
        return set()                       # 音色资产与候选图无关
    if kind.endswith("生成单元"):
        return _units_used_assets(project, rel)
    if kind.startswith("09 "):
        main = rel[:-6] + ".md" if rel.endswith(".zh.md") else rel
        return _prompt_used_assets(project, main)
    m = re.search(r"^08-镜头规划/(N\d{3})/.*?-v(\d{3})(?:-\d+)?\.[a-z]+$", rel)
    if kind.startswith("08 ") and m:
        # 同一套 08 是整体重跑的：由同版 units 决定这一套是否真的受影响
        return _units_used_assets(project, f"08-镜头规划/{m.group(1)}/units-v{m.group(2)}.md")
    return None


def repair_after_assets_bump(project: Path, new_rel: str) -> list:
    """资产总表换版后，把「引用到的资产没变」的成果恢复成已确认-当前。

    确认新 assets-vNNN 时，artifact_guard 会把依赖旧版的成果一律标成
    已过期-禁止使用；这里按成果实际引用的资产逐一比对绑定：
    只有用到的图真的换了才留在过期，其余自动重新认可，并写 upstream-acks 审计。
    """
    if not ASSET_DOC_RE.match(new_rel or ""):
        return []
    f = project / artifacts.STATE_FILE
    if not f.exists():
        return []
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return []
    arts = d.get("artifacts") or []
    old_rels = {a.get("path") for a in arts
                if a.get("status") == "历史已替代" and ASSET_DOC_RE.match(a.get("path") or "")}
    old_rels.discard(new_rel)
    if not old_rels:
        return []
    new_map = _asset_doc_bindings(project, new_rel)
    if new_map is None:
        return []
    by_path = {a.get("path"): a for a in arts}
    map_cache, restored = {}, []
    now = time.strftime("%Y-%m-%dT%H:%M:%S")

    def _old_of(a):
        return next((x for x in (a.get("depends_on") or []) if x in old_rels), None)

    progress = True
    while progress:
        progress = False
        for a in arts:
            if a.get("status") != "已过期-禁止使用":
                continue
            old = _old_of(a)
            if not old:
                continue
            ids = _used_image_assets(project, a)
            if ids is None:
                continue
            if old not in map_cache:
                map_cache[old] = _asset_doc_bindings(project, old)
            old_map = map_cache[old]
            if old_map is None:
                continue
            if any(old_map.get(i) != new_map.get(i) for i in ids):
                continue                   # 用到的图真换了，必须重跑
            # 其它依赖还有过期就不急着恢复，等下一轮（先恢复上游）
            blocked = False
            for dep in a.get("depends_on") or []:
                if dep in (old, new_rel):
                    continue
                r = by_path.get(dep)
                if r is not None and r.get("status") == "已过期-禁止使用":
                    blocked = True
                    break
            if blocked:
                continue
            a["depends_on"] = [new_rel if x == old else x for x in (a.get("depends_on") or [])]
            a["status"] = "已确认-当前"
            a.pop("stale_reason", None)
            a["ackedAt"] = now
            restored.append(a.get("path"))
            by_path[a.get("path")] = a
            progress = True
        # 第二类：只是因为某个上游临时过期而变红（不是换版），上游恢复后一起恢复
        for a in arts:
            if a.get("status") != "已过期-禁止使用":
                continue
            m2 = re.match(r"上游尚未确认：(.+?)（已过期-禁止使用）", str(a.get("stale_reason") or ""))
            if not m2:
                continue
            dep = m2.group(1)
            if (by_path.get(dep) or {}).get("status") != "已确认-当前":
                continue
            if any((by_path.get(x) or {}).get("status") == "已过期-禁止使用"
                   for x in (a.get("depends_on") or []) if x != dep):
                continue
            a["status"] = "已确认-当前"
            a.pop("stale_reason", None)
            a["ackedAt"] = now
            restored.append(a.get("path"))
            by_path[a.get("path")] = a
            progress = True
    if not restored:
        return []
    for cur in (d.get("current") or {}).values():
        if cur.get("status") == "已过期-禁止使用" and cur.get("confirmed") in restored:
            cur["status"] = "已确认-当前"
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        log = store.state_dir(project) / "upstream-acks.jsonl"
        with open(log, "a", encoding="utf-8") as out:
            out.write(json.dumps({"at": now, "auto": True, "assets": new_rel,
                                  "restored": restored}, ensure_ascii=False) + "\n")
    except Exception:
        pass
    _all_drop()
    return restored


def _ack_order(by: dict, roots: list) -> list:
    """依赖链上已过期的成果，最深（最上游）优先；roots 放最后。"""
    out, seen = [], set()

    def walk(p):
        if p in seen:
            return
        seen.add(p)
        rec = by.get(p)
        if not rec:
            return
        for dep in rec.get("depends_on") or []:
            walk(dep)
        if rec.get("status") == "已过期-禁止使用":
            out.append(p)

    for r in roots:
        walk(r)
    return list(dict.fromkeys(out))


BACKFILL_KINDS = [("08 表演主稿", "acting"), ("08 分镜", "storyboard"),
                  ("08 连续性台账", "continuity-ledger"), ("08 生成单元", "units"),
                  ("08 素材需求", "asset-needs")]


def _ready_backfill(project: Path, scene: str) -> dict:
    """已绑定、图也存在的补图槽：{需求编号: 资产ID}。

    作者定的规则是「绑定即认可」，已经没有核对这一步；
    这里再看 checked 会让回填永远找不到可用槽。
    """
    import assetsdb
    import assetneeds as _an
    bindings = assetsdb.parse_bindings(project)
    out = {}
    for sc in _an.merged(project):
        if sc.get("scene") != scene:
            continue
        for n in sc.get("needs") or []:
            for slot in n.get("slots") or []:
                aid = str(slot.get("assetId") or "").strip()
                if not (slot.get("bound") and aid):
                    continue
                if not (bindings.get(aid) or {}).get("image"):
                    continue
                out[str(slot.get("sourceNeed") or n.get("id") or "")] = aid
    return out


def _dropped_needs(project: Path, scene: str) -> list:
    """已经不补（已裁决）的需求：回填时把它们对应的「待补」直接删掉。"""
    import assetneeds as _an
    out = []
    for sc in _an.merged(project):
        if sc.get("scene") != scene:
            continue
        for n in sc.get("needs") or []:
            if n.get("status") == "已裁决" or n.get("drop"):
                out.append(str(n.get("id")))
    return out


def backfill_units(project: Path, scene: str = "N001") -> dict:
    """把已核对已绑定的补图机械回填进 units，产出新版 08（不调 Agent）。

    08 五件必须同版：只改 units 里的「待补（ANxx …）」与 asset-needs 末尾的回填记录，
    acting/storyboard/ledger 原样复制到下一版。新版本只登记为草稿，仍需导演确认。
    """
    arts = _all(project)
    cur = {}
    for kind, _slug in BACKFILL_KINDS:
        cand = [a for a in arts if a.get("kind") == kind and a.get("scope") == scene
                and _is_confirmed(a)]
        if not cand:
            raise ValueError(f"缺少已确认的 {kind}（{scene}），先把 08 这一版确认齐")
        cand.sort(key=lambda a: _ver(a["path"]))
        cur[kind] = cand[-1]
    vers = {kind: _ver(rec["path"]) for kind, rec in cur.items()}
    if len(set(vers.values())) != 1:
        raise ValueError("08 五件不同版，先统一：" +
                         "、".join(f"{k}=v{v:03d}" for k, v in vers.items()))
    ver = next(iter(vers.values()))
    newv = ver + 1

    ready = _ready_backfill(project, scene)
    dropped = _dropped_needs(project, scene)
    if not ready and not dropped:
        raise ValueError("没有已核对且已绑定的补图：先在补图需求里勾完核对项并绑定图片")

    def sub_refs(text: str) -> tuple:
        """把「待补（ANxx …）」换成资产 ID，返回 (新文本, 命中列表)。"""
        hits, out_txt = [], text
        for need, aid in ready.items():
            pat = re.compile(r"待补[（(]" + re.escape(need) + r"[^）)\n]*[）)]")
            if not pat.search(out_txt):
                continue
            out_txt = pat.sub(aid, out_txt)
            hits.append({"need": need, "asset": aid})
        return out_txt, hits

    units_rel = cur["08 生成单元"]["path"]
    original = (project / units_rel).read_text(encoding="utf-8")
    txt, replaced = sub_refs(original)
    dropped_applied = []
    for need in dropped:
        pat = re.compile(r"[；;]?\s*待补[（(]" + re.escape(need) + r"[^）)\n]*[）)]")
        if not pat.search(txt):
            continue
        lines = []
        for line in txt.splitlines():
            if line.startswith("| U") and pat.search(line):
                cells = line.split("|")
                for i, c in enumerate(cells):
                    if pat.search(c):
                        c2 = pat.sub("", c)
                        cells[i] = c2 if c2.strip() else " 无 "
                line = "|".join(cells)
            lines.append(line)
        txt = "\n".join(lines) + ("\n" if original.endswith("\n") else "")
        dropped_applied.append(need)
    if not replaced and not dropped_applied:
        raise ValueError("units 里已经没有这些需求的「待补」，无需回填")

    base = Path(units_rel).parent.as_posix()
    created, ledger_new = [], None
    for kind, _slug in BACKFILL_KINDS:
        old_rel = cur[kind]["path"]
        old_name = Path(old_rel).name
        new_name = re.sub(r"-v\d{3}(?:-\d+)?\.", f"-v{newv:03d}.", old_name, count=1)
        new_rel = f"{base}/{new_name}"
        if (project / new_rel).exists():
            raise ValueError(f"{new_rel} 已存在，先处理同名文件")
        content = (project / old_rel).read_text(encoding="utf-8")
        if kind == "08 生成单元":
            content = txt
        elif kind in ("08 分镜", "08 连续性台账", "08 表演主稿"):
            # 只换素材引用：否则会出现「units 已写 L10-A，分镜和台账还写待补」
            content, _ = sub_refs(content)
            if kind == "08 连续性台账":
                content = re.sub(r'"version"\s*:\s*"v?\d{3}"',
                                 f'"version": "v{newv:03d}"', content, count=1)
        elif kind == "08 素材需求":
            content, _ = sub_refs(content)
            # 只改卡片的状态行，不碰表格里的「缺什么」——
            # 那一列参与需求指纹，改一个字身份就变，绑定会丢。
            for r in replaced:
                content = re.sub(
                    r"(^## " + re.escape(r["need"]) + r"\b[^\n]*\n+状态[:：])\s*缺图[^\n]*",
                    lambda m_, a=r["asset"]: m_.group(1) + f"已回填（{a}）",
                    content, count=1, flags=re.M)
            tail = ["", f"## 回填记录（v{newv:03d}）", ""]
            tail += [f"- {r['need']} → {r['asset']}" for r in replaced]
            tail += [f"- {need} → 不补（已裁决），删掉对应待补" for need in dropped_applied]
            content = content.rstrip() + "\n" + "\n".join(tail) + "\n"
        (project / new_rel).write_text(content, encoding="utf-8")
        created.append((kind, new_rel))

    drafts, errors = [], []
    for kind, rel in created:
        if kind == "08 连续性台账":
            continue                      # 登记分镜时会连带登记台账
        try:
            out = register(project, "08", scene, rel)
            drafts.append(out.get("path"))
        except Exception as e:
            errors.append(f"{rel}：{e}")
    _all_drop()
    if errors:
        raise ValueError("新版部分登记失败：" + "；".join(errors[:3]))
    return {"ok": True, "version": f"v{newv:03d}",
            "created": [rel for _, rel in created],
            "drafts": drafts, "replaced": replaced, "dropped": dropped_applied}


def ack_many(project: Path, paths: list) -> dict:
    """批量认可上游：把给定成果的依赖指到最新确认版，能恢复的恢复为已确认-当前。

    只改登记表的依赖指向与状态，不动文件内容/sha/审批记录；每份成果都写一条审计。
    """
    f = project / artifacts.STATE_FILE
    if not f.exists():
        raise ValueError("登记表不存在")
    d = json.loads(f.read_text(encoding="utf-8"))
    by = {a.get("path"): a for a in (d.get("artifacts") or [])}
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    done, skipped, log_rows = [], [], []
    for rel in dict.fromkeys(paths or []):
        rec = by.get(str(rel))
        if not rec:
            skipped.append({"path": rel, "reason": "未登记"})
            continue
        changes = []
        after = []
        for dep in rec.get("depends_on") or []:
            new = _family_latest(project, dep, require_confirmed=True)
            after.append(new)
            if new != dep:
                changes.append({"from": dep, "to": new})
        before_status = rec.get("status")
        if changes:
            rec["depends_on"] = list(dict.fromkeys(after))
        restored = False
        if changes or rec.get("status") == "已过期-禁止使用":
            rec["ackedAt"] = now
            restored = _restore_status_after_ack(project, rec, rec.get("depends_on") or [], d)
        if not changes and not restored and rec.get("status") == before_status:
            skipped.append({"path": rec.get("path"), "reason": "依赖已是最新"})
            continue
        done.append({"path": rec.get("path"), "changes": changes,
                     "restored": bool(restored), "status": rec.get("status")})
        log_rows.append({"at": now, "path": rec.get("path"), "changes": changes})
    if not done:
        return {"ok": True, "acked": [], "skipped": skipped}
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        log = store.state_dir(project) / "upstream-acks.jsonl"
        with open(log, "a", encoding="utf-8") as out:
            for row in log_rows:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception:
        pass
    _all_drop()
    return {"ok": True, "acked": done, "skipped": skipped}


def confirm_path(project: Path, path: str):
    """确认任意已登记且 current.draft 指向它的成果；不要求它属于 01–09b 卡。"""
    rel = str(path)
    reg = artifacts.load_registry(project)
    rec = next((a for a in (reg.get("artifacts") or []) if a.get("path") == rel), None)
    if not rec:
        raise ValueError("成果未登记，不能确认")
    key = "::".join([rec.get("kind", ""), rec.get("scope", ""), rec.get("model", "")])
    cur = (reg.get("current") or {}).get(key) or {}
    if cur.get("draft") != rel:
        if cur.get("confirmed") == rel:
            return {"ok": True, "path": rel, "already": True}
        raise ValueError("登记表没有对应待确认草稿")
    args = ["confirm", "--project", str(project), "--kind", rec.get("kind", ""),
            "--scope", rec.get("scope", ""), "--path", rel]
    if rec.get("model"):
        args += ["--model", rec["model"]]
    out = _run_guard(project, args)
    companion = None
    # 分镜 → 连带确认连续性台账
    mboard = re.search(r"storyboard-v(\d{3})", rel)
    if mboard:
        ledger = f"08-镜头规划/{rec.get('scope', '')}/continuity-ledger-v{mboard.group(1)}.json"
        lrec = next((a for a in (reg.get("artifacts") or []) if a.get("path") == ledger), None)
        if lrec:
            try:
                _run_guard(project, ["confirm", "--project", str(project),
                                     "--kind", lrec.get("kind", ""), "--scope", lrec.get("scope", ""),
                                     "--path", ledger])
                companion = ledger
            except Exception:
                companion = None
    # 提示词 → 连带确认中文审核稿
    if rel.endswith(".md") and ".zh.md" not in rel:
        zh = rel[:-3] + ".zh.md"
        zrec = next((a for a in (reg.get("artifacts") or []) if a.get("path") == zh), None)
        if zrec:
            try:
                _run_guard(project, ["confirm", "--project", str(project),
                                     "--kind", zrec.get("kind", ""), "--scope", zrec.get("scope", ""),
                                     "--path", zh])
                companion = zh
            except Exception:
                pass
    res = {"ok": True, "path": rel, "output": out,
           "kind": rec.get("kind"), "scope": rec.get("scope"), "companion": companion}
    if ASSET_DOC_RE.match(rel):
        # 资产总表换版：只把「用到的图没变」的成果自动恢复，剩下仍要重跑
        try:
            auto = repair_after_assets_bump(project, rel)
            if auto:
                res["autoRestored"] = auto
        except Exception:
            pass
    return res


def confirm(project: Path, step_key: str, scene: str = "N001", path: str = None, episode: str = None):
    step = BY_KEY.get(step_key)
    if not step:
        raise ValueError("未知流程")
    if step.get("register") == "conclusion":
        return {"ok": True, "skipped": True,
                "note": "结论类成果登记即生效（已完成-结论），不需要确认"}
    rel = path
    ep = episode or (scene_episode(project, scene) if scene else None)
    if not rel:
        a = _latest(project, step, scene if step["scope"] == "{scene}" else None,
                    episode=ep if step["scope"] == "{episode}" else None)
        if not a:
            raise ValueError("没有可确认的成果")
        rel = a["path"]
    rec = next((a for a in _all(project) if a.get("path") == rel), None)
    if rec:
        return confirm_path(project, rel)
    if step["scope"] == "{scene}":
        scope = scene
    elif step["scope"] == "{episode}":
        scope = ep or scene_episode(project, scene) or "E001"
    else:
        scope = step["scope"]
    out = _run_guard(project, ["confirm", "--project", str(project), "--kind", _kind_for(step, rel),
                               "--scope", scope, "--path", rel])
    _all_drop()
    return {"ok": True, "path": rel, "output": out}

def return_step(project: Path, step_key: str, note: str = "", scene: str = "N001"):
    step = BY_KEY.get(step_key)
    if not step:
        raise ValueError("未知流程")
    f = store.state_dir(project) / "flow-returns.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    rec = {"step": step_key, "scene": scene, "note": (note or "").strip(),
           "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(f, "a", encoding="utf-8") as out:
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {"ok": True, "record": rec}


def skip_step(project: Path, step_key: str, note: str = ""):
    step = BY_KEY.get(step_key)
    if not step:
        raise ValueError("未知流程")
    a = _latest(project, step, None)
    if a:
        raise ValueError("该阶段已有成果，不能跳过")
    f = store.state_dir(project) / "flow-skips.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    rec = {"step": step_key, "note": (note or "可选阶段跳过").strip(),
           "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(f, "a", encoding="utf-8") as out:
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {"ok": True, "record": rec}
