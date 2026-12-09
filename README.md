# book-deconstruct-platform

把一本 PDF 书拆成 **速读页 + 知识图谱 + 跨书主题网**，并接入一个自包含的静态阅读平台。
这是一个 [WorkBuddy](https://www.workbuddy.cn) Skill —— 装上之后，对 Agent 说「拆这本书」，它就会按同一套流水线产出全部内容和页面。

> 新增一本书 = 注册一行配置即可上线，不需要改任何界面代码。这是整套设计的硬约束。

## 它产出什么

一本书变成四样东西：

| 产物 | 文件 | 说明 |
|---|---|---|
| 可检索原文 | `pages.json` / `manifest.json` / 按章 `*.md` | 页码 ↔ 标题 ↔ 正文的映射，供后续引用定位 |
| 知识图谱 | `graph.json` | 节点（概念/命题/案例/方法）+ 边（支撑/反驳/因果/前提）+ 分层 + 导览 |
| 速读页 | `slides.json` | 14–18 页，每页一个论点，带排版组件 |
| 平台页面 | `index.html` | 单文件自包含，双击即开，不外链任何资源 |

## 安装

```bash
# 方式一：克隆到 skills 目录（目录名就是 skill 名，不要改）
git clone https://github.com/Dmonke-bryan/book-deconstruct-platform.git \
  ~/.workbuddy/skills/book-deconstruct-platform

# 方式二：手动复制
cp -r book-deconstruct-platform ~/.workbuddy/skills/
```

Windows 下是 `C:\Users\<你>\.workbuddy\skills\`。

装好后在 WorkBuddy 里说「把这本书拆进平台」或「按同一流程拆 XX 书」即可触发。

## 依赖

```bash
pip install pymupdf          # 必需：PDF 解析
pip install rapidocr-onnxruntime onnxruntime   # 仅扫描版需要（OCR 分支）
node --version               # 仅渲染校验需要
```

只有文本层的 PDF 不需要 OCR，那一大坨依赖可以不装。

## 八阶段流水线

```
1 探测      probe_pdf.py        有没有文本层？水印长什么样？
2 切章      scan_headings.py    章节起始页 → extract_sections.py 切 md
   └─ 无文本层分支 ocr_pages.py  180dpi + 限线程 + 断点续跑
3 通读      标题扫描 + 定点抽读   不要通读 20 万字，会烧掉整个上下文
4 图谱      build_graph.py      89 节点 / 164 边 / 8 层 / 10 段导览（一本 20 万字的典型量级）
5 速读      build_slides.py     18 页，每页一个可被反驳的论点
6 索引      README-索引.md       页码映射 + 阅读路径 + 概念速查
7 注册      register_book.py    写 registry.json + 挂 themes.json
8 校验      validate.py         五项断言 + DOM stub 渲染检查
```

## 十个排版组件

速读页不是把文字堆进 `<div>`。`references/platform-schema.md` 里定了 10 个组件，每个都有明确的语义边界：

`two-col` 双栏对照 · `tablewrap` 表格 · `callout` 侧注 · `warn` 警告 · `bigquote` 大字引文 · `flow` 流程 · `numbered` 有序要点 · `cards` 卡片组 · `steps > ol > li > span` 编号步骤 · `stats` 数据条

组件用错不算语法错误，但会静默变形（`steps` 里塞 `.item` 就会丢编号圆点）。

## 脚本

| 脚本 | 作用 | 备注 |
|---|---|---|
| `scripts/probe_pdf.py` | 探测页数、每页字符数、揪出重复出现的水印行 | 先跑这个，再决定走不走 OCR |
| `scripts/scan_headings.py` | 双模式：PDF 找章节起始页 / 拆解目录列小节标题 | `--pattern` 可改章节正则 |
| `scripts/extract_sections.py` | 按 `sections.json` 切章 | 保留全角冒号；页码缺口会告警 |
| `scripts/ocr_pages.py` | OCR 流水线 | 180dpi、单线程、4 进程、断点续跑 |
| `scripts/register_book.py` | 注册书目并挂主题 | 可重复执行，幂等 |
| `scripts/validate.py` | 五项校验 + 可选渲染检查 | 悬空边、重复 id、focus 越界、主题引用失效 |
| `scripts/render_check.js` | Node + DOM stub 统计书架卡片数 | 不用起浏览器也能验证渲染 |

## 这份 Skill 里最值钱的东西

不是脚本，是判断。三个例子：

**找「图心」。** 每本书只有一个能被反驳的锋利区分，它决定整张图的重心。《奖励的恶果》是「条件结构 vs 无条件」，不是「奖励不好」；《家庭的觉醒》是「自我 vs 真我」，不是「别焦虑」。找错图心，图谱就是章节的目录树。

**分层按论证走，不按章节走。** 层名要能连读成一句话，连不成说明分错了。八层连读：「起点 → 七种迷思 → 九大恐惧 → 把爱从恐惧中分离 → 期望与反应 → 静默与无角色 → 自主·共情·规矩 → 边界与反复」，读下来就是这本书的论证链。

**局限性要写成「这本不给什么」。** 并指向平台上能补它的那本书。《家庭的觉醒》强在内省、弱在话术，所以主题网里它和《如何说孩子才会听》绑在同一批主题下互补。

## 已知的坑

`references/pitfalls.md` 收了 26 条，都是真踩过的。几条高频的：

- **`#view` 没设 flex 容器** → 书架第 4 张卡被裁掉，数据全对但只显示 3 张。这种「数据对、渲染错」的问题只能靠 DOM stub 数卡片数发现。
- **节点 id 带空格或全角冒号** → 表现为悬空边，报错信息指向完全无关的位置。
- **Python 三引号拼 JS** → `\/` 二次转义，报 `Invalid regular expression flags`。改用 `json.dumps` 注入常量。
- **OCR 多进程各抢满线程** → 45 分钟没跑完一半。改单线程 + 4 进程后 0.65 页/秒。

## 目录结构

```
book-deconstruct-platform/
├── SKILL.md                    主流程：8 阶段 + 检查点
├── README.md
├── references/
│   ├── platform-schema.md      graph/slides/registry/themes 字段 + 排版组件
│   ├── content-craft.md        怎么找图心、分层、写节点、排导览
│   └── pitfalls.md             26 个坑：症状 → 原因 → 修法
├── scripts/                    7 个可直接运行的脚本
└── assets/templates/
    ├── build_graph.py          图谱脚本骨架（含断言）
    ├── build_slides.py         速读脚本骨架
    ├── meta.example.json
    └── sections.example.json
```

## 实战验证

这套流程已在 12 本育儿书上跑通，产出平台：12 本书 / 124 条跨书主题连线 / 12 个主题 / 单文件 0.9 MB HTML（数据全内嵌，无外链）。
单本 20 万字的书，从 PDF 到上线约 1–2 小时（含写图谱与速读内容）；其中 OCR 分支额外 8 分钟 / 336 页。

## License

MIT
