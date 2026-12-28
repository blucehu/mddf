# -*- coding: utf-8 -*-
"""
MDFA (Multi-granularity Dependency-tree Fusion Algorithm) pure functions.

Fine-grained dependency tree -> coarse-grained dependency tree
(given a target coarse segmentation S_c).

Public API:
    merge_tree(words_fine, words_coarse, heads, labels)
    merge_tree_dict(words_fine, words_coarse, heads, labels)
    merge_adjacent_tuples(a, b)
    a2b(a, b, i)
    b2a(a, b, i, j=0)
    deep_i(c, i)

No HanLP / LTP dependency; the Classical Chinese entry point
(init_hanlp + MDFA) lives in backends/hanlp_backend.py.
"""


def _validate_heads(heads, n):
    """Validate heads: length, range, and no self-loops."""
    if len(heads) != n:
        raise ValueError(f"heads length {len(heads)} != words length {n}")
    for i, h in enumerate(heads):
        if not (0 <= h <= n):
            raise ValueError(f"Invalid head index: {h} at position {i}")
        if h == i + 1:
            raise ValueError(f"Node {i} head cannot point to itself")


def deep_i(c, i):
    """
    Compute the depth from element i to ROOT in the list tree c
    (iterative, with cycle detection).

    c: [(word, parent_idx), ...], parent_idx is 1-based; 0 means ROOT.
    Returns: depth (a node directly attached to ROOT has depth 1).
    """
    if i < 0 or i >= len(c):
        raise IndexError("Index out of range")
    depth = 1
    cur = i
    visited = {i}
    while True:
        _, parent_idx = c[cur]
        if parent_idx == 0:
            return depth
        nxt = parent_idx - 1
        if nxt in visited:
            raise ValueError(f"Cycle detected: dependency chain of node {i} forms a cycle")
        visited.add(nxt)
        cur = nxt
        depth += 1


def a2b(a, b, i):
    """
    Find the position of the i-th element of a in b.

    Returns: k (if it is a tuple in b) or (k, l) (if it is inside a sublist of b).
    """
    current_pos = 0
    for k, elem in enumerate(b):
        if isinstance(elem, tuple):
            if current_pos == i:
                return k
            current_pos += 1
        else:
            if i in range(current_pos, current_pos + len(elem)):
                l = i - current_pos
                return (k, l)
            current_pos += len(elem)
    raise IndexError(f"Index {i} of a out of range")


def b2a(a, b, i, j=0):
    """
    Find the index in a of an element of b.

    i: index in b; j: index inside the sublist if b[i] is a sublist.
    """
    current_pos = 0
    for k, elem in enumerate(b):
        if k == i:
            if isinstance(elem, tuple):
                if j != 0:
                    raise ValueError("j must be 0 because b[i] is a tuple")
                return current_pos
            else:
                if j >= len(elem):
                    raise IndexError(f"Sublist index {j} out of range")
                return current_pos + j
        else:
            if isinstance(elem, tuple):
                current_pos += 1
            else:
                current_pos += len(elem)
    raise IndexError(f"Index {i} of b out of range")


def merge_adjacent_tuples(a, b):
    """
    Group the fine-grained tuple sequence a according to the coarse word
    sequence b.

    a: [(word, parent_idx), ...]
    b: [coarse_word, ...]
    Returns: grouped list (atomic tuples / compound sublists).
    """
    result = []
    i = 0
    n = len(a)
    b_index = 0
    m = len(b)

    while i < n and b_index < m:
        s = b[b_index]
        matched = False
        for length in range(1, n - i + 1):
            combined_word = "".join([a[i + k][0] for k in range(length)])
            if combined_word == s:
                if length == 1:
                    result.append(a[i])
                else:
                    result.append(a[i:i + length])
                i += length
                b_index += 1
                matched = True
                break

        if not matched:
            # NOTE: this branch skips the unmatched coarse word (b_index += 1),
            # which may cause later B_COARSE_MISMATCH; behavior kept for now,
            # to be evaluated at Step 6.
            result.append(a[i])
            i += 1
            b_index += 1

    while i < n:
        result.append(a[i])
        i += 1

    return result


def merge_tree(words_fine, words_coarse, heads, labels):
    """
    MDFA main entry: fine-grained word sequence + coarse segmentation
    -> coarse-grained dependency tree.

    Example:
        words_fine  = ["国有","企业","工资","决定","机制","改革"]
        words_coarse= ["国有企业","工资","决定","机制改革"]
        heads       = [2, 3, 4, 0, 6, 4]
        labels      = ["ATT","ATT","ATT","HED","ATT","VOB"]
        -> ([('国有企业', 2), ('工资', 3), ('决定', 0), ('机制改革', 3)],
            ['ATT', 'ATT', 'HED', 'VOB'])

    Returns:
        (tree, lbls), tree is [(word, head), ...], head is 1-based, 0 means ROOT.
    """
    n = len(words_fine)
    if len(heads) != n or len(labels) != n:
        raise ValueError("words_fine / heads / labels must have the same length")
    _validate_heads(heads, n)

    zip_fine = list(zip(words_fine, heads))
    mg = merge_adjacent_tuples(zip_fine, words_coarse)

    tree = []
    lbls = []
    for i, ele in enumerate(mg):
        if isinstance(ele, tuple):
            if ele[1] == 0:
                tree.append(ele)
            else:
                pos = a2b(zip_fine, mg, ele[1] - 1)
                pos = pos if isinstance(pos, int) else pos[0]
                tree.append((ele[0], pos + 1))
            lbls.append(labels[b2a(zip_fine, mg, i)])
            continue

        # Compound unit: choose the shallowest fine-grained node as representative head
        min_index = 0
        min_deep = None
        a_index = None
        for j, tpl in enumerate(ele):
            a_tmp = b2a(zip_fine, mg, i, j)
            deep = deep_i(zip_fine, a_tmp)
            if min_deep is None or deep < min_deep:
                min_index = j
                min_deep = deep
                a_index = a_tmp

        text = "".join([t[0] for t in ele])
        parent_i = mg[i][min_index][1]
        if parent_i == 0:
            tree.append((text, 0))
        else:
            pos = a2b(zip_fine, mg, parent_i - 1)
            pos = pos if isinstance(pos, int) else pos[0]
            tree.append((text, pos + 1))
        lbls.append(labels[a_index])

    return tree, lbls


def merge_tree_dict(words_fine, words_coarse, heads, labels):
    """Dict wrapper for merge_tree, for interoperability with data_structures dicts."""
    tree, lbls = merge_tree(words_fine, words_coarse, heads, labels)
    return {
        "word": [w for w, _ in tree],
        "head": [h for _, h in tree],
        "label": lbls,
    }