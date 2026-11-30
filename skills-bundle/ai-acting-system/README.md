# AI Acting System H3适配版

入口：[SKILL.md](SKILL.md)。默认中文表演设计；按请求输出H3官方三段/六段或项目中文直投稿。维护一份表演主稿，与导演分镜、h3-storyboard及可选情绪专项交接。

本地改编自 wangsalin/ai-acting-system，MIT许可证保留。改动依据：[references/adaptation-notes.md](references/adaptation-notes.md)。当前说明不代表已通过H3实际视频试拍。

校验：运行Codex skill-creator自带quick_validate.py指向本目录。H3离线用例：python scripts/test_validate_h3.py；提示词结构：python scripts/validate_h3.py unit.json prompt.txt。旧schemas只供上游数据兼容，不是H3 API定义。

完整结构示例见evals/fixtures：greeting-t2va和greeting-ref2va各有提示词与unit.json。Ref2VA素材为显式虚构的格式演示，不能作为已绑定真实图投产；两例都未生成实际视频，短例用于核对字段与逐字对白。
