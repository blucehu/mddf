# -*- coding: utf-8 -*-
"""
Bidirectional conversion reversibility check (migrated from count_reversible.py).

analyze_sentence: run two rounds of MDDA->MDFA on a single sentence and compare
whether the two coarse trees are identical.
analyze_corpus:   batch statistics of reversibility rate and granularity distribution.

The `verbose` argument is deprecated: debug output uses logger.debug and is
controlled by logging level (logging.basicConfig(level=logging.DEBUG)).
"""

import os
from experiments.config import ltp_model
os.environ.setdefault("MDDF_LTP_HOME", ltp_model())

import json
import logging

import jieba

from mddf.io_utils import split_sentences
from mddf.mdda import mdda_decompose
from mddf.mdfa import merge_tree
from mddf.backends.ltp_backend import gen_tree, gen_tree_for_split

logger = logging.getLogger(__name__)


def get_candidates(text, coarse_words_origin=None):
    """Get the candidate word set. coarse_words_origin is merged in so that words
    known to LTP but missing from jieba are not lost."""
    fine_cut = jieba.lcut(text, cut_all=True)
    coarse_cut = jieba.lcut(text, cut_all=False)
    search_cut = jieba.lcut_for_search(text)

    all_candidates = set(fine_cut + coarse_cut + search_cut)
    if coarse_words_origin:
        all_candidates |= set(coarse_words_origin)
    all_candidates = {w for w in all_candidates if 0 < len(w) < len(text)}
    return all_candidates


def get_coarse_words(fine_words, all_candidates, coarse_words_origin=None):
    """Rebuild the coarse segmentation from the fine-grained word sequence.

    Prefer position-by-position alignment with the original coarse words;
    fall back to greedy longest matching when alignment fails.
    """
    if coarse_words_origin:
        coarse_words = []
        i = 0
        ok = True
        for c in coarse_words_origin:
            acc = ""
            while i < len(fine_words) and len(acc) < len(c):
                acc += fine_words[i]
                i += 1
            if acc != c:
                ok = False
                break
            coarse_words.append(c)
        if ok and i == len(fine_words):
            return coarse_words

    coarse_words = []
    i = 0
    n = len(fine_words)
    while i < n:
        matched = False
        for length in range(n - i, 0, -1):
            candidate = "".join(fine_words[i:i + length])
            if candidate in all_candidates:
                coarse_words.append(candidate)
                i += length
                matched = True
                break
        if not matched:
            coarse_words.append(fine_words[i])
            i += 1
    return coarse_words


def get_original_coarse_words(text):
    """Get the original coarse words (LTP cws result)."""
    coarse_tree = gen_tree(text)
    return list(coarse_tree["word"])


def analyze_sentence(text, verbose=False):
    """
    Analyze a single sentence and return detailed results.

    verbose: deprecated; debug output uses logger.debug.
    """
    logger.debug("Analyzing sentence: %s", text)

    # 1. MDDA decomposition (coarse -> fine)
    fine_tree = mdda_decompose(gen_tree(text), gen_tree_for_split)
    logger.debug("Fine word count: %d", len(fine_tree["word"]))
    logger.debug("Fine word list: %s", fine_tree["word"])

    # 1.5 original coarse words (target for restoration)
    coarse_origin = get_original_coarse_words(text)
    logger.debug("Original coarse words: %s", coarse_origin)

    # 2. candidates + rebuilt coarse words
    all_candidates = get_candidates(text, coarse_origin)
    coarse_words = get_coarse_words(fine_tree["word"], all_candidates, coarse_origin)
    logger.debug("Candidate count: %d", len(all_candidates))
    logger.debug("Rebuilt coarse words: %s", coarse_words)

    # 3. MDFA merge
    coarse_tree = merge_tree(
        fine_tree["word"], coarse_words, fine_tree["head"], fine_tree["label"]
    )
    coarse_tree_dict = {
        "word": [e[0] for e in coarse_tree[0]],
        "head": [e[1] for e in coarse_tree[0]],
        "label": coarse_tree[1],
    }
    logger.debug("Coarse word count: %d", len(coarse_tree_dict["word"]))
    logger.debug("Coarse word list: %s", coarse_tree_dict["word"])

    # 4. decompose and merge again to verify reversibility
    fine_tree2 = mdda_decompose(coarse_tree_dict, gen_tree_for_split)
    logger.debug("Second fine word count: %d", len(fine_tree2["word"]))

    coarse_tree2 = merge_tree(
        fine_tree2["word"], coarse_words, fine_tree2["head"], fine_tree2["label"]
    )
    coarse_tree2_dict = {
        "word": [e[0] for e in coarse_tree2[0]],
        "head": [e[1] for e in coarse_tree2[0]],
        "label": coarse_tree2[1],
    }
    logger.debug("Second coarse word list: %s", coarse_tree2_dict["word"])

    reversible = (coarse_tree_dict == coarse_tree2_dict)
    logger.debug("Reversible: %s", reversible)

    return {
        "sentence": text,
        "reversible": reversible,
        "coarse": {
            "words": coarse_tree_dict["word"],
            "token_count": len(coarse_tree_dict["word"]),
            "type_count": len(set(coarse_tree_dict["word"])),
        },
        "fine": {
            "words": fine_tree["word"],
            "token_count": len(fine_tree["word"]),
            "type_count": len(set(fine_tree["word"])),
        },
    }


def analyze_corpus(sentences, verbose=False, show_progress=True):
    """Batch-analyze a corpus and compute reversibility and granularity statistics."""
    from tqdm import tqdm

    results = []
    all_coarse_words = []
    all_fine_words = []
    all_reversible = []
    failed_count = 0

    iterator = tqdm(sentences, desc="Processing sentences", unit="sent") if show_progress else sentences

    for sent in iterator:
        try:
            result = analyze_sentence(sent, verbose=False)
            results.append(result)
            all_coarse_words.extend(result["coarse"]["words"])
            all_fine_words.extend(result["fine"]["words"])
            all_reversible.append(result["reversible"])
        except Exception as e:
            logger.debug("Error: %s", e)
            failed_count += 1
            results.append({
                "sentence": sent,
                "error": str(e),
                "reversible": False,
                "coarse": {"words": [], "token_count": 0, "type_count": 0},
                "fine": {"words": [], "token_count": 0, "type_count": 0},
            })
            all_reversible.append(False)

    total = len(sentences)
    rev_count = sum(all_reversible)
    rev_rate = rev_count / total if total > 0 else 0

    doc_stats = {
        "total_sentences": total,
        "failed_count": failed_count,
        "reversible_count": rev_count,
        "reversible_rate": rev_rate,
        "coarse": {
            "token_count": len(all_coarse_words),
            "type_count": len(set(all_coarse_words)),
        },
        "fine": {
            "token_count": len(all_fine_words),
            "type_count": len(set(all_fine_words)),
        },
    }
    return {"results": results, "stats": doc_stats}


if __name__ == "__main__":
    import os
    from experiments.config import corpus_file

    logging.basicConfig(level=logging.INFO)
    with open(corpus_file(), "r", encoding="utf-8") as f:
        content = f.read()
    sents = split_sentences(content, keep_quotes=True)

    max_sent = int(os.environ.get("MDDF_MAX_SENTENCES", "0"))
    if max_sent > 0:
        sents = sents[:max_sent]

    print(f"Total sentences: {len(sents)}")
    output = analyze_corpus(sents, verbose=False, show_progress=True)
    print(json.dumps(output["stats"], indent=4, ensure_ascii=False))