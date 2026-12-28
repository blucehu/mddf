# -*- coding: utf-8 -*-
"""
Find sentences where MDDA/MDFA is irreversible, do preliminary linguistic
attribution, and export typical examples.

Migrated from find_irreversible.py.
"""

import json
import logging
import re
from collections import defaultdict, Counter

from tqdm import tqdm

from mddf.io_utils import split_sentences
from experiments.reversible import analyze_sentence
from experiments.config import corpus_file, out_prefix

logger = logging.getLogger(__name__)

MAX_SENTENCES = 500
TYPICAL_PER_TYPE = 8


def classify_irreversible(result):
    """Given analyze_sentence output, return an irreversibility type (code, detail)."""
    if "error" in result:
        return "E_RUNTIME", result["error"]

    coarse = result["coarse"]["words"]
    fine = result["fine"]["words"]

    if len(fine) <= len(coarse):
        return "A_NO_FINEGRAIN", f"fine={len(fine)} coarse={len(coarse)}"

    if _can_rebuild_coarse(fine, coarse):
        return "C_STRUCT_DIFF", "words aligned, head/label changed"
    return "B_COARSE_MISMATCH", "coarse words not rebuilt from fine"


def _can_rebuild_coarse(fine, coarse):
    """Try to rebuild coarse by concatenating fine in order; check word boundaries."""
    i = 0
    for c in coarse:
        if i >= len(fine):
            return False
        acc = ""
        while i < len(fine) and len(acc) < len(c):
            acc += fine[i]
            i += 1
        if acc != c:
            return False
    return i == len(fine)


def has_special_token(words):
    """Mark sentences containing punctuation / digits / English."""
    pat = re.compile(r"[^\u4e00-\u9fff]")
    return any(pat.search(w) for w in words)


def main():
    input_file = corpus_file("cls")
    out_prefix_str = out_prefix("cls")

    with open(input_file, "r", encoding="utf-8") as f:
        content = f.read()

    sentences = split_sentences(content, keep_quotes=True)
    if MAX_SENTENCES:
        sentences = sentences[:MAX_SENTENCES]
    print(f"Total sentences: {len(sentences)}")

    irreversible = []
    type_counter = Counter()
    typical = defaultdict(list)

    for sent in tqdm(sentences, desc="Analyze", unit="sent"):
        try:
            r = analyze_sentence(sent, verbose=False)
        except Exception as e:
            r = {
                "sentence": sent, "reversible": False, "error": str(e),
                "coarse": {"words": [], "token_count": 0, "type_count": 0},
                "fine": {"words": [], "token_count": 0, "type_count": 0},
            }

        if r.get("reversible"):
            continue

        tcode, detail = classify_irreversible(r)
        r["irr_type"] = tcode
        r["irr_detail"] = detail
        r["has_special"] = has_special_token(r["fine"]["words"])
        irreversible.append(r)
        type_counter[tcode] += 1

        if len(typical[tcode]) < TYPICAL_PER_TYPE:
            typical[tcode].append({
                "sentence": r["sentence"],
                "coarse": r["coarse"]["words"],
                "fine": r["fine"]["words"],
                "detail": detail,
                "has_special": r["has_special"],
            })

    with open(f"{out_prefix_str}_all.jsonl", "w", encoding="utf-8") as f:
        for r in irreversible:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    with open(f"{out_prefix_str}_typical.json", "w", encoding="utf-8") as f:
        json.dump(typical, f, ensure_ascii=False, indent=2)

    with open(f"{out_prefix_str}_report.txt", "w", encoding="utf-8") as f:
        f.write(f"Total sentences: {len(sentences)}\n")
        f.write(f"Irreversible sentences: {len(irreversible)}\n")
        f.write(f"Irreversible rate: {len(irreversible)/max(len(sentences),1)*100:.2f}%\n\n")
        f.write("By type:\n")
        for tcode, cnt in type_counter.most_common():
            f.write(f"  {tcode}: {cnt}\n")
        f.write("\n" + "=" * 60 + "\n\n")
        for tcode, items in typical.items():
            f.write(f"### {tcode} ({len(items)} examples)\n")
            for it in items:
                f.write(f"Sentence: {it['sentence']}\n")
                f.write(f"  coarse: {it['coarse']}\n")
                f.write(f"  fine: {it['fine']}\n")
                f.write(f"  detail: {it['detail']}  special={it['has_special']}\n\n")
            f.write("-" * 60 + "\n")

    print("\nDone. Output files:")
    print(f"  {out_prefix_str}_all.jsonl")
    print(f"  {out_prefix_str}_typical.json")
    print(f"  {out_prefix_str}_report.txt")
    print("\nType distribution:", dict(type_counter))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()