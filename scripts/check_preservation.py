#!/usr/bin/env python3
"""Compare protected content and report limited fact-review clues; never edit input."""

import argparse
from collections import Counter
import json
from pathlib import Path

import re

from markdown_scope import protected_spans, prose_mask, read_utf8


def review_tokens(text):
    prose = prose_mask(text)
    numbers = Counter(re.findall(r"[+-]?\d+(?:\.\d+)*(?:\s*(?:ms|s|MB|GB|%|％|秒|次|个|天))?", prose))
    qualifiers = {word: prose.count(word) for word in (
        "可能", "也许", "仅", "默认", "计划", "正在", "尚未", "未", "不", "必须", "应当", "允许", "禁止",
        "至少", "最多", "超过", "低于", "高于", "之前", "之后")}
    return {"numbers": dict(numbers), "qualifiers": qualifiers}


def compare(before, after):
    before_spans, after_spans = protected_spans(before), protected_spans(after)
    sequence_before = [(s.kind, before[s.start:s.end]) for s in before_spans]
    sequence_after = [(s.kind, after[s.start:s.end]) for s in after_spans]
    kinds = sorted({kind for kind, _ in sequence_before + sequence_after})
    checks = {kind: [value for key, value in sequence_before if key == kind]
                    == [value for key, value in sequence_after if key == kind] for kind in kinds}
    before_tokens, after_tokens = review_tokens(before), review_tokens(after)
    return {"schema_version": 1, "passed": sequence_before == sequence_after,
            "protected_checks": checks, "protected_order_preserved": sequence_before == sequence_after,
            "fact_review_needed": before_tokens != after_tokens,
            "review_clues": {"before": before_tokens, "after": after_tokens},
            "notice": "仅检查保护片段和部分字面线索；通过不表示事实或语义完全一致，仍需人工核对。"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = compare(read_utf8(args.before), read_utf8(args.after))
    except (OSError, UnicodeError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
