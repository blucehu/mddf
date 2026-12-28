# -*- coding: utf-8 -*-
import logging
import pytest

from mddf.data_structures import (
    TreeNode,
    dependency_params_to_tree,
    tree_to_params,
    replace_node_with_subtree,
    merge_subtree_into_tree,
    collect_all_nodes,
    _tree_to_params_ordered,
    _ordered_params_from_tree,
)


# ---------- TreeNode / id 隔离 ----------

def test_tree_node_explicit_id_and_counter_isolation():
    r1, n1 = dependency_params_to_tree(["a", "b"], [0, 1], ["HED", "ATT"])
    r2, n2 = dependency_params_to_tree(["c", "d"], [0, 1], ["HED", "ATT"])
    ids1 = {n.node_id for n in n1}
    ids2 = {n.node_id for n in n2}
    assert ids1.isdisjoint(ids2)
    assert min(ids2) > max(ids1)

    explicit = TreeNode("x", "HED", 0, node_id=999)
    assert explicit.node_id == 999


def test_tree_node_add_remove_child():
    p = TreeNode("p", "HED", 0)
    c = TreeNode("c", "ATT", 1)
    p.add_child(c)
    assert c in p.children and c.parent is p
    p.remove_child(c)
    assert c not in p.children and c.parent is None


def test_tree_node_to_dict():
    r, nodes = dependency_params_to_tree(["a", "b"], [0, 1], ["HED", "ATT"])
    d = nodes[0].to_dict()
    assert d["word"] == "a" and d["parent_node_id"] is None
    assert d["children"][0]["word"] == "b"
    assert d["children"][0]["parent_node_id"] == nodes[0].node_id


# ---------- dependency_params_to_tree ----------

def test_dependency_params_to_tree_basic():
    roots, nodes = dependency_params_to_tree(
        ["我", "爱", "你"], [2, 0, 2], ["SBV", "HED", "VOB"]
    )
    assert len(roots) == 1 and roots[0].word == "爱"
    assert {c.word for c in roots[0].children} == {"我", "你"}
    assert nodes[0].parent is nodes[1]


@pytest.mark.parametrize(
    "words,heads,labels",
    [
        (["a", "b"], [0], ["HED", "ATT"]),
        (["a", "b"], [0, 1], ["HED"]),
        (["a", "b"], [0, 3], ["HED", "ATT"]),
        (["a", "b"], [0, -1], ["HED", "ATT"]),
        (["a", "b"], [2, 2], ["ATT", "HED"]),  # 自环
    ],
)
def test_dependency_params_to_tree_invalid_inputs(words, heads, labels):
    with pytest.raises(ValueError):
        dependency_params_to_tree(words, heads, labels)


def test_dependency_params_to_tree_multiple_roots():
    roots, nodes = dependency_params_to_tree(
        ["a", "b"], [0, 0], ["HED", "HED"]
    )
    assert len(roots) == 2


# ---------- tree_to_params / _tree_to_params_ordered ----------

def test_tree_to_params_roundtrip_no_order():
    words = ["我", "爱", "你"]
    heads = [2, 0, 2]
    labels = ["SBV", "HED", "VOB"]
    roots, _ = dependency_params_to_tree(words, heads, labels)
    w2, h2, l2, _ = tree_to_params(roots)
    assert w2 == words and h2 == heads and l2 == labels


def test_tree_to_params_with_explicit_order():
    roots, _ = dependency_params_to_tree(
        ["a", "b", "c"], [2, 0, 2], ["SBV", "HED", "VOB"]
    )
    w, h, l, _ = tree_to_params(roots, original_words_order=["b", "a", "c"])
    assert w == ["b", "a", "c"]
    assert h == [0, 1, 1]


def test_tree_to_params_empty():
    assert tree_to_params([]) == ([], [], [], [])


def test_tree_to_params_duplicate_word_order():
    roots, _ = dependency_params_to_tree(
        ["x", "x"], [0, 1], ["HED", "ATT"]
    )
    w, h, l, _ = tree_to_params(roots, original_words_order=["x", "x"])
    assert w == ["x", "x"]
    assert h == [0, 1]


def test_tree_to_params_ordered_strict_missing_word():
    roots, _ = dependency_params_to_tree(["a"], [0], ["HED"])
    with pytest.raises(ValueError):
        _tree_to_params_ordered(roots, ["a", "b"], strict=True)


def test_tree_to_params_ordered_missing_word_warns(caplog):
    roots, _ = dependency_params_to_tree(["a"], [0], ["HED"])
    with caplog.at_level(logging.WARNING):
        w, h, l, _ = _tree_to_params_ordered(roots, ["a", "b"], strict=False)
    assert any("not found" in r.message for r in caplog.records)
    assert w == ["a", ""]


# ---------- collect_all_nodes ----------

def test_collect_all_nodes():
    roots, nodes = dependency_params_to_tree(
        ["a", "b", "c"], [0, 1, 1], ["HED", "ATT", "ATT"]
    )
    collected = collect_all_nodes(roots)
    assert len(collected) == 3
    assert {n.word for n in collected} == {"a", "b", "c"}


# ---------- replace_node_with_subtree ----------

def _tree(words, heads, labels):
    return {"word": words, "head": heads, "label": labels}


def test_replace_node_with_subtree_child_transfer():
    """目标节点的子节点应转移到子树 HED 节点。"""
    main_roots, main_nodes = dependency_params_to_tree(
        ["a", "b", "c"], [2, 0, 2], ["ATT", "HED", "ATT"]
    )
    sub_roots, _ = dependency_params_to_tree(
        ["b1", "b2"], [0, 1], ["HED", "ATT"]
    )
    target = main_nodes[1]  # b
    merged_roots = replace_node_with_subtree(main_roots, sub_roots, target)
    merged_nodes = collect_all_nodes(merged_roots)
    assert {n.word for n in merged_nodes} == {"a", "b1", "b2", "c"}
    b1 = next(n for n in merged_nodes if n.word == "b1")
    a = next(n for n in merged_nodes if n.word == "a")
    c = next(n for n in merged_nodes if n.word == "c")
    assert a.parent is b1 and c.parent is b1


def test_replace_node_with_subtree_empty_subtree():
    main_roots, main_nodes = dependency_params_to_tree(["a"], [0], ["HED"])
    with pytest.raises(ValueError):
        replace_node_with_subtree(main_roots, [], main_nodes[0])


def test_replace_node_with_subtree_no_hed_fallback(caplog):
    main_roots, main_nodes = dependency_params_to_tree(
        ["a", "b"], [2, 0], ["ATT", "HED"]
    )
    sub_roots, _ = dependency_params_to_tree(
        ["b1", "b2"], [0, 1], ["ATT", "ATT"]
    )
    target = main_nodes[1]  # b
    with caplog.at_level(logging.DEBUG):
        merged_roots = replace_node_with_subtree(main_roots, sub_roots, target)
    assert any("no HED" in r.message for r in caplog.records)
    merged_nodes = collect_all_nodes(merged_roots)
    b1 = next(n for n in merged_nodes if n.word == "b1")
    a = next(n for n in merged_nodes if n.word == "a")
    assert a.parent is b1


# ---------- merge_subtree_into_tree ----------

def test_merge_subtree_into_tree_simple_split():
    main = _tree(["白素", "怒", "瞪", "双目"], [3, 3, 0, 3],
                 ["SBV", "ADV", "HED", "VOB"])
    sub = _tree(["双", "目"], [2, 0], ["ATT", "HED"])
    merged = merge_subtree_into_tree(main, sub, "双目")
    assert merged["word"] == ["白素", "怒", "瞪", "双", "目"]
    assert merged["head"] == [3, 3, 0, 5, 3]
    assert merged["label"] == ["SBV", "ADV", "HED", "ATT", "VOB"]


def test_merge_subtree_into_tree_four_char_to_two_words():
    main = _tree(["务必", "零零落落", "散乱无章"], [2, 0, 2],
                 ["ADV", "HED", "VOB"])
    sub = _tree(["零零", "落落"], [2, 0], ["ADV", "HED"])
    merged = merge_subtree_into_tree(main, sub, "零零落落")
    assert merged["word"] == ["务必", "零零", "落落", "散乱无章"]
    assert merged["head"] == [3, 3, 0, 3]
    assert merged["label"] == ["ADV", "ADV", "HED", "VOB"]


def test_merge_subtree_into_tree_target_missing():
    main = _tree(["他", "喜欢", "深度学习"], [2, 0, 2], ["SBV", "HED", "VOB"])
    sub = _tree(["深度", "学习"], [2, 0], ["ATT", "HED"])
    with pytest.raises(ValueError):
        merge_subtree_into_tree(main, sub, "不存在")

def test_merge_subtree_into_tree_duplicate_target():
    """target_word 出现多次时只替换第一个，其余同名保留，节点数守恒。"""
    main = _tree(
        ["不同", "行业", "不同", "企业", "不同", "职工"],
        [0, 1, 2, 1, 4, 1],
        ["HED", "ATT", "HED", "ATT", "HED", "ATT"],
    )
    sub = _tree(["不", "同"], [2, 0], ["ATT", "HED"])
    merged = merge_subtree_into_tree(main, sub, "不同")
    # 只展开第一个"不同" → 节点数 6 - 1 + 2 = 7
    assert len(merged["word"]) == 7
    assert merged["word"] == ["不", "同", "行业", "不同", "企业", "不同", "职工"]

# ---------- _ordered_params_from_tree ----------

def test_ordered_params_from_tree_orders_by_pos():
    a = TreeNode("a", "HED", 0)
    b = TreeNode("b", "ATT", 1)
    a.add_child(b)
    pos_map = {a.node_id: 1, b.node_id: 0}
    words, heads, labels, nodes = _ordered_params_from_tree(
        [a], ["b", "a"], pos_map
    )
    assert words == ["b", "a"]
    assert heads == [2, 0]
    assert labels == ["ATT", "HED"]


def test_ordered_params_from_tree_strict_mismatch():
    a = TreeNode("a", "HED", 0)
    with pytest.raises(ValueError):
        _ordered_params_from_tree([a], ["a", "b"])