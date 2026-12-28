# -*- coding: utf-8 -*-
"""
后端测试（无模型环境下跳过真实调用，只测导入/签名/未配置报错）。
真实模型调用测试放 experiments/tests/（Step 5/6）。
"""
import os
import pytest


def test_ltp_backend_import_and_signature():
    ltp_mod = pytest.importorskip("mddf.backends.ltp_backend")
    assert hasattr(ltp_mod, "get_ltp")
    assert hasattr(ltp_mod, "gen_tree")
    assert hasattr(ltp_mod, "gen_tree_for_split")
    assert hasattr(ltp_mod, "reset_ltp")


def test_ltp_backend_missing_model_path(monkeypatch):
    ltp_mod = pytest.importorskip("mddf.backends.ltp_backend")
    monkeypatch.delenv("MDDF_LTP_HOME", raising=False)
    ltp_mod.reset_ltp()
    with pytest.raises(ValueError, match="not configured"):
        ltp_mod.get_ltp()


def test_hanlp_backend_import_and_signature():
    hanlp_mod = pytest.importorskip("mddf.backends.hanlp_backend")
    assert hasattr(hanlp_mod, "get_hanlp")
    assert hasattr(hanlp_mod, "mdfa_classical")
    assert hasattr(hanlp_mod, "reset_hanlp")


def test_hanlp_backend_missing_home(monkeypatch):
    hanlp_mod = pytest.importorskip("mddf.backends.hanlp_backend")
    monkeypatch.delenv("MDDF_HANLP_HOME", raising=False)
    hanlp_mod.reset_hanlp()
    with pytest.raises(ValueError, match="not configured"):
        hanlp_mod.get_hanlp()