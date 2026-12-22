# 编写与维护指南

教材的写作、源码、构建、检查、发布与实验记录都在这一页。编码助手另见 [AGENTS.md](AGENTS.md)。

## 写作原则

- **先结论与直觉，再小数值例子，最后推广为公式**。交代输入、输出、形状，以及哪些参数参与训练。
- **同一组数据贯穿推导，不混用参数**。三维主例的初始参数只取自 [teaching_reference.py](scripts/teaching_reference.py)，其他算例登记在[算例数据地图](book/chapters/appendix-a-data-map.tex)。切换算例时，直接在问题或计算旁给出数据、维度与假设，尤其说明主线词表之外的词怎样编码；不加“独立例”提示条，也不反复声明与主线无关。
- **行向量约定**：每个 Token 占一行，投影写 `XW`；教学词表 ID、位置和矩阵行列从 1 起，Python 索引减 1。改动 ID 时同步 Embedding、one-hot、目标、概率索引、脚本和答案。
- **符号以[符号表](book/chapters/appendix-a-symbols.tex)为准**：输出头 `W_out`、logits `Z`、损失 `L`、概率 `\Pi`、位置 `P_pos`、记忆状态 `\mathcal{M}`；自然对数用 `\ln`。
- **正面解释机制，区分等式、近似、启发式解释与真实系统行为**。合并重复提醒，不连续堆叠“不能／不保证／不代表”；会改变结论或读者操作的限制照常保留。版本与核验记录集中在来源附录，正文只写影响理解或复算的版本条件。
- **直接交代实验条件，不反复免责**。“只是教学示意”“并非真实表现”等防御性表述全书最多三处；数学反例、权限约束与显存预算等必要条件不算。[check_editorial_style.py](scripts/check_editorial_style.py) 列出全部命中位置，只报告、不阻断构建。
- **动机要有对照实验**。新增“需要 Attention”等动机时，区分上下文读取与训练 Q/K 的选择性，并说明其他接收历史的模型能解决哪些问题。
- **不写死章号、页码和题号**。用 `\ref`、`\pageref`、`\hyperref`；CI 会拦截“第 3 章”“第三章”“第 24.10 节”这类字面编号。
- **练习与答案一一对应**。新增数学、术语或算法时给出可复算的检查。正文自测只保留问题，提示与数值答案放入附录 D；部分累积复习独立于末章练习。
- **来源署名集中**放在合适的位置，不在部首及各章重复同一框架致谢。

## 排版与图表

- 有语义的图保留 Figure、Caption 和中文替代文字，图与图题同页；部分开篇复用的路线小地图不占图号。优先维护已有 TikZ 图。
- 表格设置语义表头，保证列宽与中文可读性；颜色遵守 [main.tex](book/main.tex) 的角色定义，图中标签、线型与文字说明一致。
- 自测允许接排和跨页，避免整块被推成稀疏尾页；答案章标题与下一条内容相连，引导句与对应代码块相连。
- 图形、版式或分页改动后渲染相关页目视检查，包括章首位置、页底留白与章节收尾。

## 源码导览

[main.tex](book/main.tex) 是唯一入口，**章节顺序和章号只由其中的 `\input` 与 `\section` 决定**。正文在 `book/chapters/`，一章一文件，命名为 `两位章号-主题.tex`；前置内容用 `front-`，终章为 `epilogue.tex`，附录用 `appendix-<字母>-`，术语数据用 `glossary-source-`。图在 `book/figures/`。

改章标题或顺序时，同步重命名文件，并更新路径引用、导航、答案、习题归属、术语锚点和相关检查。标签与题库归属键用不带章号的语义名称，不随文件名改动。

### 前置部分

依次为封面（底部合并[版权信息](book/chapters/front-colophon.tex)）、两页以内目录、一页[“写给谁，怎么读”](book/chapters/front-reading-routes.tex)、[序章](book/chapters/00-prologue.tex)和第一部分。编号、行列与代码下标的约定在首次使用时引入。

阅读路线的页数由 `front-reading-routes.tex` 中 `\setroutebudget` 的起止标签自动统计，同页去重，不手填。调整阅读范围时，同步这些标签与附录 A 的路线细目。

### 标签与习题归属键对照

题库 [exercises.json](book/exercises.json) 的 `owner` 保存目标标签，`slug` 用于题目分组。同一行中的局部标签只定位到该文件内的小节，不一定代表整章。

<!-- BEGIN GENERATED CHAPTER SOURCE MAP -->
| 当前章文件 | 入口标签 | 习题归属键（`slug`） |
|---|---|---|
| [00-prologue.tex](book/chapters/00-prologue.tex) | `front:prologue` | `prologue` |
| [01-functions-and-loss.tex](book/chapters/01-functions-and-loss.tex) | `intro:functions-and-loss` | `functions-and-loss` |
| [02-gradient-descent.tex](book/chapters/02-gradient-descent.tex) | `intro:gradient-descent`<br>`intro:gradient-direct-solution`<br>`intro:training-four-steps`<br>`intro:mini-batch-training` | `gradient-descent` |
| [03-nonlinearity.tex](book/chapters/03-nonlinearity.tex) | `intro:nonlinearity` | `nonlinearity` |
| [04-backpropagation.tex](book/chapters/04-backpropagation.tex) | `intro:backpropagation` | `backpropagation` |
| [05-generalization.tex](book/chapters/05-generalization.tex) | `intro:generalization` | `generalization` |
| [06-vectors-and-dot-products.tex](book/chapters/06-vectors-and-dot-products.tex) | `intro:vectors`<br>`intro:dot-product` | `vectors` |
| [07-matrix-multiplication.tex](book/chapters/07-matrix-multiplication.tex) | `intro:matrix-multiplication` | `matrix-multiplication` |
| [08-mlp.tex](book/chapters/08-mlp.tex) | `intro:mlp` | `mlp` |
| [09-tokenization.tex](book/chapters/09-tokenization.tex) | `intro:tokenization` | `tokenization` |
| [10-language-model-task.tex](book/chapters/10-language-model-task.tex) | `intro:language-model-task` | `language-model-task` |
| [11-classification-loss.tex](book/chapters/11-classification-loss.tex) | `intro:classification-loss` | `classification-loss` |
| [12-embeddings.tex](book/chapters/12-embeddings.tex) | `intro:embeddings` | `embeddings` |
| [13-context-and-rnn.tex](book/chapters/13-context-and-rnn.tex) | `intro:context-gap`<br>`intro:context-and-rnn` | `context-and-rnn` |
| [14-attention-qkv.tex](book/chapters/14-attention-qkv.tex) | `intro:attention-qkv`<br>`intro:why-attention` | `attention-qkv` |
| [15-self-attention.tex](book/chapters/15-self-attention.tex) | `intro:self-attention`<br>`intro:self-attention-matrices` | `self-attention` |
| [16-position-and-multihead.tex](book/chapters/16-position-and-multihead.tex) | `intro:position-multihead` | `position-multihead` |
| [17-transformer-architecture.tex](book/chapters/17-transformer-architecture.tex) | `intro:transformer-architecture` | `transformer-architecture` |
| [18-ffn-and-output-head.tex](book/chapters/18-ffn-and-output-head.tex) | `intro:ffn-output-head` | `ffn-output-head` |
| [19-transformer-forward-pass.tex](book/chapters/19-transformer-forward-pass.tex) | `intro:transformer-forward-pass` | `transformer-forward-pass` |
| [20-language-model-training.tex](book/chapters/20-language-model-training.tex) | `intro:language-model-training` | `language-model-training` |
| [21-autoregressive-generation.tex](book/chapters/21-autoregressive-generation.tex) | `intro:autoregressive-generation` | `autoregressive-generation` |
| [22-real-models.tex](book/chapters/22-real-models.tex) | `intro:real-models` | `real-models` |
| [23-pretraining-and-icl.tex](book/chapters/23-pretraining-and-icl.tex) | `intro:pretraining-icl` | `pretraining-icl` |
| [24-post-training-and-inference.tex](book/chapters/24-post-training-and-inference.tex) | `intro:post-training`<br>`intro:test-time-compute` | `post-training` |
| [25-rag.tex](book/chapters/25-rag.tex) | `intro:rag` | `rag` |
| [26-tool-use-and-agents.tex](book/chapters/26-tool-use-and-agents.tex) | `intro:tool-use-and-agents` | `tool-use-and-agents` |
| [27-protocols-and-multi-agent.tex](book/chapters/27-protocols-and-multi-agent.tex) | `intro:protocols-and-multi-agent` | `protocols-and-multi-agent` |
| [28-training-and-deployment.tex](book/chapters/28-training-and-deployment.tex) | `intro:training-and-deployment` | `training-and-deployment` |
| [29-modern-transformers.tex](book/chapters/29-modern-transformers.tex) | `intro:modern-transformers` | `modern-transformers` |
| [30-evaluating-new-models.tex](book/chapters/30-evaluating-new-models.tex) | `intro:evaluating-models` | `evaluating-models` |
| [31-cnn.tex](book/chapters/31-cnn.tex) | `intro:cnn` | `cnn` |
| [32-vit.tex](book/chapters/32-vit.tex) | `intro:vit` | `vit` |
| [33-linear-associative-memory.tex](book/chapters/33-linear-associative-memory.tex) | `intro:key-value-outer-product`<br>`intro:delta-memory`<br>`intro:memory-interference` | `key-value-outer-product` |
| [34-nonlinear-memory.tex](book/chapters/34-nonlinear-memory.tex) | `intro:nonlinear-memory`<br>`intro:memory-capacity`<br>`intro:stacking-key-value`<br>`intro:memory-summary` | `nonlinear-memory` |
| [appendix-a-optimizers.tex](book/chapters/appendix-a-optimizers.tex) | `app:optimizer-details` | `optimizer-details` |
| [appendix-b-transformer-intermediates.tex](book/chapters/appendix-b-transformer-intermediates.tex) | `app:rational-mini` | `rational-mini` |
<!-- END GENERATED CHAPTER SOURCE MAP -->

### 附录

| 附录 | 源码 |
|---|---|
| A 阅读、数学与形状速查 | [公式](book/chapters/appendix-a-core-formulas.tex)、[数学工具与五题自检](book/chapters/appendix-a-math-tools.tex)、[符号表](book/chapters/appendix-a-symbols.tex)、[优化器](book/chapters/appendix-a-optimizers.tex)、[数据地图](book/chapters/appendix-a-data-map.tex)、[路线细目与图例](book/chapters/appendix-a-reading-details.tex) |
| B 三维实验、复算与脚本 | [中间量](book/chapters/appendix-b-transformer-intermediates.tex)、[PyTorch 与脚本总表](book/chapters/appendix-b-pytorch-lab.tex) |
| C 题库 · D 答案 | [题库](book/chapters/appendix-c-exercises.tex)与[题库答案](book/chapters/appendix-d-exercise-solutions.tex)由生成器写出；[随堂自测答案](book/chapters/appendix-d-self-check-solutions.tex)手写 |
| E 术语表与索引 | [拼音主表](book/chapters/appendix-e-glossary.tex)与[英文简表](book/chapters/appendix-e-english-index.tex)由生成器写出；[概念图](book/chapters/appendix-e-concept-map.tex)手写 |
| F 来源 | [来源条目](book/chapters/appendix-f-sources.tex) |
| G 版本与带日期断言 | [版本说明](book/chapters/appendix-g-revision-notes.tex)，其中断言表由生成器写出 |

## 生成文件

左列文件不要手改：修改维护来源，再在仓库根目录用 `python3` 运行对应生成器。

| 生成结果 | 维护来源 | 生成器 |
|---|---|---|
| `appendix-c-exercises.tex`、`appendix-d-exercise-solutions.tex`、`part-reviews.tex` | [exercises.json](book/exercises.json) | `scripts/generate_exercise_bank.py` |
| `chapter-practice.tex`、上面的标签与归属键对照表 | 题库、实际输入顺序、正文标签和答案标题 | `scripts/generate_chapter_navigation.py` |
| `appendix-e-glossary.tex`、[TERM_OCCURRENCES.md](docs/TERM_OCCURRENCES.md) | [基础词条](book/chapters/glossary-source-core.tex)、[现代词条](book/chapters/glossary-source-modern.tex)、[英文映射](book/chapters/glossary-source-english.tex)及生成器映射 | `scripts/generate_bilingual_glossary.py` |
| `appendix-e-english-index.tex` | 已生成的拼音主表 | `scripts/generate_english_index.py` |
| `reference-qr.tex`、[REFERENCES.md](docs/REFERENCES.md) | [source-audit.json](book/source-audit.json) | `scripts/generate_reference_assets.py` |
| `appendix-g-revision-notes.tex` 中的断言表 | [dated-claims.json](book/dated-claims.json) | `scripts/check_dated_claims.py --write` |

前三个生成器和参考资产生成器支持 `--check`；英文简表生成器直接写文件，应检查生成后的差异。

### 题库

- C 题和 R 题各按印刷顺序连续编号。`key` 是独立于题号的稳定语义键：脚本按 `key` 查题，正文链接 `exercise:<key>`，答案链接 `solution:<key>`。增删题目后重排题号、重新生成，并同步带题号的手写引用；不保留旧编号的兼容字段或锚点。
- 正文章内按“基础、标准、挑战”排列，同档保留知识依赖顺序。每章及设有练习的附录至少有一道可直接计算或辨认的基础题，不靠改标降低综合题难度。每部分第一道 R 题用 `warmup_key` 指向该部分的一道基础 C 题。附录练习的归属与顺序由生成器的 `APPENDIX_PRACTICE` 维护；二维梯度扩展题归入附录 B，不挤占主线训练章。
- `hint` 保存可选提示，`solution` 直接写计算、论证或实验解答，不加统一的“第一步／解题过程／核对”标题。随堂自测的提示写在各章 `answerhints` 环境中，`\checkanswer{题号}{题型}` 后直接写解答。
- 标准、挑战题按需要展开关键中间步骤、验算方法或具体错因。开放题写明假设、交付物与验收条件，给出一种可复算方案及其适用范围；代码题给出能运行的代码（含必要输入、预期输出与检验条件）或明确的验收方案。

## 部分开篇与收尾

文案在 [part-maps.tex](book/part-maps.tex)，累积复习 R 题在题库。开篇引入问题，收尾回答问题并串联本部分的章节。

| 位置 | 内容与写法 |
|---|---|
| 开篇：为什么从这里开始 | 1–2 句承接上一部分或序章，提出具体问题；扩展路径注明“主线不依赖”。 |
| 开篇：先想一想 | 一道凭直觉可答的题，只用已知词语；浅蓝框提示“凭直觉答就行，本部分末尾会给出答案”。 |
| 开篇：学完你能做到 | 两条，用“算出、判断、说明、写出”等动作描述。 |
| 开篇：地图与路线 | 每个实际章节只列一次；路线用“（你在这里）”标出当前位置，完整九格图在附录 A 的路线细目中。 |
| 收尾：回到开篇 | 复述问题并给出简答，链接到本部分的答案小节。 |
| 收尾：累积复习与下一步 | 接生成的两道 R 题，再交代下一部分；主线结束处说明后面是两条扩展路径。 |

`main.tex` 中的顺序为 `\part{…}\label{part:<键>}` → `\partentry<键>` → 章节 `\input` → `\partexit<键>`，首尾用 `\partthink<键>` 共用同一问题，收尾调用生成的 `\partreview<键>`。答案处标 `\phantomsection\label{partq:<键>}`，读到该处时应能认出它在回答开篇问题。跨部分引用用部分名称及 `\hyperref[part:<键>]`。第九部分的框架来源署名紧跟开篇。

开篇须在一页内，增加文字后渲染九个开篇页检查。收尾前保留 `\Needspace`，可独占部分结束页；检查章末留白，避免与固定小结重复。

## 本地构建

需要 TeX Live 2026（LuaLaTeX、latexmk）、Noto Serif/Sans CJK SC 与 Noto Serif/Sans 字体、Poppler，以及已有的 Python 环境。在仓库根目录运行：

```bash
python3 -m pip install -r requirements-book.txt
bash scripts/build_book.sh
```

产物为 `book/build/main.pdf`。每轮约 77 秒，内存峰值约 4.4 GB，不要同时编译多份。页码、标签和公式都没变时一轮结束，否则通常两到三轮；等 `latexmk` 全部结束后再读取 PDF 与 `.aux`。日常修订保留 `book/build/`，不必删除。

- **草稿构建**：`BOOK_DRAFT=1 bash scripts/build_book.sh` 去掉结构标签与 MathML，每轮约 40 秒，产物在 `book/build/draft/main.pdf`。标题、图和行间公式附近的间距会差几磅，分页、留白和章首位置以默认构建为准。草稿不运行 `--pdf` 检查，也不交付。
- **更换输出目录**：设置 `BOOK_BUILD_DIR`，相对路径从仓库根目录计算，绝对路径可在仓库之外（例如 WSL 中的 Linux 文件系统）。成品检查的 PDF、日志和 `.aux` 路径相应改为该目录。

## 提交前检查

源码检查（不需要 TeX）：

```bash
python3 scripts/generate_exercise_bank.py --check
python3 scripts/generate_chapter_navigation.py --check
python3 scripts/generate_bilingual_glossary.py --check
python3 scripts/check_book_contract.py --self-test
python3 scripts/check_notebook.py
python3 scripts/check_source_hygiene.py --self-test
python3 scripts/validate_book.py
python3 scripts/check_teaching_claims.py
python3 scripts/check_chapter_crossrefs.py
python3 scripts/check_part_references.py
```

改动影响排版时，构建并检查成品：

```bash
bash scripts/build_book.sh
python3 scripts/validate_book.py --pdf book/build/main.pdf
python3 scripts/check_latex_references.py --log book/build/main.log --pdf book/build/main.pdf
python3 scripts/check_section_navigation.py --pdf book/build/main.pdf --aux book/build/main.aux
python3 scripts/validate_mathml_af.py book/build/main.pdf --minimum 1000
```

构建日志中不能出现 `Overfull \hbox`、缺字（`Missing character`）或 tagpdf 父子关系警告。

只改 Markdown 时运行 `python3 scripts/check_markdown_links.py` 和 `git diff --check` 即可；改工作流时另运行 `python3 scripts/check_workflows.py`；数值与算法改动另运行相关复算及梯度检查。

不要提交 `book/build/`、编译 PDF、日志或 LaTeX 中间文件。

### 检查分工

| 对象 | 入口 | 覆盖 |
|---|---|---|
| 源码结构 | [check_book_contract.py](scripts/check_book_contract.py)，也由不带参数的 `validate_book.py` 运行 | 章节文件、标签与引用、题号与答案对应、记号、阅读路线、部分首尾配对、来源日期、附录 B 脚本总表 |
| 印出的数字 | [check_teaching_claims.py](scripts/check_teaching_claims.py) | 从规范参数复算，并运行附录 B 列出的独立复算脚本 |
| 成品 PDF | [validate_book.py](scripts/validate_book.py) `--pdf`、[check_section_navigation.py](scripts/check_section_navigation.py) | 结构标签、表头、图与图题同页、书签、自测链接、页面密度、部分开篇、章首位置、目录页码 |

修复肉眼可见的错误时，先定位现有检查为什么漏检。检查只写对全书适用的通用规则，针对会在多处反复出现的一类错误，并检查实际目标与页面。不要为某一句话、某一个文本框或某一张图的位置写定点断言，否则改写一句就要同步改检查；单次排版问题修正后渲染相关页目视确认即可。

## 工作流

| 工作流 | 触发 | 作用 |
|---|---|---|
| [Build one PDF book](.github/workflows/build-latex.yml) | 改动 `book/`、`scripts/`、依赖清单或该工作流 | 源码检查 → 整书构建 → 成品检查 → MathML、灰度、veraPDF；成功时上传 `ai-by-intuition-book` 与 `pdfua2-machine-audit` |
| [Review dated assertions](.github/workflows/check-dated-claims.yml) | 每周一 03:17 UTC，以及改动断言、来源或正文 | 检查断言到期日，并联网比较 MCP 官方当前修订与书中版本 |
| [Check Markdown links](.github/workflows/check-docs.yml) | 改动 Markdown、许可证或工作流 | 本地链接目标存在、README 含许可声明、工作流语法 |
| [Real GPT-2 reproducibility experiment](.github/workflows/gpt2-real-experiment.yml) | 手动，或改动该实验 | 用固定修订的 GPT-2 权重做一次真实推理，见[实验记录](#gpt-2-真实权重实验)；不阻断 PDF 构建 |
| [Publish validated book](.github/workflows/publish-release.yml) | 手动 | 从选定的成功构建创建新 Release，见[正式发布](#正式发布) |

路径过滤决定是否触发：只改 Markdown 不会编译 PDF，“未触发”不等于“已通过”。

整书构建缓存辅助文件、`latexmk` 状态记录与字体数据，TeX 包或字体版本不匹配时从零生成。PDF 不缓存，每次至少完整编译一轮；辅助文件与上次一致时不再跑第二轮，成品验收照常运行。

## 构建与依赖固定

- 提交号依次取 `BOOK_BUILD_SHA`、`GITHUB_SHA`、`git rev-parse HEAD`，印在封面版权信息和附录 G；没有 Git 信息的源码包会省略来源说明，不要手填占位值。
- 第三方 Action 固定到完整提交 SHA，veraPDF 按镜像摘要拉取。TeX Live 只固定年份，Noto 字体与 Poppler 随 Debian 索引浮动，因此不声称字节级可复现；每次实际使用的版本记录在 `pdfua2-machine-audit` 的环境文件中。
- **升级依赖时**单独开 PR：Action 的 SHA 从上游官方标签重新获取，附新旧环境记录，全部源码与成品检查通过，并说明页数或结构数量的意外变化。

三套 Python 环境对应不同的验证基线，不要装进同一环境：

| 用途 | 已验证组合 |
|---|---|
| 整书构建与检查 | [requirements-book.txt](requirements-book.txt)，CI 用 Python 3.12 |
| PyTorch 教学实验与 Notebook | [requirements-teaching.txt](requirements-teaching.txt)，已验证 Python 3.14.6；与附录 B 的 CPU/float64 前向和梯度对照记录一致 |
| 固定 GPT-2 真实实验 | 版本写在[实验工作流](.github/workflows/gpt2-real-experiment.yml)中 |

要统一版本，先分别重跑这三项验证，再更新清单和记录。个人环境的绝对路径不写入仓库。运行 Notebook 前填写 PDF 封面底部的提交号。

复算脚本总表在[附录 B 源码](book/chapters/appendix-b-pytorch-lab.tex)（标签 `app:reproduction-scripts`）。脚本默认离线运行；中文分词器的 `--real` 只下载固定版本的分词器文件。

## 无障碍：机器验收与边界

[main.tex](book/main.tex) 的 `\DocumentMetadata` 按 PDF/UA-2 开启标签，每个公式的 MathML 保留在关联文件中供辅助技术读取，不登记到阅读器的附件面板。CI 阻断以下任一失败：

- 结构树、标题层级、表头、Figure 与 Caption 的嵌套和中文替代文字（`validate_book.py --pdf`）；
- 每个公式都有可解析的 MathML 关联文件，且不出现在附件面板（`validate_mathml_af.py`）；
- veraPDF PDF/UA-2 零失败。

不要通过换用其他 TeX 引擎、移除 `\DocumentMetadata`、关闭标签、删掉替代文字、忽略失败或降低阈值来让 CI 通过。以上只覆盖机器可验证的规则；项目不安排真实读屏器测试，辅助阅读器中的实际体验未经验证。

**已知限制**：TeX Live 2026 的 LuaMML 遇到原生 `align*` 会报 `luamml-amsmath.lua:63: assertion failed`，正文改用 `aligned`。升级 LaTeX 或 LuaMML 后可在最小文档中复查。

## 灰度与人工校样

CI 的灰度预检（`audit_grayscale_pdf.py`）只粗筛接近空白的页和贴边的深色像素，不能代替人工看页面。人工校样把页面渲染成灰度图，输出到 `book/build/print-proof/index.html`：

```bash
# 关键页；发布前逐页时把 --pages 1-6,last 换成 --all
python3 scripts/print_proof.py book/build/main.pdf --pages 1-6,last
```

逐页核对：

- 颜色之外仍能区分角色：Q/K/V、梯度正负、Mask 可见与否要有字母、数值、线型或位置提示；
- 中文、上下标和长 URL 不溢出，没有缺字；
- 图表的表头、单位、线型在灰度下可辨，图题与替代文字表达主要信息；
- 目录、交叉引用、脚本路径与本次构建一致；跨页的例子、题目和答案能追溯。

审阅记录写明完整提交号、CI 运行号、审阅人和日期，不沿用旧 PDF 的结论。

## 带日期断言与来源

- 协议、API、模型配置和架构事实查官方规范、固定提交或原论文；正文、脚本、附录 F、附录 G、[dated-claims.json](book/dated-claims.json) 与 [source-audit.json](book/source-audit.json) 一起更新。
- 复查周期为“90 天或出现新修订，以先到者为准”。整书构建只离线检查到期日；每周的定时工作流还会联网比较 MCP 官方入口，指向新修订时失败。手动复查运行 `python3 scripts/check_dated_claims.py --self-test --online --check-due`。
- `checked_utc` 是实际复核内容的 UTC 日期。先重新阅读规范、核对正文示例和请求字段，再更新版本与日期；编译日期、链接可访问或 CI 成功都不能替代内容核验，也不要为了解除门禁直接改日期。

## 正式发布

主分支构建产生草稿工件；正式版本由维护者签核后手动创建。每次使用新的语义化版本号，修订已发布内容时另发新版本。

对拟发布的同一次构建完成签核，记录完整提交号、CI 运行号、负责人和日期：

1. 选定 `main` 上成功的 [Build one PDF book](.github/workflows/build-latex.yml)，取得 `ai-by-intuition-book` 与 `pdfua2-machine-audit`；PR 的绿灯不能替代。
2. 按[灰度与人工校样](#灰度与人工校样)逐页审阅同一份 PDF，重点核对改动的算例、图表和分页，并核对封面底部与附录 G 的提交号。
3. 核对附录 F 中飞天闪客课程及 Alex Wang 文章的集中署名与链接，确认没有复制原文或图片；逐项核对引用的模型配置、JSON 片段和第三方图示的使用条款。
4. 联网复查[带日期断言](#带日期断言与来源)，确认附录 G 没有到期或落后于官方新修订的条目。

然后从 `main` 手动运行 [Publish validated book](.github/workflows/publish-release.yml)，填写 `version`（如 `vMAJOR.MINOR.PATCH`）和 `build_run_id`（选定的运行编号）。工作流拒绝已有标签或 Release，以及不属于本仓库、未成功或不在 `main` 上的构建；构建后 `main` 若又改动了 `book/`、`scripts/` 或构建工作流，须重新构建。

工作流复核 PDF 与机器审计后创建 Release，附上 `AI-by-Intuition-Book.pdf`、`SHA256SUMS` 和 `build-audit.zip`，发布说明自动生成。发布后同步 README 与[勘误与反馈](#勘误与反馈)的版本信息。

## 勘误与反馈

请在 [Issues](https://github.com/CoCoThink/ai-by-intuition/issues) 中写明：

- PDF 的版本与提交号（印在封面版权信息和附录 G）、页码和章节；
- 原文、算出的结果和期望结果，最好附上输入数据或复算步骤；
- 图形问题附截图。

问题直接在源码中修正；只有已确认、会影响读者理解或计算且需要保留提醒的问题才在本节登记，目前没有登记条目。

提交 PR 时说明改善了哪一种初学者困惑，附上手算核对步骤，并确认相关检查通过。提交的内容按 [README 所列许可证](README.md#开放许可证与转载)发布，请确认你有权贡献；引用第三方材料时标明来源和原始许可，未经授权的内容不要并入仓库。

## GPT-2 真实权重实验

对应“从三维到真实模型”一章的 ★ 选读复算，附录 G 引用其结果。固定版本的真实运行完成于 2026-10-23：[工作流运行 #39897932969](https://github.com/CoCoThink/ai-by-intuition/actions/runs/39897932969)，源码提交 [`a20a0c1`](https://github.com/CoCoThink/ai-by-intuition/commit/a20a0c15f3c46b6102c8ac5222b5607ee731a46a)，[下载工件](https://github.com/CoCoThink/ai-by-intuition/actions/runs/39897932969/artifacts/12477398540)。

| 项目 | 固定输入与真实输出 |
|---|---|
| 模型与权重修订 | `openai-community/gpt2`，`607a30d783dfa663caf39e06633721c8d4cfcd7e` |
| 环境 | Ubuntu 24.04、CPU；torch `2.5.1+cpu`、transformers `4.46.3`、numpy `1.26.4`、matplotlib `3.9.2`；Attention 后端 `eager` |
| Prompt | `The capital of France is` |
| 分词 | 5 个；`[464, 3139, 286, 4881, 318]` |
| logits | `(1, 5, 50257)`，全部有限 |
| 概率和 | `T=0.7/1.0/1.5` 均为 `1.00000000`，用 float64 累加；float32 对五万多个概率求和曾得到 `1.00001204` 的舍入结果 |
| 首层首头因果掩码 | 未来位置权重最大绝对值 `0` |
| T=1.0 的候选示例 | `' the'` 概率 `0.08459`；`' Paris'` 概率 `0.03224` |

复跑时在 [GitHub Actions](.github/workflows/gpt2-real-experiment.yml) 中选择 **Run workflow**，需要联网下载公开权重。工件 `gpt2-real-repro-report` 保存源码 SHA（`revision.txt`）、完整依赖版本（`python-packages.txt`）、控制台输出（`gpt2-console.txt`）和注意力热图（`gpt2-attention.png`）。

**证据边界**：真实 Token 数与 Top-5 只能引用完成的真实权重运行，离线公式自检不能代替。这是数学与模型接口的核对，不是模型质量评测。

## 后续计划

拟在助手部分的证据与工具讨论之后新增两章，尚未实施：

- **评测：怎样知道助手变好了？** 整合技术判断中的基准、评测污染与 LLM 评审，以及 RAG、工具与协议中的证据核对。用季度报告任务建立固定测试集，手算正确率与任务完成率，比较检索、工具及权限检查的消融结果。
- **幻觉与校准：什么时候该查证或拒答？** 整合校准选读、RAG 的证据缺口与来源核验、工具结果的可信边界。用同一组问题区分事实错误与置信度偏差，手算置信度分组及拒答后的覆盖率和准确率，配检索、查证、拒答的流程图。

两章都配复算脚本、习题、提示与解答。先完成可复算案例，再调整章节顺序；提示注入与权限设计继续衔接协议章，避免把“有来源”写成“已经核验”。
