#!/usr/bin/env python3
"""Render grayscale page images and an index.html for human proofreading.

Requires Poppler's pdfinfo and pdftoppm; the PDF is not modified.
Examples:
  python3 scripts/print_proof.py book/build/main.pdf --pages 1-6,last
  python3 scripts/print_proof.py book/build/main.pdf --all --scale 900
"""
from __future__ import annotations

import argparse
import html
import re
import subprocess
from pathlib import Path


def count_pages(pdf: Path) -> int:
    info = subprocess.run(["pdfinfo", str(pdf)], check=True, text=True, capture_output=True).stdout
    return int(re.search(r"(?m)^Pages:\s*(\d+)", info)[1])


def parse_pages(text: str, count: int) -> list[int]:
    pages: set[int] = set()
    for part in text.replace(" ", "").lower().split(","):
        first, _, last = part.partition("-")
        first, last = (count if v == "last" else int(v) for v in (first, last or first))
        pages.update(range(first, last + 1))
    if not pages or min(pages) < 1 or max(pages) > count:
        raise ValueError(f"Pages must be between 1 and {count}")
    return sorted(pages)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--out-dir", type=Path, default=Path("book/build/print-proof"))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--pages", default="1-3,last", help="e.g. 1-6,79,last")
    group.add_argument("--all", action="store_true", help="render every page")
    parser.add_argument("--scale", type=int, default=1100, help="longest image edge in pixels")
    args = parser.parse_args()
    try:
        total = count_pages(args.pdf)
        pages = list(range(1, total + 1)) if args.all else parse_pages(args.pages, total)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for page in pages:
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-singlefile", "-gray",
                        "-scale-to", str(args.scale), "-png", str(args.pdf),
                        str(args.out_dir / f"page-{page:03d}")], check=True)
    gallery = "\n".join(f'<h2>第 {n} 页</h2><img src="page-{n:03d}.png" alt="第 {n} 页灰度图">' for n in pages)
    (args.out_dir / "index.html").write_text(
        f'<!doctype html><meta charset="utf-8"><title>灰度校样：{html.escape(args.pdf.name)}</title>\n'
        '<style>body{max-width:1040px;margin:auto;background:#ddd}img{max-width:100%;background:white}</style>\n'
        f'{gallery}\n', encoding="utf-8")
    print(f"Rendered {len(pages)}/{total} grayscale pages to {args.out_dir}/index.html")


if __name__ == "__main__":
    main()
