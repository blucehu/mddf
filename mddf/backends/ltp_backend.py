# -*- coding: utf-8 -*-
"""
LTP backend: loads the ltp-small model and provides gen_tree / gen_tree_for_split.

Model path resolution: `model_path` argument first, then environment variable
MDDF_LTP_HOME. Raises an error if not configured. Model singleton is lazy-loaded.
"""

import logging
import os

logger = logging.getLogger(__name__)

_LTP = None
_ENV_MODEL_PATH = "MDDF_LTP_HOME"

# torch compatibility patch: applied once at torch import time
_TORCH_PATCHED = False


def _patch_torch_view():
    global _TORCH_PATCHED
    if _TORCH_PATCHED:
        return
    try:
        import torch

        def fixed_view(self, *shape):
            if len(shape) == 1 and isinstance(shape[0], (tuple, torch.Size)):
                return self.reshape(shape[0])
            return self.reshape(shape)

        torch.Tensor.view = fixed_view
        _TORCH_PATCHED = True
    except ImportError:
        pass


def _resolve_model_path(model_path=None):
    path = model_path or os.environ.get(_ENV_MODEL_PATH)
    if not path:
        raise ValueError(
            f"LTP model path not configured: pass model_path or set env {_ENV_MODEL_PATH}"
        )
    return path


def get_ltp(model_path=None):
    """Load the LTP model singleton (lazy)."""
    global _LTP
    if _LTP is None:
        _patch_torch_view()
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_HUB_OFFLINE"] = "1"
        from ltp import LTP

        path = _resolve_model_path(model_path)
        _LTP = LTP(path, local_files_only=True)
    return _LTP


def reset_ltp():
    """Reset the model singleton (for testing)."""
    global _LTP
    _LTP = None


def gen_tree(sentence, model_path=None):
    """Run cws+dep on a sentence; return dict {'word', 'head', 'label'}."""
    ltp = get_ltp(model_path)
    result = ltp.pipeline([sentence], tasks=["cws", "dep"])
    words = list(result.cws[0])
    dep = result.dep[0]
    heads = [int(h) for h in dep["head"]]
    labels = list(dep["label"])
    return {"word": words, "head": heads, "label": labels}


def gen_tree_for_split(word_split, model_path=None):
    """For MDDA's tree_generator: run dep on a list of subwords.

    word_split: list[str] (e.g. ["石家", "庄"])
    Returns dict {'word', 'head', 'label'}.

    LTP dep may output head/label with a length different from the input
    sequence for some custom tokenizations (special characters / English /
    digits / whitespace). In that case a ValueError with diagnostics is raised.
    """
    ltp = get_ltp(model_path)
    result = ltp.pipeline([list(word_split)], tasks=["dep"])
    dep = result.dep[0]
    heads = [int(h) for h in dep["head"]]
    labels = list(dep["label"])
    if not (len(word_split) == len(heads) == len(labels)):
        raise ValueError(
            f"LTP dep output length mismatch: word_split len={len(word_split)}, "
            f"head len={len(heads)}, label len={len(labels)}; "
            f"word_split={word_split}"
        )
    return {
        "word": list(word_split),
        "head": heads,
        "label": labels,
    }