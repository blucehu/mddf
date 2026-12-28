# -*- coding: utf-8 -*-
"""
Side-by-side comparison of the original coarse tree and the coarse tree after
one round of conversion for irreversible sentences, with a word-by-word diff.

Migrated from compare_trees.py; analyze_keep_both now passes coarse_words_origin.
"""

import contextlib
import io
import json
import logging

from mddf.visual import print_text_tree
from mddf.mdda import mdda_decompose
from mddf.mdfa import merge_tree
from mddf.backends.ltp_backend import gen_tree, gen_tree_for_split
from experiments.reversible import (
    analyze_sentence,
    get_candidates,
    get_coarse_words,
    get_original_coarse_words,
)
from experiments.config import out_prefix

logger = logging.getLogger(__name__)

MAX_PER_TYPE = 8


def analyze_keep_both(text):
    """Return the original coarse tree and the converted coarse tree (dict form)."""
    fine_tree = mdda_decompose(
        gen_tree(text),
        gen_tree_for_split,
    )

    coarse_origin = get_original_coarse_words(text)
    all_candidates = get_candidates(text, coarse_origin)
    coarse_words = get_coarse_words(fine_tree["word"], all_candidates, coarse_origin)

    coarse_tree = merge_tree(
        fine_tree["word"], coarse_words,
        fine_tree["head"], fine_tree["label"],
    )
    coarse_tree_dict = {
        "word": [e[0] for e in coarse_tree[0]],
        "head": [e[1] for e in coarse_tree[0]],
        "label": coarse_tree[1],
    }

    fine_tree2 = mdda_decompose(coarse_tree_dict, gen_tree_for_split)
    coarse_tree2 = merge_tree(
        fine_tree2["word"], coarse_words,
        fine_tree2["head"], fine_tree2["label"],
    )
    coarse_tree2_dict = {
        "word": [e[0] for e in coarse_tree2[0]],
        "head": [e[1] for e in coarse_tree2[0]],
        "label": coarse_tree2[1],
    }
    return coarse_tree_dict, coarse_tree2_dict


def diff_trees(t1, t2):
    """Compare two coarse trees word by word; return a list of differences."""
    w1, h1, l1 = t1["word"], t1["head"], t1["label"]
    w2, h2, l2 = t2["word"], t2["head"], t2["label"]

    diffs = []
    if w1 != w2:
        diffs.append(f"[word sequence differs] original={len(w1)} words, converted={len(w2)} words")
        for i in range(max(len(w1), len(w2))):
            a = w1[i] if i < len(w1) else "<missing>"
            b = w2[i] if i < len(w2) else "<missing>"
            if a != b:
                diffs.append(f"  pos {i+1}: original '{a}' vs converted '{b}'")
        return diffs

    for i in range(len(w1)):
        if h1[i] != h2[i]:
            diffs.append(f"  pos {i+1} '{w1[i]}': head {h1[i]} -> {h2[i]}")
        if l1[i] != l2[i]:
            diffs.append(f"  pos {i+1} '{w1[i]}': label {l1[i]} -> {l2[i]}")
    return diffs


def dump_tree_to_lines(tree, title):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        print(f"\n[{title}]")
        print_text_tree(
            tree["word"], tree["head"], tree["label"],
            "".join(tree["word"]),
        )
    return buf.getvalue()


def main():
    typical_path = f"{out_prefix('cls')}_typical.json"
    out_report = f"{out_prefix('cls')}_compare_report.txt"

    with open(typical_path, "r", encoding="utf-8") as f:
        typical = json.load(f)

    sentences = []
    for tcode, items in typical.items():
        for it in items[:MAX_PER_TYPE]:
            sentences.append((tcode, it["sentence"]))

    report_parts = []
    for tcode, sent in sentences:
        report_parts.append("=" * 70)
        report_parts.append(f"[{tcode}] {sent}")
        report_parts.append("=" * 70)

        try:
            t1, t2 = analyze_keep_both(sent)
        except Exception as e:
            report_parts.append(f"Analysis failed: {type(e).__name__}: {e}\n")
            continue

        report_parts.append(dump_tree_to_lines(t1, "Original coarse tree"))
        report_parts.append(dump_tree_to_lines(t2, "Converted coarse tree (coarse->fine->coarse, one round)"))

        diffs = diff_trees(t1, t2)
        report_parts.append("\n[Differences]")
        if diffs:
            report_parts.extend(diffs)
        else:
            report_parts.append("  (no word-by-word differences, but reversible=False; possibly a structural-equivalence judgment issue)")
        report_parts.append("")

    text = "\n".join(report_parts)
    with open(out_report, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"Report written to {out_report}; processed {len(sentences)} sentences")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()