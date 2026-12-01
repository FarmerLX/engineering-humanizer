# 来源与实现范围

## Humanizer-zh

- 上游：https://github.com/op7418/Humanizer-zh
- 基线提交：`f4518a8eab97b8bfebc66a89d34320a89bef6930`
- 基线规则日期：2026-09-23。
- MIT 许可证与上游版权声明完整保留在根目录 `LICENSE`。
- 原 `SKILL.md` 原样存于 `references/humanizer-zh.md`；原测试材料保留。工程版改写入口、补充生成模式、术语语境判断和独立检测脚本。

上游规则中的来源链接随快照保留。工程版不将这些规则视为判断作者身份的依据。

## lieflat-less-ai-tone

- 参考项目：https://github.com/larashero3-dotcom/lieflat-less-ai-tone
- 许可证：https://github.com/larashero3-dotcom/lieflat-less-ai-tone/blob/main/LICENSE
- 查阅日期：2026-12-01。

该项目使用 CC BY-NC 4.0。本次按用户明确的个人非商用用途，引入固定提交 `fe77df00a27cf94428632ad449a4aecdcb83db41` 的检测脚本、报告脚本、规则、语义判据和研究说明，原样快照存于 `third_party/lieflat-less-ai-tone/`，文件清单及校验值见 `UPSTREAM.json`。

工程入口通过适配器调用原检测引擎与对比渲染函数，并增加 Markdown 保护、工程词表检测、语义标签校验和中性报告；不依赖另行安装上游 Skill。工程语义规则吸收其四类封闭判据，并覆盖流程、术语和真实逻辑关系的例外。完整授权范围与具体改动见 [许可证说明](../THIRD_PARTY_NOTICES.md)。

上游研究数字仅作为该研究的原始记录，不表示本项目复现其效果。工程版屏蔽代码和结构内容后改变了分母与候选范围，不能将上游语料阈值直接当作工程文档质量标准；短样本、抽样截断和未判读都要明确报告。

## 验证范围

自动检查覆盖读取范围、Markdown 保护、候选定位、输入不被修改、术语候选不自动替换、来源校验、标签校验、样本缺口、跨文档衔接与报告输入一致性。上游保留的案例可用于人工语义回归；工程案例位于 `tests/engineering-cases.json`。

测试通过表示脚本符合所测行为，不表示模型始终保留全部事实，也不表示经过跨模型效果评测。真实项目仍需对照原资料核验。
