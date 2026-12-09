# -*- coding: utf-8 -*-
"""平台校验：数据完整性 + 页面内嵌一致性 + JS 语法（可选 DOM 模拟渲染）。

用法:
    python validate.py --platform "D:/lib/速读平台"
    python validate.py --platform ... --render
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check_books(platform, errors):
    reg = load_json(os.path.join(platform, "registry.json"))
    books = reg["books"]
    ids = [b["id"] for b in books]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        errors.append(f"registry 存在重复 id: {sorted(dup)}")

    graphs, slides = {}, {}
    for b in books:
        d = os.path.join(platform, "books", b["id"])
        if not os.path.isdir(d):
            errors.append(f"{b['id']}: 目录不存在 {d}")
            continue
        for fn, bucket in (("graph.json", graphs), ("slides.json", slides)):
            fp = os.path.join(d, fn)
            if not os.path.exists(fp):
                errors.append(f"{b['id']}: 缺少 {fn}")
                continue
            try:
                bucket[b["id"]] = load_json(fp)
            except json.JSONDecodeError as e:
                errors.append(f"{b['id']}/{fn}: JSON 解析失败 {e}")

        for k in ("title", "author", "cover", "summary", "tags", "stats"):
            if k not in b:
                errors.append(f"{b['id']}: registry 缺少字段 {k}")
    return reg, graphs, slides


def check_graphs(graphs, errors, warnings):
    stats = []
    for bid, g in graphs.items():
        nodes = g.get("nodes", [])
        edges = g.get("edges", [])
        layers = {l["id"] for l in g.get("layers", [])}
        ids = [n["id"] for n in nodes]
        if len(set(ids)) != len(ids):
            errors.append(f"{bid}: 节点 id 重复")
        idset = set(ids)
        for n in nodes:
            if " " in n["id"]:
                errors.append(f"{bid}: 节点 id 含空格 {n['id']!r}")
            if n.get("layer") and n["layer"] not in layers:
                errors.append(f"{bid}: {n['id']} 的 layer {n['layer']} 未定义")
            if len(n.get("summary", "")) < 20:
                warnings.append(f"{bid}: {n['id']} summary 偏短（<20 字，建议补细节）")
        for e in edges:
            for side in ("source", "target"):
                if e[side] not in idset:
                    errors.append(f"{bid}: 悬空边 {e['source']} -> {e['target']} ({side})")
        for t in g.get("tour", []):
            for nid in t.get("nodeIds", []):
                if nid not in idset:
                    errors.append(f"{bid}: 导览「{t.get('title')}」引用不存在节点 {nid}")
        used = {e["source"] for e in edges} | {e["target"] for e in edges}
        orphans = sorted(idset - used)
        if orphans:
            errors.append(f"{bid}: 孤立节点 {orphans[:6]}")
        stats.append((bid, len(nodes), len(edges), len(layers), len(g.get("tour", []))))
    return stats


def check_slides(slides, graphs, errors):
    for bid, ps in slides.items():
        idset = {n["id"] for n in graphs.get(bid, {}).get("nodes", [])}
        if not ps:
            errors.append(f"{bid}: slides 为空")
            continue
        if not ps[0].get("hero"):
            errors.append(f"{bid}: 第 1 页不是 hero")
        if sum(1 for p in ps if p.get("hero")) > 1:
            errors.append(f"{bid}: hero 页多于 1 个")
        for i, p in enumerate(ps):
            for f in p.get("focus", []):
                if f not in idset:
                    errors.append(f"{bid}: 第 {i + 1} 页 focus 引用不存在节点 {f}")
            for k in ("kicker", "title", "lead", "note"):
                if not p.get(k):
                    errors.append(f"{bid}: 第 {i + 1} 页缺少 {k}")
    return {bid: len(ps) for bid, ps in slides.items()}


def check_themes(platform, graphs, errors):
    data = load_json(os.path.join(platform, "themes.json"))
    themes = data["themes"]
    tids = [t["id"] for t in themes]
    if len(set(tids)) != len(tids):
        errors.append("themes 存在重复 id")
    links = 0
    for t in themes:
        for x in t.get("books", []):
            links += 1
            bid = x["bookId"]
            if bid not in graphs:
                errors.append(f"主题 {t['id']}: 引用不存在的书 {bid}")
                continue
            idset = {n["id"] for n in graphs[bid]["nodes"]}
            for nid in x.get("nodeIds", []):
                if nid not in idset:
                    errors.append(f"主题 {t['id']} / {bid}: 节点不存在 {nid}")
            if len(x.get("note", "")) < 15:
                errors.append(f"主题 {t['id']} / {bid}: note 过短")
    return themes, links


def check_index(platform, reg, themes, errors):
    idx = os.path.join(platform, "index.html")
    if not os.path.exists(idx):
        errors.append("index.html 不存在（先跑 build_platform.py）")
        return None
    html = open(idx, encoding="utf-8").read()

    m = re.search(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        errors.append("index.html 中找不到内嵌 JSON")
        return html
    lib = json.loads(m.group(1))
    if len(lib["books"]) != len(reg["books"]):
        errors.append(f"内嵌 books {len(lib['books'])} != registry {len(reg['books'])}")
    if len(lib.get("themes", [])) != len(themes):
        errors.append(f"内嵌 themes {len(lib.get('themes', []))} != themes.json {len(themes)}")
    idx_ids = {b["id"] for b in lib["books"]}
    src_ids = {b["id"] for b in reg["books"]}
    if idx_ids != src_ids:
        errors.append(f"内嵌书单与 registry 不一致，差异 {sorted(idx_ids ^ src_ids)}")
    if "min-height:0" not in html.replace(" ", ""):
        errors.append("index.html 缺少 #view 的 flex 修复（min-height:0），卡片可能被裁切")
    return html


def check_js(html, errors):
    if not html:
        return None
    blocks = re.findall(r"<script([^>]*)>(.*?)</script>", html, re.S)
    js = [body for attrs, body in blocks
          if "application/json" not in attrs and "src=" not in attrs]
    if not js:
        errors.append("index.html 中没有可执行 JS 块")
        return None
    code = "\n;\n".join(js)
    tmp = os.path.join(tempfile.gettempdir(), "_validate_platform.js")
    open(tmp, "w", encoding="utf-8").write(code)
    try:
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
    except FileNotFoundError:
        print("[skip] 未安装 node，跳过语法检查")
        return None
    if r.returncode != 0:
        errors.append("页面 JS 语法错误:\n" + (r.stderr or "")[:800])
    return tmp


def check_render(platform, errors):
    stub = os.path.join(os.path.dirname(os.path.abspath(__file__)), "render_check.js")
    try:
        r = subprocess.run(["node", stub, platform], capture_output=True, text=True)
    except FileNotFoundError:
        print("[skip] 未安装 node，跳过渲染检查")
        return
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode != 0:
        errors.append("渲染检查未通过:\n" + ((r.stdout or r.stderr) or "")[-600:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", required=True)
    ap.add_argument("--render", action="store_true", help="额外跑 DOM 模拟渲染")
    args = ap.parse_args()

    errors = []
    warnings = []
    reg, graphs, slides = check_books(args.platform, errors)
    gstats = check_graphs(graphs, errors, warnings)
    sstats = check_slides(slides, graphs, errors)
    themes, links = check_themes(args.platform, graphs, errors)
    html = check_index(args.platform, reg, themes, errors)
    check_js(html, errors)

    print(f"书籍 {len(reg['books'])} 本 | 主题 {len(themes)} 个 | 主题连线 {links} 条")
    for bid, n, e, l, t in gstats:
        print(f"  · {bid:<26} {n:>3} 节点 {e:>4} 边 {l} 层 {t} 段 | {sstats.get(bid, 0):>2} 页速读")

    if args.render:
        check_render(args.platform, errors)

    if warnings:
        print(f"\n! {len(warnings)} 条提醒（不阻断）：")
        for w in warnings[:10]:
            print("  -", w)
        if len(warnings) > 10:
            print(f"  … 其余 {len(warnings) - 10} 条同类")

    if errors:
        print(f"\n✗ 发现 {len(errors)} 个问题：")
        for e in errors:
            print("  -", e)
        return 1
    print("\n✓ 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
