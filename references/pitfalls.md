# 坑与修法

按“症状 → 原因 → 修法”记。这些都是实际跑 12 本书时踩过的。

## 一、源文件

### 1. 提取出来几乎没字
**症状**：`probe_pdf.py` 显示平均 4–20 字/页，正文全是空。
**原因**：扫描版（图片版）PDF，没有文本层；有的只有页眉水印有字。
**修法**：走 OCR 分支。先用 `fitz` 渲染 180dpi 位图，再 RapidOCR。不要试图用 `pdftotext` 之类的救场。

### 2. 有字但语序乱、有乱码层
**症状**：能读，但句子前后颠倒，混着 `口` `■` 之类符号。
**原因**：旧 OCR 残渣被当作文本层嵌入。
**修法**：抽 5 页人工看，判断不可用就重新 OCR（`--force`）。引用时只取能读通的完整句，宁可不引。

### 3. 页眉/水印/公众号混进正文
**症状**：每章末尾出现「公众号：点点妈育儿」「关注微信公众号 xxx」。
**修法**：在 `clean()` 里用整行正则剔除，**只匹配整行**，不要做子串替换（会误删正文里的“公众号”一词）。

## 二、OCR 环境（Windows）

### 4. `pip install` 报 `from versions: none`
**原因**：本机代理/索引异常，pip 拿不到包列表。
**修法**：绕开 pip 的索引，用 `urllib` 从清华镜像直接下载 wheel 到 `C:\tmp\wheels`，再离线安装：

```bash
python -m pip install --no-index --find-links C:/tmp/wheels --no-deps <pkg>
```

### 5. rapidocr 装不上（Python 3.13）
**原因**：`rapidocr_onnxruntime` 的 `Requires-Python` 写的是 `<3.13`。
**修法**：加两个参数跳过检查：`--ignore-requires-python --no-deps`，依赖单独装（onnxruntime、opencv-python-headless、numpy、pyclipper、shapely、six）。

### 6. OCR 慢到不可用（45 分钟没过半本）
**原因**：onnxruntime 默认每个进程吃满所有核心，4–6 个进程互相抢线程，实际吞吐反而降 6 倍。
**修法**：

```python
os.environ["OMP_NUM_THREADS"] = "1"
engine = RapidOCR(intra_op_num_threads=1)
```

再配合 `ProcessPoolExecutor(max_workers=4)`，180dpi，实测 0.65 页/秒（336 页约 8 分钟）。**不要开 6 进程以上。**

### 7. OCR 跑到一半中断
**修法**：逐页 `append` 到 `ocr_pages.jsonl`，启动时先读已有行号，跳过已完成页。任何长任务都要这样设计，否则一次崩溃全白跑。

## 三、切章与文件

### 8. 文件名与 README 对不上
**症状**：磁盘是 `第10章-迷思之七家长需要控制一切.md`，README 写的是 `第10章-迷思之七：家长需要控制一切.md`。
**原因**：`fname()` 把全角冒号一起删了。
**修法**：只替换空格（→ `-`）和半角冒号（→ 删），**保留全角 `：`**。Windows 允许全角冒号作文件名。

### 9. 分部页标题错位
**症状**：`第一部 分新的觉醒`、`第二部 分教养的迷思`。
**原因**：原书排版把“分”字拆到下一行，提取时按行拼接。
**修法**：匹配用 `第[一二三四五]部\s*分`，输出时统一改成 `第X部分 …`。

### 10. 章与章之间串页
**症状**：第 3 章末尾出现了第 4 章的开头。
**原因**：`SECTIONS` 的 `endPage` 用了“下一章起始页”（不含），或分部页没建条目。
**修法**：`endPage` 用“下一章起始页 − 1”，且分部页单独占一条。

## 四、图谱

### 11. 悬空边 / 悬空导览
**症状**：`dangling edge claim:x->concept:y`。
**原因**：节点 ID 写错（含空格、前缀不一致、拼写差异）。
**修法**：跑脚本的断言。两个高频具体错误：
- `case: Josh`（含空格）→ 永远匹配不上 `case:josh`
- `concept:attention-choice` 应为 `claim:attention-choice`（前缀与 type 不一致）

### 12. 图里出现孤岛
**症状**：`unused nodes` 非空。
**修法**：给孤岛补一条入边。通常是某个 `article:` 章节节点忘了连向本章概念。

### 13. 边连成菊花图
**症状**：所有边都指向 `claim:core`，其他节点互相没有关系。
**修法**：补层内的 `contains` 与层间的 `builds_on`，让图有“论证形状”而不是放射状。

## 五、速读页

### 14. 用了类名却没样式
**症状**：`<div class="steps"><div class="item">…</div></div>` 渲染成 11px 灰色小字，没有编号圆点。
**原因**：`.item` 是侧栏节点项样式；`.steps` 期望的结构是 `ol > li > span`。
**修法**：用组件前先在 `index.html` 的 `<style>` 里确认它的选择器结构，不要凭类名猜。正确写法：

```html
<div class="steps"><div class="steps-t">标题</div><ol>
<li><span>1</span><div>内容</div></li>
</ol></div>
```

### 15. 新写的 CSS 类不生效
**原因**：`index.html` 是自包含单文件，样式在构建时已内联；slides 里写的 `<style>` 或新类名不会进入页面。
**修法**：只用 `references/platform-schema.md` 里列的组件。确实需要新组件时，改 `build_platform.py` 的 CSS 常量并重建（会影响全部书，慎用）。

### 16. `dict()` 里混进位置参数
**症状**：`SyntaxError: positional argument follows keyword argument`。
**原因**：写 slides 时残留 `note[""] if False else ""` 这类片段。
**修法**：写完先 `python -m py_compile build_slides.py`，再运行。

## 六、注册与构建

### 17. 重复注册
**症状**：书架上同一本书出现两次。
**修法**：注册脚本先按 `id` 过滤一遍再追加（`books = [b for b in books if b["id"] != BID]`），可重复执行。

### 18. 新书没排在第一位
**原因**：平台渲染时 `[...LIB.books].reverse()`，最后一条才是最新。
**修法**：追加到数组末尾即可，不要 unshift。`NEW` 角标取 `LIB.books[length-1]`，也依赖这个顺序。

### 19. 卡片数对但显示不全
**症状**：数据里有 12 本，页面只看到 3 张卡。
**原因**：布局。`#view` 没有设为 flex 容器，`.grid` 高度溢出后被父级 `overflow:hidden` 裁掉。
**修法**：确认这三行还在：

```css
#view{flex:1;min-height:0;display:flex;flex-direction:column;overflow:hidden}
```

`min-height:0` 是关键——flex 子项默认 `min-height:auto`，不会收缩。

### 20. 搜索时所有书都命中
**症状**：搜“恐惧”返回 12 张卡。
**原因**：不是 bug。搜索会聚合节点命中与主题命中，而“恐惧”几乎每本书都有节点或主题覆盖。
**修法**：不用改。判断搜索是否正常，看“搜一个只属于某本书的独特词是否只返回那本”。

## 七、校验手段

### 21. `node --check` 报 JSON 语法错误
**症状**：把 `<script>` 全抽出来，`node --check` 报 `Unexpected token`。
**原因**：页面里有 `<script type="application/json">` 的数据块，被当成 JS 抽走了。
**修法**：抽取时排除 `application/json` 与带 `src=` 的块。

### 22. 模拟渲染栈溢出
**症状**：`RangeError: Maximum call stack size exceeded at tick`。
**原因**：图谱动画用 `requestAnimationFrame` 自递归，stub 里同步执行就爆栈。
**修法**：stub 里限制次数：`let n=0; global.requestAnimationFrame=f=>{if(n++<8) return f(0); return 0}`。

### 23. 模拟渲染报 `history is not defined`
**修法**：stub 补 `global.history={replaceState(){},pushState(){},back(){}}`。同类需要补的还有 `location`、`window`、`document.createElementNS`。

### 24. 在 Python 三引号里拼 JS 正则
**症状**：`Invalid regular expression flags`。
**原因**：`\/` 被 Python 二次转义成 `\\\/`。
**修法**：不要在 Python 里手写 JS 正则去解析页面；用 `re.search` 取出 JSON，再用 `json.dumps` 注入。同理，能写成 `.py` 脚本的就别用 `node -e` 拼字符串。

## 八、环境与工具

### 25. `TaskStop` 工具不存在
**症状**：`Tool Not Found: TaskStop`。
**修法**：用 `ToolSearch` 查到后 `DeferExecuteTool(toolName="TaskStop")`。

### 26. 沙箱内 pip / 网络请求被拦
**修法**：先如实告知用户被拦，再走离线 wheel 或让用户在本地执行。不要反复重试同一命令，也不要换个命令绕同一个策略。

## 九、交付前的最后一分钟

跑这五条，全绿再回复用户：

```bash
python -m py_compile .拆解-*/build_graph.py .拆解-*/build_slides.py
python "$PLATFORM/build_platform.py"
python scripts/validate.py --platform "$PLATFORM"
```

外加两条人工确认：

- 书架卡片数 == 书数，新书在第一张且带 NEW
- 打入一个新书独有的词（如“自我”“迷思”），搜索结果只命中该书
