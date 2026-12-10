# ruler/ — T0 测量尺子（judge 分解 + 聚合 + 验收门禁）

2026-12-10 收拢：尺子与被测对象（`s1/` 状态机）分离，同仓同目录，不再散在根目录和别的仓。

## 本目录（pfb 仓，oood-probe/ruler/）

| 脚本 | 角色 | 噪声 |
|---|---|---|
| `mech_predicate_layer.py` | 机械谓词层：21/52 gold 节点（存在/数值/结构类）零 NLP 判分，字段优先（读 `formula` 字段）→ claim 正则 fallback | 0 |
| `score_per_node_judge.py` | 语义层：per-node LLM judge（8787 qwen3.8-27b-mtp, temp=0, no-proxy），31/52 机制理解类节点 | >0（双判不一致→UNRESOLVED 剔分母） |
| `aggregate-t0-v4.py` | 聚合：pernode 判分 → 覆盖率分（剔除 JUDGE_ERROR 出分母） | — |

评价函数 = 机械层分 + 语义层分（弃权剔除）。详见 `design-20261209.md` §1（RSI 项目）。

## 验收门禁（外层仓，另一份）

`projects/AI-计算科学/D1-persona-align/tasks/rsi-monotonic-plan/scripts/`：
- `merge-gate.py` — 五道门裁决（delta>k·σ / 回归零退化 / holdout / Adversary GO）
- `pernode_to_mergegate.py` — pernode 判分 JSON → merge-gate 输入格式适配器
- `monotonic-check.py` — best-so-far 单调性验证

## 根目录旧路径

`score_per_node_judge.py` / `mech_predicate_layer.py` / `aggregate-t0-v4.py` 现为指向本目录的
symlink（DSH sentinel 循环和历史文档按旧路径调用，不断链）。新代码请直接引用 `ruler/`。
