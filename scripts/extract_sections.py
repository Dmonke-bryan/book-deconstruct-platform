# -*- coding: utf-8 -*-
"""按 sections.json 切章，产出 pages.json + 每章 md + manifest.json。

sections.json 格式（页码 1-based，含首尾）:
[
  {"title": "第1章 学习新的一课", "start": 12, "end": 27},
  {"title": "第二部分 教养的迷思", "start": 45, "end": 45}
]

用法:
    python extract_sections.py --pdf book.pdf --out ".拆解-某书" --sections sections.json
    python extract_sections.py --pdf book.pdf --out out --sections s.json --noise "公众号：.*"
"""
import argparse
import json
import os
import re
import sys


def open_doc(path):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    return fitz.open(path)


def safe_name(title):
    """只替换空格与半角冒号；保留全角「：」，否则 README 与磁盘会对不上。"""
    return title.replace(" ", "-").replace(":", "") + ".md"


def make_cleaner(noise_patterns):
    noise = [re.compile(p) for p in noise_patterns]

    def clean(text):
        out, blank = [], 0
        for raw in text.split("\n"):
            s = raw.strip()
            if not s:
                blank += 1
                if blank > 1:
                    continue
                out.append("")
                continue
            if any(p.search(s) for p in noise):
                continue
            blank = 0
            out.append(s)
        return "\n".join(out).strip()

    return clean


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sections", required=True)
    ap.add_argument("--noise", action="append", default=[],
                    help="整行匹配即剔除的正则，可多次传入")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    sections = json.load(open(args.sections, encoding="utf-8"))
    doc = open_doc(args.pdf)
    pages = [doc[i].get_text() for i in range(doc.page_count)]

    json.dump({"source": os.path.abspath(args.pdf), "pages": pages},
              open(os.path.join(args.out, "pages.json"), "w", encoding="utf-8"),
              ensure_ascii=False)

    clean = make_cleaner(args.noise)
    manifest, prev_end = [], 0
    for sec in sections:
        s, e = int(sec["start"]), int(sec["end"])
        assert 1 <= s <= e <= len(pages), f"页码越界: {sec}"
        if prev_end and s != prev_end + 1:
            print(f"[warn] 页码不连续: 上一章止于 {prev_end}，本章起于 {s}", file=sys.stderr)
        prev_end = e
        body = clean("\n".join(pages[s - 1:e]))
        fn = safe_name(sec["title"])
        with open(os.path.join(args.out, fn), "w", encoding="utf-8") as f:
            f.write(body + "\n")
        manifest.append({"title": sec["title"], "startPage": s, "endPage": e,
                         "file": fn, "chars": len(body)})

    json.dump(manifest, open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    for m in manifest:
        short = m["chars"] <= 50 and "部分" not in m["title"]
        flag = "!!" if short else "  "
        print(f"{flag}{m['chars']:>7}  {m['startPage']:>4}-{m['endPage']:<4} {m['title']}")
    print(f"\n章节 {len(manifest)} 个，总字符 {sum(m['chars'] for m in manifest):,}")
    print("检查：无 '!!' 行；总字符与 probe 结果误差 <2%；页码首尾相接。")


if __name__ == "__main__":
    sys.exit(main())
