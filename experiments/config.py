# -*- coding: utf-8 -*-
"""
Path configuration for the experiment layer.

Corpus registry (lookup by name), 7 corpora used in the paper:
    gov       Government documents
    cls       Academic abstracts (CSL)
    dream     Dream of the Red Chamber
    scholars  The Scholars
    shaman    The Great Shaman
    ordinary  The Ordinary World
    tnews     News headlines (TNews)

Environment variable overrides (higher priority than defaults):
    MDDF_CORPUS_DIR   Corpus root directory (overrides default E:\\语义边界\\corpus)
    MDDF_CORPUS_FILE  Single corpus file (overrides per-name path)
    MDDF_OUT_DIR      Output root directory (overrides default E:\\语义边界\\out)
    MDDF_OUT_PREFIX   Output prefix (overrides per-name prefix)
    MDDF_LTP_HOME     LTP model directory
    MDDF_HANLP_HOME   HanLP model directory
"""

import os

DEFAULT_CORPUS_DIR = r"E:\语义边界\corpus"
DEFAULT_OUT_DIR = r"E:\语义边界\out"
DEFAULT_LTP_HOME = r"E:\models\ltp-small"
DEFAULT_HANLP_HOME = r"E:\models\hanlp"

# Corpus registry: name -> filename (relative to DEFAULT_CORPUS_DIR)
CORPUS_FILES = {
    "gov": "cleaned_government_docs05.txt",
    "cls": "CLS-00000-of-00001.txt",
    "dream": "hongloumeng.txt",
    "scholars": "rulinshuanzhi.txt",
    "shaman": "dawuzhuan.txt",
    "ordinary": "pingfandeshijie.txt",
    "tnews": "tnews.txt",
}

# Output prefix: name -> prefix (relative to DEFAULT_OUT_DIR)
OUT_PREFIXES = {
    "gov": "gov",
    "cls": "CLS",
    "dream": "dream",
    "scholars": "scholars",
    "shaman": "shaman",
    "ordinary": "ordinary",
    "tnews": "tnews",
}


def _corpus_dir():
    return os.environ.get("MDDF_CORPUS_DIR", DEFAULT_CORPUS_DIR)


def _out_dir():
    return os.environ.get("MDDF_OUT_DIR", DEFAULT_OUT_DIR)


def corpus_file(name="gov"):
    """Return the corpus file path for a given name. MDDF_CORPUS_FILE overrides all."""
    override = os.environ.get("MDDF_CORPUS_FILE")
    if override:
        return override
    if name not in CORPUS_FILES:
        raise ValueError(
            f"Unknown corpus name: {name}; available: {list(CORPUS_FILES)}"
        )
    return os.path.join(_corpus_dir(), CORPUS_FILES[name])


def out_prefix(name="gov"):
    """Return the output prefix for a given name. MDDF_OUT_PREFIX overrides all."""
    override = os.environ.get("MDDF_OUT_PREFIX")
    if override:
        return override
    if name not in OUT_PREFIXES:
        raise ValueError(
            f"Unknown corpus name: {name}; available: {list(OUT_PREFIXES)}"
        )
    return os.path.join(_out_dir(), OUT_PREFIXES[name])


def ltp_model():
    return os.environ.get("MDDF_LTP_HOME", DEFAULT_LTP_HOME)


def hanlp_home():
    return os.environ.get("MDDF_HANLP_HOME", DEFAULT_HANLP_HOME)