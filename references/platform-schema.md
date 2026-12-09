# 平台数据结构与组件清单

## 目录约定

```
$LIB/
├── <书名>.pdf                    # 源文件
├── .拆解-<书名>/                 # 拆解工作区（隐藏目录）
│   ├── pages.json                # {"source": 路径, "pages": [每页文本]}
│   ├── manifest.json             # [{title,startPage,endPage,file,chars}]
│   ├── <章>.md                   # 按章正文
│   ├── extract.py / build_graph.py / build_slides.py / register.py
│   └── 00-全书拆解.md / README-索引.md
└── 速读平台/                     # $PLATFORM
    ├── registry.json
    ├── themes.json
    ├── books/<id>/graph.json
    ├── books/<id>/slides.json
    ├── build_platform.py
    ├── index.html                # 生成物，勿手改
    └── 书架-全部书.html          # 同内容别名页
```

`pages.json` 的页码是 **1-based**，`pages[0]` 是第 1 页。`manifest` 的 `startPage/endPage` 同样 1-based 且含首尾。

## graph.json

```json
{
  "nodes": [{
    "id": "claim:core",
    "type": "claim",
    "name": "短标题（≤12 字）",
    "summary": "60–120 字，可独立读懂",
    "tags": ["核心论点", "基石"],
    "complexity": "simple | moderate | complex",
    "knowledgeMeta": {"category": "层名", "wikilinks": [], "backlinks": []},
    "layer": "L1",
    "size": 30
  }],
  "edges": [{
    "source": "claim:core", "target": "concept:ego",
    "type": "builds_on", "direction": "forward",
    "description": "2–8 字", "weight": 0.95
  }],
  "layers": [{"id": "L1", "name": "层名", "color": "#4f46e5"}],
  "tour": [{"order": 1, "title": "...", "description": "...", "nodeIds": ["..."]}]
}
```

硬约束：

- `id` 全局唯一、**不含空格**、前缀与 `type` 一致
- `layer` 必须是 `layers` 里存在的 id
- 边的 `source` / `target`、`tour.nodeIds` 必须存在
- `size` 是一个层内的相对大小（10–30），枢纽节点给 26–30
- `knowledgeMeta.category` 填所在层的 `name`，`wikilinks` / `backlinks` 留空数组

`weight` 用 0.8–0.95，表达“这条边有多确定/多重要”，平台用它做线宽。

## slides.json

数组，每项：

```json
{
  "kicker": "第3章 · 机制",
  "title": "一句话结论，不是章节名",
  "lead": "80–160 字导语，讲清这页要解决什么",
  "hero": false,
  "stats": [["308", "页原书"], ["22", "章"]],
  "focus": ["claim:core", "concept:ego"],
  "note": "页脚的一行补充：一个反常识提醒或一个边界",
  "html": "<div class=\"...\">...</div>"
}
```

- `hero: true` 只给第一页；平台会把 `title` / `lead` / `stats` 渲染成大标题版式
- `stats` 只在 hero 页有效，格式 `[[数值, 标签], ...]`，3–4 组
- `focus` 3–6 个，必须存在于该书 graph
- `note` 每页都写，它是“给读者的私房话”，不是摘要
- `html` 为 `""` 时是纯文本页

## registry.json

```json
{
  "_说明": "书目注册表。...",
  "libraryName": "育儿合集 · 速读与图谱",
  "librarySub": "...",
  "books": [{
    "id": "jiating-de-juexing",
    "title": "家庭的觉醒",
    "subtitle": "The Awakened Family",
    "author": "沙法丽·萨巴瑞",
    "translator": "上海社会科学院出版社",
    "year": "2020",
    "cover": {"tone": "#7c3aed", "tone2": "#db2777", "badge": "父母觉醒", "glyph": "醒"},
    "summary": "80–140 字，讲这本书主张什么、怎么展开",
    "oneLiner": "≤16 字的一句话钩子",
    "tags": ["家庭教育", "父母成长"],
    "stats": {"pages": 308, "chapters": 22, "words": "22.3万字"},
    "source": "D:/.../<pdf>",
    "detailDir": "D:/.../.拆解-<书名>",
    "addedAt": "2026-12-09"
  }]
}
```

`cover` 取色：一套色系内轮换（靛蓝 `#4f46e5` / 品红 `#db2777` / 青 `#0891b2` / 绿 `#16a34a` / 橙 `#ea580c` / 紫 `#7c3aed` / 深青 `#0d9488`），`tone2` 与 `tone` 不同色相。`glyph` 一个字，`badge` 2–4 字。

## themes.json

```json
{
  "_说明": "...",
  "themes": [{
    "id": "parents-first",
    "name": "父母的自我修炼",
    "subtitle": "先把自己修好",
    "oneLiner": "≤16 字",
    "summary": "120–200 字，说明这个主题把哪几本书的什么观点连起来，以及各书的入口差异",
    "keywords": ["关系", "联结", "沟通"],
    "color": "#4f46e5",
    "books": [{
      "bookId": "jiating-de-juexing",
      "note": "本书在该主题下的具体贡献，40–90 字，要具体到机制或工具",
      "nodeIds": ["claim:core", "concept:ego"]
    }]
  }]
}
```

`nodeIds` 可以是各书自己的同名 ID（如多本书都有 `claim:core`），因为查找时以 `bookId` 限定。

## 速读页组件清单

平台 CSS 已定义以下类，**只能用这些**。自包含单页不会加载新的 CSS。

| 组件 | HTML 结构 | 用途 |
|---|---|---|
| 双栏对照 | `<div class="two-col"><div class="col" style="--c:#hex"><div class="col-h">标题</div><ul><li>…</li></ul></div>…</div>` | A vs B，两个 col |
| 引用卡 | `<div class="quote"><div class="q-mark">“</div><div class="q-text">…<br>…</div><div class="q-by">— 第N章</div></div>` | 原文引用，必须三段齐全 |
| 大字断言 | `<div class="bigquote"><span>◆</span>句子<br>句子</div>` | 一页只放一句 |
| 提示框 | `<div class="callout warn">…</div>` / `<div class="callout good">…</div>` | warn 讲风险/局限，good 讲方法/结论 |
| 表格 | `<div class="tablewrap"><table><thead><tr><th>…</th></tr></thead><tbody><tr><td>…</td></tr></tbody></table></div>` | 4–9 行；横向自动滚动 |
| 编号列表 | `<ol class="numbered"><li><b>小标题。</b>正文</li></ol>` | 步骤、并列论点 |
| 要点列表 | `<ul class="list"><li>…</li></ul>` | 无序要点 |
| 流程 | `<div class="flow"><div class="flow-item"><b>标题</b><br>说明</div>…</div>` | 3–5 步因果链，箭头自动生成 |
| 卡片组 | `<div class="cards"><div class="mini-card" style="--c:#hex"><div class="mc-h">大标</div><div class="mc-s">小标</div><div class="mc-d">说明</div></div></div>` | 3–4 张并排 |
| 分步练习 | `<div class="steps"><div class="steps-t">标题</div><ol><li><span>1</span><div>…</div></li></ol></div>` | **必须是 ol>li>span**，否则丢样式 |

组件使用纪律：

- 一页只用 2–3 种组件，多了会碎
- `table` 的 `th` 不超过 3 列，手机端才不挤
- 不要在 `html` 里写内联 `<style>` 或新类名；需要强调时用 `<b>`
- `--c` 只用于 `col` 和 `mini-card`，取值同上色系

## 平台的关键布局约束

```css
#app{display:flex;height:100vh;overflow:hidden}
#view{flex:1;min-height:0;display:flex;flex-direction:column;overflow:hidden}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:20px}
```

`#view` 那三行是书架卡片能全部显示的前提。改动布局时不要删 `min-height:0`——flex 子项默认 `min-height:auto`，会让内容把容器撑破并被裁切。
