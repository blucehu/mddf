# -*- coding: utf-8 -*-
import pytest

from mddf.mdda import find_compose, mdda_decompose


# ---------- find_compose ----------

@pytest.mark.parametrize(
    "text,candidates,force,expected",
    [
        ("是", None, False, ["是"]),
        ("葡萄", None, False, ["葡萄"]),
        ("石家庄", None, False, ["石家", "庄"]),
        ("吃粽子", None, False, ["吃", "粽子"]),
        ("教育家", None, False, ["教育", "家"]),
        ("怒瞪双目", None, False, ["怒瞪", "双目"]),
        ("守株待兔", None, False, ["守株待兔"]),
        ("爱因斯坦", None, False, ["爱因斯", "坦"]),
        ("清华大学", None, False, ["清华", "大学"]),
        ("计算机器", None, False, ["计算", "机器"]),
        ("零零落落", None, False, ["零零", "落落"]),
    ],
)
def test_find_compose_jieba_default(text, candidates, force, expected):
    """原 test_MDDA.py 的 11 个黄金用例（依赖 jieba 词典）。"""
    assert find_compose(text, candidates=candidates, force=force) == expected


def test_find_compose_with_explicit_candidates():
    """显式 candidates 不依赖 jieba。"""
    assert find_compose("石家庄", candidates={"石家", "庄", "石", "家庄"}) == ["石家", "庄"]


def test_find_compose_length_difference_minimal():
    """规则 2：两子词都在候选集时选长度差最小的。"""
    # 计算机器 可拆 ["计算","机器"]（差0）或 ["计算机","器"]（差2），选前者
    assert find_compose("计算机器", candidates={"计算", "机器", "计算机", "器"}) == ["计算", "机器"]


def test_find_compose_boundary_shortest_suffix():
    """规则 3：边界补全选后缀最短的。"""
    # 火车站 可拆 ["火车","站"](后缀1) 或 ["火","车站"](后缀2)，选前者
    assert find_compose("火车站", candidates={"火车", "站", "火", "车站"}) == ["火车", "站"]

def test_find_compose_force_empty_candidates():
    """force=True 强制拆单字，即使候选集为空。"""
    assert find_compose("守株待兔", candidates=set(), force=True) == list("守株待兔")
    assert find_compose("守株待兔", candidates=set(), force=False) == ["守株待兔"]


def test_find_compose_force_candidates_nonempty_no_split():
    """候选非空但配不出拆分时，force 仍强制拆单字。"""
    # 候选只有中间的"株"，规则 1/2 都配不出
    assert find_compose("守株待兔", candidates={"株"}, force=True) == list("守株待兔")
    assert find_compose("守株待兔", candidates={"株"}, force=False) == ["守株待兔"]

def test_find_compose_single_char():
    assert find_compose("是", candidates=set(), force=True) == ["是"]

def test_find_compose_tiebreak_prefers_longer_w1():
    """长度差相同时选 w1 更长的（汉语复合词直觉）。"""
    # 石家庄 可拆 ["石","家庄"](w1 长1) 或 ["石家","庄"](w1 长2)，选后者
    assert find_compose(
        "石家庄", candidates={"石", "家庄", "石家", "庄"}
    ) == ["石家", "庄"]


# ---------- mdda_decompose ----------

def _mock_generator(word_list):
    """mock 子树生成器：简单线性结构，不依赖 LTP。
    约定 word_list 长度 2 时返回 [w0, w1]，head=[2,0]，label=[ATT,HED]。
    """
    if len(word_list) == 2:
        return {
            "word": word_list,
            "head": [2, 0],
            "label": ["ATT", "HED"],
        }
    # 多于 2 个：链式，最后一个为 HED
    n = len(word_list)
    heads = [i + 2 for i in range(n - 1)] + [0]
    labels = ["ATT"] * (n - 1) + ["HED"]
    return {"word": word_list, "head": heads, "label": labels}


def test_mdda_decompose_none_generator():
    tree = {"word": ["a"], "head": [0], "label": ["HED"]}
    with pytest.raises(ValueError):
        mdda_decompose(tree, tree_generator=None)


def test_mdda_decompose_single_word_no_change():
    tree = {"word": ["是"], "head": [0], "label": ["HED"]}
    result = mdda_decompose(tree, tree_generator=_mock_generator)
    assert result["word"] == ["是"]


def test_mdda_decompose_with_mock_generator():
    """用 mock 生成器验证主循环：将 'AB' 拆成 'A','B'。
    通过 monkeypatch find_compose 使其返回 ['A','B']，
    不依赖 jieba 词典。"""
    import mddf.mdda as mdda_mod

    original = mdda_mod.find_compose

    def fake_find_compose(text, candidates=None, force=False):
        if text == "AB":
            return ["A", "B"]
        return [text]

    mdda_mod.find_compose = fake_find_compose
    try:
        tree = {"word": ["AB"], "head": [0], "label": ["HED"]}
        result = mdda_decompose(tree, tree_generator=_mock_generator)
        assert result["word"] == ["A", "B"]
        assert result["head"] == [2, 0]
        assert result["label"] == ["ATT", "HED"]
    finally:
        mdda_mod.find_compose = original


def test_mdda_decompose_max_depth():
    """max_depth=0 时不拆。"""
    tree = {"word": ["AB"], "head": [0], "label": ["HED"]}
    result = mdda_decompose(tree, tree_generator=_mock_generator, max_depth=0)
    assert result["word"] == ["AB"]


def test_mdda_decompose_no_infinite_loop():
    """拆分结果包含原词时不拆（防死循环）。"""
    import mddf.mdda as mdda_mod

    original = mdda_mod.find_compose

    def fake_find_compose(text, candidates=None, force=False):
        return [text, "x"]  # 包含原词

    mdda_mod.find_compose = fake_find_compose
    try:
        tree = {"word": ["AB"], "head": [0], "label": ["HED"]}
        result = mdda_decompose(tree, tree_generator=_mock_generator)
        assert result["word"] == ["AB"]
    finally:
        mdda_mod.find_compose = original

def test_mdda_decompose_force_true_single_char():
    """force=True 时无候选拆分的词被拆成单字。"""
    import mddf.mdda as mdda_mod

    original = mdda_mod.find_compose

    def fake_find_compose(text, candidates=None, force=False):
        # 模拟无候选：force=True 拆单字，force=False 不拆
        if force:
            return list(text)
        return [text]

    mdda_mod.find_compose = fake_find_compose
    try:
        tree = {"word": ["AB"], "head": [0], "label": ["HED"]}
        result = mdda_decompose(tree, tree_generator=_mock_generator, force=True)
        assert result["word"] == ["A", "B"]
        # force=False 时保留原词
        result2 = mdda_decompose(tree, tree_generator=_mock_generator, force=False)
        assert result2["word"] == ["AB"]
    finally:
        mdda_mod.find_compose = original