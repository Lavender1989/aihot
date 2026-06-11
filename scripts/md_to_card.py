#!/usr/bin/env python3
"""
Convert AIHOT daily Markdown report to Feishu interactive card JSON (Schema 2.0).

Usage:
    python3 scripts/md_to_card.py output/aihot-daily-2026-06-11.md [YYYY-MM-DD]

Reads the Markdown daily, parses title/summary/categories, and outputs a valid
Feishu card JSON to stdout.  Handles the 5000-char markdown-element limit by
splitting at category (### ) boundaries when needed.
"""

import json
import os
import re
import sys

# Feishu card limits
MAX_MD_CHARS = 5000       # hard limit per markdown element
SPLIT_THRESHOLD = 4500    # split before hitting the hard limit


# Match the start of the selected-items section (handles both formats):
#   Compact:  **今日精选（25 条）**
#   Old:      ## 今日精选（25 条）
_SELECTED_RE = re.compile(r"^(?:\*\*|##)\s*今日精选")


def parse_markdown(md_text: str, date_str: str):
    """
    Parse the daily Markdown into three parts:
      - card_title   : "🐒 AI编程技术日报 · YYYY-MM-DD"
      - summary      : paragraph(s) before 今日精选
      - selected_text: everything from 今日精选 onward

    Handles multiple variants:
      A) Explicit  ## 今日摘要 header
      B) Implicit: text between # title and **今日精选...**
    """
    lines = md_text.split("\n")
    card_title = f"\U0001F412 AI编程技术日报 · {date_str}"

    # --- summary ---
    summary_lines: list[str] = []
    in_summary = False
    found_summary_header = False

    for line in lines:
        if re.match(r"^##\s+今日摘要", line):
            in_summary = True
            found_summary_header = True
            continue
        if in_summary:
            if _SELECTED_RE.match(line):
                break
            if line.strip() == "---":
                break
            summary_lines.append(line)

    if not found_summary_header:
        # Variant B: extract text between # title and 今日精选
        summary_lines = []
        past_title = False
        for line in lines:
            if re.match(r"^#\s+", line) and not past_title:
                past_title = True
                continue
            if past_title:
                if _SELECTED_RE.match(line):
                    break
                if line.strip() == "---":
                    continue
                if line.strip():
                    summary_lines.append(line)

    # Trim leading/trailing blank lines
    while summary_lines and not summary_lines[0].strip():
        summary_lines.pop(0)
    while summary_lines and not summary_lines[-1].strip():
        summary_lines.pop()

    summary = "\n".join(summary_lines).strip()

    # --- selected items ---
    selected_lines: list[str] = []
    in_selected = False
    for line in lines:
        if _SELECTED_RE.match(line):
            in_selected = True
            continue
        if in_selected:
            if line.strip() == "---":
                break
            selected_lines.append(line)

    selected_text = "\n".join(selected_lines).strip()

    return card_title, summary, selected_text


# Patterns for category boundaries (supports both formats):
#   Compact:  **🔧 开源/工具生态**
#   Skill:    ### 模型发布/更新
_CAT_EMOJI = re.compile(r"^\*\*[🔧🤖🧠🧩🏢📄]\s+", re.MULTILINE)
_CAT_H3 = re.compile(r"^###\s+", re.MULTILINE)


def _find_category_splits(text: str) -> list[int]:
    """Return start positions of category headers within *text*."""
    positions: set[int] = set()
    for pat in (_CAT_EMOJI, _CAT_H3):
        for m in pat.finditer(text):
            positions.add(m.start())
    return sorted(positions)


def split_at_categories(header: str, body_text: str) -> list[dict]:
    """
    Build one or more markdown elements from header + body_text.
    1. Split at category boundaries (bold-emoji or ### headers).
    2. Further split oversized chunks at item (newline) boundaries.
    """
    full = header + body_text
    if len(full) <= MAX_MD_CHARS:
        return [{"tag": "markdown", "content": full}]

    # --- Pass 1: split at category boundaries ---
    splits = _find_category_splits(full)

    chunks: list[str] = []
    if not splits:
        chunks = [full]
    else:
        chunk = full[: splits[0]]
        for i, pos in enumerate(splits):
            next_pos = splits[i + 1] if i + 1 < len(splits) else len(full)
            piece = full[pos:next_pos]
            if len(chunk) + len(piece) > SPLIT_THRESHOLD and chunk.strip():
                chunks.append(chunk.strip())
                chunk = piece
            else:
                chunk += piece
        if chunk.strip():
            chunks.append(chunk.strip())

    # --- Pass 2: further split any chunk over MAX_MD_CHARS ---
    elements: list[dict] = []
    for chunk in chunks:
        if len(chunk) <= MAX_MD_CHARS:
            elements.append({"tag": "markdown", "content": chunk})
        else:
            # Split at newline (item boundaries)
            sub_chunks = re.split(r"\n(?=- )", chunk)
            current = ""
            for sc in sub_chunks:
                if len(current) + len(sc) + 1 > MAX_MD_CHARS and current:
                    elements.append({"tag": "markdown", "content": current.strip()})
                    current = sc
                else:
                    current = (current + "\n" + sc) if current else sc
            if current.strip():
                elements.append({"tag": "markdown", "content": current.strip()})

    return elements


def _count_items(selected_text: str) -> int:
    """Count list items (lines starting with `- [` or numbered `N. **`) in selected_text."""
    count = 0
    for line in selected_text.split("\n"):
        if re.match(r"^\s*-\s+\[", line) or re.match(r"^\s*\d+\.\s+\*\*", line):
            count += 1
    return count


def build_card_body(summary: str, selected_text: str) -> list[dict]:
    """Assemble the full card body as a list of Feishu elements."""
    elements: list[dict] = []

    # 1) Summary
    summary_md = f"**今日摘要**\n\n{summary}"
    elements.append({"tag": "markdown", "content": summary_md})

    # 2) Divider
    elements.append({"tag": "hr"})

    # 3) Selected items — show count computed from actual items
    n = _count_items(selected_text)
    selected_header = f"**今日精选（{n} 条）**\n\n"
    elements.extend(split_at_categories(selected_header, selected_text))

    return elements


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: md_to_card.py <markdown_file> [YYYY-MM-DD]", file=sys.stderr)
        sys.exit(1)

    md_file = sys.argv[1]

    # Date string – prefer CLI arg, then extract from filename, else fallback
    if len(sys.argv) >= 3:
        date_str = sys.argv[2]
    else:
        m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(md_file))
        date_str = m.group(1) if m else "unknown"

    with open(md_file, encoding="utf-8") as fh:
        md_text = fh.read()

    card_title, summary, selected_text = parse_markdown(md_text, date_str)

    if not summary:
        print("Error: could not extract 今日摘要 from markdown", file=sys.stderr)
        sys.exit(1)
    if not selected_text:
        print("Error: could not extract 今日精选 from markdown", file=sys.stderr)
        sys.exit(1)

    card = {
        "schema": "2.0",
        "config": {"update_multi": True},
        "header": {
            "template": "blue",
            "title": {"tag": "plain_text", "content": card_title},
        },
        "body": {"elements": build_card_body(summary, selected_text)},
    }

    # Round-trip through json to validate and normalise
    try:
        card = json.loads(json.dumps(card, ensure_ascii=False))
    except (TypeError, ValueError) as exc:
        print(f"Error: card JSON validation failed: {exc}", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(card, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
