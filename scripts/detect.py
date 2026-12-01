#!/usr/bin/env python3
"""Engineering-scoped integration of lieflat-less-ai-tone (CC BY-NC 4.0).

Copyright (c) 2026 shiujan, upstream engine. See THIRD_PARTY_NOTICES.md.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from lieflat_engine import VENDOR, detector
from lint import input_files, scan
from markdown_scope import protected_spans, prose_mask, read_utf8

LEVEL_POLICY = {
    "A": "低改动成本候选，仍需复核条件、否定和技术含义，不机械删除",
    "B": "语义复核后决定是否最小改写",
    "C": "仅描述分布，不按句长或段长指标改稿",
    "F": "仅描述用法，不推断生成模型，不强制清零",
    "X": "不因这个特征修改；保留正常标题、列表、概括和术语",
    "H": "默认保留；用户指定审查时再列原句",
}


def input_manifest(docs):
    return [{"file": name, "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}
            for name, text in docs]


def analyze(docs, max_hits=20):
    engine = detector()
    masked = [(name, prose_mask(text)) for name, text in docs]
    result = engine.measure_docs(masked)
    hanzi = sum(engine.hanzi(text) for _, text in masked)
    result["meta"].update({"汉字数": hanzi, "short_sample": hanzi < 500,
                           "小标题数": sum(s.kind == "heading" for _, text in docs for s in protected_spans(text))})
    # Headings have been excluded from prose; the original section metric does
    # not describe the source Markdown structure after this preprocessing.
    result["structure"]["小标题/千字"] = None
    result.update({"schema_version": 2, "inputs": input_manifest(docs),
                   "upstream_commit": json.loads((VENDOR / "UPSTREAM.json").read_text(encoding="utf-8"))["commit"],
                   "license": "MIT AND CC-BY-NC-4.0",
                   "scope": {"protected_markdown_excluded": True,
                             "density_denominator": "可检查正文汉字数，不含受保护内容",
                             "calibrated_for_engineering": False,
                             "directly_comparable_to_upstream_corpus": False},
                   "levels": {name: level for level, name, *_ in engine.REGEX_HITS},
                   "level_policy": LEVEL_POLICY,
                   "engineering": [scan(text, name, max_hits) for name, text in docs],
                   "notice": "命中均为候选；研究参照不等于本篇显著性。保留真实技术对比、条件、否定与状态，不推断作者身份。"})
    return result


def candidates(docs):
    engine = detector()
    masked = []
    for name, text in docs:
        prose = prose_mask(text)
        # Retain link labels as prose. Masked destinations alone leave "](";
        # upstream treats that syntax as navigation noise and drops the paragraph.
        def link_label(match):
            return (" " * (match.start(1) - match.start()) + match[1]
                    + " " * (match.end() - match.end(1)))
        prose = re.sub(r"!?\[([^\]\n]*)\]\([ \t]*\)", link_label, prose)
        masked.append((name, prose))
    result = engine.extract_candidates(masked)
    section_maps, interfaces = {}, {}
    for (name, original), (_, prose) in zip(docs, masked):
        section, line_sections = 0, {}
        for no, (raw, line) in enumerate(zip(original.splitlines(), prose.splitlines()), 1):
            if raw.strip() and not line.strip():
                section += 1
            line_sections[no] = section
        section_maps[name] = line_sections
        blocks = [(engine.clean_para(body), no) for body, no in engine.first_prose_blocks(prose)]
        blocks = [(body, no) for body, no in blocks if engine.hanzi(body) >= 20]
        for index in range(1, len(blocks)):
            previous, current = blocks[index - 1][1], blocks[index][1]
            interfaces[name, current] = {"previous_line": previous, "interface_index": index,
                                        "crosses_structure": line_sections[previous] != line_sections[current]}
    for group in ("rename", "cohesion", "colon", "iso3"):
        for index, item in enumerate(result[group]):
            item["id"] = f"{group}:{item['file']}:{item['line']}:{index}"
            item["section"] = section_maps[item["file"]].get(item["line"], 0)
            if group == "cohesion":
                item.update(interfaces[item["file"], item["line"]])
    result.update({"schema_version": 2, "inputs": input_manifest(docs),
                   "notice": "候选尚未判读。按 references/semantic-engineering.md 填写 label/confidence/reason；不能把抽取结果当作语义结论。"})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--candidates", action="store_true")
    parser.add_argument("--out", type=Path, help="显式保存 JSON，不得覆盖输入")
    parser.add_argument("--max-hits", type=int, default=20)
    args = parser.parse_args()
    if args.max_hits < 0:
        parser.error("--max-hits 必须大于或等于 0")
    try:
        paths = input_files(args.path)
        if not paths:
            raise ValueError("没有找到可检查的 .md/.txt 文件")
        if args.out and args.out.resolve() in {path.resolve() for path in paths}:
            raise ValueError("--out 不得覆盖输入文件")
        docs = [(str(path), read_utf8(path)) for path in paths]
        result = candidates(docs) if args.candidates else analyze(docs, args.max_hits)
        payload = json.dumps(result, ensure_ascii=False, indent=2)
        if args.out:
            args.out.write_text(payload + "\n", encoding="utf-8")
            print(f"已保存：{args.out}")
        elif args.json or args.candidates:
            print(payload)
        else:
            print(result["notice"])
            print(f"可检查汉字：{result['meta']['汉字数']}；短样本：{result['meta']['short_sample']}")
            for name, hits in result["hits"].items():
                if hits:
                    level = result["levels"][name]
                    print(f"[{level}] {name}：{len(hits)} 处；{LEVEL_POLICY[level]}")
                    for hit in hits[:args.max_hits]:
                        print(f"  {hit['file']}:{hit['line']} {hit['excerpt']}")
            for report in result["engineering"]:
                print(f"工程表达候选 {report['file']}：{report['candidate_count']} 处；与上游命中可能重叠，不相加评分。")
    except (OSError, UnicodeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
