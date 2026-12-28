# -*- coding: utf-8 -*-
"""
Reversibility verification tests. Requires the LTP model (MDDF_LTP_HOME or
the default path); automatically skipped when no model is available.
"""
import os
import pytest

pytest.importorskip("ltp")

from mddf.backends import ltp_backend


def _require_model():
    from experiments.config import ltp_model
    try:
        ltp_backend.get_ltp(ltp_model())
    except Exception as e:
        pytest.skip(f"LTP model unavailable: {e}")


def test_analyze_sentence_short():
    _require_model()
    from experiments.reversible import analyze_sentence

    r = analyze_sentence("我爱你。", verbose=False)
    assert "reversible" in r
    assert r["coarse"]["token_count"] > 0
    assert r["fine"]["token_count"] > 0


def test_get_candidates_basic():
    from experiments.reversible import get_candidates

    cands = get_candidates("国有企业改革")
    assert isinstance(cands, set)
    assert all(0 < len(w) < len("国有企业改革") for w in cands)


def test_get_coarse_words_align():
    from experiments.reversible import get_coarse_words

    fine = ["国有", "企业", "改革"]
    origin = ["国有", "企业", "改革"]
    assert get_coarse_words(fine, set(), origin) == origin


def test_get_coarse_words_greedy_fallback():
    from experiments.reversible import get_coarse_words

    fine = ["国有", "企业", "改革"]
    cands = {"国有", "企业", "改革", "国有企业"}
    # no origin -> greedy longest matching
    result = get_coarse_words(fine, cands, coarse_words_origin=None)
    assert result == ["国有企业", "改革"]