# -*- coding: utf-8 -*-
"""
真实长句的不变量测试（性质测试，非精确输出锁定）。

数据来源: LTP (ltp-small) 对"国有企业工资决定机制改革是..."的 cws+dep 输出，
见 experiments/data/ltp_sample.json。
断言的是结构不变量，不硬编码整棵树；LTP 版本变化导致数据更新时只需替换 SAMPLE。
"""
import pytest

from mddf.data_structures import (
    dependency_params_to_tree,
    tree_to_params,
    collect_all_nodes,
    merge_subtree_into_tree,
)

# ---- 真实长句 fixture（LTP 实际输出） ----
SAMPLE = {
    "word": [
        "国有", "企业", "工资", "决定", "机制", "改革", "是", "完善",
        "国有", "企业", "现代", "企业", "制度", "的", "重要", "内容", "，",
        "是", "深化", "收入", "分配", "制度", "改革", "的", "重要", "任务", "，",
        "事", "关", "国有", "企业", "健康", "发展", "，",
        "事关", "国有", "企业", "职工", "切身利益", "，",
        "事", "关", "收入", "分配", "合理", "有序", "。",
    ],
    "head": [
        2, 3, 4, 5, 6, 7, 0, 16, 10, 13, 12, 13, 8, 8, 16, 7,
        7, 7, 26, 21, 22, 23, 19, 19, 26, 18, 7, 29, 7, 31, 33, 33,
        29, 29, 29, 37, 38, 39, 35, 7, 42, 7, 44, 42, 42, 45, 7,
    ],
    "label": [
        "ATT", "ATT", "FOB", "ATT", "ATT", "SBV", "HED", "ATT",
        "ATT", "ATT", "ATT", "ATT", "VOB", "RAD", "ATT", "VOB", "WP",
        "COO", "ATT", "FOB", "ATT", "FOB", "VOB", "RAD", "ATT", "VOB", "WP",
        "SBV", "COO", "ATT", "SBV", "ADV", "VOB", "WP",
        "COO", "ATT", "ATT", "ATT", "VOB", "WP",
        "SBV", "COO", "FOB", "SBV", "CMP", "COO", "WP",
    ],
}


# ---------- 0. fixture 自身合法性 ----------

def test_fixture_self_consistent():
    assert len(SAMPLE["word"]) == len(SAMPLE["head"]) == len(SAMPLE["label"])
    n = len(SAMPLE["word"])
    for i, h in enumerate(SAMPLE["head"]):
        assert 0 <= h <= n, f"head[{i}]={h} 越界"


# ---------- 1. 节点守恒 ----------

def test_node_conservation():
    roots, nodes = dependency_params_to_tree(
        SAMPLE["word"], SAMPLE["head"], SAMPLE["label"]
    )
    collected = collect_all_nodes(roots)
    assert len(collected) == len(SAMPLE["word"])
    assert len(nodes) == len(SAMPLE["word"])
    assert {n.word for n in collected} == set(SAMPLE["word"])


# ---------- 2. 树合法性：无环、单父、根可达 ----------

def test_tree_wellformed():
    roots, nodes = dependency_params_to_tree(
        SAMPLE["word"], SAMPLE["head"], SAMPLE["label"]
    )
    root_count = sum(1 for n in nodes if n.parent is None)
    assert root_count == len(roots)
    for n in nodes:
        if n.parent is not None:
            assert n in n.parent.children
    n = len(nodes)
    for node in nodes:
        steps = 0
        cur = node
        while cur.parent is not None:
            cur = cur.parent
            steps += 1
            assert steps <= n, "检测到环"


# ---------- 3. 树→参数→树往返一致（核心不变量） ----------

def test_dep_tree_dep_roundtrip():
    roots, _ = dependency_params_to_tree(
        SAMPLE["word"], SAMPLE["head"], SAMPLE["label"]
    )
    w2, h2, l2, _ = tree_to_params(roots, original_words_order=SAMPLE["word"])
    assert w2 == SAMPLE["word"]
    assert h2 == SAMPLE["head"]
    assert l2 == SAMPLE["label"]


# ---------- 4. 无词序参数时按 index 还原词序 ----------

def test_tree2dep_no_order_uses_index():
    roots, _ = dependency_params_to_tree(
        SAMPLE["word"], SAMPLE["head"], SAMPLE["label"]
    )
    w2, h2, l2, _ = tree_to_params(roots)
    assert w2 == SAMPLE["word"]
    assert h2 == SAMPLE["head"]
    assert l2 == SAMPLE["label"]


# ---------- 5. 合并后节点数守恒 ----------

def test_merge_node_count_conservation():
    main = {
        "word": ["国有", "企业", "改革"],
        "head": [3, 3, 0],
        "label": ["ATT", "ATT", "HED"],
    }
    sub = {
        "word": ["国有", "企业"],
        "head": [2, 0],
        "label": ["ATT", "HED"],
    }
    merged = merge_subtree_into_tree(main, sub, "改革")
    expected = len(main["word"]) - 1 + len(sub["word"])
    assert len(merged["word"]) == expected
    assert merged["word"] == ["国有", "企业", "国有", "企业"]


# ---------- 6. 合并后合法性 ----------

def test_merge_result_wellformed():
    main = {
        "word": ["国有", "企业", "改革"],
        "head": [3, 3, 0],
        "label": ["ATT", "ATT", "HED"],
    }
    sub = {
        "word": ["国有", "企业"],
        "head": [2, 0],
        "label": ["ATT", "HED"],
    }
    merged = merge_subtree_into_tree(main, sub, "改革")
    n = len(merged["word"])
    for i, h in enumerate(merged["head"]):
        assert 0 <= h <= n, f"head[{i}]={h} 越界"
    roots, nodes = dependency_params_to_tree(
        merged["word"], merged["head"], merged["label"]
    )
    for node in nodes:
        steps = 0
        cur = node
        while cur.parent is not None:
            cur = cur.parent
            steps += 1
            assert steps <= n, "合并后出现环"