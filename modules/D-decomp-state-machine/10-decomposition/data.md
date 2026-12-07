# origin: ai
# 10-decomposition 单元 · data（补写 2026-12-08）

## 原位产物（本单元内）
| 文件 | 角色 |
|---|---|
| `research/TASK.md` | 任务书（#10 五件套定义 + arena 撞车结论 + #53 负结果纳入 + 分解树要求） |
| `data/verify-receipt.md` | 分解树 v2 核验回执（commit b8f7a3691 对照，PASS+2 issue） |

## 关联（module 级原位，不搬迁）
- `research/qc-node-conditions-plan.md`：质检节点条件规划（4 分解质检+2 信息校验条件，
  与 #10 的"每层检查"正交呼应）——疑属本单元，登记备查

## 缺失
- 分解树 v2 本体（`tasks/D-decomp-state-machine/decomposition.md`，commit b8f7a3691）：
  当前顶层 tasks/ 无 D-decomp-state-machine/ 子目录，树本体下落不明（见 report.md 素材缺口）。
  如需找回：`git log --all -- tasks/D-decomp-state-machine/decomposition.md`（本补写未执行 git 考古，留给后续）。
