# -*- coding: utf-8 -*-
import os
import pytest

pytest.importorskip("ltp")

from mddf.backends import ltp_backend
from experiments.irreversible import classify_irreversible, _can_rebuild_coarse, has_special_token


def test_classify_error():
    tcode, detail = classify_irreversible({"error": "boom"})
    assert tcode == "E_RUNTIME"


def test_classify_no_finegrain():
    r = {"coarse": {"words": ["ab"]}, "fine": {"words": ["a"]}}
    tcode, _ = classify_irreversible(r)
    assert tcode == "A_NO_FINEGRAIN"


def test_classify_struct_diff():
    r = {"coarse": {"words": ["ab"]}, "fine": {"words": ["a", "b"]}}
    tcode, _ = classify_irreversible(r)
    assert tcode == "C_STRUCT_DIFF"


def test_classify_coarse_mismatch():
    r = {"coarse": {"words": ["xy"]}, "fine": {"words": ["a", "b"]}}
    tcode, _ = classify_irreversible(r)
    assert tcode == "B_COARSE_MISMATCH"


def test_can_rebuild_coarse():
    assert _can_rebuild_coarse(["a", "b"], ["ab"]) is True
    assert _can_rebuild_coarse(["a", "b"], ["xy"]) is False


def test_has_special_token():
    assert has_special_token(["国有", "，", "企业"]) is True
    assert has_special_token(["国有", "企业"]) is False