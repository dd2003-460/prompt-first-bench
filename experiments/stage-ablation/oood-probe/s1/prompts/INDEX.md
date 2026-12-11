# s1/prompts/ 索引 — prompt 单一来源（2026-12-11 目录化）

改 prompt = 直接编辑本目录对应文件，保存即生效（进程重启后），不用碰 Python。
加载器：`s1/prompts.py`（文件缺失/损坏时回退 prompts.py 内嵌副本并告警）。

## 占位符语法（两种，按文件类型）

| 类型 | 语法 | 说明 |
|---|---|---|
| `*.md` | `{var}` / `{{` `}}` | str.format 风格。JSON 花写字面量必须写成 `{{ }}`（转义），变量写 `{var}` |
| `*.tpl` | `@@var@@` | 无转义，JSON 花括号直接写；`parent_check.tpl` 例外——它的 JSON 花括号在输出里本来就是双写 `{{ }}`（历史遗留，见下方备注） |

## 常量（14 个，*.md）

| 文件 | 常量 | 用途 / 占位符 |
|---|---|---|
| `p1_l1_skeleton.md` | `P1_L1_SKELETON` | L1 骨架（目标函数+维度），`{question}` |
| `p1_decompose.md` | `P1_DECOMPOSE` | 一次性全树分解，`{question}` |
| `p15a_dimensions.md` | `P15A_DIMENSIONS` | 15a 顶层维度枚举，`{question}` |
| `p15b_gap_fill.md` | `P15B_GAP_FILL` | 15b 覆盖缺口补节点，`{question}` `{dimensions}` `{existing_nodes}` |
| `p3_verify.md` | `P3_VERIFY` | 事实核验三步，`{source}` `{node_id}` `{claim}` `{sources_block}` |
| `p4_synthesize.md` | `P4_SYNTHESIZE` | 综合答案，`{question}` `{fact_table}` |
| `p1_l1_text.md` | `P1_L1_TEXT` | L1 文字版（消融臂），`{question}` |
| `p1_l1_minimal.md` | `P1_L1_MINIMAL` | L1 极简版（消融臂），`{question}` |
| `p1_l1_method.md` | `P1_L1_METHOD` | L1 方法论版（消融臂），`{question}` |
| `p1_l1_method_challenge.md` | `P1_L1_METHOD_CHALLENGE` | L1 方法论+反方质询（消融臂），`{question}` |
| `p1h_recon.md` | `P1H_RECON` | 候选族侦察 query 生成，`{question}` |
| `p1h_index.md` | `P1H_INDEX` | 逐层 INDEX 分解（主线，含 mech6 七门禁），`{start}` `{question}` `{confirmed_block}` `{parents_block}` |
| `edge_type.md` | `EDGE_TYPE_PROMPT` | 边类型判定，`{parent_claim}` `{children_block}` |
| `edge_predict.md` | `EDGE_PREDICT_PROMPT` | 展开前边类型预测，`{concept}` |

## 模板函数（7 个，*.tpl，签名冻结）

| 文件 | 函数 | 占位符 |
|---|---|---|
| `necessity_batch.tpl` | `necessity_batch_prompt(confirmed_block, items_block, n_candidates)` | `@@confirmed_block@@` `@@items_block@@` `@@n_candidates@@` |
| `necessity_contrib.tpl` | `necessity_contrib_prompt(confirmed_block, items_block, n_candidates)` | 同上 |
| `parent_check.tpl` | `parent_check_prompt(parent_claim, n_children, child_claims)` | `@@parent_claim@@` `@@n_children@@` `@@child_claims_joined@@` |
| `contradiction_adjudication.tpl` | `contradiction_adjudication_prompt(blocks, node_id, node_claim)` | `@@blocks_joined@@` `@@node_id@@` `@@node_claim@@` |
| `rework_angle.tpl` | `rework_angle_prompt(node_claim, evidence_150)` | `@@node_claim@@` `@@evidence_150@@` |
| `contradiction_scan.tpl` | `contradiction_scan_prompt(block)` | `@@block@@` |
| `ortho_pair.tpl` | `ortho_pair_prompt(pair_block, n_pairs)` | `@@pair_block@@` `@@n_pairs@@` |

## 备注

- `parent_check.tpl` 的 JSON 花括号是双写 `{{ }}`：原版函数用 f-string 拼接（不走 .format），
  字面量 `{{ }}` 原样进 prompt（模型看到的是双花括号）。这是历史行为，字节级保留，别"修"。
- 字节级回归基线：2026-12-11 快照 `/tmp/prompts-before.json`（21 项 sha256）；
  改任何文件后重跑对照，21/21 一致才算无行为变化。
- `p1h_index.md` 含 mech6 七门禁标记（smoke_test ② 断言），删门禁 = 冒烟测试挂。
