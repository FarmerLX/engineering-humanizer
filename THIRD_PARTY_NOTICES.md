# 个人非商用融合版：来源与许可证

此仓库包含不同授权的材料，根目录 `LICENSE` 中的 MIT 许可证不覆盖全部内容。完整融合使用包含 CC BY-NC 4.0 材料，适用于本次要求的个人非商用用途。

## Humanizer-zh 与原工程版

- 项目：https://github.com/op7418/Humanizer-zh
- Copyright (c) 2026 歸藏。
- 许可证：[MIT](LICENSE)，声明原样保留。
- 基线：`f4518a8eab97b8bfebc66a89d34320a89bef6930`。
- 原规则快照、上游测试材料，以及 1.0 版本的独立工程检查脚本 `scripts/lint.py`、`scripts/markdown_scope.py`、`scripts/check_preservation.py` 继续沿用各自原有 MIT 授权。

## lieflat-less-ai-tone

- 作者与版权：Copyright (c) 2026 shiujan。
- 项目：https://github.com/larashero3-dotcom/lieflat-less-ai-tone
- 固定提交：`fe77df00a27cf94428632ad449a4aecdcb83db41`。
- 许可证：[CC BY-NC 4.0 原文](third_party/lieflat-less-ai-tone/LICENSE)，[正式许可文本](https://creativecommons.org/licenses/by-nc/4.0/legalcode)。
- 原样复制的脚本、规则、判据和研究说明位于 `third_party/lieflat-less-ai-tone/`，具体文件及 SHA-256 见该目录 `UPSTREAM.json`。上游 `SKILL.md` 保存为 `SKILL.upstream.md`，避免被误安装为第二个 Skill；快照内相对链接沿用原仓库结构。

以下融合或改编内容保留来源并按 CC BY-NC 4.0 分发：`SKILL.md` 中融合的规则与工作流、`references/semantic-engineering.md`，以及 `scripts/lieflat_engine.py`、`scripts/detect.py`、`scripts/semantic.py`、`scripts/report.py` 的上游集成与适配。原有材料的 MIT 权利保持不变，不将 CC BY-NC 材料重新标为 MIT。

适配改动包括：先排除工程文档的受保护内容，合并工程表达候选，加入语义标签校验与覆盖率说明，阻断跨章节或抽样缺口的衔接计数，以及中性呈现对比指标。沿用上游文本对比渲染函数；不按研究阈值强制修改工程文档，不推断作者身份。已授权的改写直接完成；只读审阅不写回。以上改动不表示上游作者为此工程版背书。
