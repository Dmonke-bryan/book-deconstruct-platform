# -*- coding: utf-8 -*-
"""扫描书的结构：两种模式。

模式 A（拆解目录，推荐，用于看每章内部小节）:
    python scan_headings.py "D:/lib/.拆解-某书"
        -> 按 manifest.json 逐章列出 2-16 字、不以标点结尾的短行

模式 B（PDF，用于定位章节起始页）:
    python scan_headings.py "D:/lib/某书.pdf"
        -> 扫每页前 3 行，输出「匹配章节标题」的页码
"""
import argparse
import json
import os
import re
import sys

# 章节标题：第N章 / 第X部分 / 前言 / 序 / 尾声 / 附录 / 后记 / 致谢
HEAD = re.compile(
    r"^(第\s*[0-9一二三四五六七八九十百]+\s*章|第\s*[一二三四五六七八九十]+\s*部\s*分|"
    r"前言|序言|序$|引言|尾声|结语|附录|后记|致谢|参考文献)"
)
END_PUNCT = re.compile(r"[。，；：！？、”』】）」]$")


def from_dir(path, min_len, max_len):
    manifest = json.load(open(os.path.join(path, "manifest.json"), encoding="utf-8"))
    for item in manifest:
        title = item["title"]
        if not re.search(r"(章|部分|前言|序|尾声|附录|后记|致谢)", title):
            continue
        fp = os.path.join(path, item["file"])
        if not os.path.exists(fp):
            print(f"### {title}  [文件缺失: {item['file']}]")
            continue
        lines = open(fp, encoding="utf-8").read().split("\n")[1:]
        heads = []
        for line in lines:
            s = line.strip()
            if min_len <= len(s) <= max_len and not END_PUNCT.search(s) \
                    and "公众号" not in s and not s.startswith("●"):
                heads.append(s)
        print(f"### {title}")
        print(" / ".join(heads[:24]) if heads else "(无明显小标题)")


def from_pdf(path, max_len):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(path)
    print(f"# {os.path.basename(path)}  共 {doc.page_count} 页")
    for i in range(doc.page_count):
        lines = [l.strip() for l in doc[i].get_text().split("\n") if l.strip()]
        for line in lines[:3]:
            if HEAD.match(line) and len(line) <= 40:
                print(f"{i + 1:>4} | {line}")
                break
    print("\n提示：把上面的起始页填进 sections.json，end = 下一章起始页 - 1。")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="拆解目录（含 manifest.json）或 PDF 路径")
    ap.add_argument("--min-len", type=int, default=2)
    ap.add_argument("--max-len", type=int, default=16)
    args = ap.parse_args()

    if os.path.isdir(args.target):
        from_dir(args.target, args.min_len, args.max_len)
    else:
        from_pdf(args.target, args.max_len)


if __name__ == "__main__":
    sys.exit(main())
