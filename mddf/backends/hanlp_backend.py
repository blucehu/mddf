# -*- coding: utf-8 -*-
"""
HanLP backend: loads the KYOTO Classical Chinese model and provides mdfa_classical.

Model directory resolution: `hanlp_home` argument first, then environment
variable MDDF_HANLP_HOME.
"""

import logging
import os

logger = logging.getLogger(__name__)

_HANLP = None
_ENV_HANLP_HOME = "MDDF_HANLP_HOME"


def _resolve_hanlp_home(hanlp_home=None):
    path = hanlp_home or os.environ.get(_ENV_HANLP_HOME)
    if not path:
        raise ValueError(
            f"HanLP home not configured: pass hanlp_home or set env {_ENV_HANLP_HOME}"
        )
    return path


def get_hanlp(hanlp_home=None):
    """Load the HanLP KYOTO model singleton (lazy)."""
    global _HANLP
    if _HANLP is None:
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
        home = _resolve_hanlp_home(hanlp_home)
        os.environ["HANLP_HOME"] = home
        import hanlp

        _HANLP = hanlp.load(
            hanlp.pretrained.mtl.KYOTO_EVAHAN_TOK_LEM_POS_UDEP_LZH
        )
    return _HANLP


def reset_hanlp():
    """Reset the model singleton (for testing)."""
    global _HANLP
    _HANLP = None


def mdfa_classical(classic_sentence, hanlp_home=None):
    """Classical Chinese entry: HanLP cws+dep -> merge_tree.

    Returns (tree, labels) as in mdfa.merge_tree.
    """
    from mddf.mdfa import merge_tree

    hanlp = get_hanlp(hanlp_home)
    out = hanlp(classic_sentence, tasks=["tok/coarse", "dep"])
    words_fine = out["tok/fine"]
    words_coarse = out["tok/coarse"]
    heads = [i[0] for i in out["dep"]]
    labels = [i[1] for i in out["dep"]]
    return merge_tree(words_fine, words_coarse, heads, labels)