# 编写与维护指南

本页集中维护教材的写作、源码、生成器、构建、CI、发布与实验记录。编码助手执行约定见 [AGENTS.md](AGENTS.md)。

- 修改教材：[写作原则](#写作原则)、[排版与图表](#排版与图表)、[修改流程](#修改流程)、[生成文件](#生成文件)、[部分开篇与收尾](#部分开篇与收尾)。
- 查找与构建：[源码导览](#源码导览)、[本地构建](#本地构建)、[提交前检查](#提交前检查)、[检查分工](#检查分工)。
- 验收与发布：[工作流](#工作流)、[无障碍验收](#无障碍机器验收与边界)、[来源复核](#带日期断言与来源)、[正式发布](#正式发布)。
- 反馈与证据：[勘误与反馈](#勘误与反馈)、[GPT-2 实验记录](#gpt-2-真实权重实验)、[后续计划](#后续计划)。

## 写作原则

- **先结论与直觉，再小数值例子，最后推广为公式。**交代输入、输出、形状，以及哪些参数参与训练。
- **同一组数据贯穿推导，不混用参数。**三维主例的初始参数只取自 [teaching_reference.py](scripts/teaching_reference.py)；其他算例使用各自给出的数据，保留[算例数据地图](book/chapters/appendix-a-data-map.tex)入口。切换算例时，直接在问题或计算旁给出所需数据、维度与假设，尤其说明主线词表之外的词怎样编码；避免“独立例”提示条和反复声明与主线无关。
- **行向量约定：**每个 Token 占一行，投影写 `XW`；教学词表 ID、位置和矩阵行列从 1 起，Python 索引减 1。改动 ID 时同步 Embedding、one-hot、目标、概率索引、脚本和答案。
- **符号以[符号表](book/chapters/appendix-a-symbols.tex)为准：**输出头 `W_out`、logits `Z`、损失 `L`、概率 `\Pi`、位置 `P_pos`、记忆状态 `\mathcal{M}`；自然对数用 `\ln`。
- **正面解释机制，区分等式、近似、启发式解释与真实系统行为。**保留会改变结论或读者操作的限制，合并重复提醒，避免连续堆叠“不能／不保证／不代表”，也不要机械删除真实系统行为所需的限定。版本与核验记录集中在来源附录，正文只保留影响理解或复算的版本条件。
- **直接交代实验条件，不反复免责。**全书“只是教学示意”“并非真实表现”等防御性表述合计最多三处。优先写明输入、固定参数、训练范围和结果；数学反例、权限约束与显存预算等必要条件照常说明。
- **动机要有对照实验。**新增“需要 Attention”等动机时，用对照实验支持结论，区分上下文读取与训练 Q/K 的选择性，并说明其他接收历史的模型能解决哪些问题。
- **不写死章号、页码和题号。**用 `\ref`、`\pageref`、`\hyperref`；CI 会拦截“第 3 章”“第三章”“第 24.10 节”这类字面编号。公开题号不恢复旧的 C1/C2/C3/C4 体系。
- **练习与答案一一对应。**新增数学、术语或算法时给出可复算的检查。正文自测只保留问题，提示与数值答案放入附录 D；部分累积复习独立于末章练习。
- **改章标题或顺序时**同步导航、答案、习题归属、术语锚点和相关检查；标签与题库归属键用不带章号的语义名称。
- **来源署名集中**放在合适的位置，不在部首及各章重复同一框架致谢。

## 排版与图表

- 有语义的图保留 Figure、Caption 和中文替代文字，图与图题同页。部分开篇复用的路线小地图不占编号图号；优先维护已有 TikZ 图。
- 表格设置语义表头，保证列宽与中文可读性；颜色遵守 [main.tex](book/main.tex) 的角色定义，图中标签、线型及文字说明一致。
- 自测允许接排和跨页，避免整块被推成稀疏尾页；答案章标题与下一条内容相连，引导句与对应代码块相连。调整分页后同时检查章首位置、页底留白与章节收尾。
- 图形或版式改动后渲染相关页目视检查；机器验收与人工校样分别见[无障碍验收](#无障碍机器验收与边界)和[灰度与人工校样](#灰度与人工校样)。

## 修改流程

1. 正文在 `book/chapters/`，图在 `book/figures/`，章节顺序只由 [book/main.tex](book/main.tex) 的 `\input` 决定。
2. 题库、答案、章末导航、术语表、参考清单和附录 G 断言表都是**生成内容**：改源文件，再运行对应生成器，命令见[生成文件](#生成文件)。
3. 时效性断言（协议、API、模型配置）按[带日期断言与来源](#带日期断言与来源)复核和同步。

阅读路线的页数预算由 [front-reading-routes.tex](book/chapters/front-reading-routes.tex) 中 `\setroutebudget` 指定的起止标签自动统计，同页去重。调整阅读范围时同步附录 A 的路线细目与这些标签；成品导航检查会核对实际目标页、表中预算及按每次 5 页计算的排期示例，不手填旧版页数。

前置顺序为封面（底部合并版权信息）、两页以内目录、一页“写给谁，怎么读”、序章和第一部分。五题数学自检与答案在附录 A 的数学速查中；详细路线和图例在同附录的路线细目中。编号、行列与代码下标的约定在首次使用时引入。

## 本地构建

需要 TeX Live 2026（LuaLaTeX、latexmk）、Noto Serif/Sans CJK SC 与 Noto Serif/Sans 字体、Poppler，以及已有的 Python 环境。在仓库根目录运行：

```bash
python3 -m pip install -r requirements-book.txt
python3 scripts/validate_book.py
bash scripts/build_book.sh
python3 scripts/validate_book.py --pdf book/build/main.pdf
```

产物为 `book/build/main.pdf`。等 `latexmk` 全部轮次完成后再读取 PDF 与 `.aux`；改动后的本地预览不作为对应提交的最终 CI 产物。依赖维护与机器审计见[构建与依赖固定](#构建与依赖固定)。

默认保留 `book/build/` 中的辅助文件，`latexmk` 会按需重编，目录和交叉引用稳定后才结束。日常修订不必删除整个输出目录。

可用 `BOOK_BUILD_DIR` 指定输出目录；相对路径从仓库根目录计算，绝对路径可以放在仓库之外。WSL 用户可将输出目录放在 Linux 文件系统中，对比不同位置的实际构建耗时，例如：

```bash
BOOK_BUILD_DIR="$HOME/.cache/ai-by-intuition/build" bash scripts/build_book.sh
python3 scripts/validate_book.py --pdf "$HOME/.cache/ai-by-intuition/build/main.pdf"
python3 scripts/check_section_navigation.py \
  --pdf "$HOME/.cache/ai-by-intuition/build/main.pdf" \
  --aux "$HOME/.cache/ai-by-intuition/build/main.aux"
```

其余成品检查也使用该目录内的 PDF、日志和 `.aux`；切换目录后的首次构建需要重新生成辅助文件。提交号标记随输出目录保存，只在构建成功后更新。

CI 将辅助文件与 Lua 字体缓存暂存到 `book/build/ci-cache/`，只在全部门禁通过后保存。缓存按工作流、构建脚本及提交号查找，可回退到最近一次兼容提交；容器内再核对实际 TeX 包和 Noto 字体版本，环境不匹配时从零生成。每次 CI 都重新生成当前提交的 PDF，不缓存 PDF、最终日志、提交号标记或 `latexmk` 的免编译状态；全部成品验收照常运行。缓存只减少重复工作，首次构建及影响分页的大改仍可能需要多轮排版。

## 提交前检查

源码检查（不需要 TeX）：

```bash
python3 scripts/generate_exercise_bank.py --check
python3 scripts/generate_chapter_navigation.py --check
python3 scripts/generate_bilingual_glossary.py --check
python3 scripts/check_build_book.py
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

构建日志中不能出现 `Overfull \hbox`、缺字（`Missing character`）或 tagpdf 父子关系警告。veraPDF 的 PDF/UA-2 检查在 CI 中运行。图形或版式改动后，渲染相关页目视检查。

只改 Markdown 时运行 `python3 scripts/check_markdown_links.py` 和 `git diff --check` 即可；改工作流时另运行 `python3 scripts/check_workflows.py`；数值与算法改动另运行相关复算及梯度检查。

不要提交 `book/build/`、编译 PDF、日志或 LaTeX 中间文件。

### 检查分工

检查分三类，各有一个入口：[check_book_contract.py](scripts/check_book_contract.py) 管源码结构（章节文件、标签与引用、题号与答案对应、记号、阅读路线前置章、来源日期）；[check_teaching_claims.py](scripts/check_teaching_claims.py) 管正文印出的数字（从规范参数复算，并运行附录 B 列出的独立复算脚本）；[validate_book.py](scripts/validate_book.py) `--pdf` 与 [check_section_navigation.py](scripts/check_section_navigation.py) 管成品（结构标签、表头、图与图题同页、书签、自测链接、页面密度、章首位置、目录页码）。`validate_book.py` 不带参数时运行源码契约。

修复肉眼可见的错误时，先定位现有检查为什么漏检。检查只写对全书适用的通用规则，针对会在多处反复出现的一类错误，并检查实际目标与页面，不只检查标签存在。不要为某一句话、某一个文本框或某一张图的位置与几何写定点断言：这类断言会把正文冻结住，改写一句就要同步改检查。单次排版问题在源码中修正后，靠渲染相关页目视确认。

[check_editorial_style.py](scripts/check_editorial_style.py) 统计整书实际引入的正文、图注、题解与术语附录中的防御性表述，按句计数；源码卫生检查顺带输出结果。它只报告、不阻断构建：超过三处时给出警告和位置，由作者判断。单独运行 `python3 scripts/check_editorial_style.py` 可查看全部命中位置。

## 源码导览

读者只读一个 PDF；作者按章节维护 LaTeX 源码。[main.tex](book/main.tex) 是唯一入口，**章节顺序和章号只由其中的 `\input` 与 `\section` 决定**，正文采用 `两位章号-主题.tex`，一章一文件；调整章序时同步重命名和路径引用。前置内容用 `front-`，序章用 `00-prologue.tex`，终章用 `epilogue.tex`，附录用 `appendix-a-` 至 `appendix-g-`，供生成器读取的术语数据用 `glossary-source-`。标签、题目归属键与文件名独立，改路径时不要据此改写交叉引用目标。

### 前置部分

| 内容 | 源码 |
|---|---|
| 封面、目录 | [main.tex](book/main.tex) |
| 封面底部版权信息 | [front-colophon.tex](book/chapters/front-colophon.tex) |
| 写给谁、阅读路线与内容范围 | [front-reading-routes.tex](book/chapters/front-reading-routes.tex) |
| 序章（在第一部分之前） | [00-prologue.tex](book/chapters/00-prologue.tex) |
| 部分开篇与收尾 | [part-maps.tex](book/part-maps.tex)，累积复习生成到 [part-reviews.tex](book/part-reviews.tex)；设计见[下文](#部分开篇与收尾) |

### 正文

文件名前缀与当前印刷章号对应；部分的分工见 [README](README.md#全书结构)。

| 部分 | 章节源码（按印刷顺序） |
|---|---|
| 一 · 学习 | [01 函数与损失](book/chapters/01-functions-and-loss.tex)、[02 梯度下降](book/chapters/02-gradient-descent.tex)、[03 非线性](book/chapters/03-nonlinearity.tex)、[04 反向传播](book/chapters/04-backpropagation.tex)、[05 泛化](book/chapters/05-generalization.tex) |
| 二 · 矩阵 | [06 向量与点积](book/chapters/06-vectors-and-dot-products.tex)、[07 矩阵乘法](book/chapters/07-matrix-multiplication.tex)、[08 MLP](book/chapters/08-mlp.tex) |
| 三 · 文字 | [09 Tokenizer](book/chapters/09-tokenization.tex)、[10 预测任务](book/chapters/10-language-model-task.tex)、[11 分类损失](book/chapters/11-classification-loss.tex)、[12 Embedding](book/chapters/12-embeddings.tex) |
| 四 · 上下文 | [13 上下文与 RNN](book/chapters/13-context-and-rnn.tex)、[14 Attention 与 Q/K/V](book/chapters/14-attention-qkv.tex)、[15 Self-Attention](book/chapters/15-self-attention.tex)、[16 位置与多头](book/chapters/16-position-and-multihead.tex) |
| 五 · Transformer | [17 Block](book/chapters/17-transformer-architecture.tex)、[18 FFN 与输出头](book/chapters/18-ffn-and-output-head.tex)、[19 三维前向](book/chapters/19-transformer-forward-pass.tex)、[20 联合训练](book/chapters/20-language-model-training.tex)、[21 逐词生成](book/chapters/21-autoregressive-generation.tex)、[22 真实尺度](book/chapters/22-real-models.tex) |
| 六 · 助手 | [23 ICL](book/chapters/23-pretraining-and-icl.tex)、[24 训练反馈与推理时计算](book/chapters/24-post-training-and-inference.tex)、[25 RAG](book/chapters/25-rag.tex)、[26 工具与 Agent 循环](book/chapters/26-tool-use-and-agents.tex)、[27 协议与多 Agent](book/chapters/27-protocols-and-multi-agent.tex)、[28 数据、训练与部署](book/chapters/28-training-and-deployment.tex) |
| 七 · 架构 | [29 现代 Transformer](book/chapters/29-modern-transformers.tex)、[30 技术判断](book/chapters/30-evaluating-new-models.tex) |
| 八 · 视觉（扩展） | [31 CNN](book/chapters/31-cnn.tex)、[32 ViT](book/chapters/32-vit.tex) |
| 九 · 联想记忆（扩展） | [33 线性写入与误差修正](book/chapters/33-linear-associative-memory.tex)、[34 非线性检索与容量](book/chapters/34-nonlinear-memory.tex) |
| 终章 | [回到那四个 Token](book/chapters/epilogue.tex) |

### 标签与习题归属键对照

正文章文件名中的编号是当前印刷章号；标签和 `exercises.json` 的 `slug` 使用不带章号的语义名称，调整章序时保持稳定。`owner` 保存目标标签，`slug` 用于题目分组；请按下表找到对应文件。

下表列出序章、各章与附录练习入口。同一行中的局部标签只定位到该文件内的小节，不一定代表整章。表格由 `generate_chapter_navigation.py` 从实际输入顺序、正文标签及练习宏生成，`--check` 会检查是否过时。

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
| C 题库 · D 答案 | 由 [exercises.json](book/exercises.json) 生成[题库](book/chapters/appendix-c-exercises.tex)与[题库答案](book/chapters/appendix-d-exercise-solutions.tex)；[随堂自测答案](book/chapters/appendix-d-self-check-solutions.tex)手写 |
| E 术语表与索引 | 源：[基础词条](book/chapters/glossary-source-core.tex)、[现代词条](book/chapters/glossary-source-modern.tex)、[英文映射](book/chapters/glossary-source-english.tex)；生成：[拼音主表](book/chapters/appendix-e-glossary.tex)、[英文简表](book/chapters/appendix-e-english-index.tex)；手写：[概念图](book/chapters/appendix-e-concept-map.tex) |
| F 来源 | [来源条目](book/chapters/appendix-f-sources.tex)，链接记录 [source-audit.json](book/source-audit.json) |
| G 版本与带日期断言 | [版本说明](book/chapters/appendix-g-revision-notes.tex)，断言表由 [dated-claims.json](book/dated-claims.json) 生成 |

### 其他文件

- `book/figures/`：TikZ 教学图，写法见[排版与图表](#排版与图表)。
- `book/smoke-tagging.tex`：CI 在整书构建前编译的最小 Tagged PDF 冒烟测试。

## 生成文件

下列文件不要手改；修改维护来源，并在正文修改完成后运行对应生成器：

- `book/chapters/appendix-c-exercises.tex`、`book/chapters/appendix-d-exercise-solutions.tex`、`book/part-reviews.tex`、`book/chapter-practice.tex`
- 本页“标签与习题归属键对照”中的标记表格
- `book/chapters/appendix-e-glossary.tex`、`book/chapters/appendix-e-english-index.tex`、`docs/TERM_OCCURRENCES.md`
- `book/figures/reference-qr.tex`、`docs/REFERENCES.md`
- `book/chapters/appendix-g-revision-notes.tex` 中的断言表

| 内容 | 维护来源 | 生成命令（仓库根目录） |
|---|---|---|
| 题库、D.1 解答、部分复习 | [exercises.json](book/exercises.json) | `python3 scripts/generate_exercise_bank.py` |
| 各章练习指针、答案导航与本页源码对照表 | 题库、实际输入顺序、正文标签和答案标题 | `python3 scripts/generate_chapter_navigation.py` |
| 拼音术语主表与[出现章节表](docs/TERM_OCCURRENCES.md) | [基础词条](book/chapters/glossary-source-core.tex)、[现代词条](book/chapters/glossary-source-modern.tex)、[英文映射](book/chapters/glossary-source-english.tex)及生成器映射 | `python3 scripts/generate_bilingual_glossary.py` |
| 英文简表 | 已生成的术语主表 | `python3 scripts/generate_english_index.py` |
| 二维码与[网页参考清单](docs/REFERENCES.md) | [source-audit.json](book/source-audit.json) | `python3 scripts/generate_reference_assets.py` |
| 带日期断言表 | [dated-claims.json](book/dated-claims.json) | `python3 scripts/check_dated_claims.py --write` |

题库的 `hint` 保存可选提示，`solution` 直接保存计算、论证或实验解答；不要在答案里补回统一的“第一步／解题过程／核对”标题。D.1 由生成器按章汇集提示；D.2 在各章的 `answerhints` 环境中维护提示，`\checkanswer{题号}{题型}` 后直接写解答。代码保留必要的输入、预期输出与检验条件。

题库、章末导航、双语术语和参考资产生成器支持 `--check`。英文简表生成器直接写文件，应检查生成后的差异，不支持 `--check`；断言复核见[带日期断言与来源](#带日期断言与来源)。

## 部分开篇与收尾

文案维护在 [part-maps.tex](book/part-maps.tex)，累积复习 R 题维护在 [exercises.json](book/exercises.json)。序章放在第一部分之前；开篇引入问题，收尾回答问题并串联本部分的章节。

| 位置 | 内容与写法 |
|---|---|
| 开篇：为什么从这里开始 | 1–2 句承接上一部分或序章，提出具体问题；扩展路径注明“主线不依赖”。 |
| 开篇：先想一想 | 一道凭直觉可答的题，只用已知词语；浅蓝框提示“凭直觉答就行，本部分末尾会给出答案”。 |
| 开篇：学完你能做到 | 两条，用“算出、判断、说明、写出”等动作描述。 |
| 开篇：地图与路线 | 每个实际章节只列一次，兼容标签不另列；路线用“（你在这里）”标出当前位置，完整九格图放在附录 A 的路线细目中。 |
| 收尾：回到开篇 | 复述问题并给出简答，链接到本部分的答案小节。 |
| 收尾：累积复习与下一步 | 接生成的两道 R 题，再交代下一部分；主线结束处说明后面是两条扩展路径。 |

问题、地图与答案的当前内容直接查源码，不另维护副本。每部分用 `\partthink<键>` 共用首尾问题，`\partentry<键>` 和 `\partexit<键>` 调用通用宏；收尾再调用生成的 `\partreview<键>`。答案处标 `\phantomsection\label{partq:<部分键>}`，保证读到该处时能认出它在回答开篇问题。

[main.tex](book/main.tex) 中的顺序为 `\part{…}\label{part:<键>}` → `\partentry<键>` → 章节 `\input` → `\partexit<键>`。第九部分的框架来源署名紧跟开篇；跨部分引用使用部分名称及 `\hyperref[part:<键>]`，不写死编号。

`check_book_contract.py` 检查序章位置、首尾配对与答案归属；`validate_book.py --pdf` 检查开篇元素和收尾所在部分。开篇须在一页内；增加文字后渲染九个开篇页检查。收尾前保留 `\Needspace`，可独占部分结束页；同时检查章末留白，避免与固定小结重复。部分收尾页与章节自身的尾页分别验收。

## 工作流

| 工作流 | 触发 | 作用 |
|---|---|---|
| [Build one PDF book](.github/workflows/build-latex.yml) | 改动 `book/`、`scripts/` 或该工作流 | 源码检查 → 最小 Tagged 冒烟测试 → 整书构建 → 成品检查 → MathML、灰度、色觉模拟、veraPDF；成功时上传 `ai-by-intuition-book` 与 `pdfua2-machine-audit` |
| [Review dated assertions](.github/workflows/check-dated-claims.yml) | 每周一 03:17 UTC，以及改动断言、来源或正文 | 检查断言到期日，并联网比较 MCP 官方当前修订与书中版本；整书构建只做离线的到期检查 |
| [Check Markdown links](.github/workflows/check-docs.yml) | 改动 Markdown | 本地链接目标存在、README 含许可声明 |
| [Real GPT-2 reproducibility experiment](.github/workflows/gpt2-real-experiment.yml) | 手动，或改动该实验 | 下载固定修订的 GPT-2 权重做一次真实推理，结果见[下方记录](#gpt-2-真实权重实验)；不阻断 PDF 构建 |
| [Publish validated book](.github/workflows/publish-release.yml) | 手动 | 从选定的成功构建创建新 Release，见[正式发布](#正式发布) |

路径过滤决定是否触发整书构建：只改 Markdown 不会编译 PDF。不要把“未触发”说成“已通过”。

## 构建与依赖固定

- 本地与 CI 都通过 `bash scripts/build_book.sh` 构建。提交号依次取 `BOOK_BUILD_SHA`、`GITHUB_SHA`、`git rev-parse HEAD`，印在封面版权信息和附录 G；没有 Git 信息的源码包会省略整句来源说明，不要手填 `local-build` 之类的占位值。提交号变化时脚本强制刷新 PDF。
- 所有第三方 Action 固定到完整提交 SHA；veraPDF 1.30.2 按镜像摘要拉取：`verapdf/cli@sha256:d5ee329657cf9bc4b2400392dd54c7d0a0ce9980ff6fa2da5590eebeec007cdb`。
- 仍会浮动的部分：`texlive_version: 2026` 是年份选择而非镜像摘要，apt 安装的 Noto 字体与 Poppler 取决于当时的 Debian 索引。因此不声称字节级可复现；`pdfua2-machine-audit` 中的 `texlive-environment.txt`、`runner-environment.txt`、`verapdf-image.txt` 记录了每次实际使用的版本。
- 构建检查的 Python 依赖版本以 [requirements-book.txt](requirements-book.txt) 为准，本地与工作流共用同一清单；CI 在首次源码检查前选择 Python 3.12 并安装这些依赖。PyTorch 教学实验另见 [requirements-teaching.txt](requirements-teaching.txt)。

三处 NumPy 固定版本对应不同的验证基线，分别维护：

| 用途 | NumPy 与环境 | 保留该版本的原因与验证范围 |
|---|---|---|
| 整书构建与检查 | [requirements-book.txt](requirements-book.txt)：NumPy `2.3.5`；CI 使用 Python `3.12` | 沿用完整 PDF 构建流水线的数值复算与审计基线；这一环境不安装 PyTorch。 |
| PyTorch 教学实验 | [requirements-teaching.txt](requirements-teaching.txt)：NumPy `2.5.0`、PyTorch `2.14.0`；已验证 Python `3.14.6` | 与附录 B、Notebook 的 CPU/float64 前向和梯度对照记录一致。 |
| 固定 GPT-2 真实实验 | [实验工作流](.github/workflows/gpt2-real-experiment.yml)：NumPy `1.26.4`、PyTorch `2.5.1`、Transformers `4.46.3` | 保留已完成真实实验的依赖组合，复跑时另存完整安装记录；细节见[GPT-2 实验记录](#gpt-2-真实权重实验)。 |

这些是已验证组合，不是 NumPy 版本之间必然不兼容的声明。选择任务对应的已有环境安装清单，用同一解释器执行检查和 `-m pip`，不把两份清单连续装进同一环境。若要统一版本，先分别重跑整书 CI、教学梯度对照与固定 GPT-2 真实实验，再更新清单和验证记录；个人环境的绝对路径不写入仓库。

**升级依赖时：**单独开 PR；Action 的 SHA 从上游官方标签重新获取；附上新旧环境记录；源码检查、成品检查、全部公式 MathML 关联和 veraPDF 零失败都要通过；页数或结构数量的意外变化要说明原因。

## 无障碍：机器验收与边界

`book/main.tex` 使用 `\DocumentMetadata{lang=zh-CN,tagging=on,pdfstandard=ua-2,tagging-setup={math/setup=mathml-AF,viewer/pane/mathml=false}}`。MathML 保留在每个公式的关联文件中，供辅助技术读取；不登记到阅读器的附件面板，避免显示数千个内部 XML 文件。CI 阻断以下任一失败：

- 结构树、标题层级、表头、Figure 与 Caption 的嵌套和中文替代文字（`validate_book.py --pdf`）；
- 每个公式都有可解析的 MathML 关联文件，且这些内部 XML 不出现在附件面板（`validate_mathml_af.py`）；
- veraPDF PDF/UA-2 零失败。

这些只覆盖机器可验证的规则。项目不安排真实读屏器体验测试，机器通过不代表辅助阅读器中的实际体验已经验证。

**已知限制：**TeX Live 2026 的 LuaMML 处理原生 `amsmath` 的 `align*` 时触发 `luamml-amsmath.lua:63: assertion failed`。正文改用 `aligned` 组合；整书构建遇到 `align*` 会直接报出该断言，升级 LaTeX 或 LuaMML 后可在最小文档中试用 `align*` 复查。

不要通过换用其他 TeX 引擎、移除 `\DocumentMetadata`、关闭标签、删掉替代文字、忽略失败或降低阈值来让 CI 通过。

## 灰度与人工校样

CI 对每页做灰度预检（`audit_grayscale_pdf.py`：接近空白的页、贴边的深色像素），并对 Q/K/V 图做三种色觉模拟（`audit_color_roles.py`）。这只是粗筛，不能代替人工看页面。

人工校样用 `scripts/print_proof.py` 生成灰度页图、逐页检查表和来源摘要，不修改 PDF：

```bash
# 关键页
python3 scripts/print_proof.py book/build/main.pdf --pages 1-6,last --out-dir book/build/print-proof
# 发布前逐页
python3 scripts/print_proof.py book/build/main.pdf --all --scale 1100 --out-dir book/build/print-proof \
  --audit-json pdfua-audit/grayscale-audit.json
```

传入同一次 CI 的 `grayscale-audit.json` 时，PDF 哈希或源码提交不一致会直接拒绝生成，避免混用不同构建。逐页核对：

- 颜色之外仍能区分角色：Q/K/V、梯度正负、Mask 可见与否要有字母、数值、线型或位置提示；
- 中文、上下标和长 URL 不溢出，没有缺字；
- 图表的表头、单位、线型在灰度下可辨，图题与替代文字表达主要信息；
- 目录、交叉引用、脚本路径与本次构建一致；跨页的例子、题目和答案能追溯。

审阅记录要写明完整提交号、CI 运行号、审阅人和日期，与机器验收结果分别记录，不能沿用旧 PDF 的结论。

## 带日期断言与来源

- 协议、API、模型配置和架构事实查官方规范、固定提交或原论文；正文、脚本、附录 F、附录 G、[dated-claims.json](book/dated-claims.json) 与 [source-audit.json](book/source-audit.json) 一起更新。
- 断言清单的唯一来源是 [dated-claims.json](book/dated-claims.json)，附录 G 的表格由 `python3 scripts/check_dated_claims.py --write` 生成。复查周期为“90 天或出现新修订，以先到者为准”。
- `checked_utc` 是实际复核内容的日期，使用 UTC。每周的定时工作流与每次整书构建都会检查到期日期；定时工作流还会联网比较 MCP 官方入口，指向新修订时失败，手动复查运行 `python3 scripts/check_dated_claims.py --self-test --online --check-due`。处理方式：先重新阅读规范、核对正文示例和请求字段，再更新版本与 `checked_utc`。编译日期、链接可访问或 CI 成功都不能替代内容核验，也不要为了解除门禁直接改日期。
- 附录 F 的逐条链接记录在 [source-audit.json](book/source-audit.json)；网页清单 [REFERENCES.md](docs/REFERENCES.md) 与二维码由 `python3 scripts/generate_reference_assets.py` 生成。

## 复算与题号

复算脚本总表在[附录 B 源码](book/chapters/appendix-b-pytorch-lab.tex)（标签 `app:reproduction-scripts`），`check_book_contract.py` 检查关键脚本都列在表中。默认只运行离线实验；Claude 等付费 API 的真实调用需要明确授权，中文分词器的 `--real` 只下载固定版本的分词器文件。

C 题和 R 题各按印刷顺序连续编号，由 `generate_exercise_bank.py` 校验。每题的 `key` 是独立于印刷题号的稳定语义键；脚本按 `key` 查题，正文可链接 `exercise:<key>`，答案可链接 `solution:<key>`。增删题目后重排印刷题号并重新生成题库与章末导航，同步带题号的手写引用；不保留旧编号兼容字段或锚点。

正文章内按“基础、标准、挑战”排列，同档保留知识依赖顺序；每章及设有练习的附录至少一题可直接计算或辨认的基础入口，不靠改标降低综合题难度。二维梯度扩展题归入附录 B 的迷你实验组，不挤占主线训练章；题库生成器的 `APPENDIX_PRACTICE` 维护附录组的归属与顺序。每部分第一道 R 题的 `warmup_key` 指向该部分的一道基础 C 题，生成器据此给出热身入口。标准、挑战题答案按需要展开关键中间步骤、验算方法或具体错因；开放挑战题写明假设、交付物与验收条件，给出一种可复算方案并说明结论的适用范围。题目要求代码时，答案应给出能运行的代码或明确的验收方案。

## 正式发布

主分支构建产生草稿工件；正式版本由维护者签核后手动创建 Release。使用尚不存在的语义化版本号和 Git 标签，修订已发布内容时另发新版本。

对拟发布的同一次构建完成签核，记录完整提交号、CI 运行号、负责人和日期：

1. 选定 `main` 上成功的 [Build one PDF book](.github/workflows/build-latex.yml)，同时取得 `ai-by-intuition-book` 与 `pdfua2-machine-audit`。核对源码、数值、成品排版、全部公式 MathML 关联和 veraPDF PDF/UA-2 零失败；PR 的绿灯不能替代。
2. 按[灰度与人工校样](#灰度与人工校样)逐页审阅同一份 PDF，重点核对改动的算例、图表和分页。
3. 核对附录 F 中飞天闪客课程及 Alex Wang 文章的集中署名与链接，确认没有复制原文或图片；逐项核对引用的模型配置、JSON 片段和第三方图示的使用条款。
4. 运行 `python3 scripts/check_dated_claims.py --self-test --online --check-due`，确认附录 G 没有到期或落后于官方新修订的条目。
5. 写好新版本的发布说明，核对封面底部与附录 G 中的版本和提交号。

在 [Publish validated book](.github/workflows/publish-release.yml) 中从 `main` 手动运行，填写 `version`（新版本号，如 `vMAJOR.MINOR.PATCH`）和 `build_run_id`（选定的成功运行编号）。工作流会拒绝已有标签或 Release，以及不属于本仓库、未成功或不在 `main` 上的构建；构建后若 `main` 又改动了 `book/`、`scripts/` 或构建工作流，须重新构建。

工作流下载该次构建的 PDF 与机器审计，复核页数、MathML、veraPDF 和环境记录后，创建 Release 并附上 `AI-by-Intuition-Book.pdf`、`SHA256SUMS`、`build-audit.zip`。发布说明包含版本、日期、源码提交及原始构建；发布后同步 README 与[勘误与反馈](#勘误与反馈)的版本信息。

## 勘误与反馈

本节只记录已确认、会影响读者理解或计算的问题。排版小问题和措辞改进直接在主分支修订，不逐条列出。

请在 [Issues](https://github.com/CoCoThink/ai-by-intuition/issues) 中写明：

- PDF 的版本与提交号（印在封面版权信息和附录 G）、页码和章节；
- 原文、算出的结果和期望结果，最好附上输入数据或复算步骤；
- 图形问题附截图。

发现的问题直接在源码中修正；是否补检查见[检查分工](#检查分工)。需要保留读者提醒时，在本节登记。

提交 PR 时说明改善了哪一种初学者困惑，附上手算核对步骤，并确认相关检查通过。

## GPT-2 真实权重实验

本实验对应“从三维到真实模型”一章的 ★ 选读复算（附录 G 引用其结果），**不阻断 PDF 构建**。

### 输入与依赖约定

- 模型：`openai-community/gpt2`
- 固定权重 revision：`607a30d783dfa663caf39e06633721c8d4cfcd7e`
- 默认 Prompt：`The capital of France is`
- 运行平台：Ubuntu 24.04、独立 Python 虚拟环境、CPU 推理
- 主依赖：PyTorch 2.5.1、Transformers 4.46.3、NumPy 1.26.4、Matplotlib 3.9.2
- Attention 后端：`eager`；输出第一层首头热图

### 已完成的固定版本真实实验（2026-10-23）

成功工作流：[Real GPT-2 reproducibility experiment #39897932969](https://github.com/CoCoThink/ai-by-intuition/actions/runs/39897932969)。对应源码提交：[`a20a0c15f3c46b6102c8ac5222b5607ee731a46a`](https://github.com/CoCoThink/ai-by-intuition/commit/a20a0c15f3c46b6102c8ac5222b5607ee731a46a)。[下载该运行的工件](https://github.com/CoCoThink/ai-by-intuition/actions/runs/39897932969/artifacts/12477398540)。

| 检查 | 真实输出 |
|---|---|
| 模型 commit | `607a30d783dfa663caf39e06633721c8d4cfcd7e` |
| 运行环境 | torch `2.5.1+cpu`、transformers `4.46.3`、numpy `1.26.4` |
| 英文 Prompt | `The capital of France is` |
| 真实分词 | 5 个；`[464, 3139, 286, 4881, 318]` |
| 模型 logits | `(1, 5, 50257)`，全部有限 |
| Softmax 总和 | `T=0.7/1.0/1.5` 均为 `1.00000000` |
| 首层首头因果掩码 | 未来位置权重最大绝对值 `0` |
| T=1.0 的候选示例 | `' the'` 概率 `0.08459`；`' Paris'` 概率 `0.03224` |

这组真实数据来自上述运行下载的 `gpt2-console.txt`，热图来自 `gpt2-attention.png`。最初用 float32 对五万多个概率求和时曾得到 `1.00001204` 的舍入结果；改用 float64 后通过了同一模型的概率归一化检查。这属于**数值审计精度修正**，并未调整模型权重。

### GitHub Actions 入口

在[可选 GPT-2 真实实验](.github/workflows/gpt2-real-experiment.yml)对应的 GitHub Actions 工作流中选择 **Run workflow**。工作流文件或实验脚本在主分支发生修改时，也会独立触发运行；不属于 PDF 主 CI。

成功工件 `gpt2-real-repro-report` 应含：

- `revision.txt`：本次源码 SHA；
- `python-packages.txt`：实际安装的完整依赖版本；
- `gpt2-console.txt`：Token 数和 ID、完整 logits 形状、三种温度的 Top-5 和概率和；
- `gpt2-attention.png`：第一层第零个头的因果 Attention 灰度热图。

程序会检查最后一位词表宽度为 50,257，概率和接近 1；概率归一化检查使用 float64 累加，避免大词表的 float32 求和舍入误差；Attention 上三角（未来 Key）最大绝对值小于 1e-6，每行权重和接近 1。

**证据边界：**预跑必须由完成的真实权重工作流报告支持，离线公式自检不足以给出真实 Token 数或 Top-5。这里只锁定四个顶层依赖，运行时保存实际的完整传递依赖清单。这是英文 Prompt 的数学与模型接口 sanity check，不涉及正式模型质量评测。下载公开权重需要联网，网络或依赖故障不会影响独立的 PDF 构建。

## 后续计划

以下内容尚未实施，拟在助手部分的证据与工具讨论之后，整合为两章：

| 拟设章节 | 整合已有内容 | 需要补齐的教学闭环 |
|---|---|---|
| 评测：怎样知道助手变好了？ | 技术判断中的基准、评测污染、LLM 评审；RAG、工具与协议中的证据和工具核对 | 用季度报告任务建立固定测试集，手算正确率与任务完成率；比较检索、工具及权限检查的消融结果，配复算脚本、开放设计题和解答。 |
| 幻觉与校准：什么时候该查证或拒答？ | 校准选读、RAG 的证据缺口与来源核验、工具结果的可信边界 | 用同一组问题区分事实错误与置信度偏差，手算置信度分组及拒答后的覆盖率和准确率；加入检索、查证、拒答的流程图与练习。 |

先完成可复算案例，再调整章节顺序；提示注入与权限设计继续衔接协议章，避免把“有来源”写成“已经核验”。验收覆盖正文、习题、提示与解答，并运行既有数值、引用、排版与无障碍 CI。

## 贡献与许可

教材正文、LaTeX/TikZ、文档及正式 PDF 采用 [CC BY 4.0](LICENSE)；`scripts/` 与 `.github/workflows/` 采用 [MIT](scripts/LICENSE)，范围和建议署名见 [README](README.md#开放许可证与转载)。提交前请确认你有权按对应许可证贡献这些内容；引用第三方材料时标明来源和原始许可，未经授权的内容不要并入仓库。

教学 Notebook 与本 PDF 的代码版本分别核对，运行前填写封面底部的提交号；固定依赖见 [requirements-teaching.txt](requirements-teaching.txt)，环境选择见[构建与依赖固定](#构建与依赖固定)。
