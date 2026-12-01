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

该项目使用 CC BY-NC 4.0，并要求商业授权另行联系作者。工程版参考“用可定位的检测结果辅助编辑”的方法，自行实现工程场景扫描，不复制该项目的脚本、规则文本、语义标签体系、语料、阈值或研究数字，也不把其材料按 MIT 重新分发。

当前实现不依赖该项目安装，且不声称复现其研究效果。未来如需引入它的具体实现或研究材料，应先核对适用授权并分别标注来源，不能仅改名后纳入本项目。

## 验证范围

自动检查覆盖读取范围、Markdown 保护、候选定位、输入不被修改、术语候选不自动替换，以及保护片段变更能被报告。上游保留的案例可用于人工语义回归；新增工程案例位于 `tests/engineering-cases.json`。

测试通过表示脚本符合所测行为，不表示模型始终保留全部事实，也不表示经过跨模型效果评测。真实项目仍需对照原资料核验。
