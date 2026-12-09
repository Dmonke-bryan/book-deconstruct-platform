# -*- coding: utf-8 -*-
"""扫描版 PDF 的 OCR 流水线：可断点续跑。

依赖（本机 pip 走不通时见 references/pitfalls.md 第 4–5 条）:
    pymupdf rapidocr_onnxruntime onnxruntime numpy

用法:
    python ocr_pages.py --pdf book.pdf --out .拆解-某书
    python ocr_pages.py --pdf book.pdf --out dir --workers 4 --dpi 180 --start 1 --end 336

输出 out/ocr_pages.jsonl，每行 {"page": N, "text": "..."}。
重跑时自动跳过已完成的页。
"""
import argparse
import json
import os
import sys

# 必须在 import onnxruntime 之前设置，否则单线程限制无效
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")


def ocr_batch(job):
    """在子进程里处理一批页，只创建一次 engine。"""
    pdf_path, page_numbers, dpi = job
    import numpy as np
    import pymupdf as fitz
    from rapidocr_onnxruntime import RapidOCR

    doc = fitz.open(pdf_path)
    engine = RapidOCR(intra_op_num_threads=1)  # 关键：不让每个进程吃满核心
    results = []
    for pno in page_numbers:
        pix = doc[pno - 1].get_pixmap(dpi=dpi)
        arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        if pix.n == 4:  # RGBA -> RGB
            arr = arr[:, :, :3]
        res, _ = engine(arr)
        text = "\n".join(x[1] for x in res) if res else ""
        results.append((pno, text))
    return results


def load_done(jsonl_path):
    done = set()
    if not os.path.exists(jsonl_path):
        return done
    with open(jsonl_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                done.add(json.loads(line)["page"])
            except (json.JSONDecodeError, KeyError):
                continue
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dpi", type=int, default=180)
    ap.add_argument("--workers", type=int, default=4, help="不要超过 4")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=0, help="0 = 到最后一页")
    ap.add_argument("--batch", type=int, default=4, help="每个任务包含的页数")
    args = ap.parse_args()

    import pymupdf as fitz
    from concurrent.futures import ProcessPoolExecutor, as_completed

    doc = fitz.open(args.pdf)
    total = doc.page_count
    end = args.end or total
    os.makedirs(args.out, exist_ok=True)
    jsonl_path = os.path.join(args.out, "ocr_pages.jsonl")

    done = load_done(jsonl_path)
    todo = [p for p in range(args.start, end + 1) if p not in done]
    print(f"总页 {total}，目标区间 {args.start}-{end}，已完成 {len(done & set(range(args.start, end + 1)))}，待处理 {len(todo)}")
    if not todo:
        print("无需处理。")
        return

    batches = [todo[i:i + args.batch] for i in range(0, len(todo), args.batch)]
    jobs = [(args.pdf, b, args.dpi) for b in batches]

    write_mode = "a" if done else "w"
    finished = 0
    with open(jsonl_path, write_mode, encoding="utf-8") as out, \
            ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(ocr_batch, j) for j in jobs]
        for fut in as_completed(futures):
            for pno, text in fut.result():
                out.write(json.dumps({"page": pno, "text": text}, ensure_ascii=False) + "\n")
                finished += 1
            out.flush()
            print(f"\r已完成 {finished}/{len(todo)}", end="", flush=True)
    print("\nOCR 结束。下一步：用 ocr_pages.jsonl 重建 pages.json（按页号排序）。")


if __name__ == "__main__":
    sys.exit(main())
