# -*- coding: utf-8 -*-
"""【模板】为《书名》生成 14–18 页速读（平台规格）。

复制到 .拆解-<书名>/build_slides.py，替换示例页。
只用 references/platform-schema.md 里列的组件，不要新写 CSS 类。

每页自检一句：读者看完这页，会改变哪一个具体动作？答不出就删。
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
DEST = r"D:/路径/速读平台/books/<book-id>"
os.makedirs(DEST, exist_ok=True)

P = []

# ---------- 1. hero：一句话主张 + 4 个数字 ----------
P.append(dict(
    kicker="开场 · 全书一句话",
    title="把图心写成一页能记住的话",
    lead="80–160 字。讲清这本书反对什么、主张什么、为什么这个区分重要。不要写「本书分为四部分」。",
    hero=True,
    stats=[["308", "页原书"], ["22", "章 / 四部分"], ["9", "全书最硬的一个计数"], ["15′", "读懂全书"]],
    focus=["claim:core", "article:book", "concept:key"],
    note="页脚私房话：作者不会在书里明说、但读者应该知道的那句。",
    html=""
))

# ---------- 2. 核心区分：双栏对照 ----------
P.append(dict(
    kicker="第1章 · 核心区分",
    title="A 与 B，看起来像一件事，其实不是",
    lead="把全书最关键的一对概念摆出来。读者记住这一页，后面所有方法才有落点。",
    focus=["concept:key", "claim:core"],
    html='<div class="two-col">'
         '<div class="col" style="--c:#dc2626"><div class="col-h">A（要拆掉的）</div><ul>'
         '<li>它的第一个特征</li><li>它为什么会自我强化</li><li>它让人误以为在负责</li></ul></div>'
         '<div class="col" style="--c:#4f46e5"><div class="col-h">B（要回到的）</div><ul>'
         '<li>它的第一个特征</li><li>它为什么难做到</li><li>它让关系发生什么变化</li></ul></div></div>'
         '<div class="quote"><div class="q-mark">“</div><div class="q-text">原文引用一句，<br>第二行补足语气。</div><div class="q-by">— 第1章</div></div>',
    note="一句话点破这组区分的日常含义。",
    hero=False, stats=[]
))

# ---------- 3. 案例：流程拆解 ----------
P.append(dict(
    kicker="第1章 · 开场案例",
    title="一个具体场景，拆成四步",
    lead="案例要保留名字、年龄、具体说了什么。概述过的案例没有说服力。",
    focus=["case:example", "claim:core"],
    html='<div class="flow">'
         '<div class="flow-item"><b>第一步</b><br>发生了什么</div>'
         '<div class="flow-item"><b>第二步</b><br>当事人怎么反应</div>'
         '<div class="flow-item"><b>第三步</b><br>反应背后的动机</div>'
         '<div class="flow-item"><b>第四步</b><br>事后承认了什么</div>'
         '</div>'
         '<div class="bigquote"><span>◆</span>一页只放一句大字断言，<br>最好是原文里最锋利的那句。</div>'
         '<div class="callout good">这段给读者的行动提示：不是「要更有耐心」，而是「下次先做哪一步」。</div>',
    note="案例里最容易被忽略的那个细节，往往才是关键。",
    hero=False, stats=[]
))

# ---------- 4. 机制：表格 ----------
P.append(dict(
    kicker="第3章 · 机制",
    title="四条机制，一行一条",
    lead="机制层用表格最省地方：一行一个原因，每行都能独立成立。",
    focus=["claim:core", "concept:key"],
    html='<div class="tablewrap"><table><thead><tr><th>机制</th><th>在现场的样子</th><th>后果</th></tr></thead><tbody>'
         '<tr><td>一 · …</td><td>…</td><td>…</td></tr>'
         '<tr><td>二 · …</td><td>…</td><td>…</td></tr>'
         '<tr><td>三 · …</td><td>…</td><td>…</td></tr>'
         '<tr><td>四 · …</td><td>…</td><td>…</td></tr>'
         '</tbody></table></div>'
         '<div class="callout warn">四条不是并列清单，而是一条递进链——点明它们之间的关系。</div>',
    note="表格后的那句判断，比表格本身更重要。",
    hero=False, stats=[]
))

# ---------- 5. 方法：卡片组 ----------
P.append(dict(
    kicker="第5章 · 方法",
    title="三条可以今天就改的",
    lead="方法页要给动作，不要给态度。「多理解孩子」不是动作，「先说出他的感受」是。",
    focus=["concept:key"],
    html='<div class="cards">'
         '<div class="mini-card" style="--c:#0891b2"><div class="mc-h">第一</div><div class="mc-s">小标</div><div class="mc-d">具体到一句话或一个动作。</div></div>'
         '<div class="mini-card" style="--c:#7c3aed"><div class="mc-h">第二</div><div class="mc-s">小标</div><div class="mc-d">具体到一句话或一个动作。</div></div>'
         '<div class="mini-card" style="--c:#16a34a"><div class="mc-h">第三</div><div class="mc-s">小标</div><div class="mc-d">具体到一句话或一个动作。</div></div>'
         '</div>'
         '<div class="callout good">把三条串成一个顺序：先做什么，再做什么，最后做什么。</div>',
    note="提醒这条方法的适用边界。",
    hero=False, stats=[]
))

# ---------- 6. 收束：可带走动作 + 局限 ----------
P.append(dict(
    kicker="收束 · 带走这一页",
    title="方向对了，就不必因为昨天又做错而自责",
    lead="收束页不讲新内容，只做两件事：把全书压缩成 4 个动作，再诚实地说这本书不给什么。",
    focus=["claim:core"],
    html='<div class="cards">'
         '<div class="mini-card" style="--c:#4f46e5"><div class="mc-h">先认出</div><div class="mc-s">…</div><div class="mc-d">…</div></div>'
         '<div class="mini-card" style="--c:#db2777"><div class="mc-h">再分离</div><div class="mc-s">…</div><div class="mc-d">…</div></div>'
         '<div class="mini-card" style="--c:#0d9488"><div class="mc-h">然后稳住</div><div class="mc-s">…</div><div class="mc-d">…</div></div>'
         '<div class="mini-card" style="--c:#16a34a"><div class="mc-h">最后守住</div><div class="mc-s">…</div><div class="mc-d">…</div></div>'
         '</div>'
         '<div class="callout warn">局限提醒：这本书缺什么、对谁不适用、哪个框架有争议，以及平台上哪本书能补它。</div>',
    note="最后一句留给读者：不必完美，改方向就好。",
    hero=False, stats=[]
))

# ---------- 不要改 ----------
json.dump(P, open(os.path.join(DEST, "slides.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("slides saved:", os.path.join(DEST, "slides.json"))
print("pages:", len(P))
