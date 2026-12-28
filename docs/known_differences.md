# 论文-代码已知差异（known differences）

本文件汇总重构过程中记录的、论文表述与代码实现不一致或论文未覆盖的行为。
原则：论文已出版，后续研究再纠正；代码侧不强行对齐论文措辞，以"语言学正确 + 行为可测"为准。

## 1. 子树替换的继承头：HED vs 论文 s₂

**论文**（Algorithm 2, Step 3）：w's children are reassigned to s₂。

**代码**（mddf/data_structures.py `replace_node_with_subtree`）：转移目标是子树的 HED 节点；
HED 缺失时回退到第一个根节点并 logger.debug。

**原因**：`replace_node_with_subtree` 是通用函数，拿不到"这次拆分谁是 s₂"的语义；
HED 是子树内部依赖分析给出的语言学中心语。二者在"复合词中心语后置"时重合，s₂ 非 HED 时分叉。

**决定（方案 C）**：认定 HED 才是语言学正确的继承头；论文 s₂ 表述后续纠正，代码不改。
HED 缺失兜底用"第一个根"，不引入 s₂ 兜底。

## 2. MDFA merge_adjacent_tuples 的 unmatched 分支

**现状**：b[b_index] 无法由 a 的连续子序列拼出时，`result.append(a[i])` 后 `b_index += 1`（跳过未匹配粗词）。

**风险**：可能吞掉粗词，是 B_COARSE_MISMATCH 误判来源之一。

**决定**：保持原行为，`test_merge_adjacent_tuples_unmatched_current_behavior` 记录；是否修留后续评估。

## 3. MDDA find_compose 的 force=True 语义

**论文** Stage 2 写"边界回退选最短后缀"，未提"拆单字"这一层。

**代码**：force=True 时，若规则 1/规则 2 都无解，则强制拆成单字列表（包括候选集为空时）。

**决定**：保持代码行为；单字是最极端拆分，适合"字本位"研究。force 语义 = 无论如何强制拆单字。

## 4. find_compose 规则 1 的 tie-break

**论文**只写"最小化 |len(w1) - len(w2)|"。

**代码**：长度差相同时选 w1 更长的（次级键 (-len(w1), w1)），如"石家庄"选 ["石家","庄"]。

**决定**：加次级键让结果确定（原 set 迭代顺序不确定）；符合汉语复合词直觉。

## 5. 其他重构行为变更（相对原 tree.py / MDFA.py / MDDA.py）

- TreeNode.pos 字段删除；位置由局部 pos_map 传入。
- node_id 改模块级 itertools.count，单测隔离。
- dependency_params_to_tree 加自环校验。
- merge_tree 入口加 heads 校验（长度/范围/自环），修复自环导致 deep_i 递归 RecursionError。
- deep_i 改迭代 + 环检测（行为与原递归等价）。
- _tree_to_params_ordered 找不到词支持 strict（默认 False，logger.warning）。
- _ordered_params_from_tree 节点数不匹配默认 strict=True 抛 ValueError。
- tree_to_params 无词序参数时按 node.index 排序（原用 DFS 顺序，已修）。
- 模型路径不硬编码：DEFAULT_LTP_HOME / MDDF_HANLP_HOME 环境变量或参数。
- merge_subtree_into_tree：target_word 重复时只展开/替换第一个，其余同名保留
  （修复 `节点数 X != word_order Y` 异常，500 句 failed 从 212 降到 0）。

## 6. 验证口径与论文 RR 的差异

**论文** Table II 的 RR（政府公文 78.9%）：两轮 MDDA→MDFA→MDDA→MDFA，比较 T_c1 vs T_c2；
论文的 `S_c` 按 Implementation Details 是"jieba 分词枚举组合取最少词"。

**代码** `experiments/reversible.py` 的 analyze_sentence：同样两轮比较 T_c1 vs T_c2，
但 `coarse_words` 优先按 LTP 原始粗分词（coarse_origin）对齐还原，导致 `S_c = LTP 分词`，
两轮输入 word 序列相同 → RR 恒 100%（全量政府公文 12241 句 RR=1.0）。

**结论**：RR=100% 是 "S_c = LTP 分词" 口径的结果，与论文 78.9% 不可直接比较；
论文 RR 的不可逆主要来自 `S_c ≠ LTP 分词`。若要对齐论文口径，需用 jieba 最粗分词构造 S_c。
不修改现有代码（论文已出版，后续研究再对齐）。

## 7. 独立 S_c 实验的发现（experiments/independent_sc_check.py）

- `gen_tree_for_split` 对 jieba 分词序列做 LTP dep 时，约 21%（105/500）的句子
  LTP 输出 head/label 长度与输入不等（LTP 对自定义分词序列重分词）。已加长度校验 + 抛错，
  实验里捕获并统计为 `jieba_dep_failed`。
- 在 395 个合法句上：`ltp_round_rate = 1.0`、`jieba_round_rate = 1.0`
  （算法对独立 S_c 粗树同样互逆）、`ltp_vs_jieba_word_rate = 0.223`（分词器一致率）。
- 口径 C 的 `jieba_ltp_word_agree`（0.216，one_round_check.py）与 0.223 接近，
  均量化 LTP 与 jieba 的分词分歧。
- 多行标题 `\n` 导致 `tnews` `jieba_dep_failed` 72% → `split_sentences` 按 `\n` 切后降到 9%；
  残留 0–9% 来自句内英文/数字/符号 token。

## 8. LTP 对超长句的截断行为

**现象**：`ltp-small` 的 `gen_tree` 对超长句会截断输出（`ltp_words` 丢后半段），
`"".join(ltp_words)` 是 `"".join(jieba_words)` 的前缀。

**截断率**（7 语料各 100 句，`boundary_divergence_100.json`）：

| 语料 | truncated | 截断率 |
|---|---|---|
| cls | 51 | 51% |
| tnews | 32 | 32% |
| dream | 7 | 7% |
| ordinary | 6 | 6% |
| gov | 4 | 4% |
| shaman | 3 | 3% |
| scholars | 0 | 0% |

**性质**：这是 LTP 模型行为（max_length 限制），不是"分词器边界分歧"。
`cls` 学术摘要句子长、`tnews` 多标题拼接长，截断率最高。

**处理**：`experiments/boundary_divergence.py` 的主统计只使用 non-truncated 句；
truncated 句单列（`truncated_rate` + `truncated_group`），不混入 `avg_ltp_extra` 等主指标。
`_truncate_words_to_len` 的残词处理（截断点取半个词）会制造假边界，故 truncated 组数字仅作参考，
不用于结论。若后续需要覆盖 truncated 句，应丢弃跨截断点的残词而非取前缀。