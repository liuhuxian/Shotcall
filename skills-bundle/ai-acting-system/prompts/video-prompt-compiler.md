# H3编译入口

先读../references/h3-format.md及../references/performance-contract.md。只有请求最终提示词才编译；默认官方英文三段/六段，中文原台词和可见文字保留。作者指定中文直投则按约定中文模式，不混成官方英文稿。

使用实际素材模式和真实参考职责，不自动增加光线、纹理、字幕、配乐或切镜。通用Negative Constraints和TTS控制符不进入正文。官方稿交独立prompt.txt与unit.json，运行../scripts/validate_h3.py；结构通过后仍需真实试拍。
