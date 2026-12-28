# -*- coding: utf-8 -*-
"""
mddf: Bidirectional Multi-Granularity Dependency Tree Conversion for Chinese.

Algorithm package (no model/corpus dependency):
    data_structures: tree <-> params conversion, subtree replacement
    mdfa: fine -> coarse merging (MDFA)
    mdda: coarse -> fine decomposition (MDDA)
    visual: tree visualization / validation
    io_utils: sentence splitting
"""

from mddf.data_structures import (
    TreeNode,
    dependency_params_to_tree,
    tree_to_params,
    replace_node_with_subtree,
    merge_subtree_into_tree,
    collect_all_nodes,
)
from mddf.mdfa import (
    merge_tree,
    merge_tree_dict,
    merge_adjacent_tuples,
    a2b,
    b2a,
    deep_i,
)
from mddf.mdda import (
    find_compose,
    mdda_decompose,
)
from mddf.visual import (
    validate_tree,
    print_text_tree,
    print_tree,
)
from mddf.io_utils import (
    split_sentences,
    is_quote_independent,
)

__all__ = [
    "TreeNode",
    "dependency_params_to_tree",
    "tree_to_params",
    "replace_node_with_subtree",
    "merge_subtree_into_tree",
    "collect_all_nodes",
    "merge_tree",
    "merge_tree_dict",
    "merge_adjacent_tuples",
    "a2b",
    "b2a",
    "deep_i",
    "find_compose",
    "mdda_decompose",
    "validate_tree",
    "print_text_tree",
    "print_tree",
    "split_sentences",
    "is_quote_independent",
]