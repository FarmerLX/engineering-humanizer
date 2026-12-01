#!/usr/bin/env python3
"""Engineering comparison report using lieflat's licensed diff renderers.

Adapted from lieflat-less-ai-tone by shiujan, CC BY-NC 4.0.
See THIRD_PARTY_NOTICES.md. Reports do not edit source documents.
"""

import argparse
import html
import json
from pathlib import Path
import sys

from check_preservation import compare
from detect import input_manifest
from lieflat_engine import reporter
from markdown_scope import read_utf8
from semantic import summarize


def cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def validate_inputs(text, path, metrics):
    actual = input_manifest([(str(path), text)])[0]["sha256"]
    inputs = metrics.get("inputs", [])
    if metrics.get("schema_version") != 2 or len(inputs) != 1 or inputs[0].get("sha256") != actual:
        raise ValueError(f"{path} 与检测 JSON 不对应；请对这个单文件重新运行 scripts/detect.py --json")


def sections(t0, t1, d0, d1, semantic=None):
    protection = compare(t0, t1)
    rows = ["# 中文工程文档改写对比", "",
            "检测候选与指标变化仅供复核，不代表质量分数、作者身份或本文统计显著性。研究语料的阈值未在本工程文档上校准。", "",
            "## 检测与保护检查", "",
            "| 项目 | 改前 | 改后 |", "| --- | --- | --- |",
            f"| 可检查正文汉字数 | {d0['meta']['汉字数']} | {d1['meta']['汉字数']} |"]
    for name in sorted(set(d0["hits"]) | set(d1["hits"])):
        before, after = len(d0["hits"].get(name, [])), len(d1["hits"].get(name, []))
        if before or after:
            level = d0["levels"].get(name, "?")
            rows.append(f"| [{level}] {cell(name)} 候选数 | {before} | {after} |")
    for name in sorted(set(d0["char_density"]) | set(d1["char_density"])):
        rows.append(f"| {cell(name)} / 千正文汉字 | {d0['char_density'].get(name)} | {d1['char_density'].get(name)} |")
    rows.extend(["", "A/B 仍需语义复核；C/F 只作描述；X 不因命中修改；H 默认保留。工程表达与上游规则可能命中同一位置，不相加评分。", "",
                 f"受保护内容检查：{'通过' if protection['passed'] else '发现差异，需逐项核对'}。",
                 f"正文数字或限定词计数变化：{'有，需复核' if protection['fact_review_needed'] else '未发现计数变化，仍需核对语义'}。"])
    if not protection["passed"]:
        changed = [key for key, preserved in protection["protected_checks"].items() if not preserved]
        rows.append("差异类别：" + "、".join(changed or ["不同类别保护片段的相对顺序"]) + "。")
    rows.extend(["", "## 工程表达候选", ""])
    for stage, data in [("改前", d0), ("改后", d1)]:
        for document in data.get("engineering", []):
            rows.append(f"{stage}：{document['candidate_count']} 处。")
            for hit in document["hits"]:
                rows.append(f"- {hit['line']}:{hit['column']} [{hit['rule']}] {cell(hit['excerpt'])}")
            if document.get("omitted_hits"):
                rows.append(f"另有 {document['omitted_hits']} 处未展示，请查看 JSON。")
            rows.append("")
    rows.extend(["## 语义判读", ""])
    if semantic is None:
        rows.append("未提供语义判读结果；不把脚本候选当作已确认问题。")
    else:
        summary = summarize(semantic)
        rows.append(f"未判读候选：{summary['pending']}；抽样截断：{bool(summary['truncated'])}。")
        for group, values in summary["groups"].items():
            rows.append(f"- {group}：已判 {values['judged']}/{values['sampled']}；标签计数 {cell(json.dumps(values['labels'], ensure_ascii=False))}")
        rows.extend(["", "文件级结果（局部观察，不作为改写阈值）：", ""])
        for filename, values in summary["files"].items():
            rows.append(f"- {cell(filename)}：重命名连接至少 {values['rename_connections_lower_bound']} 次；最长已观察衔接连环 {values['longest_observed_cohesion_chain']}；结论提示冒号 {values['conclusion_colons']}；高度同构三连 {values['highly_isomorphic_triples']}。")
        rows.append("")
        for group in summary["groups"]:
            for item in semantic.get(group, []):
                if item.get("label"):
                    action = {"edit": "拟改", "keep": "保留", "review": "待复核"}.get(item.get("action"), "未指定处置")
                    rows.append(f"- {item['line']} [{group}] {item['label']}（{item['confidence']}；{action}）：{cell(item['reason'])}")
    rows.extend(["", "结构指标保留在检测 JSON 中供复核，不以增大句长差异、减少标题或打断真实因果关系为目标。", ""])
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("json_before", type=Path)
    parser.add_argument("json_after", type=Path)
    parser.add_argument("--semantic", type=Path)
    parser.add_argument("--format", choices=["md", "html"], default="md")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        sources = [args.before, args.after, args.json_before, args.json_after] + ([args.semantic] if args.semantic else [])
        if args.out.resolve() in {path.resolve() for path in sources}:
            raise ValueError("报告输出不得覆盖文稿、检测 JSON 或语义判读文件")
        t0, t1 = read_utf8(args.before), read_utf8(args.after)
        d0, d1 = [json.loads(read_utf8(path)) for path in (args.json_before, args.json_after)]
        validate_inputs(t0, args.before, d0)
        validate_inputs(t1, args.after, d1)
        semantic = json.loads(read_utf8(args.semantic)) if args.semantic else None
        if semantic is not None:
            validate_inputs(t0, args.before, semantic)
        body = sections(t0, t1, d0, d1, semantic)
        engine = reporter()
        if args.format == "md":
            page = body + "\n## 文本对比\n\n" + engine.diff_section_md(t0, t1) + "\n"
        else:
            page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>工程文档改写对比</title>'
                    '<style>body{max-width:960px;margin:32px auto;padding:0 20px;font:16px/1.8 sans-serif}'
                    'pre{white-space:pre-wrap;overflow-wrap:anywhere}.del{color:#888;text-decoration:line-through}'
                    '.chg,.ins{color:#b22222}ins{background:#e7f7e7}del{background:#ffecec}</style><body>'
                    + '<pre>' + html.escape(body) + '</pre><h2>文本对比</h2>' + engine.diff_section(t0, t1) + '</body></html>')
        args.out.write_text(page, encoding="utf-8")
        print(f"已生成对比报告：{args.out}")
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
