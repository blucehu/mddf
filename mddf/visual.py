# -*- coding: utf-8 -*-
"""
Dependency tree visualization and validation (pure functions, no model dependency).

Public API:
    validate_tree(words, heads)
    print_text_tree(words, heads, labels, sentence)
    print_tree(tree)
"""


def validate_tree(words, heads):
    """Validate a dependency tree; raise ValueError if invalid."""
    n = len(words)
    if len(heads) != n:
        raise ValueError(f"words length {n} != heads length {len(heads)}")

    for i, head_idx in enumerate(heads):
        if head_idx != 0 and (head_idx < 1 or head_idx > n):
            raise ValueError(f"head={head_idx} at index {i + 1} out of range (1~{n})")

    for i in range(n):
        node = i + 1
        seen = set()
        while node != 0:
            if node in seen:
                raise ValueError(f"Cyclic dependency: node {node} forms a loop")
            seen.add(node)
            node = heads[node - 1]


def print_text_tree(words, heads, labels, sentence):
    """Print a dependency tree in text form."""
    validate_tree(words, heads)

    print(f"\nSentence: {sentence}")
    print("Text tree structure:")

    children_map = {}
    for i, head_idx in enumerate(heads):
        children_map.setdefault(head_idx, []).append(i + 1)

    def print_subtree(node_id, level=0, prefix=""):
        if node_id == 0:
            for i, child in enumerate(children_map.get(node_id, [])):
                is_last = i == len(children_map.get(node_id, [])) - 1
                new_prefix = "└── " if is_last else "├── "
                print_subtree(child, level, new_prefix)
            return

        word = words[node_id - 1]
        rel_label = ""
        for i, head_idx in enumerate(heads):
            if i + 1 == node_id:
                rel_label = labels[i]
                break

        node_display = f"{word} ({rel_label})"

        if level == 0:
            print(f"{prefix}{node_display}")
        else:
            indent = "    " * (level - 1)
            connector = "└── " if prefix.startswith("└") else "├── "
            print(f"{indent}{connector}{node_display}")

        if node_id in children_map:
            children = children_map[node_id]
            for i, child in enumerate(children):
                is_last = i == len(children) - 1
                new_prefix = "└── " if is_last else "├── "
                print_subtree(child, level + 1, new_prefix)

    root_children = children_map.get(0, [])
    if root_children:
        if len(root_children) == 1:
            print_subtree(root_children[0])
        else:
            print("ROOT")
            for i, child in enumerate(root_children):
                is_last = i == len(root_children) - 1
                prefix = "└── " if is_last else "├── "
                print_subtree(child, 1, prefix)


def print_tree(tree):
    """Print a dict-form dependency tree {'word', 'head', 'label'}."""
    print_text_tree(
        tree["word"], tree["head"], tree["label"], "".join(tree["word"])
    )