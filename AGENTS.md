# AGENTS.md

编码助手的执行约定。写作、源码、生成、构建、检查与发布的规则见[编写与维护指南](CONTRIBUTING.md)；两处冲突时以指南为准，并修正本文件。用户当前指令及会话中已明确的偏好优先；在已授权范围内完成修改、验证和交付，不重复询问已经确认的事项。

## 项目

中文 AI 原理教材 **AI by Intuition**：读者阅读一本 PDF，作者维护分章 LaTeX。[book/main.tex](book/main.tex) 是唯一整书入口，[scripts/teaching_reference.py](scripts/teaching_reference.py) 是三维主线实验的数值基线，`.github/workflows/` 是 CI 配置的实际来源。文件布局见[源码导览](CONTRIBUTING.md#源码导览)。

历史评审、Release 和审计报告只证明各自提交的状态；文档统计与源码冲突时，以源码、生成器及最新对应提交的 CI 为准。

## 修改与验证

- 用中文交流和撰写正文。改正文前读[写作原则](CONTRIBUTING.md#写作原则)与[排版与图表](CONTRIBUTING.md#排版与图表)；[生成文件](CONTRIBUTING.md#生成文件)改来源再运行生成器。
- 改动后按[提交前检查](CONTRIBUTING.md#提交前检查)运行对应检查；修复肉眼可见的错误时，按[检查分工](CONTRIBUTING.md#检查分工)判断是否补检查。
- CI 失败时定位并修复根因，不靠换引擎、关闭标签、忽略失败、降低阈值或改核验日期解除门禁。
- 默认只运行离线实验；Claude 等付费 API 的真实调用须有对应的明确授权。

## Git、CI 与交付

- 开始时检查 `git status`，保留用户已有改动。是否提交、推送或发行遵循用户在会话中的授权；只有明确要求发行时才按[正式发布](CONTRIBUTING.md#正式发布)运行。
- 已要求推送并检查 CI 时，等待同一 HEAD 的相关工作流结束，失败则定位修复，不以历史绿色构建代替。按[工作流](CONTRIBUTING.md#工作流)的路径过滤说明哪些已触发，不把未触发说成已通过。
- 交付最终 PDF 时，优先下载指定成功 CI 的 `ai-by-intuition-book` 和 `pdfua2-machine-audit` 工件，核对提交号、PDF 哈希、审计报告及封面版权信息／附录 G 来源一致。
- 完成后简要说明改动、已运行和未运行的验证、提交及相关 CI 链接；有最终 PDF 时给出可点击路径。
