# -*- coding: utf-8 -*-
"""
Dependency tree data structures and tree <-> parameter-structure conversion.

Public API (pure data structures, no model/corpus dependency):
    TreeNode
    dependency_params_to_tree(words, heads, labels)
    tree_to_params(root_nodes, original_words_order=None)
    replace_node_with_subtree(main_root_nodes, sub_root_nodes, target_node)
    merge_subtree_into_tree(main_tree, sub_tree, target_word)
    collect_all_nodes(root_nodes)

Internal:
    _tree_to_params_ordered(root_nodes, word_order)
    _ordered_params_from_tree(root_nodes, word_order, pos_map=None, strict=True)

node_id allocation: module-level itertools.count(), not a class-level mutable
counter, so ids from different dependency_params_to_tree calls never collide.
`pos` is no longer stored on TreeNode; merge_subtree_into_tree passes a local
dict {node_id: pos} to _ordered_params_from_tree to avoid stale positions.
"""

import logging
from itertools import count

logger = logging.getLogger(__name__)

_NODE_ID_COUNTER = count(1)


def _next_node_id():
    return next(_NODE_ID_COUNTER)


class TreeNode:
    """A node in a dependency tree."""

    def __init__(self, word, label, index, node_id=None):
        self.word = word
        self.label = label
        self.index = index  # position in the original words
        self.children = []
        self.parent = None
        self.node_id = node_id if node_id is not None else _next_node_id()

    def add_child(self, child):
        """Append a child node."""
        child.parent = self
        self.children.append(child)

    def remove_child(self, child):
        """Remove a child node."""
        if child in self.children:
            self.children.remove(child)
            child.parent = None

    def to_dict(self):
        return {
            "node_id": self.node_id,
            "word": self.word,
            "label": self.label,
            "index": self.index,
            "children": [c.to_dict() for c in self.children],
            "parent_node_id": self.parent.node_id if self.parent else None,
        }

    def __repr__(self):
        return (
            f"TreeNode(id={self.node_id}, word={self.word}, "
            f"label={self.label}, index={self.index})"
        )


def dependency_params_to_tree(words, heads, labels):
    """
    Convert a dependency tree parameter structure into a TreeNode structure.

    Args:
        words: list of tokens
        heads: 1-based head indices (0 = ROOT)
        labels: dependency labels

    Returns:
        (root_nodes, nodes) tuple
    """
    if not (len(words) == len(heads) == len(labels)):
        raise ValueError("words, heads, labels must have the same length")

    nodes = [TreeNode(words[i], labels[i], i) for i in range(len(words))]

    for i, head in enumerate(heads):
        if head == 0:
            continue
        parent_index = head - 1
        if parent_index < 0 or parent_index >= len(nodes):
            raise ValueError(f"Invalid head index: {head} at position {i}")
        if parent_index == i:
            raise ValueError(f"Node {i} head cannot point to itself")
        nodes[parent_index].add_child(nodes[i])

    root_nodes = [node for node in nodes if node.parent is None]
    return root_nodes, nodes


def replace_node_with_subtree(main_root_nodes, sub_root_nodes, target_node):
    """
    Replace target_node with a subtree in the tree structure.

    The HED node of the subtree inherits the target node's label and parent;
    children of the target node are moved to the HED node; the other root nodes
    of the subtree are attached under the HED node. If no HED node exists, fall
    back to the first root node and log a warning.

    Args:
        main_root_nodes: root nodes of the main tree
        sub_root_nodes: root nodes of the subtree
        target_node: TreeNode to be replaced

    Returns:
        updated root node list of the main tree
    """
    if not sub_root_nodes:
        raise ValueError("Subtree has no root node")

    sub_hed_node = None
    for root in sub_root_nodes:
        if root.label == "HED":
            sub_hed_node = root
            break
    if sub_hed_node is None:
        logger.debug(
            "Subtree has no HED label; fall back to the first root node (word=%s)",
            sub_root_nodes[0].word,
        )
        sub_hed_node = sub_root_nodes[0]

    sub_other_node = None
    for root in sub_root_nodes:
        if root is not sub_hed_node:
            sub_other_node = root
            break
    if sub_other_node is None and sub_hed_node.children:
        sub_other_node = sub_hed_node.children[0]

    target_parent = target_node.parent
    target_label = target_node.label

    if sub_other_node is not None and sub_other_node.parent is not None:
        sub_other_node.parent.remove_child(sub_other_node)

    if target_parent is not None:
        target_parent.remove_child(target_node)
        target_parent.add_child(sub_hed_node)
    else:
        new_root_nodes = [r for r in main_root_nodes if r is not target_node]
        new_root_nodes.append(sub_hed_node)
        main_root_nodes = new_root_nodes

    sub_hed_node.label = target_label

    for child in list(target_node.children):
        target_node.remove_child(child)
        sub_hed_node.add_child(child)

    if sub_other_node is not None:
        sub_hed_node.add_child(sub_other_node)

    return main_root_nodes


def collect_all_nodes(root_nodes):
    """Collect all TreeNode objects reachable from root_nodes (depth-first)."""
    all_nodes = []

    def collect(node):
        all_nodes.append(node)
        for child in node.children:
            collect(child)

    for root in root_nodes:
        collect(root)

    return all_nodes


def _tree_to_params_ordered(root_nodes, word_order, strict=False):
    """
    Build a dependency tree parameter structure from a tree in a given word order
    (internal core).

    Args:
        root_nodes: root nodes of the tree
        word_order: word sequence anchor for the final words order
        strict: raise ValueError if a word is missing (default False -> logger.warning)

    Returns:
        (words, heads, labels, nodes) tuple
    """
    if not root_nodes or not word_order:
        return [], [], [], []

    all_nodes = collect_all_nodes(root_nodes)
    id_to_node = {node.node_id: node for node in all_nodes}

    word_to_node_ids = {}
    for node in all_nodes:
        word_to_node_ids.setdefault(node.word, []).append(node.node_id)

    nodes = []
    used_counts = {}
    for word in word_order:
        if word in word_to_node_ids:
            cnt = used_counts.get(word, 0)
            node_ids = word_to_node_ids[word]
            if cnt < len(node_ids):
                nodes.append(id_to_node[node_ids[cnt]])
                used_counts[word] = cnt + 1
            else:
                nodes.append(id_to_node[node_ids[0]])
        else:
            msg = f"Word '{word}' in word_order not found in the tree"
            if strict:
                raise ValueError(msg)
            logger.warning(msg)
            nodes.append(None)

    words = [node.word if node else "" for node in nodes]
    labels = [node.label if node else "" for node in nodes]

    node_to_index = {}
    for i, node in enumerate(nodes):
        if node is not None:
            node_to_index[node.node_id] = i + 1

    heads = []
    for node in nodes:
        if node is None:
            heads.append(0)
            continue
        parent = node.parent
        if parent is None:
            heads.append(0)
        else:
            heads.append(node_to_index.get(parent.node_id, 0))

    return words, heads, labels, nodes


def tree_to_params(root_nodes, original_words_order=None):
    """
    Convert a tree structure back into a dependency tree parameter structure.

    Args:
        root_nodes: root nodes of the tree
        original_words_order: optional explicit word order; when None, sort by node.index

    Returns:
        (words, heads, labels, nodes) tuple
    """
    if not root_nodes:
        return [], [], [], []

    all_nodes = collect_all_nodes(root_nodes)
    if original_words_order is None:
        word_order = [n.word for n in sorted(all_nodes, key=lambda n: n.index)]
    else:
        word_order = list(original_words_order)

    return _tree_to_params_ordered(root_nodes, word_order)


def merge_subtree_into_tree(main_tree, sub_tree, target_word):
    """
    Merge sub_tree into main_tree, replacing the node matching target_word.

    When target_word occurs multiple times in main_tree, only the first occurrence
    is replaced (consistent with replace_node_with_subtree); other occurrences are
    kept. replaced_words expands only the replaced occurrence.

    Returns:
        dict: {'word', 'head', 'label', 'nodes'}
    """
    main_root_nodes, main_nodes = dependency_params_to_tree(
        main_tree["word"], main_tree["head"], main_tree["label"]
    )
    sub_root_nodes, sub_nodes = dependency_params_to_tree(
        sub_tree["word"], sub_tree["head"], sub_tree["label"]
    )

    target_node = None
    for node in main_nodes:
        if node.word == target_word:
            target_node = node
            break
    if target_node is None:
        raise ValueError(f"Target word '{target_word}' not found in the main tree")

    first_target_idx = main_tree["word"].index(target_word)

    word_to_nodes = {}
    for n in main_nodes:
        word_to_nodes.setdefault(n.word, []).append(n)
    # Remove the node to be replaced so later duplicate target_words do not pick it
    word_to_nodes[target_word].remove(target_node)

    replaced_words = []
    used = {}
    pos_map = {}
    pos = 0
    for idx, w in enumerate(main_tree["word"]):
        if w == target_word and idx == first_target_idx:
            for k, sub_w in enumerate(sub_tree["word"]):
                replaced_words.append(sub_w)
                pos_map[sub_nodes[k].node_id] = pos
                pos += 1
        else:
            replaced_words.append(w)
            cnt = used.get(w, 0)
            node = word_to_nodes[w][cnt]
            used[w] = cnt + 1
            pos_map[node.node_id] = pos
            pos += 1

    merged_root_nodes = replace_node_with_subtree(
        main_root_nodes, sub_root_nodes, target_node
    )
    merged_words, merged_heads, merged_labels, merged_nodes = _ordered_params_from_tree(
        merged_root_nodes, replaced_words, pos_map
    )
    return {
        "word": merged_words,
        "head": merged_heads,
        "label": merged_labels,
        "nodes": merged_nodes,
    }


def _ordered_params_from_tree(root_nodes, word_order, pos_map=None, strict=True):
    """
    Build (words, heads, labels, nodes) sorted by positions recorded in pos_map.

    pos_map: {node_id: pos}; falls back to node.index when missing.
    strict: raise ValueError when the node count != len(word_order).
    """
    all_nodes = collect_all_nodes(root_nodes)
    if len(all_nodes) != len(word_order):
        msg = f"Node count {len(all_nodes)} != word_order {len(word_order)}"
        if strict:
            raise ValueError(msg)
        logger.warning(msg)
    pos_map = pos_map or {}
    nodes = sorted(
        all_nodes,
        key=lambda n: pos_map.get(n.node_id, n.index),
    )

    node_to_index = {n.node_id: i + 1 for i, n in enumerate(nodes)}
    words = [n.word for n in nodes]
    labels = [n.label for n in nodes]
    heads = []
    for n in nodes:
        if n.parent is None:
            heads.append(0)
        else:
            heads.append(node_to_index.get(n.parent.node_id, 0))
    return words, heads, labels, nodes