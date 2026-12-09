# -*- coding: utf-8 -*-
"""探测 PDF：页数、文本层字符密度、疑似水印行，并给出处理建议。

用法:
    python probe_pdf.py "D:/path/to/book.pdf"
    python probe_pdf.py book.pdf --sample 5
"""
import argparse
import sys
from collections import Counter


def open_doc(path):
    try:
        import pymupdf as fitz  # 新版模块名
    except ImportError:
        import fitz
    return fitz.open(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--sample", type=int, default=3, help="打印前 N 页样本")
    ap.add_argument("--watermark-min-ratio", type=float, default=0.3,
                    help="同一短行出现页数占比超过该值，判为水印")
    args = ap.parse_args()

    doc = open_doc(args.pdf)
    n = doc.page_count
    texts = [doc[i].get_text() for i in range(n)]
    total = sum(len(t.strip()) for t in texts)
    avg = total / max(n, 1)

    print(f"文件      : {args.pdf}")
    print(f"页数      : {n}")
    print(f"总字符    : {total:,}")
    print(f"平均      : {avg:.0f} 字/页")
    print()

    # 短行频次 -> 水印候选
    cnt = Counter()
    for t in texts:
        seen = set()
        for line in t.split("\n"):
            s = line.strip()
            if 0 < len(s) <= 24 and s not in seen:
                seen.add(s)
                cnt[s] += 1
    marks = [(s, c) for s, c in cnt.most_common(30)
             if c >= max(3, int(n * args.watermark_min_ratio))]
    if marks:
        print("疑似水印 / 页眉（整行剔除）:")
        for s, c in marks[:8]:
            print(f"  {c:>4} 页  {s!r}")
        print()

    if avg >= 300:
        verdict = "文本层良好，直接切章"
    elif avg >= 150:
        verdict = "文本层偏薄，抽 5 页确认有无乱码层；宁可重 OCR"
    else:
        verdict = "扫描版，必须先 OCR（scripts/ocr_pages.py）"
    print(f"结论      : {verdict}")

    for i in range(min(args.sample, n)):
        body = texts[i].strip()
        print(f"\n--- 第 {i + 1} 页（{len(body)} 字）---")
        print(body[:300] if body else "(空)")


if __name__ == "__main__":
    sys.exit(main())
