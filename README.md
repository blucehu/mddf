# mddf

**M**ulti-granularity **D**ependency-tree **D**ecomposition/**F**usion Framework

Bidirectional multi-granularity dependency tree conversion for Chinese.
Converts between character-level (fine-grained) and word-level (coarse-grained)
dependency trees.

- **MDFA** (Multi-granularity Dependency-tree Fusion Algorithm): fine → coarse
- **MDDA** (Multi-granularity Dependency-tree Decomposition Algorithm): coarse → fine

The two algorithms form a reversible pair (Eq.(2) in the paper): given the same
`S_c`, the round trip is consistent.

## Installation

For development (editable install):

```bash
pip install -e .
```

For a regular install (without editing):

```bash
pip install .
```

`jieba` is a required dependency. Model backends are optional:

```bash
pip install -e ".[ltp]"    # LTP backend (gen_tree / gen_tree_for_split)
pip install -e ".[hanlp]"  # HanLP backend (mdfa_classical)
pip install -e ".[dev]"    # pytest
```

## Environment variables

| Variable | Purpose |
|---|---|
| `MDDF_LTP_HOME` | LTP model directory (read by `gen_tree` / `gen_tree_for_split`) |
| `MDDF_HANLP_HOME` | HanLP model directory (read by `mdfa_classical`) |

Calling a backend without configuration raises `ValueError`.

## Quick start

### MDFA: fine → coarse

```python
from mddf.mdfa import merge_tree, merge_tree_dict

words_fine   = ["国有", "企业", "工资", "决定", "机制", "改革"]
words_coarse = ["国有企业", "工资", "决定", "机制改革"]
heads        = [2, 3, 4, 0, 6, 4]
labels       = ["ATT", "ATT", "ATT", "HED", "ATT", "VOB"]

tree, lbls = merge_tree(words_fine, words_coarse, heads, labels)
# tree = [('国有企业', 2), ('工资', 3), ('决定', 0), ('机制改革', 3)]
# lbls = ['ATT', 'ATT', 'HED', 'VOB']

d = merge_tree_dict(words_fine, words_coarse, heads, labels)
# {'word': [...], 'head': [...], 'label': [...]}
```

### MDDA: coarse → fine

```python
from mddf.mdda import mdda_decompose
from mddf.backends.ltp_backend import gen_tree_for_split

coarse_tree = {
    "word": ["国有企业", "工资", "决定", "机制改革"],
    "head": [2, 3, 4, 0],
    "label": ["ATT", "ATT", "ATT", "HED"],
}
# or: coarse_tree = gen_tree("国有企业工资决定机制改革")
fine_tree = mdda_decompose(coarse_tree, tree_generator=gen_tree_for_split)
```

`mdda_decompose(coarse_tree, tree_generator, max_depth=5)` takes a `tree_generator`
callback (`tree_generator(word_split) -> dict`) injected by the caller
(e.g. `gen_tree_for_split`); the algorithm package does not import LTP directly.

By default, `mdda_decompose` only splits a word when a candidate or
boundary-completed split exists (`force=False`); pass `force=True` to
force-split remaining words into single characters (character-oriented
analysis).

`find_compose(text, candidates=None, force=False)` can be used standalone:

```python
from mddf.mdda import find_compose

find_compose("石家庄")                                  # ["石家", "庄"]
find_compose("石家庄", candidates={"石", "家庄", "石家", "庄"})  # ["石家", "庄"]
find_compose("守株待兔", candidates=set(), force=True)   # ["守", "株", "待", "兔"]
```

## Data structures

```python
from mddf.data_structures import (
    TreeNode,
    dependency_params_to_tree,   # params -> tree
    tree_to_params,              # tree -> params
    replace_node_with_subtree,   # replace a node with a subtree
    merge_subtree_into_tree,     # complete merge entry
    collect_all_nodes,
)
```

## Visualization

```python
from mddf.visual import print_tree, print_text_tree, validate_tree

tree = {"word": ["我", "爱", "你"], "head": [2, 0, 2], "label": ["SBV", "HED", "VOB"]}
print_tree(tree)
validate_tree(tree["word"], tree["head"])
```

## Sentence splitting

```python
from mddf.io_utils import split_sentences

sents = split_sentences("我爱你。你爱我吗？", keep_quotes=True)
```

## Backends

```python
from mddf.backends.ltp_backend import gen_tree, gen_tree_for_split
from mddf.backends.hanlp_backend import mdfa_classical

coarse = gen_tree("我爱你")
tree, lbls = mdfa_classical("凡出师征讨")
```

## Tests

```bash
pytest mddf/tests
```

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Documentation
The seven corpora are not redistributed due to copyright. The package's tests and examples do not require them; to reproduce the corpus-level results, obtain the corpora separately and set MDDF_CORPUS_DIR.

Additional documentation is available in [`docs/`](docs/).