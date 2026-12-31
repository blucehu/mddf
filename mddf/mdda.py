# -*- coding: utf-8 -*-
"""
MDDA (Multi-granularity Dependency-tree Decomposition Algorithm) pure algorithm.

Coarse-grained dependency tree -> fine-grained dependency tree
(iterative binary splitting + head-inheritance embedding).

Public API:
    find_compose(text, candidates=None, force=False)
    mdda_decompose(coarse_tree, tree_generator, max_depth=5)

No LTP / HanLP dependency: subtree generation is injected via the
`tree_generator` callback; the algorithm package does not import model
libraries. If `tree_generator` is None, an error is raised; callers
(backends/ltp_backend.py or tests) provide it.
"""

from mddf.data_structures import merge_subtree_into_tree


def find_compose(text, candidates=None, force=False):
    """
    Make a binary splitting decision for a compound word `text`.

    Rules (by priority):
    1. Both subwords are in candidates and concatenate to the original word
       -> pick the one with minimal length difference (tie: longer w1).
    2. Boundary subword at the start/end is completed into a binary pair
       -> pick the one with the shortest suffix.
    3. If none of the above -> force=True splits into single characters;
       force=False returns [text].

    An empty candidate set also goes to rule 3 (force semantics = force
    splitting into single characters).

    Args:
        text: word to split
        candidates: set of candidate subwords; when None, use the union of
            jieba multi-granularity segmentations
        force: whether to force splitting into single characters when no
            candidate split exists

    Returns:
        list[str]: split result (length 1 means no split)
    """
    if candidates is None:
        import jieba
        fine_cut = jieba.lcut(text, cut_all=True)
        coarse_cut = jieba.lcut(text, cut_all=False)
        search_cut = jieba.lcut_for_search(text)
        candidates = set(fine_cut + coarse_cut + search_cut)

    all_candidates = {
        w for w in candidates
        if 0 < len(w) < len(text)
    }

    if all_candidates:
        # Rule 1: both subwords are in the candidate set
        pairs = []
        for w1 in all_candidates:
            for w2 in all_candidates:
                if w1 + w2 == text:
                    pairs.append([w1, w2])
        if pairs:
            pairs.sort(
                key=lambda x: (abs(len(x[0]) - len(x[1])), -len(x[0]), x[0])
            )
            return pairs[0]

        # Rule 2: complete a boundary subword into a binary pair
        boundary_pairs = []
        for word in all_candidates:
            if text.startswith(word):
                rest = text[len(word):]
                if rest:
                    boundary_pairs.append([word, rest])
            elif text.endswith(word):
                prefix = text[:-len(word)]
                if prefix:
                    boundary_pairs.append([prefix, word])
        if boundary_pairs:
            boundary_pairs.sort(key=lambda x: len(x[1]))
            return boundary_pairs[0]

    # Rule 3: force -> split into single characters
    if force:
        return list(text)
    return [text]


def mdda_decompose(coarse_tree, tree_generator, max_depth=10, force=False):
    """
    MDDA main loop: iteratively split compound words in a coarse-grained
    dependency tree.

    Args:
        coarse_tree: dict {'word', 'head', 'label'}, initial coarse tree
        tree_generator: callback with signature
            tree_generator(word_split) -> dict, used to generate the dependency
            subtree of the split subwords (injected by a backend such as
            LTP/HanLP)
        max_depth: maximum number of split iterations (default 10; use a larger
            value for long sentences or None for unlimited)
        force: passed to find_compose; when True, words that cannot be split by
            candidates or boundary completion are force-split into single
            characters (default False)

    Returns:
        dict {'word', 'head', 'label'}, fine-grained tree
    """
    if tree_generator is None:
        raise ValueError("tree_generator cannot be None; a subtree generator callback is required")

    current_tree = dict(coarse_tree)
    depth = 0

    while depth < max_depth:
        changed = False
        words = list(current_tree["word"])

        for word in words:
            if len(word) <= 1:
                continue

            word_split = find_compose(word, force=force)
            if len(word_split) <= 1:
                continue

            # Guard against splitting into [text, text]
            if word_split[0] == word and word_split[1] == word:
                continue
            # Guard against a split that contains the original word
            if word_split[0] == word or word_split[1] == word:
                continue
            # Ensure both subwords are strictly shorter
            if len(word_split[0]) >= len(word) or len(word_split[1]) >= len(word):
                continue

            sub_tree = tree_generator(word_split)
            current_tree = merge_subtree_into_tree(
                current_tree, sub_tree, word
            )
            changed = True
            break  # split one word per iteration, restart with the latest tree

        if not changed:
            break
        depth += 1

    return current_tree