# -*- coding: utf-8 -*-
import pytest

from mddf.mdfa import (
    merge_tree,
    merge_tree_dict,
    merge_adjacent_tuples,
    a2b,
    b2a,
    deep_i,
)


# ---------- merge_tree 黄金用例 ----------

def test_merge_tree_classical_golden():
    tree, lbls = merge_tree(
        ["凡", "出", "师", "征", "讨"],
        ["凡", "出师", "征讨"],
        [2, 0, 2, 2, 4],
        ["advmod", "root", "obj", "parataxis", "flat:vv"],
    )
    assert tree == [("凡", 2), ("出师", 0), ("征讨", 2)]
    assert lbls == ["advmod", "root", "parataxis"]


def test_merge_tree_modern_golden():
    tree, lbls = merge_tree(
        ["国有", "企业", "工资", "决定", "机制", "改革"],
        ["国有企业", "工资", "决定", "机制改革"],
        [2, 3, 4, 0, 6, 4],
        ["ATT", "ATT", "ATT", "HED", "ATT", "VOB"],
    )
    assert tree == [("国有企业", 2), ("工资", 3), ("决定", 0), ("机制改革", 3)]
    assert lbls == ["ATT", "ATT", "HED", "VOB"]


def test_merge_tree_dict_wrapper():
    d = merge_tree_dict(
        ["国有", "企业", "工资", "决定", "机制", "改革"],
        ["国有企业", "工资", "决定", "机制改革"],
        [2, 3, 4, 0, 6, 4],
        ["ATT", "ATT", "ATT", "HED", "ATT", "VOB"],
    )
    assert d["word"] == ["国有企业", "工资", "决定", "机制改革"]
    assert d["head"] == [2, 3, 0, 3]
    assert d["label"] == ["ATT", "ATT", "HED", "VOB"]


# ---------- merge_tree 校验 ----------

def test_merge_tree_length_mismatch():
    with pytest.raises(ValueError):
        merge_tree(["a", "b"], ["ab"], [0], ["HED", "ATT"])


def test_merge_tree_self_loop_rejected():
    with pytest.raises(ValueError):
        merge_tree(["a", "b"], ["ab"], [2, 2], ["ATT", "HED"])


def test_merge_tree_out_of_range_head():
    with pytest.raises(ValueError):
        merge_tree(["a", "b"], ["ab"], [0, 5], ["HED", "ATT"])


# ---------- merge_tree 原子/复合路径 ----------

def test_merge_tree_all_atomic():
    tree, lbls = merge_tree(
        ["我", "爱", "你"], ["我", "爱", "你"],
        [2, 0, 2], ["SBV", "HED", "VOB"],
    )
    assert tree == [("我", 2), ("爱", 0), ("你", 2)]
    assert lbls == ["SBV", "HED", "VOB"]


def test_merge_tree_all_compound():
    tree, lbls = merge_tree(
        ["a1", "a2", "b1", "b2"], ["a1a2", "b1b2"],
        [2, 0, 4, 2], ["ATT", "HED", "ATT", "VOB"],
    )
    assert [w for w, _ in tree] == ["a1a2", "b1b2"]
    # a1a2 代表头 a2（深度 1，连 ROOT）；b1b2 代表头 b2（head 指向 a2，
    # a2 合并进粗单位 a1a2，粗位置为 1）
    assert tree == [("a1a2", 0), ("b1b2", 1)]
    assert lbls == ["HED", "VOB"]


# ---------- merge_adjacent_tuples ----------

def test_merge_adjacent_tuples_basic():
    a = [("司马", 6), ("错", 1), ("与", 4)]
    b = ["司马错", "与"]
    mg = merge_adjacent_tuples(a, b)
    assert mg == [[("司马", 6), ("错", 1)], ("与", 4)]


def test_merge_adjacent_tuples_atomic_only():
    a = [("我", 2), ("爱", 0)]
    b = ["我", "爱"]
    assert merge_adjacent_tuples(a, b) == [("我", 2), ("爱", 0)]


def test_merge_adjacent_tuples_unmatched_current_behavior():
    """记录当前 unmatched 分支行为：b_index += 1 会跳过未匹配粗词。"""
    a = [("国有", 6), ("企业", 6)]
    b = ["国有企业集团"]  # 拼不出来
    mg = merge_adjacent_tuples(a, b)
    # 当前行为：a[0] 原子保留，b_index 被错误 +1 跳过粗词
    assert mg == [("国有", 6), ("企业", 6)]


def test_merge_adjacent_tuples_empty():
    assert merge_adjacent_tuples([], ["a"]) == []
    assert merge_adjacent_tuples([("a", 0)], []) == [("a", 0)]


# ---------- a2b / b2a ----------

def test_a2b_b2a_roundtrip():
    a = [("x", 0), ("y", 0), ("z", 0)]
    b = [[("x", 0), ("y", 0)], ("z", 0)]
    assert a2b(a, b, 0) == (0, 0)
    assert a2b(a, b, 1) == (0, 1)
    assert a2b(a, b, 2) == 1
    assert b2a(a, b, 0, 0) == 0
    assert b2a(a, b, 0, 1) == 1
    assert b2a(a, b, 1) == 2


def test_a2b_out_of_range():
    a = [("x", 0)]
    b = [("x", 0)]
    with pytest.raises(IndexError):
        a2b(a, b, 5)


def test_b2a_out_of_range():
    a = [("x", 0)]
    b = [("x", 0)]
    with pytest.raises(IndexError):
        b2a(a, b, 5)


def test_b2a_j_on_tuple_raises():
    a = [("x", 0)]
    b = [("x", 0)]
    with pytest.raises(ValueError):
        b2a(a, b, 0, 1)


# ---------- deep_i ----------

def test_deep_i_basic():
    c = [("a", 0), ("b", 1), ("c", 2)]  # a 根，b→a，c→b
    assert deep_i(c, 0) == 1
    assert deep_i(c, 1) == 2
    assert deep_i(c, 2) == 3


def test_deep_i_out_of_range():
    c = [("a", 0)]
    with pytest.raises(IndexError):
        deep_i(c, 5)


def test_deep_i_cycle_detected():
    c = [("a", 2), ("b", 1)]  # a→b, b→b 自环
    with pytest.raises(ValueError):
        deep_i(c, 0)