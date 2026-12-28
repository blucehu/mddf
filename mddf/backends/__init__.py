# -*- coding: utf-8 -*-
"""
Model backends (LTP / HanLP).

These modules load the corresponding model libraries at import time;
the `mddf` package does not import them automatically.
Import on demand:
    from mddf.backends.ltp_backend import gen_tree, gen_tree_for_split
    from mddf.backends.hanlp_backend import mdfa_classical
"""