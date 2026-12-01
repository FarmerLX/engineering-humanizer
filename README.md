# engineering-humanizer

面向中文技术方案、工程设计、项目汇报与 README 的个人非商用写作 Skill。基于 [Humanizer-zh](https://github.com/op7418/Humanizer-zh) Fork，融合 lieflat-less-ai-tone 的检测引擎、四类语义判据和对比报告，同时保留工程事实、状态与文档结构。

支持起草、直接润色、只读审阅；无需先生成检测报告再等待批准。已有句子准确通顺时可保持原样。工程术语按语境判断，消息回执不擅自改成执行结果，接口契约和闭环控制不因命中词表而删除。

## 安装与使用

仓库根目录就是可安装 Skill。通用 Skills 工具：

```bash
npx skills add https://github.com/FarmerLX/engineering-humanizer
```

或克隆后链接到助手的技能目录（目标不存在时执行）：

```bash
git clone https://github.com/FarmerLX/engineering-humanizer.git
ln -s "$(pwd)/engineering-humanizer" ~/.codex/skills/engineering-humanizer
# Claude Code 可使用 ~/.claude/skills/engineering-humanizer
```

本机安装可通过符号链接指向开发仓库，修改仓库即可维护本机版本。Skill 可自动发现，安装后下一轮可用。安装不会自动修改其他助手的全局指令。

调用示例：

```text
用 $engineering-humanizer 润色这份 README，保留代码、参数和章节结构，直接改文件。
用 $engineering-humanizer 根据这些已确认材料写设计说明；新增设计建议单独标明。
用 $engineering-humanizer 审阅这份项目汇报，只列问题和改法，不改文件。
```

如果希望其他编程助手在生成工程文档时也遵守，可把以下短句加入其项目写作指令，并提供实际可读取的 Skill 路径：

> 起草、编辑或审阅中文工程文档时，读取并遵循 engineering-humanizer/SKILL.md。保留项目术语、技术事实、限定条件和实现状态，按上下文处理套话与术语，直接完成已授权的编辑。

## 本地检查

Python 3.10+，仅使用标准库，不联网、不修改输入文件：

```bash
python3 scripts/lint.py /path/to/README.md --json
python3 scripts/detect.py /path/to/README.md --json --out /tmp/before.json
python3 scripts/detect.py /path/to/README.md --candidates --out /tmp/semantic.json
python3 scripts/check_preservation.py /tmp/before.md /path/to/README.md
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

检测输出是待复核候选，没有 AI 概率、总分或强制清零要求。语义标签由当前会话模型按 [工程判据](references/semantic-engineering.md) 填写；`semantic.py` 校验并汇总，`report.py` 生成 Markdown 或 HTML 前后对比。保护检查通过也不能代替事实、条件、归因和状态的语义核对。详见 [检查方法](references/checks.md)。

## 来源与授权

Humanizer-zh 的 MIT 许可证、提交历史、规则快照与原测试材料保留。引入的 [lieflat-less-ai-tone](https://github.com/larashero3-dotcom/lieflat-less-ai-tone) 材料及融合改编部分保留 CC BY-NC 4.0；此完整融合版用于个人非商用。根目录 MIT 许可证不覆盖全部内容，详见 [许可证说明](THIRD_PARTY_NOTICES.md) 与 [来源说明](references/sources.md)。

上游研究不等于本项目已完成效果复测；未通过用户真实工程文档的同题跨模型对照评测，不承诺通过任何 AI 检测器。
