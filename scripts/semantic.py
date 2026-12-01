#!/usr/bin/env python3
"""Validate and summarize engineering-adapted lieflat semantic labels.

Adapted from lieflat-less-ai-tone by shiujan, CC BY-NC 4.0.
See THIRD_PARTY_NOTICES.md.
"""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

LABELS = {
    "rename": {"0组", "1组", "2组", "3组及以上", "无法判断"},
    "cohesion": {"表面有连接词实际关系不清", "明确承接", "有关但转换突然", "主题跳转缺少说明", "无法判断"},
    "colon": {"引语或人物发言", "标题时间比例元数据或版式用途", "定义或解释", "空转提示", "结论提示", "其他正文冒号", "无法判断"},
    "iso3": {"高度同构", "部分同构", "只有词语重复句法不同", "只有语义并列句法不同", "无同构关系", "无法判断"},
}


def summarize(data):
    if data.get("schema_version") != 2:
        raise ValueError("请使用本 Skill 的 detect.py --candidates 生成候选")
    summary = {"groups": {}, "files": {}, "pending": 0,
               "truncated": data.get("meta", {}).get("truncated", False),
               "notice": "语义计数用于复核，连贯性与高度同构本身不等于需要修改；未判读、无法判断和截断不能算阴性。"}
    seen, by_file = set(), defaultdict(lambda: defaultdict(list))
    for group, allowed in LABELS.items():
        items = data.get(group, [])
        if not isinstance(items, list):
            raise ValueError(f"{group} 必须为列表")
        counts, pending = Counter(), 0
        for item in items:
            if not isinstance(item, dict) or not item.get("id") or not item.get("file"):
                raise ValueError(f"{group} 候选缺少 id/file")
            if item["id"] in seen:
                raise ValueError(f"候选 ID 重复：{item['id']}")
            seen.add(item["id"])
            label = item.get("label")
            if label:
                if label not in allowed:
                    raise ValueError(f"{group} 的标签不在封闭集合内：{label}")
                if item.get("confidence") not in {"高", "中", "低"} or not isinstance(item.get("reason"), str) or not item["reason"].strip():
                    raise ValueError(f"{item['id']} 缺少有效 confidence/reason")
                counts[label] += 1
            else:
                pending += 1
            if item.get("action") not in {None, "edit", "keep", "review"}:
                raise ValueError(f"{item['id']} 的 action 无效")
            by_file[item["file"]][group].append(item)
        available = data.get("meta", {}).get(f"n_{group}", len(items))
        summary["groups"][group] = {"available": available, "sampled": len(items), "judged": len(items) - pending,
                                     "judged_coverage": round((len(items) - pending) / available, 3) if available else None,
                                     "pending": pending, "labels": dict(counts)}
        summary["pending"] += pending
    for filename, groups in by_file.items():
        rename = groups["rename"]
        valid_rename = [item for item in rename if item.get("label") in {"0组", "1组", "2组", "3组及以上"}]
        connections = sum({"0组": 0, "1组": 1, "2组": 2, "3组及以上": 3}[item["label"]] for item in valid_rename)
        # Missing interfaces, file/section boundaries and undecided labels break
        # the observed run. Samples cannot establish the whole-document maximum.
        best = run = 0
        previous = None
        cohesion = sorted(groups["cohesion"], key=lambda item: item["interface_index"])
        for item in cohesion:
            adjacent = previous is not None and item["interface_index"] == previous["interface_index"] + 1 and item["section"] == previous["section"]
            if item.get("label") == "明确承接" and not item.get("crosses_structure"):
                run = run + 1 if adjacent else 1
            else:
                run = 0
            best = max(best, run)
            previous = item
        summary["files"][filename] = {
            "rename_judged_paragraphs": len(valid_rename),
            "rename_connections_lower_bound": connections,
            "rename_per_judged_paragraph_lower_bound": round(connections / len(valid_rename), 3) if valid_rename else None,
            "longest_observed_cohesion_chain": best,
            "cohesion_is_partial": bool(summary["truncated"] and (not isinstance(summary["truncated"], dict) or "cohesion" in summary["truncated"])) or any(not item.get("label") or item.get("label") == "无法判断" for item in cohesion),
            "conclusion_colons": sum(item.get("label") == "结论提示" for item in groups["colon"]),
            "highly_isomorphic_triples": sum(item.get("label") == "高度同构" for item in groups["iso3"]),
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", type=Path)
    args = parser.parse_args()
    try:
        result = summarize(json.loads(args.labels.read_text(encoding="utf-8")))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
