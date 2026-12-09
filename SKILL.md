---
name: book-deconstruct-platform
description: 把一本书的 PDF 拆解成「速读页 + 知识图谱 + 跨书主题网」，并接入自建的自包含静态速读平台（新增一本书 = 注册即可上线）。当用户说「拆某本书」「按同一流程把这本书接进平台」「给书架加一本书」「做个 15 分钟速读 / 知识图谱」「补跨书主题网」，或要求从零搭一个多书速读 + 图谱 + 主题网的 HTML 阅读平台时使用。覆盖文本层探测与 OCR 分支、按章切分、图谱节点/边/导览设计、速读页排版、注册重建与三层校验。
agent_created: true
---

# 拆书平台流水线

## 这套流程在做什么

把一本 PDF 书变成三个东西，再挂进一个自包含的 HTML 平台：

1. **可检索的原文**：`pages.json` + 按章 markdown + `manifest.json`
2. **知识图谱**：`graph.json`（节点 / 边 / 分层 / 导览）
3. **速读页**：`slides.json`（14–18 页，带排版组件）

平台读 `registry.json` 决定有几本书，读 `books/<id>/` 决定内容，读 `themes.json` 决定跨书主题网。**新增一本书不改任何界面代码**，这是整套设计的关键约束——任何「为了这本书改 UI」的冲动都应当先怀疑。

平台路径不固定，由用户的书库决定。已知一套在 `D:/My_AI/育儿合集/速读平台`，书库在 `D:/My_AI/育儿合集`。开工前先确认这两个路径，后文用 `$PLATFORM` 和 `$LIB` 指代。

## 什么时候用

- 「拆《X》这本书」「把《X》接进平台」「书架再加一本」
- 「做一页跨书主题网」「按主题把几本书连起来」
- 「这个平台再补几本书」「从零做一套速读平台」

不适用：只要读书笔记 / 摘要（不必建图谱与平台）、只要 PDF 转文字（只跑阶段 1）。

## 流水线总览

| 阶段 | 产出 | 检查点 |
|---|---|---|
| 0 探测 | 页数、文本层字符密度 | 决定是否需要 OCR（<150 字/页 走 OCR 分支） |
| 1 切章 | `pages.json`、按章 md、`manifest.json` | 每章字符非空、页码连续无缺口 |
| 2 通读 | 章节核心概念清单 | 每章至少 2 个可确证的判断句 |
| 3 图谱 | `graph.json` | 断言通过、无孤立节点 |
| 4 速读 | `slides.json` | focus 全存在、页数 14–18 |
| 5 文档 | `00-全书拆解.md`、`README-索引.md` | 页码与文件名一一对应 |
| 6 注册 | `registry.json`、`themes.json` | 书目字段完整、每书挂 8–10 主题 |
| 7 重建 | `index.html`、别名页 | 三层校验全绿 |

每阶段结束再进下一阶段。**不要先把全部 md 读完再动手**——阶段 2 用标题扫描 + 定点抽读（见下），读完 20 万字会烧掉整个上下文。

## 一条命令序列（照抄后改路径）

```bash
cd "<skill 目录>"
python scripts/probe_pdf.py "<pdf>"                          # 1. 判断有无文本层
python scripts/scan_headings.py "<pdf>"                      # 2. 列出章节起始页
#    按输出编辑 sections.json（样例见 assets/templates/sections.example.json）
python scripts/extract_sections.py --pdf "<pdf>" --out "$LIB/.拆解-<书名>" \
       --sections sections.json --noise "公众号：.*"          # 3. 切章
python scripts/scan_headings.py "$LIB/.拆解-<书名>"           # 4. 看每章小节，定层
#    复制 assets/templates/build_graph.py → 填 4 块 → 运行，确认无悬空边
#    复制 assets/templates/build_slides.py → 写 14–18 页 → 运行
#    写 00-全书拆解.md 与 README-索引.md
python scripts/register_book.py --platform "$PLATFORM" --meta meta.json
python "$PLATFORM/build_platform.py"
python scripts/validate.py --platform "$PLATFORM" --render
```

## 阶段 0：探测 PDF

```bash
python scripts/probe_pdf.py "<pdf 路径>"
```

输出页数、总字符、平均字符/页、前 3 页样本、疑似水印行。

判定：

- **平均 ≥ 300 字/页**：有文本层，直接进阶段 1。
- **平均 < 150 字/页**：扫描版，必须先 OCR。跑 `scripts/ocr_pages.py`（见 `references/pitfalls.md` 的 OCR 章节：180dpi、`intra_op_num_threads=1`、4 进程、可续跑）。**不要开 6 进程**，会互相抢线程反而慢 6 倍。
- **中间地带**：抽 5 页看是否有乱码层（OCR 残渣）。宁可重 OCR。

顺手记下水印特征（常见「公众号：xxx」「关注微信公众号 xxx」），阶段 1 用正则剔除。

## 阶段 1：按章切分

1. 读目录页，拿到章节名清单。
2. 扫每页首行，定位每个章节标题的起始页（`python scripts/scan_headings.py "<pdf>"`）。
3. 把结果写成 `sections.json`（格式见 `assets/templates/sections.example.json`），跑 `scripts/extract_sections.py`。

`sections.json` 每项是 `{"title", "start", "end"}`，**页码 1-based 且含首尾**。分部页（「第二部分 教养的迷思」）单独占一页也要建条目，否则章与章之间会串页。

三个容易踩的点：

- **文件名保留全角冒号**。`第10章-迷思之七：家长需要控制一切.md` 是对的；把 `：` 删掉会得到 `第10章-迷思之七家长需要控制一切.md`，与 README 表格对不上。只替换空格（→ `-`）和半角冒号（→ 删除）。
- **分部页可能 OCR 错位**成「第一部 分新的觉醒」，用 `第[一二三四五]部\s*分` 宽松匹配。
- **清洗规则集中在一处**：水印行、连续空行压缩、首尾空白。改清洗只改 `clean()`。

跑完核对：每章 chars > 0，总字符数与 probe 一致（误差 <2%），章节页码首尾相接无缺口。

## 阶段 2：通读（省上下文的关键）

不要通读全文。按这个顺序：

1. **扫小节标题**：`python scripts/scan_headings.py "<拆解目录>"`——列出每章里 2–16 字、不以标点结尾的短行。这些基本就是原书的小标题，一本书的结构 10 分钟就出来了。
2. **定点抽读**：对每个核心概念 `grep` 关键词，读命中点前后 600–900 字。原文的定义句、案例、数字都在这里。
3. **只引用能确证的原句**。扫描版 OCR 的语序会乱，宁可不引，不要改写后当引文。

产出：一张「层 → 概念 → 关键句」的草稿表。这张表直接变成阶段 3 的 `N` 列表。

## 阶段 3：知识图谱

复制 `assets/templates/build_graph.py` 到 `.拆解-<书名>/build_graph.py`，填四块：`LAYERS`、`N`、`E`、`TOUR`。

经验参数（12 本书验证过的区间）：

| 项 | 区间 | 说明 |
|---|---|---|
| 节点 | 38–90 | 薄书 40 上下，厚书 85 上下；低于 35 撑不起导览 |
| 边 | 1.5–2.0 × 节点 | 边太少图会散，太多会糊 |
| 层 | 6–8 | 按「立论 → 机制 → 方法 → 边界」切，不要按章节切 |
| 导览 | 8–10 段 | 每段 4–8 个节点，讲一个完整转折 |

节点四类，前缀固定（写错前缀是最高频错误）：

- `article:` 章节 / 全书（`article:book`、`article:ch1`、`article:part2`、`article:appendix`）
- `claim:` 作者的判断句（可被支持或反驳）
- `concept:` 概念 / 工具 / 隐喻
- `case:` / `fear:` / `myth:` / `shift:` / `entity:` 案例、恐惧、迷思、转变、人物（按书自定，一书内保持一致）

节点 ID **绝不能含空格**。曾出现 `case: Josh` 直接导致悬空边。

`summary` 写 60–120 字，要能独立读懂：是什么 + 为什么重要 + 一个具体细节。不要写「本章讲述了……」这种空壳。

边的类型沿用：`contains` `supports` `contradicts` `leads_to` `causes` `builds_on` `exemplifies` `cites` `related`。一条边只承载一个语义，`description` 写 2–8 字。

脚本末尾的断言是护栏，别删：

```python
assert len(ids) == len(nodes)          # 节点 ID 唯一
# 悬空边、悬空导览引用逐条报出
print("unused nodes:", ...)            # 应为空，否则有孤岛
```

跑完看 `nodes/edges` 数与 `unused nodes` 为空，再进下一步。

## 阶段 4：速读页

复制 `assets/templates/build_slides.py`，写 14–18 页。结构套路（按书调整，不要机械照搬）：

1. **hero 开场**：一句话主张 + 4 个数字（页数 / 章数 / 全书最有冲击力的计数 / 阅读分钟）
2. **核心区分**：全书最关键的一对概念，用 `two-col` 对照
3. **开场案例**：用 `flow` 拆成 3–5 步，末尾一句 `bigquote`
4. **机制层**：用 `tablewrap` 排 4–9 行，一行一个机制
5. **方法层**：每页一组「A vs B」或「四条 / 五步」
6. **收束**：`cards` 放 4 个可带走动作 + `callout warn` 写局限

排版组件只能用平台已有的（清单见 `references/platform-schema.md`）。**不要新写 CSS 类**——`index.html` 是自包含单文件，新类不会生效。

每页 `focus` 填 3–6 个节点 ID，必须是图谱里存在的。页数不要凑：内容不够就 14 页，硬撑到 18 页会稀释。

## 阶段 5：两份文档

- `README-索引.md`：章节 → 页码 → 文件名 → 核心内容 四列表 + 5 条阅读路径 + 概念速查 + 数据（字数 / 节点 / 边 / 页数）。文件名必须与磁盘一致。
- `00-全书拆解.md`：1.0–1.5 万字。结构：一句话 → 全书骨架 → 逐层拆解（带原文引用）→ 局限 → 与其他书的关系 → 今天就能做的 5 件事 → 一句话收束。

局限那一节不要写成客套。要具体：这本书缺什么、对谁不适用、哪个框架有争议、可能被误读成什么。

## 阶段 6：注册

```bash
python scripts/register_book.py --platform "$PLATFORM" --meta meta.json
```

`meta.json` 格式见 `assets/templates/meta.example.json`：`book` 是 registry 条目，`themes` 是「主题 id → note + nodeIds」。脚本可重复执行（同 id 先剔除，不会重复注册）。

`id` 用拼音短横线（`jiating-de-juexing`），一书一定，之后所有引用都靠它。

`registry.json` 追加一条（字段见 `references/platform-schema.md`）。新书追加到数组末尾即可，平台渲染时会 reverse，最新的自然排第一并带 NEW 角标。

`themes.json` 给这本书挂 **8–10 个**已有主题，每个主题给 1 句 note + 2–4 个 nodeIds。判断标准：

- 只挂「这本书确实提供了别人没有的角度」的主题，不要为了凑数全挂
- note 要写本书的**具体贡献**（一个机制、一个反例、一组工具），不要写「本书也强调关系」
- 若某主题已覆盖 11 本书而你只有一句泛泛的补充，宁可不挂
- 只有当某本书带来一个所有现有主题都装不下的维度时，才新建主题（12 本书只建了 12 个主题，克制是常态）

## 阶段 7：重建与校验

```bash
python "$PLATFORM/build_platform.py"
python scripts/validate.py --platform "$PLATFORM"
```

校验做五件事（缺一不可）：

1. `registry` 里每本书的 `books/<id>/` 都有 `slides.json` + `graph.json`
2. graph 内部：节点唯一、边两端存在、tour 与 layer 引用存在
3. slides 的 `focus`、themes 的 `nodeIds` 全部指向真实节点
4. `index.html` 内嵌 JSON 的 books / themes 数与源文件一致
5. 抽出页面 JS 跑 `node --check`（语法层）；可选 `--render` 跑 DOM stub 模拟渲染，统计书架卡片数

**书架卡片数必须等于书数。** 曾出现「只有 3 张卡」的问题，根因不是数据而是布局：`#view` 没设成 flex 容器，第 4 张被裁掉。若卡片数对但显示不全，查 `#view{flex:1;min-height:0;display:flex;flex-direction:column;overflow:hidden}` 是否还在。

## 交付回复怎么讲

用户要的不是「完成了」。最后一轮回复至少包含：

- 这本书的核心主张（一句）+ 3 个最值得看的点（带章号）
- 数据：页数 / 字数 / 节点 / 边 / 页数 / 主题数，以及平台总量变化（11 → 12 本，连线 116 → 124）
- 校验结论（哪些项跑过、结果如何）
- **一句诚实的判断**：这本书的短板、适合谁、与平台上哪本书互补

## 参考文件

- `references/platform-schema.md` — graph / slides / registry / themes 字段、CSS 组件清单、命名规范
- `references/content-craft.md` — 怎么选节点、写 summary、排导览、写速读页的具体手法
- `references/pitfalls.md` — 12 本书踩过的坑与修法（OCR、编码、ID、沙箱、校验）
- `assets/templates/build_graph.py` — 图谱脚本骨架（含断言）
- `assets/templates/build_slides.py` — 速读脚本骨架
- `assets/templates/sections.example.json` — 切章表的格式样例
- `assets/templates/meta.example.json` — 注册元信息与主题挂载样例
- `scripts/` — probe_pdf / scan_headings / extract_sections / ocr_pages / register_book / validate / render_check
