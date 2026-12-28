# -*- coding: utf-8 -*-
"""
Run the independent S_c verification on every corpus (statistics per corpus).

Usage:
    python -m experiments.run_all_corpora
    set MDDF_MAX_SENTENCES=500
    python -m experiments.run_all_corpora

Output:
    experiments/data/independent_sc_all.json  (per-corpus stats)
"""
import json
import logging
import os

from mddf.io_utils import split_sentences
from experiments.config import CORPUS_FILES, corpus_file, out_prefix
from experiments.independent_sc_check import analyze, summarize

logger = logging.getLogger(__name__)


def main():
    logging.basicConfig(level=logging.INFO)
    max_sent = int(os.environ.get("MDDF_MAX_SENTENCES", "0"))
    all_stats = {}

    for name in CORPUS_FILES:
        path = corpus_file(name)
        if not os.path.exists(path):
            logger.warning("[%s] Corpus file not found, skipped: %s", name, path)
            all_stats[name] = {"error": f"File not found: {path}"}
            continue
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        sents = split_sentences(content, keep_quotes=True)
        if max_sent > 0:
            sents = sents[:max_sent]
        print(f"\n===== [{name}] {len(sents)} sentences ({path}) =====")

        results = []
        for sent in sents:
            try:
                results.append(analyze(sent))
            except Exception as e:
                logger.warning("[%s] Error: %s: %s", name, type(e).__name__, e)
        stats = summarize(results)
        stats["corpus"] = name
        stats["corpus_file"] = path
        all_stats[name] = stats
        print(json.dumps(stats, indent=4, ensure_ascii=False))

    suffix = f"_{max_sent}" if max_sent > 0 else "_full"
    out_path = os.path.join("experiments", "data", f"independent_sc_all{suffix}.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_stats, f, ensure_ascii=False, indent=2)
    print(f"\nWritten to {out_path}")


if __name__ == "__main__":
    main()