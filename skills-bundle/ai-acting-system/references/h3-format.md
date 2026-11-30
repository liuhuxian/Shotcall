# MiniMax H3格式与编译合同

来源：MiniMax-AI/MiniMax-H3 的 skills/h3-prompt-writing（官方三段及六段规则，在线核对2026-11-30）。本文件为本地适配摘要，不捏造推理参数。参考：
https://github.com/MiniMax-AI/MiniMax-H3/tree/main/skills/h3-prompt-writing

## 模式与语言

默认只交中文表演主稿。请求最终提示词时，默认官方结构：字段名和说明正文英文；对白、歌词、可见文字保留原语言。用户要求中文直投时给中文顺序：时长画幅 → 开头构图/占位/光 → 事件时间轴与准确对白 → 声音 → 结束状态及必要边界；说明它是项目中文直投格式，不冒充官方英文三/六段，也不评价英文普遍优于中文。

实际图片只作身份/场景参考时属于Ref2VA，不自动当首帧；同图多职责需明确、互不冲突，不能靠“参考图”三个字选择模式。
- T2VA：无图帧点；用文本建立时间线。
- I2VA：Picture 1严格对齐0秒。
- FL2VA：Picture 1开头，Picture 2末尾；需合理动作路径。
- L2VA：Picture 1只有末帧职责，不当成开头。
- Ref2VA：身份、环境、构图、视频/音频或多素材参考，逐项明确职责。可同时包含显式帧点，由六段统一表达。

时长按当前网页/API/本地工作流实测入口，不硬设15秒或17n+5。单元时长与内部剪辑镜头时长区分；已有单镜/一镜到底不凭模板新增切点。预期切点可能漂移，必须实际看片。净片段、生成请求、裁剪余量分别记；不用统一额外1.5秒制造所有长空尾。

## 基础三段

字段顺序固定：
```text
integrated_multimodal_description: [Shot 1] ...
overall_soundscape: ...
non_diegetic_music: ...
```

T2VA直接开始三字段。I2VA在首行写：
`For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.`
之后空一行再三段。

FL2VA首行：
`How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot N) aligns with the S.SS-second mark of the target video.`
编译时将N替换为实际末镜号、S.SS替换为实际单元末秒（两位小数）。L2VA首行：
`How the reference pictures align with the target video — <Picture 1> (from [Shot N]) aligns with the S.SS-second mark of the target video.`
同样替换末镜号和时间。不是把占位模板交付。

[Shot 1]无切点时间戳；之后格式为`[Shot 2] At 00:03.500, the shot cuts to...`，剪点严格递增并在单元内。镜内时间标注不表示自动切镜。摄影机只写本镜实际运动/固定，运动类型、幅度和速度按必要程度自然描述，不叠多种互斥拍法。

## Ref2VA六段

依次为 subject_definitions、summary、retention_analysis、detailed_description、overall_soundscape、non_diegetic_music。

subject_definitions：
- Subject N是身份、环境、服装、道具等可复用内容。用Picture N/Video N说明其来源。
- Picture N单列用于首/关键/尾帧、构图或分镜锚点；只定义身份的图片在Subject来源中引用，不重复单列。
- Video N是源视频编辑、续写或整体结构/运镜参考；可见的人或场景仍用Subject定义。
- Audio N仅用于实际提供的独立音轨或启用的参考视频音轨。原视频带音不等于用户要求复用。
- 素材按平台真实上传顺序编号；Subject编号与发声S编号是两套东西。

summary用一段英文，以真实任务前缀开始，如[reference generation]、[keyframe completion + reference generation]、[audio reference + reference generation]。其他允许项video editing、video continuation、audio reuse仅在确有该关系时写。编辑源视频时前缀后用`The target video is an edited version of <Video 1>.`。不为素材存在就声称编辑或复制。
retention_analysis对每项需追踪内容写职责内的保留方式。可见内容标记fully_preserved / partially_preserved / attribute_transfer / weak_reference；音频用fully_copy / partially_copy / reference / weak_reference。此段不标发声S编号；标记不是声称生成结果已成功保留。
detailed_description是镜头时间线；开头说明风格，再[Shot 1]和后续实际剪点。每个主体首次明确出现时写可见特征、位置、动作与素材对应。官方生成指南通常建议350—500英文词，按具体任务和对白容量写清，不靠重复背景和臆造物体凑词。

## 对白、声音与画面文字

每个实际发声者按本目标单元首次发声顺序编号(S1)、(S2)，同一单元内稳定。项目可有固定声音ID；将其映射到本单元S编号，不给沉默角色强行编号。Subject与S编号不必相等。
说话者身份、声音、动作与delivery都在标签外：
`The man (S1) says, <d>[Chinese]早。</d>`
Ref2VA用`<Subject 2> (S1) ... <d>[Chinese]早。</d>`。
标签内只放语言和逐字原文，不翻译、不润色、不补字、不复制重讲，标点亦以用户原文为准。
旁白用`says in an off-screen voiceover`；每个对应d块后明确该画面人物双唇闭合。普通画外对话与旁白区分，不能让听者对口型。
单元内一句跨剪使用<scenetrans>配合音频连续文字；明确要求截断才用<cutoff>。不要将跨独立生成任务的“说完上一句”当台词；每条写本单元实际准确片段，记录它们如何重组成原句。
可见文字用英文双引号包围原文；不默认加字幕、水印或可读招牌。

overall_soundscape用1—4句英文概括环境、物理动作和非语言人声；具体同步事件仍在主时间线，不在这里重复台词。只有明确全静音才用N/A。
non_diegetic_music用1—3句说明观众独听的乐器、节拍与变化；无配乐写N/A。人物能听见的音乐属于主时间线。音色参考不等于原声信号直接复制，不承诺精确克隆。

## 编译检查与unit.json

unit.json不是H3 API请求，不含未经核对的生成参数。结构：

```json
{
  "mode": "T2VA",
  "duration_seconds": 4,
  "shot_count": 1,
  "references": [],
  "dialogue": [
    {"speaker": "S1", "language": "Chinese", "text": "早。"}
  ]
}
```

实际用图时references每项填真实标签、路径和职责，如
`{"label":"Picture 1","path":"C:/actual/first.png","role":"first_frame"}`；
离线演示可用source标识代替真实path，并加`"illustrative":true`，校验器明确标示仅示例，不验证素材存在；不得用这个开关冒充生产资料就绪。生产path只检查存在，是否读图/已采用仍需真实记录。
合法帧点职责：first_frame、last_frame；其他如identity、environment、composition_anchor、motion、voice_timbre、audio_copy，给出明确用途。
dialogue按目标时间线列本单元所有d块的逐字内容。结构校验器比较标签内文字、语言与顺序，不猜心理是否可信；跨切片段可按各d块分别列，原句重组另行人工核对。
shot_count包含本单元实际镜头数，而非全场序号。留白、声音、尾帧路径与台词自然容纳仍需要人工检查。

格式校验不会证明模型理解、说话者声音归属、素材质量或演技成立。真实视频必须看完整段和必要连帧。
