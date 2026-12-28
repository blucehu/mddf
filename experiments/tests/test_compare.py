# -*- coding: utf-8 -*-
import pytest

pytest.importorskip("ltp")

from experiments.compare import diff_trees, analyze_keep_both
from mddf.backends import ltp_backend
from experiments.config import ltp_model


def _require_model():
    try:
        ltp_backend.get_ltp(ltp_model())
    except Exception as e:
        pytest.skip(f"LTP 模型不可用: {e}")


def test_diff_trees_identical():
    t = {"word": ["a", "b"], "head": [2, 0], "label": ["ATT", "HED"]}
    assert diff_trees(t, t) == []


def test_diff_trees_head_change():
    t1 = {"word": ["a", "b"], "head": [2, 0], "label": ["ATT", "HED"]}
    t2 = {"word": ["a", "b"], "head": [1, 0], "label": ["ATT", "HED"]}
    diffs = diff_trees(t1, t2)
    assert any("head" in d for d in diffs)


def test_diff_trees_word_change():
    t1 = {"word": ["a", "b"], "head": [2, 0], "label": ["ATT", "HED"]}
    t2 = {"word": ["a", "c"], "head": [2, 0], "label": ["ATT", "HED"]}
    diffs = diff_trees(t1, t2)
    assert any("word sequence differs" in d for d in diffs)


def test_analyze_keep_both_short():
    _require_model()
    t1, t2 = analyze_keep_both("我爱你。")
    assert "word" in t1 and "word" in t2