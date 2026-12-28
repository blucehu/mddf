# -*- coding: utf-8 -*-
"""
Corpus preprocessing utilities: sentence splitting (with quote handling).

Public API:
    split_sentences(text, keep_quotes=True)
    is_quote_independent(quote_content)
"""

import re
import uuid

import jieba.posseg as pseg


def is_quote_independent(quote_content):
    """Return True if the quote content should be split into independent sentences."""
    if any(p in quote_content for p in ["。", "？", "！"]):
        return True
    if len(quote_content) < 4:
        return False
    words = pseg.cut(quote_content)
    return any(word.flag.startswith("v") for word in words)


def split_sentences(text, keep_quotes=True):
    """Split text by sentence-ending punctuation; independent quotes become separate sentences."""
    quote_patterns = [
        (r"「([^」]*)」", "「", "」"),
        (r"“([^”]*)”", "“", "”"),
        (r"‘([^’]*)’", "‘", "’"),
        (r'"([^"]*)"', '"', '"'),
        (r"'([^']*)'", "'", "'"),
    ]

    all_quotes = []
    for pattern, left, right in quote_patterns:
        for match in re.finditer(pattern, text):
            content = match.group(1).strip()
            if content:
                all_quotes.append({
                    "start": match.start(),
                    "end": match.end(),
                    "left": left,
                    "right": right,
                    "content": content,
                    "full": match.group(0),
                    "independent": is_quote_independent(content),
                    "placeholder": f"『QUOTE_{uuid.uuid4().hex[:8]}』",
                })

    all_quotes.sort(key=lambda x: x["start"], reverse=True)

    processed_text = text
    quote_map = {}
    for info in all_quotes:
        if info["independent"]:
            processed_text = (
                processed_text[:info["start"]]
                + info["placeholder"]
                + processed_text[info["end"]:]
            )
            quote_map[info["placeholder"]] = info

    # Split by newline (multi-line titles/paragraphs) first, then by sentence-ending punctuation
    raw_segments = re.split(r"(?<=[。？！])|(?<=\n)", processed_text)
    raw_segments = [s.strip() for s in raw_segments if s.strip()]

    result = []
    for seg in raw_segments:
        has_placeholder = any(p in seg for p in quote_map.keys())
        if has_placeholder:
            temp = seg
            while temp:
                earliest = None
                earliest_pos = len(temp)
                for p in quote_map.keys():
                    pos = temp.find(p)
                    if pos != -1 and pos < earliest_pos:
                        earliest_pos = pos
                        earliest = p

                if earliest is None:
                    if temp.strip():
                        result.append(temp.strip())
                    break

                before = temp[:earliest_pos].strip()
                if before:
                    result.append(before)

                info = quote_map[earliest]
                if info["independent"]:
                    sub_parts = re.split(r"(?<=[。？！])\s*", info["content"])
                    sub_parts = [p.strip() for p in sub_parts if p.strip()]
                    for sub in sub_parts:
                        if keep_quotes:
                            result.append(f"{info['left']}{sub}{info['right']}")
                        else:
                            result.append(sub)

                temp = temp[earliest_pos + len(earliest):]
        else:
            if seg.strip():
                result.append(seg.strip())

    return [s for s in result if s and s.strip()]