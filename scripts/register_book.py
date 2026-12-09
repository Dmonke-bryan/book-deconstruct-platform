# -*- coding: utf-8 -*-
"""把一本书注册进平台，并挂到已有跨书主题下。可重复执行（同 id 会先剔除）。

meta.json 格式:
{
  "book": { ...registry 条目，见 references/platform-schema.md... },
  "themes": {
    "parents-first": {"note": "本书的具体贡献", "nodeIds": ["claim:core", "concept:ego"]},
    "emotion-repair": {"note": "...", "nodeIds": ["..."]}
  }
}

用法:
    python register_book.py --platform "D:/lib/速读平台" --meta meta.json
    python register_book.py --platform ... --meta meta.json --dry-run
"""
import argparse
import json
import os
import sys

REQUIRED = ["id", "title", "author", "cover", "summary", "oneLiner",
            "tags", "stats", "source", "detailDir", "addedAt"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    meta = json.load(open(args.meta, encoding="utf-8"))
    book = meta["book"]
    bid = book["id"]

    missing = [k for k in REQUIRED if k not in book]
    if missing:
        sys.exit(f"meta.book 缺少字段: {missing}")

    book_dir = os.path.join(args.platform, "books", bid)
    for fn in ("graph.json", "slides.json"):
        if not os.path.exists(os.path.join(book_dir, fn)):
            sys.exit(f"缺少 {book_dir}/{fn}：先跑 build_graph.py / build_slides.py")

    reg_path = os.path.join(args.platform, "registry.json")
    reg = json.load(open(reg_path, encoding="utf-8"))
    reg["books"] = [b for b in reg["books"] if b["id"] != bid]
    reg["books"].append(book)

    themes_path = os.path.join(args.platform, "themes.json")
    themes = json.load(open(themes_path, encoding="utf-8"))
    theme_ids = {t["id"] for t in themes["themes"]}

    added = []
    for tid, payload in (meta.get("themes") or {}).items():
        if tid not in theme_ids:
            print(f"[warn] 主题不存在，跳过: {tid}", file=sys.stderr)
            continue
        for t in themes["themes"]:
            if t["id"] != tid:
                continue
            t["books"] = [x for x in t["books"] if x["bookId"] != bid]
            t["books"].append({"bookId": bid, "note": payload["note"],
                               "nodeIds": payload["nodeIds"]})
            added.append(tid)

    links = sum(len(t["books"]) for t in themes["themes"])
    print(f"书目: {len(reg['books'])} 本（新书位于末尾，渲染时排第一）")
    print(f"主题: {len(themes['themes'])} 个，连线 {links} 条；本书挂载 {len(added)} 个")
    for tid in added:
        print(f"  + {tid}")

    if args.dry_run:
        print("\n--dry-run：未写入。")
        return

    json.dump(reg, open(reg_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(themes, open(themes_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n已写入 registry.json 与 themes.json。下一步：运行 build_platform.py 后校验。")


if __name__ == "__main__":
    sys.exit(main())
