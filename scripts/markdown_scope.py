"""Conservative Markdown scope for engineering prose tools (standard library only)."""

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Span:
    kind: str
    start: int
    end: int


def read_utf8(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return stream.read()


def protected_spans(text):
    """Return ordered, nonoverlapping spans; this is not a full Markdown parser."""
    spans = []
    lines = text.splitlines(keepends=True)
    offsets = []
    offset = 0
    for line in lines:
        offsets.append(offset)
        offset += len(line)
    index = 0
    while index < len(lines):
        line = lines[index]
        start = offsets[index]
        kind, last = None, index
        if index == 0 and line.strip().lstrip("\ufeff") == "---":
            kind = "frontmatter"
            last = index + 1
            while last < len(lines) and lines[last].strip() not in {"---", "..."}:
                last += 1
            last = min(last, len(lines) - 1)
        elif match := re.match(r"^ {0,3}(`{3,}|~{3,})", line):
            kind = "fenced_code"
            marker = match[1][0]
            size = len(match[1])
            last = index + 1
            closing = re.compile(r"^ {0,3}" + re.escape(marker) + r"{" + str(size) + r",}\s*$")
            while last < len(lines) and not closing.match(lines[last]):
                last += 1
            last = min(last, len(lines) - 1)
        elif "<!--" in line:
            kind = "html_comment"
            while last < len(lines) - 1 and "-->" not in lines[last]:
                last += 1
        elif re.match(r"^(?: {4}|\t)", line):
            kind = "indented_code"
        elif re.match(r"^ {0,3}#{1,6}(?:\s|$)", line):
            kind = "heading"
        elif index + 1 < len(lines) and line.strip() and re.match(r"^ {0,3}(?:=+|-+)\s*$", lines[index + 1]):
            kind, last = "heading", index + 1
        elif re.match(r"^ {0,3}>", line):
            kind = "quote"
        elif re.match(r"^\s*(?:[-+*]|\d+[.)])\s", line):
            kind = "list_item"
        elif re.match(r"^ {0,3}\[[^\]]+\]:", line):
            kind = "reference_definition"
        elif line.lstrip().startswith("|") or (
            "|" in line and (
                re.match(r"^[ |:\-]+$", line.rstrip("\r\n"))
                or index + 1 < len(lines) and re.match(r"^[ |:\-]+$", lines[index + 1].rstrip("\r\n"))
                or index > 0 and any(s.kind == "table" and s.end == start for s in spans[-1:])
            )
        ):
            kind = "table"
        elif line.lstrip().startswith("<"):
            kind = "html_line"
        if kind:
            end = offsets[last] + len(lines[last])
            spans.append(Span(kind, start, end))
            index = last + 1
        else:
            index += 1

    # Mask block content before finding inline constructs, retaining all offsets.
    masked = list(text)
    for span in spans:
        masked[span.start:span.end] = ["\n" if ch == "\n" else " " for ch in text[span.start:span.end]]

    def collect(pattern, kind, group=0):
        for match in re.finditer(pattern, "".join(masked), re.M):
            start, end = match.span(group)
            spans.append(Span(kind, start, end))
            masked[start:end] = ["\n" if ch == "\n" else " " for ch in text[start:end]]

    collect(r"(?<!`)(`+)(?!`)[^\n]*?(?<!`)\1(?!`)", "inline_code")
    # Destinations allow balanced single nested parentheses, common in doc URLs.
    collect(r"!?\[[^\]\n]*\]\(([^()\n]*(?:\([^()\n]*\)[^()\n]*)*)\)", "link_target", 1)
    collect(r"\[[^\]\n]+\]\[([^\]\n]+)\]", "reference_id", 1)
    collect(r"https?://[^\s<>\]\[\"'，。；！？）]+", "url")
    collect(r"<[^>\n]+>", "html_tag")
    collect(r"(?<![\w/])(?:~/|\.{1,2}/|/)[\w.\-]+(?:/[\w.\-]+)*/?", "path")
    return sorted(spans, key=lambda span: span.start)


def prose_mask(text, spans=None):
    masked = list(text)
    for span in protected_spans(text) if spans is None else spans:
        masked[span.start:span.end] = ["\n" if ch == "\n" else " " for ch in text[span.start:span.end]]
    return "".join(masked)
