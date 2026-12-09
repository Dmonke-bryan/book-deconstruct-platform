# -*- coding: utf-8 -*-
"""【模板】为《书名》生成知识图谱数据（平台规格）。

复制到 .拆解-<书名>/build_graph.py，然后填四块：LAYERS / N / E / TOUR。
填完先 python build_graph.py，看到 nodes / edges 数字且 unused nodes 为空再继续。

节点字段: (id, type, name, summary, tags, complexity, layer, size)
   id      前缀必须与 type 一致，不含空格
   summary 60–120 字：是什么 + 为什么重要 + 一个具体细节
   size    10–30，层内相对大小，枢纽节点 26–30

边字段: (source, target, type, description, weight)
   type   contains | supports | contradicts | leads_to | causes
          | builds_on | exemplifies | cites | related
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
DEST = r"D:/路径/速读平台/books/<book-id>"
os.makedirs(DEST, exist_ok=True)

# ---------- 1. 分层：按论证层次切，不按章节切；层名要能连成一句话 ----------
LAYERS = [
    {"id": "L1", "name": "立论：这本书要拆什么", "color": "#4f46e5"},
    {"id": "L2", "name": "靶子：我们要解释的现象", "color": "#0891b2"},
    {"id": "L3", "name": "机制：为什么会这样", "color": "#db2777"},
    {"id": "L4", "name": "证据：凭什么这么说", "color": "#ea580c"},
    {"id": "L5", "name": "方法：那该怎么办", "color": "#16a34a"},
    {"id": "L6", "name": "边界：什么时候不适用", "color": "#64748b"},
]
LAYER_NAME = {l["id"]: l["name"] for l in LAYERS}

# ---------- 2. 节点 ----------
N = [
    ("article:book", "article", "《书名》",
     "作者 + 版本 + 页数/章数。一句话核心主张：本书要拆的是什么，用什么方式拆。",
     ["全书"], "complex", "L1", 30),
    ("claim:core", "claim", "全书最锋利的那一刀",
     "把图心写成可被反驳的判断句。它必须能被另一本书明确反对，否则只是口号。",
     ["核心论点"], "complex", "L1", 29),
    ("concept:key", "concept", "核心概念",
     "是什么 + 为什么重要 + 一个具体细节（数字/案例/反例）。60–120 字。",
     ["核心概念"], "complex", "L1", 26),
    ("article:ch1", "article", "第1章 …",
     "本章负责建立什么，读它能看到什么别人没说的东西。",
     ["开篇"], "simple", "L2", 19),
    ("case:example", "case", "关键案例",
     "案例的具体情境 + 它证明了什么。保留细节，不要概述。",
     ["案例"], "simple", "L2", 18),
    # …… 目标 38–90 个，边数约为节点的 1.5–2 倍
]

# ---------- 3. 边 ----------
E = [
    ("article:book", "claim:core", "supports", "全书主论点", 0.95),
    ("claim:core", "concept:key", "builds_on", "图心的支点", 0.95),
    ("article:ch1", "case:example", "cites", "开篇案例", 0.9),
    ("case:example", "concept:key", "exemplifies", "案例指向概念", 0.9),
    # …… 每个节点至少 1 入边 1 出边（除 book 与终点）
]

# ---------- 4. 导览：讲转折，不念目录 ----------
TOUR = [
    {"order": 1, "title": "先抓图心", "description": "这一段要读者看见什么，用「你」称呼他。60–100 字。",
     "nodeIds": ["article:book", "claim:core", "concept:key"]},
    {"order": 2, "title": "靶子是什么", "description": "……",
     "nodeIds": ["article:ch1", "case:example"]},
    # …… 8–10 段，每段 4–8 个节点
]

# ---------- 以下不要改 ----------
nodes = [dict(id=i, type=t, name=n, summary=s, tags=g, complexity=c,
              knowledgeMeta={"category": LAYER_NAME[l], "wikilinks": [], "backlinks": []},
              layer=l, size=z) for (i, t, n, s, g, c, l, z) in N]
edges = [dict(source=a, target=b, type=t, direction="forward", description=d, weight=w)
         for (a, b, t, d, w) in E]

ids = {n["id"] for n in nodes}
assert len(ids) == len(nodes), "duplicate node ids"
issues = []
for e in edges:
    if e["source"] not in ids or e["target"] not in ids:
        issues.append(f"dangling edge {e['source']}->{e['target']}")
for s in TOUR:
    for x in s["nodeIds"]:
        if x not in ids:
            issues.append(f"dangling tour {x}")
assert not issues, issues[:8]

G = {"nodes": nodes, "edges": edges, "layers": LAYERS, "tour": TOUR}
out = os.path.join(DEST, "graph.json")
json.dump(G, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"graph saved: {out}")
print(f"nodes={len(nodes)} edges={len(edges)} layers={len(LAYERS)} tour={len(TOUR)}")
print("unused nodes:", sorted(ids - {e["source"] for e in edges} - {e["target"] for e in edges}))
