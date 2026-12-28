# -*- coding: utf-8 -*-
import pytest

from mddf.visual import validate_tree, print_text_tree, print_tree


def test_validate_tree_ok():
    validate_tree(["我", "爱", "你"], [2, 0, 2])


def test_validate_tree_head_out_of_range():
    with pytest.raises(ValueError, match="out of range"):
        validate_tree(["a", "b"], [0, 3])


def test_validate_tree_length_mismatch():
    with pytest.raises(ValueError, match="length"):
        validate_tree(["a", "b"], [0])


def test_validate_tree_cycle():
    with pytest.raises(ValueError, match="Cyclic dependency"):
        validate_tree(["a", "b"], [2, 1])


def test_print_text_tree_runs(capsys):
    print_text_tree(["我", "爱", "你"], [2, 0, 2], ["SBV", "HED", "VOB"], "我爱你")
    out = capsys.readouterr().out
    assert "Sentence: 我爱你" in out
    assert "爱 (HED)" in out


def test_print_tree_dict(capsys):
    tree = {"word": ["我", "爱"], "head": [2, 0], "label": ["SBV", "HED"]}
    print_tree(tree)
    out = capsys.readouterr().out
    assert "我爱" in out