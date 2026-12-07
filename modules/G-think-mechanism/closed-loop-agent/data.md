# origin: ai · 2026-12-08 · 五段注册
# data — closed-loop-agent（物理位置登记；**原位不搬**，原因见下）

## 原位数据（tasks/closed-loop-agent/，保持原位）

| 位置 | 内容 | 状态 |
|---|---|---|
| `tasks/closed-loop-agent/TASK-PLAN-CLOSEDLOOP.md` | 总任务书（arena 制定计划，交付 cc 执行） | 只读 |
| `tasks/closed-loop-agent/decomposition.md` | 00-decomp 分解树（A/B/C 三子线） | 只读 |
| `tasks/closed-loop-agent/plan/task-card-closedloop-exec.md` | cc 执行任务卡（三阶段串行） | 只读 |
| `tasks/closed-loop-agent/bus/{cc-state.json,cc-to-lead.md}` | cc ralph 状态机 + 交付回执（7-commit 链） | cc-state.json 被 Stop hook 经 CC_RALPH_STATE_FILE 指向 |
| `tasks/closed-loop-agent/registry/` | 缺口注册表全套：schema-extended.md + memory-write-protocol.md + 4 个门禁脚本 + examples/（4 候选样例）+ lineage.jsonl | 活跃 |

## 不搬的原因（2026-12-08 核查）

1. **lineage.jsonl 有未提交改动**（working copy 删了 2 条 demo 事件 ev-0001/ev-0002）⇒ 触发本任务「tasks/ 文件移动前 git status 无未提交改动」门禁，不 stash 不 checkout，停止移动。
2. **活消费者硬编码路径**：`modules/G-think-mechanism/persona-advisor/advisor_wake.py:78` 指纹计算引用 `pfb/tasks/closed-loop-agent/registry/lineage.jsonl`（persona-advisor cron 在跑，12-07 23:59 仍有新 run 落盘）；`bus/cc-state.json` 被 cc-ralph Stop hook 经 CC_RALPH_STATE_FILE 指向。搬迁=打断活系统。
3. registry 脚本用 HERE 相对寻址，整簇必须整体移动才不烂——而 1+2 挡住整体移动。

## 解除条件（何时可搬）

- lineage.jsonl 的 demo 删除被 commit（或还原）后；
- advisor_wake.py 的指纹路径 + CC_RALPH_STATE_FILE 指向同步改为新路径后；
- 届时整簇 mv 到本单元 data/，并更新上述两处引用。
