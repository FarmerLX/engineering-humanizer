#!/usr/bin/env python3
"""Read-only engineering writing candidates, not an AI authorship detector."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys

from markdown_scope import protected_spans, prose_mask, read_utf8


# Independently authored engineering review heuristics. No statistical thresholds.
RULES = [
    ("E01", "工程术语需核对定义", r"契约|证据|回执|闭环|语义底座|能力底座|赋能",
     "核对领域定义和原文机制；定义准确则保留，不能自动替换。"),
    ("E02", "宣传性评价候选", r"全面赋能|革命性(?:突破|变革)|行业领先|极致体验|开启.{0,8}新(?:时代|篇章)",
     "确认是否有独立信息或可核验依据；仅删无内容赞美，保留实际功能和作者判断。"),
    ("E03", "假对比候选", r"(?:不仅(?:仅)?是|不只是)[^。！？\n]{1,60}(?:更是|而是)",
     "核对两部分是否表达独立信息；真实的技术对比应保留。"),
    ("E04", "预告式铺垫候选", r"(?:接下来|下面)(?:让我们|我们将)(?:深入|全面|详细)?(?:探讨|剖析|了解)",
     "下文已直接说明时可删无信息预告；必要的阅读导航保留。"),
    ("E05", "重复不确定表达候选", r"也许可能|可能或许|或许可能|可能大概|大概可能",
     "可压缩同层重复限定，保留不确定程度、适用条件和验证状态。"),
    ("E06", "层叠定语候选", r"[^，。；！？\n]{2,20}的[^，。；！？\n]{2,20}的[^，。；！？\n]{2,20}的",
     "仅在修饰关系难读时拆分；保留对象、归属和全部限定。"),
    ("E07", "聊天残留候选", r"希望这对[您你]有帮助|很高兴为[您你]|(?:这是一个)?非常好的问题[！!]?",
     "独立工程文档可去除无信息寒暄；邮件或客服语境按用途保留。"),
]


def scan(text, filename, max_hits=20):
    spans = protected_spans(text)
    prose = prose_mask(text, spans)
    candidates = []
    counts = Counter()
    offset = 0
    for number, (raw, masked) in enumerate(zip(text.splitlines(keepends=True), prose.splitlines(keepends=True)), 1):
        for rule_id, name, pattern, suggestion in RULES:
            for match in re.finditer(pattern, masked):
                counts[rule_id] += 1
                candidates.append({"rule": rule_id, "name": name, "line": number,
                                   "column": match.start() + 1, "offset": offset + match.start(),
                                   "match": raw[match.start():match.end()], "excerpt": raw.rstrip("\r\n"),
                                   "suggestion": suggestion, "status": "needs_context_review"})
        offset += len(raw)
    characters = sum(not ch.isspace() for ch in prose)
    candidates.sort(key=lambda item: (item["offset"], item["rule"]))
    return {"file": str(filename), "checked_characters": characters,
            "excluded_lines": sum(bool(raw.strip()) and not masked.strip()
                                  for raw, masked in zip(text.splitlines(), prose.splitlines())),
            "candidate_count": len(candidates), "counts": dict(sorted(counts.items())),
            "candidates_per_1000_checked_characters": round(len(candidates) * 1000 / characters, 3) if characters else 0,
            "hits": candidates[:max_hits], "omitted_hits": max(0, len(candidates) - max_hits)}


def input_files(path):
    if path.is_symlink():
        raise ValueError("不扫描符号链接输入；请传入实际文件或目录路径")
    if path.is_file():
        if path.suffix.lower() not in {".md", ".txt"}:
            raise ValueError("仅支持 UTF-8 .md/.txt 文件")
        return [path]
    if not path.is_dir():
        raise ValueError("输入路径不存在")
    files = []
    for directory, dirs, names in os.walk(path, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "node_modules"
                         and not (Path(directory) / d).is_symlink())
        files.extend(Path(directory) / name for name in sorted(names)
                     if not name.startswith(".") and Path(name).suffix.lower() in {".md", ".txt"}
                     and not (Path(directory) / name).is_symlink())
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-hits", type=int, default=20)
    args = parser.parse_args()
    if args.max_hits < 0:
        parser.error("--max-hits 必须大于或等于 0")
    reports, errors = [], []
    try:
        paths = input_files(args.path)
    except (OSError, ValueError) as error:
        paths = []
        errors.append({"file": str(args.path), "error": str(error)})
    for path in paths:
        try:
            reports.append(scan(read_utf8(path), path, args.max_hits))
        except (OSError, UnicodeError) as error:
            errors.append({"file": str(path), "error": str(error)})
    result = {"schema_version": 1, "method": "uncalibrated_engineering_review_candidates",
              "notice": "候选必须结合上下文复核；不判断作者身份，不自动改写。",
              "files": reports, "errors": errors}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["notice"])
        for report in reports:
            print(f"{report['file']}: {report['candidate_count']} 个候选，可检查字符 {report['checked_characters']}")
            for hit in report["hits"]:
                print(f"  {hit['line']}:{hit['column']} [{hit['rule']}] {hit['excerpt']}")
                print(f"    {hit['suggestion']}")
        for error in errors:
            print(f"{error['file']}: {error['error']}", file=sys.stderr)
    return 2 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
