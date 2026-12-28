# 独立 S_c 的算法可逆性与跨分词器行为研究报告

## 摘要

本报告记录 `mddf` 框架在“独立 S_c”（独立分词器产生的粗分词目标）条件下的可逆性验证实验。
实验对同一句子构造两棵粗树——LTP 同源粗树（`T_c_ltp`）与 jieba 分词 + LTP 依存粗树
（`T_c_jieba`）——分别执行一轮 `MDDA → MDFA`，比较往返是否还原。

在政府公文、学术摘要、红楼梦、儒林外史、大巫传、平凡的世界、新闻标题（TNews）7 个语料各 100 句上得到三条结论：

1. **算法可逆性与 S_c 来源无关**：全部语料合法句上 `ltp_round_rate = jieba_round_rate = 1.0`。
2. **分词器分歧显著**：LTP 与 jieba 的 word 序列一致率约 9%–28%（跨语料）。
3. **LTP dep 对自定义分词存在不兼容**：`\n` 等多行切句问题修复后，残留失败率 0%–9%，
   主要来自句内英文/数字/特殊符号 token 导致的 LTP dep 重分词。

报告同时澄清 MDDA/MDFA 的真实依赖关系、与论文 RR 的口径差异、本次实验暴露并修复的重复 `target_word` 缺陷，
以及 `split_sentences` 按 `\n` 切句的修复。

---

## 1. 问题背景与目标

`mddf` 提供两个互补算法：

- **MDDA**（粗 → 细）：迭代二元拆分 + 头继承嵌入。
- **MDFA**（细 → 粗）：贪心最长匹配 + 最浅节点重建。

论文 Eq.(2) 声称二者构成可逆对：

```
MDFA(MDDA(T_c, B), S_c) = T_c
```

但该等式成立依赖 `S_c` 与 `T_c` 的 word 序列一致。实际应用中 `S_c` 可能来自独立分词器（如 jieba），需要回答：

- 算法是否仍可逆？
- 独立分词器与 LTP 的分歧有多大？
- 用 LTP 给独立分词序列做依存分析是否可靠？

本实验即针对这三个问题设计。

---

## 2. 算法依赖关系澄清

### 2.1 MDDA 的依赖

MDDA 主循环对当前粗树中的每个复合词 `w`：

1. `find_compose(w, force=True)` → 用 **jieba 多粒度候选**决定拆分对 `[s1, s2]`（或强制拆单字）。
2. `tree_generator(word_split)` = `gen_tree_for_split(word_split)` → 用 **LTP dep** 对拆出的子词生成子树 head/label。
3. `merge_subtree_into_tree(current_tree, sub_tree, w)` → 子树嵌入，HED 继承 `w` 的 parent/label。

因此 MDDA 依赖**两个**外部组件：**jieba（拆解决策）+ LTP dep（子树生成）**。

### 2.2 MDFA 的依赖

MDFA 需要目标粗分词 `S_c`（word 序列），输出粗树的 word 序列恒等于 `S_c`。`S_c` 来源决定 MDFA 输出的 word 序列，是“跨分词器实验”的核心变量。

### 2.3 依赖图

```
                 ┌─────────────────────────────┐
句子 ──LTP cws+dep──► T_c (初始粗树, {word,head,label})
                 └─────────────────────────────┘
                          │
                          ▼
                 MDDA: find_compose (jieba 候选)
                       + gen_tree_for_split (LTP dep)
                          │
                          ▼
                        T_f (细树)
                          │
                          ▼
                 MDFA(S_c): merge_tree
                          │
                          ▼
                     T_c1 (重建粗树)
```

---

## 3. 实验设计

### 3.1 两条路径

**路径 A（LTP 同源）**

```
T_c_ltp = gen_tree(text)                         # LTP 分词 + LTP dep
T_c_ltp → MDDA → T_f_ltp → MDFA(S_c = T_c_ltp["word"]) → T_c_ltp1
ltp_round_ok = (T_c_ltp1 == T_c_ltp)
```

**路径 B（独立分词器）**

```
jieba_words = jieba.lcut(text, cut_all=False)
T_c_jieba = gen_tree_for_split(jieba_words)      # jieba 分词 + LTP dep
T_c_jieba → MDDA → T_f_jieba → MDFA(S_c = T_c_jieba["word"]) → T_c_jieba1
jieba_round_ok = (T_c_jieba1 == T_c_jieba)
```

**跨分词器一致率**

```
ltp_vs_jieba_word = (T_c_ltp["word"] == T_c_jieba["word"])
```

### 3.2 指标定义

| 指标 | 定义 | 分母 |
|---|---|---|
| `jieba_dep_failed` | `gen_tree_for_split(jieba_words)` 抛长度不一致异常 | 总句数 |
| `ltp_round_rate` | `T_c_ltp1 == T_c_ltp` 的比例 | 合法句 |
| `jieba_round_rate` | `T_c_jieba1 == T_c_jieba` 的比例 | 合法句 |
| `ltp_vs_jieba_word_rate` | 两粗树 word 序列一致的比例 | 合法句 |

### 3.3 实验设置

- 语料：7 个（gov / cls / dream / scholars / shaman / ordinary / tnews），各取前 100 句（`MDDF_MAX_SENTENCES=100`）。
- 模型：`ltp-small`（本地），jieba 默认词典。
- 脚本：`experiments/run_all_corpora.py`（批量驱动），单语料逻辑在 `experiments/independent_sc_check.py`。
- 复现命令：

```cmd
set MDDF_MAX_SENTENCES=100
python -m experiments.run_all_corpora
```

---

## 4. 实验结果

### 4.1 跨语料总表（改后，`split_sentences` 按 `\n` 切修复后）

| 语料 | total | jieba_dep_failed | 失败率 | valid | ltp_round | jieba_round | 分词一致率 |
|---|---|---|---|---|---|---|---|
| gov | 100 | 7 | 7% | 93 | 1.0 | 1.0 | 11.8% |
| cls | 100 | 1 | 1% | 99 | 1.0 | 1.0 | 9.1% |
| dream | 100 | 1 | 1% | 99 | 1.0 | 1.0 | 12.1% |
| scholars | 100 | 1 | 1% | 99 | 1.0 | 1.0 | 18.2% |
| shaman | 100 | 0 | 0% | 100 | 1.0 | 1.0 | 22.0% |
| ordinary | 100 | 0 | 0% | 100 | 1.0 | 1.0 | 11.0% |
| tnews | 100 | 9 | 9% | 91 | 1.0 | 1.0 | 27.5% |

### 4.2 改前 vs 改后（`split_sentences` 按 `\n` 切修复效果）

| 语料 | 改前 failed | 改后 failed |
|---|---|---|
| gov | 13% | 7% |
| cls | 15% | 1% |
| dream | 7% | 1% |
| scholars | 1% | 1% |
| shaman | 4% | 0% |
| ordinary | 5% | 0% |
| tnews | **72%** | **9%** |

`tnews` 从 72% 降到 9%，说明之前大量失败是多行标题拼接（`\n` 未被切句）导致，已修复。

### 4.3 流程图

```
500 句（7 语料 × 100）
 ├─ 各语料 0–9 句 : gen_tree_for_split 长度不一致 → jieba_dep_failed
 └─ 合法句 : 两棵粗树合法
       ├─ ltp_round_ok   = 100%
       ├─ jieba_round_ok = 100%
       └─ ltp_vs_jieba_word = 9%–28%
```

---

## 5. 结论一：算法可逆性与 S_c 来源无关

### 5.1 结论表述

**在粗树合法的前提下，MDDA → MDFA 往返对任意 `S_c` 来源都 100% 可逆。**
7 个语料合法句上 `ltp_round_rate = jieba_round_rate = 1.0`。

### 5.2 证据

- 7 语料 `ltp_round_rate = 1.0`（见 4.1 表）
- 7 语料 `jieba_round_rate = 1.0`

### 5.3 机制解释

MDDA 拆分 `w` 时，`replace_node_with_subtree` 让子树 HED 节点：

1. 继承 `w` 的 parent 与 label；
2. 接管 `w` 的 children。

MDFA 合并时，`merge_tree` 对复合单位选**深度最浅**的细粒度节点作为代表头，其 parent/label 恰好还原拆分前的 `target`。
两者结构上互为逆操作，因此无论 `S_c` 是 LTP 分词还是 jieba 分词，只要 `S_c` 等于被往返粗树的 word 序列，往返就还原。

### 5.4 为什么“各测一遍”

若只测路径 A（`S_c = LTP 分词`），可逆性可能被质疑为“`S_c` 恰好等于 LTP 分词”的巧合。
路径 B 用独立分词器构造粗树（`S_c = jieba 分词 ≠ LTP 分词`），若仍 100% 可逆，即证明可逆性是算法本身的性质。

### 5.5 验证代码

```python
import jieba
from mddf.mdda import mdda_decompose
from mddf.mdfa import merge_tree
from mddf.backends.ltp_backend import gen_tree, gen_tree_for_split

text = "国有企业工资决定机制改革"
t_ltp = gen_tree(text)
jieba_words = jieba.lcut(text, cut_all=False)
t_jieba = gen_tree_for_split(jieba_words)

def round_trip(t):
    fine = mdda_decompose(t, gen_tree_for_split)
    tree, lbls = merge_tree(fine["word"], list(t["word"]), fine["head"], fine["label"])
    return {"word": [w for w, _ in tree], "head": [h for _, h in tree], "label": lbls}

assert round_trip(t_ltp) == t_ltp
assert round_trip(t_jieba) == t_jieba
```

---

## 6. 结论二：分词器分歧率 9%–28%

### 6.1 结论表述

**LTP 分词与 jieba 分词在 word 序列上仅 9%–28% 的句子完全一致（跨语料），大多数句子切分不同。**

### 6.2 证据

见 4.1 表 `ltp_vs_jieba_word_rate`：gov 11.8%、cls 9.1%、dream 12.1%、scholars 18.2%、shaman 22.0%、ordinary 11.0%、tnews 27.5%。

### 6.3 示例

```
句子: "国有企业工资决定机制改革"

LTP  : ["国有", "企业", "工资", "决定", "机制", "改革"]   （6 词）
jieba: ["国有企业", "工资", "决定", "机制", "改革"]        （5 词）
→ word 序列不同 → ltp_vs_jieba_word = False
```

### 6.4 原因

- LTP 是神经分词器，依赖上下文；jieba 是词典 + 统计分词。
- 复合词边界判断不同（如“国有企业”整体 vs 拆成“国有/企业”）。
- 标点、数字、英文的切分习惯不同。

### 6.5 意义

- 跨分词器做依存分析时，`S_c` 的选择直接改变粗树形态，不可把 LTP 分词当作“唯一正确分词”。
- 论文 Table II 的 RR 与当前实现 RR 的差异，根源即在此（见第 8 节）。

### 6.6 验证代码

```python
import jieba
from mddf.backends.ltp_backend import gen_tree

text = "国有企业工资决定机制改革"
ltp_words = gen_tree(text)["word"]
jieba_words = jieba.lcut(text, cut_all=False)
print("LTP  :", ltp_words)
print("jieba:", jieba_words)
print("一致 :", ltp_words == jieba_words)
```

---

## 7. 结论三：LTP dep 对自定义分词的不兼容（残留 0%–9%）

### 7.1 结论表述

**`gen_tree_for_split(jieba_words)` 调 LTP dep 时，若序列含英文/数字/特殊符号 token，LTP 可能内部重分词导致输出长度与输入不一致。**
多行文本的 `\n` 也会触发，但那是切句问题（已通过 `split_sentences` 按 `\n` 切修复）；
句内残留的英文/数字 token 是真正的跨分词器不兼容来源，跨语料残留失败率 0%–9%。

### 7.2 证据

- 改后 `jieba_dep_failed`：gov 7%、cls 1%、dream 1%、scholars 1%、shaman 0%、ordinary 0%、tnews 9%。
- 改前 `tnews` 72%，主要来自多行标题 `\n`；改后 9%，残留来自句内特殊 token。

### 7.3 改前诊断：`tnews` 72% 失败的归因

`experiments/diagnose_tnews_dep_failed.py` 诊断结果：

| token 类型 | 失败句（72） | 成功句（28） |
|---|---|---|
| 含空格（`\n`/` `） | **100%** | **0%** |
| 含标点 | 100% | 96.4% |
| 含数字 | 62.5% | 17.9% |
| 含英文 | 30.6% | 7.1% |

失败句 100% 含 `\n`，成功句 0%——**决定性因素是空格/换行**，不是英文/数字。
`tnews` 是多行标题拼接，`split_sentences` 没按 `\n` 切，导致 `jieba_words` 含 `\n` token，LTP dep 把 `\n` 当分隔符重分词，长度不一致。

### 7.4 修复：`split_sentences` 按 `\n` 切

`mddf/io_utils.py` 的 `split_sentences` 改为：

```python
raw_segments = re.split(r"(?<=[。？！])|(?<=\n)", processed_text)
raw_segments = [s.strip() for s in raw_segments if s.strip()]
```

改后多行标题被拆成独立句子，`jieba_words` 不含 `\n`，`gen_tree_for_split` 长度一致。

### 7.5 残留失败的归因

改后残留 0%–9% 的失败来自句内英文/数字/特殊符号 token（如 `A股`、`5G`、`2020`、`25.87`、`56%`、`4S店`、`PDF`、`CPC8672`），
jieba 切成独立 token，LTP dep 重分词导致长度不一致。这些 token 在句子内部，不能靠切句解决。

### 7.6 修复：`gen_tree_for_split` 加长度校验

```python
    heads = [int(h) for h in dep["head"]]
    labels = list(dep["label"])
    if not (len(word_split) == len(heads) == len(labels)):
        raise ValueError(
            f"LTP dep 输出长度不一致: word_split 长度={len(word_split)}, "
            f"head 长度={len(heads)}, label 长度={len(labels)}; "
            f"word_split={word_split}"
        )
```

`independent_sc_check.py` 的 `analyze` 捕获并统计为 `jieba_dep_failed`。

### 7.7 意义

- 残留 0%–9% 是“跨分词器做依存分析”的固有损耗：若用 jieba 分词 + LTP 依存，约 0–9% 的句子（取决于语料中英文/数字密度）无法对齐。
- 新闻标题类语料（tnews）残留最高（9%），因标题含大量英文/数字/符号。
- 多行文本（tnews）的 `\n` 问题是切句缺陷，已通过 `split_sentences` 修复——这是**数据预处理**问题，不是分词器/算法问题。

---

## 8. 与论文 RR 的口径差异（补充说明）

论文 Table II 的 RR（政府公文 78.9%）与本实现的 RR（全量 12241 句 = 1.0）不可直接比较，原因在 `S_c` 构造不同：

| 项目 | 论文 | 本实现（`experiments/reversible.py`） |
|---|---|---|
| `S_c` 来源 | jieba 分词枚举组合取最少词 | 优先按 LTP 原始粗分词对齐 |
| `S_c` 与 `T_c` word 关系 | 可能不同 | 恒相同（`S_c = LTP 分词`） |
| 两轮输入 word 序列 | 可能不同 | 恒相同 |
| RR 结果 | 78.9%（政府公文） | 100%（全量 12241 句） |

**结论**：当前 RR = 100% 是“`S_c = LTP 分词`”口径的结果，与论文口径不可比。论文 RR 的不可逆主要来自 `S_c ≠ LTP 分词`。论文已出版，现有代码不强行对齐论文口径；若后续需要论文口径复现，需用 jieba 最粗分词构造 `S_c`。

---

## 9. 实验过程中修复的缺陷（补充）

### 9.1 重复 `target_word` 导致节点数不匹配

**现象**：`merge_subtree_into_tree` 在 `target_word` 于 `main_tree["word"]` 中出现多次时，`replaced_words` 把所有 `target_word` 展开成 sub 词，但 `replace_node_with_subtree` 只替换第一个 `target_word` 节点，导致 `ValueError: 节点数 X != word_order Y`。

**修复**：记录 `first_target_idx = main_tree["word"].index(target_word)`，只展开第一个；`word_to_nodes[target_word].remove(target_node)` 避免后续同名取到已替换节点。

**效果**：政府公文 500 句 `failed_count` 从 212 降到 0；全量 12241 句 `failed_count = 0`。

### 9.2 `split_sentences` 未按 `\n` 切句

**现象**：多行标题（`tnews`）被拼成一句，`jieba_words` 含 `\n` token，LTP dep 重分词导致长度不一致，`tnews` 失败率 72%。

**修复**：`split_sentences` 的 `re.split` 加 `|(?<=\n)`。

**效果**：`tnews` 失败率 72% → 9%；其他语料也普遍下降（见 4.2）。

---

## 10. 局限性与后续工作

### 10.1 局限

1. **每语料仅 100 句**：全量结果（尤其 `tnews` 9%、`gov` 7%）需更大规模验证。
2. **仅单模型**：LTP-small 的 dep 行为可能与 LTP-base/large 不同。
3. **残留失败的 token 归因**：改后 0%–9% 的失败来自英文/数字/符号 token，未做逐 token 的详细归因。
4. **`gen_tree_for_split` 的“尊重输入”问题未解决**：只做校验和跳过，未换用尊重自定义分词的 dep 工具。

### 10.2 后续工作

- 每语料扩大到 1000–2000 句或全量，看三条结论是否稳定。
- 对改后残留失败句做 token 归因（英文/数字/符号分布），确认是否可进一步降失败率。
- 尝试 HanLP 的 dep 对自定义分词的支持，评估能否降低 `jieba_dep_failed`。
- 若需要论文口径 RR，构造 jieba 最粗分词 `S_c` 并重跑两轮验证。

---

## 11. 复现命令与代码位置

| 内容 | 位置 |
|---|---|
| 独立 S_c 实验脚本 | `experiments/independent_sc_check.py` |
| 跨语料批量驱动 | `experiments/run_all_corpora.py` |
| 一轮三口径脚本 | `experiments/one_round_check.py` |
| tnews 失败归因诊断 | `experiments/archive/diagnose_tnews_dep_failed.py`（已归档） |
| LTP 后端（含长度校验） | `mddf/backends/ltp_backend.py` |
| 重复 target 修复 | `mddf/data_structures.py` (`merge_subtree_into_tree`) |
| `\n` 切句修复 | `mddf/io_utils.py` (`split_sentences`) |
| 结果文件 | `experiments/data/independent_sc_all_100.json` |

复现：

```cmd
set MDDF_MAX_SENTENCES=100
python -m experiments.run_all_corpora
```

---

## 12. 一句话总结

- **结论 1**：算法本身可逆（对任意合法粗树 100%），与 `S_c` 来源无关，7 语料验证成立。
- **结论 2**：LTP 与 jieba 分词仅 9%–28% 一致，分词器分歧是跨粒度研究的现实变量。
- **结论 3**：LTP dep 对自定义分词的不兼容，多行 `\n` 部分已通过 `split_sentences` 修复（tnews 72%→9%），残留 0%–9% 来自句内英文/数字/符号 token。