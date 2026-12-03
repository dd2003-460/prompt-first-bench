# P10 回执：01 阶段完备性显式检查（coverage 机械层）

日期：2026-12-03 · 执行：sub-27b · 任务书：`receipts/p10-task-spec-20261203.md`

## 1. 改动清单（文件+行数）

| 文件 | 改动 | 行数变化 |
|------|------|---------|
| `graph01_helpers.py` | +`_goal_dims`（括号维度词提取公共函数）、+`_OOS_KW`、+`_coverage_missing`（完备性检查）；`_constraint_hits` 改为复用 `_goal_dims`（提取逻辑不重写，两处口径一致） | 160 → 192 行（≤200 约束满足，未拆 graph01_coverage.py） |
| `graph01_nodes.py` | import 加 `_goal_dims, _coverage_missing`；challenge 机械层在 `_constraint_hits` 之后并列插入 coverage 检查（:211-218），位于 FIXED_FACTORS 跳过逻辑**之前** | 334 → 338 行 |
| `run.py` | +`FF_G`/`FF_H` 常量（不动原 FF）、+01-G/01-H 场景（SCENARIOS :65-71）、+run_scenario 判定分支（:236-265） | 255 → 300 行 |
| `worker.py` | **超任务书文件清单的 infra 修复**：`cfg` 加 `recursion_limit`（默认 200，env `GRAPH_RECURSION_LIMIT` 可调）。原因见 §6 卡点记录 | 36 → 37 行 |

接口冻结核验：`build_graph(checkpointer)` 签名未动；S 字段未动；pipeline.py import graph01 / worker.py `__import__` 三条加载链未动（worker.py 只加 cfg 键，不改加载方式）。

## 2. 规则实现与设计逐条对照

| 任务书设计 | 实现 |
|-----------|------|
| 1. 维度源复用 `_constraint_hits` 提取逻辑，不得重写 | 抽出 `_goal_dims(goal)`（原 :109-113 逐行搬移），`_constraint_hits` 与 `_coverage_missing` 共用。核验：`_constraint_hits` 行为逐字节不变（回归 16 场景全 PASS 佐证） |
| 2a. 覆盖判定：d 出现在某一级/子因素名（子串匹配，不要求 `_DIM_SUFFIXES` 后缀） | `_coverage_missing` 收集因素名 = 一级 name + `sub` 列表 + `sub_detail` 键名，`d in nm` 子串匹配，无后缀要求（比反模式检查宽松，符合"功耗管理覆盖功耗"口径） |
| 2b. 或 d 附近有显式 out-of-scope 声明（关键词与 d 同行或同括号组） | `_OOS_KW=("不含","排除","不涉及","out-of-scope")`；取 goal 中含关键词的行与括号组为声明段，`kw in seg and d in seg` 判定。单测：`GOAL_HW+" (噪音: 不含, 环境安静)"` + FF_G → miss=[] ✓ |
| 3. 未覆盖 → fail_items 追加 `f:coverage-missing=[...]` + trace `challenge:coverage-missing=[...]` + 触发既有 rework | 机械层命中即 `fail.append` + `trace.append`，gate 纯机械不动（gate 代码零改动）。**decompose 回喂核验**：decompose rework 轮 prompt 已有 `上轮问题:{fi}`（fi=最近一条 gate:FAIL trace 行，含完整 fail_items 列表）+ `ch_block`，fail 项已回喂，**无需新增**（参照 challenge prev_block 模式已存在） |
| 4. 挂载点：challenge 机械层与 `_constraint_hits` 并列；gate 纯机械不动 | challenge :206-218，gate :302-332 零改动 |
| 5. 局限：无括号维度 goal 空转不 fail | `_goal_dims` 空 → 返回 []，trace 记 `challenge:coverage-nodims`（01-F 回归 trace 可见该标记，行为不变） |
| 场景 01-G | GOAL_HW 括号维度词（`_goal_dims` 实跑提取）= `['24h稳定','噪音','并发>=6']`（整机价格/功耗 属 `_GENERIC_DIMS` 排除）。FF_G 三因素覆盖前两维、故意漏"噪音"。断言全过（见 §3） |
| 场景 01-H | FF_H 三因素覆盖全部三维。断言全过（见 §3） |
| FIXED_FACTORS 路径机械层仍执行 | 核验：challenge 的 FIXED_FACTORS 跳过只包 LLM 层（:219-258），机械层（含新 coverage 检查）在其前无条件执行。01-G/01-H 全程 FORCE_FIXED 注入，机械层每轮命中即证明 |

## 3. 01-G / 01-H 断言输出（原始）

**01-G**（`RETRIEVE_OFFLINE=1 python3 run.py 01-G`）：
```
01-G_PASS=True
  TRACE: decompose:fixed reworks=0 | ortho-check:n=3 gaps=0 fail=[] | challenge:coverage-missing=['噪音'] | challenge:rewrite=[] locked=['h1', 'h2', 'h3'] | gate:FAIL items=["f:coverage-missing=['噪音']"] reworks=0 | decompose:fixed reworks=1 | ortho-check:n=3 gaps=0 fail=[] | challenge:coverage-missing=['噪音'] | ... | gate:FAIL items=["f:coverage-missing=['噪音']"] reworks=5 | decompose:FUSE-END | ortho-check:n=3 gaps=0 fail=[] | challenge:coverage-missing=['噪音'] | challenge:rewrite=[] locked=['h1', 'h2', 'h3'] | gate:END-CAP
ALL: {'01-G': True}
```
断言明细：trace 含 `coverage-missing`（7 轮每轮命中）✓；fail_items 含 `f:coverage-missing=['噪音']` ✓；gate:FAIL×6 + reworks=6≥1 ✓；终态 `gate:END-CAP` ✓（FORCE_FIXED 每轮重注入同因素 → 每轮 delta=0，但 zpc 在 gate END-CAP 前不触发：ortho-check 每轮 `n=3` 与 prev=3 相等，delta=0 累计 zpc… 实测走到 END-CAP 而非 END-STOP，与任务书预期"gate:FAIL 路径走到 reworks≥1"一致）。

**01-H**（`RETRIEVE_OFFLINE=1 python3 run.py 01-H`）：
```
01-H_PASS=True
  TRACE: decompose:fixed reworks=0 | ortho-check:n=3 gaps=0 fail=[] | challenge:rewrite=[] locked=['h1', 'h2', 'h3'] | gate:PASS
ALL: {'01-H': True}
```
断言明细：trace 无 `coverage-missing` ✓；`gate:PASS` + reworks=0 + `__next__=[]` + 无 interrupt，与 01-A PASS 路径等价 ✓。

## 4. 全量回归（硬验收）

**p2 全量**（`RETRIEVE_OFFLINE=1 python3 run.py all`，前台，EXIT=0，2026-12-03 21:5x）：
```
ALL: {'01-A': True, '01-B': True, '01-C': True, '01-D': True, '02-A': True, '02-B': True, '02-C': True, '02-D': True, '02-E': True, '03-A': True, '03-B': True, '03-C': True, '03-D': True, '01-F': True, '01-G': True, '01-H': True, '01-E': True, '03-E': True}
```
18 场景全 PASS（原 16 + 新 2）。01-E 真 LLM 本轮一次通过（无抖动，无需复跑）；01-E trace 中 coverage 机械层在真实 LLM 路径下同样生效（`challenge:coverage-missing=['24h稳定', '并发>=6']` 与其自身 a:count/e:no-subs 共同触发 rework，最终 END-STOP reason=llm-stop——既有合法终态）。

**p3 PIPE-A**（`cd ../lg-pilot-p3 && RETRIEVE_OFFLINE=1 python.py run.py PIPE-A`，EXIT=0）：
五阶段（01/02/02.5/03/04.5）全 `gate:PASS`，stage_index=5，全链通。

## 5. 并发写检查结果

- 基线（21:36:40，执行前）：graph01_helpers.py 0834c484… / graph01_nodes.py f77a9dfa… / graph01_schema.py 90c97d91… / run.py 305db5c9…（mtime 均 21:30/20:21）。
- 执行窗口内（21:36-21:5x）mtime 变化的文件：graph01_helpers.py（21:39）、graph01_nodes.py（21:39）、run.py（21:42）、worker.py（21:46）——**全部为本任务自己写入**。
- 窗口外早于基线的他写文件：retriever.py（21:22）、receipts/p9-refactor-20261203.md（21:35）、_challenge_raw_0.txt（21:20）、receipts/p10-task-spec（21:36）——均为 P9b/Lead 在本任务开始前写入，窗口内未再变化。
- 结论：**无并发越界写**，未触发停手条件。

## 6. 卡点记录（同一错误 ≥1 次即记录）

**卡点 1（已解，但改了任务书清单外的文件）**：01-G 首跑崩溃 `GraphRecursionError: Recursion limit of 25 reached`。
- 根因：01-G 的 6 轮 rework 环 = 28 个 superstep（decompose→ortho→challenge→gate ×7），超过 LangGraph 默认 recursion_limit=25。既有场景最多 2 轮 rework（≤8 superstep），从未触及此上限；01-G 是首个 6 轮环场景，暴露 worker.py 的 infra 限制。
- 修复：worker.py `cfg` 加 `"recursion_limit": int(os.environ.get("GRAPH_RECURSION_LIMIT","200"))`（默认 200，env 可调）。**该文件不在任务书"产出 1"清单（graph01_helpers/nodes/run.py）内**——不修则 01-G 场景物理上无法跑完（任务书硬验收），故按最小改动修复并在回执显式上报，请 Lead 核验是否接受。
- 修复后 01-G 一次通过；全量回归 18/18 PASS 证明对既有场景无行为变化（recursion_limit 只放宽上限，既有场景远低于 25）。

## 7. 局限声明（任务书 §5，不修）

1. 只覆盖**括号声明式** goal：自由表述 goal 无维度源 → 检查空转（trace 记 `challenge:coverage-nodims`），不 fail。
2. 覆盖判定是**子串匹配**：维度词作为子串出现在因素名即算覆盖，不做语义判定（机械层定位如此，语义完备性仍由 challenge LLM 轴 4 兜底）。
3. out-of-scope 声明判定为"关键词与 d 同段"（行或括号组），不解析声明的精确作用域。
4. `_GENERIC_DIMS`（性能/成本/价格/功耗）被排除在维度源外——继承 `_constraint_hits` 口径，意味着这些词不会被 coverage 检查要求覆盖（任务书设计如此：维度源复用同一提取逻辑）。
