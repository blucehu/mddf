# -*- coding: utf-8 -*-
"""
Independent S_c algorithm reversibility check.

For each sentence, build two coarse trees:
  T_c_ltp   = LTP cws+dep
  T_c_jieba = jieba segmentation + LTP dep (gen_tree_for_split)
Run one round of MDDA->MDFA on each (S_c = its own word sequence) and compare
whether the round trip is restored.

Metrics:
  ltp_round_ok       : T_c_ltp round-trip reversible
  jieba_round_ok     : T_c_jieba round-trip reversible (independent S_c reversibility)
  ltp_vs_jieba_word  : the two segmenters produce the same word sequence
"""
import json
import logging
import os

import jieba

from mddf.io_utils import split_sentences
from mddf.mdda import mdda_decompose
from mddf.mdfa import merge_tree
from mddf.backends.ltp_backend import gen_tree, gen_tree_for_split
from experiments.config import corpus_file, ltp_model

logger = logging.getLogger(__name__)


def _mdfa_dict(fine_tree, coarse_words):
    tree, lbls = merge_tree(
        fine_tree["word"], coarse_words, fine_tree["head"], fine_tree["label"]
    )
    return {
        "word": [e[0] for e in tree],
        "head": [e[1] for e in tree],
        "label": lbls,
    }


def _round_trip(coarse_tree):
    """One round of MDDA->MDFA with S_c = coarse_tree['word']."""
    fine = mdda_decompose(coarse_tree, gen_tree_for_split)
    rebuilt = _mdfa_dict(fine, list(coarse_tree["word"]))
    return rebuilt, fine


def analyze(text):
    t_ltp = gen_tree(text, model_path=ltp_model())

    jieba_words = jieba.lcut(text, cut_all=False)
    try:
        t_jieba = gen_tree_for_split(jieba_words, model_path=ltp_model())
    except ValueError as e:
        # jieba segmentation cannot be aligned by LTP dep (length mismatch)
        return {
            "sentence": text,
            "jieba_dep_failed": True,
            "jieba_dep_error": str(e),
            "n_ltp": len(t_ltp["word"]),
            "n_jieba": len(jieba_words),
        }

    ltp_rebuilt, ltp_fine = _round_trip(t_ltp)
    jieba_rebuilt, jieba_fine = _round_trip(t_jieba)

    return {
        "sentence": text,
        "jieba_dep_failed": False,
        "ltp_round_ok": ltp_rebuilt == t_ltp,
        "jieba_round_ok": jieba_rebuilt == t_jieba,
        "ltp_vs_jieba_word": t_ltp["word"] == t_jieba["word"],
        "n_ltp": len(t_ltp["word"]),
        "n_jieba": len(t_jieba["word"]),
        "n_ltp_fine": len(ltp_fine["word"]),
        "n_jieba_fine": len(jieba_fine["word"]),
    }


def summarize(results):
    total = len(results)
    failed_dep = [r for r in results if r.get("jieba_dep_failed")]
    ok_results = [r for r in results if not r.get("jieba_dep_failed")]

    def rate(items, key):
        return sum(1 for r in items if r.get(key)) / len(items) if items else 0

    return {
        "total": total,
        "jieba_dep_failed": len(failed_dep),
        "jieba_dep_failed_rate": len(failed_dep) / total if total else 0,
        "valid_total": len(ok_results),
        "ltp_round_ok": sum(1 for r in ok_results if r.get("ltp_round_ok")),
        "ltp_round_rate": rate(ok_results, "ltp_round_ok"),
        "jieba_round_ok": sum(1 for r in ok_results if r.get("jieba_round_ok")),
        "jieba_round_rate": rate(ok_results, "jieba_round_ok"),
        "ltp_vs_jieba_word": sum(1 for r in ok_results if r.get("ltp_vs_jieba_word")),
        "ltp_vs_jieba_word_rate": rate(ok_results, "ltp_vs_jieba_word"),
    }


def main():
    logging.basicConfig(level=logging.INFO)
    with open(corpus_file(), "r", encoding="utf-8") as f:
        content = f.read()
    sents = split_sentences(content, keep_quotes=True)

    max_sent = int(os.environ.get("MDDF_MAX_SENTENCES", "0"))
    if max_sent > 0:
        sents = sents[:max_sent]

    print(f"Total sentences: {len(sents)}")
    results = []
    failed_sents = []
    from tqdm import tqdm
    for sent in tqdm(sents, desc="Independent S_c check", unit="sent"):
        try:
            results.append(analyze(sent))
        except Exception as e:
            logger.warning("Error: %s: %s", type(e).__name__, e)
            failed_sents.append(sent)
    # write failed sentences to file for diagnosis
    with open("experiments/data/failed_sents.txt", "w", encoding="utf-8") as f:
        for s in failed_sents:
            f.write(s + "\n")
    print(f"Failed sentences: {len(failed_sents)}, written to experiments/data/failed_sents.txt")
    print(json.dumps(summarize(results), indent=4, ensure_ascii=False))


if __name__ == "__main__":
    main()