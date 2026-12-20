#!/usr/bin/env python3
"""Reject silently stale Roman/Chinese/Arabic part references before compiling."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "book"

PART_HEADING = re.compile(r"\\part\{([^}\n]+)\}\\label\{part:([^}\n]+)\}")
INPUT = re.compile(r"\\input\{chapters/([^}]+)\}")
NUMBER = r"(?:[IVX]+|[一二三四五六七八九十]+|\d+)"
# Includes "第 VI 部分", "第六部分", "第6部分" and "第一至第五部分".
HARDCODED = re.compile(
    r"第[ \t~]*" + NUMBER +
    r"(?:[ \t~]*(?:至|--|[-–—])[ \t~]*(?:第)?[ \t~]*" + NUMBER +
    r")?[ \t~]*部分"
)
PART_LINK = re.compile(r"\\hyperref\[part:([^]]+)\]")


def strip_comments(body: str) -> str:
    return re.sub(r"(?<!\\)%[^\n]*", "", body)


def lint(main: str, chapters: dict[str, str]) -> list[str]:
    errors: list[str] = []
    cleaned = strip_comments(main)
    # Parts and their anchors are whatever main.tex declares.
    allowed = {slug for _, slug in PART_HEADING.findall(cleaned)}
    if not allowed:
        errors.append("book/main.tex: no \\part{...}\\label{part:...} headings found")

    active = [m.group(1) for m in INPUT.finditer(cleaned)]
    texts = {"book/main.tex": cleaned}
    for name in active:
        if name not in chapters:
            errors.append(f"book/main.tex: missing chapters/{name}.tex")
        else:
            texts[f"chapters/{name}.tex"] = strip_comments(chapters[name])

    # Also reject stale prose in inline figure sources if they are included.
    for file in (BOOK / "figures").glob("*.tex"):
        texts[f"figures/{file.name}"] = strip_comments(
            file.read_text(encoding="utf-8")
        )

    for path, body in texts.items():
        for match in HARDCODED.finditer(body):
            line = body.count("\n", 0, match.start()) + 1
            errors.append(
                f"{path}:{line}: forbidden literal {match.group(0)!r}; "
                "use an actual part: anchor and topic name, or a semantic chapter/part link"
            )
        for match in PART_LINK.finditer(body):
            if match.group(1) not in allowed:
                errors.append(
                    f"{path}: invalid semantic part target part:{match.group(1)}"
                )
    return errors


def self_test() -> None:
    parts = "".join(
        "\\part{" + title + "}\\label{part:" + slug + "}\\n"
        for slug, title in (("learning", "学习"), ("vision", "视觉"))
    )
    base = parts + r"\appendix" + "\n" + r"\input{chapters/example}"
    assert lint(base, {"example": r"\hyperref[part:vision]{CNN 与 ViT}"}) == []
    for bad in (
        "第 VI 部分", "第VI部分", "第六部分", "第6部分",
        "第一至第五部分", "第 II--V 部分"
    ):
        issues = lint(base, {"example": "联想记忆推导见" + bad + "。"})
        assert any("forbidden literal" in e for e in issues), (bad, issues)
    assert any("invalid semantic part target" in e for e in lint(
        base, {"example": r"\hyperref[part:unknown]{记忆}"}
    ))
    assert not HARDCODED.search(strip_comments("% 第 VI 部分\n普通文字"))
    print("Part reference self-test passed: 6 invalid ordinals, unknown part target and commented prose")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    main_text = (BOOK / "main.tex").read_text(encoding="utf-8")
    names = list(dict.fromkeys(INPUT.findall(strip_comments(main_text))))
    chapters = {}
    for name in names:
        path = BOOK / "chapters" / (name + ".tex")
        if not path.is_file():
            print(f"PART QA FAILED: missing {path}", file=sys.stderr)
            return 1
        chapters[name] = path.read_text(encoding="utf-8")
    issues = lint(main_text, chapters)
    if issues:
        for e in issues:
            print("::error::" + e, file=sys.stderr)
        print(f"PART QA FAILED: {len(issues)} issue(s)", file=sys.stderr)
        return 1
    print("Part reference QA passed: all part links name declared anchors; no "
          "hard-coded Roman/Chinese/Arabic part references")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
